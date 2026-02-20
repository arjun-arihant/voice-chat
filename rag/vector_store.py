import os
import json
import numpy as np
import faiss
from typing import List, Dict, Any
from sentence_transformers import SentenceTransformer
from dotenv import load_dotenv

load_dotenv()
VECTOR_DB_PATH = os.getenv("VECTOR_DB_PATH", "./data/vector_store")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")

class VectorStore:
    def __init__(self):
        self.model = SentenceTransformer(EMBEDDING_MODEL)
        self.dimension = self.model.get_sentence_embedding_dimension()
        self.index_path = os.path.join(VECTOR_DB_PATH, "index.faiss")
        self.metadata_path = os.path.join(VECTOR_DB_PATH, "metadata.json")
        
        os.makedirs(VECTOR_DB_PATH, exist_ok=True)
        
        # Load or create FAISS index
        if os.path.exists(self.index_path):
            self.index = faiss.read_index(self.index_path)
            with open(self.metadata_path, 'r') as f:
                self.metadata = json.load(f)
        else:
            self.index = faiss.IndexFlatL2(self.dimension)
            self.metadata = {}
            
    def _save(self):
        faiss.write_index(self.index, self.index_path)
        with open(self.metadata_path, 'w') as f:
            json.dump(self.metadata, f)
            
    def add_chunks(self, chunks: List[str], metadatas: List[Dict[str, Any]]):
        if not chunks:
            return
            
        embeddings = self.model.encode(chunks)
        
        start_id = self.index.ntotal
        self.index.add(np.array(embeddings).astype('float32'))
        
        for i, (chunk, meta) in enumerate(zip(chunks, metadatas)):
            self.metadata[str(start_id + i)] = {
                "text": chunk,
                "metadata": meta
            }
            
        self._save()
        
    def search(self, query: str, top_k: int = 3) -> List[Dict[str, Any]]:
        if self.index.ntotal == 0:
            return []
            
        query_vector = self.model.encode([query])
        distances, indices = self.index.search(np.array(query_vector).astype('float32'), min(top_k, self.index.ntotal))
        
        results = []
        for dist, idx in zip(distances[0], indices[0]):
            if idx != -1:
                idx_str = str(idx)
                if idx_str in self.metadata:
                    item = self.metadata[idx_str].copy()
                    item["distance"] = float(dist)
                    results.append(item)
                    
        return results

# Singleton instance
vector_store = VectorStore()
