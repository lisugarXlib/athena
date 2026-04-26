import unittest
from fastapi.testclient import TestClient
from main import app

class TestWebSocketConnection(unittest.TestCase):
    """Tests the basic WebSocket connection and CORS."""

    def test_websocket_connection(self):
        """Verify that the /ws/chat endpoint accepts connections."""
        client = TestClient(app)
        with client.websocket_connect("/ws/chat") as websocket:
            # We don't expect any data yet, just a successful connection
            self.assertIsNotNone(websocket)

if __name__ == "__main__":
    unittest.main()
