

echo "================================================================="
echo "   Système Multi-Agents Médical — Orientation Clinique"
echo "================================================================="


if [ ! -f .env ]; then
    echo "Creating .env from .env.example..."
    cp .env.example .env
fi


export $(grep -v '^#' .env | xargs)


echo "1/3 Launching FastMCP Server on port 8001..."
python mcp_server/server.py &
MCP_PID=$!


sleep 2


echo "2/3 Launching FastAPI Backend on port 8000..."
cd backend
uvicorn app.api:app --host 0.0.0.0 --port 8000 --reload &
API_PID=$!
cd ..


sleep 2


echo "3/3 Launching Streamlit Frontend on port 8501..."
streamlit run frontend/app.py

kill $MCP_PID
kill $API_PID
echo "Services shut down."
