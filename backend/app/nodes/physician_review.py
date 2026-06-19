import logging
from langgraph.types import interrupt
from app.state import MedicalState

logger = logging.getLogger(__name__)

def physician_review_node(state: MedicalState) -> dict:
    """
    Node representing the physician review step.
    Pauses graph execution to wait for a licensed clinician to enter treatment guidelines.
    """
    logger.info("Interrupting graph execution for Physician Review (HITL).")
    
    physician_input = interrupt({
        "type": "physician_review",
        "diagnostic_summary": state.get("diagnostic_summary", ""),
        "interim_care": state.get("interim_care", ""),
        "patient_qa": list(zip(state.get("patient_questions", []),
                               state.get("patient_answers", [])))
    })

    treatment_text = ""
    if isinstance(physician_input, dict):
        treatment_text = physician_input.get("treatment", "")
    else:
        treatment_text = str(physician_input)

    logger.info("Physician review received. Continuing flow.")
    return {"physician_treatment": treatment_text}
