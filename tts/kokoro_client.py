import os
import json
import httpx
import base64
from typing import AsyncGenerator

from dotenv import load_dotenv
from core.interrupt_manager import interrupt_manager

load_dotenv()
KOKORO_API_URL = os.getenv("KOKORO_API_URL", "http://localhost:8000")

async def generate_audio_stream(text: str, voice: str = "af_heart") -> AsyncGenerator[bytes, None]:
    """
    Streams audio chunks for a given text by calling Kokoro's SSE endpoint.
    """
    if not text.strip() or interrupt_manager.is_interrupted():
        return
        
    url = f"{KOKORO_API_URL}/generate/stream"
    payload = {
        "text": text,
        "voice": voice,
        "speed": 1.0,
        "format": "wav"
    }

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            async with client.stream("POST", url, json=payload) as response:
                if response.status_code != 200:
                    print(f"Kokoro TTS Error {response.status_code}: {await response.aread()}")
                    return
                    
                async for line in response.aiter_lines():
                    if interrupt_manager.is_interrupted():
                        break
                        
                    line = line.strip()
                    if not line.startswith("data: "):
                        continue
                        
                    data_str = line[6:]
                    try:
                        data = json.loads(data_str)
                    except json.JSONDecodeError:
                        continue
                        
                    if data.get("type") == "chunk" and "audio_base64" in data:
                        audio_bytes = base64.b64decode(data["audio_base64"])
                        yield audio_bytes
                    elif data.get("type") == "done":
                        break
    except Exception as e:
        print(f"TTS Connection Error: {e}")
