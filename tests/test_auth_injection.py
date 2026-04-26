import unittest
import asyncio
from unittest.mock import MagicMock, patch
from langchain_core.messages import HumanMessage, AIMessage, ToolCall
from langchain_core.runnables import RunnableConfig
from agent_graph import tool_node

class TestAuthInjection(unittest.IsolatedAsyncioTestCase):
    """Verifies that user_token is correctly injected during graph execution."""

    async def test_token_injection_into_tool_args(self):
        """
        Test that tool_node correctly extracts user_token from config 
        and injects it into the arguments of the tool call.
        """
        # 1. Setup a mock tool message with a tool call
        tool_call_id = "call_123"
        mock_msg = AIMessage(
            content="",
            tool_calls=[{
                "name": "search_my_garage",
                "args": {"name": "Benz"},
                "id": tool_call_id
            }]
        )
        
        state = {"messages": [mock_msg]}
        
        # 2. Setup config with a token
        test_token = "valid-jwt-token-xyz"
        config = {
            "configurable": {
                "user_token": test_token
            }
        }
        
        # 3. Mock the tools to capture the call
        mock_tool = MagicMock()
        mock_tool.name = "search_my_garage"
        
        # Proper way to mock an async function that captures arguments
        async def mock_ainvoke(args, config=None):
            mock_tool.captured_args = args
            mock_tool.captured_config = config
            return "Tool result"
            
        mock_tool.ainvoke = mock_ainvoke
        
        with patch("agent_graph.athena_tools", [mock_tool]):
            result = await tool_node(state, config)
            
            # 4. Assertions
            self.assertTrue(hasattr(mock_tool, "captured_args"), "Tool ainvoke should have been called")
            
            passed_args = mock_tool.captured_args
            self.assertEqual(passed_args["name"], "Benz")
            # SHOULD NOT BE IN ARGS ANYMORE
            self.assertNotIn("context_id", passed_args)
            
            # SHOULD BE IN CONFIG
            passed_config = mock_tool.captured_config
            token_in_config = passed_config.get("configurable", {}).get("user_token")
            self.assertEqual(token_in_config, test_token, "Token was not found in the passed config!")
            
            # Ensure the result contains a ToolMessage
            self.assertEqual(len(result["messages"]), 1)
            self.assertEqual(result["messages"][0].tool_call_id, tool_call_id)

if __name__ == "__main__":
    unittest.main()
