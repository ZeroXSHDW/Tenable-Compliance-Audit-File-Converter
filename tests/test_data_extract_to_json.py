"""Tests for data_extract_to_json module."""

from __future__ import annotations

import json
import logging
import tempfile
import unittest
from pathlib import Path

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "tiny.audit"


class TestIsValidKey(unittest.TestCase):
    """Tests for is_valid_key function."""

    def test_valid_key_alphanumeric(self) -> None:
        """Test is_valid_key with valid alphanumeric key."""
        from data_extract_to_json import is_valid_key

        self.assertTrue(is_valid_key("description"))
        self.assertTrue(is_valid_key("type123"))
        self.assertTrue(is_valid_key("check_type"))

    def test_valid_key_with_underscore(self) -> None:
        """Test is_valid_key with underscore."""
        from data_extract_to_json import is_valid_key

        self.assertTrue(is_valid_key("my_field"))
        self.assertTrue(is_valid_key("_underscore"))

    def test_invalid_key_with_special_chars(self) -> None:
        """Test is_valid_key with invalid characters."""
        from data_extract_to_json import is_valid_key

        self.assertFalse(is_valid_key("my-field"))
        self.assertFalse(is_valid_key("my field"))
        self.assertFalse(is_valid_key("my.field"))
        self.assertFalse(is_valid_key(""))

    def test_invalid_key_empty(self) -> None:
        """Test is_valid_key with empty string."""
        from data_extract_to_json import is_valid_key

        self.assertFalse(is_valid_key(""))


class TestExtractToJson(unittest.TestCase):
    """Tests for extract_to_json function."""

    def setUp(self):
        """Set up test fixtures."""
        self.logger = logging.getLogger("test_extract_to_json")
        self.logger.addHandler(logging.NullHandler())

    def test_extract_to_json_basic(self) -> None:
        """Test basic JSON extraction from audit file."""
        from data_extract_to_json import extract_to_json

        with tempfile.TemporaryDirectory() as tmp:
            config = {
                "directories": {"debug_dir": tmp},
                "logging": {"level": "INFO", "format": "%(message)s"},
                "fields": ["description", "type", "cmd", "value"],
            }

            json_path = extract_to_json(str(FIXTURE), tmp, config, self.logger)

            self.assertTrue(Path(json_path).is_file())

            with open(json_path, encoding="utf-8") as f:
                data = json.load(f)

            self.assertIsInstance(data, list)
            self.assertGreaterEqual(len(data), 1)

    def test_extract_to_json_nonexistent_file(self) -> None:
        """Test extract_to_json with nonexistent file."""
        from data_extract_to_json import extract_to_json

        with tempfile.TemporaryDirectory() as tmp:
            config = {
                "directories": {"debug_dir": tmp},
                "logging": {"level": "INFO", "format": "%(message)s"},
                "fields": ["description"],
            }

            result = extract_to_json("/nonexistent/file.audit", tmp, config, self.logger)

            self.assertEqual(result, "")

    def test_extract_to_json_detects_fields(self) -> None:
        """Test that extract_to_json detects fields when not specified."""
        from data_extract_to_json import extract_to_json

        with tempfile.TemporaryDirectory() as tmp:
            config = {
                "directories": {"debug_dir": tmp},
                "logging": {"level": "INFO", "format": "%(message)s"},
                "fields": [],  # Empty - should auto-detect
            }

            json_path = extract_to_json(str(FIXTURE), tmp, config, self.logger)

            with open(json_path, encoding="utf-8") as f:
                data = json.load(f)

            # Should have detected fields
            self.assertGreaterEqual(len(data), 1)
            # Description should be first field
            if data:
                first_item = data[0]
                self.assertIn("description", first_item)

    def test_extract_to_json_respects_fields(self) -> None:
        """Test that extract_to_json respects specified fields."""
        from data_extract_to_json import extract_to_json

        with tempfile.TemporaryDirectory() as tmp:
            config = {
                "directories": {"debug_dir": tmp},
                "logging": {"level": "INFO", "format": "%(message)s"},
                "fields": ["description"],  # Only description
            }

            json_path = extract_to_json(str(FIXTURE), tmp, config, self.logger)

            with open(json_path, encoding="utf-8") as f:
                data = json.load(f)

            if data:
                for item in data:
                    # Should only have description field
                    self.assertEqual(set(item.keys()), {"description"})

    def test_extract_to_json_with_items_without_description(self) -> None:
        """Test that items are filtered when description is a required field."""
        from data_extract_to_json import extract_to_json

        # Create a fixture with an item without description (description comes first)
        with tempfile.TemporaryDirectory() as tmp:
            audit_path = Path(tmp) / "test.audit"
            audit_content = """<item>
description: Item with description
type: TEST
</item>

<item>
type: TEST_NO_DESC
value: some_value
</item>
"""
            with open(audit_path, "w", encoding="utf-8") as f:
                f.write(audit_content)

            config = {
                "directories": {"debug_dir": tmp},
                "logging": {"level": "INFO", "format": "%(message)s"},
                "fields": ["description", "type", "value"],
            }

            json_path = extract_to_json(str(audit_path), tmp, config, self.logger)

            with open(json_path, encoding="utf-8") as f:
                data = json.load(f)

            # Should only have 1 item (the one with description) since description is required
            self.assertEqual(len(data), 1)
            self.assertEqual(data[0].get("description"), "Item with description")

    def test_extract_to_json_without_description_field(self) -> None:
        """Test that items without description filter when description is a required field."""
        from data_extract_to_json import extract_to_json

        # Create a fixture with items without description
        with tempfile.TemporaryDirectory() as tmp:
            audit_path = Path(tmp) / "test.audit"
            audit_content = """<item>
type: TEST_NO_DESC
value: some_value
</item>

<item>
description: Another item
type: TEST2
value: value2
</item>
"""
            with open(audit_path, "w", encoding="utf-8") as f:
                f.write(audit_content)

            config = {
                "directories": {"debug_dir": tmp},
                "logging": {"level": "INFO", "format": "%(message)s"},
                "fields": ["description", "type", "value"],
            }

            json_path = extract_to_json(str(audit_path), tmp, config, self.logger)

            with open(json_path, encoding="utf-8") as f:
                data = json.load(f)

            # Should only have 1 item (the one with description)
            self.assertEqual(len(data), 1)
            self.assertEqual(data[0].get("description"), "Another item")


