from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, JSON
from sqlalchemy.sql import func
from database import Base

class Page(Base):
    __tablename__ = "pages"

    page_id = Column(String(255), primary_key=True, index=True)
    space_key = Column(String(255), index=True, nullable=False)
    title = Column(String(500), nullable=False)
    version = Column(Integer, nullable=False, default=1)
    last_modified = Column(DateTime(timezone=True), nullable=False)
    embedding_status = Column(String(50), default="PENDING")
