import os
import unittest
from unittest.mock import patch
from src.agent.graph import get_llm
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_openai import ChatOpenAI

class TestLLMFactory(unittest.TestCase):
    """Tests the pluggable LLM factory function."""

    @patch.dict(os.environ, {
        "MODEL_PROVIDER": "google", 
        "LLM_MODEL": "gemini-2.0-flash",
        "GOOGLE_API_KEY": "fake-key"
    })
    def test_get_llm_google(self):
        """Verify that provider 'google' returns a Google Generative AI instance."""
        llm = get_llm()
        self.assertIsInstance(llm, ChatGoogleGenerativeAI)
        # LangChain SDK might prepend 'models/'
        self.assertIn("gemini-2.0-flash", llm.model)

    @patch.dict(os.environ, {
        "MODEL_PROVIDER": "openai", 
        "LLM_MODEL": "local-model",
        "LLM_BASE_URL": "http://localhost:9000/v1",
        "LLM_API_KEY": "1234"
    })
    def test_get_llm_openai(self):
        """Verify that provider 'openai' returns an OpenAI-compatible instance."""
        llm = get_llm()
        self.assertIsInstance(llm, ChatOpenAI)
        self.assertEqual(llm.model_name, "local-model")
        # Support both with and without trailing slash
        self.assertTrue(str(llm.openai_api_base).startswith("http://localhost:9000/v1"))

    @patch.dict(os.environ, {"MODEL_PROVIDER": "invalid"})
    def test_get_llm_invalid(self):
        """Verify that an invalid provider raises a ValueError."""
        with self.assertRaises(ValueError):
            get_llm()

if __name__ == "__main__":
    unittest.main()
