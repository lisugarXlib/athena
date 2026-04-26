import os
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Optional
from dotenv import load_dotenv

load_dotenv()

app = FastAPI(title="Athena AI Agent Service")

class ChatRequest(BaseModel):
    message: str
    session_id: str
    user_id: Optional[str] = None
    token: Optional[str] = None

class ChatResponse(BaseModel):
    reply: str
    session_id: str

@app.get("/health")
def health_check():
    return {"status": "online", "service": "athena"}

from src.agent.graph import athena_graph
from langchain_core.messages import HumanMessage

@app.post("/chat", response_model=ChatResponse)
async def chat_endpoint(request: ChatRequest):
    try:
        # Pass user_token in configurable for tools to access
        config = {
            "configurable": {
                "thread_id": request.session_id,
                "user_token": request.token
            }
        }
        
        print(f"[Athena] Request received. Session: {request.session_id}, Token present: {bool(request.token)}")
        
        inputs = {"messages": [HumanMessage(content=request.message)]}
        result = await athena_graph.ainvoke(inputs, config=config)
        
        # We need to find the latest AI message that contains text
        # and clean up any potential <eos> tokens from local MLX servers
        reply = ""
        for msg in reversed(result["messages"]):
            if msg.type == "ai" and msg.content:
                reply = msg.content.replace("<eos>", "").strip()
                if reply: break
        
        if not reply:
            reply = "I'm sorry, I couldn't generate a clear response. Could you try rephrasing?"

        return ChatResponse(
            reply=reply,
            session_id=request.session_id
        )
    except Exception as e:
        import traceback
        traceback.print_exc()
        
        error_msg = str(e)
        if "429" in error_msg or "RESOURCE_EXHAUSTED" in error_msg:
            return ChatResponse(
                reply="I've reached my daily limit for free AI responses. Please try again in a little while!",
                session_id=request.session_id
            )
            
        raise HTTPException(status_code=500, detail=error_msg)

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8001))
    uvicorn.run(app, host="0.0.0.0", port=port)
