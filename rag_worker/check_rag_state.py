import os
from sqlalchemy import create_engine, text
from qdrant_client import QdrantClient

# DB Config
DB_URL = os.getenv("DATABASE_URL", "mysql+pymysql://agent_user:agent_password@mysql:3306/ai_agent_db")
QDRANT_HOST = os.getenv("QDRANT_HOST", "qdrant")

def check_mysql():
    print("--- MySQL Content ---")
    try:
        engine = create_engine(DB_URL)
        with engine.connect() as conn:
            result = conn.execute(text("SELECT page_id, title, embedding_status FROM pages"))
            rows = result.fetchall()
            if not rows:
                print("No pages found in MySQL.")
            for row in rows:
                print(f"ID: {row[0]}, Title: {row[1]}, Status: {row[2]}")
    except Exception as e:
        print(f"Error checking MySQL: {e}")

def check_qdrant():
    print("\n--- Qdrant Content ---")
    try:
        client = QdrantClient(host=QDRANT_HOST, port=6333)
        collection_name = "confluence_docs"
        if not client.collection_exists(collection_name):
            print(f"Collection {collection_name} does not exist.")
            return
        
        count = client.count(collection_name).count
        print(f"Total points in {collection_name}: {count}")
        
        # Pull some samples
        scroll_result = client.scroll(collection_name=collection_name, limit=5, with_payload=True)
        points = scroll_result[0]
        for p in points:
            print(f"Point ID: {p.id}")
            print(f"Title: {p.payload.get('title')}")
            print(f"Text Snippet: {p.payload.get('text')[:100]}...")
            print("-" * 20)
    except Exception as e:
        print(f"Error checking Qdrant: {e}")

if __name__ == "__main__":
    check_mysql()
    check_qdrant()
