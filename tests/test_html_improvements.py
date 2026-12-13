"""Tests for HTML rendering improvements (Task 3.2)."""

from __future__ import annotations

import logging
import tempfile
import unittest
from pathlib import Path


class TestWriteHtmlImprovements(unittest.TestCase):
    """Tests for improved HTML rendering features."""

    def setUp(self):
        """Set up test fixtures."""
        self.logger = logging.getLogger("test_write_html_improvements")
        self.logger.addHandler(logging.NullHandler())

    def test_write_html_has_thead_and_tbody(self) -> None:
        """Test that write_html uses proper table semantics with thead and tbody."""
        from audit_extract_helper import write_html

        with tempfile.TemporaryDirectory() as tmp:
            html_path = Path(tmp) / "test.html"
            fields = ["description", "type", "value"]
            items = [
                {"description": "Item 1", "type": "TYPE1", "value": "value1"},
            ]
            config = {}

            write_html(str(html_path), fields, items, config, self.logger)

            with open(html_path, encoding="utf-8") as f:
                content = f.read()

            # Should have thead and tbody sections
            self.assertIn("<thead>", content)
            self.assertIn("<tbody>", content)
            self.assertIn("</thead>", content)
            self.assertIn("</tbody>", content)

    def test_write_html_headers_in_thead(self) -> None:
        """Test that headers are inside thead section."""
        from audit_extract_helper import write_html

        with tempfile.TemporaryDirectory() as tmp:
            html_path = Path(tmp) / "test.html"
            fields = ["description", "type", "value"]
            items = [
                {"description": "Item 1", "type": "TYPE1", "value": "value1"},
            ]
            config = {}

            write_html(str(html_path), fields, items, config, self.logger)

            with open(html_path, encoding="utf-8") as f:
                content = f.read()

            # Headers should be in thead
            thead_start = content.find("<thead>")
            thead_end = content.find("</thead>")
            self.assertGreater(thead_start, 0)
            self.assertGreater(thead_end, thead_start)

            thead_content = content[thead_start:thead_end]
            self.assertIn('<th scope="col">description</th>', thead_content)
            self.assertIn('<th scope="col">type</th>', thead_content)
            self.assertIn('<th scope="col">value</th>', thead_content)

    def test_write_html_data_rows_in_tbody(self) -> None:
        """Test that data rows are inside tbody section."""
        from audit_extract_helper import write_html

        with tempfile.TemporaryDirectory() as tmp:
            html_path = Path(tmp) / "test.html"
            fields = ["description", "type", "value"]
            items = [
                {"description": "Item 1", "type": "TYPE1", "value": "value1"},
                {"description": "Item 2", "type": "TYPE2", "value": "value2"},
            ]
            config = {}

            write_html(str(html_path), fields, items, config, self.logger)

            with open(html_path, encoding="utf-8") as f:
                content = f.read()

            # Data rows should be in tbody
            tbody_start = content.find("<tbody>")
            tbody_end = content.find("</tbody>")
            self.assertGreater(tbody_start, 0)
            self.assertGreater(tbody_end, tbody_start)

            tbody_content = content[tbody_start:tbody_end]
            self.assertIn("<td>Item 1</td>", tbody_content)
            self.assertIn("<td>Item 2</td>", tbody_content)

    def test_write_html_th_has_scope_attribute(self) -> None:
        """Test that th elements have scope attribute for accessibility."""
        from audit_extract_helper import write_html

        with tempfile.TemporaryDirectory() as tmp:
            html_path = Path(tmp) / "test.html"
            fields = ["description", "type", "value"]
            items = [
                {"description": "Item 1", "type": "TYPE1", "value": "value1"},
            ]
            config = {}

            write_html(str(html_path), fields, items, config, self.logger)

            with open(html_path, encoding="utf-8") as f:
                content = f.read()

            # th elements should have scope="col" attribute
            self.assertIn('scope="col"', content)

    def test_write_html_css_has_font_family(self) -> None:
        """Test that CSS includes font-family styling."""
        from audit_extract_helper import write_html

        with tempfile.TemporaryDirectory() as tmp:
            html_path = Path(tmp) / "test.html"
            fields = ["description", "type", "value"]
            items = [
                {"description": "Item 1", "type": "TYPE1", "value": "value1"},
            ]
            config = {}

            write_html(str(html_path), fields, items, config, self.logger)

            with open(html_path, encoding="utf-8") as f:
                content = f.read()

            # CSS should include font-family
            self.assertIn("font-family", content)
            self.assertIn("Arial", content)

    def test_write_html_css_has_zebra_striping(self) -> None:
        """Test that CSS includes zebra striping for alternating rows."""
        from audit_extract_helper import write_html

        with tempfile.TemporaryDirectory() as tmp:
            html_path = Path(tmp) / "test.html"
            fields = ["description", "type", "value"]
            items = [
                {"description": "Item 1", "type": "TYPE1", "value": "value1"},
                {"description": "Item 2", "type": "TYPE2", "value": "value2"},
            ]
            config = {}

            write_html(str(html_path), fields, items, config, self.logger)

            with open(html_path, encoding="utf-8") as f:
                content = f.read()

            # CSS should include nth-child for zebra striping
            self.assertIn("nth-child", content)
            self.assertIn("even", content)

    def test_write_html_css_has_table_layout_fixed(self) -> None:
        """Test that CSS includes table-layout: fixed for consistent columns."""
        from audit_extract_helper import write_html

        with tempfile.TemporaryDirectory() as tmp:
            html_path = Path(tmp) / "test.html"
            fields = ["description", "type", "value"]
            items = [
                {"description": "Item 1", "type": "TYPE1", "value": "value1"},
            ]
            config = {}

            write_html(str(html_path), fields, items, config, self.logger)

            with open(html_path, encoding="utf-8") as f:
                content = f.read()

            # CSS should include table-layout: fixed
            self.assertIn("table-layout", content)
            self.assertIn("fixed", content)

    def test_write_html_css_has_overflow_handling(self) -> None:
        """Test that CSS includes overflow handling for long cell values."""
        from audit_extract_helper import write_html

        with tempfile.TemporaryDirectory() as tmp:
            html_path = Path(tmp) / "test.html"
            fields = ["description", "type", "value", "long_field"]
            items = [
                {"description": "Item 1", "type": "TYPE1", "value": "value1", "long_field": "Very long content that should be handled gracefully without breaking layout"},
            ]
            config = {}

            write_html(str(html_path), fields, items, config, self.logger)

            with open(html_path, encoding="utf-8") as f:
                content = f.read()

            # CSS should include overflow handling
            self.assertIn("overflow", content)
            # Could be text-overflow, overflow-wrap, or word-wrap
            self.assertTrue(
                "text-overflow" in content
                or "overflow-wrap" in content
                or "word-wrap" in content
            )

    def test_write_html_empty_items_still_has_thead_tbody(self) -> None:
        """Test that empty items still produce proper thead/tbody structure."""
        from audit_extract_helper import write_html

        with tempfile.TemporaryDirectory() as tmp:
            html_path = Path(tmp) / "test.html"
            fields = ["description", "type", "value"]
            items = []
            config = {}

            write_html(str(html_path), fields, items, config, self.logger)

            with open(html_path, encoding="utf-8") as f:
                content = f.read()

            # Should still have thead and tbody
            self.assertIn("<thead>", content)
            self.assertIn("<tbody>", content)
            self.assertIn("</thead>", content)
            self.assertIn("</tbody>", content)

            # thead should have headers
            self.assertIn('<th scope="col">description</th>', content)
            # tbody should be empty (no data rows)
            tbody_start = content.find("<tbody>")
            tbody_end = content.find("</tbody>")
            tbody_content = content[tbody_start:tbody_end]
            self.assertNotIn("<td>", tbody_content)

    def test_write_html_empty_fields_no_headers(self) -> None:
        """Test that empty fields list produces no headers."""
        from audit_extract_helper import write_html

        with tempfile.TemporaryDirectory() as tmp:
            html_path = Path(tmp) / "test.html"
            fields = []
            items = [{"description": "Test", "type": "TEST"}]
            config = {}

            write_html(str(html_path), fields, items, config, self.logger)

            with open(html_path, encoding="utf-8") as f:
                content = f.read()

            # Should not have thead since no fields
            self.assertNotIn("<thead>", content)
            self.assertNotIn("<th>", content)

    def test_write_html_structure_is_well_formed(self) -> None:
        """Test that HTML output is well-formed with proper nesting."""
        from audit_extract_helper import write_html

        with tempfile.TemporaryDirectory() as tmp:
            html_path = Path(tmp) / "test.html"
            fields = ["description", "type"]
            items = [
                {"description": "Item 1", "type": "TYPE1"},
            ]
            config = {}

            write_html(str(html_path), fields, items, config, self.logger)

            with open(html_path, encoding="utf-8") as f:
                content = f.read()

            # Basic structure checks
            self.assertTrue(content.startswith("<!DOCTYPE html>"))
            self.assertIn("<html", content)  # May have attributes like lang="en"
            self.assertIn("</html>", content)
            self.assertIn("<head>", content)
            self.assertIn("</head>", content)
            self.assertIn("<body>", content)
            self.assertIn("</body>", content)

            # Table structure
            self.assertIn("<table>", content)
            self.assertIn("</table>", content)
            # thead and tbody should be inside table
            table_start = content.find("<table>")
            table_end = content.find("</table>")
            table_content = content[table_start:table_end]
            self.assertIn("<thead>", table_content)
            self.assertIn("<tbody>", table_content)

    def test_write_html_escaping_still_works(self) -> None:
        """Test that HTML entity escaping still works with new structure."""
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

            # HTML should be escaped in tbody
            self.assertIn("&lt;script&gt;", content)
            self.assertNotIn("<script>", content)

    def test_write_html_utf8_still_works(self) -> None:
        """Test that UTF-8 encoding still works with new structure."""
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

    def test_write_html_has_viewport_meta(self) -> None:
        """Test that HTML includes viewport meta for mobile responsiveness."""
        from audit_extract_helper import write_html

        with tempfile.TemporaryDirectory() as tmp:
            html_path = Path(tmp) / "test.html"
            fields = ["description"]
            items = [{"description": "Test"}]
            config = {}

            write_html(str(html_path), fields, items, config, self.logger)

            with open(html_path, encoding="utf-8") as f:
                content = f.read()

            self.assertIn('<meta name="viewport"', content)
            self.assertIn("width=device-width", content)

    def test_write_html_handles_very_long_values(self) -> None:
        """Test that very long cell values are handled gracefully."""
        from audit_extract_helper import write_html

        with tempfile.TemporaryDirectory() as tmp:
            html_path = Path(tmp) / "test.html"
            fields = ["description"]
            long_value = "x" * 10000  # Very long value
            items = [{"description": long_value}]
            config = {}

            write_html(str(html_path), fields, items, config, self.logger)

            with open(html_path, encoding="utf-8") as f:
                content = f.read()

            # Should not crash, and content should be present
            self.assertIn("<table>", content)

    def test_write_html_handles_special_unicode(self) -> None:
        """Test that special Unicode characters are handled correctly."""
        from audit_extract_helper import write_html

        with tempfile.TemporaryDirectory() as tmp:
            html_path = Path(tmp) / "test.html"
            fields = ["description"]
            items = [
                {"description": "Emoji: 🎉 🚀 ✨"},
                # RUF001: Unicode characters intentionally used for testing
                {"description": "Unicode: α β γ δ"},  # noqa: RUF001
                {"description": "Math: ∑ ∫ ∞ ≈"},
            ]
            config = {}

            write_html(str(html_path), fields, items, config, self.logger)

            with open(html_path, encoding="utf-8") as f:
                content = f.read()

            # Emojis should be preserved
            self.assertIn("🎉", content)
            self.assertIn("🚀", content)

    def test_write_html_handles_empty_string_values(self) -> None:
        """Test that empty string values are handled correctly."""
        from audit_extract_helper import write_html

        with tempfile.TemporaryDirectory() as tmp:
            html_path = Path(tmp) / "test.html"
            fields = ["description", "type", "value"]
            items = [
                {"description": "", "type": "TEST", "value": "val"},  # Empty description
                {"description": "Item", "type": "", "value": "val"},  # Empty type
            ]
            config = {}

            write_html(str(html_path), fields, items, config, self.logger)

            with open(html_path, encoding="utf-8") as f:
                content = f.read()

            # Should have both rows
            rows = content.count("<tr>")
            self.assertEqual(rows, 3)  # 1 header + 2 data rows

    def test_write_html_has_hover_effect(self) -> None:
        """Test that CSS includes hover effect for row selection."""
        from audit_extract_helper import write_html

        with tempfile.TemporaryDirectory() as tmp:
            html_path = Path(tmp) / "test.html"
            fields = ["description"]
            items = [{"description": "Test"}]
            config = {}

            write_html(str(html_path), fields, items, config, self.logger)

            with open(html_path, encoding="utf-8") as f:
                content = f.read()

            self.assertIn(":hover", content)

    def test_write_html_has_sticky_columns(self) -> None:
        """Test that CSS includes sticky first column for better UX."""
        from audit_extract_helper import write_html

        with tempfile.TemporaryDirectory() as tmp:
            html_path = Path(tmp) / "test.html"
            fields = ["description", "type", "value"]
            items = [{"description": "Item 1", "type": "TYPE1", "value": "val1"}]
            config = {}

            write_html(str(html_path), fields, items, config, self.logger)

            with open(html_path, encoding="utf-8") as f:
                content = f.read()

            self.assertIn("position: sticky", content)


