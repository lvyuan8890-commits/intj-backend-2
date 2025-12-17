import chromadb
from app.core.database import get_chroma_client

def seed_knowledge_base():
    client = get_chroma_client()
    collection = client.get_or_create_collection(name="user_memories")
    
    # INTJ Wisdom & CBT Knowledge
    knowledge_items = [
        {
            "text": "First Principles Thinking: Break down complicated problems into basic elements and then reassemble them from the ground up.",
            "category": "mental_model",
            "source": "Aristotle / Elon Musk"
        },
        {
            "text": "Cognitive Distortion - All-or-Nothing Thinking: You see things in black and white categories. If your performance falls short of perfect, you see yourself as a total failure.",
            "category": "cbt_concept",
            "source": "David Burns"
        },
        {
            "text": "Cognitive Distortion - Catastrophizing: You exaggerate the importance of things (such as your goof-up or someone else's achievement), or you inappropriately shrink things until they appear tiny (your own desirable qualities or the other fellow's imperfections).",
            "category": "cbt_concept",
            "source": "David Burns"
        },
        {
            "text": "Strategy: Invert, always invert. Turn a situation or problem upside down. Look at it backward.",
            "category": "mental_model",
            "source": "Charlie Munger"
        },
        {
            "text": "Stoicism: We suffer more often in imagination than in reality.",
            "category": "philosophy",
            "source": "Seneca"
        }
    ]
    
    print(f"Seeding {len(knowledge_items)} knowledge items...")
    
    ids = [f"seed_{i}" for i in range(len(knowledge_items))]
    documents = [item["text"] for item in knowledge_items]
    metadatas = [{"category": item["category"], "source": item["source"], "user_id": "system"} for item in knowledge_items]
    
    collection.upsert(
        ids=ids,
        documents=documents,
        metadatas=metadatas
    )
    
    print("Knowledge Base seeded successfully.")

if __name__ == "__main__":
    seed_knowledge_base()
