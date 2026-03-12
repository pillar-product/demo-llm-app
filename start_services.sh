#!/bin/bash

# Function to kill background processes
cleanup() {
    echo "Cleaning up processes..."
    kill $STREAMLIT_PID $FASTAPI_PID 2>/dev/null
    # Don't exit the script, just return
    return 0
}

# Set up trap to call cleanup on SIGINT
trap cleanup SIGINT

# Start Streamlit in the background - port 8501
poetry run python -m streamlit run Home.py &
STREAMLIT_PID=$!

# Start FastAPI server in the background - port 8111
poetry run python server.py &
FASTAPI_PID=$!

# Wait for either process to exit
wait $STREAMLIT_PID $FASTAPI_PID
