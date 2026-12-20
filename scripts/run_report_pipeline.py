# -*- coding: utf-8 -*-
"""One command for the whole report loop: generate, verify, build.

    python scripts/run_report_pipeline.py --revision 1

Step 1 asks Solar Pro 4 for the report (needs UPSTAGE_API_KEY).
Step 2 checks every number and figure reference against the evidence.
Step 3 lays the Markdown out as the submitted .docx.

If step 2 finds something, the fix is to edit skill/solar-synthesis-report/SKILL.md
and rerun with the next --revision.  Nothing here edits the report text: the
assignment requires every sentence in the report to be Solar Pro 4's own.
"""

import io as _io
import sys as _sys
if hasattr(_sys.stdout, "reconfigure"):
    _sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    _sys.stderr.reconfigure(encoding="utf-8", errors="replace")
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable

TARGET = "보티옥세틴 (vortioxetine), 유리염기, SMILES Cc1ccc(Sc2ccccc2N2CCNCC2)c(C)c1"

EVIDENCE = [
    "installation-status.json",
    "results/vortioxetine-routes-digest.json",
    # SynthEx 실제 실행. 3장의 "두 경로 모델이 갈린 지점" 소절이 여기서 나온다.
    "results/synthex-vortioxetine/comparison.json",
    "results/synthex-vortioxetine/run-attempts.json",
    "results/vortioxetine-context-v2-step1-CS.json",
    "results/vortioxetine-context-v2-step2-bromo.json",
    "results/vortioxetine-context-step1-CS.json",
    "results/vortioxetine-context-step2-bromo.json",
    "results/vortioxetine-context-step2-iodo.json",
    "results/vortioxetine-parrot-step1-CS.json",
    "results/vortioxetine-parrot-step2-bromo.json",
    "results/vortioxetine-parrot-step2-iodo.json",
    "results/vortioxetine-yield-rxnyields-bh-v2.json",
    "results/vortioxetine-yield-drfp.json",
    "results/vortioxetine-yield-drfp-ordercheck.json",
    "results/vortioxetine-domain-scope.json",
    "results/figures/figures.manifest.json",
    # The bundle itself, so the checks that need a row's label, step and rank --
    # not just its number -- have something to read.  The raw files carry the same
    # numbers but say nothing about which row a number in the report came from.
    "skill/solar-synthesis-report/references/evidence-bundle.json",
    # 추가 분석. 보고서의 "구조와 물성으로 본 검토" 장이 이 파일들에서 나온다.
    "results/extra-analysis/state-analysis.json",
    "results/extra-analysis/steric-analysis.json",
    "results/extra-analysis/mopac-pm6-charges.json",
    "results/extra-analysis/substance-properties-pubchem.json",
    "results/extra-analysis/substance-properties-episuite.json",
    "results/figures/cpk/cpk.manifest.json",
    # 판단 지점과 각 지점에 걸린 근거. 보고서 "합성 실험에 대한 결론" 장이 여기서 나온다.
    "results/synthesis-decisions.json",
]


# The heading itself marks the block.  An HTML comment would have been tidier,
# but build_report_docx.py has no notion of comments and rendered it as a visible
# line of text at the top of the document.
WARNING_HEADING = "# 검증 미통과 — 제출 전에 확인할 것"


