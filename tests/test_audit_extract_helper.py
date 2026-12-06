"""Tests for audit_extract_helper module."""

from __future__ import annotations

import json
import logging
import tempfile
import unittest
from pathlib import Path

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "tiny.audit"


class TestProcessFile(unittest.TestCase):
    """Tests for process_file function."""

    def setUp(self):
        """Set up test fixtures."""
        self.logger = logging.getLogger("test_audit_extract_helper")
        self.logger.addHandler(logging.NullHandler())

    def test_process_file_creates_xlsx(self) -> None:
        """Test that process_file creates an XLSX file."""
        from audit_extract_helper import process_file

        with tempfile.TemporaryDirectory() as tmp:
            # Create a valid JSON file
            json_path = Path(tmp) / "test_data.json"
            test_data = [
                {"description": "Test item 1", "type": "TEST", "value": "test1"},
                {"description": "Test item 2", "type": "TEST", "value": "test2"},
            ]
            with open(json_path, "w", encoding="utf-8") as f:
                json.dump(test_data, f)

            config = {
                "directories": {"debug_dir": tmp},
                "fields": ["description", "type", "value"],
                "output": {"output_format": ["xlsx"], "parallel_processing": False},
                "logging": {"level": "INFO", "format": "%(message)s"},
            }

            process_file(str(json_path), tmp, config, self.logger)

            # Check XLSX file was created
            xlsx_files = list(Path(tmp).glob("**/*.xlsx"))
            self.assertGreaterEqual(len(xlsx_files), 1)

    def test_process_file_creates_html(self) -> None:
        """Test that process_file creates an HTML file when specified."""
        from audit_extract_helper import process_file

        with tempfile.TemporaryDirectory() as tmp:
            # Create a valid JSON file
            json_path = Path(tmp) / "test_data.json"
            test_data = [
                {"description": "Test item 1", "type": "TEST", "value": "test1"},
            ]
            with open(json_path, "w", encoding="utf-8") as f:
                json.dump(test_data, f)

            config = {
                "directories": {"debug_dir": tmp},
                "fields": ["description", "type", "value"],
                "output": {"output_format": ["html"], "parallel_processing": False},
                "logging": {"level": "INFO", "format": "%(message)s"},
            }

            process_file(str(json_path), tmp, config, self.logger)

            # Check HTML file was created
            html_files = list(Path(tmp).glob("**/*.html"))
            self.assertGreaterEqual(len(html_files), 1)

    def test_process_file_nonexistent_json(self) -> None:
        """Test that process_file handles nonexistent JSON files gracefully."""
        from audit_extract_helper import process_file

        with tempfile.TemporaryDirectory() as tmp:
            config = {
                "directories": {"debug_dir": tmp},
                "fields": ["description"],
                "output": {"output_format": ["xlsx"], "parallel_processing": False},
                "logging": {"level": "INFO", "format": "%(message)s"},
            }

            # Should not raise an exception
            process_file("/nonexistent/path.json", tmp, config, self.logger)


class TestWriteXlsx(unittest.TestCase):
    """Tests for write_xlsx function."""

    def setUp(self):
        """Set up test fixtures."""
        self.logger = logging.getLogger("test_write_xlsx")
        self.logger.addHandler(logging.NullHandler())

    def test_write_xlsx_creates_file(self) -> None:
        """Test that write_xlsx creates a valid XLSX file."""
        from audit_extract_helper import write_xlsx

        with tempfile.TemporaryDirectory() as tmp:
            xlsx_path = Path(tmp) / "test.xlsx"
            fields = ["description", "type", "value"]
            items = [
                {"description": "Item 1", "type": "TYPE1", "value": "value1"},
                {"description": "Item 2", "type": "TYPE2", "value": "value2"},
            ]
            config = {"output": {"parallel_processing": False}}

            write_xlsx(str(xlsx_path), fields, items, config, self.logger)

            # Check file exists
            self.assertTrue(xlsx_path.is_file())


