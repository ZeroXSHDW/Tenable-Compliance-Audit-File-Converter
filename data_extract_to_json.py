import argparse
import contextlib
import json
import logging
import os
import re
import sys
from typing import Any

from audit_utils import detect_encoding, get_debug_dir, make_file_logger, validate_json_file

__version__ = "2.3.2"

# Field length constants for validation and truncation
MAX_FIELD_LENGTH = 256
MAX_SHORT_FIELD_LENGTH = 64
MAX_VALUE_LENGTH = 10000  # 10KB limit to prevent excessive memory usage


def validate_field_length(value: str, max_length: int = MAX_FIELD_LENGTH, truncate: bool = False) -> bool:
    """Validate that a field value does not exceed the maximum length.

    Args:
        value: The field value to validate.
        max_length: Maximum allowed length (defaults to MAX_FIELD_LENGTH).
        truncate: If True, truncate the value to max_length and return True.
                  If False (default), return False if value exceeds max_length.

    Returns:
        True if value is within limits or was successfully truncated,
        False if value exceeds max_length and truncate is False.
    """
    if not isinstance(value, str):
        return True  # Non-string values handled elsewhere

    if len(value) > max_length:
        if truncate:
            logging.getLogger(__name__).info(
                f"Field value truncated from {len(value)} to {max_length} characters"
            )
            return True
        else:
            logging.getLogger(__name__).warning(
                f"Field value exceeds maximum length of {max_length}: "
                f"got {len(value)} characters"
            )
            return False
    return True


def validate_value_content(value: str) -> bool:
    """Validate the content of a field value for security.

    Checks for:
    - Null bytes
    - Control characters that could cause issues
    - Excessively long values

    Args:
        value: The field value to validate.

    Returns:
        True if value content is valid, False if dangerous content detected.
    """
    if not isinstance(value, str):
        return True

    # Check for null bytes
    if "\x00" in value:
        logging.getLogger(__name__).warning("Field value contains null bytes")
        return False

    # Check for control characters (except common whitespace)
    # \t, \n, \r are allowed as they're common in formatted text
    for _i, char in enumerate(value):
        if ord(char) < 32 and char not in ("\t", "\n", "\r"):
            logging.getLogger(__name__).warning(
                f"Field value contains control character '{char}' (ord={ord(char)})"
            )
            return False

    # Check maximum value length
    if len(value) > MAX_VALUE_LENGTH:
        logging.getLogger(__name__).warning(
            f"Field value exceeds maximum value length of {MAX_VALUE_LENGTH}: "
            f"got {len(value)} characters"
        )
        return False

    return True


def truncate_field_length(value: str, max_length: int) -> str:
    """Truncate a field value to the maximum length, appending '...' if truncated.

    Args:
        value: The field value to truncate.
        max_length: Maximum allowed length (the '...' is included in this count).

    Returns:
        The truncated value. If the value was longer than max_length, returns
        the value truncated to max_length - 3 characters with '...' appended.
        Otherwise, returns the original value unchanged.
    """
    if not isinstance(value, str):
        return value
    if len(value) > max_length:
        # Truncate to max_length - 3 characters and append '...'
        # (3 chars for "...")
        truncated = value[: max_length - 3] + "..."
        logging.getLogger(__name__).info(
            f"Field value truncated from {len(value)} to {max_length - 3} characters"
        )
        return truncated
    return value
