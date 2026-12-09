"""Unit tests for field_detection module.

Tests cover:
- detect_fields() function
- detect_all_fields() function
- Both portal_audits and flat layouts
- Edge cases and error handling
"""

from __future__ import annotations

import logging
import tempfile
import unittest
from pathlib import Path

from field_detection import detect_all_fields, detect_fields


class TestDetectFields(unittest.TestCase):
    """Tests for detect_fields function."""

    def setUp(self):
        """Set up test fixtures."""
        self.logger = logging.getLogger("test_field_detection")
        self.logger.addHandler(logging.NullHandler())

    def test_detect_fields_returns_set(self) -> None:
        """Test that detect_fields returns a set."""
        fixture_path = Path(__file__).resolve().parent / "fixtures" / "tiny.audit"
        result = detect_fields(str(fixture_path), self.logger)
        self.assertIsInstance(result, set)

    def test_detect_fields_finds_keys(self) -> None:
        """Test that detect_fields finds field keys in audit file."""
        fixture_path = Path(__file__).resolve().parent / "fixtures" / "tiny.audit"
        result = detect_fields(str(fixture_path), self.logger)
        self.assertIn("description", result)
        self.assertIn("type", result)
        self.assertIn("cmd", result)
        self.assertIn("value", result)
        self.assertIn("file", result)

    def test_detect_fields_empty_file(self) -> None:
        """Test detect_fields with empty file."""
        with tempfile.TemporaryDirectory() as tmp:
            audit_path = Path(tmp) / "empty.audit"
            audit_path.write_text("")

            result = detect_fields(str(audit_path), self.logger)
            self.assertEqual(result, set())

    def test_detect_fields_comments_only(self) -> None:
        """Test detect_fields with comments only."""
        with tempfile.TemporaryDirectory() as tmp:
            audit_path = Path(tmp) / "comments.audit"
            audit_path.write_text("# Comment 1\n# Comment 2\n")

            result = detect_fields(str(audit_path), self.logger)
            self.assertEqual(result, set())

    def test_detect_fields_nonexistent_file(self) -> None:
        """Test detect_fields with nonexistent file."""
        result = detect_fields("/nonexistent/file.audit", self.logger)
        self.assertEqual(result, set())

    def test_detect_fields_custom_item_block(self) -> None:
        """Test detect_fields finds keys in custom_item block."""
        with tempfile.TemporaryDirectory() as tmp:
            audit_path = Path(tmp) / "custom.audit"
            audit_path.write_text("<custom_item>\ndescription: Test\n</custom_item>")

            result = detect_fields(str(audit_path), self.logger)
            self.assertIn("description", result)

    def test_detect_fields_item_block(self) -> None:
        """Test detect_fields finds keys in item block."""
        with tempfile.TemporaryDirectory() as tmp:
            audit_path = Path(tmp) / "item.audit"
            audit_path.write_text("<item>\ntype: TEST\n</item>")

            result = detect_fields(str(audit_path), self.logger)
            self.assertIn("type", result)

    def test_detect_fields_variable_block(self) -> None:
        """Test detect_fields finds keys in variable block."""
        with tempfile.TemporaryDirectory() as tmp:
            audit_path = Path(tmp) / "variable.audit"
            audit_path.write_text("<variable>\nvalue: test\n</variable>")

            result = detect_fields(str(audit_path), self.logger)
            self.assertIn("value", result)

    def test_detect_fields_mixed_blocks(self) -> None:
        """Test detect_fields with multiple block types."""
        with tempfile.TemporaryDirectory() as tmp:
            audit_path = Path(tmp) / "mixed.audit"
            audit_path.write_text("""<item>
description: Item description
type: ITEM_TYPE
</item>

<custom_item>
description: Custom description
type: CUSTOM_TYPE
</custom_item>

<variable>
value: variable_value
</variable>
""")

            result = detect_fields(str(audit_path), self.logger)
            self.assertIn("description", result)
            self.assertIn("type", result)
            self.assertIn("value", result)

    def test_detect_fields_with_none_logger(self) -> None:
        """Test detect_fields with None logger defaults to module logger."""
        fixture_path = Path(__file__).resolve().parent / "fixtures" / "tiny.audit"
        result = detect_fields(str(fixture_path), None)
        self.assertIsInstance(result, set)

    def test_detect_fields_invalid_key_names_ignored(self) -> None:
        """Test that invalid key names are not included."""
        with tempfile.TemporaryDirectory() as tmp:
            audit_path = Path(tmp) / "invalid.audit"
            audit_path.write_text("""<item>
description: Valid
type: VALID
invalid-key: should be ignored
another.key: also ignored
</item>
""")

            result = detect_fields(str(audit_path), self.logger)
            self.assertIn("description", result)
            self.assertIn("type", result)
            self.assertNotIn("invalid-key", result)
            self.assertNotIn("another.key", result)