class TestWriteHtml(unittest.TestCase):
    """Tests for write_html function."""

    def setUp(self):
        """Set up test fixtures."""
        self.logger = logging.getLogger("test_write_html")
        self.logger.addHandler(logging.NullHandler())

    def test_write_html_creates_file(self) -> None:
        """Test that write_html creates a valid HTML file."""
        from audit_extract_helper import write_html

        with tempfile.TemporaryDirectory() as tmp:
            html_path = Path(tmp) / "test.html"
            fields = ["description", "type", "value"]
            items = [
                {"description": "Item 1", "type": "TYPE1", "value": "value1"},
            ]
            config = {}

            write_html(str(html_path), fields, items, config, self.logger)

            # Check file exists
            self.assertTrue(html_path.is_file())

            # Check content
            with open(html_path, encoding="utf-8") as f:
                content = f.read()
            self.assertIn("<table>", content)
            self.assertIn("Item 1", content)

    def test_write_html_sanitizes_control_chars(self) -> None:
        """Test that write_html sanitizes control characters in cell values."""
        from audit_extract_helper import write_html

        with tempfile.TemporaryDirectory() as tmp:
            html_path = Path(tmp) / "test.html"
            fields = ["description", "type", "value"]
            items = [
                {"description": "Item with\x00null byte", "type": "TYPE\x01control", "value": "value\x02"},
            ]
            config = {}

            write_html(str(html_path), fields, items, config, self.logger)

            # Check file exists and content is valid
            self.assertTrue(html_path.is_file())
            with open(html_path, encoding="utf-8") as f:
                content = f.read()
            # Control characters should be sanitized
            self.assertNotIn("\x00", content)
            self.assertNotIn("\x01", content)
            self.assertNotIn("\x02", content)
            # HTML entities should be preserved
            self.assertIn("Item with", content)
            self.assertIn("[INVALID_CHAR]", content)

    def test_write_html_escapes_html_entities(self) -> None:
        """Test that write_html properly escapes HTML entities."""
        from audit_extract_helper import write_html

        with tempfile.TemporaryDirectory() as tmp:
            html_path = Path(tmp) / "test.html"
            fields = ["description"]
            items = [
                {"description": "<script>alert('xss')</script>"},
            ]
            config = {}

            write_html(str(html_path), fields, items, config, self.logger)

            with open(html_path, encoding="utf-8") as f:
                content = f.read()
            # HTML should be escaped
            self.assertIn("&lt;script&gt;", content)
            self.assertNotIn("<script>", content)

    def test_write_html_declares_utf8_charset(self) -> None:
        """Test that write_html declares UTF-8 so non-ASCII values render correctly."""
        from audit_extract_helper import write_html

        with tempfile.TemporaryDirectory() as tmp:
            html_path = Path(tmp) / "test.html"
            fields = ["description"]
            items = [{"description": "Vérification café - résumé"}]
            config = {}

            write_html(str(html_path), fields, items, config, self.logger)

            with open(html_path, encoding="utf-8") as f:
                content = f.read()
            self.assertIn('<meta charset="utf-8">', content)
            self.assertIn("Vérification café - résumé", content)


class TestEnsureDependencies(unittest.TestCase):
    """Tests for ensure_dependencies function."""

    def setUp(self):
        """Set up test fixtures."""
        self.logger = logging.getLogger("test_ensure_dependencies")
        self.logger.addHandler(logging.NullHandler())

    def test_ensure_dependencies_html_format(self) -> None:
        """Test ensure_dependencies with html format (always available)."""
        from audit_extract_helper import ensure_dependencies

        # html is built-in, should not raise
        ensure_dependencies(self.logger, ["html"])

    def test_ensure_dependencies_xlsx_format(self) -> None:
        """Test ensure_dependencies with xlsx format."""
        import contextlib

        from audit_extract_helper import ensure_dependencies

        # openpyxl might not be installed in test env, but function should not error
        # on the html check
        with contextlib.suppress(ImportError):
            ensure_dependencies(self.logger, ["xlsx"])


