# -*- coding: utf-8 -*-
"""Check each recommended temperature against the physical state of the flask.

A condition model recommends a temperature; it does not check whether the
solvent still exists as a liquid there, or whether a reactant has melted.  This
script does that check.  For every condition the ASKCOS recommenders returned it
compares the recommended temperature with the melting and boiling points of the
solvent and of each substance that step puts in the flask, and records a verdict.

Melting and boiling points come from two files and are never mixed:

* ``substance-properties-pubchem.json`` — measured values, collected by
  ``collect_substance_properties.py``.  Preferred whenever present.
* ``substance-properties-episuite.json`` — EPI Suite estimates, used only for
  substances PubChem has no measured value for (the two intermediates and the
  product).  If that file is absent the substances simply come out as "값 없음";
  nothing is guessed.

Output: results/extra-analysis/state-analysis.json and state-analysis.md
"""

import sys as _sys
if hasattr(_sys.stdout, "reconfigure"):
    _sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    _sys.stderr.reconfigure(encoding="utf-8", errors="replace")

import json
import re
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXTRA = ROOT / "results" / "extra-analysis"
MEASURED = EXTRA / "substance-properties-pubchem.json"
ESTIMATED = EXTRA / "substance-properties-episuite.json"
RESULTS = ROOT / "results"

# Which substances sit in the flask at each step of the adopted route, beyond
# the solvent the model named.
STEP_SUBSTANCES = {
    "step1": ["bromoiodobenzene", "dimethylbenzenethiol", "intermediate_bromo"],
    "step2": ["piperazine", "intermediate_bromo", "vortioxetine"],
    "step2_iodo": ["piperazine", "intermediate_iodo", "vortioxetine"],
}

# The condition files, with the step they belong to and how to read them.
CONDITION_FILES = [
    ("results/vortioxetine-context-step1-CS.json", "step1", "v1"),
    ("results/vortioxetine-context-step2-bromo.json", "step2", "v1"),
    ("results/vortioxetine-context-step2-iodo.json", "step2_iodo", "v1"),
    ("results/vortioxetine-context-v2-step1-CS.json", "step1", "v2"),
    ("results/vortioxetine-context-v2-step2-bromo.json", "step2", "v2"),
]

NUM = re.compile(r"(-?\d+(?:\.\d+)?)")


def topic(word):
    """Attach the right Korean topic particle (은/는) to a noun."""
    last = word.strip()[-1] if word and word.strip() else ""
    if "가" <= last <= "힣":
        return word + ("은" if (ord(last) - 0xAC00) % 28 else "는")
    return word + "은(는)"


def to_celsius(text):
    """Parse one PubChem property string into °C, or return None.

    Handles the shapes PubChem actually uses: "223 °F (NTP, 1992)",
    "300 to 313 °F at 760 mmHg", "-44.5 °C", "170.4 °C".  A string that names a
    pressure other than atmospheric, or that carries no recognisable unit, is
    rejected rather than guessed at.
    """
    if not text:
        return None
    s = text.replace("°", "°")
    low = s.lower()
    if "mm hg" in low or "mmhg" in low:
        # Keep only values at (or near) atmospheric pressure.
        m = re.search(r"at\s*(\d+(?:\.\d+)?)\s*mm\s?hg", low)
        if m and abs(float(m.group(1)) - 760.0) > 20.0:
            return None
    # The value is whatever precedes the first unit marker.
    m = re.search(r"(-?\d+(?:\.\d+)?)(?:\s*(?:to|-|–)\s*(-?\d+(?:\.\d+)?))?\s*°?\s*([CF])\b",
                  s, flags=re.IGNORECASE)
    if not m:
        return None
    lo = float(m.group(1))
    hi = float(m.group(2)) if m.group(2) else lo
    value = (lo + hi) / 2.0
    if m.group(3).upper() == "F":
        value = (value - 32.0) * 5.0 / 9.0
    return value


