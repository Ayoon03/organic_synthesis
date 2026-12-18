# -*- coding: utf-8 -*-
"""One command the agent runs over and over until the docx exists.

Three attempts at this failed because the skill asked the agent to carry the
whole procedure in its head: check the repo, read an 83 KB evidence file and an
18 KB outline, write nine files to exactly-right paths, then run three commands
in order.  From a one-line prompt that is too much to complete, and when a step
cannot be completed the agent improvises -- which is how a summary of the
repository came out instead of a report.

So the procedure moves in here.  The agent runs `python scripts/report.py`, is
told exactly one thing to do, does it, and runs the same command again.  It never
picks a path, never tracks which chapters are done, never decides when to
assemble, and never opens the big JSON files: everything a chapter needs is
printed for it.  When the last chapter lands, this script assembles, verifies and
builds the docx on its own.

No API key and no network.  Only python-docx, and only for the final step.

    python scripts/report.py            what to do next
    python scripts/report.py finish     assemble + verify + docx, right now
    python scripts/report.py reset      throw away this revision's chapters
"""

import sys as _sys
if hasattr(_sys.stdout, "reconfigure"):
    _sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    _sys.stderr.reconfigure(encoding="utf-8", errors="replace")

import argparse
import json
import subprocess
from pathlib import Path

_here = Path(__file__).resolve().parent
if str(_here) not in _sys.path:
    _sys.path.insert(0, str(_here))

import chapter_prompt

ROOT = Path(__file__).resolve().parents[1]
REPORT_DIR = ROOT / "results" / "report"
BUNDLE = REPORT_DIR / "evidence-bundle.json"
SKILL_BUNDLE = ROOT / "skill" / "solar-synthesis-report" / "references" / "evidence-bundle.json"
PY = _sys.executable

RULE = "=" * 72


def say(*lines):
    for line in lines:
        print(line)


def run(script, *args):
    cmd = [PY, str(ROOT / "scripts" / script)] + [str(a) for a in args]
    return subprocess.run(cmd, cwd=str(ROOT))


def load_bundle():
    """The evidence, from wherever it exists; built if neither copy is there."""
    for path in (BUNDLE, SKILL_BUNDLE):
        if path.exists():
            return json.loads(path.read_text(encoding="utf-8"))
    say("근거 묶음이 없어 새로 만든다.")
    r = run("make_evidence_bundle.py")
    if r.returncode != 0 or not BUNDLE.exists():
        say("", "근거 묶음을 만들지 못했다. 보고서를 쓸 수 없다.",
            "저장소 루트에서 실행 중인지 확인한다. 지금 위치: %s" % Path.cwd())
        return None
    return json.loads(BUNDLE.read_text(encoding="utf-8"))


def chapters_dir(revision):
    return REPORT_DIR / ("r%d-chapters" % revision)


def chapter_file(revision, chapter):
    return chapters_dir(revision) / ("ch%d-%s.md" % (chapter["id"], chapter["slug"]))


def written(revision, chapter):
    """A chapter counts as written only if it holds prose, not the prompt."""
    path = chapter_file(revision, chapter)
    if not path.exists():
        return False
    text = path.read_text(encoding="utf-8")
    if len(text.strip()) < 200:
        return False
    import assemble_report
    return not assemble_report.looks_like_prompt(text)


def finish(revision):
    """Assemble, verify, build.  A docx comes out either way."""
    md = REPORT_DIR / ("vortioxetine-report-r%d.md" % revision)
    docx = REPORT_DIR / ("vortioxetine-report-r%d.docx" % revision)
    say("", RULE, "조립하고 검증하고 docx를 만든다.", RULE)
    r = run("run_report_pipeline.py", "--revision", revision,
            "--skip-generate", "--allow-partial")
    say("", RULE)
    if docx.exists():
        say("docx가 생겼다: %s" % docx,
            "Markdown 원문:   %s" % md,
            "",
            "이 docx가 제출물이다. 답변에 보고서 본문을 옮겨 적지 않는다.")
        if r.returncode != 0:
            say("",
                "검증에서 지적이 나와 docx 맨 앞에 경고 절이 붙었다.",
                "그 절은 빌드 스크립트가 넣은 것이지 보고서 본문이 아니다.",
                "지적된 장을 다시 써서 같은 파일에 덮어쓰고 이 명령을 다시 돌리면 사라진다.")
    else:
        say("docx가 만들어지지 않았다.",
            "`python -c \"import docx\"`를 확인하고, 실패하면 `pip install python-docx`를 한다.",
            "그 뒤 `python scripts/report.py finish`를 다시 돌린다.")
    say(RULE)
    return 0 if docx.exists() else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("action", nargs="?", default="next",
                    choices=["next", "finish", "reset", "status"])
    ap.add_argument("--revision", type=int, default=1)
    args = ap.parse_args()

    outline = chapter_prompt.load_outline()
    cdir = chapters_dir(args.revision)

    if args.action == "reset":
        for p in sorted(cdir.glob("ch*.md")):
            p.unlink()
            say("지웠다: %s" % p.name)
        say("판 %d의 장을 비웠다. `python scripts/report.py`로 다시 시작한다." % args.revision)
        return 0

    done = [c for c in outline["chapters"] if written(args.revision, c)]
    todo = [c for c in outline["chapters"] if not written(args.revision, c)]

    if args.action == "status":
        say("판 %d — 쓴 장 %d / %d" % (args.revision, len(done), len(outline["chapters"])))
        for c in outline["chapters"]:
            say("  [%s] %s" % ("쓴 것" if c in done else "    ", c["heading"]))
        return 0

    if args.action == "finish":
        return finish(args.revision)

    # action == next
    if not todo:
        say("아홉 장을 모두 썼다.")
        return finish(args.revision)

    bundle = load_bundle()
    if bundle is None:
        return 1

    chapter = todo[0]
    target = chapter_file(args.revision, chapter)
    cdir.mkdir(parents=True, exist_ok=True)

    say(RULE,
        "보고서 진행: 아홉 장 가운데 %d장을 썼다. 지금 쓸 것은 아래 한 장이다."
        % len(done),
        RULE,
        "",
        "## 할 일",
        "",
        "아래 지시에 따라 이 장의 본문을 써서 **다음 파일에 저장한다.**",
        "",
        "    %s" % target,
        "",
        "저장한 뒤 `python scripts/report.py` 를 다시 돌린다. 다음 장을 알려 준다.",
        "답변에 본문을 적지 않는다. 본문이 들어가는 곳은 위 파일뿐이다.",
        "",
        RULE,
        "")
    print(chapter_prompt.build(chapter, bundle, outline))
    say("",
        RULE,
        "위 본문을 `%s` 에 저장한 뒤 `python scripts/report.py` 를 다시 돌린다." % target.name,
        "남은 장: %d개" % (len(todo) - 1),
        RULE)
    return 0


if __name__ == "__main__":
    _sys.exit(main())
