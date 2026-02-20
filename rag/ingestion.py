import os
from typing import List, Dict, Any
from core.chunker import smart_chunk_stream # not used directly for docs but we can use similar logic or simple chunking
from rag.vector_store import vector_store

def chunk_text(text: str, chunk_size: int = 500, overlap: int = 50) -> List[str]:
    """Simple word-based chunking for documents."""
    words = text.split()
    chunks = []
    
    if len(words) <= chunk_size:
        return [text]
        
    for i in range(0, len(words), chunk_size - overlap):
        chunk = " ".join(words[i:i + chunk_size])
        chunks.append(chunk)
        
    return chunks

def ingest_document(filename: str, content: str, source_type: str = "upload"):
    """
    Chunk the document content and add to the vector store.
    """
    chunks = chunk_text(content)
    metadatas = [{"source": filename, "type": source_type, "chunk_index": i} for i in range(len(chunks))]
    
    vector_store.add_chunks(chunks, metadatas)
    return len(chunks)
