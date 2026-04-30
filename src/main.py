import os
import sys
import traceback

# Add current directory to sys.path to allow top-level imports from within src
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

import json
from pydantic import BaseModel
from typing import List, Optional
from langchain_core.messages import HumanMessage, BaseMessage

from config import settings
from agent_graph import athena_graph

app = FastAPI(
    title="Athena AI Agent Service",
    description="The intelligent brain of the HotWheel ecosystem."
)

# Configure CORS
origins = []

# Add origins from environment variable (comma separated)
env_origins = os.getenv("CORS_ORIGINS", "")
if env_origins:
    origins.extend([origin.strip() for origin in env_origins.split(",") if origin.strip()])
else:
    # Safe defaults for local development
    origins = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ChatRequest(BaseModel):
    message: str
    session_id: str
    token: Optional[str] = None

class ChatResponse(BaseModel):
    reply: str
    session_id: str

@app.websocket("/ws/chat")
async def websocket_chat_endpoint(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            data = await websocket.receive_text()
            request_data = json.loads(data)
            
            message = request_data.get("message")
            session_id = request_data.get("session_id")
            token = request_data.get("token")

            if not message or not session_id:
                await websocket.send_json({"error": "Missing message or session_id"})
                continue

            config = {
                "configurable": {
                    "thread_id": session_id,
                    "user_token": token
                }
            }
            
            inputs = {"messages": [HumanMessage(content=message)]}
            
            # Start streaming from the graph
            # We use 'messages' stream mode to get chunks
            async for chunk, metadata in athena_graph.astream(
                inputs, 
                config=config, 
                stream_mode="messages"
            ):
                # Robust identification of AI message chunks
                is_ai = getattr(chunk, 'type', None) == "ai" or "AIMessage" in str(type(chunk))
                
                if is_ai and hasattr(chunk, 'content'):
                    # Send each content chunk to the frontend
                    if chunk.content:
                        await websocket.send_json({
                            "type": "content",
                            "content": chunk.content,
                            "session_id": session_id
                        })
            
            # Signal the end of the stream
            await websocket.send_json({
                "type": "end",
                "session_id": session_id
            })

    except WebSocketDisconnect:
        pass
    except Exception as e:
        traceback.print_exc()
        await websocket.send_json({"error": str(e)})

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
