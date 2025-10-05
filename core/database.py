"""
Database layer for the Agentic Research System
"""

import asyncio
from typing import Dict, List, Optional, Any
from datetime import datetime
import json
from sqlalchemy import create_engine, Column, String, DateTime, Text, Integer, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.future import select

Base = declarative_base()


class ResearchSession(Base):
    """Database model for research sessions."""
    __tablename__ = "research_sessions"
    
    id = Column(String, primary_key=True)
    query = Column(Text, nullable=False)
    scope = Column(Text)  # JSON string
    status = Column(String, default="pending")
    start_time = Column(DateTime, default=datetime.utcnow)
    end_time = Column(DateTime)
    result = Column(Text)  # JSON string
    error = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)


class ResearchFinding(Base):
    """Database model for individual research findings."""
    __tablename__ = "research_findings"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(String, nullable=False)
    source_type = Column(String, nullable=False)  # web, document, api, etc.
    source_url = Column(String)
    title = Column(String)
    content = Column(Text)
    relevance_score = Column(Integer, default=0)
    confidence_score = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)


class KnowledgeEntry(Base):
    """Database model for knowledge base entries."""
    __tablename__ = "knowledge_entries"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    topic = Column(String, nullable=False)
    content = Column(Text, nullable=False)
    source = Column(String)
    tags = Column(Text)  # JSON string
    embedding = Column(Text)  # Vector embedding as JSON
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow)


class ResearchDatabase:
    """
    Database layer for managing research data and sessions.
    """
    
    def __init__(self, database_url: str):
        """
        Initialize the database connection.
        
        Args:
            database_url: Database connection URL
        """
        self.database_url = database_url
        self.engine = create_async_engine(database_url)
        self.SessionLocal = sessionmaker(
            bind=self.engine,
            class_=AsyncSession,
            expire_on_commit=False
        )
    
    async def init_db(self):
        """Initialize the database tables."""
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
    
    async def save_research_session(self, session_data: Dict[str, Any]) -> str:
        """
        Save a research session to the database.
        
        Args:
            session_data: Dictionary containing session information
            
        Returns:
            Session ID
        """
        async with self.SessionLocal() as session:
            research_session = ResearchSession(
                id=session_data["id"],
                query=session_data["query"],
                scope=json.dumps(session_data.get("scope", {})),
                status=session_data.get("status", "pending"),
                start_time=session_data.get("start_time", datetime.utcnow()),
                result=json.dumps(session_data.get("result", {})) if session_data.get("result") else None,
                error=session_data.get("error")
            )
            
            session.add(research_session)
            await session.commit()
            
            return session_data["id"]
    
    async def update_research_session(self, session_data: Dict[str, Any]) -> bool:
        """
        Update an existing research session.
        
        Args:
            session_data: Dictionary containing updated session information
            
        Returns:
            Success status
        """
        try:
            async with self.SessionLocal() as session:
                result = await session.execute(
                    select(ResearchSession).where(ResearchSession.id == session_data["id"])
                )
                research_session = result.scalar_one_or_none()
                
                if research_session:
                    research_session.status = session_data.get("status", research_session.status)
                    research_session.end_time = session_data.get("end_time")
                    research_session.result = json.dumps(session_data.get("result", {})) if session_data.get("result") else research_session.result
                    research_session.error = session_data.get("error", research_session.error)
                    
                    await session.commit()
                    return True
                
                return False
                
        except Exception as e:
            print(f"Error updating research session: {e}")
            return False
    
    async def get_research_sessions(self, limit: int = 10, status: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Get research sessions from the database.
        
        Args:
            limit: Maximum number of sessions to return
            status: Filter by status (optional)
            
        Returns:
            List of research sessions
        """
        async with self.SessionLocal() as session:
            query = select(ResearchSession).order_by(ResearchSession.created_at.desc()).limit(limit)
            
            if status:
                query = query.where(ResearchSession.status == status)
            
            result = await session.execute(query)
            sessions = result.scalars().all()
            
            return [
                {
                    "id": s.id,
                    "query": s.query,
                    "scope": json.loads(s.scope) if s.scope else {},
                    "status": s.status,
                    "start_time": s.start_time.isoformat() if s.start_time else None,
                    "end_time": s.end_time.isoformat() if s.end_time else None,
                    "result": json.loads(s.result) if s.result else None,
                    "error": s.error,
                    "created_at": s.created_at.isoformat() if s.created_at else None
                }
                for s in sessions
            ]
    
    async def save_research_finding(self, finding_data: Dict[str, Any]) -> int:
        """
        Save a research finding to the database.
        
        Args:
            finding_data: Dictionary containing finding information
            
        Returns:
            Finding ID
        """
        async with self.SessionLocal() as session:
            finding = ResearchFinding(
                session_id=finding_data["session_id"],
                source_type=finding_data["source_type"],
                source_url=finding_data.get("source_url"),
                title=finding_data.get("title"),
                content=finding_data["content"],
                relevance_score=finding_data.get("relevance_score", 0),
                confidence_score=finding_data.get("confidence_score", 0)
            )
            
            session.add(finding)
            await session.commit()
            
            return finding.id
    
    async def get_research_findings(self, session_id: str) -> List[Dict[str, Any]]:
        """
        Get research findings for a specific session.
        
        Args:
            session_id: Session ID
            
        Returns:
            List of research findings
        """
        async with self.SessionLocal() as session:
            result = await session.execute(
                select(ResearchFinding).where(ResearchFinding.session_id == session_id)
            )
            findings = result.scalars().all()
            
            return [
                {
                    "id": f.id,
                    "session_id": f.session_id,
                    "source_type": f.source_type,
                    "source_url": f.source_url,
                    "title": f.title,
                    "content": f.content,
                    "relevance_score": f.relevance_score,
                    "confidence_score": f.confidence_score,
                    "created_at": f.created_at.isoformat() if f.created_at else None
                }
                for f in findings
            ]
    
    async def save_knowledge_entry(self, entry_data: Dict[str, Any]) -> int:
        """
        Save a knowledge base entry.
        
        Args:
            entry_data: Dictionary containing entry information
            
        Returns:
            Entry ID
        """
        async with self.SessionLocal() as session:
            entry = KnowledgeEntry(
                topic=entry_data["topic"],
                content=entry_data["content"],
                source=entry_data.get("source"),
                tags=json.dumps(entry_data.get("tags", [])),
                embedding=json.dumps(entry_data.get("embedding", []))
            )
            
            session.add(entry)
            await session.commit()
            
            return entry.id
    
    async def search_knowledge_base(self, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Search the knowledge base.
        
        Args:
            query: Search query
            limit: Maximum number of results
            
        Returns:
            List of knowledge entries
        """
        async with self.SessionLocal() as session:
            # Simple text search - in production, use vector similarity
            result = await session.execute(
                select(KnowledgeEntry)
                .where(KnowledgeEntry.content.contains(query))
                .limit(limit)
            )
            entries = result.scalars().all()
            
            return [
                {
                    "id": e.id,
                    "topic": e.topic,
                    "content": e.content,
                    "source": e.source,
                    "tags": json.loads(e.tags) if e.tags else [],
                    "created_at": e.created_at.isoformat() if e.created_at else None
                }
                for e in entries
            ]
    
    async def close(self):
        """Close the database connection."""
        await self.engine.dispose()
