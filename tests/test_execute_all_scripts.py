"""Tests for execute_all_scripts module."""
from __future__ import annotations

import json
import logging
import os
import tempfile
import unittest
from pathlib import Path

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "tiny.audit"


class TestCreateDefaultConfig(unittest.TestCase):
    """Tests for create_default_config function."""

    def setUp(self):
        """Set up test fixtures."""
        self.logger = logging.getLogger("test_create_default_config")
        self.logger.addHandler(logging.NullHandler())

    def test_create_default_config_creates_file(self) -> None:
        """Test that create_default_config creates a config.json file."""
        from execute_all_scripts import create_default_config
        
        with tempfile.TemporaryDirectory() as tmp:
            config_path = Path(tmp) / "config.json"
            
            config = create_default_config(str(config_path), self.logger)
            
            self.assertTrue(config_path.is_file())
            self.assertIsInstance(config, dict)

    def test_create_default_config_has_required_keys(self) -> None:
        """Test that default config has all required keys."""
        from execute_all_scripts import create_default_config
        
        with tempfile.TemporaryDirectory() as tmp:
            config_path = Path(tmp) / "config.json"
            
            config = create_default_config(str(config_path), self.logger)
            
            self.assertIn("directories", config)
            self.assertIn("output", config)
            self.assertIn("logging", config)
            self.assertIn("preprocessing", config)
            self.assertIn("output_format", config.get("output", {}))
            self.assertIn("parallel_processing", config.get("output", {}))
            # fields is initialized later, not in default config
            self.assertIn("key_fields", config.get("preprocessing", {}))


class TestSetupFieldAccuracyLogger(unittest.TestCase):
    """Tests for setup_field_accuracy_logger function."""

    def setUp(self):
        """Set up test fixtures."""
        self.logger = logging.getLogger("test_setup_field_accuracy")
        self.logger.addHandler(logging.NullHandler())

    def test_setup_field_accuracy_logger(self) -> None:
        """Test that setup_field_accuracy_logger sets up logger correctly."""
        from execute_all_scripts import setup_field_accuracy_logger
        
        with tempfile.TemporaryDirectory() as tmp:
            config = {
                "logging": {"level": "INFO", "format": "%(message)s"},
            }
            
            logger = setup_field_accuracy_logger(tmp, config)
            
            self.assertIsInstance(logger, logging.Logger)
            self.assertGreater(len(logger.handlers), 0)

    def test_setup_field_accuracy_logger_no_format_key(self) -> None:
        """Test setup_field_accuracy_logger when config has logging but no format key."""
        from execute_all_scripts import setup_field_accuracy_logger
        
        with tempfile.TemporaryDirectory() as tmp:
            config = {
                "logging": {"level": "INFO"},
                # 'format' key is missing
            }
            
            logger = setup_field_accuracy_logger(tmp, config)
            
            self.assertIsInstance(logger, logging.Logger)
            self.assertGreater(len(logger.handlers), 0)

    def test_setup_field_accuracy_logger_default_config(self) -> None:
        """Test setup_field_accuracy_logger with default config."""
        from execute_all_scripts import setup_field_accuracy_logger
        
        with tempfile.TemporaryDirectory() as tmp:
            logger = setup_field_accuracy_logger(tmp, None)
            
            self.assertIsInstance(logger, logging.Logger)


class TestDetectFields(unittest.TestCase):
    """Tests for detect_fields function."""

    def setUp(self):
        """Set up test fixtures."""
        self.logger = logging.getLogger("test_detect_fields")
        self.logger.addHandler(logging.NullHandler())

    def test_detect_fields_returns_set(self) -> None:
        """Test that detect_fields returns a set."""
        from execute_all_scripts import detect_fields
        
        result = detect_fields(str(FIXTURE), self.logger)
        
        self.assertIsInstance(result, set)

    def test_detect_fields_finds_keys(self) -> None:
        """Test that detect_fields finds keys in fixture file."""
        from execute_all_scripts import detect_fields
        
        result = detect_fields(str(FIXTURE), self.logger)
        
        # Fixture has description, type, cmd, value, file
        self.assertIn("description", result)
        self.assertIn("type", result)
        self.assertIn("cmd", result)
        self.assertIn("value", result)
        self.assertIn("file", result)


