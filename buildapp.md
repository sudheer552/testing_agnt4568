Build a full-stack AI agent system with the following specifications:

1️⃣ **Architecture**
- Frontend: React/Next.js for user login, queries, and results display
- Backend: FastAPI (Python) for:
  - Authentication (signup, login)
  - User activity tracking (last_login, last_activity)
  - Query endpoint that triggers RAG retrieval
- RAG Worker (Python) that:
  - Fetches content from **existing Confluence spaces** via MCP API or REST API
  - Chunks content into 500–1000 token pieces
  - Generates embeddings using SLM/LLaMA
  - Stores embeddings in vector DB (Qdrant)
  - Updates metadata in MySQL (page_id, space_key, version, last_modified, embedding_status)
  - Supports incremental updates (update only changed pages)
- Databases:
  - MySQL for users, page metadata, query history
  - Qdrant for vector embeddings
- Docker Compose setup for all services (frontend, backend, MySQL, vector DB, RAG worker, SLM)

2️⃣ **Authentication & User Tracking**
- Local user database (MySQL)
  - Fields: username/email, hashed password, last_login timestamp, last_activity timestamp
- API endpoints:
  - POST /signup
  - POST /login
  - GET /current_user
- Update last_login on login
- Update last_activity whenever user makes a query

3️⃣ **RAG (Retrieval-Augmented Generation)**
- Use SLM/LLaMA as the LLM
- LLM is used **only once per query**
- Process:
  1. Retrieve top-k relevant chunks from vector DB
  2. Pass chunks to LLM
  3. Return generated answer
- Chunking and embedding handled by worker
- Metadata stored in MySQL; embeddings stored in Qdrant

4️⃣ **Confluence Integration**
- Connect to your **existing Confluence spaces** via MCP server or REST API with API token
- Fetch pages, attachments
- Transform HTML to plain text or markdown
- Track page version and last_modified timestamp
- Incremental sync: only re-embed updated pages
- Store metadata in MySQL

5️⃣ **RAG Worker Details**
- Written in Python
- Periodically fetches content (cron/loop) or triggered by webhook
- Generates embeddings with SLM/LLaMA
- Stores embeddings in Qdrant
- Updates MySQL metadata
- Handles deleted pages
- Logs errors, retries failed embeddings

6️⃣ **Docker Compose Services**
- mysql: MySQL 8
- qdrant: Qdrant vector DB
- slm: Local SLM container for LLaMA
- backend: FastAPI
- frontend: React/Next.js
- rag_worker: Python worker
- All services wired via environment variables

7️⃣ **Database Schema**
- Users table: id, username/email, password_hash, last_login, last_activity
- Pages table: page_id, space_key, title, version, last_modified, embedding_status
- Query history table: user_id, query_text, timestamp, retrieved_pages

8️⃣ **Extras**
- Logging for ingestion, embeddings, and query handling
- Error handling and retries for failed Confluence fetch or embedding
- Optional: webhook integration for near real-time page updates

**Deliverables**
- Backend + frontend project code
- RAG worker code
- SQLAlchemy models + Alembic migrations
- Docker Compose file for all services
- Confluence ingestion scripts (incremental only)
- Example queries demonstrating RAG workflow