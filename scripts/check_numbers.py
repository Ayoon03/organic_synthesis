# -*- coding: utf-8 -*-
"""Check that every number in a generated report is backed by the evidence files.

Usage:
  python -I scripts/check_numbers.py --report results/vortioxetine-report.md \
      --evidence results/a.json results/b.json ...

The script pulls every numeric literal out of the evidence JSON, builds the set of
values a report may legitimately quote (the raw value plus the same value rounded
to 0, 1 and 2 decimals), then flags any percentage, temperature or score in the
report that is not in that set.  It also fails outright on values that were
measured and then superseded, so a stale number can never slip back in.

Exit code 0 = clean, 1 = findings.  Findings are advisory for a human reader of
the report; they are never auto-edited into the report, because the report text
must stay exactly as Solar Pro 4 wrote it.
"""

import io as _io
import sys as _sys
if hasattr(_sys.stdout, "reconfigure"):
    _sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    _sys.stderr.reconfigure(encoding="utf-8", errors="replace")
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Values produced by an input ordering that the repository's own data.py showed to
# be wrong (ligand.base.amine.aryl_halide.pd.additive).  They were replaced by the
# repo ordering in vortioxetine-yield-rxnyields-bh-v2.json and must not reappear.
RETRACTED = {
    83.43: "rxn_yields iodo, superseded input ordering (now 77.56)",
    78.85: "rxn_yields bromo, superseded input ordering (now 70.10)",
    53.80: "rxn_yields chloro, superseded input ordering (now 43.04)",
}

# A single chloro yield quoted without its notation-sensitivity spread is a finding
# in itself: the Cl prediction moved over 12-64% across equivalent SMILES.
CL_CANONICAL = 43.04
CL_SPREAD_MARKERS = ("12.0", "12,0", "63.9", "64", "민감도", "변동", "범위", "불확실")

NUM_RE = re.compile(r"-?\d+(?:\.\d+)?")
# numbers the report states as a quantity worth checking
CLAIM_RE = re.compile(
    r"(-?\d+(?:\.\d+)?)\s*(%|퍼센트|K\b|°C|℃)"
)
# Only genuinely ambiguous small integers are waved through (step numbers, counts,
# "3개 후보").  Anything with a decimal point must match the evidence exactly at the
# precision it was written with, so a fabricated "91.3%" cannot pass as "about 91".
TRIVIAL_INTS = set(range(0, 13)) | {100}


def collect_numbers(obj, out):
    if isinstance(obj, dict):
        for v in obj.values():
            collect_numbers(v, out)
    elif isinstance(obj, list):
        for v in obj:
            collect_numbers(v, out)
    elif isinstance(obj, bool):
        return
    elif isinstance(obj, (int, float)):
        out.add(float(obj))
    elif isinstance(obj, str):
        for m in NUM_RE.finditer(obj):
            try:
                out.add(float(m.group()))
            except ValueError:
                pass


def written_decimals(literal):
    return len(literal.split(".")[1]) if "." in literal else 0


def supported(literal, raw_values):
    """True when some evidence number, read at the precision the report wrote it
    with, equals the reported value."""
    val = float(literal)
    nd = written_decimals(literal)
    if nd == 0 and val == int(val) and int(val) in TRIVIAL_INTS:
        return True
    for v in raw_values:
        if round(v, nd) == round(val, nd):
            return True
        # Kelvin in the evidence, Celsius in the report
        if v > 250 and round(v - 273.15, nd) == round(val, nd):
            return True
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--report", required=True)
    ap.add_argument("--evidence", nargs="+", required=True)
    ap.add_argument("--json-out", default=None)
    args = ap.parse_args()

    raw_values = set()
    ev_files = []
    for name in args.evidence:
        p = Path(name).resolve()
        data = json.loads(p.read_bytes().decode("utf-8-sig"))
        collect_numbers(data, raw_values)
        ev_files.append(p.name)

    text = Path(args.report).resolve().read_text(encoding="utf-8")
    findings = []

    for m in CLAIM_RE.finditer(text):
        val = float(m.group(1))
        unit = m.group(2)
        start = max(0, m.start() - 70)
        context = " ".join(text[start:m.end() + 40].split())
        if round(val, 2) in RETRACTED:
            findings.append({
                "severity": "error",
                "kind": "retracted_value",
                "value": val,
                "unit": unit,
                "reason": RETRACTED[round(val, 2)],
                "context": context,
            })
            continue
        if not supported(m.group(1), raw_values):
            findings.append({
                "severity": "error",
                "kind": "unsupported_number",
                "value": val,
                "unit": unit,
                "reason": "이 값은 제공된 근거 JSON 어디에도 없다.",
                "context": context,
            })

    # chloro yield must carry its uncertainty
    if re.search(r"43\.0\d?", text):
        window_ok = False
        for m in re.finditer(r"43\.0\d?", text):
            window = text[max(0, m.start() - 400):m.end() + 400]
            if any(mark in window for mark in CL_SPREAD_MARKERS):
                window_ok = True
                break
        if not window_ok:
            findings.append({
                "severity": "error",
                "kind": "chloro_without_uncertainty",
                "value": CL_CANONICAL,
                "unit": "%",
                "reason": "클로로 수율을 단일값으로 제시했다. 표기 민감도 범위(약 12~64%)를 "
                          "함께 적어야 한다.",
                "context": "",
            })

    # every figure the report references must exist
    figdir = ROOT / "results" / "figures"
    for m in re.finditer(r"!\[[^\]]*\]\(([^)]+)\)", text):
        ref = m.group(1).strip()
        name = Path(ref).name
        # Figures live in results/figures and in subfolders of it, such as
        # figures/cpk for the space-filling models.  Match on the file name so a
        # report that writes figures/cpk/x.png is checked against the real file.
        if not (figdir / name).exists() and not any(figdir.rglob(name)):
            findings.append({
                "severity": "error",
                "kind": "missing_figure",
                "value": None,
                "unit": None,
                "reason": "보고서가 참조한 그림 파일이 results/figures 에 없다: " + ref,
                "context": ref,
            })

    report = {
        "report": str(Path(args.report).resolve()),
        "evidence_files": ev_files,
        "distinct_evidence_numbers": len(raw_values),
        "findings": findings,
        "clean": not findings,
    }
    out = json.dumps(report, ensure_ascii=False, indent=2)
    if args.json_out:
        Path(args.json_out).resolve().write_text(out, encoding="utf-8")
    print(out)
    return 0 if not findings else 1


if __name__ == "__main__":
    sys.exit(main())
