"""Smoke tests for audit parsers (no Tenable tarball required)."""
from __future__ import annotations

import json
import logging
import tempfile
import unittest
from pathlib import Path

from audit_parse_detector import detect_missing_keys, detect_audit_fields
from data_extract_to_json import extract_to_json

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "tiny.audit"


class TestAuditParseSmoke(unittest.TestCase):
    def test_fixture_exists(self) -> None:
        self.assertTrue(FIXTURE.is_file(), f"Missing fixture: {FIXTURE}")

    def test_detect_missing_keys(self) -> None:
        missing, unexpected = detect_missing_keys(str(FIXTURE), {"description", "type", "cmd", "value"})
        # "description", "type", "cmd" are in config_fields and present in the file,
        # so they should NOT be missing and NOT be unexpected
        self.assertNotIn("description", missing)
        self.assertNotIn("type", missing)
        self.assertNotIn("cmd", missing)
        # "value" is in the file, so it should NOT be missing
        self.assertNotIn("value", missing)
        # "file" is unexpected (in the file but not in config fields)
        self.assertIn("file", unexpected)
        # No keys should be missing since all config fields are present
        self.assertEqual(missing, set())

    def test_extract_to_json(self) -> None:
        logger = logging.getLogger("test_audit_parse_smoke")
        logger.addHandler(logging.NullHandler())
        with tempfile.TemporaryDirectory() as tmp:
            config = {
                "directories": {"debug_dir": tmp},
                "logging": {"level": "INFO", "format": "%(message)s"},
                "fields": ["description", "type", "cmd", "value", "file"],
            }
            json_path = extract_to_json(str(FIXTURE), tmp, config, logger)
            self.assertTrue(Path(json_path).is_file())
            with open(json_path, encoding="utf-8") as fh:
                data = json.load(fh)
            items = data if isinstance(data, list) else data.get("items", data)
            self.assertIsInstance(items, list)
            self.assertGreaterEqual(len(items), 1)
            self.assertTrue(any(item.get("description") for item in items))


class TestAuditParserMoreTests(unittest.TestCase):
    """Additional tests for audit_parse_detector module."""

    def setUp(self):
        """Set up test fixtures."""
        self.logger = logging.getLogger("test_audit_parser_more")
        self.logger.addHandler(logging.NullHandler())

    def test_detect_audit_fields_returns_tuple(self) -> None:
        """Test that detect_audit_fields returns a tuple of three sets."""
        all_keys, missing_keys, unexpected_keys = detect_audit_fields(
            str(FIXTURE), {"description", "type"}
        )
        self.assertIsInstance(all_keys, set)
        self.assertIsInstance(missing_keys, set)
        self.assertIsInstance(unexpected_keys, set)

    def test_detect_audit_fields_nonexistent_file(self) -> None:
        """Test that detect_audit_fields handles nonexistent files gracefully."""
        all_keys, missing_keys, unexpected_keys = detect_audit_fields(
            "/nonexistent/file.audit", {"description", "type"}
        )
        self.assertEqual(all_keys, set())
        self.assertEqual(missing_keys, set())
        self.assertEqual(unexpected_keys, set())

    def test_detect_audit_fields_wrong_extension(self) -> None:
        """Test that detect_audit_fields warns for wrong file extension."""
        with tempfile.TemporaryDirectory() as tmp:
            # Create a file with wrong extension
            wrong_ext_path = Path(tmp) / "test.txt"
            wrong_ext_path.write_text("<item>\ndescription: Test\n</item>")
            
            all_keys, missing_keys, unexpected_keys = detect_audit_fields(
                str(wrong_ext_path), {"description", "type"}
            )
            # Should still process the file despite wrong extension
            self.assertIn("description", all_keys)

    def test_detect_audit_fields_all_present(self) -> None:
        """Test when all config fields are present in the file."""
        all_keys, missing_keys, unexpected_keys = detect_audit_fields(
            str(FIXTURE), {"description", "type", "cmd", "value", "file"}
        )
        self.assertEqual(missing_keys, set())

    def test_detect_audit_fields_some_missing(self) -> None:
        """Test when some config fields are missing from the file."""
        all_keys, missing_keys, unexpected_keys = detect_audit_fields(
            str(FIXTURE), {"description", "type", "cmd", "value", "nonexistent_key", "another_missing"}
        )
        self.assertIn("nonexistent_key", missing_keys)
        self.assertIn("another_missing", missing_keys)

    def test_detect_audit_fields_catches_all_block_types(self) -> None:
        """Test that detect_audit_fields finds keys in custom_item, item, and variable blocks."""
        with tempfile.TemporaryDirectory() as tmp:
            audit_path = Path(tmp) / "mixed.audit"
            audit_content = """<custom_item>
description: Custom item description
type: CUSTOM
</custom_item>

<item>
description: Regular item description
type: ITEM
</item>

<variable>
description: Variable description
type: VARIABLE
</variable>
"""
            with open(audit_path, 'w', encoding='utf-8') as f:
                f.write(audit_content)

            all_keys, _, _ = detect_audit_fields(str(audit_path), {"description", "type"})
            
            self.assertIn("description", all_keys)
            self.assertIn("type", all_keys)


class TestAuditParserEdgeCases(unittest.TestCase):
    """Edge case tests for audit_parse_detector module."""

    def setUp(self):
        """Set up test fixtures."""
        self.logger = logging.getLogger("test_audit_parser_edge")
        self.logger.addHandler(logging.NullHandler())

    def test_detect_audit_fields_empty_file(self) -> None:
        """Test detect_audit_fields with empty file."""
        with tempfile.TemporaryDirectory() as tmp:
            audit_path = Path(tmp) / "empty.audit"
            audit_path.write_text("")
            
            all_keys, missing_keys, unexpected_keys = detect_audit_fields(
                str(audit_path), {"description", "type"}
            )
            self.assertEqual(all_keys, set())
            self.assertEqual(missing_keys, {"description", "type"})
            self.assertEqual(unexpected_keys, set())

    def test_detect_audit_fields_comments_only(self) -> None:
        """Test detect_audit_fields with comments only."""
        with tempfile.TemporaryDirectory() as tmp:
            audit_path = Path(tmp) / "comments.audit"
            audit_path.write_text("# This is a comment\n# Another comment\n")
            
            all_keys, missing_keys, unexpected_keys = detect_audit_fields(
                str(audit_path), {"description", "type"}
            )
            self.assertEqual(all_keys, set())
            self.assertEqual(missing_keys, {"description", "type"})

    def test_detect_audit_fields_invalid_keys(self) -> None:
        """Test that invalid key names are not included in all_keys."""
        with tempfile.TemporaryDirectory() as tmp:
            audit_path = Path(tmp) / "invalid.audit"
            audit_path.write_text("""<item>
description: Valid item
type: TEST
invalid-key: should be ignored
another.key: also ignored
</item>""")
            
            all_keys, _, _ = detect_audit_fields(
                str(audit_path), {"description", "type"}
            )
            self.assertIn("description", all_keys)
            self.assertIn("type", all_keys)
            self.assertNotIn("invalid-key", all_keys)
            self.assertNotIn("another.key", all_keys)

    def test_detect_missing_keys_backward_compatibility(self) -> None:
        """Test that detect_missing_keys still works for backward compatibility."""
        missing, unexpected = detect_missing_keys(
            str(FIXTURE), {"description", "type", "cmd", "value"}
        )
        self.assertIsInstance(missing, set)
        self.assertIsInstance(unexpected, set)
        self.assertEqual(missing, set())
        self.assertIn("file", unexpected)


if __name__ == "__main__":
    unittest.main()
