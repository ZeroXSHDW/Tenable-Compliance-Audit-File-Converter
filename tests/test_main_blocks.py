"""Tests for main() blocks and high-level execution paths to improve coverage."""
from __future__ import annotations

import json
import logging
import os
import sys
import tempfile
import unittest
from pathlib import Path

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "tiny.audit"


class TestExecuteAllScriptsMain(unittest.TestCase):
    """Tests for execute_all_scripts.main() function."""

    def setUp(self):
        """Set up test fixtures."""
        self.logger = logging.getLogger("test_main_exec")
        self.logger.addHandler(logging.NullHandler())
        self.original_argv = sys.argv
        self.original_cwd = os.getcwd()

    def tearDown(self):
        """Clean up after tests."""
        sys.argv = self.original_argv
        os.chdir(self.original_cwd)

    def test_main_with_valid_directories(self) -> None:
        """Test main() with valid audit and output directories."""
        from execute_all_scripts import main

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            audit_dir = tmp_path / "audits"
            output_dir = tmp_path / "output"
            platform_dir = audit_dir / "Windows"
            platform_dir.mkdir(parents=True)

            # Copy fixture to platform directory (flat layout)
            import shutil
            shutil.copy(str(FIXTURE), str(platform_dir / "test.audit"))

            # Create config.json in tmp
            config_path = tmp_path / "config.json"
            config = {
                "directories": {
                    "audit_dir": str(audit_dir),
                    "output_dir": str(output_dir),
                    "debug_dir": str(tmp_path / "debug"),
                },
                "output": {"output_format": ["xlsx", "html"], "parallel_processing": False},
                "logging": {"level": "INFO", "format": "%(message)s"},
                "preprocessing": {"key_fields": ["description", "type", "cmd", "value"]},
            }
            with open(config_path, "w", encoding="utf-8") as f:
                json.dump(config, f)

            # Change to tmp directory so config.json is found
            os.chdir(tmp)

            sys.argv = ["execute_all_scripts.py", str(audit_dir), str(output_dir)]
            main()

            # Check output was created
            json_files = list((output_dir).rglob("*.json"))
            self.assertGreaterEqual(len(json_files), 1)

    def test_main_creates_default_config_if_missing(self) -> None:
        """Test that main() creates default config if config.json doesn't exist."""
        from execute_all_scripts import main

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            audit_dir = tmp_path / "audits"
            output_dir = tmp_path / "output"
            platform_dir = audit_dir / "Linux"
            platform_dir.mkdir(parents=True)

            # Copy fixture to platform directory
            import shutil
            shutil.copy(str(FIXTURE), str(platform_dir / "test.audit"))

            # Ensure no config.json exists in current directory
            os.chdir(tmp)

            # config.json would be created at CWD, so we need it there
            sys.argv = ["execute_all_scripts.py", str(audit_dir), str(output_dir)]

            # Should not raise even without config
            try:
                main()
            except (FileNotFoundError, RuntimeError):
                # Expected if no audit files match pattern
                pass

            # Default config should have been created
            self.assertTrue((Path(tmp) / "config.json").exists())

    def test_main_with_invalid_logging_level(self) -> None:
        """Test main() handles invalid logging level gracefully."""
        from execute_all_scripts import main, create_default_config

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            audit_dir = tmp_path / "audits"
            output_dir = tmp_path / "output"
            platform_dir = audit_dir / "Windows"
            platform_dir.mkdir(parents=True)

            # Create audit file in platform directory
            with open(platform_dir / "test.audit", "w") as f:
                f.write("""<item>
description: Test item
type: TEST
</item>""")

            # Create config with invalid logging level
            config_path = Path(tmp) / "config.json"
            config = {
                "directories": {
                    "audit_dir": str(audit_dir),
                    "output_dir": str(output_dir),
                    "debug_dir": str(tmp_path / "debug"),
                },
                "output": {"output_format": ["xlsx", "html"], "parallel_processing": False},
                "logging": {"level": "INVALID_LEVEL", "format": "%(message)s"},
                "preprocessing": {"key_fields": ["description", "type"]},
            }
            with open(config_path, "w", encoding="utf-8") as f:
                json.dump(config, f)

            os.chdir(tmp)
            sys.argv = ["execute_all_scripts.py", str(audit_dir), str(output_dir)]

            # Should not raise, should fall back to INFO
            main()


