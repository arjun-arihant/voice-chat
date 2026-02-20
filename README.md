# Voice Assistant

A production-ready, real-time, hybrid voice assistant system with streaming STT, LLM, and local Kokoro TTS capabilities. It features RAG over local documents, persistent memory with summarization, a tool execution framework, and a clean web GUI.

## Features
- **Real-time Voice Conversation**: Stream audio chunks asynchronously.
- **Streaming STT**: Uses Groq Whisper API (`whisper-large-v3-turbo`) with built-in voice activity detection.
- **Streaming LLM**: Uses Groq Llama 3 (`llama-3.3-70b-versatile`) with context injection and dynamic tool calling.
- **Local Kokoro TTS**: Extremely fast streaming Text-To-Speech playback using `sounddevice`.
- **Interrupt Handling**: Thread-safe global interrupt manager to abruptly stop TTS/LLM during interruptions.
- **RAG + Memory Storage**: Persistent conversational JSON storage, automatic LLM summarization, and local semantic search over PDFs/TXTs/MDs using `faiss-cpu`.
- **System Tools**: Dynamic execution of local shell commands, application openings, and directory searches.

## Setup Instructions

1. **Clone the repository.**
2. **Create and activate a Virtual Environment:**
   ```bash
   python -m venv venv
   # On Windows:
   .\venv\Scripts\Activate.ps1
   # On Unix:
   source venv/bin/activate
   ```
3. **Install Dependencies:**
   ```bash
   pip install -r requirements.txt
   ```
4. **Configure Environment Variables:**
   Rename `.env.example` to `.env` (or create one) and set up:
   ```env
   GROQ_API_KEY=your_groq_api_key_here
   KOKORO_API_URL=http://localhost:8000
   VECTOR_DB_PATH=./data/vector_store
   EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
   SEARCH_ROOT=./data
   ```
5. **Run the Application locally:**
   ```bash
   python main.py
   ```
   Navigate to `http://localhost:8001` in your browser.

## Tech Stack
- FastAPI & Uvicorn (Backend Web Server & WebSockets)
- Groq Cloud API (STT Transcription, LLM Generation)
- Kokoro (Local Streaming TTS via SSE)
- FAISS & Sentence-Transformers (Local Vector Database)
- Vanilla HTML/CSS/JS (Frontend Dashboard)
