import hashlib
import json
import logging
import os
import re
import sys

# Gracefully handle chardet import
try:
    import chardet
    CHARDET_AVAILABLE = True
except ImportError:
    chardet = None  # type: ignore
    CHARDET_AVAILABLE = False

__version__ = "2.3.1"
__changelog__ = """
2.0.0:
- Initial implementation for audit file processing utilities
- Added openpyxl support for XLSX output
- Integrated logging and config management
- Updated FILENAME_PATTERN to preserve version numbers (now handled natively by filename handling)
- Added sanitization for XLSX cell values
- Added temporary config file handling (now deprecated: config loaded directly)
- Disabled config tag updates to protect config.json
- Added config checksum verification
- Enhanced sanitization logging to track field and file
- Elevated config checksum and sanitization logs to INFO level
2.0.1:
- Fixed setup_logger to create log directory if it doesn't exist
- Fixed sanitize_cell_value to properly handle XLSX control characters
- Fixed chardet and tqdm imports to handle missing dependencies gracefully
- Simplified cached_config to load directly instead of copying to temp file
2.0.4:
- Removed duplicate write_xlsx function (moved to audit_extract_helper.py)
- Removed openpyxl import from module level (only in audit_extract_helper)
- Added module-level logger for consistent logging
- Changed sanitize_cell_value logging from INFO to DEBUG to reduce log noise
- Fixed get_config_checksum, cached_config, verify_config_unchanged to use module-level logger
2.0.5:
- Fixed type annotation to use Tuple instead of tuple in function return type
- Added more comprehensive tests for audit_utils functions
2.2.0:
- Added comprehensive type hints (List[str], Set[str], Dict[str, Any], etc.)
- Improved module documentation and consistency
2.3.0:
- Simplified cached_config to load directly instead of copying to temp file
- Removed dead FILENAME_PATTERN constant
- Added UTF-8 BOM stripping for reliable block parsing
- Added chardet sampling for large file detection performance
- Fixed setup_logger to safely resolve invalid log level names
- Fixed sanitize_cell_value to handle None values gracefully
2.3.1:
- Fixed detect_encoding raising NameError (masked as empty content) when a
  file failed to decode under the detected encoding; now falls back to
  utf-8 with errors ignored so data is no longer silently dropped
- Restricted formula-injection guard to leading '=' (only '=' marks a
  formula in XLSX); values starting with '+', '-', or '@' are no longer
  prefixed with an apostrophe, avoiding visible data corruption
"""

# Module-level logger
logger = logging.getLogger('audit_utils')

FILENAME_PATTERN = re.compile(r'[^a-zA-Z0-9_.-]+')


def setup_logger(name: str, log_file: str, config: dict) -> logging.Logger:
    """Set up a logger with file and console output."""
    logger = logging.getLogger(name)
    level = config.get('logging', {}).get('level', 'INFO')
    # Safely resolve the logging level; fall back to INFO for invalid names
    numeric_level = getattr(logging, level, None)
    if not isinstance(numeric_level, int):
        logger.warning(f"Invalid logging level '{level}', defaulting to INFO")
        numeric_level = logging.INFO
    logger.setLevel(numeric_level)

    if not logger.handlers:
        # Ensure log directory exists
        log_dir = os.path.dirname(log_file)
        if log_dir:
            os.makedirs(log_dir, exist_ok=True)
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        log_format = config.get('logging', {}).get('format', '%(asctime)s - %(levelname)s - %(message)s')
        file_handler.setFormatter(logging.Formatter(log_format))
        logger.addHandler(file_handler)

        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setFormatter(logging.Formatter('%(levelname)s: %(message)s'))
        logger.addHandler(console_handler)

    return logger


def get_config_checksum(config_path: str) -> str:
    """Calculate SHA256 checksum of config file."""
    try:
        with open(config_path, 'rb') as f:
            return hashlib.sha256(f.read()).hexdigest()
    except Exception as e:
        logger.error(f"Failed to calculate checksum for {config_path}: {e!s}")
        return ""


