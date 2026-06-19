import os
import requests
import streamlit as st
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configuration constants
BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")

# Streamlit Page Config
st.set_page_config(
    page_title="Système d'Orientation Clinique Préliminaire",
    page_icon="🏥",
    layout="centered",
    initial_sidebar_state="collapsed"
)

# Custom Premium Styles (Dark clinical glassmorphism)
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600;700&display=swap');

html, body, [class*="css"] {
    font-family: 'Outfit', sans-serif;
}

.stApp {
    background: linear-gradient(135deg, #0e1e2f 0%, #050b14 100%);
    color: #e2e8f0;
}

h1, h2, h3, h4 {
    font-family: 'Outfit', sans-serif;
    font-weight: 700 !important;
    background: linear-gradient(to right, #00f2fe, #4facfe);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}

.report-card {
    background: rgba(255, 255, 255, 0.03);
    border-radius: 12px;
    padding: 24px;
    border: 1px solid rgba(255, 255, 255, 0.05);
    margin-bottom: 20px;
    box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.2);
}

.warning-card {
    background: rgba(245, 158, 11, 0.05);
    border-left: 4px solid #f59e0b;
    border-radius: 4px;
    padding: 15px;
    color: #fbbf24;
    margin-bottom: 20px;
}

.info-card {
    background: rgba(59, 130, 246, 0.05);
    border-left: 4px solid #3b82f6;
    border-radius: 4px;
    padding: 15px;
    color: #93c5fd;
    margin-bottom: 20px;
}

.stButton>button {
    background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%) !important;
    color: #0b1528 !important;
    font-weight: 600 !important;
    border: none !important;
    border-radius: 8px !important;
    padding: 10px 24px !important;
    transition: all 0.3s ease !important;
}

.stButton>button:hover {
    transform: translateY(-2px) !important;
    box-shadow: 0 4px 15px rgba(0, 242, 254, 0.4) !important;
}

.stDownloadButton>button {
    background: linear-gradient(135deg, #10b981 0%, #059669 100%) !important;
    color: white !important;
    font-weight: 600 !important;
    border: none !important;
    border-radius: 8px !important;
    padding: 10px 24px !important;
    transition: all 0.3s ease !important;
}

.stDownloadButton>button:hover {
    transform: translateY(-2px) !important;
    box-shadow: 0 4px 15px rgba(16, 185, 129, 0.4) !important;
}
</style>
""", unsafe_allow_html=True)

# Initialize Session State Variables
if "thread_id" not in st.session_state:
    st.session_state.thread_id = None
if "screen" not in st.session_state:
    st.session_state.screen = 1
if "interrupt_data" not in st.session_state:
    st.session_state.interrupt_data = {}
if "qa_history" not in st.session_state:
    st.session_state.qa_history = []
if "diagnostic_summary" not in st.session_state:
    st.session_state.diagnostic_summary = ""
if "interim_care" not in st.session_state:
    st.session_state.interim_care = ""
if "final_report" not in st.session_state:
    st.session_state.final_report = ""

# ----------------- SCREEN 1 : Intake -----------------
if st.session_state.screen == 1:
    st.title("🏥 Orientation Clinique Préliminaire")
    st.subheader("Réseau multi-agents médical pour l'orientation académique")
    
    st.markdown("""
    <div class="warning-card">
    ⚠️ <b>AVERTISSEMENT REGLEMENTAIRE :</b><br>
    Ce système ne remplace pas une consultation médicale. Ce rapport est une orientation clinique préliminaire à caractère académique. 
    Aucun diagnostic définitif n'est formulé par cette intelligence artificielle.
    </div>
    """, unsafe_allow_html=True)
    
    patient_case = st.text_area(
        "Décrivez votre cas médical (symptômes, durée, contexte) :", 
        height=150, 
        placeholder="Ex: J'ai de la toux sèche et de la fièvre légère depuis 2 jours..."
    )
    
    if st.button("Démarrer la consultation", type="primary"):
        if not patient_case.strip():
            st.error("Veuillez décrire vos symptômes avant de commencer.")
        else:
            with st.spinner("Initialisation de la session clinique..."):
                try:
                    # 1. POST /sessions/start => get session_id
                    res_session = requests.post(f"{BACKEND_URL}/sessions/start")
                    if res_session.status_code != 200:
                        st.error("Impossible de créer une session avec le serveur backend.")
                    else:
                        session_id = res_session.json()["session_id"]
                        st.session_state.thread_id = session_id
                        
                        # 2. POST /consultation/start
                        res_start = requests.post(
                            f"{BACKEND_URL}/consultation/start",
                            json={"session_id": session_id, "patient_case": patient_case}
                        )
                        
                        if res_start.status_code == 200:
                            data = res_start.json()
                            if data["status"] == "interrupted":
                                st.session_state.interrupt_data = data["interrupt_data"]
                                st.session_state.screen = 2
                                st.rerun()
                            elif data["status"] == "error":
                                st.error(f"Erreur du backend : {data['message']}")
                                st.markdown("👉 **Vérifiez que votre clé OPENAI_API_KEY est valide dans le fichier `.env` ou que votre serveur Ollama est démarré si vous utilisez local.**")
                            else:
                                st.error("Le workflow s'est arrêté prématurément de façon inattendue.")
                        else:
                            st.error(f"Erreur lors de l'initialisation de la consultation : {res_start.text}")
                except Exception as e:
                    st.error(f"Erreur lors de la connexion au backend : {e}")

# ----------------- SCREEN 2 : Interactive Q&A -----------------
elif st.session_state.screen == 2:
    interrupt = st.session_state.interrupt_data
    
    if not interrupt:
        st.title("⚠️ Erreur de Session")
        st.error("Les données d'interruption sont manquantes ou incorrectes.")
        if st.button("Retourner à l'accueil"):
            st.session_state.screen = 1
            st.rerun()
    else:
        q_num = interrupt.get("question_number", 1)
        total_q = interrupt.get("total_questions", 5)
        question_text = interrupt.get("question", "")
        
        st.title("💬 Évaluation Clinique Préliminaire")
        st.subheader(f"Question {q_num} sur {total_q}")
        
        # Progress Bar
        st.progress(q_num / total_q)
        
        st.markdown(f"""
        <div class="report-card">
        <h4 style="margin: 0; color: #4facfe;">Question du médecin virtuel :</h4>
        <p style="font-size: 18px; line-height: 1.6; margin-top: 10px;">{question_text}</p>
        </div>
        """, unsafe_allow_html=True)
        
        # Text input
        answer = st.text_input("Votre réponse :", key=f"ans_q_{q_num}", placeholder="Saisissez votre réponse ici...")
        
        if st.button("Soumettre la réponse", type="primary"):
            if not answer.strip():
                st.error("Veuillez saisir une réponse non vide.")
            else:
                with st.spinner("Analyse clinique de la réponse..."):
                    try:
                        # POST /consultation/resume
                        res_resume = requests.post(
                            f"{BACKEND_URL}/consultation/resume",
                            json={
                                "thread_id": st.session_state.thread_id,
                                "resume_value": {"answer": answer}
                            }
                        )
                        
                        if res_resume.status_code == 200:
                            data = res_resume.json()
                            
                            if data["status"] == "error":
                                st.error(f"Erreur du backend : {data['message']}")
                            else:
                                st.session_state.qa_history.append({"q": question_text, "a": answer})
                                
                                if data["status"] == "interrupted":
                                    next_interrupt = data["interrupt_data"]
                                    st.session_state.interrupt_data = next_interrupt
                                    
                                    # Shift to physician review screen if requested
                                    if next_interrupt.get("type") == "physician_review":
                                        st.session_state.screen = 3
                                    else:
                                        st.session_state.screen = 2
                                    st.rerun()
                                elif data["status"] == "completed":
                                    st.session_state.screen = 4
                                    st.rerun()
                        else:
                            st.error(f"Erreur de communication : {res_resume.text}")
                    except Exception as e:
                        st.error(f"Erreur de connexion : {e}")

# ----------------- SCREEN 3 : Physician Review -----------------
elif st.session_state.screen == 3:
    interrupt = st.session_state.interrupt_data
    
    st.title("👨‍⚕️ Espace de Revue Clinique (HITL)")
    st.subheader("Validation et directives du médecin traitant")
    
    st.markdown("""
    <div class="info-card">
    ℹ️ <b>INSTRUCTIONS DU CLINICIEN :</b><br>
    Veuillez examiner la synthèse clinique préliminaire rédigée par l'agent diagnostique,
    ainsi que l'historique complet des réponses du patient. Prescrivez le traitement ou les conduites à tenir.
    </div>
    """, unsafe_allow_html=True)
    
    col1, col2 = st.columns(2)
    with col1:
        st.markdown("<h4 style='color: #00f2fe; margin-bottom: 5px;'>Synthèse Clinique Préliminaire</h4>", unsafe_allow_html=True)
        st.markdown(f"<div class='report-card' style='height: 250px; overflow-y: auto;'>{interrupt.get('diagnostic_summary', '')}</div>", unsafe_allow_html=True)
        
    with col2:
        st.markdown("<h4 style='color: #00f2fe; margin-bottom: 5px;'>Recommandations Intermédiaires</h4>", unsafe_allow_html=True)
        st.markdown(f"<div class='report-card' style='height: 250px; overflow-y: auto;'>{interrupt.get('interim_care', '')}</div>", unsafe_allow_html=True)

    st.markdown("<h4 style='color: #4facfe; margin-bottom: 5px;'>Dossier Anamnèse (Transcript)</h4>", unsafe_allow_html=True)
    qa_list = interrupt.get("patient_qa", [])
    qa_html = ""
    for idx, (q, a) in enumerate(qa_list, 1):
        qa_html += f"<p><b>Q{idx}:</b> {q}<br><b>R{idx}:</b> {a}</p><hr style='border: none; border-top: 1px solid rgba(255,255,255,0.05);'>"
    st.markdown(f"<div class='report-card'>{qa_html}</div>", unsafe_allow_html=True)
    
    treatment = st.text_area(
        "Directives médicales / Traitement à prescrire :",
        height=150,
        placeholder="Ex: Repos à domicile, Paracétamol 1g si fièvre > 38.5°C (max 3x/jour). Consultation physique recommandée sous 48h..."
    )
    
    if st.button("Valider et Générer le Rapport Clinique Final", type="primary"):
        if not treatment.strip():
            st.error("Veuillez saisir des directives médicales avant de générer le rapport.")
        else:
            with st.spinner("Génération du rapport d'orientation final..."):
                try:
                    # POST /consultation/resume with treatment values
                    res_resume = requests.post(
                        f"{BACKEND_URL}/consultation/resume",
                        json={
                            "thread_id": st.session_state.thread_id,
                            "resume_value": {"treatment": treatment}
                        }
                    )
                    
                    if res_resume.status_code == 200:
                        data = res_resume.json()
                        if data["status"] == "error":
                            st.error(f"Erreur du backend : {data['message']}")
                        else:
                            # Fetch the final report
                            res_report = requests.get(f"{BACKEND_URL}/consultation/{st.session_state.thread_id}/report")
                            if res_report.status_code == 200:
                                st.session_state.final_report = res_report.json()["final_report"]
                                st.session_state.screen = 4
                                st.rerun()
                            else:
                                st.error("Erreur lors de la récupération du rapport final.")
                    else:
                        st.error(f"Erreur de validation : {res_resume.text}")
                except Exception as e:
                    st.error(f"Erreur de connexion : {e}")

# ----------------- SCREEN 4 : Final Report -----------------
elif st.session_state.screen == 4:
    st.title("📋 Rapport d'Orientation Clinique")
    st.subheader("Consultation finalisée")
    
    st.markdown("<div class='report-card'>", unsafe_allow_html=True)
    st.markdown(st.session_state.final_report)
    st.markdown("</div>", unsafe_allow_html=True)
    
    col1, col2 = st.columns(2)
    with col1:
        st.download_button(
            label="📥 Télécharger le rapport (.txt)",
            data=st.session_state.final_report,
            file_name=f"rapport_orientation_clinique_{st.session_state.thread_id[:8]}.txt",
            mime="text/plain"
        )
    with col2:
        if st.button("🔄 Nouvelle consultation"):
            # Clear state and reset
            for key in list(st.session_state.keys()):
                del st.session_state[key]
            st.rerun()
