# -*- coding: utf-8 -*-
"""Rebuild the submission ZIP from skill/solar-synthesis-report.

The ZIP is what gets uploaded to Solar Pro 4, by the author and by the professor
reproducing the work, so it has to match the repository exactly.  Building it
with a script rather than by hand means the two cannot drift apart: run this
after any edit to SKILL.md or its references, and commit both.

File dates inside the archive are fixed and text files are packed with LF endings,
so an unchanged skill always produces a byte-identical ZIP and a changed one
produces a visible diff.  The normalising matters on Windows: with
core.autocrlf=true a fresh clone checks the skill out as CRLF, and packing the
working copy as-is made the ZIP differ from one built on Linux by a byte per line
-- same content, but anyone rebuilding to verify saw a diff and had to work out
whether it meant anything.

Output: solar-synthesis-report-skill.zip
"""

import sys as _sys
if hasattr(_sys.stdout, "reconfigure"):
    _sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    _sys.stderr.reconfigure(encoding="utf-8", errors="replace")

import hashlib
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "skill" / "solar-synthesis-report"
OUT = ROOT / "solar-synthesis-report-skill.zip"
FIXED_DATE = (2026, 12, 15, 0, 0, 0)
TEXT_SUFFIXES = {".md", ".json", ".txt", ".yml", ".yaml"}


def payload(path):
    """File bytes, with LF endings for text so the ZIP is platform-independent."""
    raw = path.read_bytes()
    if path.suffix.lower() in TEXT_SUFFIXES:
        return raw.replace(b"\r\n", b"\n")
    return raw


def main():
    files = sorted(p for p in SRC.rglob("*") if p.is_file())
    if not files:
        raise SystemExit("skill 폴더가 비어 있다: %s" % SRC)
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
        for path in files:
            arc = "solar-synthesis-report/" + str(path.relative_to(SRC)).replace("\\", "/")
            info = zipfile.ZipInfo(arc, date_time=FIXED_DATE)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, payload(path))
            print("  %s" % arc)
    digest = hashlib.sha256(OUT.read_bytes()).hexdigest()
    print("\n%s\n크기 %d바이트, sha256 %s" % (OUT, OUT.stat().st_size, digest))


if __name__ == "__main__":
    main()
