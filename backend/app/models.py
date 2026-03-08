from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, JSON
from sqlalchemy.sql import func
from app.database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(255), unique=True, index=True, nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    last_login = Column(DateTime(timezone=True), nullable=True)
    last_activity = Column(DateTime(timezone=True), nullable=True)

class Page(Base):
    __tablename__ = "pages"

    page_id = Column(String(255), primary_key=True, index=True) # Confluence page id (can be string)
    space_key = Column(String(255), index=True, nullable=False)
    title = Column(String(500), nullable=False)
    version = Column(Integer, nullable=False, default=1)
    last_modified = Column(DateTime(timezone=True), nullable=False)
    embedding_status = Column(String(50), default="PENDING") # PENDING, EMBEDDED, FAILED
    
class QueryHistory(Base):
    __tablename__ = "query_history"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    query_text = Column(Text, nullable=False)
    timestamp = Column(DateTime(timezone=True), server_default=func.now())
    retrieved_pages = Column(JSON, nullable=True) # Store metadata about the pages used for context
