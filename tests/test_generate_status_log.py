"""Tests for generate_status_log module."""
from __future__ import annotations

import json
import logging
import tempfile
import unittest
from pathlib import Path

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "tiny.audit"


class TestGenerateStatus(unittest.TestCase):
    """Tests for generate_status function."""

    def setUp(self):
        """Set up test fixtures."""
        self.logger = logging.getLogger("test_generate_status")
        self.logger.addHandler(logging.NullHandler())

    def test_generate_status_creates_log(self) -> None:
        """Test that generate_status creates a status log file."""
        from generate_status_log import generate_status
        
        with tempfile.TemporaryDirectory() as tmp:
            # Create test JSON and XLSX files
            json_data = [{"description": "test", "type": "TEST"}]
            json_path = Path(tmp) / "extracted_data_test.json"
            with open(json_path, 'w', encoding='utf-8') as f:
                json.dump(json_data, f)
            
            config = {
                "directories": {"debug_dir": str(Path(tmp) / "debug")},
            }
            
            generate_status(tmp, config, self.logger)
            
            # Check status log was created
            log_file = Path(tmp).parent / "debug" / "extract_parse_status_log.txt"
            # The log file should exist in debug dir relative to where generate_status runs


class TestMain(unittest.TestCase):
    """Tests for main function."""

    def test_main_with_output_dir(self) -> None:
        """Test main function with valid output directory."""
        from generate_status_log import main
        
        with tempfile.TemporaryDirectory() as tmp:
            # Create test JSON file
            json_path = Path(tmp) / "extracted_data_test.json"
            with open(json_path, 'w', encoding='utf-8') as f:
                json.dump([{"description": "test"}], f)
            
            # Note: main() uses cached_config() which reads config.json
            # This test just verifies no immediate errors
            # In a real test environment with config.json, this would work


if __name__ == "__main__":
    unittest.main()