class TestDetectFieldsErrorHandling(unittest.TestCase):
    """Tests for error handling in detect_fields."""

    def setUp(self):
        """Set up test fixtures."""
        self.logger = logging.getLogger("test_field_detection_errors")
        self.logger.addHandler(logging.NullHandler())

    def test_detect_fields_exception_in_detect_audit_fields(self) -> None:
        """Test that detect_fields handles exceptions gracefully."""
        # Create a path that will cause an exception in detect_audit_fields
        # Using a directory path instead of a file
        with tempfile.TemporaryDirectory() as tmp:
            dir_path = Path(tmp) / "not_a_file"
            dir_path.mkdir()

            result = detect_fields(str(dir_path), self.logger)
            # Should return empty set on exception
            self.assertEqual(result, set())


class TestDetectAllFields(unittest.TestCase):
    """Tests for detect_all_fields function."""

    def setUp(self):
        """Set up test fixtures."""
        self.logger = logging.getLogger("test_field_detection_all")
        self.logger.addHandler(logging.NullHandler())

    def test_detect_all_fields_returns_set(self) -> None:
        """Test that detect_all_fields returns a set."""
        with tempfile.TemporaryDirectory() as tmp:
            audit_path = Path(tmp) / "platform" / "test.audit"
            audit_path.parent.mkdir(parents=True, exist_ok=True)
            audit_path.write_text("<item>\ndescription: Test\n</item>")

            result = detect_all_fields(tmp, self.logger)
            self.assertIsInstance(result, set)

    def test_detect_all_fields_flat_layout(self) -> None:
        """Test detect_all_fields with flat layout."""
        with tempfile.TemporaryDirectory() as tmp:
            # Create flat layout: <audit_dir>/<platform>/*.audit
            platform_dir = Path(tmp) / "platform1"
            platform_dir.mkdir(parents=True, exist_ok=True)

            audit_path = platform_dir / "test.audit"
            audit_path.write_text("<item>\ndescription: Test\ncmd: test_cmd\n</item>")

            result = detect_all_fields(tmp, self.logger)
            self.assertIn("description", result)
            self.assertIn("cmd", result)

    def test_detect_all_fields_portal_audits_layout(self) -> None:
        """Test detect_all_fields with portal_audits layout."""
        with tempfile.TemporaryDirectory() as tmp:
            # Create portal_audits layout
            portal_audits_dir = Path(tmp) / "portal_audits" / "platform1"
            portal_audits_dir.mkdir(parents=True, exist_ok=True)

            audit_path = portal_audits_dir / "test.audit"
            audit_path.write_text("<item>\ntype: TEST_TYPE\n</item>")

            result = detect_all_fields(tmp, self.logger)
            self.assertIn("type", result)

    def test_detect_all_fields_multiple_files(self) -> None:
        """Test detect_all_fields aggregates fields from multiple files."""
        with tempfile.TemporaryDirectory() as tmp:
            # Create multiple audit files
            platform_dir = Path(tmp) / "platform1"
            platform_dir.mkdir(parents=True, exist_ok=True)

            (platform_dir / "test1.audit").write_text("<item>\ndescription: First\n</item>")
            (platform_dir / "test2.audit").write_text("<item>\nvalue: Second\n</item>")

            result = detect_all_fields(tmp, self.logger)
            self.assertIn("description", result)
            self.assertIn("value", result)

    def test_detect_all_fields_multiple_platforms(self) -> None:
        """Test detect_all_fields with multiple platforms."""
        with tempfile.TemporaryDirectory() as tmp:
            # Create multiple platform directories
            platform1_dir = Path(tmp) / "platform1"
            platform2_dir = Path(tmp) / "platform2"
            platform1_dir.mkdir(parents=True, exist_ok=True)
            platform2_dir.mkdir(parents=True, exist_ok=True)

            (platform1_dir / "test.audit").write_text("<item>\ndescription: Platform1\n</item>")
            (platform2_dir / "test.audit").write_text("<item>\nvalue: Platform2\n</item>")

            result = detect_all_fields(tmp, self.logger)
            self.assertIn("description", result)
            self.assertIn("value", result)

    def test_detect_all_fields_excludes_debug_config(self) -> None:
        """Test detect_all_fields excludes debug, config, __pycache__ directories."""
        with tempfile.TemporaryDirectory() as tmp:
            platform_dir = Path(tmp) / "platform1"
            platform_dir.mkdir(parents=True, exist_ok=True)

            # Create valid audit file
            (platform_dir / "valid.audit").write_text("<item>\ndescription: Valid\n</item>")

            # Create debug directory with audit file (should be ignored)
            debug_dir = platform_dir / "debug"
            debug_dir.mkdir(parents=True, exist_ok=True)
            (debug_dir / "should_be_ignored.audit").write_text("<item>\nignored_key: ignored\n</item>")

            result = detect_all_fields(tmp, self.logger)
            self.assertIn("description", result)
            self.assertNotIn("ignored_key", result)

    def test_detect_all_fields_excludes_dot_prefix_dirs(self) -> None:
        """Test detect_all_fields excludes directories starting with dot."""
        with tempfile.TemporaryDirectory() as tmp:
            platform_dir = Path(tmp) / "platform1"
            platform_dir.mkdir(parents=True, exist_ok=True)

            # Create valid audit file
            (platform_dir / "valid.audit").write_text("<item>\ndescription: Valid\n</item>")

            # Create .hidden directory with audit file (should be ignored)
            hidden_dir = platform_dir / ".hidden"
            hidden_dir.mkdir(parents=True, exist_ok=True)
            (hidden_dir / "should_be_ignored.audit").write_text("<item>\nignored_key: ignored\n</item>")

            result = detect_all_fields(tmp, self.logger)
            self.assertIn("description", result)
            self.assertNotIn("ignored_key", result)

    def test_detect_all_fields_with_none_logger(self) -> None:
        """Test detect_all_fields with None logger defaults to module logger."""
        with tempfile.TemporaryDirectory() as tmp:
            platform_dir = Path(tmp) / "platform1"
            platform_dir.mkdir(parents=True, exist_ok=True)
            (platform_dir / "test.audit").write_text("<item>\ndescription: Test\n</item>")

            result = detect_all_fields(tmp, None)
            self.assertIsInstance(result, set)

    def test_detect_all_fields_empty_directory(self) -> None:
        """Test detect_all_fields with empty directory."""
        with tempfile.TemporaryDirectory() as tmp:
            result = detect_all_fields(tmp, self.logger)
            self.assertEqual(result, set())

    def test_detect_all_fields_layout_explicit(self) -> None:
        """Test detect_all_fields with explicit layout parameter."""
        with tempfile.TemporaryDirectory() as tmp:
            platform_dir = Path(tmp) / "platform1"
            platform_dir.mkdir(parents=True, exist_ok=True)
            (platform_dir / "test.audit").write_text("<item>\ntype: TEST\n</item>")

            # Explicit flat layout
            result = detect_all_fields(tmp, self.logger, layout="flat")
            self.assertIn("type", result)

    def test_detect_all_fields_no_platform_dirs(self) -> None:
        """Test detect_all_fields when audit_dir has no platform subdirectories."""
        with tempfile.TemporaryDirectory() as tmp:
            # Create a directory with no subdirectories (only debug would be ignored)
            # This tests the case where no platforms are found
            result = detect_all_fields(tmp, self.logger)
            self.assertEqual(result, set())


