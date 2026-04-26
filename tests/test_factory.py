import unittest
from unittest.mock import patch, MagicMock
from agent_graph import get_llm

class TestLLMFactory(unittest.TestCase):
    """Tests the pluggable LLM factory function."""

    @patch("langchain_google_genai.ChatGoogleGenerativeAI")
    @patch("agent_graph.settings")
    def test_get_llm_google(self, mock_settings, mock_google):
        """Verify that provider 'google' returns a Google Generative AI instance."""
        # Setup mock settings
        mock_settings.model_provider = "google"
        mock_settings.llm_model = "gemini-test"
        mock_settings.google_api_key = "fake-key"
        mock_settings.llm_temperature = 0.5
        
        mock_instance = MagicMock()
        mock_google.return_value = mock_instance
        
        llm = get_llm()
        self.assertEqual(llm, mock_instance)
        
        # Verify kwargs passed to constructor
        _, kwargs = mock_google.call_args
        self.assertEqual(kwargs["model"], "gemini-test")
        self.assertEqual(kwargs["google_api_key"], "fake-key")
        self.assertEqual(kwargs["temperature"], 0.5)
        self.assertTrue(kwargs.get("streaming", False))

    @patch("langchain_openai.ChatOpenAI")
    @patch("agent_graph.settings")
    def test_get_llm_openai(self, mock_settings, mock_openai):
        """Verify that provider 'openai' returns an OpenAI-compatible instance."""
        mock_settings.model_provider = "openai"
        mock_settings.llm_model = "local-model"
        mock_settings.llm_api_key = "1234"
        mock_settings.llm_base_url = "http://localhost:9000/v1"
        mock_settings.llm_temperature = 0.0
        
        mock_instance = MagicMock()
        mock_openai.return_value = mock_instance
        
        llm = get_llm()
        self.assertEqual(llm, mock_instance)
        
        _, kwargs = mock_openai.call_args
        self.assertEqual(kwargs["model"], "local-model")
        self.assertEqual(kwargs["base_url"], "http://localhost:9000/v1")
        self.assertEqual(kwargs["openai_api_key"], "1234")
        self.assertTrue(kwargs.get("streaming", False))

    @patch("agent_graph.settings")
    def test_get_llm_invalid(self, mock_settings):
        """Verify that an invalid provider raises a ValueError."""
        mock_settings.model_provider = "invalid"
        with self.assertRaises(ValueError):
            get_llm()

if __name__ == "__main__":
    unittest.main()