def summarise(entries):
    """Reduce a property's many literature entries to one number plus its spread."""
    if not entries:
        return None
    values = []
    for e in entries:
        v = to_celsius(e.get("value"))
        if v is not None:
            values.append(v)
    if not values:
        return None
    return {
        "celsius": round(statistics.median(values), 1),
        "min": round(min(values), 1),
        "max": round(max(values), 1),
        "n_sources": len(values),
    }


def load_properties():
    props = {}
    data = json.loads(MEASURED.read_text(encoding="utf-8"))
    for sub in data["substances"]:
        props[sub["key"]] = {
            "name_ko": sub["name_ko"],
            "smiles": sub["smiles"],
            "role": sub.get("role"),
            "pubchem_cid": sub.get("pubchem_cid"),
            "mp": summarise(sub.get("melting_point")),
            "bp": summarise(sub.get("boiling_point")),
        }
        props[sub["key"]]["mp_source"] = "측정" if props[sub["key"]]["mp"] else None
        props[sub["key"]]["bp_source"] = "측정" if props[sub["key"]]["bp"] else None
        props[sub["key"]]["source"] = (
            "PubChem 실측값" if (props[sub["key"]]["mp"] or props[sub["key"]]["bp"]) else None)
    if ESTIMATED.exists():
        est = json.loads(ESTIMATED.read_text(encoding="utf-8"))
        acc = est.get("accuracy_against_measured") or {}
        props["__estimator__"] = {
            "program": est.get("program_version"),
            "mp_median_abs_error_c": (acc.get("melting_point") or {}).get("median_absolute_error_c"),
            "bp_median_abs_error_c": (acc.get("boiling_point") or {}).get("median_absolute_error_c"),
        }
        for sub in est["substances"]:
            key = sub["key"]
            cur = props.setdefault(key, {
                "name_ko": sub.get("name_ko"), "smiles": sub.get("smiles"),
                "role": sub.get("role"), "mp": None, "bp": None, "source": None})
            # Estimates only fill holes; a measured value is never overwritten.
            filled = []
            if cur.get("mp") is None and sub.get("melting_point_c") is not None:
                cur["mp"] = {"celsius": sub["melting_point_c"], "n_sources": 1}
                cur["mp_source"] = "추정"
                filled.append("녹는점")
            if cur.get("bp") is None and sub.get("boiling_point_c") is not None:
                cur["bp"] = {"celsius": sub["boiling_point_c"], "n_sources": 1}
                cur["bp_source"] = "추정"
                filled.append("끓는점")
            if filled:
                existing = cur.get("source")
                label = "%s: EPI Suite 추정값" % ", ".join(filled)
                cur["source"] = ("%s, %s" % (existing, label)) if existing else label
                cur["episuite_method"] = sub.get("method")
    return props


def estimated_caveat(props, which):
    """A sentence that says an estimate was used, and how far it usually falls."""
    est = props.get("__estimator__") or {}
    err = est.get("mp_median_abs_error_c" if which == "mp" else "bp_median_abs_error_c")
    name = "녹는점" if which == "mp" else "끓는점"
    if err is None:
        return " 이 값은 EPI Suite 추정값이다."
    return (" 이 %s은 실측값이 아니라 EPI Suite 추정값이고, 같은 추정기가 실측값이 있는 "
            "물질에서 보인 중앙 절대오차가 %.1f °C라 판정 자체가 불확실하다." % (name, err))


def verdict(temp_c, solvent_key, step, props):
    """What the flask looks like at this temperature."""
    notes = []
    flags = []
    solvent = props.get(solvent_key)
    if solvent and solvent.get("bp"):
        bp = solvent["bp"]["celsius"]
        if temp_c >= bp:
            flags.append("용매 끓는점 초과")
            notes.append("추천 온도 %.1f °C가 %s의 끓는점 %.1f °C보다 %.1f °C 높다. "
                         "상압 플라스크에서는 용매가 끓어 유지할 수 없고, 환류나 가압 반응기가 필요하다."
                         % (temp_c, solvent["name_ko"], bp, temp_c - bp))
        elif bp - temp_c <= 10.0:
            flags.append("용매 끓는점 근처")
            notes.append("추천 온도 %.1f °C가 %s의 끓는점 %.1f °C에서 %.1f °C 아래라 환류에 가깝다."
                         % (temp_c, solvent["name_ko"], bp, bp - temp_c))
    elif solvent:
        notes.append("%s의 끓는점 값이 없어 용매 상태를 판정하지 못했다." % solvent["name_ko"])
    for key in STEP_SUBSTANCES.get(step, []):
        sub = props.get(key)
        if not sub:
            continue
        mp = sub.get("mp")
        bp = sub.get("bp")
        if mp and temp_c < mp["celsius"]:
            estimated = sub.get("mp_source") == "추정"
            flags.append("%s 고체%s" % (sub["name_ko"], " (추정)" if estimated else ""))
            notes.append("%s 녹는점이 %.1f °C라 추천 온도 %.1f °C에서 순물질로는 고체다. "
                         "용매에 녹는지가 반응 성립의 전제가 된다.%s"
                         % (topic(sub["name_ko"]), mp["celsius"], temp_c,
                            estimated_caveat(props, "mp") if estimated else ""))
        if bp and temp_c >= bp["celsius"]:
            estimated = sub.get("bp_source") == "추정"
            flags.append("%s 기화%s" % (sub["name_ko"], " (추정)" if estimated else ""))
            notes.append("%s 끓는점이 %.1f °C라 추천 온도 %.1f °C에서 기화한다. "
                         "밀폐하지 않으면 반응계를 빠져나간다.%s"
                         % (topic(sub["name_ko"]), bp["celsius"], temp_c,
                            estimated_caveat(props, "bp") if estimated else ""))
    if not flags:
        notes.append("추천 온도 %.1f °C에서 용매와 반응물 모두 상태 문제가 없다." % temp_c)
    return flags, notes


SOLVENT_BY_SMILES = {
    "CC(C)O": "isopropanol", "CN(C)C=O": "dmf", "O": "water",
    "Cc1ccccc1": "toluene", "CS(C)=O": "dmso", "C1COCCO1": "dioxane",
    "Cc1cc(C)nc(C)c1": "collidine", "OCCO": "ethylene_glycol",
}


def read_conditions():
    rows = []
    for rel, step, version in CONDITION_FILES:
        path = ROOT / rel
        if not path.exists():
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        if version == "v1":
            for rank, cond in enumerate(data.get("conditions", []), start=1):
                rows.append({
                    "file": rel, "step": step, "model": data.get("model"),
                    "rank": rank, "temperature_c": round(float(cond[0]), 1),
                    "solvent_smiles": cond[1], "reagents": cond[2], "catalyst": cond[3],
                })
        else:
            for rank, cond in enumerate(data.get("response", []), start=1):
                agents = [a["smi_or_name"] for a in cond.get("agents", [])
                          if a.get("role") != "REACTANT"]
                solvent = next((a for a in agents if a in SOLVENT_BY_SMILES), "")
                rows.append({
                    "file": rel, "step": step, "model": data.get("model"),
                    "rank": rank,
                    "temperature_c": round(float(cond["temperature"]) - 273.15, 1),
                    "temperature_source": "%.2f K" % cond["temperature"],
                    "solvent_smiles": solvent,
                    "agents": agents,
                })
    return rows


