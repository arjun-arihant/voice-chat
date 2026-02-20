import asyncio
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from typing import List

from core.pipeline import pipeline
from stt.groq_whisper import GroqWhisperSTT

websocket_router = APIRouter()
active_connections: List[WebSocket] = []

stt = GroqWhisperSTT()

def stt_callback(text: str, is_final: bool):
    """Called when STT has new transcript."""
    # Broadcast to all connected clients
    for conn in active_connections:
        asyncio.create_task(conn.send_json({
            "type": "transcript",
            "text": text,
            "is_final": is_final
        }))
        
    if is_final and text.strip():
        # Trigger the LLM pipeline
        asyncio.create_task(pipeline.process_user_speech(text))

stt.set_callback(stt_callback)

@websocket_router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    active_connections.append(websocket)
    try:
        while True:
            # We expect audio frames (binary) from the web client for STT
            # Web client should send Float32 or Int16 arrays
            data = await websocket.receive_bytes()
            import numpy as np
            
            # Simple conversion (assuming 16kHz float32 from browser)
            audio_frame = np.frombuffer(data, dtype=np.float32)
            stt.process_frame(audio_frame)
            
    except WebSocketDisconnect:
        active_connections.remove(websocket)
