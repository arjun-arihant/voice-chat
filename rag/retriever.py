from rag.vector_store import vector_store

def get_rag_context(query: str, top_k: int = 3) -> str:
    """
    Retrieve top_k relevant chunks and format them as context.
    """
    results = vector_store.search(query, top_k=top_k)
    
    if not results:
        return ""
        
    context_str = "Relevant Document Excerpts:\n"
    for item in results:
        source = item['metadata'].get('source', 'Unknown')
        text = item['text']
        context_str += f"- [Source: {source}]: {text}\n"
        
    return context_str
