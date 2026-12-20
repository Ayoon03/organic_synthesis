# -*- coding: utf-8 -*-
"""Three-dimensional reasons for the two selectivities the adopted route needs.

The route only works if two choices go the way the prediction assumed:

1. **Step 1 — which halogen reacts.**  1-bromo-2-iodobenzene carries both a C–I
   and a C–Br bond.  The thiolate has to attack the iodine-bearing carbon and
   leave the bromine alone, or the second step has nothing to couple to.
2. **Step 2 — which nitrogen reacts.**  Piperazine has two identical NH groups.
   The aryl halide has to arylate one and stop, or the product is the bis-aryl
   piperazine instead of vortioxetine.

This script measures, on optimised 3D structures, the two quantities that decide
those choices on steric grounds: how exposed each site is (solvent-accessible
surface area per atom) and how crowded the space a catalyst must enter is
(buried volume in a sphere around the site).  Bond lengths come along because
C–I is the longer, weaker bond and that is half of the step-1 answer.

Electronic reasons — which bond the oxidative addition actually breaks first, and
which nitrogen carries more electron density — are MOPAC's job, not this file's.
This one deliberately reports geometry only.

Output: results/extra-analysis/steric-analysis.json and steric-analysis.md
"""

import sys as _sys
if hasattr(_sys.stdout, "reconfigure"):
    _sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    _sys.stderr.reconfigure(encoding="utf-8", errors="replace")

import json
import math
import random
from pathlib import Path

from rdkit import Chem
from rdkit.Chem import AllChem, rdFreeSASA
from rdkit.Chem import rdMolTransforms  # noqa: F401 - kept for geometry helpers

ROOT = Path(__file__).resolve().parents[1]
EXTRA = ROOT / "results" / "extra-analysis"

# Bondi van der Waals radii, in angstrom.
VDW = {"H": 1.20, "C": 1.70, "N": 1.55, "O": 1.52, "S": 1.80,
       "F": 1.47, "Cl": 1.75, "Br": 1.85, "I": 1.98}

SPHERE_RADIUS = 3.5  # angstrom; the radius %Vbur is conventionally reported in
N_SAMPLES = 200000
SEED = 20261215


def embed(smiles, name):
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        raise ValueError("SMILES를 읽지 못했다: %s" % smiles)
    mol = Chem.AddHs(mol)
    params = AllChem.ETKDGv3()
    params.randomSeed = SEED
    if AllChem.EmbedMolecule(mol, params) != 0:
        raise RuntimeError("3차원 구조를 만들지 못했다: %s" % name)
    if AllChem.MMFFHasAllMoleculeParams(mol):
        AllChem.MMFFOptimizeMolecule(mol, maxIters=2000)
        method = "ETKDGv3 임베딩 후 MMFF94 최적화"
    else:
        AllChem.UFFOptimizeMolecule(mol, maxIters=2000)
        method = "ETKDGv3 임베딩 후 UFF 최적화 (MMFF 파라미터 없음)"
    return mol, method


def per_atom_sasa(mol):
    radii = rdFreeSASA.classifyAtoms(mol)
    rdFreeSASA.CalcSASA(mol, radii)
    return [float(a.GetProp("SASA")) for a in mol.GetAtoms()]


def buried_volume(mol, center_idx, radius=SPHERE_RADIUS, n=N_SAMPLES):
    """Fraction of a sphere around one atom that other atoms already fill.

    The centre atom itself is excluded: the question is how much room is left
    for something else to come in, not how big the atom is.
    """
    conf = mol.GetConformer()
    cx, cy, cz = conf.GetAtomPosition(center_idx)
    others = []
    for atom in mol.GetAtoms():
        if atom.GetIdx() == center_idx:
            continue
        p = conf.GetAtomPosition(atom.GetIdx())
        r = VDW.get(atom.GetSymbol(), 1.70)
        d = math.dist((p.x, p.y, p.z), (cx, cy, cz))
        if d - r <= radius:  # only atoms that can reach into the sphere
            others.append((p.x, p.y, p.z, r * r))
    rng = random.Random(SEED + center_idx)
    inside = 0
    for _ in range(n):
        # Uniform point in the sphere.
        while True:
            x = rng.uniform(-1.0, 1.0)
            y = rng.uniform(-1.0, 1.0)
            z = rng.uniform(-1.0, 1.0)
            if x * x + y * y + z * z <= 1.0:
                break
        px, py, pz = cx + x * radius, cy + y * radius, cz + z * radius
        for ox, oy, oz, r2 in others:
            if (px - ox) ** 2 + (py - oy) ** 2 + (pz - oz) ** 2 <= r2:
                inside += 1
                break
    return round(100.0 * inside / n, 1)