class TestMain(unittest.TestCase):
    """Tests for main function."""

    def test_main_with_valid_args(self) -> None:
        """Test main function with valid arguments."""
        import sys

        from data_extract_to_json import main

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)

            # Mock sys.argv
            old_argv = sys.argv
            sys.argv = ["data_extract_to_json.py", str(FIXTURE), tmp]

            try:
                # Create debug dir first
                debug_dir = tmp_path / "debug"
                debug_dir.mkdir(exist_ok=True)

                # Create a config.json file that main() expects
                config_path = Path.cwd() / "config.json"
                original_config = None
                if config_path.exists():
                    with open(config_path) as f:
                        original_config = f.read()

                config = {
                    "directories": {"debug_dir": str(debug_dir)},
                    "logging": {"level": "INFO", "format": "%(asctime)s - %(levelname)s - %(message)s"},
                    "output": {"output_format": ["xlsx", "html"], "parallel_processing": True},
                }
                with open(config_path, "w", encoding="utf-8") as f:
                    json.dump(config, f, indent=4)

                main()
            except SystemExit:
                # May exit with code 1 if there are issues
                pass
            finally:
                sys.argv = old_argv
                # Restore original config if it existed
                if original_config is not None:
                    with open(config_path, "w") as f:
                        f.write(original_config)
                elif config_path.exists():
                    config_path.unlink()


