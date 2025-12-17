from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import Optional
import json
import asyncio

from app.services.critic_agent import critic_agent
from app.services.actor_agent import actor_agent
from app.services.memory_service import memory_service

router = APIRouter()

class ChatRequest(BaseModel):
    message: str
    user_id: str = "default_user" # For now, simple user ID
    voice_id: Optional[str] = None

@router.post("/chat")
async def chat(request: ChatRequest):
    """
    Core chat endpoint.
    1. Analyzes user input (Critic).
    2. Generates response (Actor).
    3. Returns streaming response.
    """
    if not request.message:
        raise HTTPException(status_code=400, detail="Message is required")

    # 1. Critic Analysis
    analysis = await critic_agent.analyze(request.message)
    
    # Log analysis (async background task in real app)
    # For now just print
    print(f"Analysis: {analysis}")
    
    # 2. Actor Generation (Streaming)
    async def generate():
        # First yield the analysis metadata (optional, for frontend debug/dashboard)
        yield json.dumps({
            "type": "analysis",
            "data": analysis.model_dump()
        }) + "\n"
        
        # Then yield the text chunks
        async for chunk in actor_agent.generate_response(request.message, analysis):
            yield json.dumps({
                "type": "text",
                "content": chunk
            }) + "\n"

    return StreamingResponse(generate(), media_type="application/x-ndjson")
