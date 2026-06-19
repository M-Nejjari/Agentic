import os
import uuid
import logging
from datetime import datetime
from app.state import MedicalState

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

def report_agent_node(state: MedicalState) -> dict:
    """
    Node representing the report agent.
    Compiles patient inputs, synthesis, and physician recommendations into a final structured French report.
    """
    logger.info("Generating final clinical report.")
    llm = get_llm()

    consultation_id = str(uuid.uuid4())[:8]
    date_str = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
    patient_initial_case = state.get("patient_initial_case", "")
    patient_questions = state.get("patient_questions", [])
    patient_answers = state.get("patient_answers", [])
    diagnostic_summary = state.get("diagnostic_summary", "")
    interim_care = state.get("interim_care", "")
    physician_treatment = state.get("physician_treatment", "")

    # Format the QA transcript
    qa_text = ""
    for idx, (q, a) in enumerate(zip(patient_questions, patient_answers), 1):
        qa_text += f"**Q{idx}**: {q}\n**R{idx}**: {a}\n\n"

    report_prompt = f"""Rédige un rapport médical structuré en français à partir des éléments suivants. 
                    Tu dois impérativement employer le terme "orientation clinique préliminaire" ou "synthèse clinique", et ne jamais mentionner de "diagnostic définitif".

                    ### Données collectées :
                    - Date : {date_str}
                    - Dossier : {consultation_id}
                    - Motif initial : {patient_initial_case}
                    - Anamnèse :
                    {qa_text}
                    - Synthèse Clinique Préliminaire : {diagnostic_summary}
                    - Recommandations de soins intermédiaires : {interim_care}
                    - Directives du Médecin : {physician_treatment}

                    ### Format exigé :
                    # RAPPORT CLINIQUE D'ORIENTATION

                    ## EN-TÊTE
                    - **Date de consultation** : {date_str}
                    - **Numéro de dossier** : {consultation_id}

                    ## MOTIF DE CONSULTATION
                    {patient_initial_case}

                    ## ANAMNÈSE — QUESTIONS ET RÉPONSES
                    {qa_text}

                    ## SYNTHÈSE CLINIQUE PRÉLIMINAIRE
                    {diagnostic_summary}

                    ## RECOMMANDATIONS INTERMÉDIAIRES
                    {interim_care}

                    ## TRAITEMENT / CONDUITE À TENIR (prescrit par le médecin)
                    {physician_treatment}

                    ## RECOMMANDATIONS FINALES
                    [Rédige ici de brefs conseils de fin de parcours en français, ex: repos, hydratation, vigilance quant à l'évolution des symptômes]
                    """

    response = llm.invoke(report_prompt)
    report_text = response.content.strip()


    warning_text = "⚠️ AVERTISSEMENT: Ce système ne remplace pas une consultation médicale. Ce rapport est une orientation clinique préliminaire à caractère académique."
    

    if "AVERTISSEMENT" in report_text:
        parts = report_text.split("AVERTISSEMENT")
        report_text = parts[0].rstrip(" \n\t#:-*⚠️") + "\n\n" + warning_text
    else:
        report_text = report_text + "\n\n" + warning_text

    if "diagnostic définitif" in report_text.lower():
        report_text = report_text.replace("diagnostic définitif", "orientation clinique préliminaire")
        report_text = report_text.replace("Diagnostic définitif", "Orientation clinique préliminaire")

    logger.info("Final report generated.")
    return {
        "final_report": report_text,
        "next": "FINISH"
    }