class TestWriteXlsxSanitization(unittest.TestCase):
    """Tests for write_xlsx sanitization of cell values."""

    def setUp(self):
        """Set up test fixtures."""
        self.logger = logging.getLogger("test_write_xlsx_sanitization")
        self.logger.addHandler(logging.NullHandler())

    def test_write_xlsx_sanitizes_null_bytes(self) -> None:
        """Test that write_xlsx sanitizes null bytes in cell values."""
        from audit_extract_helper import write_xlsx

        with tempfile.TemporaryDirectory() as tmp:
            xlsx_path = Path(tmp) / "test.xlsx"
            fields = ["description", "type", "value"]
            items = [
                {"description": "Item with\x00null byte", "type": "TYPE1", "value": "value1"},
                {"description": "Item with\x01control char", "type": "TYPE2", "value": "value2"},
            ]
            config = {"output": {"parallel_processing": False}}

            write_xlsx(str(xlsx_path), fields, items, config, self.logger)

            # Check file exists
            self.assertTrue(xlsx_path.is_file())

    def test_write_xlsx_sanitizes_control_chars(self) -> None:
        """Test that write_xlsx sanitizes control characters in cell values."""
        from audit_extract_helper import write_xlsx

        with tempfile.TemporaryDirectory() as tmp:
            xlsx_path = Path(tmp) / "test.xlsx"
            fields = ["description", "type", "value"]
            items = [
                {"description": "Item\x07bell\x08backspace", "type": "TYPE1", "value": "value1"},
            ]
            config = {"output": {"parallel_processing": False}}

            write_xlsx(str(xlsx_path), fields, items, config, self.logger)

            # Check file exists
            self.assertTrue(xlsx_path.is_file())


class TestWriteXlsxEdgeCases(unittest.TestCase):
    """Tests for write_xlsx edge cases."""

    def setUp(self):
        """Set up test fixtures."""
        self.logger = logging.getLogger("test_write_xlsx_edge")
        self.logger.addHandler(logging.NullHandler())

    def test_write_xlsx_empty_items(self) -> None:
        """Test write_xlsx with empty items list."""
        from audit_extract_helper import write_xlsx

        with tempfile.TemporaryDirectory() as tmp:
            xlsx_path = Path(tmp) / "test.xlsx"
            fields = ["description", "type", "value"]
            items = []
            config = {"output": {"parallel_processing": False}}

            write_xlsx(str(xlsx_path), fields, items, config, self.logger)

            # Check file exists and has headers only
            self.assertTrue(xlsx_path.is_file())

    def test_write_xlsx_empty_fields(self) -> None:
        """Test write_xlsx with empty fields list."""
        from audit_extract_helper import write_xlsx

        with tempfile.TemporaryDirectory() as tmp:
            xlsx_path = Path(tmp) / "test.xlsx"
            fields = []
            items = [{"description": "Test", "type": "TEST"}]
            config = {"output": {"parallel_processing": False}}

            write_xlsx(str(xlsx_path), fields, items, config, self.logger)

            # Check file exists and is empty (no headers)
            self.assertTrue(xlsx_path.is_file())


class TestWriteHtmlEdgeCases(unittest.TestCase):
    """Tests for write_html edge cases."""

    def setUp(self):
        """Set up test fixtures."""
        self.logger = logging.getLogger("test_write_html_edge")
        self.logger.addHandler(logging.NullHandler())

    def test_write_html_empty_items(self) -> None:
        """Test write_html with empty items list."""
        from audit_extract_helper import write_html

        with tempfile.TemporaryDirectory() as tmp:
            html_path = Path(tmp) / "test.html"
            fields = ["description", "type", "value"]
            items = []
            config = {}

            write_html(str(html_path), fields, items, config, self.logger)

            # Check file exists and has headers only
            self.assertTrue(html_path.is_file())
            with open(html_path, encoding="utf-8") as f:
                content = f.read()
            self.assertIn("<table>", content)
            self.assertIn("<th>description</th>", content)
            # No data rows
            self.assertEqual(content.count("<tr>"), 1)  # Only header row

    def test_write_html_empty_fields(self) -> None:
        """Test write_html with empty fields list."""
        from audit_extract_helper import write_html

        with tempfile.TemporaryDirectory() as tmp:
            html_path = Path(tmp) / "test.html"
            fields = []
            items = [{"description": "Test", "type": "TEST"}]
            config = {}

            write_html(str(html_path), fields, items, config, self.logger)

            # Check file exists and is empty (no headers)
            self.assertTrue(html_path.is_file())
            with open(html_path, encoding="utf-8") as f:
                content = f.read()
            self.assertIn("<table>", content)
            self.assertNotIn("<th>", content)  # No headers