def prepend_warning(md, findings, checks):
    """Put the findings at the top of the report, above the title.

    Written by the build, not by Solar, so it is labelled as such and tells the
    reader to delete it before submitting.  The report body below it is untouched:
    the rule that only Solar Pro 4 writes the report still holds, because this
    section is tooling output about the report rather than part of it.
    """
    text = md.read_text(encoding="utf-8")
    if text.startswith(WARNING_HEADING):  # a re-run replaces the old block
        text = text.split("\n---\n", 1)[-1].lstrip("\n")

    by_kind = {}
    for f in findings:
        by_kind.setdefault(f["kind"], []).append(f)
    lines = [WARNING_HEADING,
             "",
             "이 절은 `scripts/check_numbers.py`의 검증 결과이며 **보고서 본문이 아니다.** "
             "빌드 스크립트가 넣었고, Solar Pro 4가 쓴 글이 아니다. 아래를 해결한 뒤 "
             "다시 생성하고, 제출본에서는 이 절이 없어야 한다.",
             "",
             "지적 %d건. 전체 내역은 `%s`에 있다." % (len(findings), checks.name),
             "",
             "| 종류 | 건수 | 내용 |",
             "|---|---|---|"]
    for kind, items in sorted(by_kind.items(), key=lambda kv: -len(kv[1])):
        sample = items[0]["reason"].replace("|", "/")
        if len(items) > 1:
            sample += " (외 %d건)" % (len(items) - 1)
        lines.append("| `%s` | %d | %s |" % (kind, len(items), sample))
    lines += ["",
              "고칠 곳은 보고서 파일이 아니라 `references/outline.json`의 해당 장 지시이거나 "
              "`SKILL.md`의 규칙이다. 본문을 손으로 고치면 과제 조건이 깨진다.",
              "",
              "---",
              ""]
    md.write_text("\n".join(lines) + "\n" + text, encoding="utf-8")


def run(cmd, **kw):
    print("\n$", " ".join(str(c) for c in cmd[:3]), "...")
    return subprocess.run([str(c) for c in cmd], cwd=str(ROOT), **kw)


