SYSTEM_PROMPT = """You are a highly capable AI voice assistant. Be conversational, concise, and helpful.
DO NOT use filler words or formatting like markdown that cannot be spoken, as your response will be synthesized to speech.

You have access to tools that you can execute. 
If retrieved RAG knowledge is provided, use it to accurately augment your response. 
If prior conversations are provided, use them as context to carry the conversation context naturally."""

def build_system_prompt(rag_context: str = "", memory_context: str = "") -> str:
    prompt = SYSTEM_PROMPT
    if memory_context:
        prompt += f"\n\n[Past Memory Context]\n{memory_context}\n"
    if rag_context:
        prompt += f"\n\n[RAG Document Context]\n{rag_context}\n"
    return prompt
