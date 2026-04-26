import os
import uuid
import logging
from typing import Annotated, TypedDict, List, Dict, Any, Union
from dotenv import load_dotenv

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_openai import ChatOpenAI
from langchain_core.messages import BaseMessage, SystemMessage, ToolMessage
from langchain_core.runnables import RunnableConfig
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import tools_condition
from langgraph.checkpoint.memory import MemorySaver

from .tools import athena_tools

# Load environment variables
load_dotenv()

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class AgentState(TypedDict):
    """The state of the agent graph."""
    messages: Annotated[List[BaseMessage], add_messages]

def get_llm():
    """
    Factory function to initialize the LLM based on environment configuration.
    Supports 'google' and 'openai' (local MLX, LM Studio, etc.)
    """
    provider = os.getenv("MODEL_PROVIDER", "google").lower()
    
    if provider == "google":
        model_name = os.getenv("LLM_MODEL", "gemini-2.0-flash")
        return ChatGoogleGenerativeAI(
            model=model_name,
            google_api_key=os.getenv("GOOGLE_API_KEY"),
            temperature=float(os.getenv("LLM_TEMPERATURE", "0")),
        )
    elif provider == "openai":
        model_name = os.getenv("LLM_MODEL", "local-mlx-model")
        return ChatOpenAI(
            model=model_name,
            openai_api_key=os.getenv("LLM_API_KEY", "not-needed"),
            base_url=os.getenv("LLM_BASE_URL", "http://127.0.0.1:9000/v1"),
            temperature=float(os.getenv("LLM_TEMPERATURE", "0")),
        )
    else:
        raise ValueError(f"Unsupported MODEL_PROVIDER: {provider}")

async def call_model(state: AgentState, config: RunnableConfig):
    # 0. Initialize LLM
    llm = get_llm()
    
    # 1. Prepare base system instruction
    system_instruction = (
        "You are a professional Hot Wheels database expert. "
        "LANGUAGE RULE: You MUST detect the user's language and respond ONLY in that language. "
        "If asked in English, your entire reply must be English. "
        "If asked in Chinese, your entire reply must be Chinese. "
        "TOOLS: Use 'search_my_garage' for private collection. "
        "COUNTS: Use 'return_only_count=True' for 'how many' style questions. "
        "UI: Use **[Year] Model Name** headers and bullet points. NO TABLES."
    )
    
    messages = state["messages"]
    
    # 2. Add language-specific enforcement message
    last_user_msg = next((m for m in reversed(messages) if m.type == "human"), None)
    if last_user_msg:
        # Detect if English (simple check for Latin characters vs Chinese)
        has_chinese = any('\u4e00' <= char <= '\u9fff' for char in str(last_user_msg.content))
        lang_reminder = "Please respond in CHINESE." if has_chinese else "Please respond in ENGLISH."
        messages = messages + [SystemMessage(content=f"REMINDER: {lang_reminder}")]

    # Prepend primary system message
    if not any(isinstance(m, SystemMessage) for m in messages):
        messages = [SystemMessage(content=system_instruction)] + messages

    # Bind and invoke
    model_with_tools = llm.bind_tools(athena_tools)
    response = await model_with_tools.ainvoke(messages, config)
    
    return {"messages": [response]}

async def tool_node(state: AgentState, config: RunnableConfig):
    """Execute tools and manually inject the user_token from config."""
    user_token = config.get("configurable", {}).get("user_token")
    
    messages = state["messages"]
    last_msg = messages[-1]
    
    # Tool mapping for fast lookup
    tools_map = {tool.name: tool for tool in athena_tools}
    
    new_messages = []
    for call in getattr(last_msg, 'tool_calls', []):
        tool_obj = tools_map.get(call["name"])
        if not tool_obj:
            continue
            
        # MANUALLY INJECT user_token into arguments
        # We clone the args to avoid mutating the original message state
        args = dict(call["args"])
        
        # We pass user_token to every tool that might need it
        # The tool itself decides whether to use it
        args["user_token"] = user_token
        
        logger.info(f"Invoking tool {call['name']} with manual token injection.")
        
        observation = await tool_obj.ainvoke(args, config=config)
        
        new_messages.append(ToolMessage(
            content=str(observation),
            tool_call_id=call["id"],
            name=call["name"]
        ))
        
    return {"messages": new_messages}

def create_agent():
    """Compiles the LangGraph workflow."""
    workflow = StateGraph(AgentState)

    workflow.add_node("agent", call_model)
    workflow.add_node("tools", tool_node)

    workflow.add_edge(START, "agent")
    workflow.add_conditional_edges("agent", tools_condition)
    workflow.add_edge("tools", "agent")

    # Use in-memory checkpointer for session persistence
    checkpointer = MemorySaver()
    return workflow.compile(checkpointer=checkpointer)

# Singleton instance exported for the FastAPI app
athena_graph = create_agent()
