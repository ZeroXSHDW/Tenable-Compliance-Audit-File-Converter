import argparse
import contextlib
import json
import logging
import os
import sys
import time
from html import escape
from typing import Any

from audit_utils import sanitize_cell_value

# Gracefully handle openpyxl import
try:
    import openpyxl
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter
    OPENPYXL_AVAILABLE = True
except ImportError:
    openpyxl = None  # type: ignore
    Font = Border = Side = Alignment = PatternFill = None  # type: ignore
    get_column_letter = None  # type: ignore
    OPENPYXL_AVAILABLE = False

__version__ = "2.3.1"
__changelog__ = """
2.0.0:
- Initial implementation for converting JSON to XLSX
- Integrated with audit_utils for XLSX writing and dependency checks
- Enforces XLSX output, removes CSV support
- Sanitizes cell values for XLSX compatibility
- Logs processing steps and sanitization
2.0.1:
- Fixed 'format' error by using output_format
- Updated to support new folder structure
2.0.2:
- Added XLSX conversion logging with timing to debug/xlsx_conversion_log.txt
2.0.3:
- Added HTML output generation
- Uses platform-specific output directories
2.0.4:
- Added enhanced XLSX formatting (bold headers, auto-width columns,
  text wrapping, borders, alternating row colors, frozen rows)
2.0.5:
- Aligned folder creation with automatic setup in execute_all_scripts
- Removed master HTML references
2.0.6:
- Fixed error handling in main() to initialize logger before try block
- Removed redundant html import check (html is built-in)
2.0.8:
- Fixed openpyxl import to use graceful try/except handling
- Added OPENPYXL_AVAILABLE flag for dependency checking
- Added openpyxl availability check in write_xlsx function
2.0.9:
- Fixed redundant import of sanitize_cell_value in write_html function
- Removed unused parallel_processing variable
- Improved error messages in detect_audit_fields for file validation
- Fixed type annotation to use Tuple instead of tuple in audit_utils
2.2.0:
- Added comprehensive type hints for all function signatures
- Added validation and warnings for empty fields/items in XLSX/HTML generation
- Improved error handling and logging
- Added tests for edge cases (empty items, empty fields, empty JSON)
2.3.0:
- Modernized type annotations to PEP 585 builtin generics
- Fixed formula-injection prevention: values starting with '=' are stored as inline strings
2.3.1:
- Fixed process_file ignoring the configured output_format: XLSX is now only
  written when 'xlsx' is requested (HTML-only configs no longer emit XLSX)
- Added <meta charset="utf-8"> to HTML output so non-ASCII cell values render correctly
- Fixed filename derivation to use os.path.splitext + prefix strip (no str.replace)
"""

def setup_xlsx_conversion_logger(debug_dir: str, config: dict | None = None) -> logging.Logger:
    """Set up logger for XLSX conversions."""
    os.makedirs(debug_dir, exist_ok=True)
    log_file = os.path.join(debug_dir, "xlsx_conversion_log.txt")
    logger = logging.getLogger("xlsx_conversion")
    logger.setLevel(logging.INFO)

    # Clear existing handlers to avoid duplicates on re-initialization
    logger.handlers.clear()

    # Use provided config or default format
    if config and 'logging' in config:
        log_format = config['logging'].get('format', '%(asctime)s - %(levelname)s - %(message)s')
    else:
        log_format = '%(asctime)s - %(levelname)s - %(message)s'

    handler = logging.FileHandler(log_file, encoding='utf-8')
    handler.setFormatter(logging.Formatter(log_format))
    logger.addHandler(handler)
    return logger

def ensure_dependencies(logger: logging.Logger, output_formats: list[str]) -> None:
    """Ensure required dependencies are installed."""
    # Check if xlsx is in output_formats and openpyxl is needed
    if "xlsx" in output_formats and not OPENPYXL_AVAILABLE:
        logger.error("openpyxl is not installed. Install it using 'pip install openpyxl==3.1.3'")
        raise ImportError("openpyxl is not installed")
    # html is a built-in Python module, always available
    if "html" in output_formats:
        pass  # HTML is built-in, no extra dependency needed

