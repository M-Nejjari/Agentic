import os
import json
import logging
from langchain_core.messages import HumanMessage
from langgraph.types import interrupt
from app.state import MedicalState


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def get_llm():
    if os.getenv("USE_OLLAMA", "false").lower() == "true":
        from langchain_community.chat_models import ChatOllama
        return ChatOllama(
            model=os.getenv("OLLAMA_MODEL", "qwen2.5:14b"),
            base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
        )
    from langchain_openai import ChatOpenAI
    return ChatOpenAI(model=os.getenv("LLM_MODEL", "gpt-4o-mini"), temperature=0.3)

def diagnostic_agent_node(state: MedicalState) -> dict:
    """
    Node representing the diagnostic agent that collects patient details and synthesizes the clinical orientation.
    """
    patient_initial_case = state.get("patient_initial_case", "")
    patient_questions = list(state.get("patient_questions", []))
    patient_answers = list(state.get("patient_answers", []))
    question_count = state.get("question_count", 0)

    llm = get_llm()

    focus_areas = [
        "Début et durée des symptômes",
        "Localisation, intensité (sur une échelle de 1 à 10) et type de douleur/gêne principale",
        "Symptômes associés tels que fièvre, nausées, toux, etc.",
        "Antécédents médicaux et traitements ou médicaments en cours",
        "Mode de vie, expositions récentes ou voyages récents"
    ]

    q_focus = focus_areas[question_count]

    history_str = ""
    for q, a in zip(patient_questions, patient_answers):
        history_str += f"Question: {q}\nRéponse: {a}\n\n"

    question_prompt = f"""Tu es un assistant médical virtuel effectuant une orientation clinique préliminaire.
                            Cas initial décrit par le patient: {patient_initial_case}

                            Historique des questions et réponses précédentes:
                            {history_str}

                            Génère la prochaine question clinique en français (Question {question_count + 1}/5).
                            Cette question doit se focaliser spécifiquement sur : {q_focus}.
                            Sois empathique, professionnel, clair et concis. Pose une seule question précise.
                            Ne donne aucune autre explication, réponds uniquement par la question elle-même.
                            Attention: N'écris jamais de "diagnostic définitif"."""

    response = llm.invoke(question_prompt)
    generated_question = response.content.strip()

    logger.info(f"Interrupting for patient question {question_count + 1}: {generated_question}")
    resume_value = interrupt({
        "type": "patient_question",
        "question_number": question_count + 1,
        "question": generated_question,
        "total_questions": 5
    })

    patient_answer = ""
    if isinstance(resume_value, dict):
        patient_answer = resume_value.get("answer", "")
    else:
        patient_answer = str(resume_value)


    patient_questions.append(generated_question)
    patient_answers.append(patient_answer)
    new_question_count = question_count + 1

    messages_update = [
        HumanMessage(content=f"Question {new_question_count}: {generated_question}"),
        HumanMessage(content=f"Réponse {new_question_count}: {patient_answer}")
    ]


    if new_question_count >= 5:
        logger.info("5 questions answered. Generating preliminary clinical synthesis.")
        

        all_qa_text = f"Cas initial: {patient_initial_case}\n" + "\n".join(
            [f"Q: {q}\nR: {a}" for q, a in zip(patient_questions, patient_answers)]
        )

        symptoms_list = []
        try:
            extract_prompt = f"""Analyse les questions-réponses suivantes et liste les symptômes clés du patient sous forme de liste JSON de chaînes (ex: ["fièvre", "toux"]).
                                Contenu:
                                {all_qa_text}
                                Réponds UNIQUEMENT par le JSON de la liste, sans aucun blabla ni balises."""
            
            symptoms_json = llm.invoke(extract_prompt).content.strip()
            if symptoms_json.startswith("```json"):
                symptoms_json = symptoms_json[7:]
            if symptoms_json.startswith("```"):
                symptoms_json = symptoms_json[3:]
            if symptoms_json.endswith("```"):
                symptoms_json = symptoms_json[:-3]
            symptoms_list = json.loads(symptoms_json.strip())
        except Exception as e:
            logger.warning(f"Could not parse symptoms json: {e}. Defaulting to basic extraction.")
            symptoms_list = [patient_initial_case]

        
        mcp_analysis_result = {}
        urgency = "normal"
        try:
            from app.tools.mcp_client import get_mcp_tools_sync
            mcp_tools = get_mcp_tools_sync()
            symptom_tool = None
            for tool in mcp_tools:
                if tool.name == "get_symptom_analysis":
                    symptom_tool = tool
                    break

            if symptom_tool:
                
                logger.info(f"Invoking get_symptom_analysis tool with symptoms: {symptoms_list}")
                tool_output = symptom_tool.invoke({"symptoms": symptoms_list})
                logger.info(f"MCP tool output: {tool_output}")
                
               
                if isinstance(tool_output, str):
                    try:
                        mcp_analysis_result = json.loads(tool_output)
                    except:
                        mcp_analysis_result = {"raw": tool_output}
                else:
                    mcp_analysis_result = tool_output
                
                urgency = mcp_analysis_result.get("urgency_level", "normal")
            else:
                logger.warning("get_symptom_analysis tool not found in loaded tools.")
        except Exception as e:
            logger.warning(f"Error calling MCP tool: {e}")

        summary_prompt = f"""En tant que médecin virtuel rédigeant pour un dossier médical, fournis une synthèse clinique préliminaire (orientation clinique préliminaire).
                                Ne prononce JAMAIS de "diagnostic définitif". Sois très clair sur le fait qu'il s'agit d'une orientation préliminaire.

                                Données collectées :
                                - Motif initial : {patient_initial_case}
                                - Historique d'évaluation (Q&R) :
                                {all_qa_text}

                                - Analyse de référence (MCP) : {json.dumps(mcp_analysis_result, ensure_ascii=False)}

                                Rédige une synthèse clinique structurée en français comportant :
                                1. Résumé des symptômes observés et leur évolution.
                                2. Facteurs aggravants, antécédents et mode de vie du patient.
                                3. Analyse des drapeaux rouges (red flags) détectés.
                                4. Orientation clinique préliminaire suggérée (ex: consultation de médecine générale sous 48h, consultation urgente, etc.).

                                Respecte strictement la règle éthique : pas de diagnostic définitif."""

        summary_response = llm.invoke(summary_prompt)
        diagnostic_summary = summary_response.content.strip()

        from app.tools.care_tools import recommend_interim_care
        severity_map = {"urgent": "severe", "normal": "moderate", "low": "mild"}
        severity = severity_map.get(urgency, "mild")
        
        logger.info(f"Determining care recommendations with severity: {severity}")
        interim_care = recommend_interim_care.invoke({"symptoms": symptoms_list, "severity": severity})

        return {
            "question_count": new_question_count,
            "patient_questions": patient_questions,
            "patient_answers": patient_answers,
            "messages": messages_update,
            "diagnostic_summary": diagnostic_summary,
            "interim_care": interim_care
        }
    else:
        return {
            "question_count": new_question_count,
            "patient_questions": patient_questions,
            "patient_answers": patient_answers,
            "messages": messages_update
        }
