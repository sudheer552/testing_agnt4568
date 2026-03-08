import os
import uuid
import time
import asyncio
import requests
from datetime import datetime, timezone
from dateutil.parser import parse as parse_date
import traceback
from apscheduler.schedulers.background import BackgroundScheduler
from qdrant_client import QdrantClient
from qdrant_client.http import models as qmodels

from mcp import StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.client.session import ClientSession

from database import SessionLocal
from models import Page

QDRANT_HOST = os.getenv("QDRANT_HOST", "qdrant")
OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://slm:11434")

# Initialize Qdrant
qdrant_client = None
COLLECTION_NAME = "confluence_docs"

def init_qdrant():
    global qdrant_client
    print(f"Connecting to Qdrant at {QDRANT_HOST}...", flush=True)
    qdrant_client = QdrantClient(host=QDRANT_HOST, port=6333)
    # Create collection if it doesn't exist
    try:
        if not qdrant_client.collection_exists(COLLECTION_NAME):
            print(f"Creating collection {COLLECTION_NAME}...", flush=True)
            qdrant_client.create_collection(
                collection_name=COLLECTION_NAME,
                vectors_config=qmodels.VectorParams(
                    # nomic-embed-text 1.5 is 768 dimensions
                    size=768,
                    distance=qmodels.Distance.COSINE
                )
            )
            print(f"Collection {COLLECTION_NAME} created.", flush=True)
        else:
            print(f"Collection {COLLECTION_NAME} already exists.", flush=True)
    except Exception as e:
        print(f"Error checking/creating collection: {e}", flush=True)

def get_embedding(text: str) -> list[float]:
    url = f"{OLLAMA_HOST}/api/embeddings"
    data = {"model": "nomic-embed-text", "prompt": text}
    response = requests.post(url, json=data)
    if response.status_code != 200:
        raise Exception("Failed to get embedding from SLM")
    return response.json().get("embedding")

def chunk_text(text: str, chunk_size: int = 1000) -> list[str]:
    # Very basic chunker by words for demonstration
    words = text.split()
    chunks = []
    current_chunk = []
    current_len = 0
    for word in words:
        current_chunk.append(word)
        current_len += len(word) + 1
        if current_len >= chunk_size:
            chunks.append(" ".join(current_chunk))
            current_chunk = []
            current_len = 0
    if current_chunk:
        chunks.append(" ".join(current_chunk))
    return chunks

async def process_page(session: ClientSession, db, page_info: dict):
    page_id = page_info.get("id")
    title = page_info.get("title")
    space_key = page_info.get("spaceKey", "UNKNOWN")
    version = page_info.get("version", 1)
    
    # Check DB if we already have this version
    db_page = db.query(Page).filter(Page.page_id == page_id).first()
    
    # Simple check: if db_page exists and version is same, skip
    if db_page and db_page.version >= version and db_page.embedding_status == "EMBEDDED":
        return

    print(f"Ingesting page {page_id}: {title}")
    
    # Use content from search result if available, otherwise fetch it
    content = page_info.get("content", "")
    if content:
        print(f"Content found in search result for {page_id}.", flush=True)
    
    if not content:
        print(f"Content not in search result for {page_id}, fetching via 'get_page'...", flush=True)
        try:
            result = await session.call_tool("get_page", arguments={"page_id": page_id})
            content = ""
            for item in result.content:
                if hasattr(item, 'text'):
                    content += item.text
                else:
                    content += str(item)
            
            # Check if the fetched content is actually an error message
            if content.startswith("Error retrieving page:"):
                print(f"Failed to fetch content for {page_id} via get_page: {content}", flush=True)
                content = ""
        except Exception as e:
            print(f"Error calling get_page for {page_id}: {e}", flush=True)
            content = ""
    
    if not content:
        print(f"Skipping page {page_id} because no content was found.", flush=True)
        return

    try:
        chunks = chunk_text(content)
        
        for i, chunk in enumerate(chunks):
            vector = get_embedding(chunk)
            qdrant_client.upsert(
                collection_name=COLLECTION_NAME,
                points=[
                    qmodels.PointStruct(
                        id=str(uuid.uuid5(uuid.NAMESPACE_DNS, f"{page_id}_{i}")),
                        vector=vector,
                        payload={
                            "page_id": page_id,
                            "title": title,
                            "space_key": space_key,
                            "text": chunk,
                            "chunk_index": i
                        }
                    )
                ]
            )
            
        if not db_page:
            db_page = Page(page_id=page_id, space_key=space_key, title=title, version=version, last_modified=datetime.now(timezone.utc), embedding_status="EMBEDDED")
            db.add(db_page)
        else:
            db_page.version = version
            db_page.title = title
            db_page.embedding_status = "EMBEDDED"
            db_page.last_modified = datetime.now(timezone.utc)
            
        db.commit()
    except Exception as e:
        print(f"Error processing page {page_id}: {e}")
        if db_page:
            db_page.embedding_status = "FAILED"
            db.commit()

