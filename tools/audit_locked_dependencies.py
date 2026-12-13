"""Audit the complete hashed profile lock export with expiring exceptions."""

from __future__ import annotations

import json
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
EXCEPTIONS = ROOT / ".github" / "dependency-audit-exceptions.json"


def main() -> None:
    today = datetime.now(UTC).date().isoformat()
    seen: set[str] = set()
    ignored: list[str] = []
    for entry in json.loads(EXCEPTIONS.read_text(encoding="utf-8")):
        advisory = entry["advisory"]
        from_date = datetime.strptime(entry["expires"], "%Y-%m-%d").date().isoformat()
        if not advisory.strip() or advisory in seen or not entry["reason"].strip():
            raise SystemExit(f"Invalid or duplicate advisory exception: {advisory!r}")
        if from_date <= today:
            raise SystemExit(
                f"Dependency audit exception expired: {advisory} ({from_date})"
            )
        seen.add(advisory)
        ignored.extend(("--ignore-vuln", advisory))

    with TemporaryDirectory() as directory:
        requirements = Path(directory) / "requirements.txt"
        subprocess.run(
            [
                "poetry",
                "export",
                "--with",
                "lint,test,security",
                "--format",
                "requirements.txt",
                "--output",
                str(requirements),
            ],
            cwd=ROOT,
            check=True,
        )
        subprocess.run(
            [
                sys.executable,
                "-m",
                "pip_audit",
                "--disable-pip",
                "--require-hashes",
                "--requirement",
                str(requirements),
                *ignored,
            ],
            cwd=ROOT,
            check=True,
        )


if __name__ == "__main__":
    main()
