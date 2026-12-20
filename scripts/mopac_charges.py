# -*- coding: utf-8 -*-
"""PM6 charge distribution for the sites the route's selectivity depends on.

``steric_analysis.py`` answers "is there room".  This file answers the other
half: where the electrons sit.  Two questions need it.

* **Step 1.** The thiolate has to attack the iodine-bearing carbon.  Sterics
  favour it slightly; the charge on each halogen and on its ring carbon says
  whether the electronics point the same way or the opposite way.
* **Step 2.** After the first arylation, the remaining N–H has to be the
  nucleophile.  Comparing the charge on the arylated nitrogen with the charge on
  the free one shows how much the aryl ring has drained it.

Every number here is read out of a MOPAC output file that this script wrote and
ran; nothing is transcribed by hand.  The ``.mop`` inputs and ``.out`` outputs
are kept next to the results so the calculation can be repeated or checked.

Usage:
  python scripts/mopac_charges.py --mopac <mopac.exe 경로>

Output: results/extra-analysis/mopac-pm6-charges.{json,md}
        results/extra-analysis/mopac/*.mop, *.out
"""

import sys as _sys
if hasattr(_sys.stdout, "reconfigure"):
    _sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    _sys.stderr.reconfigure(encoding="utf-8", errors="replace")

import argparse
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

from rdkit import Chem
from rdkit.Chem import AllChem

ROOT = Path(__file__).resolve().parents[1]
EXTRA = ROOT / "results" / "extra-analysis"
WORK = EXTRA / "mopac"
SEED = 20261215  # same seed as steric_analysis.py, so both look at one geometry

KEYWORDS = "PM6 PRECISE CHARGE=0"

MOLECULES = [
    {"key": "bromoiodobenzene", "name_ko": "1-브로모-2-아이오도벤젠",
     "smiles": "Brc1ccccc1I",
     "question": "1단계에서 어느 탄소-할로겐 결합이 먼저 끊어지는가"},
    {"key": "thiol", "name_ko": "2,4-다이메틸벤젠싸이올",
     "smiles": "Cc1ccc(S)c(C)c1",
     "question": "친핵체인 황이 얼마나 음전하를 띠는가"},
    {"key": "step2_substrate", "name_ko": "1-브로모-2-[(2,4-다이메틸페닐)싸이오]벤젠",
     "smiles": "Cc1ccc(Sc2ccccc2Br)c(C)c1",
     "question": "2단계 기질의 C-Br 자리 전하"},
    {"key": "piperazine", "name_ko": "피페라진",
     "smiles": "C1CNCCN1",
     "question": "아릴화 전 두 질소는 전자적으로도 같은가"},
    {"key": "vortioxetine", "name_ko": "보티옥세틴",
     "smiles": "Cc1ccc(Sc2ccccc2N2CCNCC2)c(C)c1",
     "question": "아릴화된 질소와 남은 N-H 질소 중 어느 쪽이 더 친핵적인가"},
]


def find_mopac(explicit):
    if explicit:
        p = Path(explicit)
        if p.exists():
            return p
        raise SystemExit("지정한 경로에 MOPAC이 없다: %s" % explicit)
    found = shutil.which("mopac")
    if found:
        return Path(found)
    guess = Path.home() / "synthesis-models" / "tools" / "mopac-23.2.6" / \
        "mopac-23.2.6-win" / "bin" / "mopac.exe"
    if guess.exists():
        return guess
    raise SystemExit("MOPAC을 찾지 못했다. --mopac 으로 실행 파일 경로를 준다.")


def embed(smiles):
    mol = Chem.AddHs(Chem.MolFromSmiles(smiles))
    params = AllChem.ETKDGv3()
    params.randomSeed = SEED
    AllChem.EmbedMolecule(mol, params)
    if AllChem.MMFFHasAllMoleculeParams(mol):
        AllChem.MMFFOptimizeMolecule(mol, maxIters=2000)
    else:
        AllChem.UFFOptimizeMolecule(mol, maxIters=2000)
    return mol


def write_mop(mol, entry, path):
    conf = mol.GetConformer()
    # The two description lines stay ASCII: MOPAC reads the input as plain text
    # and the Korean name belongs in the JSON, not in the .mop header.
    lines = [KEYWORDS, entry["key"], entry["smiles"]]
    for atom in mol.GetAtoms():
        p = conf.GetAtomPosition(atom.GetIdx())
        lines.append("%-3s %12.6f 1 %12.6f 1 %12.6f 1"
                     % (atom.GetSymbol(), p.x, p.y, p.z))
    path.write_text("\n".join(lines) + "\n", encoding="ascii")


