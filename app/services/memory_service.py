import chromadb
from chromadb.config import Settings
from typing import List, Dict, Any
from app.core.database import get_chroma_client

class MemoryService:
    def __init__(self):
        self.client = get_chroma_client()
        self.collection = self.client.get_or_create_collection(name="user_memories")

    def add_memory(self, user_id: str, text: str, metadata: Dict[str, Any]):
        """
        Adds a memory to the vector store with timestamp and importance.
        """
        import time
        from datetime import datetime
        
        timestamp = time.time()
        final_metadata = {
            **metadata, 
            "user_id": user_id,
            "timestamp": timestamp,
            "created_at": datetime.now().isoformat(),
            "importance": metadata.get("importance", 5) # Default importance
        }
        
        self.collection.add(
            documents=[text],
            metadatas=[final_metadata],
            ids=[f"{user_id}_{timestamp}"] 
        )

    def search_memory(self, user_id: str, query: str, limit: int = 5) -> List[Dict[str, Any]]:
        """
        Searches for relevant memories using a hybrid scoring algorithm:
        Score = w1*Similarity + w2*Recency + w3*Importance
        """
        import time
        
        # Fetch more candidates for re-ranking
        results = self.collection.query(
            query_texts=[query],
            n_results=limit * 3,
            where={"user_id": user_id},
            include=["documents", "metadatas", "distances"]
        )
        
        if not results or not results['documents']:
            return []
            
        candidates = []
        current_time = time.time()
        
        documents = results['documents'][0]
        metadatas = results['metadatas'][0]
        distances = results['distances'][0] if results['distances'] else [0.5] * len(documents)
        
        for i in range(len(documents)):
            doc = documents[i]
            meta = metadatas[i]
            dist = distances[i]
            
            # 1. Semantic Similarity Score (Normalized)
            # Chroma default distance is L2. Lower is better.
            # Simple inversion for score.
            similarity = 1 / (1 + dist)
            
            # 2. Recency Score (Time Decay)
            timestamp = meta.get('timestamp', 0)
            if isinstance(timestamp, str): # Handle legacy or malformed data
                try:
                    timestamp = float(timestamp)
                except:
                    timestamp = 0
            
            age_hours = (current_time - timestamp) / 3600
            # Decay function: drops to 0.5 after 7 days (168 hours)
            recency = 1 / (1 + (age_hours / 168))
            
            # 3. Importance Score
            importance = meta.get('importance', 5)
            if isinstance(importance, str):
                try:
                    importance = int(importance)
                except:
                    importance = 5
            importance_score = importance / 10.0 # Normalize 1-10 to 0.1-1.0
            
            # Weighted Sum
            # Weights: Similarity (0.5) + Recency (0.3) + Importance (0.2)
            final_score = (0.5 * similarity) + (0.3 * recency) + (0.2 * importance_score)
            
            candidates.append({
                "doc": doc,
                "score": final_score,
                "meta": meta
            })
            
        # Sort by score descending
        candidates.sort(key=lambda x: x['score'], reverse=True)
        
        # Return top limit candidates with details
        return candidates[:limit]

memory_service = MemoryService()