class TestWriteHtmlResponsiveFeatures(unittest.TestCase):
    """Tests for HTML responsive features."""

    def setUp(self):
        """Set up test fixtures."""
        self.logger = logging.getLogger("test_responsive")
        self.logger.addHandler(logging.NullHandler())

    def test_write_html_has_table_container(self) -> None:
        """Test that HTML has a container div for horizontal scroll."""
        from audit_extract_helper import write_html

        with tempfile.TemporaryDirectory() as tmp:
            html_path = Path(tmp) / "test.html"
            fields = ["description", "type", "value", "col4", "col5", "col6", "col7", "col8"]
            items = [{"description": "Item 1", "type": "TYPE1", "value": "val1",
                      "col4": "v4", "col5": "v5", "col6": "v6", "col7": "v7", "col8": "v8"}]
            config = {}

            write_html(str(html_path), fields, items, config, self.logger)

            with open(html_path, encoding="utf-8") as f:
                content = f.read()

            self.assertIn('class="table-container"', content)
            self.assertIn("overflow-x: auto", content)

    def test_write_html_has_media_queries(self) -> None:
        """Test that CSS includes media queries for different screen sizes."""
        from audit_extract_helper import write_html

        with tempfile.TemporaryDirectory() as tmp:
            html_path = Path(tmp) / "test.html"
            fields = ["description"]
            items = [{"description": "Test"}]
            config = {}

            write_html(str(html_path), fields, items, config, self.logger)

            with open(html_path, encoding="utf-8") as f:
                content = f.read()

            self.assertIn("@media (max-width: 768px)", content)
            self.assertIn("@media (max-width: 480px)", content)


if __name__ == "__main__":
    unittest.main()
