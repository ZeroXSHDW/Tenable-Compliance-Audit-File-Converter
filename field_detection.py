"""Module for detecting fields in Tenable audit files.

Provides reusable field detection functions that can be used across
the pipeline, with support for different platform layouts (portal_audits
vs flat layout).
"""

import glob
import logging
import os

from audit_parse_detector import detect_audit_fields

logger = logging.getLogger("field_detection")


def detect_fields(audit_file: str, logger: logging.Logger | None = None) -> set[str]:
    """Detect field names in a single audit file.

    Args:
        audit_file: Path to the .audit file to analyze.
        logger: Optional logger instance. If None, uses module-level logger.

    Returns:
        A set of field names found in the audit file.
    """
    if logger is None:
        logger = logging.getLogger("field_detection")

    try:
        all_keys, _, _ = detect_audit_fields(audit_file, set())
        logger.debug(f"Detected fields in {audit_file}: {sorted(all_keys)}")
        return all_keys
    except Exception as e:
        logger.error(f"Failed to detect fields in {audit_file}: {e!s}")
        return set()


def detect_all_fields(
    audit_dir: str,
    logger: logging.Logger | None = None,
    layout: str | None = None,
) -> set[str]:
    """Detect field names across all audit files in a directory.

    Supports both portal_audits/<platform> layout and flat <platform> layout.

    Args:
        audit_dir: Root directory containing audit files.
        logger: Optional logger instance. If None, uses module-level logger.
        layout: Layout type ('portal_audits' or 'flat'). If None, auto-detects.

    Returns:
        A set of all unique field names found across all audit files.
    """
    if logger is None:
        logger = logging.getLogger("field_detection")

    # Auto-detect layout if not specified
    layout = "portal_audits" if os.path.isdir(portal_audits_dir := os.path.join(audit_dir, "portal_audits")) else "flat"

    logger.info(f"Using {layout} layout for field detection")
    all_fields: set[str] = set()

    if layout == "portal_audits":
        portal_audits_dir = os.path.join(audit_dir, "portal_audits")
        if os.path.isdir(portal_audits_dir):
            platforms = [
                d
                for d in os.listdir(portal_audits_dir)
                if os.path.isdir(os.path.join(portal_audits_dir, d))
                and d not in {"debug", "config", "__pycache__"}
                and not d.startswith(".")
            ]
            for platform in sorted(platforms):
                platform_dir = os.path.join(portal_audits_dir, platform)
                audit_files = glob.glob(os.path.join(platform_dir, "*.audit"))
                for audit_file in sorted(audit_files):
                    fields = detect_fields(audit_file, logger)
                    all_fields.update(fields)
        else:
            logger.warning(
                "portal_audits directory not found, falling back to flat layout"
            )

    # Flat layout: <audit_dir>/<platform>/*.audit
    platforms_root = audit_dir
    platforms = [
        d
        for d in os.listdir(platforms_root)
        if os.path.isdir(os.path.join(platforms_root, d))
        and d not in {"debug", "config", "__pycache__"}
        and not d.startswith(".")
    ]
    for platform in sorted(platforms):
        platform_dir = os.path.join(platforms_root, platform)
        audit_files = glob.glob(os.path.join(platform_dir, "*.audit"))
        for audit_file in sorted(audit_files):
            fields = detect_fields(audit_file, logger)
            all_fields.update(fields)

    logger.info(f"Total unique fields detected across all files: {sorted(all_fields)}")
    return all_fields
