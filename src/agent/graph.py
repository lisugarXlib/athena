import os
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_openai import ChatOpenAI
from langgraph.prebuilt import tools_condition
from langgraph.checkpoint.memory import MemorySaver
from .tools import athena_tools
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from typing import Annotated, TypedDict
from langchain_core.runnables import RunnableConfig

load_dotenv()

def get_llm():
    """
    Factory function to initialize the LLM based on environment configuration.
    Supports 'google' and 'openai' (local MLX, LM Studio, etc.)
    """
    provider = os.getenv("MODEL_PROVIDER", "google").lower()
    model_name = os.getenv("LLM_MODEL", "gemini-2.0-flash") # Use 2.0 flash as default
    
    if provider == "google":
        return ChatGoogleGenerativeAI(
            model=model_name,
            google_api_key=os.getenv("GOOGLE_API_KEY"),
            temperature=0,
        )
    elif provider == "openai":
        return ChatOpenAI(
            model=model_name,
            openai_api_key=os.getenv("LLM_API_KEY", "1234"),
            base_url=os.getenv("LLM_BASE_URL", "http://127.0.0.1:9000/v1"),
            temperature=0,
        )
    else:
        raise ValueError(f"Unsupported MODEL_PROVIDER: {provider}")

def create_agent():
    """
    Creates a LangChain ReAct agent using LangGraph manually 
    to ensure config/token injection works correctly.
    """
    llm = get_llm()

    class State(TypedDict):
        messages: Annotated[list, add_messages]

    workflow = StateGraph(State)

    # Define the agent node
    async def call_model(state: State, config: RunnableConfig):
        system_msg = {
            "role": "system", 
            "content": "You are a Hot Wheels expert. ALWAYS respond in the SAME LANGUAGE as the user (e.g. Chinese). "
                       "TOOLS: You HAVE access to user collection. Use 'search_my_garage' for personal cars. "
                       "COUNTS: If asked 'how many', set 'return_only_count=True'. "
                       "FORMATTING: 1. NEVER use tables. 2. Use **[Year] Model Name** as headers. "
                       "3. Use bullet points for details (Color, Series, Qty). "
                       "Keep it clean and readable for mobile screens."
        }
        
        # 2. Prepend system message if not present
        messages = state["messages"]
        if not any(m.type == "system" for m in messages):
            from langchain_core.messages import SystemMessage
            messages = [SystemMessage(content=system_msg["content"])] + messages

        # 3. Bind and invoke
        model_with_tools = llm.bind_tools(athena_tools)
        response = await model_with_tools.ainvoke(messages, config)
        return {"messages": [response]}

    # CUSTOM TOOL NODE to ensure config injection
    from langchain_core.messages import ToolMessage

    async def tool_node(state: State, config: RunnableConfig):
        """Execute tools and MANUALLY inject the user_token."""
        # 1. Extract the token from config
        user_token = config.get("configurable", {}).get("user_token")
        
        messages = state["messages"]
        last_msg = messages[-1]
        
        # 2. Tool mapping
        tools_map = {tool.name: tool for tool in athena_tools}
        
        new_messages = []
        for call in getattr(last_msg, 'tool_calls', []):
            tool_obj = tools_map[call["name"]]
            
            # 3. MANUALLY CLONE AND INJECT Token into arguments
            # Preserve original args (like skip/limit) and add user_token
            args = dict(call["args"])
            
            # Only inject token into tools that actually have it in their signature
            # (search_my_garage and get_my_garage_summary)
            if call["name"] in ["search_my_garage", "get_my_garage_summary"]:
                args["user_token"] = user_token
            
            print(f"DEBUG: tool_node invoking {call['name']} with args: {args}")
            
            # 4. Call tool with manipulated args
            observation = await tool_obj.ainvoke(args, config=config)
            new_messages.append(ToolMessage(
                content=str(observation),
                tool_call_id=call["id"],
                name=call["name"]
            ))
            
        return {"messages": new_messages}

    workflow.add_node("agent", call_model)
    workflow.add_node("tools", tool_node)

    workflow.add_edge(START, "agent")
    workflow.add_conditional_edges("agent", tools_condition)
    workflow.add_edge("tools", "agent")

    memory = MemorySaver()
    return workflow.compile(checkpointer=memory)

# Singleton instance for the service
athena_graph = create_agent()
