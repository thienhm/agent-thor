import json
import os
import re
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/ios-security-expert"
SCAN = SKILL / "scripts/scan_credentials.py"
REFERENCE = SKILL / "references/common-anti-patterns.md"


class CredentialReviewTests(unittest.TestCase):
    def test_reports_locations_without_source_text(self):
        with tempfile.TemporaryDirectory() as project, tempfile.TemporaryDirectory() as outside:
            root = Path(project)
            fake = "fixture_only_value_never_an_api_key"
            (root / "sample file.swift").write_text(
                'let apiKey = "' + fake + '"; let privateComment = 0\n'
                'UserDefaults.standard.set(secret, forKey: "internal-token")\n'
                'print("password: ' + fake + '")\n'
            )
            (root / "clean.swift").write_text("let count = 1\n")
            external = Path(outside) / "external.swift"
            external.write_text('let key = "' + fake + '"\n')
            (root / "external.swift").symlink_to(external)
            command = re.search(r"`{3}sh\n(.*?)`{3}", REFERENCE.read_text(), re.S)
            self.assertIsNotNone(command, "Expected the documented scanner invocation")
            result = subprocess.run(
                ["sh", "-c", command.group(1)], capture_output=True, text=True,
                env={**os.environ, "SKILL_DIR": str(SKILL), "PROJECT_ROOT": project},
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(
                [json.loads(line) for line in result.stdout.splitlines()],
                [
                    {"path": "sample file.swift", "line": 1, "rule": "hardcoded-key"},
                    {"path": "sample file.swift", "line": 2, "rule": "userdefaults-secret"},
                    {"path": "sample file.swift", "line": 3, "rule": "credential-log"},
                ],
            )
            for value in (fake, "privateComment", "internal-token"):
                self.assertNotIn(value, result.stdout + result.stderr)

    def test_incomplete_scan_exits_nonzero(self):
        with tempfile.TemporaryDirectory() as project:
            (Path(project) / "invalid.swift").write_bytes(b"\xff")
            result = subprocess.run([sys.executable, str(SCAN), project], capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("incomplete", result.stderr.lower())
            self.assertEqual(result.stdout, "")
