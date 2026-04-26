import os
import sys
import traceback

# Add current directory to sys.path to allow top-level imports from within src
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Optional
from langchain_core.messages import HumanMessage

from config import settings
from agent_graph import athena_graph

app = FastAPI(
    title="Athena AI Agent Service",
    description="The intelligent brain of the HotWheel ecosystem."
)

class ChatRequest(BaseModel):
    message: str
    session_id: str
    token: Optional[str] = None

class ChatResponse(BaseModel):
    reply: str
    session_id: str

@app.post("/chat", response_model=ChatResponse)
async def chat_endpoint(request: ChatRequest):
    """
    Unified chat endpoint. 
    Handles session persistence and automatic token injection.
    """
    try:
        # Pass user_token in configurable for tools to access
        config = {
            "configurable": {
                "thread_id": request.session_id,
                "user_token": request.token
            }
        }
        
        print(f"[Athena] Processing request. Session: {request.session_id}")
        
        inputs = {"messages": [HumanMessage(content=request.message)]}
        result = await athena_graph.ainvoke(inputs, config=config)
        
        # Latest AI message search & cleanup
        reply = ""
        for msg in reversed(result["messages"]):
            if msg.type == "ai" and msg.content:
                reply = msg.content.replace("<eos>", "").strip()
                if reply: break
        
        if not reply:
            reply = "I'm sorry, I couldn't generate a clear response. Please try rephrasing."

        return ChatResponse(
            reply=reply,
            session_id=request.session_id
        )

    except Exception as e:
        error_msg = str(e)
        traceback.print_exc()
        
        if "429" in error_msg or "RESOURCE_EXHAUSTED" in error_msg:
            return ChatResponse(
                reply="I've reached my daily limit for free AI responses. Please try again later!",
                session_id=request.session_id
            )
        
        raise HTTPException(status_code=500, detail=f"Agent Error: {error_msg}")

if __name__ == "__main__":
    import uvicorn
    # Use settings from config.py
    uvicorn.run(app, host=settings.host, port=settings.port)