async def sync_confluence():
    print("Starting Confluence sync via MCP...")
    # Use netcat to connect to the explicit socat TCP stream exposing the MCP studio bridge
    server_params = StdioServerParameters(command="nc", args=["confluence_mcp", "8080"])
    
    db = SessionLocal()
    
    try:
        print("Opening stdio Client and connecting to MCP...", flush=True)
        async with stdio_client(server_params) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as session:
                print("Session created, initializing...", flush=True)
                await session.initialize()
                print("MCP Session initialized.", flush=True)
                
                # List available tools to verify connectivity
                tools_result = await session.list_tools()
                print(f"Available tools: {[t.name for t in tools_result.tools]}", flush=True)
                
                import json
                print("Fetching all spaces...", flush=True)
                spaces_result = await session.call_tool("get_spaces", arguments={"limit": 50})
                try:
                    spaces_data = json.loads(spaces_result.content[0].text)
                    spaces = spaces_data.get("spaces", [])
                except Exception as e:
                    print(f"Failed to parse spaces result: {e}", flush=True)
                    spaces = []

                print(f"Syncing {len(spaces)} spaces...", flush=True)
                all_pages = []
                
                for space in spaces:
                    space_key = space.get("key")
                    if not space_key:
                        continue
                    
                    print(f"Fetching latest pages for space '{space_key}'...", flush=True)
                    # Use a per-space query ordered by lastmodified to get the freshest content
                    # Since pagination is broken, we get the top 50 per space.
                    query = f'space = "{space_key}" AND type = "page" order by lastmodified desc'
                    search_result = await session.call_tool("search_pages", arguments={"query": query, "limit": 50})
                    
                    try:
                        raw_text = search_result.content[0].text
                        res_data = json.loads(raw_text)
                        
                        if isinstance(res_data, list):
                            batch_pages = res_data
                        elif isinstance(res_data, dict):
                            batch_pages = res_data.get("pages", res_data.get("results", res_data.get("value", [])))
                            if not batch_pages and "id" in res_data:
                                batch_pages = [res_data]
                        else:
                            batch_pages = []
                        
                        print(f"Received {len(batch_pages)} pages for space '{space_key}'.", flush=True)
                        all_pages.extend(batch_pages)
                    except Exception as e:
                        print(f"Could not parse search result for space {space_key}: {e}", flush=True)
                
                print(f"Total unique pages discovered: {len(all_pages)}", flush=True)
                
                # Use a dict to deduplicate pages by ID
                unique_pages = {p.get("id"): p for p in all_pages if p.get("id")}
                print(f"Processing {len(unique_pages)} unique pages...", flush=True)
                
                for page_id, page in unique_pages.items():
                    try:
                        await process_page(session, db, page)
                    except Exception as e:
                        print(f"Failed to process page {page_id}: {e}", flush=True)
                    except Exception as e:
                        p_id = page.get('id') if isinstance(page, dict) else page
                        print(f"Failed to process page {p_id}: {e}", flush=True)
                    
    except Exception as e:
        print(f"MCP sync failed: {e}", flush=True)
        traceback.print_exception(e)
    finally:
        db.close()

def run_sync_job():
    asyncio.run(sync_confluence())

if __name__ == "__main__":
    print("Starting RAG Worker...", flush=True)
    init_qdrant()
    # Run once at startup
    run_sync_job()
    
    scheduler = BackgroundScheduler()
    # Run every hour
    scheduler.add_job(run_sync_job, 'interval', minutes=60)
    scheduler.start()
    
    try:
        # Keep the main thread alive
        while True:
            time.sleep(2)
    except (KeyboardInterrupt, SystemExit):
        scheduler.shutdown()
