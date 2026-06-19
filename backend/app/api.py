import os
import uuid
import logging
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from langchain_core.messages import HumanMessage
from langgraph.types import Command
from dotenv import load_dotenv

# Load env variables at start
load_dotenv()

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("medical_api")

from app.graph import graph

app = FastAPI(
    title="Système Multi-Agents Médical — Orientation Clinique Préliminaire API",
    description="Academic project API. NOT a medical device."
)

# Enable CORS for Streamlit and other frontend hosts
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8501", "http://localhost:3000", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Pydantic Request Models
class StartConsultationBody(BaseModel):
    session_id: str
    patient_case: str

class ResumeBody(BaseModel):
    thread_id: str
    resume_value: dict  # {"answer": "..."} or {"treatment": "..."}

def get_consultation_status(thread_id: str) -> dict:
    """
    Helper function to inspect graph state snapshot and format response.
    Specifically checks if there is an active interrupt in the tasks list.
    """
    config = {"configurable": {"thread_id": thread_id}}
    state_snapshot = graph.get_state(config)
    
    # Check if there is an active interrupt in the tasks
    is_interrupted = False
    interrupt_data = None
    if state_snapshot.tasks:
        for task in state_snapshot.tasks:
            if task.interrupts:
                is_interrupted = True
                interrupt_data = task.interrupts[0].value
                break

    # Determine status
    if is_interrupted:
        status = "interrupted"
    elif not state_snapshot.values:
        status = "created"
    else:
        # Check if next step is empty (graph execution finished)
        if not state_snapshot.next:
            status = "completed"
        else:
            status = "running"  # graph is paused but has no active interrupts

    state_values = dict(state_snapshot.values) if state_snapshot.values else {}
    
    # Serialize messages list to prevent FastAPI validation errors
    if "messages" in state_values:
        serialized_messages = []
        for msg in state_values["messages"]:
            serialized_messages.append({
                "type": msg.type,
                "content": msg.content
            })
        state_values["messages"] = serialized_messages

    return {
        "thread_id": thread_id,
        "status": status,
        "interrupt_data": interrupt_data,
        "state": state_values
    }

@app.post("/sessions/start")
def start_session():
    """
    Generates a unique session (thread_id) for a new consultation.
    """
    session_id = str(uuid.uuid4())
    logger.info(f"Session created: {session_id}")
    return {"session_id": session_id, "status": "created"}

@app.post("/consultation/start")
def start_consultation(body: StartConsultationBody):
    """
    Starts the consultation workflow with the patient's initial clinical case.
    """
    config = {"configurable": {"thread_id": body.session_id}}
    initial_state = {
        "patient_initial_case": body.patient_case,
        "question_count": 0,
        "patient_questions": [],
        "patient_answers": [],
        "messages": [HumanMessage(content=body.patient_case)]
    }
    
    logger.info(f"Starting consultation for session: {body.session_id}")
    try:
        # Run until first interrupt or error
        graph.invoke(initial_state, config=config)
    except Exception as e:
        logger.error(f"Graph execution failed on start: {e}")
        status_data = get_consultation_status(body.session_id)
        # If it failed with a real error (no active interrupts), return error status
        if status_data["status"] != "interrupted":
            return {
                "thread_id": body.session_id,
                "status": "error",
                "message": str(e),
                "state": status_data["state"]
            }
        
    return get_consultation_status(body.session_id)

@app.post("/consultation/resume")
def resume_consultation(body: ResumeBody):
    """
    Resumes a paused consultation flow by supplying the patient's answer or the physician's treatment decisions.
    """
    config = {"configurable": {"thread_id": body.thread_id}}
    logger.info(f"Resuming consultation for thread: {body.thread_id} with data: {body.resume_value}")
    
    try:
        # Resume the graph with the provided payload
        graph.invoke(Command(resume=body.resume_value), config=config)
    except Exception as e:
        logger.error(f"Graph execution failed on resume: {e}")
        status_data = get_consultation_status(body.thread_id)
        if status_data["status"] != "interrupted":
            return {
                "thread_id": body.thread_id,
                "status": "error",
                "message": str(e),
                "state": status_data["state"]
            }
        
    return get_consultation_status(body.thread_id)

@app.get("/consultation/{thread_id}")
def get_consultation(thread_id: str):
    """
    Retrieves the current state and status of a consultation.
    """
    return get_consultation_status(thread_id)

@app.get("/consultation/{thread_id}/report")
def get_consultation_report(thread_id: str):
    """
    Retrieves the final orientation clinical report if completed.
    """
    status_data = get_consultation_status(thread_id)
    state_values = status_data.get("state", {})
    final_report = state_values.get("final_report", None)
    
    if not final_report:
        raise HTTPException(
            status_code=404, 
            detail="Le rapport final n'est pas encore disponible. La consultation doit d'abord être finalisée."
        )
        
    return {
        "thread_id": thread_id,
        "final_report": final_report,
        "status": status_data["status"]
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.api:app", host="0.0.0.0", port=8000, reload=True)
