import os
import sys
import json
import logging
import re
import shutil
import hashlib
from typing import List, Set, Tuple
from datetime import datetime
try:
    import chardet
    CHARDET_AVAILABLE = True
except ImportError:
    CHARDET_AVAILABLE = False
try:
    from tqdm import tqdm
    TQDM_AVAILABLE = True
except ImportError:
    TQDM_AVAILABLE = False

__version__ = "2.2.0"
__changelog__ = """
2.0.0:
- Initial implementation for audit file processing utilities
- Added openpyxl support for XLSX output
- Integrated logging and config management
- Updated FILENAME_PATTERN to preserve version numbers
- Added sanitization for XLSX cell values
- Added temporary config file handling
- Disabled config tag updates to protect config.json
- Added config checksum verification
- Enhanced sanitization logging to track field and file
- Elevated config checksum and sanitization logs to INFO level
2.0.1:
- Fixed setup_logger to create log directory if it doesn't exist
- Fixed sanitize_cell_value to properly handle XLSX control characters
- Fixed chardet and tqdm imports to handle missing dependencies gracefully
- Fixed ensure_dependencies to use available flags instead of sys.modules checks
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
"""

FILENAME_PATTERN = re.compile(r'[^a-zA-Z0-9_.-]+')

# Module-level logger
logger = logging.getLogger('audit_utils')

def setup_logger(name: str, log_file: str, config: dict) -> logging.Logger:
    """Set up a logger with file and console output."""
    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, config.get('logging', {}).get('level', 'INFO')))
    
    if not logger.handlers:
        # Ensure log directory exists
        log_dir = os.path.dirname(log_file)
        if log_dir:
            os.makedirs(log_dir, exist_ok=True)
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setFormatter(logging.Formatter(config.get('logging', {}).get('format', '%(asctime)s - %(levelname)s - %(message)s')))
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
        logger.error(f"Failed to calculate checksum for {config_path}: {str(e)}")
        return ""

def cached_config(config_path: str = "config.json") -> dict:
    """Load and cache the configuration file, using a temporary copy."""
    import tempfile
    temp_config_path = None
    original_checksum = get_config_checksum(config_path)
    logger.info(f"Original config checksum: {original_checksum}")
    
    try:
        # Use a proper temp file that gets cleaned up
        fd, temp_config_path = tempfile.mkstemp(suffix='.json', prefix='config_')
        os.close(fd)  # Close the file descriptor, we'll use the path with copyfile
        shutil.copyfile(config_path, temp_config_path)
        logger.debug(f"Created temporary config file: {temp_config_path}")
        with open(temp_config_path, 'r', encoding='utf-8') as f:
            config = json.load(f)
        return config
    except Exception as e:
        raise RuntimeError(f"Failed to load config {config_path}: {str(e)}")
    finally:
        # Clean up temp file
        if temp_config_path and os.path.exists(temp_config_path):
            try:
                os.remove(temp_config_path)
                logger.debug(f"Cleaned up temporary config file: {temp_config_path}")
            except OSError as e:
                logger.warning(f"Failed to clean up temp config file: {e}")

def verify_config_unchanged(config_path: str, original_checksum: str) -> bool:
    """Verify config file was not modified.
    
    Returns:
        True if config is unchanged, False if it was modified.
    """
    current_checksum = get_config_checksum(config_path)
    if current_checksum != original_checksum:
        logger.warning(f"Config file {config_path} modified! Original checksum: {original_checksum}, Current: {current_checksum}")
        return False
    else:
        logger.info(f"Config file {config_path} unchanged, checksum: {current_checksum}")
        return True

def detect_encoding(file_path: str, logger: logging.Logger) -> Tuple[str, str]:
    """Detect file encoding and read content."""
    try:
        with open(file_path, 'rb') as f:
            raw_data = f.read()
        
        if CHARDET_AVAILABLE:
            result = chardet.detect(raw_data)
            encoding = result['encoding'] or 'utf-8'
        else:
            # Fallback to utf-8 if chardet is not available
            encoding = 'utf-8'
        
        try:
            content = raw_data.decode(encoding)
        except UnicodeDecodeError:
            logger.warning(f"Failed to decode {file_path} with {encoding}, falling back to utf-8 with errors ignored")
            content = raw_data.decode('utf-8', errors='ignore')
        return encoding, content
    except Exception as e:
        logger.error(f"Failed to detect encoding for {file_path}: {str(e)}")
        return 'utf-8', ""

def validate_json_file(json_file: str, logger: logging.Logger) -> bool:
    """Validate JSON file integrity."""
    try:
        with open(json_file, 'r', encoding='utf-8') as f:
            json.load(f)
        return True
    except (json.JSONDecodeError, IOError) as e:
        logger.error(f"JSON validation failed for {json_file}: {str(e)}")
        return False

def update_config_tags(tags: Set[str], config: dict, logger: logging.Logger) -> None:
    """Disabled: No updates to config to protect original config.json."""
    logger.debug(f"Config tag updates disabled to protect config.json. Ignored tags: {tags}")

def sanitize_cell_value(value: str, field: str, file_path: str) -> str:
    """Sanitize cell value by removing invalid characters for XLSX."""
    if not isinstance(value, str):
        value = str(value)
    # XLSX doesn't allow null bytes or most control characters (except tab, newline, return)
    # Replace invalid characters with a placeholder
    sanitized = re.sub(r'[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]', '[INVALID_CHAR]', value)
    if sanitized != value:
        logger.debug(f"Sanitized cell value in {file_path}, field '{field}': {value[:50]}... to {sanitized[:50]}...")
    return sanitized