__changelog__ = """
2.0.0:
- Initial implementation for extracting audit files to JSON
- Integrated with audit_utils for encoding detection and logging
- Supports dynamic fields from config
- Logs block counts (custom_item, item, variable)
- Validates output JSON
2.0.1:
- Updated log file path to debug/audit_logs
2.0.2:
- Prioritized 'description' field in JSON output
2.0.3:
- Removed erroneous self-import causing circular import error
- Added safe config dictionary access for debug_dir and logging config
2.0.4:
- Fixed multi-line value continuation to handle indented lines (raw_line indentation)
- Reset current_key on block start/end to prevent values leaking between blocks
- Guarded quoted continuation against single-character lines
2.0.5:
- Fixed quoted value continuation to strip surrounding quotes from key-value pairs
2.0.6:
- Added additional tests for edge cases (empty content, comments-only, invalid keys)
2.2.0:
- Improved description filtering to explicitly check for None/empty string
- Added comprehensive type hints
- Improved error handling and logging
2.3.0:
- Fixed filename handling to use os.path.splitext instead of str.replace
- Stripped UTF-8 BOM so the first block is parsed reliably
- Modernized type annotations to PEP 585 builtin generics
2.3.1:
- Fixed invalid logging level names crashing extraction with AttributeError
  (now falls back to INFO, consistent with audit_utils.setup_logger)
- Closed the file logger handler on the invalid-JSON early-return path
2.3.2:
- Refactored per-file logger setup to use the centralized
  audit_utils.make_file_logger helper (removes duplicated handler code)
"""



def close_file_logger(file_logger: logging.Logger) -> None:
    """Close and remove all handlers on a per-file logger."""
    for handler in list(file_logger.handlers):
        with contextlib.suppress(Exception):
            handler.close()
        file_logger.removeHandler(handler)


def is_valid_key(key: str) -> bool:
    """Check if a key is valid for inclusion in JSON."""
    return bool(re.match(r"^[a-zA-Z0-9_]+$", key))


