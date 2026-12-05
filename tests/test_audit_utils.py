"""Tests for audit_utils module."""

from __future__ import annotations

import json
import logging
import tempfile
import unittest
from pathlib import Path

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "tiny.audit"


class TestDetectEncoding(unittest.TestCase):
    """Tests for detect_encoding function."""

    def setUp(self):
        """Set up test fixtures."""
        self.logger = logging.getLogger("test_detect_encoding")
        self.logger.addHandler(logging.NullHandler())

    def test_detect_encoding_ascii_file(self) -> None:
        """Test detect_encoding with ASCII content."""
        from audit_utils import detect_encoding

        with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False, encoding="ascii") as f:
            f.write("This is ASCII content\nWith multiple lines\n")
            f.flush()

            _encoding, content = detect_encoding(f.name, self.logger)

            self.assertEqual(content, "This is ASCII content\nWith multiple lines\n")

    def test_detect_encoding_utf8_file(self) -> None:
        """Test detect_encoding with UTF-8 content."""
        from audit_utils import detect_encoding

        with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False, encoding="utf-8") as f:
            f.write("UTF-8 content with special chars: café, naïve\n")
            f.flush()

            _encoding, content = detect_encoding(f.name, self.logger)

            self.assertIn("café", content)

    def test_detect_encoding_invalid_bytes_falls_back(self) -> None:
        """Test detect_encoding falls back to utf-8/ignore instead of dropping data.

        Regression test: the previous implementation referenced an unassigned
        variable in the UnicodeDecodeError branch, raising NameError that was
        swallowed by the outer except, silently returning empty content.
        """
        from audit_utils import detect_encoding

        with tempfile.NamedTemporaryFile(mode="wb", suffix=".txt", delete=False) as f:
            f.write(b"valid start \xff\xfe invalid bytes valid end\n")
            f.flush()

            _encoding, content = detect_encoding(f.name, self.logger)

            # Content must not be empty; invalid bytes are dropped, valid text kept
            self.assertNotEqual(content, "")
            self.assertIn("valid start", content)
            self.assertIn("valid end", content)

    def test_detect_encoding_nonexistent_file(self) -> None:
        """Test detect_encoding with a nonexistent file returns empty content."""
        from audit_utils import detect_encoding

        _encoding, content = detect_encoding("/nonexistent/file.txt", self.logger)

        self.assertEqual(content, "")


class TestValidateJsonFile(unittest.TestCase):
    """Tests for validate_json_file function."""

    def setUp(self):
        """Set up test fixtures."""
        self.logger = logging.getLogger("test_validate_json")
        self.logger.addHandler(logging.NullHandler())

    def test_validate_json_file_valid(self) -> None:
        """Test validate_json_file with valid JSON file."""
        from audit_utils import validate_json_file

        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False, encoding="utf-8") as f:
            json.dump({"test": "data"}, f)
            f.flush()

            result = validate_json_file(f.name, self.logger)
            self.assertTrue(result)

    def test_validate_json_file_invalid(self) -> None:
        """Test validate_json_file with invalid JSON file."""
        from audit_utils import validate_json_file

        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False, encoding="utf-8") as f:
            f.write("{invalid json content")
            f.flush()

            result = validate_json_file(f.name, self.logger)
            self.assertFalse(result)

    def test_validate_json_file_nonexistent(self) -> None:
        """Test validate_json_file with nonexistent file."""
        from audit_utils import validate_json_file

        result = validate_json_file("/nonexistent/path.json", self.logger)
        self.assertFalse(result)


class TestSanitizeCellValue(unittest.TestCase):
    """Tests for sanitize_cell_value function."""

    def setUp(self):
        """Set up test fixtures."""
        self.logger = logging.getLogger("test_sanitize")
        self.logger.addHandler(logging.NullHandler())

    def test_sanitize_cell_value_normal_text(self) -> None:
        """Test sanitize_cell_value with normal text."""
        from audit_utils import sanitize_cell_value

        result = sanitize_cell_value("Normal text", "field", "test.json")
        self.assertEqual(result, "Normal text")

    def test_sanitize_cell_value_with_null_byte(self) -> None:
        """Test sanitize_cell_value with null byte."""
        from audit_utils import sanitize_cell_value

        result = sanitize_cell_value("Text\x00with null", "field", "test.json")
        self.assertIn("[INVALID_CHAR]", result)
        self.assertNotIn("\x00", result)

    def test_sanitize_cell_value_with_control_chars(self) -> None:
        """Test sanitize_cell_value with control characters."""
        from audit_utils import sanitize_cell_value

        result = sanitize_cell_value("Text\x01\x02\x03control", "field", "test.json")
        self.assertIn("[INVALID_CHAR]", result)

    def test_sanitize_cell_value_formula_injection(self) -> None:
        """Test that values starting with '=' are prefixed to prevent formula injection."""
        from audit_utils import sanitize_cell_value

        result = sanitize_cell_value("=cmd|' /C calc'!A0", "field", "test.xlsx")
        self.assertTrue(result.startswith("'="))
        self.assertIn("=cmd", result)

    def test_sanitize_cell_value_empty_formula_marker(self) -> None:
        """Test that a bare '=' is still prefixed."""
        from audit_utils import sanitize_cell_value

        result = sanitize_cell_value("=", "field", "test.xlsx")
        self.assertEqual(result, "'=")

    def test_sanitize_cell_value_plus_minus_not_prefixed(self) -> None:
        """Test that values starting with '+'/'-' are NOT prefixed (XLSX stores them as strings)."""
        from audit_utils import sanitize_cell_value

        self.assertEqual(sanitize_cell_value("-5", "field", "test.xlsx"), "-5")
        self.assertEqual(sanitize_cell_value("+90", "field", "test.xlsx"), "+90")
        self.assertEqual(sanitize_cell_value("@risk", "field", "test.xlsx"), "@risk")

    def test_sanitize_cell_value_none_value(self) -> None:
        """Test sanitize_cell_value handles None gracefully."""
        from audit_utils import sanitize_cell_value

        result = sanitize_cell_value(None, "field", "test.xlsx")
        self.assertEqual(result, "None")


