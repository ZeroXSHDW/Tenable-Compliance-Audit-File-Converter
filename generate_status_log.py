import glob
import json
import logging
import os
import re
import sys
import time
from datetime import datetime

from audit_utils import cached_config, setup_logger, validate_json_file

__version__ = "2.2.1"
__changelog__ = """
2.0.0:
- Initial implementation for generating status logs
- Integrated with audit_utils for logging and config
- Fixed NameError by importing sys
- Fixed NameError by using dict instead of Dict
- Added block count summary from extract logs
- Enhanced block count logging for all files
- Added retry logic for file access errors
2.0.1:
- Fixed extract log path to include audit_logs subdirectory
- Fixed variable shadowing bug in block count logging
- Added proper handling for missing openpyxl dependency
2.0.2:
- Fixed config access to handle missing 'directories' and 'debug_dir' keys
2.0.3:
- Removed erroneous self-import causing circular import error
- Added safe config dictionary access for debug_dir and logging config
- Added graceful openpyxl import handling at point of use (not module level)
2.0.4:
- Fixed type annotation to use Tuple instead of tuple in audit_utils for consistency
2.2.0:
- Improved code quality and consistency across the pipeline
- Added comprehensive test coverage for edge cases
- Enhanced logging and error handling throughout
- Added XLSX file detection and status reporting
2.2.1:
- Wired the --verbose CLI flag to the logger level (was parsed but unused)
- Added newline after block-count log entries so consecutive entries
  no longer run together on one line
- Fixed potential NameError in main() when config loading fails before
  the logger is created (fallback stderr logger added)
- Removed redundant debug_dir re-read inside the per-file retry loop
"""