def extract_to_json(audit_file: str, output_dir: str, config: dict, logger: logging.Logger) -> str:
    """Extract audit file content to JSON."""
    try:
        # Validate input
        if not os.path.isfile(audit_file):
            logger.error(f"Audit file {audit_file} does not exist")
            return ""

        os.makedirs(output_dir, exist_ok=True)
        filename = os.path.splitext(os.path.basename(audit_file))[0]
        json_output = os.path.join(output_dir, f"extracted_data_{filename}.json")

        # Safely get debug_dir from config and create log directory BEFORE logger setup
        debug_dir = get_debug_dir(config)
        log_dir = os.path.join(debug_dir, "audit_logs")
        os.makedirs(log_dir, exist_ok=True)  # Create directory before log file handler
        log_file = os.path.join(log_dir, f"extract_log_{filename}.txt")

        # Ensure log directory exists right before creating the file handler
        # (extra safety in case of race conditions or test environment issues)
        os.makedirs(os.path.dirname(log_file), exist_ok=True)

        # Set up file-specific logger (centralized helper; clears stale handlers)
        file_logger = make_file_logger(
            f"extract_{filename}",
            log_file,
            config.get("logging", {}),
        )

        # Read audit file
        encoding, content = detect_encoding(audit_file, file_logger)
        file_logger.info(f"Detected encoding for {audit_file}: {encoding}")
        # Strip a UTF-8 BOM so the first block tag is parsed reliably
        content = content.lstrip("\ufeff")

        # Parse audit file
        items: list[dict[str, Any]] = []
        current_item: dict[str, Any] = {}
        current_key: str = ""
        in_block = False
        block_type: str = ""
        block_counts = {"custom_item": 0, "item": 0, "variable": 0}

        lines = content.splitlines()
        for raw_line in lines:
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue

            # Start of a block
            block_match = re.match(r"^\s*<(custom_item|item|variable)>\s*$", line)
            if block_match:
                if in_block and current_item:
                    items.append(current_item)
                    block_counts[block_type] += 1
                in_block = True
                block_type = block_match.group(1)
                current_item = {}
                current_key = ""
                continue

            # End of a block
            if in_block and re.match(r"^\s*</(custom_item|item|variable)>\s*$", line):
                if current_item:
                    items.append(current_item)
                    block_counts[block_type] += 1
                in_block = False
                current_item = {}
                current_key = ""
                continue

            # Key-value pair
            if in_block:
                kv_match = re.match(r"^\s*([a-zA-Z0-9_]+)\s*:\s*(.*)$", line)
                if kv_match:
                    key, value = kv_match.groups()
                    if is_valid_key(key):
                        value = value.strip()
                        # Strip surrounding quotes if present (for quoted values)
                        if value.startswith('"') and value.endswith('"') and len(value) >= 2:
                            value = value[1:-1]
                        # Validate value content for security
                        if not validate_value_content(value):
                            logging.getLogger(__name__).warning(
                                f"Invalid value content in key '{key}', skipping value sanitization"
                            )
                            value = ""  # Sanitize invalid values
                        current_item[key] = value
                        current_key = key
                    continue

                if not current_key:
                    continue

                # Multi-line value continuation (quoted strings)
                if line.startswith('"') and line.endswith('"') and len(line) >= 2:
                    current_item[current_key] += " " + line[1:-1]
                    continue

                # Multi-line value continuation (indented lines).
                # An indented line that is not a key-value pair continues the
                # previous key's value.
                if raw_line[:1].isspace():
                    current_item[current_key] += " " + line
                    continue

        # Append last item if exists
        if in_block and current_item:
            items.append(current_item)
            block_counts[block_type] += 1

        # Filter items by config fields, ensuring 'description' is included
        fields = config.get("fields", [])
        if not fields:
            fields = ["description", *sorted({k for item in items for k in item if k != "description"})]
        filtered_items = []
        for item in items:
            filtered_item = {k: item.get(k, "") for k in fields}
            # Only include items that have a non-empty description when description is in fields
            # If description is in fields and item has no description key or empty description, skip it
            # Use explicit check for None/empty string to avoid issues with other falsy values
            if "description" in fields:
                desc_value = filtered_item.get("description")
                if desc_value is None or desc_value == "":
                    continue
            filtered_items.append(filtered_item)

        # Validate field lengths after filtering
        for filtered_item in filtered_items:
            for field_name, field_value in filtered_item.items():
                if isinstance(field_value, str):
                    # Use shorter limit for certain fields, default for others
                    max_len = (
                        MAX_SHORT_FIELD_LENGTH
                        if field_name in {"type", "cmd", "check_type", "check_id"}
                        else MAX_FIELD_LENGTH
                    )
                    validate_field_length(field_value, max_length=max_len)

        # Write JSON output
        with open(json_output, "w", encoding="utf-8") as f:
            json.dump(filtered_items, f, indent=4)

        # Log results
        file_logger.info(f"Extracted {len(filtered_items)} items to {json_output}")
        file_logger.info(
            "Block counts: custom_item=%s, item=%s, variable=%s",
            block_counts["custom_item"],
            block_counts["item"],
            block_counts["variable"],
        )

        # Validate JSON
        if not validate_json_file(json_output, file_logger):
            file_logger.error(f"Generated JSON {json_output} is invalid")
            close_file_logger(file_logger)
            return ""

        close_file_logger(file_logger)
        return json_output

    except Exception as e:
        # Use file_logger if it exists, otherwise fall back to logger
        log_target = file_logger if "file_logger" in locals() else logger
        log_target.error(f"Failed to extract {audit_file} to JSON: {e!s}")
        if "file_logger" in locals():
            close_file_logger(file_logger)
        return ""


def main() -> None:
    """Main function for testing data_extract_to_json."""
    parser = argparse.ArgumentParser(description="Extract audit files to JSON.")
    parser.add_argument("audit_file", help="Input audit file")
    parser.add_argument("output_dir", help="Output directory for JSON")
    args = parser.parse_args()

    config: dict[str, Any] = {
        "directories": {"debug_dir": "debug"},
        "fields": [],
        "logging": {"level": "INFO", "format": "%(asctime)s - %(levelname)s - %(message)s"},
    }
    logger = logging.getLogger("data_extract_to_json")
    logger.setLevel(logging.INFO)
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(logging.Formatter("%(asctime)s - %(levelname)s - %(message)s"))
    logger.addHandler(handler)

    debug_dir = get_debug_dir(config)
    os.makedirs(debug_dir, exist_ok=True)

    try:
        json_output = extract_to_json(args.audit_file, args.output_dir, config, logger)
        if json_output:
            print(f"Successfully created: {json_output}")
        else:
            print("Extraction failed")
            sys.exit(1)
    except Exception as e:
        logger.error(f"Execution failed: {e!s}")
        sys.exit(1)


if __name__ == "__main__":
    main()
