import os
import asyncio
from core.interrupt_manager import interrupt_manager
from core.chunker import smart_chunk_stream
from llm.groq_llm import GroqLLM
from tts.kokoro_client import generate_audio_stream
from memory.conversation_store import conversation_store
from rag.retriever import get_rag_context
from tts.kokoro_client import generate_audio_stream
from llm.prompts import build_system_prompt
from audio.playback import play_audio_stream # to be implemented
from tools.system_tools import * # necessary for registration

class VoicePipeline:
    def __init__(self):
        self.llm = GroqLLM()
        self.is_processing = False

    async def process_user_speech(self, text: str):
        if not text.strip() or self.is_processing:
            return
            
        print(f"User: {text}")
        self.is_processing = True
        interrupt_manager.clear_interrupt()
        
        # 1. Update Memory
        conversation_store.add_message("user", text)
        
        # 2. Retrieve RAG Context
        rag_context = get_rag_context(text)
        
        # 3. Build Messages
        sys_prompt = build_system_prompt(rag_context=rag_context)
        messages = [{"role": "system", "content": sys_prompt}]
        messages.extend(conversation_store.get_context())
        
        # 4. Generate LLM Stream
        llm_stream = self.llm.generate_stream(messages)
        
        # 5. Smart Chunker -> 6. TTS Streaming -> 7. Playback (concurrently)
        chunk_stream = smart_chunk_stream(llm_stream)
        
        assistant_full_reply = ""
        
        try:
            async for sentence in chunk_stream:
                if interrupt_manager.is_interrupted():
                    print("\n[Pipeline Interrupted]")
                    break
                    
                print(f"Assistant (chunk): {sentence}")
                assistant_full_reply += sentence + " "
                
                # Send sentence to Kokoro and immediately play it
                audio_stream = generate_audio_stream(sentence)
                await play_audio_stream(audio_stream)
                
        except Exception as e:
            print(f"Pipeline error: {e}")
        finally:
            if assistant_full_reply.strip():
                conversation_store.add_message("assistant", assistant_full_reply.strip())
            self.is_processing = False

pipeline = VoicePipeline()