def bond_length(mol, i, j):
    conf = mol.GetConformer()
    a, b = conf.GetAtomPosition(i), conf.GetAtomPosition(j)
    return round(math.dist((a.x, a.y, a.z), (b.x, b.y, b.z)), 3)


def site(mol, sasa, idx, label, attached_to=None):
    entry = {
        "label": label,
        "atom_index": idx,
        "element": mol.GetAtomWithIdx(idx).GetSymbol(),
        "sasa_a2": round(sasa[idx], 2),
        "buried_volume_percent": buried_volume(mol, idx),
    }
    if attached_to is not None:
        entry["bond_to_ring_carbon_a"] = bond_length(mol, idx, attached_to)
    return entry


def analyse_halide():
    """1-bromo-2-iodobenzene: iodine versus bromine on the same ring."""
    smiles = "Brc1ccccc1I"
    mol, method = embed(smiles, "1-브로모-2-아이오도벤젠")
    sasa = per_atom_sasa(mol)
    sites = []
    for atom in mol.GetAtoms():
        if atom.GetSymbol() in ("Br", "I"):
            carbon = atom.GetNeighbors()[0].GetIdx()
            sites.append(site(mol, sasa, atom.GetIdx(),
                              "%s (고리 탄소 %d에 결합)" % (atom.GetSymbol(), carbon),
                              attached_to=carbon))
            # The catalyst inserts at the carbon, so measure the carbon too.
            sites.append(site(mol, sasa, carbon,
                              "C–%s 결합의 고리 탄소" % atom.GetSymbol()))
    return {
        "question": "1단계에서 왜 아이오도 쪽이 먼저 반응하는가 (입체·기하 측면)",
        "smiles": smiles, "method": method, "sites": sites,
    }


def analyse_piperazine():
    """Piperazine before and after the first arylation."""
    out = {}
    mol, method = embed("C1CNCCN1", "피페라진")
    sasa = per_atom_sasa(mol)
    nitrogens = [a.GetIdx() for a in mol.GetAtoms() if a.GetSymbol() == "N"]
    out["free_piperazine"] = {
        "smiles": "C1CNCCN1", "method": method,
        "sites": [site(mol, sasa, idx, "N%d" % (n + 1))
                  for n, idx in enumerate(nitrogens)],
        "note": "두 질소는 대칭이라 첫 아릴화 전에는 구별되지 않는다. 두 값의 차이는 수치 오차 범위다.",
    }

    # After the first arylation: vortioxetine itself carries one arylated N and
    # one free NH, so it is the honest model of the mono-arylated intermediate.
    smiles = "Cc1ccc(Sc2ccccc2N2CCNCC2)c(C)c1"
    mol2, method2 = embed(smiles, "보티옥세틴")
    sasa2 = per_atom_sasa(mol2)
    sites = []
    for atom in mol2.GetAtoms():
        if atom.GetSymbol() != "N":
            continue
        aromatic_neighbour = any(nb.GetIsAromatic() for nb in atom.GetNeighbors())
        label = "아릴화된 질소 (N-아릴)" if aromatic_neighbour else "남은 N–H 질소"
        s = site(mol2, sasa2, atom.GetIdx(), label)
        s["n_hydrogens"] = atom.GetTotalNumHs(includeNeighbors=True)
        sites.append(s)
    out["mono_arylated"] = {
        "smiles": smiles, "method": method2, "sites": sites,
        "note": ("첫 아릴화가 끝난 뒤의 분자다. 두 질소 중 어느 쪽이 두 번째 아릴화를 "
                 "받기 어려운지를 노출 면적과 매몰 부피로 비교한다."),
    }
    return out