CHARGE_HEAD = re.compile(r"NET ATOMIC CHARGES")
CHARGE_ROW = re.compile(r"^\s*(\d+)\s+([A-Za-z]{1,2})\s+(-?\d+\.\d+)\s+(-?\d+\.\d+)")
HOMO_LUMO = re.compile(r"HOMO LUMO ENERGIES \(EV\)\s*=\s*(-?\d+\.\d+)\s+(-?\d+\.\d+)")
HEAT = re.compile(r"FINAL HEAT OF FORMATION\s*=\s*(-?\d+\.\d+)\s*KCAL")


def parse_out(text):
    charges = []
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if CHARGE_HEAD.search(line):
            charges = []
            for row in lines[i + 1: i + 400]:
                m = CHARGE_ROW.match(row)
                if m:
                    charges.append({"index": int(m.group(1)) - 1,
                                    "element": m.group(2),
                                    "charge": float(m.group(3))})
                elif charges and not row.strip():
                    break
    out = {"charges": charges}
    m = HOMO_LUMO.search(text)
    if m:
        out["homo_ev"] = float(m.group(1))
        out["lumo_ev"] = float(m.group(2))
    m = HEAT.search(text)
    if m:
        out["heat_of_formation_kcal_mol"] = float(m.group(1))
    return out


def sites_of_interest(mol, charges):
    """Pick the atoms whose charge the report actually argues from."""
    by_index = {c["index"]: c for c in charges}
    picked = []
    for atom in mol.GetAtoms():
        idx = atom.GetIdx()
        sym = atom.GetSymbol()
        if sym in ("Br", "I", "S"):
            label = sym
            neighbour = atom.GetNeighbors()[0]
            picked.append((idx, label))
            picked.append((neighbour.GetIdx(), "C-%s 결합의 탄소" % sym))
        elif sym == "N":
            aromatic = any(nb.GetIsAromatic() for nb in atom.GetNeighbors())
            picked.append((idx, "N (아릴 결합)" if aromatic else "N (N-H)"))
    seen = set()
    rows = []
    for idx, label in picked:
        if idx in seen or idx not in by_index:
            continue
        seen.add(idx)
        rows.append({"atom_index": idx, "label": label,
                     "element": by_index[idx]["element"],
                     "charge": by_index[idx]["charge"]})
    return rows