def main():
    props = load_properties()
    rows = read_conditions()
    analysed = []
    for row in rows:
        solvent_key = SOLVENT_BY_SMILES.get(row.get("solvent_smiles", ""))
        flags, notes = verdict(row["temperature_c"], solvent_key, row["step"], props)
        entry = dict(row)
        entry["solvent"] = props.get(solvent_key, {}).get("name_ko") if solvent_key else None
        entry["solvent_bp_c"] = (props.get(solvent_key, {}).get("bp") or {}).get("celsius") \
            if solvent_key else None
        entry["flags"] = flags
        entry["notes"] = notes
        analysed.append(entry)

    payload = {
        "question": "조건 예측 모델이 추천한 온도에서 용매와 반응물은 어떤 상태인가.",
        "generator": "scripts/state_analysis.py",
        "property_sources": {
            "measured": "results/extra-analysis/substance-properties-pubchem.json (PubChem 실측)",
            "estimated": ("results/extra-analysis/substance-properties-episuite.json (EPI Suite 추정)"
                          if ESTIMATED.exists() else "미실행 — EPI Suite 결과 파일이 없다"),
        },
        "properties": props,
        "conditions": analysed,
    }
    EXTRA.mkdir(parents=True, exist_ok=True)
    (EXTRA / "state-analysis.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")

    lines = ["# 추천 온도에서의 물질 상태 분석", "",
             "조건 예측 모델이 추천한 온도를, 그 온도에서 플라스크 안 물질이 실제로 액체인지와 대조한다.",
             "녹는점·끓는점은 PubChem 실측값을 우선 쓰고, 실측값이 없는 물질만 EPI Suite 추정값으로 채운다.",
             "", "## 물성 표", "",
             "| 물질 | 역할 | 녹는점 °C | 끓는점 °C | 출처 |", "|---|---|---|---|---|"]
    for key, p in props.items():
        if key.startswith("__"):
            continue
        mp = p["mp"]["celsius"] if p.get("mp") else "값 없음"
        bp = p["bp"]["celsius"] if p.get("bp") else "값 없음"
        lines.append("| %s | %s | %s | %s | %s |" % (
            p.get("name_ko"), p.get("role") or "", mp, bp, p.get("source") or "없음"))
    if ESTIMATED.exists():
        est = json.loads(ESTIMATED.read_text(encoding="utf-8"))
        acc = est.get("accuracy_against_measured") or {}
        lines += ["", "## 추정기가 얼마나 맞는가", "",
                  "위 표의 추정값은 EPI Suite가 구조에서 계산한 것이다. 실측값이 있는 물질에 같은 추정기를",
                  "돌려 보면 그 추정기가 이 물질군에서 얼마나 빗나가는지 알 수 있다.", ""]
        for prop, name in (("melting_point", "녹는점"), ("boiling_point", "끓는점")):
            block = acc.get(prop)
            if not block:
                continue
            lines += ["### %s" % name, "",
                      "실측값이 있는 %d개 물질에서 중앙 절대오차 %.1f °C, 최대 %.1f °C."
                      % (block["n_compared"], block["median_absolute_error_c"],
                         block["max_absolute_error_c"]), "",
                      "| 물질 | 실측 °C | 추정 °C | 차이 °C |", "|---|---|---|---|"]
            names = {k: v.get("name_ko") for k, v in props.items() if not k.startswith("__")}
            for row in sorted(block["comparisons"], key=lambda r: -abs(r["difference_c"])):
                lines.append("| %s | %.1f | %.1f | %+.1f |" % (
                    names.get(row["key"], row["key"]), row["measured_c"],
                    row["estimated_c"], row["difference_c"]))
            lines.append("")

    lines += ["", "## 조건별 판정", "",
              "| 모델 | 단계 | 순위 | 추천 온도 °C | 용매 | 용매 끓는점 °C | 판정 |",
              "|---|---|---|---|---|---|---|"]
    for e in analysed:
        lines.append("| %s | %s | %d | %.1f | %s | %s | %s |" % (
            e["model"], e["step"], e["rank"], e["temperature_c"],
            e.get("solvent") or "미확인", e.get("solvent_bp_c") if e.get("solvent_bp_c") is not None else "값 없음",
            ", ".join(e["flags"]) if e["flags"] else "문제 없음"))
    lines += ["", "## 설명", ""]
    for e in analysed:
        lines.append("**%s · %s 순위 %d (%.1f °C)**" % (e["model"], e["step"], e["rank"], e["temperature_c"]))
        for n in e["notes"]:
            lines.append("- %s" % n)
        lines.append("")
    (EXTRA / "state-analysis.md").write_text("\n".join(lines), encoding="utf-8")

    n_flagged = sum(1 for e in analysed if e["flags"])
    print("조건 %d건 중 %d건에서 상태 문제가 잡혔다." % (len(analysed), n_flagged))
    print("기록: %s, %s" % (EXTRA / "state-analysis.json", EXTRA / "state-analysis.md"))


if __name__ == "__main__":
    main()