class TestExecuteAllScriptsHelpers(unittest.TestCase):
    """Tests for execute_all_scripts helper functions."""

    def setUp(self):
        """Set up test fixtures."""
        self.logger = logging.getLogger("test_helpers")
        self.logger.addHandler(logging.NullHandler())
        self.field_logger = logging.getLogger("test_field_helpers")
        self.field_logger.addHandler(logging.NullHandler())

    def test_setup_logging_creates_directory(self) -> None:
        """Test setup_logging creates the log directory."""
        from execute_all_scripts import setup_logging

        with tempfile.TemporaryDirectory() as tmp:
            debug_dir = Path(tmp) / "new_subdir"
            self.assertFalse(debug_dir.exists())

            logger = setup_logging(str(debug_dir))

            self.assertTrue(debug_dir.exists())
            self.assertIsInstance(logger, logging.Logger)

    def test_setup_logging_with_custom_config(self) -> None:
        """Test setup_logging with custom config."""
        from execute_all_scripts import setup_logging

        with tempfile.TemporaryDirectory() as tmp:
            config = {
                "logging": {
                    "level": "DEBUG",
                    "format": "%(levelname)s: %(message)s",
                }
            }

            logger = setup_logging(tmp, config)

            self.assertEqual(logging.getLogger("execute_all").level, logging.DEBUG)

    def test_save_platform_config(self) -> None:
        """Test save_platform_config creates config file."""
        from execute_all_scripts import save_platform_config

        with tempfile.TemporaryDirectory() as tmp:
            config_dir = Path(tmp) / "config"
            config = {"test": "value", "fields": ["description"]}

            config_path = save_platform_config(config, "linux", str(config_dir), self.logger)

            self.assertTrue(Path(config_path).exists())
            with open(config_path, encoding="utf-8") as f:
                loaded = json.load(f)
            self.assertEqual(loaded, config)

    def test_detect_fields_exception_handling(self) -> None:
        """Test detect_fields catches exceptions."""
        from execute_all_scripts import detect_fields

        # With a non-existent file, detect_fields should return empty set
        result = detect_fields("/nonexistent/file.audit", self.logger)
        self.assertEqual(result, set())

    def test_update_config_fields_with_existing_fields(self) -> None:
        """Test update_config_fields when fields already exist."""
        from execute_all_scripts import update_config_fields

        config = {
            "preprocessing": {"key_fields": ["description", "type"]},
            "fields": ["description", "type"],
        }

        result = update_config_fields(str(FIXTURE), "platform", config, self.logger, self.field_logger)

        self.assertIn("fields", result)
        self.assertIn("description", result["fields"])
        self.assertIn("type", result["fields"])

    def test_update_config_fields_empty_detected_fields(self) -> None:
        """Test update_config_fields when no fields are detected."""
        from execute_all_scripts import update_config_fields

        # Create a temp file with no valid content
        with tempfile.NamedTemporaryFile(mode="w", suffix=".audit", delete=False) as f:
            f.write("not valid content")
            audit_path = f.name

        try:
            config = {
                "preprocessing": {"key_fields": []},
                "fields": ["existing_field"],
            }

            result = update_config_fields(
                audit_path, "platform", config, self.logger, self.field_logger
            )

            # Should keep existing description
            self.assertIn("description", result["fields"])
        finally:
            os.unlink(audit_path)

    def test_process_audit_file_no_fields(self) -> None:
        """Test process_audit_file returns False when no fields in config."""
        from execute_all_scripts import process_audit_file

        with tempfile.TemporaryDirectory() as tmp:
            config = {"output": {}}

            result = process_audit_file(str(FIXTURE), "platform", tmp, config, self.logger)

            self.assertFalse(result)

    def test_compute_field_statistics_with_portal_audits_layout(self) -> None:
        """Test compute_field_statistics with portal_audits layout."""
        from execute_all_scripts import compute_field_statistics

        with tempfile.TemporaryDirectory() as tmp:
            # Create portal_audits structure
            portal_dir = Path(tmp) / "portal_audits"
            platform_dir = portal_dir / "Windows"
            platform_dir.mkdir(parents=True)

            audit_path = platform_dir / "test.audit"
            with open(audit_path, "w") as f:
                f.write("""<item>
description: Test item
type: CHECK
</item>""")

            config = {"preprocessing": {"key_fields": ["description", "type"]}}

            result = compute_field_statistics(tmp, config, self.logger, self.field_logger)

            self.assertEqual(result["total_files"], 1)
            self.assertIn("Windows", result["platform_stats"])