def write_xlsx(
    xlsx_file: str,
    fields: list[str],
    items: list[dict[str, Any]],
    config: dict[str, Any],
    logger: logging.Logger,
) -> None:
    """Write items to an XLSX file with enhanced formatting."""
    if not OPENPYXL_AVAILABLE:
        logger.error("openpyxl is not installed, cannot write XLSX")
        raise ImportError("openpyxl is not installed")

    if not fields:
        logger.warning("No fields provided for XLSX output, creating empty workbook")

    if not items:
        logger.warning("No items to write to XLSX, creating workbook with headers only")

    try:
        wb = openpyxl.Workbook()
        ws = wb.active
        if ws is None:
            ws = wb.create_sheet()
        ws.title = "Audit Data"

        # Define styles
        bold_font = Font(bold=True)
        thin_border = Border(left=Side(style='thin'), right=Side(style='thin'),
                            top=Side(style='thin'), bottom=Side(style='thin'))
        wrap_alignment = Alignment(wrap_text=True, vertical='top')
        light_gray_fill = PatternFill(start_color='EEEEEE', end_color='EEEEEE', fill_type='solid')

        # Write headers
        for col_idx, field in enumerate(fields, start=1):
            cell = ws.cell(row=1, column=col_idx)
            cell.value = field
            cell.font = bold_font
            cell.border = thin_border
            cell.alignment = wrap_alignment

        # Write data rows
        for row_idx, item in enumerate(items, start=2):
            for col_idx, field in enumerate(fields, start=1):
                cell = ws.cell(row=row_idx, column=col_idx)
                cell.value = sanitize_cell_value(str(item.get(field, "")), field, xlsx_file)
                cell.border = thin_border
                cell.alignment = wrap_alignment
                # Apply alternating row colors
                if row_idx % 2 == 0:
                    cell.fill = light_gray_fill

        # Auto-adjust column widths
        for col_idx, field in enumerate(fields, start=1):
            max_length = max(
                len(str(field)),
                max((len(str(item.get(field, ""))) for item in items), default=0)
            )
            adjusted_width = min(max_length + 2, 50)  # Cap at 50 characters
            ws.column_dimensions[get_column_letter(col_idx)].width = adjusted_width

        # Freeze top row
        ws.freeze_panes = ws['A2']

        # Save workbook
        wb.save(xlsx_file)
        logger.info(f"Generated XLSX file: {xlsx_file} with enhanced formatting")
    except Exception as e:
        logger.error(f"Failed to write XLSX file {xlsx_file}: {e!s}")
        raise

def write_html(
    html_file: str,
    fields: list[str],
    items: list[dict[str, Any]],
    config: dict[str, Any],
    logger: logging.Logger,
) -> None:
    """Write items to an HTML file."""
    if not fields:
        logger.warning("No fields provided for HTML output, creating empty table")

    if not items:
        logger.warning("No items to write to HTML, creating table with headers only")

    try:
        with open(html_file, 'w', encoding='utf-8') as f:
            f.write("<!DOCTYPE html>\n<html>\n<head>\n")
            f.write("<meta charset=\"utf-8\">\n")
            f.write("<title>Audit Data</title>\n")
            f.write("<style>\n")
            f.write("table { border-collapse: collapse; width: 100%; }\n")
            f.write("th, td { border: 1px solid black; padding: 8px; text-align: left; }\n")
            f.write("th { background-color: #f2f2f2; }\n")
            f.write("</style>\n")
            f.write("</head>\n<body>\n")
            f.write("<h1>Audit Data</h1>\n")
            f.write("<table>\n")
            f.write("<tr>\n")
            for field in fields:
                f.write(f"<th>{escape(field)}</th>\n")
            f.write("</tr>\n")
            for item in items:
                f.write("<tr>\n")
                for field in fields:
                    value = item.get(field, "")
                    # Sanitize cell value for HTML compatibility (remove control characters)
                    sanitized_value = sanitize_cell_value(str(value), field, html_file)
                    f.write(f"<td>{escape(sanitized_value)}</td>\n")
                f.write("</tr>\n")
            f.write("</table>\n")
            f.write("</body>\n</html>")
        logger.info(f"Generated HTML file: {html_file}")
    except Exception as e:
        logger.error(f"Failed to write HTML file {html_file}: {e!s}")
        raise

