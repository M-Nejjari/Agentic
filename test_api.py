import os
import httpx


BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")

def run_test():
    print("================================================================")
    print("   TESTING CLINICAL ORIENTATION FLOW (test_api.py)             ")
    print("================================================================")
    
    print("\n[1/5] Initializing session via POST /sessions/start...")
    with httpx.Client(timeout=30.0) as client:
        res = client.post(f"{BACKEND_URL}/sessions/start")
        if res.status_code != 200:
            print(f"FAIL: Sessions start failed: {res.text}")
            return
        data = res.json()
        thread_id = data["session_id"]
        print(f"Session started successfully. Thread ID: {thread_id}")

        print("\n[2/5] Starting consultation via POST /consultation/start...")
        patient_case = "J'ai de la fièvre et de la toux depuis 2 jours"
        res = client.post(
            f"{BACKEND_URL}/consultation/start",
            json={"session_id": thread_id, "patient_case": patient_case}
        )
        if res.status_code != 200:
            print(f"FAIL: Consultation start failed: {res.text}")
            return
        
        data = res.json()
        print(f"Consultation Response Status: {data['status']}")
        
        if data["status"] != "interrupted":
            error_msg = data.get("message", "No detailed error message provided")
            print(f"FAIL: Expected graph status 'interrupted' but got '{data['status']}'. Message: {error_msg}")
            return
        
        interrupt_data = data["interrupt_data"]
        print(f"Question {interrupt_data.get('question_number')}/{interrupt_data.get('total_questions')}")
        print(f"Question generated: {interrupt_data.get('question')}")


        mock_answers = [
            "La fièvre a commencé il y a 2 jours, la toux est apparue hier.",  
            "La gêne est au niveau de la poitrine, intensité moyenne 5/10, toux grasse.", 
            "J'ai un peu de nez bouché et des maux de tête, pas de nausées ni vomissements.", 
            "Pas d'antécédents importants. Je ne prends aucun médicament régulier.", 
            "Je travaille dans un bureau, pas de voyage récent hors d'Europe.", 
        ]
        
        current_interrupt = interrupt_data
        for idx in range(5):
            print(f"\n[3/5] Answering Question {idx+1}/5...")
            ans = mock_answers[idx]
            print(f"Simulating patient answer: {ans}")
            
            res = client.post(
                f"{BACKEND_URL}/consultation/resume",
                json={
                    "thread_id": thread_id,
                    "resume_value": {"answer": ans}
                }
            )
            if res.status_code != 200:
                print(f"FAIL: Answer submission failed: {res.text}")
                return
                
            data = res.json()
            print(f"Response Status: {data['status']}")
            
            if idx < 4:
                
                if data["status"] != "interrupted":
                    print(f"FAIL: Expected 'interrupted' status but got '{data['status']}'")
                    return
                current_interrupt = data["interrupt_data"]
                print(f"Next Question {current_interrupt.get('question_number')}/{current_interrupt.get('total_questions')}")
                print(f"Question text: {current_interrupt.get('question')}")
            else:
                
                if data["status"] != "interrupted":
                    print(f"FAIL: Expected 'interrupted' status for physician review, got '{data['status']}'")
                    return
                current_interrupt = data["interrupt_data"]
                if current_interrupt.get("type") != "physician_review":
                    print(f"FAIL: Expected 'physician_review' interrupt type, got '{current_interrupt.get('type')}'")
                    return
                print("\nAll 5 patient questions answered. Clinical synthesis generated successfully.")
                print(f"--- SYNTHÈSE CLINIQUE PRÉLIMINAIRE ---")
                print(current_interrupt.get("diagnostic_summary"))
                print(f"--- RECOMMANDATIONS DE SOINS ---")
                print(current_interrupt.get("interim_care"))


        print("\n[4/5] Submitting Physician Treatment via POST /consultation/resume...")
        treatment = "Repos, hydratation régulière (1.5-2L d'eau par jour). Prendre du Paracétamol 1g si la fièvre dépasse 38.5°C (max 3g par jour, espacé de 6h). Si les symptômes persistent plus de 5 jours ou s'aggravent sous 48h, consulter un médecin généraliste."
        res = client.post(
            f"{BACKEND_URL}/consultation/resume",
            json={
                "thread_id": thread_id,
                "resume_value": {"treatment": treatment}
            }
        )
        if res.status_code != 200:
            print(f"FAIL: Physician validation failed: {res.text}")
            return
            
        data = res.json()
        print(f"Response Status: {data['status']}")
        if data["status"] != "completed":
            print(f"FAIL: Expected 'completed' status, got '{data['status']}'")
            return

        print("\n[5/5] Fetching final clinical report via GET /consultation/{id}/report...")
        res = client.get(f"{BACKEND_URL}/consultation/{thread_id}/report")
        if res.status_code != 200:
            print(f"FAIL: Could not retrieve report: {res.text}")
            return
            
        report_data = res.json()
        report_text = report_data["final_report"]
        
        print("\n" + "="*80)
        print("                   RAPPORT D'ORIENTATION CLINIQUE PRÉLIMINAIRE                  ")
        print("="*80)
        print(report_text)
        print("="*80 + "\n")
        
        assert "diagnostic définitif" not in report_text.lower(), "FAIL: The term 'diagnostic définitif' was found in the report."
        assert "⚠️ AVERTISSEMENT: Ce système ne remplace pas une consultation médicale" in report_text, "FAIL: Ethical disclaimer missing or incorrect."
        print("SUCCESS: Full end-to-end integration test succeeded and disclaimers are verified.")

if __name__ == "__main__":
    run_test()