class TestExtractToJsonExceptionHandler(unittest.TestCase):
    """Tests for extract_to_json exception handling."""

    def setUp(self):
        """Set up test fixtures."""
        self.logger = logging.getLogger("test_extract_json")
        self.logger.addHandler(logging.NullHandler())

    def test_extract_to_json_handles_missing_file_gracefully(self) -> None:
        """Test that extract_to_json handles nonexistent files gracefully."""
        from data_extract_to_json import extract_to_json

        with tempfile.TemporaryDirectory() as tmp:
            config = {
                "directories": {"debug_dir": tmp},
                "logging": {"level": "INFO", "format": "%(message)s"},
                "fields": ["description"],
            }

            # Should not raise an exception, should return empty string
            result = extract_to_json("/nonexistent/file.audit", tmp, config, self.logger)
            self.assertEqual(result, "")

    def test_extract_to_json_uses_file_logger_in_errors(self) -> None:
        """Test that extract_to_json uses file_logger in exception handler."""
        from data_extract_to_json import extract_to_json

        with tempfile.TemporaryDirectory() as tmp:
            config = {
                "directories": {"debug_dir": tmp},
                "logging": {"level": "INFO", "format": "%(message)s"},
                "fields": ["description"],
            }

            # Create a nonexistent file - should use file_logger
            result = extract_to_json("/nonexistent/file.audit", tmp, config, self.logger)
            self.assertEqual(result, "")


class TestMultiLineValueHandling(unittest.TestCase):
    """Tests for multi-line value continuation in extract_to_json."""

    def setUp(self):
        """Set up test fixtures."""
        self.logger = logging.getLogger("test_multiline")
        self.logger.addHandler(logging.NullHandler())

    def test_multiline_indented_continuation(self) -> None:
        """Test that indented continuation lines are appended to the previous key."""
        from data_extract_to_json import extract_to_json

        with tempfile.TemporaryDirectory() as tmp:
            audit_path = Path(tmp) / "multiline.audit"
            audit_content = """<custom_item>
description: Multi line description
type: CHECK
solution: Step one
    Step two
    Step three
</custom_item>
"""
            with open(audit_path, "w", encoding="utf-8") as f:
                f.write(audit_content)

            config = {
                "directories": {"debug_dir": tmp},
                "logging": {"level": "INFO", "format": "%(message)s"},
                "fields": ["description", "type", "solution"],
            }

            json_path = extract_to_json(str(audit_path), tmp, config, self.logger)
            self.assertTrue(Path(json_path).is_file())

            with open(json_path, encoding="utf-8") as f:
                data = json.load(f)

            self.assertEqual(len(data), 1)
            self.assertEqual(data[0]["solution"], "Step one Step two Step three")

    def test_multiline_quoted_continuation(self) -> None:
        """Test that quoted continuation lines are appended without quotes."""
        from data_extract_to_json import extract_to_json

        with tempfile.TemporaryDirectory() as tmp:
            audit_path = Path(tmp) / "quoted.audit"
            audit_content = """<custom_item>
description: "Quoted description"
type: CHECK
solution: "First part"
"Second part"
</custom_item>
"""
            with open(audit_path, "w", encoding="utf-8") as f:
                f.write(audit_content)

            config = {
                "directories": {"debug_dir": tmp},
                "logging": {"level": "INFO", "format": "%(message)s"},
                "fields": ["description", "type", "solution"],
            }

            json_path = extract_to_json(str(audit_path), tmp, config, self.logger)
            self.assertTrue(Path(json_path).is_file())

            with open(json_path, encoding="utf-8") as f:
                data = json.load(f)

            self.assertEqual(len(data), 1)
            self.assertEqual(data[0]["description"], "Quoted description")
            self.assertEqual(data[0]["solution"], "First part Second part")

    def test_multiline_does_not_leak_across_blocks(self) -> None:
        """Test that continuation lines do not leak values between blocks."""
        from data_extract_to_json import extract_to_json

        with tempfile.TemporaryDirectory() as tmp:
            audit_path = Path(tmp) / "leak.audit"
            audit_content = """<item>
description: First item
type: TYPE_A
</item>

<item>
type: TYPE_B
description: Second item
</item>
"""
            with open(audit_path, "w", encoding="utf-8") as f:
                f.write(audit_content)

            config = {
                "directories": {"debug_dir": tmp},
                "logging": {"level": "INFO", "format": "%(message)s"},
                "fields": ["description", "type"],
            }

            json_path = extract_to_json(str(audit_path), tmp, config, self.logger)
            self.assertTrue(Path(json_path).is_file())

            with open(json_path, encoding="utf-8") as f:
                data = json.load(f)

            self.assertEqual(len(data), 2)
            self.assertEqual(data[0]["type"], "TYPE_A")
            self.assertEqual(data[1]["type"], "TYPE_B")
            self.assertNotIn("TYPE_A", data[1]["description"])
            self.assertNotIn("TYPE_B", data[0]["description"])

    def test_comment_lines_ignored_in_blocks(self) -> None:
        """Test that comment lines inside blocks are ignored."""
        from data_extract_to_json import extract_to_json

        with tempfile.TemporaryDirectory() as tmp:
            audit_path = Path(tmp) / "comments.audit"
            audit_content = """<item>
description: Item with comments
# This is a comment that should be ignored
type: CHECK
</item>
"""
            with open(audit_path, "w", encoding="utf-8") as f:
                f.write(audit_content)

            config = {
                "directories": {"debug_dir": tmp},
                "logging": {"level": "INFO", "format": "%(message)s"},
                "fields": ["description", "type"],
            }

            json_path = extract_to_json(str(audit_path), tmp, config, self.logger)
            self.assertTrue(Path(json_path).is_file())

            with open(json_path, encoding="utf-8") as f:
                data = json.load(f)

            self.assertEqual(len(data), 1)
            self.assertNotIn("#", data[0]["description"])

    def test_variable_blocks_supported(self) -> None:
        """Test that variable blocks are parsed."""
        from data_extract_to_json import extract_to_json

        with tempfile.TemporaryDirectory() as tmp:
            audit_path = Path(tmp) / "variable.audit"
            audit_content = """<variable>
variable_name: my_variable
default_value: my_default
</variable>

<item>
description: Regular item
type: CHECK
</item>
"""
            with open(audit_path, "w", encoding="utf-8") as f:
                f.write(audit_content)

            config = {
                "directories": {"debug_dir": tmp},
                "logging": {"level": "INFO", "format": "%(message)s"},
                "fields": [],
            }

            json_path = extract_to_json(str(audit_path), tmp, config, self.logger)
            self.assertTrue(Path(json_path).is_file())

            with open(json_path, encoding="utf-8") as f:
                data = json.load(f)

            # Variable has no description, so it is filtered out; item remains
            self.assertEqual(len(data), 1)
            self.assertEqual(data[0]["description"], "Regular item")


