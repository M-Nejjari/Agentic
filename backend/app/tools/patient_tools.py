from langchain_core.tools import tool

@tool
def ask_patient(question: str) -> str:
    """Pose une question clinique au patient. Retourne la question formatée."""
    return f"[QUESTION PATIENT]: {question}"

@tool
def validate_patient_response(response: str) -> bool:
    """Valide qu'une réponse patient est non vide et significative."""
    return bool(response and len(response.strip()) > 2)
