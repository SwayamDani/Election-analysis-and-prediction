#!/usr/bin/env python3
"""
FastAPI Backend for Political Roadmap Generator
Async-powered professional political strategy generation
"""

from fastapi import FastAPI, HTTPException, BackgroundTasks, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel, validator
from typing import Optional, List, Dict, Any
import asyncio
import json
import os
import uuid
from datetime import datetime
import sqlite3
from pathlib import Path
import logging

# Import your roadmap engine
from engine import OllamaRoadmapEngine  # Assuming your file is named claude.py

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# FastAPI app initialization
app = FastAPI(
    title="Political Roadmap Generator API",
    description="Professional-grade political campaign strategy generation with real-time intelligence",
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS middleware for Next.js frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],  # Next.js default
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global storage for active connections and job status
active_connections: Dict[str, WebSocket] = {}
job_status: Dict[str, Dict] = {}
roadmap_engine: Optional[OllamaRoadmapEngine] = None

# Pydantic models
class RoadmapRequest(BaseModel):
    party_name: str
    election_type: str  # "loksabha" or "vidhansabha"
    state: Optional[str] = None
    model_name: str = "llama3.1:8b"
    professional_mode: bool = True
    tactical_mode: bool = True
    micro_targeting: bool = True
    intelligence_depth: str = "comprehensive"
    temperature: float = 0.7
    
    @validator('election_type')
    def validate_election_type(cls, v):
        if v not in ['loksabha', 'vidhansabha']:
            raise ValueError('election_type must be either "loksabha" or "vidhansabha"')
        return v
    
    @validator('state')
    def validate_state_for_vidhansabha(cls, v, values):
        if values.get('election_type') == 'vidhansabha' and not v:
            raise ValueError('state is required for vidhansabha elections')
        return v

class RoadmapResponse(BaseModel):
    job_id: str
    status: str
    message: str
    estimated_time: Optional[str] = None

class JobStatus(BaseModel):
    job_id: str
    status: str  # "queued", "processing", "completed", "failed"
    progress: int  # 0-100
    current_phase: str
    message: str
    estimated_remaining: Optional[str] = None
    created_at: datetime
    completed_at: Optional[datetime] = None
    result_file: Optional[str] = None
    error: Optional[str] = None

class AvailableModels(BaseModel):
    models: List[Dict[str, Any]]
    default_model: str
    ollama_status: str

# Startup event
@app.on_event("startup")
async def startup_event():
    """Initialize the roadmap engine and create necessary directories"""
    global roadmap_engine
    
    try:
        # Create directories
        Path("outputs").mkdir(exist_ok=True)
        Path("databases").mkdir(exist_ok=True)
        Path("samples").mkdir(exist_ok=True)
        
        # Initialize roadmap engine
        sample_file = "samples/samajwadi_roadmap_text.txt"
        if not os.path.exists(sample_file):
            logger.warning(f"Sample file {sample_file} not found. Some features may be limited.")
            sample_file = None
        
        roadmap_engine = OllamaRoadmapEngine(
            model_name="llama3.1:8b",
            sample_file=sample_file,
            db_path="databases/main_analytics.db"
        )
        
        logger.info("🚀 Political Roadmap Engine initialized successfully")
        
    except Exception as e:
        logger.error(f"❌ Failed to initialize roadmap engine: {e}")
        # Don't fail startup, but log the error

# Root endpoint
@app.get("/")
async def root():
    return {
        "message": "Political Roadmap Generator API",
        "version": "2.0.0",
        "status": "active",
        "docs": "/docs",
        "websocket": "/ws/{job_id}"
    }

# Health check
@app.get("/health")
async def health_check():
    """Health check endpoint"""
    ollama_status = "unknown"
    try:
        if roadmap_engine:
            # Try a simple model check
            response = roadmap_engine.llm.invoke("Hello")
            ollama_status = "connected" if response else "error"
    except Exception as e:
        ollama_status = f"error: {str(e)[:100]}"
    
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "ollama_status": ollama_status,
        "engine_initialized": roadmap_engine is not None
    }

# Get available models
@app.get("/models", response_model=AvailableModels)
async def get_available_models():
    """Get list of available Ollama models"""
    try:
        import requests
        response = requests.get("http://localhost:11434/api/tags", timeout=5)
        
        if response.status_code == 200:
            models_data = response.json()
            models = models_data.get("models", [])
            
            return AvailableModels(
                models=models,
                default_model="llama3.1:8b",
                ollama_status="connected"
            )
        else:
            raise HTTPException(status_code=503, detail="Ollama server not responding")
            
    except requests.exceptions.RequestException:
        raise HTTPException(status_code=503, detail="Ollama server not available")

