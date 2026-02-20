import asyncio
import numpy as np
import sounddevice as sd
from typing import AsyncGenerator

from core.interrupt_manager import interrupt_manager

async def play_audio_stream(audio_bytes_stream: AsyncGenerator[bytes, None], samplerate: int = 24000):
    """
    Consumes a stream of 16-bit PCM WAV bytes (from Kokoro)
    and plays them continuously using sounddevice OutputStream.
    """
    stream = sd.OutputStream(samplerate=samplerate, channels=1, dtype='int16')
    stream.start()
    
    try:
        async for audio_bytes in audio_bytes_stream:
            if interrupt_manager.is_interrupted():
                break
                
            # Convert bytes to numpy array
            # Assuming Kokoro sends standard 16-bit PCM WAV format chunks
            # We strip the 44-byte WAV header from the FIRST chunk or all?
            # Kokoro SSE chunks might be raw PCM or might contain slight headers.
            # Usually we convert from bytes -> int16 array
            if len(audio_bytes) > 44 and audio_bytes[:4] == b"RIFF":
                audio_bytes = audio_bytes[44:]
                
            audio_data = np.frombuffer(audio_bytes, dtype=np.int16)
            
            # Write to sounddevice stream (blocking call normally, but we use thread)
            await asyncio.to_thread(stream.write, audio_data)
            
    except Exception as e:
        print(f"Playback error: {e}")
    finally:
        stream.stop()
        stream.close()
