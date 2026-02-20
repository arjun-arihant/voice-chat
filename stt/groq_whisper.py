import os
import asyncio
import io
import time
import numpy as np
import soundfile as sf
from typing import Callable, Optional
from groq import AsyncGroq
from dotenv import load_dotenv

from core.interrupt_manager import interrupt_manager

load_dotenv()
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

class GroqWhisperSTT:
    def __init__(self, sample_rate: int = 16000):
        self.client = AsyncGroq(api_key=GROQ_API_KEY)
        self.sample_rate = sample_rate
        self.buffer = np.array([], dtype=np.float32)
        self.transcript_callback: Optional[Callable[[str, bool], None]] = None
        
        self.is_speaking = False
        self.silence_start = None
        self.silence_threshold = 0.8  # seconds of silence to finalize
        self.energy_threshold = 0.01  # amplitude to detect voice
        
        self.last_transcribe_time = 0
        self.transcribe_interval = 0.5  # transcribe every 0.5s for partials

    def process_frame(self, frame: np.ndarray):
        """Accepts 20-40ms frames of audio."""
        if interrupt_manager.is_interrupted():
            # If AI is speaking and user interrupts, buffer is cleared in pipeline
            return
            
        self.buffer = np.concatenate((self.buffer, frame))
        energy = np.max(np.abs(frame))

        current_time = time.time()
        
        if energy > self.energy_threshold:
            self.is_speaking = True
            self.silence_start = None
            
            # Request partial transcript if enough time passed
            if current_time - self.last_transcribe_time > self.transcribe_interval:
                asyncio.create_task(self._transcribe(is_final=False))
                self.last_transcribe_time = current_time
        else:
            if self.is_speaking:
                if self.silence_start is None:
                    self.silence_start = current_time
                elif current_time - self.silence_start > self.silence_threshold:
                    # Finalize
                    self.is_speaking = False
                    asyncio.create_task(self._transcribe(is_final=True))
                    self.silence_start = None

    def set_callback(self, callback: Callable[[str, bool], None]):
        self.transcript_callback = callback
        
    def clear_buffer(self):
        self.buffer = np.array([], dtype=np.float32)
        self.is_speaking = False
        self.silence_start = None

    async def _transcribe(self, is_final: bool):
        if len(self.buffer) < self.sample_rate * 0.1:  # min 100ms
            return
            
        # Extract audio chunk
        audio_data = self.buffer.copy()
        
        if is_final:
            self.clear_buffer() # Reset buffer for next utterance
            
        # Convert float32 numpy array to WAV bytes
        # Provide io.BytesIO buffer
        wav_io = io.BytesIO()
        sf.write(wav_io, audio_data, self.sample_rate, format='WAV', subtype='PCM_16')
        wav_io.seek(0)
        
        try:
            # Send to Groq
            file_obj = ("audio.wav", wav_io.read(), "audio/wav")
            response = await self.client.audio.transcriptions.create(
                file=file_obj,
                model="whisper-large-v3-turbo",
                response_format="text",
                language="en",
                temperature=0.0
            ) # Returns string when response_format="text"
            
            transcript = response.strip()
            
            if self.transcript_callback and transcript:
                self.transcript_callback(transcript, is_final)
                
        except Exception as e:
            print(f"STT Error: {e}")