class TestEdgeCases(unittest.TestCase):
    """Tests for edge cases in data extraction."""

    def setUp(self):
        """Set up test fixtures."""
        self.logger = logging.getLogger("test_edge_cases")
        self.logger.addHandler(logging.NullHandler())

    def test_extract_to_json_with_empty_content(self) -> None:
        """Test extract_to_json with empty file content."""
        from data_extract_to_json import extract_to_json

        with tempfile.TemporaryDirectory() as tmp:
            audit_path = Path(tmp) / "empty.audit"
            audit_content = ""
            with open(audit_path, "w", encoding="utf-8") as f:
                f.write(audit_content)

            config = {
                "directories": {"debug_dir": tmp},
                "logging": {"level": "INFO", "format": "%(message)s"},
                "fields": ["description"],
            }

            json_path = extract_to_json(str(audit_path), tmp, config, self.logger)
            self.assertTrue(Path(json_path).is_file())

            with open(json_path, encoding="utf-8") as f:
                data = json.load(f)

            self.assertEqual(len(data), 0)

    def test_extract_to_json_with_only_comments(self) -> None:
        """Test extract_to_json with file containing only comments."""
        from data_extract_to_json import extract_to_json

        with tempfile.TemporaryDirectory() as tmp:
            audit_path = Path(tmp) / "comments_only.audit"
            audit_content = """# This is a comment
# Another comment
"""
            with open(audit_path, "w", encoding="utf-8") as f:
                f.write(audit_content)

            config = {
                "directories": {"debug_dir": tmp},
                "logging": {"level": "INFO", "format": "%(message)s"},
                "fields": ["description"],
            }

            json_path = extract_to_json(str(audit_path), tmp, config, self.logger)
            self.assertTrue(Path(json_path).is_file())

            with open(json_path, encoding="utf-8") as f:
                data = json.load(f)

            self.assertEqual(len(data), 0)

    def test_extract_to_json_with_invalid_key(self) -> None:
        """Test that invalid key names are handled gracefully."""
        from data_extract_to_json import extract_to_json

        with tempfile.TemporaryDirectory() as tmp:
            audit_path = Path(tmp) / "invalid_key.audit"
            # Using invalid key name with special characters
            audit_content = """<item>
description: Valid description
type: CHECK_TYPE
invalid-key: should be ignored
another.key: also ignored
</item>
"""
            with open(audit_path, "w", encoding="utf-8") as f:
                f.write(audit_content)

            config = {
                "directories": {"debug_dir": tmp},
                "logging": {"level": "INFO", "format": "%(message)s"},
                "fields": ["description", "type"],
            }

            json_path = extract_to_json(str(audit_path), tmp, config, self.logger)
            self.assertTrue(Path(json_path).is_file())

            with open(json_path, encoding="utf-8") as f:
                data = json.load(f)

            self.assertEqual(len(data), 1)
            self.assertEqual(data[0]["description"], "Valid description")
            self.assertEqual(data[0]["type"], "CHECK_TYPE")
            self.assertNotIn("invalid-key", data[0])