# Generate roadmap endpoint
@app.post("/generate", response_model=RoadmapResponse)
async def generate_roadmap(request: RoadmapRequest, background_tasks: BackgroundTasks):
    """Start roadmap generation process"""
    
    if not roadmap_engine:
        raise HTTPException(status_code=500, detail="Roadmap engine not initialized")
    
    # Generate unique job ID
    job_id = str(uuid.uuid4())
    
    # Initialize job status
    job_status[job_id] = {
        "job_id": job_id,
        "status": "queued",
        "progress": 0,
        "current_phase": "Initializing",
        "message": "Job queued for processing",
        "created_at": datetime.now(),
        "request": request.dict()
    }
    
    # Add background task
    background_tasks.add_task(process_roadmap_generation, job_id, request)
    
    # Estimate time based on configuration
    estimated_time = "2-3 minutes" if request.professional_mode else "1-2 minutes"
    
    return RoadmapResponse(
        job_id=job_id,
        status="queued",
        message=f"Roadmap generation started for {request.party_name}",
        estimated_time=estimated_time
    )

# Get job status
@app.get("/status/{job_id}", response_model=JobStatus)
async def get_job_status(job_id: str):
    """Get status of a specific job"""
    
    if job_id not in job_status:
        raise HTTPException(status_code=404, detail="Job not found")
    
    status_data = job_status[job_id]
    
    return JobStatus(
        job_id=job_id,
        status=status_data["status"],
        progress=status_data["progress"],
        current_phase=status_data["current_phase"],
        message=status_data["message"],
        estimated_remaining=status_data.get("estimated_remaining"),
        created_at=status_data["created_at"],
        completed_at=status_data.get("completed_at"),
        result_file=status_data.get("result_file"),
        error=status_data.get("error")
    )

# Download result
@app.get("/download/{job_id}")
async def download_result(job_id: str):
    """Download the generated roadmap file"""
    
    if job_id not in job_status:
        raise HTTPException(status_code=404, detail="Job not found")
    
    status_data = job_status[job_id]
    
    if status_data["status"] != "completed":
        raise HTTPException(status_code=400, detail="Job not completed yet")
    
    if not status_data.get("result_file"):
        raise HTTPException(status_code=404, detail="Result file not found")
    
    file_path = status_data["result_file"]
    
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="Result file not found on disk")
    
    return FileResponse(
        path=file_path,
        filename=f"roadmap_{job_id}.txt",
        media_type="text/plain"
    )

# WebSocket for real-time updates
@app.websocket("/ws/{job_id}")
async def websocket_endpoint(websocket: WebSocket, job_id: str):
    """WebSocket endpoint for real-time job status updates"""
    
    await websocket.accept()
    active_connections[job_id] = websocket
    
    try:
        while True:
            # Send current status if job exists
            if job_id in job_status:
                status_data = job_status[job_id]
                await websocket.send_json({
                    "type": "status_update",
                    "data": status_data
                })
                
                # Close connection if job is completed or failed
                if status_data["status"] in ["completed", "failed"]:
                    break
            
            await asyncio.sleep(2)  # Update every 2 seconds
            
    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected for job {job_id}")
    finally:
        if job_id in active_connections:
            del active_connections[job_id]

# List all jobs
@app.get("/jobs")
async def list_jobs():
    """List all jobs with their current status"""
    
    jobs = []
    for job_id, status_data in job_status.items():
        jobs.append({
            "job_id": job_id,
            "status": status_data["status"],
            "party_name": status_data.get("request", {}).get("party_name", "Unknown"),
            "election_type": status_data.get("request", {}).get("election_type", "Unknown"),
            "created_at": status_data["created_at"].isoformat(),
            "progress": status_data["progress"]
        })
    
    # Sort by creation time (newest first)
    jobs.sort(key=lambda x: x["created_at"], reverse=True)
    
    return {"jobs": jobs}