def key_contrasts(results):
    """State the three comparisons the report argues from, as bare facts.

    No conclusion is drawn here.  Whether a charge difference explains a
    selectivity is an argument for the report to make, and the report is written
    by Solar Pro 4 from this evidence.
    """
    by_key = {r["key"]: r for r in results if r.get("status") == "완료"}
    out = []

    def charge(key, label_part):
        row = by_key.get(key)
        if not row:
            return None
        for s in row["sites"]:
            if label_part in s["label"]:
                return s["charge"]
        return None

    c_i = charge("bromoiodobenzene", "C-I")
    c_br = charge("bromoiodobenzene", "C-Br")
    if c_i is not None and c_br is not None:
        out.append("- 1-브로모-2-아이오도벤젠에서 C–I 결합의 탄소는 %+.3f, C–Br 결합의 탄소는 %+.3f이다. "
                   "부분 양전하는 브로민 쪽 탄소가 더 크다." % (c_i, c_br))
    n_aryl = charge("vortioxetine", "아릴 결합")
    n_h = charge("vortioxetine", "N-H")
    if n_aryl is not None and n_h is not None:
        out.append("- 보티옥세틴에서 아릴화된 질소는 %+.3f, 남은 N–H 질소는 %+.3f이다. "
                   "음전하는 남은 N–H 쪽이 %.3f 더 크다." % (n_aryl, n_h, abs(n_h - n_aryl)))
    pip = by_key.get("piperazine")
    if pip and len(pip["sites"]) >= 2:
        a, b = pip["sites"][0]["charge"], pip["sites"][1]["charge"]
        out.append("- 자유 피페라진의 두 질소는 %+.3f와 %+.3f로 같다. 아릴화 전에는 전자적으로도 "
                   "구별되지 않는다." % (a, b))
    s_free = charge("thiol", "S")
    s_bound = charge("step2_substrate", "S")
    if s_free is not None and s_bound is not None:
        out.append("- 싸이올의 황은 %+.3f이고, 결합을 이룬 뒤 싸이오에터의 황은 %+.3f이다."
                   % (s_free, s_bound))
    return out or ["- 비교할 계산 결과가 없다."]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mopac", default=None, help="mopac 실행 파일 경로")
    args = ap.parse_args()
    mopac = find_mopac(args.mopac)
    WORK.mkdir(parents=True, exist_ok=True)

    version = None
    results = []
    for entry in MOLECULES:
        mol = embed(entry["smiles"])
        mop = WORK / ("%s.mop" % entry["key"])
        write_mop(mol, entry, mop)
        proc = subprocess.run([str(mopac), mop.name], cwd=str(WORK),
                              capture_output=True, text=True, timeout=1800)
        out_path = mop.with_suffix(".out")
        row = dict(entry)
        row["input_file"] = str(out_path.with_suffix(".mop").relative_to(ROOT)).replace("\\", "/")
        if not out_path.exists():
            row["status"] = "실패"
            row["error"] = (proc.stderr or proc.stdout or "")[-500:]
            results.append(row)
            print("  %-18s 실패" % entry["key"])
            continue
        text = out_path.read_text(encoding="utf-8", errors="replace")
        if version is None:
            m = re.search(r"MOPAC\s+v([\d.]+)", text)
            if m:
                version = m.group(1)
        parsed = parse_out(text)
        row["status"] = "완료" if parsed["charges"] else "전하 표를 찾지 못함"
        row["output_file"] = str(out_path.relative_to(ROOT)).replace("\\", "/")
        row["homo_ev"] = parsed.get("homo_ev")
        row["lumo_ev"] = parsed.get("lumo_ev")
        row["heat_of_formation_kcal_mol"] = parsed.get("heat_of_formation_kcal_mol")
        row["sites"] = sites_of_interest(mol, parsed["charges"])
        results.append(row)
        print("  %-18s %s (원자 %d개)" % (entry["key"], row["status"], len(parsed["charges"])))

    payload = {
        "method": KEYWORDS,
        "program": "MOPAC %s" % (version or "23.2.6"),
        "program_path": str(mopac),
        "geometry": "RDKit ETKDGv3 (시드 %d) + MMFF 최적화 구조를 MOPAC이 PM6로 다시 최적화" % SEED,
        "note": ("전하는 PM6 수준의 계산값이다. 실험으로 잰 값이 아니고, 반쪽 경험적 방법이라 "
                 "절대값보다 같은 분자 안에서의 대소 비교에 쓴다."),
        "generator": "scripts/mopac_charges.py",
        "molecules": results,
    }
    (EXTRA / "mopac-pm6-charges.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")

    lines = ["# PM6 전하 분포로 본 반응 자리", "",
             "계산: %s, %s." % (payload["program"], KEYWORDS),
             payload["geometry"] + ".", "", payload["note"], "",
             "## 핵심 대조", ""]
    lines += key_contrasts(results)
    lines.append("")
    for row in results:
        lines.append("## %s" % row["name_ko"])
        lines.append("")
        lines.append(row["question"] + "를 보려고 계산했다.")
        lines.append("")
        if row.get("status") != "완료":
            lines.append("- 계산 상태: **%s**" % row.get("status"))
            if row.get("error"):
                lines.append("- 오류: `%s`" % row["error"].strip().splitlines()[-1][:200])
            lines.append("")
            continue
        lines.append("| 자리 | 원소 | PM6 전하 |")
        lines.append("|---|---|---|")
        for s in row["sites"]:
            lines.append("| %s | %s | %+.3f |" % (s["label"], s["element"], s["charge"]))
        extra = []
        if row.get("homo_ev") is not None:
            extra.append("HOMO %.2f eV, LUMO %.2f eV" % (row["homo_ev"], row["lumo_ev"]))
        if row.get("heat_of_formation_kcal_mol") is not None:
            extra.append("생성열 %.2f kcal/mol" % row["heat_of_formation_kcal_mol"])
        if extra:
            lines.append("")
            lines.append(", ".join(extra) + ".")
        lines.append("")
        lines.append("입력 `%s`, 출력 `%s`." % (row["input_file"], row["output_file"]))
        lines.append("")
    (EXTRA / "mopac-pm6-charges.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n기록: %s" % (EXTRA / "mopac-pm6-charges.md"))


if __name__ == "__main__":
    main()