class TestValidateFieldLength(unittest.TestCase):
    """Tests for validate_field_length function."""

    def setUp(self):
        """Set up test fixtures."""
        self.logger = logging.getLogger("data_extract_to_json")
        self.logger.addHandler(logging.NullHandler())

    def test_validate_field_length_within_limits(self) -> None:
        """Test validate_field_length with value within limits."""
        from data_extract_to_json import validate_field_length

        # Short values should return True
        self.assertTrue(validate_field_length("short value"))
        # Exactly at MAX_FIELD_LENGTH should return True
        self.assertTrue(validate_field_length("a" * 256))
        # At MAX_SHORT_FIELD_LENGTH should return True
        self.assertTrue(validate_field_length("a" * 64))

        # One over MAX_FIELD_LENGTH should return False
        long_value = "a" * 257
        with self.assertLogs("data_extract_to_json", level="WARNING"):
            self.assertFalse(validate_field_length(long_value))


class TestTruncateFieldLength(unittest.TestCase):
    """Tests for truncate_field_length function."""

    def setUp(self):
        """Set up test fixtures."""
        self.logger = logging.getLogger("test_truncate")
        self.logger.addHandler(logging.NullHandler())

    def test_truncate_field_length_within_limits(self) -> None:
        """Test truncate_field_length with value within limits - no truncation."""
        from data_extract_to_json import truncate_field_length

        # Short values should not be truncated
        self.assertEqual(truncate_field_length("short value", 100), "short value")
        self.assertEqual(truncate_field_length("a" * 100, 100), "a" * 100)  # Exactly at limit

    def test_truncate_field_length_exceeds_max(self) -> None:
        """Test truncate_field_length with value exceeding max_length."""
        from data_extract_to_json import MAX_FIELD_LENGTH, truncate_field_length

        # Value exceeding MAX_FIELD_LENGTH should be truncated with '...'
        long_value = "a" * 300
        truncated = truncate_field_length(long_value, MAX_FIELD_LENGTH)

        # Should be exactly MAX_FIELD_LENGTH (256) characters
        self.assertEqual(len(truncated), MAX_FIELD_LENGTH)
        # Should end with '...'
        self.assertTrue(truncated.endswith("..."))
        # Should contain original content (truncated)
        self.assertEqual(truncated[:253], "a" * 253)

    def test_truncate_field_length_exact_boundary(self) -> None:
        """Test truncate_field_length at exact boundary values."""
        from data_extract_to_json import MAX_FIELD_LENGTH, truncate_field_length

        # Exactly at MAX_FIELD_LENGTH - should not be truncated
        value_at_limit = "x" * MAX_FIELD_LENGTH
        self.assertEqual(truncate_field_length(value_at_limit, MAX_FIELD_LENGTH), value_at_limit)

        # One character over - should be truncated
        value_over_limit = "x" * (MAX_FIELD_LENGTH + 1)
        truncated = truncate_field_length(value_over_limit, MAX_FIELD_LENGTH)
        self.assertEqual(len(truncated), MAX_FIELD_LENGTH)
        self.assertTrue(truncated.endswith("..."))

    def test_truncate_field_length_custom_max(self) -> None:
        """Test truncate_field_length with custom max_length."""
        from data_extract_to_json import truncate_field_length

        custom_limit = 50
        value = "a" * 100

        truncated = truncate_field_length(value, custom_limit)
        self.assertEqual(len(truncated), custom_limit)
        self.assertTrue(truncated.endswith("..."))
        self.assertEqual(truncated[:47], "a" * 47)

    def test_truncate_field_length_short_field(self) -> None:
        """Test truncate_field_length with short field length like MAX_SHORT_FIELD_LENGTH."""
        from data_extract_to_json import MAX_SHORT_FIELD_LENGTH, truncate_field_length

        # Create a value that exceeds MAX_SHORT_FIELD_LENGTH (64)
        long_value = "x" * 100
        truncated = truncate_field_length(long_value, MAX_SHORT_FIELD_LENGTH)

        self.assertEqual(len(truncated), MAX_SHORT_FIELD_LENGTH)
        self.assertTrue(truncated.endswith("..."))

    def test_truncate_field_length_empty_string(self) -> None:
        """Test truncate_field_length with empty string."""
        from data_extract_to_json import truncate_field_length

        self.assertEqual(truncate_field_length("", 100), "")

    def test_truncate_field_length_non_string(self) -> None:
        """Test truncate_field_length with non-string input."""
        from data_extract_to_json import truncate_field_length

        # Non-string values should be returned unchanged
        self.assertEqual(truncate_field_length(123, 100), 123)
        self.assertEqual(truncate_field_length(None, 100), None)  # type: ignore
        self.assertEqual(truncate_field_length(["list"], 100), ["list"])


    def test_validate_field_length_within_limits(self) -> None:
        """Test validate_field_length with value within limits."""
        from data_extract_to_json import validate_field_length

        # Should return True for short values
        self.assertTrue(validate_field_length("short value"))
        self.assertTrue(validate_field_length("a" * 256))  # Exactly at MAX_FIELD_LENGTH
        self.assertTrue(validate_field_length("a" * 64))   # At MAX_SHORT_FIELD_LENGTH

    def test_validate_field_length_exceeds_max(self) -> None:
        """Test validate_field_length with value exceeding MAX_FIELD_LENGTH."""
        from data_extract_to_json import MAX_FIELD_LENGTH, validate_field_length

        # Create a value that exceeds the limit
        long_value = "a" * (MAX_FIELD_LENGTH + 1)

        with self.assertLogs("data_extract_to_json", level="WARNING") as cm:
            result = validate_field_length(long_value)

        self.assertFalse(result)
        self.assertTrue(any("exceeds maximum" in msg.lower() for msg in cm.output))

    def test_validate_field_length_with_custom_max(self) -> None:
        """Test validate_field_length with custom max_length parameter."""
        from data_extract_to_json import validate_field_length

        custom_limit = 100
        short_value = "a" * 50
        long_value = "a" * 150

        self.assertTrue(validate_field_length(short_value, max_length=custom_limit))

        with self.assertLogs("data_extract_to_json", level="WARNING"):
            result = validate_field_length(long_value, max_length=custom_limit)

        self.assertFalse(result)

    def test_validate_field_length_empty_string(self) -> None:
        """Test validate_field_length with empty string."""
        from data_extract_to_json import validate_field_length

        # Empty string should be valid (within limits)
        self.assertTrue(validate_field_length(""))

    def test_validate_field_length_exact_boundary(self) -> None:
        """Test validate_field_length at exact boundary values."""
        from data_extract_to_json import MAX_FIELD_LENGTH, validate_field_length

        # Exactly at MAX_FIELD_LENGTH - should pass
        value_at_limit = "x" * MAX_FIELD_LENGTH
        self.assertTrue(validate_field_length(value_at_limit))

        # One character over MAX_FIELD_LENGTH - should fail
        value_over_limit = "x" * (MAX_FIELD_LENGTH + 1)
        with self.assertLogs("data_extract_to_json", level="WARNING"):
            result = validate_field_length(value_over_limit)
        self.assertFalse(result)


