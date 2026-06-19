from langchain_core.tools import tool
from typing import List

@tool
def recommend_interim_care(symptoms: List[str], severity: str = "mild") -> str:
    """
    Génère des recommandations de soins intermédiaires générales.
    severity: mild / moderate / severe
    """
    base = "• Repos suffisant\n• Hydratation abondante (1.5-2L d'eau/jour)\n• Alimentation légère\n"
    if severity == "mild":
        return base + "• Surveillance des symptômes\n• Consultation médicale si aggravation sous 48h"
    elif severity == "moderate":
        return base + "• Consultation médicale dans les 24h recommandée\n• Éviter l'automédication sans avis médical"
    else: 
        return "⚠️ CONSULTATION MÉDICALE URGENTE RECOMMANDÉE\n" + base + "• Ne pas attendre — contacter un médecin immédiatement"