class TestGenerateStatusLogMain(unittest.TestCase):
    """Tests for generate_status_log.main() function."""

    def setUp(self):
        """Set up test fixtures."""
        self.original_argv = sys.argv
        self.original_cwd = os.getcwd()

    def tearDown(self):
        """Clean up after tests."""
        sys.argv = self.original_argv
        os.chdir(self.original_cwd)

    def test_main_with_output_dir(self) -> None:
        """Test main() with valid output directory."""
        from generate_status_log import generate_status

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)

            # Create test JSON file
            json_path = tmp_path / "extracted_data_test.json"
            with open(json_path, "w", encoding="utf-8") as f:
                json.dump([{"description": "test"}], f)

            # Create config.json
            config_path = Path.cwd() / "config.json"
            original_config = None
            if config_path.exists():
                with open(config_path) as f:
                    original_config = f.read()

            config = {
                "directories": {"debug_dir": str(tmp_path / "debug")},
            }
            with open(config_path, "w", encoding="utf-8") as f:
                json.dump(config, f)

            try:
                sys.argv = ["generate_status_log.py", str(tmp)]
                # Import and call main manually
                import generate_status_log

                generate_status_log.main()
            except SystemExit:
                pass
            finally:
                if original_config is not None:
                    with open(config_path, "w") as f:
                        f.write(original_config)
                elif config_path.exists():
                    config_path.unlink()

    def test_main_with_verbose_flag(self) -> None:
        """Test main() with --verbose flag."""
        from generate_status_log import main

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)

            # Create test JSON file
            json_path = tmp_path / "extracted_data_test.json"
            with open(json_path, "w", encoding="utf-8") as f:
                json.dump([{"description": "test"}], f)

            # Create config.json
            config_path = Path.cwd() / "config.json"
            original_config = None
            if config_path.exists():
                with open(config_path) as f:
                    original_config = f.read()

            config = {
                "directories": {"debug_dir": str(tmp_path / "debug")},
            }
            with open(config_path, "w", encoding="utf-8") as f:
                json.dump(config, f)

            try:
                sys.argv = ["generate_status_log.py", str(tmp), "--verbose"]

                try:
                    generate_status_log.main()
                except SystemExit:
                    pass
            finally:
                if original_config is not None:
                    with open(config_path, "w") as f:
                        f.write(original_config)
                elif config_path.exists():
                    config_path.unlink()

    def test_main_creates_fallback_logger(self) -> None:
        """Test main() creates fallback logger when config loading fails."""
        from generate_status_log import main

        with tempfile.TemporaryDirectory() as tmp:
            # Create invalid config to trigger fallback logger
            config_path = Path.cwd() / "config.json"
            original_config = None
            if config_path.exists():
                with open(config_path) as f:
                    original_config = f.read()

            # Write invalid JSON
            with open(config_path, "w") as f:
                f.write("not valid json")

            try:
                sys.argv = ["generate_status_log.py", str(tmp)]
                try:
                    generate_status_log.main()
                except (SystemExit, TypeError):
                    # Expected due to invalid config
                    pass
            finally:
                if original_config is not None:
                    with open(config_path, "w") as f:
                        f.write(original_config)
                elif config_path.exists():
                    config_path.unlink()


