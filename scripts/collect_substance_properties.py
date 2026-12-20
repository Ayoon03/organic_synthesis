# -*- coding: utf-8 -*-
"""Collect measured melting/boiling points for the adopted route's substances.

The state analysis asks a simple question: at the temperature each condition
model recommended, is every substance in the flask actually a liquid?  Answering
it needs melting and boiling points.  EPI Suite estimates them; this script
collects the *measured* values PubChem publishes, so the estimate always has a
measured value next to it and the report never rests on an estimate alone.

Nothing here is invented.  Each value is the literal string PubChem's
Experimental Properties section carries, together with the reference PubChem
credits it to.  A substance PubChem has no measured value for is written out
with ``null`` and shows up in the report as a gap, not as a guess.

Output: results/extra-analysis/substance-properties-pubchem.json
"""

import sys as _sys
if hasattr(_sys.stdout, "reconfigure"):
    _sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    _sys.stderr.reconfigure(encoding="utf-8", errors="replace")

import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "extra-analysis" / "substance-properties-pubchem.json"

PUG = "https://pubchem.ncbi.nlm.nih.gov/rest/pug"
PUGVIEW = "https://pubchem.ncbi.nlm.nih.gov/rest/pug_view/data/compound"

# The substances the adopted route puts in a flask, plus every solvent the
# condition models recommended for either step.
SUBSTANCES = [
    # --- step 1 reactants and product ---
    {"key": "bromoiodobenzene", "name_ko": "1-브로모-2-아이오도벤젠",
     "smiles": "Brc1ccccc1I", "role": "1단계 아릴 할라이드"},
    {"key": "dimethylbenzenethiol", "name_ko": "2,4-다이메틸벤젠싸이올",
     "smiles": "Cc1ccc(S)c(C)c1", "role": "1단계 싸이올"},
    {"key": "intermediate_bromo", "name_ko": "1-브로모-2-[(2,4-다이메틸페닐)싸이오]벤젠",
     "smiles": "Cc1ccc(Sc2ccccc2Br)c(C)c1", "role": "1단계 생성물 / 2단계 기질 (브로모)"},
    {"key": "intermediate_iodo", "name_ko": "1-아이오도-2-[(2,4-다이메틸페닐)싸이오]벤젠",
     "smiles": "Cc1ccc(Sc2ccccc2I)c(C)c1", "role": "2단계 기질 대안 (아이오도)"},
    # --- step 2 reactant and final product ---
    {"key": "piperazine", "name_ko": "피페라진",
     "smiles": "C1CNCCN1", "role": "2단계 아민"},
    {"key": "vortioxetine", "name_ko": "보티옥세틴 (유리염기)",
     "smiles": "Cc1ccc(Sc2ccccc2N2CCNCC2)c(C)c1", "role": "최종 생성물"},
    # --- solvents the condition models recommended ---
    {"key": "isopropanol", "name_ko": "2-프로판올",
     "smiles": "CC(C)O", "role": "용매 (ASKCOS v1, 1단계)"},
    {"key": "dmf", "name_ko": "N,N-다이메틸폼아마이드",
     "smiles": "CN(C)C=O", "role": "용매 (ASKCOS v1, 1단계)"},
    {"key": "water", "name_ko": "물",
     "smiles": "O", "role": "용매 (ASKCOS v1, 1단계)"},
    {"key": "toluene", "name_ko": "톨루엔",
     "smiles": "Cc1ccccc1", "role": "용매 (ASKCOS v1·v2, 2단계)"},
    {"key": "dmso", "name_ko": "다이메틸설폭사이드",
     "smiles": "CS(C)=O", "role": "용매 (ASKCOS v1, 2단계)"},
    {"key": "dioxane", "name_ko": "1,4-다이옥세인",
     "smiles": "C1COCCO1", "role": "용매 (ASKCOS v1, 2단계)"},
    {"key": "collidine", "name_ko": "2,4,6-트라이메틸피리딘 (콜리딘)",
     "smiles": "Cc1cc(C)nc(C)c1", "role": "용매 (ASKCOS v1, 2단계 구리 조건)"},
    {"key": "ethylene_glycol", "name_ko": "에틸렌 글라이콜",
     "smiles": "OCCO", "role": "첨가제 (ASKCOS v1, 1단계)"},
]

WANTED = {"Melting Point": "melting_point", "Boiling Point": "boiling_point"}


def get(url, tries=3):
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=30) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as exc:  # noqa: BLE001 - reported, not swallowed
            if attempt == tries - 1:
                return {"__error__": "%s: %s" % (type(exc).__name__, exc)}
            time.sleep(2 * (attempt + 1))
    return None


def resolve_cid(smiles):
    url = "%s/compound/smiles/%s/cids/JSON" % (PUG, urllib.parse.quote(smiles, safe=""))
    data = get(url)
    if not data or "__error__" in data:
        return None, (data or {}).get("__error__", "no response")
    cids = (data.get("IdentifierList") or {}).get("CID") or []
    cids = [c for c in cids if c]
    if not cids:
        return None, "PubChem에 일치하는 CID 없음"
    return cids[0], None


def walk_sections(section, path, found):
    heading = section.get("TOCHeading", "")
    here = path + [heading]
    if heading in WANTED:
        for info in section.get("Information", []) or []:
            value = info.get("Value") or {}
            text = None
            for sw in value.get("StringWithMarkup") or []:
                text = sw.get("String")
                if text:
                    break
            if text is None and "Number" in value:
                nums = value.get("Number") or []
                unit = value.get("Unit", "")
                text = " ".join(str(n) for n in nums) + ((" " + unit) if unit else "")
            if not text:
                continue
            found[WANTED[heading]].append({
                "value": text,
                "reference": info.get("Reference") or info.get("Name"),
            })
    for sub in section.get("Section", []) or []:
        walk_sections(sub, here, found)


def experimental_properties(cid):
    data = get("%s/%s/JSON?heading=Experimental+Properties" % (PUGVIEW, cid))
    found = {"melting_point": [], "boiling_point": []}
    if not data or "__error__" in data:
        return found, (data or {}).get("__error__", "no response")
    record = data.get("Record") or {}
    for section in record.get("Section", []) or []:
        walk_sections(section, [], found)
    return found, None


def main():
    results = []
    for sub in SUBSTANCES:
        entry = dict(sub)
        cid, err = resolve_cid(sub["smiles"])
        entry["pubchem_cid"] = cid
        if cid is None:
            entry["lookup_error"] = err
            entry["melting_point"] = None
            entry["boiling_point"] = None
            print("  %-22s CID 없음 (%s)" % (sub["key"], err))
            results.append(entry)
            continue
        props, perr = experimental_properties(cid)
        if perr:
            entry["lookup_error"] = perr
        entry["melting_point"] = props["melting_point"] or None
        entry["boiling_point"] = props["boiling_point"] or None
        print("  %-22s CID %-9s mp %d건 bp %d건" % (
            sub["key"], cid, len(props["melting_point"]), len(props["boiling_point"])))
        results.append(entry)
        time.sleep(0.25)  # PubChem asks for at most 5 requests per second

    payload = {
        "source": "PubChem PUG REST / PUG-View, Experimental Properties",
        "collected_by": "scripts/collect_substance_properties.py",
        "note": "측정값이다. 추정값(EPI Suite)과 섞어 쓰지 않는다. 값이 null인 물질은 PubChem에 측정값이 없다는 뜻이며, 추정으로 채우지 않는다.",
        "substances": results,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    print("\n기록: %s" % OUT)


if __name__ == "__main__":
    main()