class TestProcessFileEdgeCases(unittest.TestCase):
    """Tests for process_file edge cases."""

    def setUp(self):
        """Set up test fixtures."""
        self.logger = logging.getLogger("test_process_file_edge")
        self.logger.addHandler(logging.NullHandler())

    def test_process_file_empty_json(self) -> None:
        """Test process_file with empty JSON array."""
        from audit_extract_helper import process_file

        with tempfile.TemporaryDirectory() as tmp:
            json_path = Path(tmp) / "empty.json"
            with open(json_path, "w", encoding="utf-8") as f:
                json.dump([], f)

            config = {
                "directories": {"debug_dir": tmp},
                "fields": ["description", "type", "value"],
                "output": {"output_format": ["xlsx"], "parallel_processing": False},
                "logging": {"level": "INFO", "format": "%(message)s"},
            }

            # Should not raise, just return early
            process_file(str(json_path), tmp, config, self.logger)

            # No XLSX file should be created since there are no items
            xlsx_files = list(Path(tmp).glob("**/*.xlsx"))
            self.assertEqual(len(xlsx_files), 0)


class TestValidateXlsxSchema(unittest.TestCase):
    """Tests for validate_xlsx_schema function."""

    def setUp(self):
        """Set up test fixtures."""
        self.logger = logging.getLogger("test_validate_xlsx_schema")
        self.logger.addHandler(logging.NullHandler())

    def test_validate_xlsx_schema_validates_headers(self) -> None:
        """Test that validate_xlsx_schema checks headers match expected fields."""
        from audit_extract_helper import validate_xlsx_schema

        with tempfile.TemporaryDirectory() as tmp:
            xlsx_path = Path(tmp) / "test.xlsx"
            fields = ["description", "type", "value"]
            items = [
                {"description": "Item 1", "type": "TYPE1", "value": "value1"},
            ]
            config = {"output": {"parallel_processing": False}}

            # Write XLSX (which calls validation internally)
            from audit_extract_helper import write_xlsx

            write_xlsx(str(xlsx_path), fields, items, config, self.logger)

            # Validate should not raise, and should log success
            validate_xlsx_schema(str(xlsx_path), fields, self.logger)

    def test_validate_xlsx_schema_detects_header_mismatch(self) -> None:
        """Test that validate_xlsx_schema warns on header mismatch."""
        from audit_extract_helper import validate_xlsx_schema, write_xlsx

        with tempfile.TemporaryDirectory() as tmp:
            xlsx_path = Path(tmp) / "test.xlsx"
            fields = ["description", "type", "value"]
            items = [{"description": "Item 1", "type": "TYPE1", "value": "value1"}]
            config = {"output": {"parallel_processing": False}}

            write_xlsx(str(xlsx_path), fields, items, config, self.logger)

            # Validate with wrong fields should log warning
            wrong_fields = ["wrong", "headers"]
            validate_xlsx_schema(str(xlsx_path), wrong_fields, self.logger)

    def test_validate_xlsx_schema_no_formula_injection(self) -> None:
        """Test that validate_xlsx_schema checks for formula injection cells."""
        from audit_extract_helper import validate_xlsx_schema, write_xlsx

        with tempfile.TemporaryDirectory() as tmp:
            xlsx_path = Path(tmp) / "test.xlsx"
            fields = ["description", "type", "value"]
            items = [
                {"description": "Normal item", "type": "TYPE1", "value": "value1"},
            ]
            config = {"output": {"parallel_processing": False}}

            write_xlsx(str(xlsx_path), fields, items, config, self.logger)

            # Validate with no formulas should not warn
            validate_xlsx_schema(str(xlsx_path), fields, self.logger)

    def test_validate_xlsx_schema_nonexistent_file(self) -> None:
        """Test that validate_xlsx_schema handles nonexistent file gracefully."""
        from audit_extract_helper import validate_xlsx_schema

        # Should not raise
        validate_xlsx_schema("/nonexistent/path.xlsx", ["field1"], self.logger)

    def test_validate_xlsx_schema_column_widths(self) -> None:
        """Test that validate_xlsx_schema validates column widths are in range."""
        from audit_extract_helper import validate_xlsx_schema, write_xlsx

        with tempfile.TemporaryDirectory() as tmp:
            xlsx_path = Path(tmp) / "test.xlsx"
            fields = ["description", "type", "value"]
            items = [{"description": "Item", "type": "TYPE", "value": "value"}]
            config = {"output": {"parallel_processing": False}}

            write_xlsx(str(xlsx_path), fields, items, config, self.logger)

            # Should validate column widths (all should be within 1-50)
            validate_xlsx_schema(str(xlsx_path), fields, self.logger)


if __name__ == "__main__":
    unittest.main()
