from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routers import users, rag
from app import models
from app.database import engine

# Automatically create tables (though alembic handles it, safe to keep or remove depending on preference; removed to rely purely on alembic)
# models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="AI Agent Framework API")

# Setup CORS for Frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # Update for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(users.router)
app.include_router(rag.router)

@app.get("/")
def read_root():
    return {"message": "Welcome to the AI Agent API"}

# Note: RAG router will be added hereafter to handle queries and LLM generation
