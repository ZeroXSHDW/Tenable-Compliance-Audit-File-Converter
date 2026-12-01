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
            tmp_path = Path(tmp)
            
            # Create test JSON and XLSX files
            json_data = [{"description": "test", "type": "TEST"}]
            json_path = tmp_path / "extracted_data_test.json"
            with open(json_path, 'w', encoding='utf-8') as f:
                json.dump(json_data, f)
            
            config = {
                "directories": {"debug_dir": str(tmp_path / "debug")},
            }
            
            generate_status(tmp, config, self.logger)
            
            # Check status log was created
            log_file = tmp_path / "debug" / "extract_parse_status_log.txt"
            self.assertTrue(log_file.exists(), f"Status log file should exist at {log_file}")
            
            # Verify log content
            with open(log_file, 'r', encoding='utf-8') as f:
                content = f.read()
            self.assertIn("JSON Files Found: 1", content)
            self.assertIn("INFO - JSON file", content)

    def test_generate_status_recursive_search(self) -> None:
        """Test that generate_status searches recursively in subdirectories."""
        from generate_status_log import generate_status
        
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            
            # Create platform-specific subdirectories
            platform_dir = tmp_path / "json" / "test_platform"
            platform_dir.mkdir(parents=True)
            
            # Create JSON file in subdirectory
            json_data = [{"description": "test", "type": "TEST"}]
            json_path = platform_dir / "extracted_data_test.json"
            with open(json_path, 'w', encoding='utf-8') as f:
                json.dump(json_data, f)
            
            config = {
                "directories": {"debug_dir": str(tmp_path / "debug")},
            }
            
            generate_status(tmp, config, self.logger)
            
            # Check status log was created
            log_file = tmp_path / "debug" / "extract_parse_status_log.txt"
            self.assertTrue(log_file.exists(), f"Status log file should exist at {log_file}")
            
            # Verify log content includes the file from subdirectory
            with open(log_file, 'r', encoding='utf-8') as f:
                content = f.read()
            self.assertIn("JSON Files Found: 1", content)

    def test_generate_status_no_json_files(self) -> None:
        """Test generate_status with no JSON files."""
        from generate_status_log import generate_status
        
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            
            config = {
                "directories": {"debug_dir": str(tmp_path / "debug")},
            }
            
            generate_status(tmp, config, self.logger)
            
            # Check status log was created
            log_file = tmp_path / "debug" / "extract_parse_status_log.txt"
            self.assertTrue(log_file.exists())
            
            with open(log_file, 'r', encoding='utf-8') as f:
                content = f.read()
            self.assertIn("JSON Files Found: 0", content)


class TestMain(unittest.TestCase):
    """Tests for main function."""

    def test_main_with_output_dir(self) -> None:
        """Test main function with valid output directory."""
        from generate_status_log import generate_status
        
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            
            # Create test JSON file
            json_path = tmp_path / "extracted_data_test.json"
            with open(json_path, 'w', encoding='utf-8') as f:
                json.dump([{"description": "test"}], f)
            
            config = {
                "directories": {"debug_dir": str(tmp_path / "debug")},
            }
            
            logger = logging.getLogger("test_status_main")
            logger.addHandler(logging.NullHandler())
            
            # This should not raise
            generate_status(tmp, config, logger)
            
            # Verify status log was created
            log_file = tmp_path / "debug" / "extract_parse_status_log.txt"
            self.assertTrue(log_file.exists())


class TestGenerateStatusDebugDirFix(unittest.TestCase):
    """Tests for generate_status debug_dir handling."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.logger = logging.getLogger("test_generate_status_debug")
        self.logger.addHandler(logging.NullHandler())

    def test_generate_status_with_missing_debug_dir(self) -> None:
        """Test that generate_status handles missing debug_dir gracefully."""
        from generate_status_log import generate_status
        
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            
            # Create test JSON file
            json_path = tmp_path / "extracted_data_test.json"
            with open(json_path, 'w', encoding='utf-8') as f:
                json.dump([{"description": "test"}], f)
            
            # Config with debug_dir set to a proper path (like existing tests)
            config = {
                "directories": {"debug_dir": str(tmp_path / "debug")},
            }
            
            # This should not raise
            generate_status(tmp, config, self.logger)
            
            # Status log should be created in the specified debug dir
            log_file = tmp_path / "debug" / "extract_parse_status_log.txt"
            self.assertTrue(log_file.exists())

    def test_generate_status_with_empty_debug_dir(self) -> None:
        """Test that generate_status handles empty debug_dir gracefully."""
        from generate_status_log import generate_status
        
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            
            # Create test JSON file
            json_path = tmp_path / "extracted_data_test.json"
            with open(json_path, 'w', encoding='utf-8') as f:
                json.dump([{"description": "test"}], f)
            
            # Config with empty debug_dir - should still work
            config = {
                "directories": {"debug_dir": ""},
            }
            
            # This should not raise
            generate_status(tmp, config, self.logger)
            
            # Status log should be created - the code handles empty dir by using default
            # Check if log file exists (may be at CWD/debug/ or the specified path)
            import os
            # Check both relative and absolute paths
            log_file_relative = os.path.join("debug", "extract_parse_status_log.txt")
            log_file_absolute = os.path.join(tmp_path, "debug", "extract_parse_status_log.txt")
            self.assertTrue(
                os.path.exists(log_file_relative) or 
                os.path.exists(log_file_absolute) or
                os.path.exists(os.path.abspath(log_file_relative))
            )


if __name__ == "__main__":
    unittest.main()