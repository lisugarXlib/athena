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
    """
    Factory function to initialize the LLM based on centralized settings.
    Uses LAZY IMPORTS to prevent unnecessary SDK initialization/credential checks.
    """
    if settings.model_provider == "google":
        from langchain_google_genai import ChatGoogleGenerativeAI
        return ChatGoogleGenerativeAI(
            model=settings.llm_model,
            google_api_key=settings.google_api_key,
            temperature=settings.llm_temperature,
        )
    elif settings.model_provider == "openai":
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(
            model=settings.llm_model,
            openai_api_key=settings.llm_api_key,
            base_url=settings.llm_base_url,
            temperature=settings.llm_temperature,
        )
    else:
        raise ValueError(f"Unsupported MODEL_PROVIDER: {settings.model_provider}")

async def call_model(state: AgentState, config: RunnableConfig):
    """Primary node that invokes the LLM using configured system prompt."""
    llm = get_llm()
    messages = state["messages"]
    
    # 1. Detect user language and prepare specific enforcement
    last_user_msg = next((m for m in reversed(messages) if m.type == "human"), None)
    if last_user_msg:
        has_chinese = any('\u4e00' <= char <= '\u9fff' for char in str(last_user_msg.content))
        lang_reminder = "CHINESE" if has_chinese else "ENGLISH"
        
        # Prepend system instruction and append language reminder
        new_messages = [SystemMessage(content=settings.athena_system_prompt)]
        new_messages += [m for m in messages if not isinstance(m, SystemMessage)]
        new_messages += [SystemMessage(content=f"REMINDER: Respond ONLY in {lang_reminder}.")]
        messages = new_messages

    # Bind tools and invoke
    model_with_tools = llm.bind_tools(athena_tools)
    response = await model_with_tools.ainvoke(messages, config)
    
    return {"messages": [response]}

async def tool_node(state: AgentState, config: RunnableConfig):
    """Execute tools with manual token injection."""
    user_token = config.get("configurable", {}).get("user_token")
    messages = state["messages"]
    last_msg = messages[-1]
    
    tools_map = {tool.name: tool for tool in athena_tools}
    new_messages = []
    
    for call in getattr(last_msg, 'tool_calls', []):
        tool_obj = tools_map.get(call["name"])
        if not tool_obj: continue
            
        # 3. MANUALLY CLONE AND INJECT Token into arguments
        # We take the "hammer" approach: always inject if available to ensure 
        # zero failure rate across different tool types and mocks.
        args = dict(call["args"])
        args["user_token"] = user_token

        logger.info(f"DEBUG: tool_node invoking {call['name']} (Token present: {bool(user_token)})")

        # 4. Call tool with manipulated args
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
