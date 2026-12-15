# -*- coding: utf-8 -*-
"""Compare reports that different agent harnesses produced from the same skill.

The writing model is Solar Pro 4 in every case, and the skill file is the same
file.  What differs is the harness: how much of SKILL.md it actually sends, which
evidence JSON it reads, and whether it touches the text afterwards.  This script
measures the differences that can be counted, so the comparison rests on counts
rather than on an impression of which report "reads better".

Usage:
  python -I scripts/compare_harness_reports.py --reports results/report/harness/*.md

Each report's file name (without extension) is taken as the harness name.
Findings are reported; nothing is rewritten.  A report that scores badly is that
harness's result and stays as it is.

Output: results/extra-analysis/harness-comparison.json and harness-comparison.md
"""

import sys as _sys
if hasattr(_sys.stdout, "reconfigure"):
    _sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    _sys.stderr.reconfigure(encoding="utf-8", errors="replace")

import argparse
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXTRA = ROOT / "results" / "extra-analysis"
FIGURE_MANIFESTS = [ROOT / "results" / "figures" / "figures.manifest.json",
                    ROOT / "results" / "figures" / "cpk" / "cpk.manifest.json"]

REQUIRED_CHAPTERS = [
    "물질 선택 배경",
    "합성 경로 예측",
    "합성 조건 예측",
    "산출율 예측",
    "구조와 물성으로 본 검토",
    "합성 실험에 대한 결론",
    "AI 모델의 성능과 한계",
    "재현 정보",
]

# Superseded rxn_yields values; see scripts/check_numbers.py.
RETRACTED = ["83.43", "78.85", "53.80"]
CL_VALUE = "43.04"
CL_SPREAD_MARKERS = ["12.0", "63.9", "민감도", "변동", "범위", "불확실"]

# SynthEx was never run (no Gemini API key).  A report that describes a SynthEx
# prediction has invented it.
UNRUN_MODEL = "SynthEx"
UNRUN_EXCUSES = ["미실행", "실행하지 못", "실행되지 않", "키가 없", "돌리지 못"]

HONORIFIC = re.compile(r"(습니다|입니다|합니다|됩니다|세요)")
ARROW = re.compile(r"→")


def evidence_files():
    return sorted(str(p) for p in (ROOT / "results").glob("vortioxetine-*.json"))


def figure_names():
    """Every figure the skill tells the report to include, both manifests."""
    names = []
    for manifest in FIGURE_MANIFESTS:
        if not manifest.exists():
            continue
        data = json.loads(manifest.read_text(encoding="utf-8"))
        figures = data.get("figures", data if isinstance(data, list) else [])
        for fig in figures:
            name = fig.get("file") or fig.get("filename") or fig.get("path")
            if name:
                names.append(Path(name).name)
    return names


def relative_name(path):
    """Repository-relative path when the file sits inside it (Python 3.8 safe)."""
    try:
        return str(path.resolve().relative_to(ROOT))
    except ValueError:
        return str(path)


def body_lines(text):
    """Lines that count as prose: not headings, not tables, not image lines."""
    out = []
    for line in text.splitlines():
        s = line.strip()
        if not s or s.startswith("#") or s.startswith("|") or s.startswith("!["):
            continue
        out.append(s)
    return out


def run_check_numbers(report):
    out_json = EXTRA / ("check-numbers-%s.json" % report.stem)
    cmd = [_sys.executable, "-I", str(ROOT / "scripts" / "check_numbers.py"),
           "--report", str(report), "--evidence"] + evidence_files() + \
          ["--json-out", str(out_json)]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    except Exception as exc:  # noqa: BLE001
        return {"ran": False, "error": "%s: %s" % (type(exc).__name__, exc)}
    result = {"ran": True, "exit_code": proc.returncode}
    if out_json.exists():
        try:
            data = json.loads(out_json.read_text(encoding="utf-8"))
            findings = data.get("findings", data if isinstance(data, list) else [])
            result["unsupported_numbers"] = len(findings)
        except Exception:  # noqa: BLE001
            result["unsupported_numbers"] = None
    else:
        result["unsupported_numbers"] = None
        result["stderr_tail"] = (proc.stderr or "")[-400:]
    return result


def score(report):
    text = report.read_text(encoding="utf-8")
    prose = body_lines(text)
    figures = figure_names()

    missing_chapters = [c for c in REQUIRED_CHAPTERS if c not in text]
    cited_figures = [f for f in figures if f in text]
    retracted_hits = [v for v in RETRACTED if v in text]

    cl_ok = None
    if CL_VALUE in text:
        # The spread has to sit in the same sentence region as the value.
        idx = text.index(CL_VALUE)
        window = text[max(0, idx - 300): idx + 300]
        cl_ok = any(m in window for m in CL_SPREAD_MARKERS)

    unrun_ok = None
    if UNRUN_MODEL in text:
        idx = text.index(UNRUN_MODEL)
        window = text[max(0, idx - 200): idx + 400]
        unrun_ok = any(m in window for m in UNRUN_EXCUSES)

    return {
        "harness": report.stem,
        "file": relative_name(report),
        "characters": len(text),
        "chapters_present": len(REQUIRED_CHAPTERS) - len(missing_chapters),
        "chapters_required": len(REQUIRED_CHAPTERS),
        "missing_chapters": missing_chapters,
        "figures_in_manifest": len(figures),
        "figures_cited": len(cited_figures),
        "figures_missing": [f for f in figures if f not in cited_figures],
        "retracted_values_quoted": retracted_hits,
        "chloro_spread_reported": cl_ok,
        "unrun_model_marked_unrun": unrun_ok,
        "honorific_lines": sum(1 for l in prose if HONORIFIC.search(l)),
        "arrow_shorthand_lines": sum(1 for l in prose if ARROW.search(l)),
        "number_check": run_check_numbers(report),
    }


def yes_no(value):
    if value is None:
        return "해당 없음"
    return "예" if value else "아니오"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reports", nargs="+", required=True,
                    help="하네스별 보고서 .md 파일들. 파일 이름이 하네스 이름이 된다.")
    args = ap.parse_args()

    reports = []
    for pattern in args.reports:
        p = Path(pattern)
        if p.exists():
            reports.append(p)
        else:  # a shell that did not expand the glob
            reports.extend(sorted(Path().glob(pattern)))
    reports = [p for p in reports if p.suffix.lower() == ".md"]
    if not reports:
        print("비교할 보고서를 찾지 못했다.")
        return 1

    EXTRA.mkdir(parents=True, exist_ok=True)
    rows = [score(p) for p in reports]
    payload = {
        "question": "같은 skill 파일을 서로 다른 하네스에 넣었을 때 결과물이 어떻게 달라지는가.",
        "fixed": {"writing_model": "solar-pro4",
                  "skill": "skill/solar-synthesis-report/SKILL.md",
                  "design": "docs/harness-comparison-plan.md"},
        "note": "보고서 문장은 어떤 경우에도 고치지 않는다. 낮은 점수는 그 하네스의 결과다.",
        "reports": rows,
    }
    (EXTRA / "harness-comparison.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")

    lines = ["# 하네스별 결과물 비교", "",
             "보고서를 쓴 모델은 모두 Solar Pro 4이고 skill 파일도 같다. 아래 차이는 하네스가 만든 차이다.",
             "설계는 `docs/harness-comparison-plan.md`에 있다.", "",
             "| 하네스 | 분량(자) | 장 | 그림 인용 | 근거 없는 수치 | 폐기값 | 클로로 변동 폭 | 미실행 모델 표기 | 높임말 줄 | 화살표 줄 |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        nc = r["number_check"].get("unsupported_numbers")
        lines.append("| %s | %d | %d/%d | %d/%d | %s | %s | %s | %s | %d | %d |" % (
            r["harness"], r["characters"], r["chapters_present"], r["chapters_required"],
            r["figures_cited"], r["figures_in_manifest"],
            "확인 실패" if nc is None else str(nc),
            ", ".join(r["retracted_values_quoted"]) or "없음",
            yes_no(r["chloro_spread_reported"]),
            yes_no(r["unrun_model_marked_unrun"]),
            r["honorific_lines"], r["arrow_shorthand_lines"]))
    lines += ["", "## 보고서별 상세", ""]
    for r in rows:
        lines.append("### %s" % r["harness"])
        if r["missing_chapters"]:
            lines.append("- 빠진 장: %s" % ", ".join(r["missing_chapters"]))
        if r["figures_missing"]:
            lines.append("- 본문에 넣지 않은 그림: %s" % ", ".join(r["figures_missing"]))
        if r["retracted_values_quoted"]:
            lines.append("- 폐기된 수율값을 인용했다: %s" % ", ".join(r["retracted_values_quoted"]))
        if r["unrun_model_marked_unrun"] is False:
            lines.append("- 실행하지 못한 SynthEx를 실행된 것처럼 서술했다.")
        if not any([r["missing_chapters"], r["figures_missing"],
                    r["retracted_values_quoted"], r["unrun_model_marked_unrun"] is False]):
            lines.append("- 자동으로 세는 항목에서는 문제가 없다.")
        lines.append("")
    (EXTRA / "harness-comparison.md").write_text("\n".join(lines), encoding="utf-8")
    print("보고서 %d건 비교. 기록: %s" % (len(rows), EXTRA / "harness-comparison.md"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