def generate_status(output_dir: str, config: dict, logger: logging.Logger) -> None:
    """Generate a status log for processed files, including block counts."""
    try:
        output_dir = os.path.normpath(output_dir)
        if not os.path.isdir(output_dir):
            logger.error(f"Output directory {output_dir} does not exist or is not a directory")
            return

        # Search recursively in subdirectories (json/<platform>/, xlsx/<platform>/)
        json_files: list[str] = glob.glob(os.path.join(output_dir, "**", "extracted_data_*.json"), recursive=True)
        xlsx_files: list[str] = glob.glob(os.path.join(output_dir, "**", "extracted_*.xlsx"), recursive=True)

        debug_dir = config.get('directories', {}).get('debug_dir', 'debug')
        # Ensure debug_dir has a default if not set
        if not debug_dir:
            debug_dir = 'debug'
        log_file = os.path.join(debug_dir, "extract_parse_status_log.txt")

        # Ensure the directory exists
        os.makedirs(os.path.dirname(log_file), exist_ok=True)
        with open(log_file, 'a', encoding='utf-8') as f:
            f.write(f"\n# Status Log ({datetime.now().strftime('%Y-%m-%d %H:%M:%S')})\n")
            f.write(f"Output Directory: {output_dir}\n")
            f.write(f"JSON Files Found: {len(json_files)}\n")
            f.write(f"XLSX Files Found: {len(xlsx_files)}\n")

            for json_file in json_files:
                retry_count = 3
                for attempt in range(retry_count):
                    try:
                        if not validate_json_file(json_file, logger):
                            f.write(f"ERROR - Invalid JSON file {json_file}: Invalid format\n")
                            break

                        with open(json_file, encoding='utf-8') as jf:
                            items = json.load(jf)
                        item_count = len(items)
                        f.write(f"INFO - JSON file {json_file}: {item_count} items\n")

                        filename = os.path.basename(json_file).replace("extracted_data_", "").replace(".json", "")
                        extract_log = os.path.join(debug_dir, "audit_logs", f"extract_log_{filename}.txt")
                        if os.path.exists(extract_log):
                            with open(extract_log, encoding='utf-8') as ef:
                                content = ef.read()
                                block_match = re.search(
                                    r"Block counts: custom_item=(\d+), item=(\d+), variable=(\d+)",
                                    content
                                )
                                if block_match:
                                    custom_item_count = int(block_match.group(1))
                                    block_item_count = int(block_match.group(2))
                                    variable_count = int(block_match.group(3))
                                    f.write(
                                        f"INFO - Block counts for {json_file}: "
                                        f"custom_item={custom_item_count}, "
                                        f"item={block_item_count}, "
                                        f"variable={variable_count}, "
                                        f"total={custom_item_count + block_item_count + variable_count}\n"
                                    )
                                else:
                                    f.write(f"WARN - No block counts found in {extract_log}\n")
                        else:
                            f.write(f"WARN - Extract log {extract_log} not found\n")
                        break
                    except (OSError, PermissionError) as e:
                        if attempt < retry_count - 1:
                            logger.warning(f"Failed to access {json_file} on attempt {attempt + 1}: {e!s}. Retrying...")
                            time.sleep(1)
                        else:
                            logger.error(f"Failed to process JSON file {json_file} after {retry_count} attempts: {e!s}")
                            f.write(f"ERROR - Failed to process JSON file {json_file}: {e!s}\n")

            for xlsx_file in xlsx_files:
                try:
                    try:
                        import openpyxl
                    except ImportError:
                        logger.error("openpyxl is not installed, cannot process XLSX files")
                        f.write(f"ERROR - Cannot process XLSX file {xlsx_file}: openpyxl not installed\n")
                        continue
                    wb = openpyxl.load_workbook(xlsx_file)
                    ws = wb.active
                    if ws is None:
                        row_count = 0
                    else:
                        row_count = sum(1 for _ in ws.rows) - 1  # Exclude header
                    f.write(f"INFO - XLSX file {xlsx_file}: {row_count} rows\n")
                except Exception as e:
                    logger.error(f"Failed to process XLSX file {xlsx_file}: {e!s}")
                    f.write(f"ERROR - Invalid XLSX file {xlsx_file}: {e!s}\n")

            json_row_total = 0
            for json_file_path in json_files:
                if not validate_json_file(json_file_path, logger):
                    continue
                with open(json_file_path, encoding='utf-8') as jf_handle:
                    json_row_total += len(json.load(jf_handle))
            xlsx_row_total = 0
            try:
                import openpyxl
            except ImportError:
                logger.error("openpyxl is not installed, cannot process XLSX files")
            else:
                for xf in xlsx_files:
                    if not os.path.exists(xf):
                        continue
                    try:
                        wb = openpyxl.load_workbook(xf)
                        ws = wb.active
                        if ws is not None:
                            xlsx_row_total += sum(1 for _ in ws.rows) - 1
                    except Exception as e:
                        logger.warning(f"Could not read XLSX file {xf}: {e!s}")
            f.write(f"Summary - JSON Files: {len(json_files)}, XLSX Files: {len(xlsx_files)}, "
                    f"Valid Data Rows (json): {json_row_total}, "
                    f"Valid Data Rows (xlsx): {xlsx_row_total}\n")

        logger.info(f"Status log appended to {log_file}")

    except Exception as e:
        logger.error(f"Failed to generate status log: {e!s}")

def main() -> None:
    """Main function to generate status log."""
    import argparse
    parser = argparse.ArgumentParser(description="Generate status log for processed audit files.")
    parser.add_argument("output_dir", help="Directory containing output files")
    parser.add_argument("--verbose", action="store_true", help="Enable verbose logging")
    args = parser.parse_args()

    # Fallback logger so the exception handler below is always safe to use
    logger = logging.getLogger("status_log")
    if not logger.handlers:
        logger.addHandler(logging.StreamHandler(sys.stderr))
        logger.setLevel(logging.INFO)

    try:
        config = cached_config()
        debug_dir = config.get('directories', {}).get('debug_dir', 'debug')
        os.makedirs(debug_dir, exist_ok=True)

        logger = setup_logger(
            "status_log",
            os.path.join(debug_dir, "status_log_main_log.txt"),
            config
        )
        if args.verbose:
            logger.setLevel(logging.DEBUG)
            logger.debug("Verbose logging enabled")
        logger.info(f"Python version: {sys.version}")
        logger.info(f"Working directory: {os.getcwd()}")

        generate_status(args.output_dir, config, logger)

    except Exception as e:
        logger.error(f"Status log generation failed: {e!s}")
        sys.exit(1)

if __name__ == "__main__":
    main()
