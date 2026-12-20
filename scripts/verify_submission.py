#!/usr/bin/env python3
"""Verify that the submitted DOCX was produced by the checked report builder."""

import argparse
import re
import sys
from pathlib import Path

from docx import Document

ROOT = Path(__file__).resolve().parents[1]
MARKER_RE = re.compile(
    r"^organic_synthesis_pipeline=1; assembled_utc="
    r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z; "
    r"evidence_sha256=[0-9a-f]{12}; checker_findings=(\d+)$"
)
REJECTION = "파이프라인을 거치지 않은 파일이다. 제출물로 인정할 수 없다"


def verify(path):
    path = Path(path).resolve()
    try:
        comments = Document(str(path)).core_properties.comments or ""
    except Exception as exc:
        print(REJECTION)
        print("DOCX를 읽을 수 없다: %s" % exc)
        return 1

    match = MARKER_RE.fullmatch(comments.strip())
    if not match or int(match.group(1)) != 0:
        print(REJECTION)
        if comments:
            print("파이프라인 표식이 없거나 검사기 지적이 0건이 아니다.")
        return 1

    print("파이프라인 표식 확인: 검사기 지적 0건; evidence sha256 %s." %
          re.search(r"evidence_sha256=([0-9a-f]{12})", comments).group(1))
    return 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("docx", nargs="?", default=str(ROOT / "report" / "final.docx"))
    args = parser.parse_args()
    return verify(args.docx)


if __name__ == "__main__":
    sys.exit(main())
