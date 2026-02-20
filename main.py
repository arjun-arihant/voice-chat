import os
from dotenv import load_dotenv

import uvicorn
from server.app import app
from memory.conversation_store import conversation_store
from rag.vector_store import vector_store

load_dotenv()

def main():
    print("Voice Assistant Ready")
    print("Initializing components...")
    
    # Initialize Vector DB and Memory store explicitly
    _ = vector_store.metadata
    _ = conversation_store.session_id
    
    # Start the FastAPI server and WebSocket background task
    try:
        uvicorn.run(app, host="0.0.0.0", port=8001, log_level="info")
    except Exception as e:
        print(f"Error starting server: {str(e)}")

if __name__ == "__main__":
    main()
