import unittest
import json
from fastapi.testclient import TestClient
from main import app

class TestWebSocketValidation(unittest.TestCase):
    """Tests for edge cases and validation in WebSocket endpoint."""

    def test_missing_fields(self):
        """Verify that missing fields returns an error message."""
        client = TestClient(app)
        with client.websocket_connect("/ws/chat") as websocket:
            # Missing message
            websocket.send_json({"session_id": "test"})
            resp = websocket.receive_json()
            self.assertIn("error", resp)
            
            # Missing session_id
            websocket.send_json({"message": "test"})
            resp = websocket.receive_json()
            self.assertIn("error", resp)

    def test_invalid_json(self):
        """Verify that invalid JSON doesn't crash the server."""
        client = TestClient(app)
        with client.websocket_connect("/ws/chat") as websocket:
            websocket.send_text("invalid json")
            # The server should catch the JSONDecodeError and send an error JSON
            resp = websocket.receive_json()
            self.assertIn("error", resp)

if __name__ == "__main__":
    unittest.main()
