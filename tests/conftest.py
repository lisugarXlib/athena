import os
import sys
from unittest.mock import MagicMock, patch

# Add the src directory to the sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../src")))

# PRE-EMPTIVE GLOBAL MOCKS
# We mock the classes in their eventual import locations
mock_creds = MagicMock()
patch("google.auth.default", return_value=(mock_creds, "mock-project")).start()

# Mock the SDK classes at the module levels where they are imported lazily
patch("langchain_google_genai.ChatGoogleGenerativeAI").start()
patch("langchain_openai.ChatOpenAI").start()
