import contextlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

scripts = Path(__file__).resolve().parents[1] / "skills/ios-simulator/scripts"
sys.path.insert(0, str(scripts))

import media
import simctl_delete
import simctl_erase
from xcode.builder import BuildRunner


class SimulatorSafetyTests(unittest.TestCase):
    def test_missing_replacement_does_not_clear_photos(self):
        with tempfile.TemporaryDirectory() as directory:
            missing_file = str(Path(directory) / "missing.jpg")
            args = ["media.py", "--clear", "--yes", "--add", missing_file, "--json"]
            output = io.StringIO()
            with (
                patch.object(sys, "argv", args),
                patch.object(media, "resolve_udid", return_value="test-device"),
                patch.object(media.MediaManager, "clear", return_value=(True, "Cleared")) as clear,
                contextlib.redirect_stdout(output),
                self.assertRaises(SystemExit) as result,
            ):
                media.main()
            self.assertEqual(result.exception.code, 1)
            self.assertIn(missing_file, json.loads(output.getvalue())["results"]["add"]["message"])
            clear.assert_not_called()

    def test_clearing_requires_explicit_confirmation(self):
        args = ["media.py", "--clear"]
        with (
            patch.object(sys, "argv", args),
            patch.object(media, "resolve_udid", return_value="test-device"),
            patch.object(media.MediaManager, "photo_count", return_value=0, create=True),
            patch.object(media.MediaManager, "clear", return_value=(True, "Cleared")) as clear,
            contextlib.redirect_stdout(io.StringIO()),
            contextlib.redirect_stderr(io.StringIO()),
            self.assertRaises(SystemExit) as result,
        ):
            media.main()
        self.assertEqual(result.exception.code, 1)
        clear.assert_not_called()

    def test_named_erase_and_delete_refuse_without_confirmation(self):
        for action, module in (("erase", simctl_erase), ("delete", simctl_delete)):
            with self.subTest(action=action):
                error = io.StringIO()
                with (
                    patch.object(sys, "argv", [f"simctl_{action}.py", "--name", "Test Phone"]),
                    patch.object(subprocess, "run") as run,
                    contextlib.redirect_stderr(error),
                    self.assertRaises(SystemExit) as exit_result,
                ):
                    module.main()
                self.assertEqual(exit_result.exception.code, 1)
                self.assertIn("Test Phone", error.getvalue())
                self.assertIn(action, error.getvalue())
                run.assert_not_called()

    def test_xcode_destination_preserves_an_unavailable_explicit_os(self):
        runner = BuildRunner(simulator="iPhone Test", os_version="26.5")
        with patch("xcode.builder._available_ios_devices", return_value=[
            ("27.0", {"name": "iPhone Test", "udid": "newer-device"}),
        ]):
            self.assertEqual(
                runner.get_simulator_destination(),
                "platform=iOS Simulator,name=iPhone Test,OS=26.5",
            )
            self.assertIsNone(runner.get_destination_udid())

    def test_xcode_destination_uses_runtime_metadata_for_patch_versions(self):
        runtime_id = "com.apple.CoreSimulator.SimRuntime.iOS-26-3"
        listing = {
            "runtimes": [{"identifier": runtime_id, "version": "26.3.1"}],
            "devices": {runtime_id: [{"name": "iPhone Test", "udid": "test-device"}]},
        }
        result = subprocess.CompletedProcess([], 0, stdout=json.dumps(listing))
        runner = BuildRunner(simulator="iPhone Test")
        with patch("xcode.builder.subprocess.run", return_value=result):
            self.assertEqual(
                runner.get_simulator_destination(),
                "platform=iOS Simulator,name=iPhone Test,OS=26.3.1",
            )
            self.assertEqual(runner.get_destination_udid(), "test-device")


if __name__ == "__main__":
    unittest.main()
