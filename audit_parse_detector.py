import os
import re
import sys
import logging

from audit_utils import detect_encoding

__version__ = "2.3.0"
__changelog__ = """
2.0.0:
- Initial implementation for detecting keys in audit files
- Integrated with audit_utils for encoding detection
- Detects all keys and compares with config fields
- Logs missing and unexpected keys
2.0.4:
- Added new detect_audit_fields() function with clearer return value (all_keys, missing_keys, unexpected_keys)
- Added backward-compatible detect_missing_keys() that wraps the new function
- Updated main() to use descriptive variable names for output
2.0.5:
- Improved error messages in detect_audit_fields for file validation
- Warnings shown for non-.audit extension files instead of failing
2.2.0:
- Added comprehensive type hints (Dict[str, Any], etc.)
- Added edge case tests for empty files, comments, invalid keys
- Improved documentation
2.3.0:
- Modernized type annotations to PEP 585 builtin generics
"""

def detect_audit_fields(audit_file: str, config_fields: set[str]) -> tuple[set[str], set[str], set[str]]:
    """Detect fields in an audit file and compare with config fields.
    
    Returns:
        Tuple of (all_keys, missing_keys, unexpected_keys)
    """
    logger = logging.getLogger("audit_parse_detector")
    try:
        # Validate input
        if not os.path.isfile(audit_file):
            logger.error(f"Audit file not found: {audit_file}")
            return set(), set(), set()
        if not audit_file.endswith(".audit"):
            logger.warning(f"File {audit_file} does not have .audit extension, but will be processed anyway")
        
        # Read audit file
        encoding, content = detect_encoding(audit_file, logger)
        logger.debug(f"Detected encoding for {audit_file}: {encoding}")
        
        # Extract keys
        all_keys: set[str] = set()
        lines = content.splitlines()
        in_block = False
        
        for line in lines:
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            
            # Start/end of block
            if re.match(r'^\s*<(custom_item|item|variable)>\s*$', line):
                in_block = True
                continue
            if re.match(r'^\s*</(custom_item|item|variable)>\s*$', line):
                in_block = False
                continue
            
            # Key-value pair
            if in_block:
                kv_match = re.match(r'^\s*([a-zA-Z0-9_]+)\s*:\s*(.*)$', line)
                if kv_match:
                    key = kv_match.group(1)
                    all_keys.add(key)
        
        # Compare with config fields
        missing_keys = config_fields - all_keys
        unexpected_keys = all_keys - config_fields
        
        if missing_keys:
            logger.warning(f"Missing keys in {audit_file}: {sorted(missing_keys)}")
        if unexpected_keys:
            logger.info(f"Unexpected keys in {audit_file}: {sorted(unexpected_keys)}")
        
        return all_keys, missing_keys, unexpected_keys
    
    except Exception as e:
        logger.error(f"Failed to detect keys in {audit_file}: {str(e)}")
        return set(), set(), set()

# Keep old function name for backward compatibility
def detect_missing_keys(audit_file: str, config_fields: set[str]) -> tuple[set[str], set[str]]:
    """Detect keys in an audit file and compare with config fields.
    
    Deprecated: Use detect_audit_fields() instead.
    Returns (missing_keys, unexpected_keys).
    """
    all_keys, missing_keys, unexpected_keys = detect_audit_fields(audit_file, config_fields)
    return missing_keys, unexpected_keys

def main() -> None:
    """Main function for testing audit_parse_detector."""
    import argparse
    parser = argparse.ArgumentParser(description="Detect keys in audit files.")
    parser.add_argument("audit_file", help="Input audit file")
    args = parser.parse_args()

    try:
        config_fields = {"type", "description", "cmd", "value"}
        logger = logging.getLogger("audit_parse_detector")
        logger.setLevel(logging.INFO)
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter("%(asctime)s - %(levelname)s - %(message)s"))
        logger.addHandler(handler)
        
        all_keys, missing_keys, unexpected_keys = detect_audit_fields(args.audit_file, config_fields)
        print(f"All keys found: {sorted(all_keys)}")
        print(f"Missing keys (in config but not in file): {sorted(missing_keys)}")
        print(f"Unexpected keys (in file but not in config): {sorted(unexpected_keys)}")
        
    except Exception as e:
        logger.error(f"Execution failed: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    main()