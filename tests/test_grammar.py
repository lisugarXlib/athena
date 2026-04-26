import re
import unittest
import requests
import json

class TestMarkdownGrammar(unittest.TestCase):
    """Deep validation of Athena response syntax."""
    
    # Matches [Some Text](/garage/uuid) or [Some Text](/admin/models/uuid)
    # Ensuring NO space between ] and (
    LINK_REGEX = re.compile(r"\[[^\]]+\]\(\/(garage|admin\/models)\/[a-z0-9\-]+\)")

    def test_link_format_integrity(self):
        """
        Heuristic test: If a response contains a UUID, 
        it should be wrapped in a valid Markdown link.
        """
        # This test requires the server to be running.
        # We will mock a response for now to define the requirement.
        sample_good = "Check this car: [2019 Mustang](/garage/123-abc)"
        sample_bad = "Check this car: [2019 Mustang] (/garage/123-abc)" # Space error
        sample_broken = "Check this car: [2019] Name](/garage/123-abc)" # Bracket error
        
        self.assertTrue(self.LINK_REGEX.search(sample_good))
        self.assertFalse(self.LINK_REGEX.search(sample_bad), "Regex should detect space error")
        self.assertFalse(self.LINK_REGEX.search(sample_broken), "Regex should detect bracket error")

if __name__ == "__main__":
    unittest.main()
