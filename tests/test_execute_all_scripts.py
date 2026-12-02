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

    def test_compute_field_statistics_with_valid_audit_files(self) -> None:
        """Test compute_field_statistics with valid audit files that have detectable fields."""
        from execute_all_scripts import compute_field_statistics
        
        with tempfile.TemporaryDirectory() as tmp:
            # Create a subdirectory with a valid audit file
            dir_name = "platform1"
            os.makedirs(os.path.join(tmp, dir_name))
            audit_path = os.path.join(tmp, dir_name, "test.audit")
            with open(audit_path, "w") as f:
                f.write("""<custom_item>
description: Test item
type: CMD
cmd: test command
value: test value
</custom_item>""")
            
            config = {
                "preprocessing": {"key_fields": ["description", "type", "cmd", "value", "file"]},
            }
            
            result = compute_field_statistics(tmp, config, self.logger, self.field_logger)
            
            # Should detect fields and compute statistics
            self.assertEqual(result["total_files"], 1)
            self.assertEqual(result["files_with_fields"], 1)
            self.assertEqual(result["total_expected_fields"], 5)
            self.assertEqual(result["total_detected_fields"], 4)  # description, type, cmd, value
            self.assertEqual(result["total_matched_fields"], 4)  # description, type, cmd, value
            # 'file' is missing from the audit file
            self.assertEqual(result["platform_stats"][dir_name]["matched_fields"], 4)

    def test_compute_field_statistics_multiple_files(self) -> None:
        """Test compute_field_statistics with multiple audit files."""
        from execute_all_scripts import compute_field_statistics
        
        with tempfile.TemporaryDirectory() as tmp:
            dir_name = "platform1"
            os.makedirs(os.path.join(tmp, dir_name))
            
            # First audit file
            with open(os.path.join(tmp, dir_name, "test1.audit"), "w") as f:
                f.write("""<custom_item>
description: Test item 1
type: CMD
cmd: test command
value: test value
</custom_item>""")
            
            # Second audit file
            with open(os.path.join(tmp, dir_name, "test2.audit"), "w") as f:
                f.write("""<item>
description: Test item 2
type: FILE_CONTENT_CHECK
file: /etc/passwd
</item>""")
            
            config = {
                "preprocessing": {"key_fields": ["description", "type", "cmd", "value", "file"]},
            }
            
            result = compute_field_statistics(tmp, config, self.logger, self.field_logger)
            
            self.assertEqual(result["total_files"], 2)
            self.assertEqual(result["files_with_fields"], 2)
            self.assertEqual(result["total_expected_fields"], 10)  # 5 fields * 2 files
            # test1 has: description, type, cmd, value (4 fields)
            # test2 has: description, type, file (3 fields)
            self.assertEqual(result["total_detected_fields"], 7)
            # matched: test1 has 4 matches, test2 has 3 matches = 7
            self.assertEqual(result["total_matched_fields"], 7)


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


class TestComputeXlsxStatistics(unittest.TestCase):
    """Tests for compute_xlsx_statistics function."""

    def setUp(self):
        """Set up test fixtures."""
        self.logger = logging.getLogger("test_compute_xlsx_statistics")
        self.logger.addHandler(logging.NullHandler())
        self.field_logger = logging.getLogger("test_xlsx_field_logger")
        self.field_logger.addHandler(logging.NullHandler())

    def test_compute_xlsx_statistics_no_xlsx_dir(self) -> None:
        """Test compute_xlsx_statistics when xlsx directory doesn't exist."""
        from execute_all_scripts import compute_xlsx_statistics
        
        with tempfile.TemporaryDirectory() as tmp:
            config = {"directories": {"debug_dir": tmp}}
            
            result = compute_xlsx_statistics(tmp, self.logger, self.field_logger, tmp)
            
            self.assertIsInstance(result, dict)
            self.assertEqual(result["total_files"], 0)

    def test_compute_xlsx_statistics_with_log_file(self) -> None:
        """Test compute_xlsx_statistics with an existing log file."""
        from execute_all_scripts import compute_xlsx_statistics
        
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            debug_dir = tmp_path / "debug"
            debug_dir.mkdir()
            xlsx_dir = tmp_path / "xlsx"
            xlsx_dir.mkdir()
            
            # Create xlsx conversion log file matching actual format
            log_file = debug_dir / "xlsx_conversion_log.txt"
            log_content = """Converted /tmp/json/test.json to /tmp/xlsx/test.xlsx:
  Items: 10
  Fields: 3 (description, type, value)
  JSON load time: 0.001 seconds
  XLSX write time: 0.005 seconds
  Total time: 0.006 seconds
  Average time per row: 0.000600 seconds
"""
            log_file.write_text(log_content)
            
            config = {"directories": {"debug_dir": str(debug_dir)}}
            
            result = compute_xlsx_statistics(tmp, self.logger, self.field_logger, str(debug_dir))
            
            self.assertEqual(result["total_files"], 1)
            self.assertEqual(result["total_rows"], 10)
            self.assertAlmostEqual(result["total_load_time"], 0.001)
            self.assertAlmostEqual(result["total_write_time"], 0.005)
            self.assertAlmostEqual(result["average_time_per_row"], 0.0006, places=4)

    def test_compute_xlsx_statistics_multiple_platforms(self) -> None:
        """Test compute_xlsx_statistics with multiple platforms in log."""
        from execute_all_scripts import compute_xlsx_statistics
        
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            debug_dir = tmp_path / "debug"
            debug_dir.mkdir()
            xlsx_dir = tmp_path / "xlsx"
            xlsx_dir.mkdir()
            (xlsx_dir / "Linux").mkdir()
            (xlsx_dir / "Windows").mkdir()
            
            # Create xlsx conversion log file with multiple platforms
            log_file = debug_dir / "xlsx_conversion_log.txt"
            log_content = """Converted /tmp/json/Linux/test1.json to /tmp/xlsx/Linux/test1.xlsx:
  Items: 5
  Fields: 3 (description, type, value)
  JSON load time: 0.001 seconds
  XLSX write time: 0.002 seconds
  Total time: 0.003 seconds
  Average time per row: 0.000600 seconds
Converted /tmp/json/Windows/test2.json to /tmp/xlsx/Windows/test2.xlsx:
  Items: 10
  Fields: 4 (description, type, cmd, value)
  JSON load time: 0.002 seconds
  XLSX write time: 0.006 seconds
  Total time: 0.008 seconds
  Average time per row: 0.000800 seconds
"""
            log_file.write_text(log_content)
            
            config = {"directories": {"debug_dir": str(debug_dir)}}
            
            result = compute_xlsx_statistics(tmp, self.logger, self.field_logger, str(debug_dir))
            
            self.assertEqual(result["total_files"], 2)
            self.assertEqual(result["total_rows"], 15)
            self.assertIn("Linux", result["platform_stats"])
            self.assertIn("Windows", result["platform_stats"])
            self.assertEqual(result["platform_stats"]["Linux"]["files"], 1)
            self.assertEqual(result["platform_stats"]["Linux"]["rows"], 5)
            self.assertEqual(result["platform_stats"]["Windows"]["files"], 1)
            self.assertEqual(result["platform_stats"]["Windows"]["rows"], 10)


if __name__ == "__main__":
    unittest.main()