# Analytics endpoint
@app.get("/analytics")
async def get_analytics():
    """Get generation analytics and statistics"""
    
    try:
        # Connect to database and get statistics
        db_path = "databases/main_analytics.db"
        
        if not os.path.exists(db_path):
            return {"message": "No analytics data available"}
        
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Get generation statistics
        cursor.execute("""
            SELECT 
                COUNT(*) as total_generations,
                COUNT(CASE WHEN status = 'Success' THEN 1 END) as successful,
                COUNT(CASE WHEN status = 'Failed' THEN 1 END) as failed,
                AVG(tokens_used) as avg_tokens,
                SUM(tokens_used) as total_tokens
            FROM generation_log
        """)
        
        stats = cursor.fetchone()
        
        # Get recent generations
        cursor.execute("""
            SELECT party, election, state, module_name, status, created_at
            FROM generation_log
            ORDER BY created_at DESC
            LIMIT 10
        """)
        
        recent = cursor.fetchall()
        
        conn.close()
        
        return {
            "statistics": {
                "total_generations": stats[0] or 0,
                "successful": stats[1] or 0,
                "failed": stats[2] or 0,
                "avg_tokens": round(stats[3] or 0, 2),
                "total_tokens": stats[4] or 0
            },
            "recent_generations": [
                {
                    "party": row[0],
                    "election": row[1],
                    "state": row[2],
                    "module": row[3],
                    "status": row[4],
                    "created_at": row[5]
                }
                for row in recent
            ]
        }
        
    except Exception as e:
        logger.error(f"Analytics error: {e}")
        return {"error": "Failed to fetch analytics data"}

# Background task for roadmap generation
async def process_roadmap_generation(job_id: str, request: RoadmapRequest):
    """Background task to process roadmap generation"""
    
    try:
        # Update status to processing
        await update_job_status(job_id, "processing", 10, "Starting data collection", "2-3 minutes")
        
        # Configure engine for this request
        engine = OllamaRoadmapEngine(
            model_name=request.model_name,
            sample_file="samples/samajwadi_roadmap_text.txt" if os.path.exists("samples/samajwadi_roadmap_text.txt") else None,
            db_path=f"databases/job_{job_id}.db",
            temperature=request.temperature
        )
        
        # Update status
        await update_job_status(job_id, "processing", 20, "Collecting real-time intelligence", "2-2.5 minutes")
        
        # Generate roadmap
        roadmap = engine.generate_comprehensive_roadmap(
            party=request.party_name,
            election=request.election_type,
            state=request.state
        )
        
        # Update status
        await update_job_status(job_id, "processing", 90, "Finalizing roadmap", "10 seconds")
        
        # Save result
        output_file = f"outputs/roadmap_{job_id}.txt"
        engine.export_comprehensive_roadmap(
            roadmap=roadmap,
            party=request.party_name,
            election=request.election_type,
            output_file=output_file
        )
        
        # Complete job
        await update_job_status(
            job_id, 
            "completed", 
            100, 
            "Roadmap generation completed successfully", 
            None,
            result_file=output_file
        )
        
    except Exception as e:
        logger.error(f"Job {job_id} failed: {e}")
        await update_job_status(
            job_id, 
            "failed", 
            0, 
            f"Generation failed: {str(e)[:200]}", 
            None,
            error=str(e)
        )

async def update_job_status(job_id: str, status: str, progress: int, message: str, 
                          estimated_remaining: Optional[str] = None, 
                          result_file: Optional[str] = None,
                          error: Optional[str] = None):
    """Update job status and notify WebSocket clients"""
    
    if job_id not in job_status:
        return
    
    job_status[job_id].update({
        "status": status,
        "progress": progress,
        "current_phase": message,
        "message": message,
        "estimated_remaining": estimated_remaining
    })
    
    if status in ["completed", "failed"]:
        job_status[job_id]["completed_at"] = datetime.now()
    
    if result_file:
        job_status[job_id]["result_file"] = result_file
    
    if error:
        job_status[job_id]["error"] = error
    
    # Notify WebSocket clients
    if job_id in active_connections:
        try:
            await active_connections[job_id].send_json({
                "type": "status_update",
                "data": job_status[job_id]
            })
        except:
            # Remove dead connection
            if job_id in active_connections:
                del active_connections[job_id]

if __name__ == "__main__":
    import uvicorn
    
    print("🚀 Starting Political Roadmap Generator API")
    print("📚 Docs available at: http://localhost:8000/docs")
    print("🔧 WebSocket endpoint: ws://localhost:8000/ws/{job_id}")
    
    uvicorn.run(
        "main:app",  # Assuming this file is named main.py
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )