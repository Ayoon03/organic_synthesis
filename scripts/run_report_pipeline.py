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


def run(cmd, **kw):
    print("\n$", " ".join(str(c) for c in cmd[:3]), "...")
    return subprocess.run([str(c) for c in cmd], cwd=str(ROOT), **kw)


def main():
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

    if not args.skip_generate:
        if not args.prepare_only and not os.environ.get("UPSTAGE_API_KEY"):
            print("UPSTAGE_API_KEY가 설정되지 않았다. 요청 자료만 준비한다.")
            args.prepare_only = True
        cmd = [PY, ROOT / "scripts" / "solar_report.py",
               "--target", args.target,
               "--evidence"] + evidence + [
               "--output", str(md),
               "--reasoning-effort", args.reasoning_effort,
               "--max-tokens", str(args.max_tokens)]
        if args.prepare_only:
            cmd.append("--prepare-only")
        r = run(cmd)
        if r.returncode != 0:
            return r.returncode
        if args.prepare_only:
            print("\n요청 자료만 준비했다. 키를 설정한 뒤 --prepare-only 없이 다시 실행한다.")
            return 0

    if not md.exists():
        print("보고서 Markdown이 없다:", md)
        return 1

    r = run([PY, ROOT / "scripts" / "check_numbers.py",
             "--report", str(md), "--json-out", str(checks),
             "--evidence"] + evidence)
    verify_rc = r.returncode

    r = run([PY, ROOT / "scripts" / "build_report_docx.py",
             "--markdown", str(md), "--output", str(docx)])
    build_rc = r.returncode

    print("\n=== 요약 ===")
    print("Markdown :", md)
    print("docx     :", docx)
    print("검증 결과:", "통과" if verify_rc == 0 else "지적 사항 있음 -> " + str(checks))
    if verify_rc != 0:
        print("\n지적 사항은 보고서를 직접 고쳐서 해결하지 않는다.")
        print("skill/solar-synthesis-report/SKILL.md의 해당 지침을 다듬고")
        print("  python scripts/run_report_pipeline.py --revision %d" % (args.revision + 1))
        print("로 다시 생성한다.")
    prov = md.with_suffix(".provenance.json")
    if prov.exists():
        p = json.loads(prov.read_text(encoding="utf-8"))
        print("작성 모델:", p.get("author_model"), "| 응답 ID:", p.get("response_id"))
    return 0 if (verify_rc == 0 and build_rc == 0) else 2


if __name__ == "__main__":
    sys.exit(main())
