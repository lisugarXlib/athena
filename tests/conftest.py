import os
import sys
from unittest.mock import MagicMock, patch

# Add the src directory to the sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

# PRE-EMPTIVE GLOBAL MOCKS
# This prevents Google Auth from exploding during module imports
mock_creds = MagicMock()
patch("google.auth.default", return_value=(mock_creds, "mock-project")).start()

# We also mock the LLM classes globally during tests to avoid heavy SDK logic
patch("langchain_google_genai.ChatGoogleGenerativeAI").start()
patch("langchain_openai.ChatOpenAI").start()
