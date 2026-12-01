"""Smoke tests for audit parsers (no Tenable tarball required)."""
from __future__ import annotations

import json
import logging
import tempfile
import unittest
from pathlib import Path

from audit_parse_detector import detect_missing_keys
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


if __name__ == "__main__":
    unittest.main()
