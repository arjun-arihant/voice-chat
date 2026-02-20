import os
import json
import uuid
import asyncio
from datetime import datetime
from typing import List, Dict, Any

from rag.vector_store import vector_store
from llm.groq_llm import GroqLLM

MEMORY_DIR = os.getenv("VECTOR_DB_PATH", "./data/conversations").replace("vector_store", "conversations")
MAX_TOKENS_THRESHOLD = 4000  # Threshold to trigger summarization

class ConversationStore:
    def __init__(self):
        self.session_id = str(uuid.uuid4())
        self.session_file = os.path.join(MEMORY_DIR, f"{self.session_id}.json")
        self.history: List[Dict[str, str]] = []
        self.summary = ""
        
        os.makedirs(MEMORY_DIR, exist_ok=True)
        self._save()
        
    def _save(self):
        with open(self.session_file, 'w') as f:
            json.dump({
                "session_id": self.session_id,
                "timestamp": datetime.now().isoformat(),
                "summary": self.summary,
                "history": self.history
            }, f, indent=2)
            
    def add_message(self, role: str, content: str):
        self.history.append({"role": role, "content": content})
        self._save()
        
        # Async summarization if it gets too long
        if self._estimate_tokens() > MAX_TOKENS_THRESHOLD:
            asyncio.create_task(self._summarize_and_compress())
            
    def _estimate_tokens(self) -> int:
        # Rough estimate: ~4 chars per token
        total_chars = sum(len(msg["content"]) for msg in self.history)
        return total_chars // 4
        
    async def _summarize_and_compress(self):
        """
        Summarizes older messages, saves them to vector store, and truncates history.
        """
        if len(self.history) <= 4:
            return
            
        messages_to_compress = self.history[:-4] # Keep last 4
        text_to_compress = "\n".join([f"{m['role']}: {m['content']}" for m in messages_to_compress])
        
        # Simple LLM call for summarization
        llm = GroqLLM(temperature=0.3)
        prompt = [{"role": "system", "content": "Summarize the following conversation context concisely. Retain key facts and user preferences."},
                  {"role": "user", "content": text_to_compress}]
                  
        summary_chunks = []
        try:
            async for chunk in llm.generate_stream(prompt):
                summary_chunks.append(chunk)
            
            new_summary = "".join(summary_chunks)
            if self.summary:
                self.summary = f"Older Summary: {self.summary}\nNew Summary: {new_summary}"
            else:
                self.summary = new_summary
                
            # Add summary to Vector Store to recall later
            vector_store.add_chunks(
                [f"Conversation summary regarding {new_summary[:50]}...: {self.summary}"], 
                [{"source": "memory", "session_id": self.session_id}]
            )
            
            # Truncate
            self.history = self.history[-4:]
            self._save()
        except Exception as e:
            print(f"Summarization error: {e}")
            
    def get_context(self) -> List[Dict[str, str]]:
        """Returns the messages to feed into the current LLM prompt."""
        context = []
        if self.summary:
            context.append({"role": "system", "content": f"Previous conversation summary: {self.summary}"})
        context.extend(self.history)
        return context

# Singleton instance for active session
conversation_store = ConversationStore()