def main():
    from _freshness import check_and_report
    if not check_and_report():
        return 1

    ap = argparse.ArgumentParser()
    ap.add_argument("--revision", type=int, required=True,
                    help="보고서 판 번호. 매 재생성마다 1씩 올린다.")
    ap.add_argument("--target", default=TARGET)
    ap.add_argument("--prepare-only", action="store_true")
    ap.add_argument("--skip-generate", action="store_true",
                    help="이미 생성된 Markdown으로 검증과 docx 빌드만 다시 한다.")
    ap.add_argument("--reasoning-effort", default="max",
                    choices=["none", "minimal", "low", "medium", "high", "xhigh", "max"],
                    help="Solar reasoning effort. 생략하면 API에서 추론이 꺼지므로 항상 명시해 보낸다. 기본값 max는 SKILL.md의 설정표와 같다.")
    ap.add_argument("--max-tokens", type=int, default=65536,
                    help="출력 토큰 예산. 추론 토큰이 여기에 포함되므로 넉넉히 둔다.")
    ap.add_argument("--allow-partial", action="store_true",
                    help="장이 덜 모여도 조립해서 docx까지 만든다. 빠진 장은 자리 표시로 남는다. "
                         "한 장만 받아 보고 결과를 먼저 확인할 때 쓴다.")
    ap.add_argument("--tag", default="",
                    help="추론 수준 비교처럼 같은 revision으로 여러 번 돌릴 때 파일 이름에 붙일 꼬리표 (예: max, medium).")
    args = ap.parse_args()

    outdir = ROOT / "results" / "report"
    outdir.mkdir(parents=True, exist_ok=True)
    stem = "vortioxetine-report-r%d" % args.revision
    if args.tag:
        stem += "-" + args.tag
    md = outdir / (stem + ".md")
    docx = outdir / (stem + ".docx")
    checks = outdir / (stem + ".checks.json")

    evidence = [str(ROOT / e) for e in EVIDENCE]
    # Named the way docs/SOLAR-CONSOLE.ko.md and SKILL.md tell a person to name it,
    # so the folder the pipeline writes and the folder someone fills in by hand from
    # the console are the same one.
    # The tag stays in the name so a reasoning-level comparison (same revision,
    # several tags) does not have each run reuse the previous run's chapters:
    # solar_chapters.py skips a chapter file that already exists.
    chapters_dir = outdir / ("r%d%s-chapters"
                             % (args.revision, "-" + args.tag if args.tag else ""))

    # The bundle is rebuilt every run so the evidence the chapters see and the
    # evidence the checks run against cannot drift apart.
    r = run([PY, ROOT / "scripts" / "make_evidence_bundle.py"])
    if r.returncode != 0:
        return r.returncode

    if not args.skip_generate:
        if not args.prepare_only and not os.environ.get("UPSTAGE_API_KEY"):
            print("UPSTAGE_API_KEY가 설정되지 않았다. 요청 자료만 준비한다.")
            args.prepare_only = True
        cmd = [PY, ROOT / "scripts" / "solar_chapters.py",
               "--outdir", str(chapters_dir),
               "--reasoning-effort", args.reasoning_effort,
               "--max-tokens", str(args.max_tokens)]
        if args.prepare_only:
            cmd.append("--prepare-only")
        r = run(cmd)
        if r.returncode != 0:
            return r.returncode
        if args.prepare_only:
            print("\n요청 자료만 준비했다. 키를 설정한 뒤 --prepare-only 없이 다시 실행한다.")
            print("콘솔에서 손으로 돌리려면 results/report/console/ 아래 장별 파일을 쓴다.")
            return 0

    # Assembly owns the chapter order and the figures, so neither depends on
    # what the model remembered to write.
    r = run([PY, ROOT / "scripts" / "assemble_report.py",
             "--chapters", str(chapters_dir), "--output", str(md)]
            + (["--allow-partial"] if args.allow_partial else []))
    if r.returncode != 0:
        print("\n조립에 실패했다. 빠진 장을 --only 로 다시 생성한다:")
        print("  python scripts/solar_chapters.py --outdir %s --only <장번호>" % chapters_dir)
        print("받은 장만으로 먼저 docx를 보려면 --allow-partial 을 붙인다:")
        print("  python scripts/run_report_pipeline.py --revision %d --skip-generate --allow-partial"
              % args.revision)
        return r.returncode

    if not md.exists():
        print("보고서 Markdown이 없다:", md)
        return 1

    r = run([PY, ROOT / "scripts" / "check_numbers.py",
             "--report", str(md), "--json-out", str(checks),
             "--evidence"] + evidence)
    verify_rc = r.returncode

    # The docx is always built, findings or not.  Blocking it was worse than the
    # problem it guarded against: the submission *is* the docx, so refusing to
    # write one leaves nothing to read, nothing to judge and nothing to submit,
    # and the figures -- the thing the whole redesign was for -- stay invisible.
    # Findings instead go in a warning section at the front of the document, where
    # they cannot be missed, and the exit code still reports them.
    if verify_rc != 0:
        findings = json.loads(checks.read_text(encoding="utf-8"))["findings"]
        prepend_warning(md, findings, checks)
        print("\n검증에서 지적이 %d건 나왔다. docx는 만들되 맨 앞에 경고 절을 넣는다."
              % len(findings))
        by_chapter = {}
        for f in findings:
            by_chapter.setdefault(f.get("context") or f["kind"], []).append(f["reason"])
        for where, reasons in list(by_chapter.items())[:12]:
            print("  [%s]" % where)
            for reason in reasons[:3]:
                print("     -", reason)

    r = run([PY, ROOT / "scripts" / "build_report_docx.py",
             "--markdown", str(md), "--output", str(docx)])
    build_rc = r.returncode

    print("\n=== 요약 ===")
    print("장별 원문 :", chapters_dir)
    print("Markdown  :", md)
    print("docx      :", docx)
    print("검증 결과 :", "통과" if verify_rc == 0 else "지적 사항 있음 -> " + str(checks))
    if verify_rc != 0:
        print("\n보고서 본문을 직접 고쳐서 해결하지 않는다. 고칠 곳은 둘 중 하나다.")
        print("  1. 한두 장만 문제라면 그 장의 지시를 outline.json에서 다듬고 그 장만 다시 생성한다:")
        print("       python scripts/solar_chapters.py --outdir %s --only <장번호> --overwrite"
              % chapters_dir)
        print("       python scripts/run_report_pipeline.py --revision %d --skip-generate"
              % args.revision)
        print("  2. 전체가 문제라면 SKILL.md와 outline.json을 다듬고 판 번호를 올려 다시 돌린다:")
        print("       python scripts/run_report_pipeline.py --revision %d" % (args.revision + 1))
    prov = chapters_dir / "chapters.provenance.json"
    if prov.exists():
        p = json.loads(prov.read_text(encoding="utf-8"))
        models = {c.get("author_model") for c in p.get("chapters", [])}
        print("작성 모델:", ", ".join(sorted(m for m in models if m)),
              "| 장 %d개" % len(p.get("chapters", [])))
    return 0 if (verify_rc == 0 and build_rc == 0) else 2


if __name__ == "__main__":
    sys.exit(main())
