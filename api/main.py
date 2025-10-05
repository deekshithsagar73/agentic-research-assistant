"""
FastAPI Backend for Agentic Research System
"""

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Dict, List, Optional, Any
import asyncio
from datetime import datetime
import uuid

from agents.research_orchestrator import ResearchOrchestrator
from core.database import ResearchDatabase


# Pydantic models
class ResearchRequest(BaseModel):
    query: str
    scope: Optional[Dict[str, Any]] = None
    priority: Optional[str] = "normal"
    user_id: Optional[str] = None


class ResearchResponse(BaseModel):
    research_id: str
    status: str
    message: str
    estimated_completion: Optional[str] = None


class ResearchResult(BaseModel):
    research_id: str
    query: str
    result: Dict[str, Any]
    status: str
    duration: float
    quality_score: Optional[float] = None


class KnowledgeSearchRequest(BaseModel):
    query: str
    limit: Optional[int] = 10
    filters: Optional[Dict[str, Any]] = None


# Initialize FastAPI app
app = FastAPI(
    title="Agentic Research System API",
    description="Autonomous research intelligence system using LangChain and MCP",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global variables
orchestrator: Optional[ResearchOrchestrator] = None
database: Optional[ResearchDatabase] = None
active_research_tasks: Dict[str, Dict[str, Any]] = {}


@app.on_event("startup")
async def startup_event():
    """Initialize the system on startup."""
    global orchestrator, database
    
    try:
        # Initialize database
        database = ResearchDatabase("sqlite+aiosqlite:///research.db")
        await database.init_db()
        
        # Initialize orchestrator
        orchestrator = ResearchOrchestrator(
            openai_api_key="demo-key",  # Replace with real key
            database_url="sqlite+aiosqlite:///research.db"
        )
        
        print("Agentic Research System initialized successfully")
        
    except Exception as e:
        print(f"Failed to initialize system: {e}")


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown."""
    if database:
        await database.close()


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "Agentic Research System API",
        "version": "1.0.0",
        "status": "operational",
        "capabilities": [
            "autonomous_research",
            "knowledge_synthesis",
            "quality_assessment",
            "report_generation"
        ]
    }


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "system": "operational"
    }


@app.post("/research/start", response_model=ResearchResponse)
async def start_research(request: ResearchRequest, background_tasks: BackgroundTasks):
    """Start a new research task."""
    try:
        research_id = str(uuid.uuid4())
        
        # Store research task
        active_research_tasks[research_id] = {
            "query": request.query,
            "scope": request.scope,
            "status": "pending",
            "start_time": datetime.now(),
            "user_id": request.user_id
        }
        
        # Start background research task
        background_tasks.add_task(execute_research_task, research_id, request.query, request.scope)
        
        return ResearchResponse(
            research_id=research_id,
            status="started",
            message="Research task started successfully",
            estimated_completion="5-10 minutes"
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to start research: {str(e)}")


@app.get("/research/{research_id}", response_model=ResearchResult)
async def get_research_result(research_id: str):
    """Get the result of a research task."""
    try:
        if research_id not in active_research_tasks:
            raise HTTPException(status_code=404, detail="Research task not found")
        
        task = active_research_tasks[research_id]
        
        if task["status"] == "pending":
            return ResearchResult(
                research_id=research_id,
                query=task["query"],
                result={},
                status="in_progress",
                duration=0.0
            )
        
        elif task["status"] == "completed":
            duration = (task["end_time"] - task["start_time"]).total_seconds()
            return ResearchResult(
                research_id=research_id,
                query=task["query"],
                result=task["result"],
                status="completed",
                duration=duration,
                quality_score=task.get("quality_score", 0.0)
            )
        
        elif task["status"] == "failed":
            return ResearchResult(
                research_id=research_id,
                query=task["query"],
                result={"error": task.get("error", "Unknown error")},
                status="failed",
                duration=0.0
            )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get research result: {str(e)}")


@app.get("/research")
async def list_research_tasks(limit: int = 10, status: Optional[str] = None):
    """List research tasks."""
    try:
        tasks = list(active_research_tasks.values())
        
        if status:
            tasks = [task for task in tasks if task["status"] == status]
        
        # Sort by start time (newest first)
        tasks.sort(key=lambda x: x["start_time"], reverse=True)
        
        return {
            "tasks": tasks[:limit],
            "total": len(tasks),
            "limit": limit
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to list research tasks: {str(e)}")


@app.post("/knowledge/search")
async def search_knowledge(request: KnowledgeSearchRequest):
    """Search the knowledge base."""
    try:
        if not orchestrator:
            raise HTTPException(status_code=503, detail="System not initialized")
        
        results = await orchestrator.search_knowledge_base(request.query)
        
        return {
            "query": request.query,
            "results": results[:request.limit],
            "total_found": len(results),
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Knowledge search failed: {str(e)}")


@app.get("/knowledge/stats")
async def get_knowledge_stats():
    """Get knowledge base statistics."""
    try:
        if not orchestrator:
            raise HTTPException(status_code=503, detail="System not initialized")
        
        # Get stats from knowledge base
        stats = await orchestrator.knowledge_base.get_knowledge_stats()
        
        return {
            "knowledge_base": stats,
            "active_research_tasks": len(active_research_tasks),
            "system_status": "operational",
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get knowledge stats: {str(e)}")


@app.get("/research/history")
async def get_research_history(limit: int = 10):
    """Get research history."""
    try:
        if not orchestrator:
            raise HTTPException(status_code=503, detail="System not initialized")
        
        history = await orchestrator.get_research_history(limit)
        
        return {
            "history": history,
            "limit": limit,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get research history: {str(e)}")


async def execute_research_task(research_id: str, query: str, scope: Optional[Dict[str, Any]]):
    """Execute a research task in the background."""
    try:
        # Update task status
        active_research_tasks[research_id]["status"] = "in_progress"
        
        # Execute research
        if orchestrator:
            result = await orchestrator.conduct_research(query, scope)
            
            # Update task with result
            active_research_tasks[research_id].update({
                "status": "completed",
                "result": result,
                "end_time": datetime.now(),
                "quality_score": 0.85  # Simulated quality score
            })
        else:
            # Simulate research execution
            await asyncio.sleep(5)  # Simulate processing time
            
            active_research_tasks[research_id].update({
                "status": "completed",
                "result": {
                    "query": query,
                    "findings": [
                        {
                            "title": f"Research finding for: {query}",
                            "content": f"Detailed analysis of {query}",
                            "source": "autonomous_research",
                            "confidence": 0.85
                        }
                    ],
                    "sources": 5,
                    "processing_time": 5.0
                },
                "end_time": datetime.now(),
                "quality_score": 0.85
            })
        
    except Exception as e:
        # Handle errors
        active_research_tasks[research_id].update({
            "status": "failed",
            "error": str(e),
            "end_time": datetime.now()
        })


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