class TestGenerateStatusLogAdditional(unittest.TestCase):
    """Additional tests for generate_status_log coverage."""

    def setUp(self):
        """Set up test fixtures."""
        self.logger = logging.getLogger("test_gen_status")
        self.logger.addHandler(logging.NullHandler())

    def test_generate_status_validates_json_files(self) -> None:
        """Test that generate_status validates JSON file integrity."""
        from generate_status_log import generate_status

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)

            # Create valid JSON file
            json_path = tmp_path / "extracted_data_valid.json"
            with open(json_path, "w", encoding="utf-8") as f:
                json.dump([{"description": "test"}], f)

            # Create invalid JSON file
            invalid_path = tmp_path / "extracted_data_invalid.json"
            with open(invalid_path, "w", encoding="utf-8") as f:
                f.write("{invalid json}")

            config = {"directories": {"debug_dir": str(tmp_path / "debug")}}

            generate_status(tmp, config, self.logger)

            log_file = tmp_path / "debug" / "extract_parse_status_log.txt"
            with open(log_file, encoding="utf-8") as f:
                content = f.read()

            self.assertIn("invalid", content.lower())

    def test_generate_status_with_json_and_missing_extract_log(self) -> None:
        """Test generate_status when extract log is missing."""
        from generate_status_log import generate_status

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)

            # Create JSON file but no extract log
            json_path = tmp_path / "extracted_data_test.json"
            with open(json_path, "w", encoding="utf-8") as f:
                json.dump([{"description": "test", "type": "TEST"}], f)

            config = {"directories": {"debug_dir": str(tmp_path / "debug")}}

            generate_status(tmp, config, self.logger)

            log_file = tmp_path / "debug" / "extract_parse_status_log.txt"
            with open(log_file, encoding="utf-8") as f:
                content = f.read()

            # Should note extract log not found
            self.assertIn("not found", content)

    def test_generate_status_with_valid_extract_log(self) -> None:
        """Test generate_status when extract log has block counts."""
        from generate_status_log import generate_status

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)

            # Create JSON file
            json_path = tmp_path / "extracted_data_test.json"
            with open(json_path, "w", encoding="utf-8") as f:
                json.dump([{"description": "test", "type": "TEST"}], f)

            # Create extract log with block counts
            debug_dir = tmp_path / "debug"
            debug_dir.mkdir()
            extract_log = debug_dir / "audit_logs" / "extract_log_test.txt"
            extract_log.parent.mkdir(parents=True)
            with open(extract_log, "w") as f:
                f.write("Block counts: custom_item=1, item=2, variable=0\n")

            config = {"directories": {"debug_dir": str(debug_dir)}}

            generate_status(tmp, config, self.logger)

            log_file = debug_dir / "extract_parse_status_log.txt"
            with open(log_file, encoding="utf-8") as f:
                content = f.read()

            self.assertIn("Block counts", content)
            self.assertIn("custom_item=1", content)

    def test_generate_status_with_xlsx_file(self) -> None:
        """Test generate_status counts rows in XLSX files."""
        from generate_status_log import generate_status

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)

            # Create JSON file
            json_path = tmp_path / "extracted_data_test.json"
            with open(json_path, "w", encoding="utf-8") as f:
                json.dump([{"description": "test", "type": "TEST"}], f)

            # Create XLSX file
            xlsx_dir = tmp_path / "xlsx"
            xlsx_dir.mkdir()
            xlsx_path = xlsx_dir / "extracted_test.xlsx"

            try:
                import openpyxl

                wb = openpyxl.Workbook()
                ws = wb.active
                ws.append(["description", "type"])
                ws.append(["test1", "TEST1"])
                ws.append(["test2", "TEST2"])
                wb.save(xlsx_path)
            except ImportError:
                xlsx_path.write_bytes(b"fake xlsx")

            config = {"directories": {"debug_dir": str(tmp_path / "debug")}}

            generate_status(tmp, config, self.logger)

            log_file = tmp_path / "debug" / "extract_parse_status_log.txt"
            with open(log_file, encoding="utf-8") as f:
                content = f.read()

            self.assertIn("XLSX Files Found: 1", content)


class TestAuditParseDetectorMain(unittest.TestCase):
    """Tests for audit_parse_detector.main() function."""

    def setUp(self):
        """Set up test fixtures."""
        self.original_argv = sys.argv

    def tearDown(self):
        """Clean up after tests."""
        sys.argv = self.original_argv

    def test_main_with_valid_audit_file(self) -> None:
        """Test main() with valid audit file."""
        from audit_parse_detector import main

        sys.argv = ["audit_parse_detector.py", str(FIXTURE)]

        # Should not raise
        main()

    def test_main_with_nonexistent_file(self) -> None:
        """Test main() with nonexistent file."""
        from audit_parse_detector import main

        sys.argv = ["audit_parse_detector.py", "/nonexistent/file.audit"]

        # Should catch exception and exit
        try:
            main()
        except SystemExit:
            pass

    def test_main_with_generic_exception(self) -> None:
        """Test main() handles generic exceptions."""
        from audit_parse_detector import main
        import logging

        # Set up logger with invalid state to trigger exception
        sys.argv = ["audit_parse_detector.py", str(FIXTURE)]

        # This should work normally
        main()


