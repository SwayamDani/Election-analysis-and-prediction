#!/usr/bin/env python3
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
import os
from datetime import datetime
import json
from engine import OllamaRoadmapEngine

app = FastAPI(title="Political Roadmap Generator API", version="1.0.0")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows all origins
    allow_credentials=True,
    allow_methods=["*"],  # Allows all methods
    allow_headers=["*"],  # Allows all headers
)

class RoadmapRequest(BaseModel):
    party: str
    election: str  # "loksabha" or "vidhansabha"
    state: Optional[str] = None  # Required for vidhansabha, optional for loksabha

class RoadmapResponse(BaseModel):
    status: str
    message: str
    output_file: Optional[str] = None
    roadmap_data: Optional[dict] = None
    generation_summary: Optional[dict] = None
    error: Optional[str] = None

@app.get("/")
async def root():
    return {"message": "Political Roadmap Generator API", "version": "1.0.0"}

@app.post("/prompt", response_model=RoadmapResponse)
async def generate_roadmap(request: RoadmapRequest):
    """
    Generate a comprehensive political roadmap
    
    - **party**: Political party name
    - **election**: Type of election ("loksabha" or "vidhansabha")
    - **state**: State name (required for vidhansabha elections)
    """
    try:
        # Validate input
        if request.election == "vidhansabha" and not request.state:
            raise HTTPException(
                status_code=400, 
                detail="State is required for vidhansabha elections"
            )
        
        if request.election not in ["loksabha", "vidhansabha"]:
            raise HTTPException(
                status_code=400,
                detail="Election must be either 'loksabha' or 'vidhansabha'"
            )
        
        # Set default parameters
        model_name = "political-llama-3.1-8b"
        sample_file = "data/samajwadi_roadmap_text.txt"
        database = "database/enhanced_rag_analytics.db"
        base_url = "http://localhost:11434"
        temperature = 0.7
        
        # Generate output filename with today's date
        today = datetime.now().strftime("%Y%m%d")
        time = datetime.now().strftime("%H%M%S")
        
        # Sanitize party name for filename (remove/replace invalid characters)
        import re
        party_safe = re.sub(r'[<>:"/\\|?*()[\]]', '_', request.party)  # Replace invalid chars
        party_safe = re.sub(r'[_\s]+', '_', party_safe)  # Replace multiple spaces/underscores with single underscore
        party_safe = party_safe.strip('_').lower()  # Remove leading/trailing underscores and convert to lowercase
        
        output_file = f"output/{party_safe}_{today}_{time}_roadmap.txt"
        print(f"📄 Output file: {output_file}")
        
        # Ensure output directory exists
        os.makedirs("output", exist_ok=True)
        os.makedirs("database", exist_ok=True)
        
        # Check if sample file exists
        if not os.path.exists(sample_file):
            raise HTTPException(
                status_code=500,
                detail=f"Sample file not found: {sample_file}"
            )
        
        print(f"🚀 Starting roadmap generation for {request.party}")
        print(f"📊 Election: {request.election}")
        print(f"🌍 State: {request.state if request.state else 'Pan-India'}")
        
        # Initialize the engine
        engine = OllamaRoadmapEngine(
            model_name=model_name,
            sample_file=sample_file,
            db_path=database,
            temperature=temperature,
            base_url=base_url
        )
        
        # Generate comprehensive roadmap with enhanced RAG
        roadmap = engine.generate_comprehensive_roadmap(
            request.party, 
            request.election, 
            request.state
        )
        
        # Export results
        engine.export_comprehensive_roadmap(
            roadmap, 
            request.party, 
            request.election, 
            output_file
        )
        
        # Get generation summary
        generation_summary = roadmap.get("generation_summary", {})
        
        print(f"✅ Roadmap generation completed successfully")
        print(f"📄 Output saved to: {output_file}")
        
        return RoadmapResponse(
            status="success",
            message=f"Roadmap generated successfully for {request.party} {request.election}",
            output_file=output_file,
            roadmap_data=roadmap,
            generation_summary=generation_summary
        )
        
    except HTTPException:
        # Re-raise HTTP exceptions
        raise
    except Exception as e:
        print(f"❌ Error during roadmap generation: {str(e)}")
        return RoadmapResponse(
            status="error",
            message="Failed to generate roadmap",
            error=str(e)
        )

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    try:
        # Check if Ollama is running
        import requests
        response = requests.get("http://localhost:11434/api/tags", timeout=5)
        ollama_status = "running" if response.status_code == 200 else "error"
    except:
        ollama_status = "not_running"
    
    return {
        "status": "healthy",
        "ollama_status": ollama_status,
        "timestamp": datetime.now().isoformat()
    }

@app.get("/models")
async def list_models():
    """List available Ollama models"""
    try:
        import requests
        response = requests.get("http://localhost:11434/api/tags", timeout=5)
        if response.status_code == 200:
            models = response.json().get("models", [])
            return {"models": [model["name"] for model in models]}
        else:
            raise HTTPException(status_code=500, detail="Failed to fetch models from Ollama")
    except requests.exceptions.RequestException:
        raise HTTPException(status_code=500, detail="Ollama server not accessible")

if __name__ == "__main__":
    import uvicorn
    print("🚀 Starting Political Roadmap Generator API Server")
    print("📊 API Documentation: http://localhost:8000/docs")
    print("🔍 Health Check: http://localhost:8000/health")
    print("🤖 Models: http://localhost:8000/models")
    uvicorn.run(app, host="0.0.0.0", port=8000)
