#!/usr/bin/env python3
"""Report possible credential exposures without emitting source text."""

import argparse
import json
import os
from pathlib import Path
import re
import stat
import sys

SECRET_WORD = re.compile(r"token|password|secret|credential|auth|session|api.?key|jwt|bearer", re.I)
LOG_SECRET_WORD = re.compile(r"token|password|secret|credential|key|ssn|credit", re.I)
LOG_CALL = re.compile(r"\bprint\s*\(|\bNSLog\s*\(|\bos_log\s*\(.*%\{public\}")
KEY_LITERAL = re.compile(r'\b(?:sk_live_|pk_live_|AIza[A-Za-z0-9]|AKIA[A-Z0-9])')
KEY_ASSIGNMENT = re.compile(
    r'\b(?:let|var)\s+\w*[Kk]ey\w*[^=]*=\s*"[A-Za-z0-9_-]{20,}"'
)
SOURCE_SUFFIXES = {".swift", ".m", ".plist", ".xcconfig"}


def rules_for(line, suffix):
    if suffix == ".swift" and "UserDefaults" in line and SECRET_WORD.search(line):
        yield "userdefaults-secret"
    if suffix in {".swift", ".m"} and LOG_CALL.search(line) and LOG_SECRET_WORD.search(line):
        yield "credential-log"
    if KEY_LITERAL.search(line) or (suffix == ".swift" and KEY_ASSIGNMENT.search(line)):
        yield "hardcoded-key"


def scan(root):
    complete = True

    def report_error(path):
        nonlocal complete
        complete = False
        relative = os.path.relpath(path, root) if path else "."
        print("Scan incomplete: could not read " + json.dumps(relative), file=sys.stderr)

    if not root.is_dir() or root.is_symlink():
        report_error(root)
        return False

    for directory, subdirectories, files in os.walk(
        root, onerror=lambda error: report_error(error.filename)
    ):
        subdirectories[:] = sorted(name for name in subdirectories if name != ".git")
        for name in sorted(files):
            path = Path(directory) / name
            if path.suffix not in SOURCE_SUFFIXES:
                continue
            try:
                if not stat.S_ISREG(path.lstat().st_mode):
                    continue
                with path.open(encoding="utf-8") as source:
                    for number, line in enumerate(source, start=1):
                        for rule in rules_for(line, path.suffix):
                            print(json.dumps({
                                "path": str(path.relative_to(root)),
                                "line": number,
                                "rule": rule,
                            }))
            except (OSError, UnicodeError):
                report_error(path)
    return complete


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    return 0 if scan(parser.parse_args().project.absolute()) else 1


if __name__ == "__main__":
    sys.exit(main())
