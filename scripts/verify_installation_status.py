# -*- coding: utf-8 -*-
"""Check installation-status.json against the evidence files in the repository.

installation-status.json is written by hand.  Every time a model is re-run its
evidence file changes, and the sha256 recorded here silently stops matching.  A
hash that does not match is worse than no hash at all: it tells a reproducer the
file was tampered with when in fact the record was simply never updated.

This script compares each model's `evidence` path and `evidence_sha256` against
the file actually committed, and reports every mismatch.

    python scripts/verify_installation_status.py          # report only
    python scripts/verify_installation_status.py --fix    # rewrite the hashes

--fix only ever rewrites `evidence_sha256`.  It never changes `status`, `path`,
`commit` or `evidence`, because those record a judgement about how a model was
run and only a person can make that judgement.

Exit code is 0 when everything matches and 1 when anything does not, so this can
be run before committing.
"""

import sys
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

import argparse
import collections
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATUS = ROOT / "installation-status.json"


def repo_path(recorded):
    """Windows backslashes are used in the file; resolve them against the repo."""
    return ROOT / recorded.replace("\\", "/")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fix", action="store_true",
                    help="기록된 sha256을 실제 파일 값으로 다시 쓴다")
    args = ap.parse_args()

    data = json.loads(STATUS.read_bytes().decode("utf-8-sig"),
                      object_pairs_hook=collections.OrderedDict)
    models = data.get("models", [])
    if not models:
        raise SystemExit("models 항목이 비어 있다: %s" % STATUS)

    problems = []
    fixed = []

    for m in models:
        name = m.get("name", "(이름 없음)")
        recorded_path = m.get("evidence")
        if not recorded_path:
            problems.append((name, "evidence 경로가 없다"))
            continue

        path = repo_path(recorded_path)
        if not path.exists():
            problems.append((name, "증거 파일이 저장소에 없다: %s" % recorded_path))
            continue

        actual = sha256(path)
        recorded = (m.get("evidence_sha256") or "").strip().lower()

        if recorded == actual:
            print("  일치      %-32s %s" % (name[:32], recorded_path))
        elif args.fix:
            m["evidence_sha256"] = actual
            fixed.append(name)
            was = recorded[:12] + "..." if recorded else "(비어 있음)"
            print("  수정      %-32s %s -> %s" % (name[:32], was, actual[:12] + "..."))
        else:
            was = recorded[:12] + "..." if recorded else "(비어 있음)"
            problems.append((name, "해시 불일치: 기록 %s, 실제 %s" % (was, actual[:12] + "...")))

    if args.fix and fixed:
        STATUS.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n",
                          encoding="utf-8")
        print("\n%s 갱신: %d개 항목" % (STATUS.name, len(fixed)))
        print("docs/SOURCES.md도 다시 만들어야 한다: python scripts/make_sources_doc.py")

    if problems:
        print("\n문제 %d건" % len(problems))
        for name, why in problems:
            print("  - %-32s %s" % (name[:32], why))
        if not args.fix:
            print("\n해시만 어긋난 것이라면 --fix로 다시 쓸 수 있다.")
            print("증거 파일이 없다면 경로가 잘못된 것이므로 사람이 고쳐야 한다.")
        return 1

    print("\n모든 증거 파일이 기록과 일치한다.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
