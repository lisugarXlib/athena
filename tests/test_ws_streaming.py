import unittest
import json
from fastapi.testclient import TestClient
from main import app
from unittest.mock import patch, AsyncMock, MagicMock
from langchain_core.messages import AIMessageChunk

class TestWebSocketStreaming(unittest.TestCase):
    """Tests the full WebSocket streaming logic."""

    @patch("main.athena_graph")
    def test_websocket_streaming_flow(self, mock_graph):
        """Verify that chunks are streamed back to the client."""
        # Setup mock stream
        async def mock_astream(*args, **kwargs):
            # Simulate streaming two chunks
            yield AIMessageChunk(content="Hello"), {"metadata": "test"}
            yield AIMessageChunk(content=" world"), {"metadata": "test"}

        mock_graph.astream = mock_astream
        
        client = TestClient(app)
        with client.websocket_connect("/ws/chat") as websocket:
            # Send message
            websocket.send_json({
                "message": "hi",
                "session_id": "test-session",
                "token": "fake-token"
            })
            
            # Receive first chunk
            resp1 = websocket.receive_json()
            self.assertEqual(resp1["type"], "content")
            self.assertEqual(resp1["content"], "Hello")
            
            # Receive second chunk
            resp2 = websocket.receive_json()
            self.assertEqual(resp2["type"], "content")
            self.assertEqual(resp2["content"], " world")
            
            # Receive end signal
            resp3 = websocket.receive_json()
            self.assertEqual(resp3["type"], "end")

if __name__ == "__main__":
    unittest.main()
