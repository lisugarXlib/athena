import logging
from typing import Annotated, TypedDict, List, Dict, Any
from langchain_core.messages import BaseMessage, SystemMessage, ToolMessage
from langchain_core.runnables import RunnableConfig
from langgraph.graph import StateGraph, START
from langgraph.graph.message import add_messages
from langgraph.prebuilt import tools_condition
from langgraph.checkpoint.memory import MemorySaver

from tools import athena_tools
from config import settings

logger = logging.getLogger(__name__)

class AgentState(TypedDict):
    """The state of the agent graph."""
    messages: Annotated[List[BaseMessage], add_messages]

def get_llm():
    """Factory function with LAZY IMPORTS."""
    if settings.model_provider == "google":
        from langchain_google_genai import ChatGoogleGenerativeAI
        return ChatGoogleGenerativeAI(model=settings.llm_model, google_api_key=settings.google_api_key, temperature=settings.llm_temperature, streaming=True)
    elif settings.model_provider == "openai":
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(model=settings.llm_model, openai_api_key=settings.llm_api_key, base_url=settings.llm_base_url, temperature=settings.llm_temperature, streaming=True)
    else:
        raise ValueError(f"Unsupported MODEL_PROVIDER: {settings.model_provider}")

async def call_model(state: AgentState, config: RunnableConfig):
    """Invokes LLM with neutral system instructions."""
    llm = get_llm()
    messages = state["messages"]
    
    # Prepend neutral system instruction if not present
    if not any(isinstance(m, SystemMessage) for m in messages):
        messages = [SystemMessage(content=settings.athena_system_prompt)] + messages

    model_with_tools = llm.bind_tools(athena_tools)
    response = await model_with_tools.ainvoke(messages, config)
    return {"messages": [response]}

async def tool_node(state: AgentState, config: RunnableConfig):
    """Execute tools with NEUTRAL parameter injection."""
    # MAP: jwt_token -> context_id (Neutral name)
    token = config.get("configurable", {}).get("user_token")
    
    messages = state["messages"]
    last_msg = messages[-1]
    tools_map = {tool.name: tool for tool in athena_tools}
    new_messages = []
    
    for call in getattr(last_msg, 'tool_calls', []):
        tool_obj = tools_map.get(call["name"])
        if not tool_obj: continue
            
        # Use existing args from model call
        args = dict(call["args"])
        
        # Explicitly inject token into args if tool expects it
        if "user_token" in tool_obj.args:
            args["user_token"] = token
            logger.info(f"System: Injected user_token into {call['name']} (token present: {bool(token)})")
        
        logger.info(f"System: Calling {call['name']} with args: {list(args.keys())}")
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
    return workflow.compile(checkpointer=MemorySaver())

athena_graph = create_agent()