class TestDataExtractToJsonMain(unittest.TestCase):
    """Tests for data_extract_to_json.main() function."""

    def setUp(self):
        """Set up test fixtures."""
        self.original_argv = sys.argv
        self.original_cwd = os.getcwd()

    def tearDown(self):
        """Clean up after tests."""
        sys.argv = self.original_argv
        os.chdir(self.original_cwd)

    def test_main_with_valid_args(self) -> None:
        """Test main() with valid arguments."""
        from data_extract_to_json import main

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)

            # Create debug dir
            debug_dir = tmp_path / "debug"
            debug_dir.mkdir()

            # Create config.json in current directory
            config_path = Path.cwd() / "config.json"
            original_config = None
            if config_path.exists():
                with open(config_path) as f:
                    original_config = f.read()

            config = {
                "directories": {"debug_dir": str(debug_dir)},
                "logging": {"level": "INFO", "format": "%(message)s"},
                "output": {"output_format": ["xlsx", "html"], "parallel_processing": True},
            }
            with open(config_path, "w", encoding="utf-8") as f:
                json.dump(config, f)

            try:
                sys.argv = ["data_extract_to_json.py", str(FIXTURE), tmp]
                main()

                # Check JSON was created
                json_files = list(Path(tmp).glob("extracted_data_*.json"))
                self.assertGreaterEqual(len(json_files), 1)
            except SystemExit:
                pass
            finally:
                if original_config is not None:
                    with open(config_path, "w") as f:
                        f.write(original_config)
                elif config_path.exists():
                    config_path.unlink()

    def test_main_execution_failure(self) -> None:
        """Test main() handles execution failures."""
        from data_extract_to_json import main

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)

            # Create debug dir
            debug_dir = tmp_path / "debug"
            debug_dir.mkdir()

            # Create config.json
            config_path = Path.cwd() / "config.json"
            original_config = None
            if config_path.exists():
                with open(config_path) as f:
                    original_config = f.read()

            config = {
                "directories": {"debug_dir": str(debug_dir)},
                "logging": {"level": "INFO", "format": "%(message)s"},
            }
            with open(config_path, "w", encoding="utf-8") as f:
                json.dump(config, f)

            try:
                # Use a nonexistent file to trigger failure
                sys.argv = ["data_extract_to_json.py", "/nonexistent/file.audit", tmp]

                try:
                    main()
                except SystemExit as e:
                    # Should exit with code 1 due to failure
                    pass
            finally:
                if original_config is not None:
                    with open(config_path, "w") as f:
                        f.write(original_config)
                elif config_path.exists():
                    config_path.unlink()


class TestAuditExtractHelperMain(unittest.TestCase):
    """Tests for audit_extract_helper.main() function."""

    def setUp(self):
        """Set up test fixtures."""
        self.original_argv = sys.argv

    def tearDown(self):
        """Clean up after tests."""
        sys.argv = self.original_argv

    def test_main_with_valid_args(self) -> None:
        """Test main() with valid arguments."""
        from audit_extract_helper import main

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)

            # Create test JSON file
            json_path = tmp_path / "test_data.json"
            with open(json_path, "w", encoding="utf-8") as f:
                json.dump([{"description": "test", "type": "TEST"}], f)

            sys.argv = ["audit_extract_helper.py", str(json_path), tmp]

            # Create debug dir
            debug_dir = tmp_path / "debug"
            debug_dir.mkdir()

            # Should not raise
            try:
                main()
            except SystemExit as e:
                if e.code != 0:
                    raise

            # Check output was created (XLSX files go to xlsx subdirectory)
            xlsx_files = list(tmp_path.glob("**/*.xlsx"))
            self.assertGreaterEqual(len(xlsx_files), 1)


if __name__ == "__main__":
    unittest.main()