def analyse_step2_substrate():
    """The step-2 aryl bromide: the C–Br sits next to a bulky thioether."""
    smiles = "Cc1ccc(Sc2ccccc2Br)c(C)c1"
    mol, method = embed(smiles, "1-브로모-2-[(2,4-다이메틸페닐)싸이오]벤젠")
    sasa = per_atom_sasa(mol)
    sites = []
    for atom in mol.GetAtoms():
        if atom.GetSymbol() == "Br":
            carbon = atom.GetNeighbors()[0].GetIdx()
            sites.append(site(mol, sasa, atom.GetIdx(), "Br", attached_to=carbon))
            sites.append(site(mol, sasa, carbon, "C–Br 결합의 고리 탄소"))
        if atom.GetSymbol() == "S":
            sites.append(site(mol, sasa, atom.GetIdx(), "싸이오에터 황"))
    return {
        "question": "2단계 기질에서 C–Br 자리가 이웃한 싸이오에터 때문에 얼마나 가려져 있는가",
        "smiles": smiles, "method": method, "sites": sites,
    }


def fmt_sites(sites):
    lines = ["| 자리 | 원소 | 노출 면적 SASA (Å²) | 매몰 부피 %Vbur (3.5 Å) | 결합 길이 (Å) |",
             "|---|---|---|---|---|"]
    for s in sites:
        lines.append("| %s | %s | %.2f | %.1f | %s |" % (
            s["label"], s["element"], s["sasa_a2"], s["buried_volume_percent"],
            s.get("bond_to_ring_carbon_a", "—")))
    return lines


def main():
    payload = {
        "generator": "scripts/steric_analysis.py",
        "conventions": {
            "sasa": "RDKit rdFreeSASA, 원자별 용매 접근 가능 표면적. 클수록 노출되어 있다.",
            "buried_volume": ("원자 중심 반지름 %.1f Å 구에서 다른 원자의 반데르발스 "
                              "부피가 차지한 비율. 클수록 촉매가 접근할 공간이 좁다. "
                              "난수 %d점 표본, 시드 고정." % (SPHERE_RADIUS, N_SAMPLES)),
            "vdw_radii": "Bondi 반데르발스 반지름",
            "caveat": ("단일 최적화 구조 하나에서 잰 값이다. 회전 가능한 결합이 있는 분자는 "
                       "입체구조에 따라 값이 달라지므로, 순위 비교에만 쓰고 절대값으로 인용하지 않는다."),
        },
        "step1_halide_selectivity": analyse_halide(),
        "step2_substrate": analyse_step2_substrate(),
        "piperazine_nitrogen_selectivity": analyse_piperazine(),
    }
    EXTRA.mkdir(parents=True, exist_ok=True)
    (EXTRA / "steric-analysis.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")

    lines = ["# 3차원 구조로 본 반응 자리 접근성", "",
             "채택 경로가 성립하려면 두 가지 선택성이 맞아야 한다. 1단계에서는 아이오도 쪽이 먼저 반응해야 하고,",
             "2단계에서는 피페라진의 질소 하나만 아릴화되어야 한다. 이 문서는 그 두 선택을 입체 측면에서만 측정한다.",
             "전자적 이유는 MOPAC 전하 계산 쪽에서 다룬다.", "",
             "측정 규약: " + payload["conventions"]["buried_volume"], "",
             "주의: " + payload["conventions"]["caveat"], "",
             "## 1단계 — 1-브로모-2-아이오도벤젠의 두 할로겐", ""]
    lines += fmt_sites(payload["step1_halide_selectivity"]["sites"])
    lines += ["", "## 2단계 기질 — 싸이오에터 옆의 C–Br", ""]
    lines += fmt_sites(payload["step2_substrate"]["sites"])
    lines += ["", "## 피페라진의 두 질소", "",
              "### 아릴화 전 (자유 피페라진)", ""]
    lines += fmt_sites(payload["piperazine_nitrogen_selectivity"]["free_piperazine"]["sites"])
    lines += ["", payload["piperazine_nitrogen_selectivity"]["free_piperazine"]["note"], "",
              "### 첫 아릴화 후 (보티옥세틴)", ""]
    lines += fmt_sites(payload["piperazine_nitrogen_selectivity"]["mono_arylated"]["sites"])
    lines += ["", payload["piperazine_nitrogen_selectivity"]["mono_arylated"]["note"], ""]
    (EXTRA / "steric-analysis.md").write_text("\n".join(lines), encoding="utf-8")
    print("기록: %s, %s" % (EXTRA / "steric-analysis.json", EXTRA / "steric-analysis.md"))


if __name__ == "__main__":
    main()