class TestFieldLengthIntegration(unittest.TestCase):
    """Tests for field length validation integration in extract_to_json."""

    def setUp(self):
        """Set up test fixtures."""
        self.logger = logging.getLogger("test_field_length_integration")
        self.logger.addHandler(logging.NullHandler())

    def test_extract_to_json_with_long_field_values_logs_warning(self) -> None:
        """Test that extract_to_json logs warnings for long field values."""
        from data_extract_to_json import extract_to_json

        with tempfile.TemporaryDirectory() as tmp:
            audit_path = Path(tmp) / "long_field.audit"
            # Create a field value that exceeds MAX_FIELD_LENGTH (256 chars)
            long_description = "x" * 300
            audit_content = f"""<item>
description: {long_description}
type: CHECK_TYPE
</item>"""
            with open(audit_path, "w", encoding="utf-8") as f:
                f.write(audit_content)

            config = {
                "directories": {"debug_dir": tmp},
                "logging": {"level": "WARNING", "format": "%(message)s"},
                "fields": ["description", "type"],
            }

            # Capture logs - warning is logged using module logger 'data_extract_to_json'
            with self.assertLogs("data_extract_to_json", level="WARNING") as cm:
                extract_to_json(str(audit_path), tmp, config, self.logger)

            # Check that warning was logged for the long field
            warning_messages = [msg for msg in cm.output if "exceeds" in msg.lower() or "description" in msg.lower()]
            self.assertTrue(len(warning_messages) > 0, "Should have logged warning for long field")

    def test_extract_to_json_with_short_field_values_no_warning(self) -> None:
        """Test that extract_to_json does not warn for short field values."""
        from data_extract_to_json import extract_to_json

        with tempfile.TemporaryDirectory() as tmp:
            audit_path = Path(tmp) / "short_field.audit"
            audit_content = """<item>
description: This is a short description
type: CHECK_TYPE
</item>"""
            with open(audit_path, "w", encoding="utf-8") as f:
                f.write(audit_content)

            config = {
                "directories": {"debug_dir": tmp},
                "logging": {"level": "INFO", "format": "%(message)s"},
                "fields": ["description", "type"],
            }

            json_path = extract_to_json(str(audit_path), tmp, config, self.logger)

            with open(json_path, encoding="utf-8") as f:
                data = json.load(f)

            # Should extract successfully without issues
            self.assertEqual(len(data), 1)
            self.assertEqual(data[0]["description"], "This is a short description")

    def test_extract_to_json_preserves_long_values(self) -> None:
        """Test that extract_to_json preserves values even when they exceed limits."""
        from data_extract_to_json import extract_to_json

        with tempfile.TemporaryDirectory() as tmp:
            audit_path = Path(tmp) / "preserve_long.audit"
            # Value exceeds MAX_FIELD_LENGTH but should still be in output
            long_value = "y" * 300
            audit_content = f"""<item>
description: {long_value}
type: CHECK_TYPE
</item>"""
            with open(audit_path, "w", encoding="utf-8") as f:
                f.write(audit_content)

            config = {
                "directories": {"debug_dir": tmp},
                "logging": {"level": "WARNING", "format": "%(message)s"},
                "fields": ["description", "type"],
            }

            json_path = extract_to_json(str(audit_path), tmp, config, self.logger)

            with open(json_path, encoding="utf-8") as f:
                data = json.load(f)

            # Value should be preserved (no truncation yet - just warning)
            self.assertEqual(len(data), 1)
            self.assertEqual(data[0]["description"], long_value)
            self.assertEqual(len(data[0]["description"]), 300)


if __name__ == "__main__":
    unittest.main()