def cached_config(config_path: str = "config.json") -> dict:
    """Load and return the configuration file directly.

    Previously used a temporary file copy; now loads the original file
    to eliminate unnecessary disk I/O and temp-file management.
    """
    try:
        with open(config_path, encoding='utf-8') as f:
            config = json.load(f)
        return config
    except Exception as e:
        raise RuntimeError(f"Failed to load config {config_path}: {e!s}") from e


def verify_config_unchanged(config_path: str, original_checksum: str) -> bool:
    """Verify config file was not modified.

    Returns:
        True if config is unchanged, False if it was modified.
    """
    current_checksum = get_config_checksum(config_path)
    if current_checksum != original_checksum:
        logger.warning(
            "Config file %s modified! Original checksum: %s, Current: %s",
            config_path, original_checksum, current_checksum
        )
        return False
    else:
        logger.info(
            "Config file %s unchanged, checksum: %s",
            config_path, current_checksum
        )
        return True


def detect_encoding(file_path: str, logger: logging.Logger) -> tuple[str, str]:
    """Detect file encoding and read content."""
    try:
        with open(file_path, 'rb') as f:
            raw_data = f.read()

        # Sample first 64KB for chardet detection to speed up large files
        SAMPLE_SIZE = 65536
        sample = raw_data[:SAMPLE_SIZE] if len(raw_data) > SAMPLE_SIZE else raw_data

        if CHARDET_AVAILABLE:
            result = chardet.detect(sample)
            encoding = result['encoding'] or 'utf-8'
        else:
            # Fallback to utf-8 if chardet is not available
            encoding = 'utf-8'

        try:
            content = raw_data.decode(encoding)
        except UnicodeDecodeError:
            # Fallback to utf-8 with errors ignored
            # UTF-8 BOM is stripped in the caller (data_extract_to_json) for reliable block parsing
            logger.warning(f"Failed to decode {file_path} with {encoding}, falling back to utf-8 with errors ignored")
            content = raw_data.decode('utf-8', errors='ignore')
        return encoding, content
    except Exception as e:
        logger.error(f"Failed to detect encoding for {file_path}: {e!s}")
        return 'utf-8', ""


def validate_json_file(json_file: str, logger: logging.Logger) -> bool:
    """Validate JSON file integrity."""
    try:
        with open(json_file, encoding='utf-8') as f:
            json.load(f)
        return True
    except (OSError, json.JSONDecodeError) as e:
        logger.error(f"JSON validation failed for {json_file}: {e!s}")
        return False


def update_config_tags(tags: set[str], config: dict, logger: logging.Logger) -> None:
    """Disabled: No updates to config to protect original config.json."""
    logger.debug(f"Config tag updates disabled to protect config.json. Ignored tags: {tags}")


def sanitize_cell_value(value: str, field: str, file_path: str) -> str:
    """Sanitize cell value by removing invalid characters for XLSX.

    Ensures values starting with '=' are stored as literal strings
    (data_type='s') rather than Excel formulas, preventing formula
    injection when the XLSX is opened in Excel. In the XLSX format only
    a leading '=' marks a formula cell, so '+', '-', and '@' values are
    left untouched (prefixing them would visibly corrupt the data).
    """
    if not isinstance(value, str):
        value = str(value)
    # Prevent Excel formula injection: prefix values starting with '='
    # with an apostrophe so openpyxl stores them as literal inline
    # strings instead of <f> formula elements.
    if value.startswith('='):
        value = "'" + value
    # XLSX doesn't allow null bytes or most control characters (except tab, newline, return)
    # Replace invalid characters with a placeholder
    sanitized = re.sub(r'[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]', '[INVALID_CHAR]', value)
    if sanitized != value:
        logger.debug(f"Sanitized cell value in {file_path}, field '{field}': {value[:50]}... to {sanitized[:50]}...")
    return sanitized
