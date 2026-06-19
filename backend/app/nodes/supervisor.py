from langchain_core.messages import HumanMessage
from app.state import MedicalState

def supervisor_node(state: MedicalState) -> dict:
    """
    Supervisor node that determines the next step in the clinical orientation workflow.
    """
    question_count = state.get("question_count", 0)
    diagnostic_summary = state.get("diagnostic_summary")
    physician_treatment = state.get("physician_treatment")
    final_report = state.get("final_report")

    if question_count == 0 and not diagnostic_summary:
        next_node = "diagnostic_agent"
    elif 0 < question_count < 5 and not diagnostic_summary:
        next_node = "diagnostic_agent"
    elif question_count >= 5 and diagnostic_summary and not physician_treatment:
        next_node = "physician_review"
    elif physician_treatment and not final_report:
        next_node = "report_agent"
    elif final_report:
        next_node = "FINISH"
    else:
        next_node = "diagnostic_agent"

    message_content = f"Décision du superviseur : orientation vers le module '{next_node}'."
    
    return {
        "next": next_node,
        "messages": [HumanMessage(content=message_content)]
    }