class TestUpdateConfigFields(unittest.TestCase):
    """Tests for update_config_fields function."""

    def setUp(self):
        """Set up test fixtures."""
        self.logger = logging.getLogger("test_update_config_fields")
        self.logger.addHandler(logging.NullHandler())
        self.field_logger = logging.getLogger("test_field_logger")
        self.field_logger.addHandler(logging.NullHandler())

    def test_update_config_fields_adds_fields(self) -> None:
        """Test that update_config_fields adds detected fields."""
        from execute_all_scripts import update_config_fields
        
        config = {
            "preprocessing": {"key_fields": []},
        }
        
        result = update_config_fields(str(FIXTURE), "test_platform", config, self.logger, self.field_logger)
        
        self.assertIn("fields", result)
        self.assertIn("description", result["fields"])
        self.assertIn("type", result["fields"])

    def test_update_config_fields_includes_description(self) -> None:
        """Test that 'description' is always included in fields."""
        from execute_all_scripts import update_config_fields
        
        config = {
            "preprocessing": {"key_fields": []},
            "fields": [],
        }
        
        result = update_config_fields(str(FIXTURE), "test_platform", config, self.logger, self.field_logger)
        
        # description should be first
        self.assertEqual(result["fields"][0], "description")

    def test_update_config_fields_no_duplicate_description(self) -> None:
        """Test that 'description' is not duplicated when already present."""
        from execute_all_scripts import update_config_fields
        
        config = {
            "preprocessing": {"key_fields": []},
            "fields": ["description", "type"],  # description already present
        }
        
        result = update_config_fields(str(FIXTURE), "test_platform", config, self.logger, self.field_logger)
        
        # description should appear only once
        self.assertEqual(result["fields"].count("description"), 1)
        # description should be first
        self.assertEqual(result["fields"][0], "description")


class TestComputeFieldStatistics(unittest.TestCase):
    """Tests for compute_field_statistics function."""

    def setUp(self):
        """Set up test fixtures."""
        self.logger = logging.getLogger("test_compute_field_statistics")
        self.logger.addHandler(logging.NullHandler())
        self.field_logger = logging.getLogger("test_field_logger")
        self.field_logger.addHandler(logging.NullHandler())

    def test_compute_field_statistics_returns_dict(self) -> None:
        """Test that compute_field_statistics returns a dict."""
        from execute_all_scripts import compute_field_statistics
        
        with tempfile.TemporaryDirectory() as tmp:
            config = {
                "preprocessing": {"key_fields": []},
            }
            
            result = compute_field_statistics(tmp, config, self.logger, self.field_logger)
            
            self.assertIsInstance(result, dict)

    def test_compute_field_statistics_empty_audit_dir(self) -> None:
        """Test compute_field_statistics with no audit files."""
        from execute_all_scripts import compute_field_statistics
        
        with tempfile.TemporaryDirectory() as tmp:
            config = {
                "preprocessing": {"key_fields": []},
            }
            
            result = compute_field_statistics(tmp, config, self.logger, self.field_logger)
            
            self.assertEqual(result["total_files"], 0)

    def test_compute_field_statistics_audit_files_no_detected_fields(self) -> None:
        """Test compute_field_statistics with audit files that have no detectable fields."""
        from execute_all_scripts import compute_field_statistics
        
        with tempfile.TemporaryDirectory() as tmp:
            # Create a subdirectory with an audit file that has no parseable content
            dir_name = "platform1"
            os.makedirs(os.path.join(tmp, dir_name))
            audit_path = os.path.join(tmp, dir_name, "empty.audit")
            with open(audit_path, "w") as f:
                f.write("some random text that is not a valid audit file\n")
            
            config = {
                "preprocessing": {"key_fields": ["description", "type", "cmd", "value"]},
            }
            
            result = compute_field_statistics(tmp, config, self.logger, self.field_logger)
            
            # Should count the file but have 0 files with detected fields
            self.assertEqual(result["total_files"], 1)
            self.assertEqual(result["files_with_fields"], 0)
            self.assertEqual(result["platform_stats"][dir_name]["files"], 1)


class TestProcessAuditFile(unittest.TestCase):
    """Tests for process_audit_file function."""

    def setUp(self):
        """Set up test fixtures."""
        self.logger = logging.getLogger("test_process_audit_file")
        self.logger.addHandler(logging.NullHandler())

    def test_process_audit_file_no_fields(self) -> None:
        """Test process_audit_file with no fields defined."""
        from execute_all_scripts import process_audit_file
        
        with tempfile.TemporaryDirectory() as tmp:
            config = {
                "output": {},
            }
            
            result = process_audit_file(str(FIXTURE), "test_platform", tmp, config, self.logger)
            
            self.assertFalse(result)  # Should return False when no fields


if __name__ == "__main__":
    unittest.main()