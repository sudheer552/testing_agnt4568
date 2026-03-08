from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
import json
from sqlalchemy.orm import Session
from datetime import datetime
from qdrant_client import QdrantClient
import httpx
import os
import traceback

from app import schemas, models
from app.database import get_db
from app.routers.users import get_current_user

router = APIRouter(prefix="/rag", tags=["rag"])

QDRANT_HOST = os.getenv("QDRANT_HOST", "qdrant")
OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://slm:11434")

# Initialize Qdrant Client (you might want to instantiate once in production, here it's simple)
try:
    qdrant_client = QdrantClient(host=QDRANT_HOST, port=6333)
except Exception as e:
    qdrant_client = None

async def get_embedding(text: str) -> list[float]:
    url = f"{OLLAMA_HOST}/api/embeddings"
    data = {"model": "nomic-embed-text", "prompt": text}
    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.post(url, json=data)
        if response.status_code != 200:
            raise HTTPException(status_code=500, detail="Failed to generate embedding")
        return response.json().get("embedding")

async def generate_answer_stream(prompt: str, context: str):
    # Use Ollama for streaming completions
    url = f"{OLLAMA_HOST}/api/generate"
    
    # Strict prompt to restrict answers to Confluence context only
    system_instruction = (
        "You are a Confluence Documentation Assistant. Your ONLY source of information is the provided context below. "
        "Strictly adhere to these rules:\n"
        "1. Use ONLY the provided context to answer the question.\n"
        "2. If the answer is NOT in the context, say exactly: \"I'm sorry, I don't have information on that in the available Confluence documents.\"\n"
        "3. Do NOT use any external knowledge or common sense that isn't explicitly in the context.\n"
        "4. Be concise and professional.\n"
    )
    
    full_prompt = f"{system_instruction}\n---\nCONTEXT:\n{context}\n---\nQUESTION: {prompt}\n\nANSWER:"
    
    data = {
        "model": "llama3.2",
        "prompt": full_prompt,
        "stream": True
    }
    
    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            async with client.stream("POST", url, json=data) as response:
                if response.status_code != 200:
                     yield f"data: {json.dumps({'error': 'Failed to generate answer'})}\n\n"
                     return

                async for line in response.aiter_lines():
                    if line:
                        chunk = json.loads(line)
                        if "response" in chunk:
                            yield f"data: {json.dumps({'text': chunk['response']})}\n\n"
                        if chunk.get("done"):
                            break
    except Exception as e:
        yield f"data: {json.dumps({'error': str(e)})}\n\n"

@router.post("/query")
async def query_rag(request: schemas.QueryRequest, current_user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    # Update last_activity
    current_user.last_activity = datetime.utcnow()
    db.commit()

    if not qdrant_client:
        raise HTTPException(status_code=503, detail="Vector Database unavailable")

    try:
        # 1. Embed user query
        query_vector = await get_embedding(request.query_text)

        # 2. Retrieve top-k chunks
        collection_name = "confluence_docs"
        print(f"Searching Qdrant for query: {request.query_text}")
        search_result = qdrant_client.query_points(
            collection_name=collection_name,
            query=query_vector,
            limit=10 # Increase limit to find more potential matches
        ).points
        
        print(f"Query returned {len(search_result)} points.")
        
        # Format the context from chunks
        contexts = []
        sources = []
        for hit in search_result:
            if hit.payload:
                print(f"Hit: {hit.payload.get('title')} (ID: {hit.payload.get('page_id')}), Match Score: {hit.score:.4f}")
                contexts.append(hit.payload.get("text", ""))
                # Deduplicate sources based on page_id
                if not any(s['page_id'] == hit.payload.get('page_id') for s in sources):
                    sources.append({
                        "page_id": hit.payload.get("page_id"),
                        "title": hit.payload.get("title")
                    })
        
        # If we found nothing, let's try a very basic "match all" or just log it
        if not contexts:
            print("No contexts found for query vector.")

        combined_context = "\n\n---\n\n".join(contexts)

        # 3. Save Query History (asynchronously or before streaming)
        history = models.QueryHistory(
            user_id=current_user.id,
            query_text=request.query_text,
            retrieved_pages=sources
        )
        db.add(history)
        db.commit()

        # 4. Stream response
        async def stream_generator():
            # First send sources
            yield f"data: {json.dumps({'sources': sources})}\n\n"
            # Then stream the answer
            async for chunk in generate_answer_stream(request.query_text, combined_context):
                yield chunk

        return StreamingResponse(stream_generator(), media_type="text/event-stream")

    except Exception as e:
        print(f"RAG Error: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail="Internal Server Error during RAG query.")
