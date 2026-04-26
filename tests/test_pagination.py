import unittest
import asyncio
from unittest.mock import patch, MagicMock
from src.tools import search_global_catalog

class TestPagination(unittest.IsolatedAsyncioTestCase):
    """Verifies pagination logic and messaging in tools."""

    @patch("httpx.AsyncClient.get")
    async def test_global_catalog_pagination_note(self, mock_get):
        """Test that the tool adds a pagination note when results reach the limit."""
        # 1. Setup mock response with 10 items (hitting default limit)
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = [{"year": 2024, "name": f"Car {i}", "series": "S", "color": "C"} for i in range(10)]
        mock_get.return_value = mock_response
        
        # 2. Call tool
        result = await search_global_catalog.ainvoke({"name": "Mustang", "limit": 10})
        
        # 3. Assertions
        self.assertIn("SEARCH_RESULTS", result)
        # Note the asterisks in the real response
        self.assertIn("*NOTE: Only showing 10 items. There might be more on the next page.*", result)

    @patch("httpx.AsyncClient.get")
    async def test_global_catalog_count_mode(self, mock_get):
        """Test that the tool returns ONLY count when requested."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = [{"name": "C"} for i in range(50)]
        mock_get.return_value = mock_response
        
        # 2. Call tool with return_only_count=True
        result = await search_global_catalog.ainvoke({"name": "Mustang", "return_only_count": True})
        
        # 3. Assertions
        self.assertIn("COUNT_RESULT: 50", result)

if __name__ == "__main__":
    unittest.main()