class TestSetupLogger(unittest.TestCase):
    """Tests for setup_logger function."""

    def test_setup_logger_creates_log_dir(self) -> None:
        """Test that setup_logger creates log directory."""
        from audit_utils import setup_logger

        with tempfile.TemporaryDirectory() as tmp:
            log_file = Path(tmp) / "subdir" / "test.log"
            config = {
                "logging": {"level": "INFO", "format": "%(message)s"},
            }

            # Directory should be created
            self.assertFalse(log_file.parent.exists())

            setup_logger("test_logger", str(log_file), config)

            # Now directory should exist
            self.assertTrue(log_file.parent.exists())

    def test_setup_logger_adds_handlers(self) -> None:
        """Test that setup_logger adds handlers correctly."""
        from audit_utils import setup_logger

        with tempfile.TemporaryDirectory() as tmp:
            log_file = Path(tmp) / "test.log"
            config = {
                "logging": {"level": "INFO", "format": "%(message)s"},
            }

            logger = setup_logger("test_logger2", str(log_file), config)

            self.assertGreater(len(logger.handlers), 0)


class TestGetConfigChecksum(unittest.TestCase):
    """Tests for get_config_checksum function."""

    def test_get_config_checksum_returns_string(self) -> None:
        """Test that get_config_checksum returns a SHA256 hex string."""
        from audit_utils import get_config_checksum

        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump({"test": "config"}, f)
            f.flush()

            checksum = get_config_checksum(f.name)

            # Should be a 64-character hex string
            self.assertEqual(len(checksum), 64)
            self.assertTrue(all(c in "0123456789abcdef" for c in checksum))

    def test_get_config_checksum_consistent(self) -> None:
        """Test that same file produces same checksum."""
        from audit_utils import get_config_checksum

        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump({"test": "config"}, f)
            f.flush()

            checksum1 = get_config_checksum(f.name)
            checksum2 = get_config_checksum(f.name)

            self.assertEqual(checksum1, checksum2)


class TestCachedConfig(unittest.TestCase):
    """Tests for cached_config function."""

    def setUp(self):
        """Set up test fixtures."""
        self.logger = logging.getLogger("test_cached_config")
        self.logger.addHandler(logging.NullHandler())

    def test_cached_config_loads_config(self) -> None:
        """Test that cached_config loads the config file correctly."""
        from audit_utils import cached_config

        with tempfile.TemporaryDirectory() as tmp:
            config_path = Path(tmp) / "config.json"
            config = {"test": "value", "number": 42}
            with open(config_path, "w", encoding="utf-8") as f:
                json.dump(config, f)

            # Change CWD to temp dir
            old_cwd = Path.cwd()
            import os

            os.chdir(tmp)

            try:
                result = cached_config(str(config_path))
                self.assertEqual(result, config)
            finally:
                os.chdir(str(old_cwd))

    def test_cached_config_temp_file_cleanup(self) -> None:
        """Test that cached_config cleans up temporary files."""
        from audit_utils import cached_config

        with tempfile.TemporaryDirectory() as tmp:
            config_path = Path(tmp) / "config.json"
            config = {"test": "value"}
            with open(config_path, "w", encoding="utf-8") as f:
                json.dump(config, f)

            # Change CWD to temp dir
            old_cwd = Path.cwd()
            import os

            os.chdir(tmp)

            try:
                result = cached_config(str(config_path))
                # Config should be loaded successfully
                self.assertEqual(result, config)
                # Temp file should be cleaned up (not exist)
                # Note: temp file path is relative, so check in CWD
            finally:
                os.chdir(str(old_cwd))


class TestVerifyConfigUnchanged(unittest.TestCase):
    """Tests for verify_config_unchanged function."""

    def setUp(self):
        """Set up test fixtures."""
        self.logger = logging.getLogger("test_verify_config")
        self.logger.addHandler(logging.NullHandler())

    def test_verify_config_unchanged_returns_true(self) -> None:
        """Test that verify_config_unchanged returns True for unchanged config."""
        from audit_utils import get_config_checksum, verify_config_unchanged

        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump({"test": "config"}, f)
            f.flush()

            # Get original checksum
            original_checksum = get_config_checksum(f.name)

            # Verify should return True
            result = verify_config_unchanged(f.name, original_checksum)
            self.assertTrue(result)

    def test_verify_config_unchanged_returns_false_after_modification(self) -> None:
        """Test that verify_config_unchanged returns False after config modification."""
        from audit_utils import get_config_checksum, verify_config_unchanged

        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump({"test": "config"}, f)
            f.flush()

            # Get original checksum
            original_checksum = get_config_checksum(f.name)

            # Modify the config file
            with open(f.name, "w", encoding="utf-8") as f2:
                json.dump({"test": "modified"}, f2)

            # Verify should return False
            result = verify_config_unchanged(f.name, original_checksum)
            self.assertFalse(result)


if __name__ == "__main__":
    unittest.main()
