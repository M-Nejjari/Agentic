import os
import json
import logging
from typing import List, Dict, Any
from mcp.server.fastmcp import FastMCP

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("medical_reference_server")

# Initialize FastMCP Server with port 8001 (keyword-only argument)
mcp = FastMCP("Medical Reference Server", port=8001)

# Load reference data
DATA_PATH = os.path.join(os.path.dirname(__file__), "data", "medical_reference.json")
try:
    with open(DATA_PATH, "r", encoding="utf-8") as f:
        medical_data = json.load(f)
except Exception as e:
    logger.error(f"Failed to load medical reference data: {e}")
    medical_data = {"symptom_conditions": {}, "red_flags": []}

@mcp.tool()
def get_symptom_analysis(symptoms: List[str]) -> Dict[str, Any]:
    """
    Analyzes symptoms using a simple rule-based lookup.
    symptoms: List of symptoms to analyze.
    Returns: A dictionary with possible orientations, red flags detected, and urgency level.
    """
    logger.info(f"Analyzing symptoms: {symptoms}")
    
    # Standardize inputs to lower case
    symptoms_lower = [s.lower().strip() for s in symptoms]
    
    # Red flags checklist
    red_flag_keywords = [
        "difficultés respiratoires", "douleur thoracique", "perte de conscience",
        "saignement", "paralysie", "confusion", "fièvre >39", "dyspnée",
        "saignement important", "confusion mentale", "fièvre très élevée"
    ]
    
    detected_red_flags = []
    # Check if any symptom matches a red flag keyword
    for symptom in symptoms_lower:
        for rf in red_flag_keywords:
            if rf in symptom or symptom in rf:
                if rf not in detected_red_flags:
                    detected_red_flags.append(rf)
                    
    # Also check against the list in medical_reference.json
    for rf in medical_data.get("red_flags", []):
        rf_lower = rf.lower()
        for symptom in symptoms_lower:
            if rf_lower in symptom or symptom in rf_lower:
                if rf not in detected_red_flags:
                    detected_red_flags.append(rf)
                    
    # Match symptoms to possible orientations
    possible_orientations = []
    symptom_map = medical_data.get("symptom_conditions", {})
    for symptom in symptoms_lower:
        for ref_symptom, conditions in symptom_map.items():
            ref_symptom_lower = ref_symptom.lower()
            if ref_symptom_lower in symptom or symptom in ref_symptom_lower:
                for condition in conditions:
                    if condition not in possible_orientations:
                        possible_orientations.append(condition)
        
    # Determine urgency level
    if detected_red_flags:
        urgency_level = "urgent"
    elif possible_orientations:
        urgency_level = "normal"
    else:
        urgency_level = "low"
        
    return {
        "possible_orientations": possible_orientations if possible_orientations else ["Orientation générale"],
        "red_flags": detected_red_flags,
        "urgency_level": urgency_level
    }

@mcp.tool()
def get_care_guidelines(condition_type: str) -> str:
    """
    Returns French guidelines string for a given condition type.
    condition_type: "respiratory" | "digestive" | "pain" | "fever" | "neurological" | "general"
    """
    guidelines = {
        "respiratory": (
            "Orientation Clinique Préliminaire - Respiratoire :\n"
            "• Repos en position assise ou semi-assise pour faciliter la respiration.\n"
            "• Aérer régulièrement la pièce.\n"
            "• En cas de toux, s'hydrater régulièrement avec de l'eau tiède.\n"
            "• Surveiller la fréquence respiratoire et l'apparition d'un sifflement.\n"
            "⚠️ Si une gêne respiratoire aiguë ou des difficultés à parler surviennent, contacter immédiatement les urgences (15)."
        ),
        "digestive": (
            "Orientation Clinique Préliminaire - Digestive :\n"
            "• Fractionner l'alimentation (repas légers, sans gras ni épices).\n"
            "• S'hydrater par petites gorgées fréquentes (eau, bouillons, tisanes).\n"
            "• Surveiller la température et l'apparition de signes de déshydratation.\n"
            "⚠️ Si des vomissements incoercibles ou une douleur abdominale vive et localisée apparaissent, consulter un médecin rapidement."
        ),
        "pain": (
            "Orientation Clinique Préliminaire - Douleur :\n"
            "• Repos dans un environnement calme.\n"
            "• Identifier la localisation et l'intensité de la douleur.\n"
            "• Éviter les efforts physiques intenses.\n"
            "⚠️ Ne pas prendre d'anti-inflammatoires sans avis médical préalable."
        ),
        "fever": (
            "Orientation Clinique Préliminaire - Fièvre :\n"
            "• Ne pas trop se couvrir (vêtements légers, pièce fraîche à 19-20°C).\n"
            "• S'hydrater régulièrement pour compenser les pertes hydriques.\n"
            "• Noter l'évolution de la température toutes les 4 à 6 heures.\n"
            "⚠️ Si la fièvre dépasse 39°C ou persiste plus de 48h, une consultation médicale est requise."
        ),
        "neurological": (
            "Orientation Clinique Préliminaire - Neurologique :\n"
            "• Repos allongé dans l'obscurité totale et le calme.\n"
            "• Éviter les écrans (téléphone, ordinateur, télévision).\n"
            "• Surveiller l'apparition de troubles visuels, de nausées ou de vertiges.\n"
            "⚠️ En cas de confusion, de perte de force ou de difficultés d'élocution, appeler immédiatement les urgences (15)."
        ),
        "general": (
            "Orientation Clinique Préliminaire - Générale :\n"
            "• Repos et réduction de l'activité physique.\n"
            "• Hydratation suffisante (1.5 à 2 litres d'eau par jour).\n"
            "• Suivi attentif de l'évolution des symptômes.\n"
            "⚠️ Consulter un médecin en cas d'aggravation ou d'absence d'amélioration."
        )
    }
    
    return guidelines.get(condition_type.lower(), guidelines["general"])

if __name__ == "__main__":
    logger.info("Starting Medical Reference MCP Server on port 8001 (SSE)...")
    mcp.run(transport="sse")