class TestFieldDetectionIntegration(unittest.TestCase):
    """Integration tests for field detection."""

    def setUp(self):
        """Set up test fixtures."""
        self.logger = logging.getLogger("test_field_detection_integration")
        self.logger.addHandler(logging.NullHandler())

    def test_full_pipeline_detect_fields(self) -> None:
        """Test full pipeline: detect_fields with real fixture."""
        fixture_path = Path(__file__).resolve().parent / "fixtures" / "tiny.audit"

        result = detect_fields(str(fixture_path), self.logger)

        # All keys from the tiny.audit fixture
        expected_keys = {"description", "type", "cmd", "value", "file"}
        self.assertEqual(result, expected_keys)

    def test_detect_fields_deduplicates(self) -> None:
        """Test that detect_fields deduplicates keys across multiple blocks."""
        with tempfile.TemporaryDirectory() as tmp:
            audit_path = Path(tmp) / "test.audit"
            audit_content = """<item>
description: First
type: TYPE1
</item>

<custom_item>
description: Second
type: TYPE2
</custom_item>
"""
            audit_path.write_text(audit_content)

            result = detect_fields(str(audit_path), self.logger)
            # Should deduplicate to unique keys
            self.assertEqual(result, {"description", "type"})


if __name__ == "__main__":
    unittest.main()
