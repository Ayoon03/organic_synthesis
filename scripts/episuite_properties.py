# -*- coding: utf-8 -*-
"""EPI Suite (MPBPWIN) melting and boiling point estimates for the same substances.

PubChem has measured values for every solvent in the route but for none of the
intermediates, and a temperature check with holes in it is not a check.  EPI
Suite estimates the missing values from structure.

Running it on the solvents as well, where a measured value already exists, is
deliberate: it turns the estimator's own error into a measured quantity, so the
estimate used for an intermediate carries a stated uncertainty instead of being
quoted as if it were a measurement.

The calculation is EPA's own EPI Suite.  It is reached through EPA's hosted EPI
Suite service (https://episuite.dev), because the desktop build installed under
``synthesis-models/tools/episuite-411`` is GUI-only — its MPBPWIN executable
opens a window and waits, with no batch entry point a script can call.  The
module and version that produced each number are recorded with it.

Output: results/extra-analysis/substance-properties-episuite.json
"""

import sys as _sys
if hasattr(_sys.stdout, "reconfigure"):
    _sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    _sys.stderr.reconfigure(encoding="utf-8", errors="replace")

import json
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXTRA = ROOT / "results" / "extra-analysis"
MEASURED = EXTRA / "substance-properties-pubchem.json"
OUT = EXTRA / "substance-properties-episuite.json"

API = "https://episuite.dev/api/submit"
VERSION_RE = re.compile(r"(MPBPWIN v[\d.]+)")


def query(smiles):
    url = "%s?smiles=%s" % (API, urllib.parse.quote(smiles, safe=""))
    req = urllib.request.Request(url, headers={"Accept": "application/json"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as exc:  # noqa: BLE001
            if attempt == 2:
                return {"__error__": "%s: %s" % (type(exc).__name__, exc)}
            time.sleep(3 * (attempt + 1))
    return None


def value_of(block):
    sel = (block or {}).get("selectedValue") or {}
    if sel.get("units") == "celsius" and sel.get("value") is not None:
        return round(float(sel["value"]), 1)
    return None


def main():
    data = json.loads(MEASURED.read_text(encoding="utf-8"))
    substances = []
    version = None
    for sub in data["substances"]:
        result = query(sub["smiles"])
        entry = {"key": sub["key"], "name_ko": sub["name_ko"],
                 "smiles": sub["smiles"], "role": sub.get("role")}
        if not result or "__error__" in result:
            entry["error"] = (result or {}).get("__error__", "응답 없음")
            entry["melting_point_c"] = None
            entry["boiling_point_c"] = None
            print("  %-22s 실패 (%s)" % (sub["key"], entry["error"]))
            substances.append(entry)
            continue
        mp_block = result.get("meltingPoint")
        bp_block = result.get("boilingPoint")
        entry["melting_point_c"] = value_of(mp_block)
        entry["boiling_point_c"] = value_of(bp_block)
        out_text = (mp_block or {}).get("output") or ""
        m = VERSION_RE.search(out_text)
        if m and version is None:
            version = m.group(1)
        entry["method"] = m.group(1) if m else "MPBPWIN"
        entry["raw_output"] = out_text.strip() or None
        print("  %-22s mp %s °C, bp %s °C"
              % (sub["key"], entry["melting_point_c"], entry["boiling_point_c"]))
        substances.append(entry)
        time.sleep(0.5)

    # How far the estimate falls from the measured value, where both exist.
    from statistics import median
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "state_analysis", str(ROOT / "scripts" / "state_analysis.py"))
    state = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(state)

    errors = {"melting_point": [], "boiling_point": []}
    for sub, est in zip(data["substances"], substances):
        for prop, key in (("melting_point", "melting_point_c"),
                          ("boiling_point", "boiling_point_c")):
            measured = state.summarise(sub.get(prop))
            if measured and est.get(key) is not None:
                errors[prop].append({
                    "key": sub["key"],
                    "measured_c": measured["celsius"],
                    "estimated_c": est[key],
                    "difference_c": round(est[key] - measured["celsius"], 1),
                })
    accuracy = {}
    for prop, rows in errors.items():
        if rows:
            diffs = [abs(r["difference_c"]) for r in rows]
            accuracy[prop] = {
                "n_compared": len(rows),
                "median_absolute_error_c": round(median(diffs), 1),
                "max_absolute_error_c": round(max(diffs), 1),
                "comparisons": rows,
            }

    payload = {
        "source": "EPA EPI Suite, MPBPWIN 모듈 (https://episuite.dev/api)",
        "program_version": version or "MPBPWIN",
        "local_install": "synthesis-models/tools/episuite-411 (GUI 전용이라 스크립트로 호출할 수 없다)",
        "note": ("추정값이다. 실측값과 섞지 않는다. 아래 accuracy는 실측값이 있는 물질에서 "
                 "이 추정기가 실제로 얼마나 빗나갔는지를 잰 것이며, 실측값이 없는 물질의 "
                 "추정값을 인용할 때 함께 적는다."),
        "generator": "scripts/episuite_properties.py",
        "accuracy_against_measured": accuracy,
        "substances": substances,
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    for prop, acc in accuracy.items():
        print("\n%s: 실측값이 있는 %d개 물질에서 중앙 절대오차 %.1f °C, 최대 %.1f °C"
              % (prop, acc["n_compared"], acc["median_absolute_error_c"],
                 acc["max_absolute_error_c"]))
    print("\n기록: %s" % OUT)


if __name__ == "__main__":
    main()