def process_file(json_file: str, output_dir: str, config: dict[str, Any], logger: logging.Logger) -> None:
    """Process a JSON file to generate XLSX and HTML files."""
    # Ensure config has required directories
    debug_dir = config.get('directories', {}).get('debug_dir', 'debug')
    os.makedirs(debug_dir, exist_ok=True)

    # Initialize XLSX conversion logger early
    xlsx_logger = setup_xlsx_conversion_logger(debug_dir, config)

    try:
        # Validate input
        if not os.path.isfile(json_file):
            logger.error(f"JSON file {json_file} does not exist")
            xlsx_logger.error(f"JSON file {json_file} does not exist")
            return

        # Get platform-specific output directories
        output_config = config.get('output', {})
        xlsx_dir = output_config.get('xlsx_dir', os.path.join(output_dir, "xlsx"))
        html_dir = output_config.get('html_dir', os.path.join(output_dir, "html"))
        os.makedirs(xlsx_dir, exist_ok=True)
        os.makedirs(html_dir, exist_ok=True)

        # Ensure dependencies
        output_formats = output_config.get('output_format', ['xlsx'])
        # Ensure output_formats is a list
        if isinstance(output_formats, str):
            output_formats = [output_formats]
        ensure_dependencies(logger, output_formats)

        # Load JSON data
        start_time = time.time()
        with open(json_file, encoding='utf-8') as f:
            items: list[dict[str, Any]] = json.load(f)
        load_time = time.time() - start_time

        if not items:
            logger.warning(f"No items found in {json_file}")
            xlsx_logger.warning(f"No items found in {json_file}")
            return

        # Determine fields, ensuring 'description' is first
        fields = config.get('fields', [])
        if not fields:
            fields = ['description', *sorted({k for item in items for k in item if k != 'description'})]
            logger.info(f"Using detected fields for {json_file}: {fields}")
            xlsx_logger.info(f"Using detected fields for {json_file}: {fields}")

        filename = os.path.splitext(os.path.basename(json_file))[0]
        if filename.startswith("extracted_data_"):
            filename = filename[len("extracted_data_"):]

        write_time = 0.0
        xlsx_file = ""

        # Generate XLSX
        if 'xlsx' in output_formats:
            xlsx_file = os.path.join(xlsx_dir, f"extracted_{filename}.xlsx")
            start_write_time = time.time()
            write_xlsx(xlsx_file, fields, items, config, logger)
            write_time = time.time() - start_write_time

        # Generate HTML
        if 'html' in output_formats:
            html_file = os.path.join(html_dir, f"extracted_{filename}.html")
            write_html(html_file, fields, items, config, logger)

        # Log conversion details
        if xlsx_file:
            logger.info(f"Generated XLSX file: {xlsx_file} with {len(items)} rows")
            xlsx_logger.info(f"Converted {json_file} to {xlsx_file}:")
            xlsx_logger.info(f"  Items: {len(items)}")
            xlsx_logger.info(f"  Fields: {len(fields)} ({', '.join(fields)})")
            xlsx_logger.info(f"  JSON load time: {load_time:.3f} seconds")
            xlsx_logger.info(f"  XLSX write time: {write_time:.3f} seconds")
            xlsx_logger.info(f"  Total time: {load_time + write_time:.3f} seconds")
            xlsx_logger.info(f"  Average time per row: {(load_time + write_time) / len(items):.6f} seconds")

    except Exception as e:
        logger.error(f"Failed to process {json_file}: {e!s}")
        with contextlib.suppress(Exception):
            xlsx_logger.error(f"Failed to process {json_file}: {e!s}")
        raise

def main() -> None:
    """Main function for testing audit_extract_helper."""
    parser = argparse.ArgumentParser(description="Process JSON files to XLSX and HTML.")
    parser.add_argument("json_file", help="Input JSON file")
    parser.add_argument("output_dir", help="Output directory for XLSX and HTML")
    args = parser.parse_args()

    config: dict[str, Any] = {
        "directories": {"debug_dir": "debug"},
        "fields": ["description", "type", "cmd", "value"],
        "output": {"output_format": ["xlsx", "html"], "parallel_processing": True},
        "logging": {
            "level": "INFO",
            "format": "%(asctime)s - %(levelname)s - %(message)s"
        }
    }
    logger = logging.getLogger("audit_extract_helper")
    logger.setLevel(logging.INFO)
    # Clear any existing handlers to avoid duplicates
    logger.handlers.clear()
    os.makedirs(config['directories']['debug_dir'], exist_ok=True)
    handler = logging.FileHandler(os.path.join(config['directories']['debug_dir'], "extract_helper_main_log.txt"))
    handler.setFormatter(logging.Formatter(config['logging']['format']))
    logger.addHandler(handler)

    try:
        process_file(args.json_file, args.output_dir, config, logger)

    except Exception as e:
        logger.error(f"Execution failed: {e!s}")
        sys.exit(1)

if __name__ == "__main__":
    main()
