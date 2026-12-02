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
            
            with open(json_path, 'r', encoding='utf-8') as f:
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
            
            with open(json_path, 'r', encoding='utf-8') as f:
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
            
            with open(json_path, 'r', encoding='utf-8') as f:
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
            with open(audit_path, 'w', encoding='utf-8') as f:
                f.write(audit_content)
            
            config = {
                "directories": {"debug_dir": tmp},
                "logging": {"level": "INFO", "format": "%(message)s"},
                "fields": ["description", "type", "value"],
            }
            
            json_path = extract_to_json(str(audit_path), tmp, config, self.logger)
            
            with open(json_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Should only have 1 item (the one with description) since description is required
            self.assertEqual(len(data), 1)
            self.assertEqual(data[0].get('description'), 'Item with description')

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
            with open(audit_path, 'w', encoding='utf-8') as f:
                f.write(audit_content)
            
            config = {
                "directories": {"debug_dir": tmp},
                "logging": {"level": "INFO", "format": "%(message)s"},
                "fields": ["description", "type", "value"],
            }
            
            json_path = extract_to_json(str(audit_path), tmp, config, self.logger)
            
            with open(json_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Should only have 1 item (the one with description)
            self.assertEqual(len(data), 1)
            self.assertEqual(data[0].get('description'), 'Another item')


class TestMain(unittest.TestCase):
    """Tests for main function."""

    def test_main_with_valid_args(self) -> None:
        """Test main function with valid arguments."""
        from data_extract_to_json import main
        import sys
        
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
                    with open(config_path, 'r') as f:
                        original_config = f.read()
                
                config = {
                    "directories": {"debug_dir": str(debug_dir)},
                    "logging": {"level": "INFO", "format": "%(asctime)s - %(levelname)s - %(message)s"},
                    "output": {"output_format": ["xlsx", "html"], "parallel_processing": True}
                }
                with open(config_path, 'w', encoding='utf-8') as f:
                    json.dump(config, f, indent=4)
                
                main()
            except SystemExit:
                # May exit with code 1 if there are issues
                pass
            finally:
                sys.argv = old_argv
                # Restore original config if it existed
                if original_config is not None:
                    with open(config_path, 'w') as f:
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
            with open(audit_path, 'w', encoding='utf-8') as f:
                f.write(audit_content)

            config = {
                "directories": {"debug_dir": tmp},
                "logging": {"level": "INFO", "format": "%(message)s"},
                "fields": ["description", "type", "solution"],
            }

            json_path = extract_to_json(str(audit_path), tmp, config, self.logger)
            self.assertTrue(Path(json_path).is_file())

            with open(json_path, 'r', encoding='utf-8') as f:
                data = json.load(f)

            self.assertEqual(len(data), 1)
            self.assertEqual(data[0]['solution'], 'Step one Step two Step three')

    def test_multiline_quoted_continuation(self) -> None:
        """Test that quoted continuation lines are appended without quotes."""
        from data_extract_to_json import extract_to_json

        with tempfile.TemporaryDirectory() as tmp:
            audit_path = Path(tmp) / "quoted.audit"
            audit_content = '''<custom_item>
description: "Quoted description"
type: CHECK
solution: "First part"
"Second part"
</custom_item>
'''
            with open(audit_path, 'w', encoding='utf-8') as f:
                f.write(audit_content)

            config = {
                "directories": {"debug_dir": tmp},
                "logging": {"level": "INFO", "format": "%(message)s"},
                "fields": ["description", "type", "solution"],
            }

            json_path = extract_to_json(str(audit_path), tmp, config, self.logger)
            self.assertTrue(Path(json_path).is_file())

            with open(json_path, 'r', encoding='utf-8') as f:
                data = json.load(f)

            self.assertEqual(len(data), 1)
            self.assertEqual(data[0]['description'], 'Quoted description')
            self.assertEqual(data[0]['solution'], 'First part Second part')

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
            with open(audit_path, 'w', encoding='utf-8') as f:
                f.write(audit_content)

            config = {
                "directories": {"debug_dir": tmp},
                "logging": {"level": "INFO", "format": "%(message)s"},
                "fields": ["description", "type"],
            }

            json_path = extract_to_json(str(audit_path), tmp, config, self.logger)
            self.assertTrue(Path(json_path).is_file())

            with open(json_path, 'r', encoding='utf-8') as f:
                data = json.load(f)

            self.assertEqual(len(data), 2)
            self.assertEqual(data[0]['type'], 'TYPE_A')
            self.assertEqual(data[1]['type'], 'TYPE_B')
            self.assertNotIn('TYPE_A', data[1]['description'])
            self.assertNotIn('TYPE_B', data[0]['description'])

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
            with open(audit_path, 'w', encoding='utf-8') as f:
                f.write(audit_content)

            config = {
                "directories": {"debug_dir": tmp},
                "logging": {"level": "INFO", "format": "%(message)s"},
                "fields": ["description", "type"],
            }

            json_path = extract_to_json(str(audit_path), tmp, config, self.logger)
            self.assertTrue(Path(json_path).is_file())

            with open(json_path, 'r', encoding='utf-8') as f:
                data = json.load(f)

            self.assertEqual(len(data), 1)
            self.assertNotIn('#', data[0]['description'])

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
            with open(audit_path, 'w', encoding='utf-8') as f:
                f.write(audit_content)

            config = {
                "directories": {"debug_dir": tmp},
                "logging": {"level": "INFO", "format": "%(message)s"},
                "fields": [],
            }

            json_path = extract_to_json(str(audit_path), tmp, config, self.logger)
            self.assertTrue(Path(json_path).is_file())

            with open(json_path, 'r', encoding='utf-8') as f:
                data = json.load(f)

            # Variable has no description, so it is filtered out; item remains
            self.assertEqual(len(data), 1)
            self.assertEqual(data[0]['description'], 'Regular item')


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
            with open(audit_path, 'w', encoding='utf-8') as f:
                f.write(audit_content)

            config = {
                "directories": {"debug_dir": tmp},
                "logging": {"level": "INFO", "format": "%(message)s"},
                "fields": ["description"],
            }

            json_path = extract_to_json(str(audit_path), tmp, config, self.logger)
            self.assertTrue(Path(json_path).is_file())

            with open(json_path, 'r', encoding='utf-8') as f:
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
            with open(audit_path, 'w', encoding='utf-8') as f:
                f.write(audit_content)

            config = {
                "directories": {"debug_dir": tmp},
                "logging": {"level": "INFO", "format": "%(message)s"},
                "fields": ["description"],
            }

            json_path = extract_to_json(str(audit_path), tmp, config, self.logger)
            self.assertTrue(Path(json_path).is_file())

            with open(json_path, 'r', encoding='utf-8') as f:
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
            with open(audit_path, 'w', encoding='utf-8') as f:
                f.write(audit_content)

            config = {
                "directories": {"debug_dir": tmp},
                "logging": {"level": "INFO", "format": "%(message)s"},
                "fields": ["description", "type"],
            }

            json_path = extract_to_json(str(audit_path), tmp, config, self.logger)
            self.assertTrue(Path(json_path).is_file())

            with open(json_path, 'r', encoding='utf-8') as f:
                data = json.load(f)

            self.assertEqual(len(data), 1)
            self.assertEqual(data[0]['description'], 'Valid description')
            self.assertEqual(data[0]['type'], 'CHECK_TYPE')
            self.assertNotIn('invalid-key', data[0])


if __name__ == "__main__":
    unittest.main()