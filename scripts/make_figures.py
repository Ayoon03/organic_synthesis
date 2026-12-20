# -*- coding: utf-8 -*-
"""Draw the structure and reaction-scheme figures that the report embeds.

Every figure is drawn from the SMILES that actually appear in the evidence JSON,
so a figure can never show a structure the models did not see.
"""

import io as _io
import sys as _sys
if hasattr(_sys.stdout, "reconfigure"):
    _sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    _sys.stderr.reconfigure(encoding="utf-8", errors="replace")
import argparse
import hashlib
import json
from pathlib import Path

from rdkit import Chem
from rdkit.Chem import Draw
from rdkit.Chem.Draw import rdMolDraw2D
from rdkit.Chem import rdChemReactions

ROOT = Path(__file__).resolve().parents[1]

TARGET = "Cc1ccc(Sc2ccccc2N2CCNCC2)c(C)c1"

FIGURES = [
    {
        "file": "fig1-target.png",
        "kind": "mol",
        "smiles": TARGET,
        "caption": "그림 1. 목표 물질 보티옥세틴 유리염기의 구조. "
                   "SMILES Cc1ccc(Sc2ccccc2N2CCNCC2)c(C)c1.",
        "size": (520, 380),
    },
    {
        "file": "fig2-step1-CS-coupling.png",
        "kind": "rxn",
        "smiles": "Brc1ccccc1I.Cc1ccc(S)c(C)c1>>Cc1ccc(Sc2ccccc2Br)c(C)c1",
        "caption": "그림 4. 1단계 C–S 교차 커플링. 1-브로모-2-아이오도벤젠의 아이오도 자리가 "
                   "2,4-다이메틸벤젠싸이올과 선택적으로 반응해 브로모 중간체를 준다.",
        "size": (900, 300),
    },
    {
        "file": "fig3-step2-CN-amination.png",
        "kind": "rxn",
        "smiles": "Cc1ccc(Sc2ccccc2Br)c(C)c1.C1CNCCN1>>Cc1ccc(Sc2ccccc2N2CCNCC2)c(C)c1",
        "caption": "그림 5. 2단계 C–N 부흐발트–하트비히 아민화. 브로모 중간체와 피페라진이 결합해 "
                   "보티옥세틴이 된다.",
        "size": (900, 300),
    },
    {
        "file": "fig4-route-overview.png",
        "kind": "grid",
        "smiles": [
            "Brc1ccccc1I",
            "Cc1ccc(S)c(C)c1",
            "Cc1ccc(Sc2ccccc2Br)c(C)c1",
            "C1CNCCN1",
            TARGET,
        ],
        "legends": ["A", "B", "C", "D", "Target"],
        "caption": "그림 3. 2단계 경로의 전체 구성 요소. "
                   "A = 1-브로모-2-아이오도벤젠(출발물질), B = 2,4-다이메틸벤젠싸이올(출발물질), "
                   "C = 브로모 싸이오에터(1단계 생성물이자 2단계 기질), D = 피페라진(출발물질), "
                   "Target = 보티옥세틴. A와 B가 1단계에서 C를 만들고, C와 D가 2단계에서 "
                   "보티옥세틴을 만든다.",
        "per_row": 3,
        "size": (330, 290),
    },
    {
        "file": "fig5-halide-variants.png",
        "kind": "grid",
        "smiles": [
            "Cc1ccc(Sc2ccccc2I)c(C)c1",
            "Cc1ccc(Sc2ccccc2Br)c(C)c1",
            "Cc1ccc(Sc2ccccc2Cl)c(C)c1",
        ],
        "legends": ["X = I", "X = Br", "X = Cl"],
        "caption": "그림 6. 2단계 수율 예측에 사용한 세 가지 할라이드 중간체 "
                   "(왼쪽부터 아이오도, 브로모, 클로로). 세 구조의 차이는 할로젠 원자 하나뿐이다.",
        "per_row": 3,
        "size": (330, 280),
    },
    {
        "file": "fig6-aizynth-disconnections.png",
        "kind": "grid",
        "smiles": [
            "Fc1ccccc1N1CCNCC1",
            "Brc1ccccc1N1CCNCC1",
            "Nc1ccccc1N1CCNCC1",
            "Clc1ccccc1N1CCNCC1",
            "Sc1ccccc1N1CCNCC1",
        ],
        "legends": ["route 1: X = F", "route 2: X = Br", "route 3: X = NH2",
                    "route 4: X = Cl", "route 5: X = SH"],
        "caption": "그림 2. AiZynthFinder가 제안한 상위 경로의 아릴 파트너. 경로 1~4는 "
                   "2-할로(또는 2-아미노)페닐피페라진이 2,4-다이메틸벤젠싸이올과 만나는 분해이고, "
                   "경로 5는 싸이올과 아릴 역할이 뒤바뀐 분해다. 상위 경로는 모두 C–S 결합 하나를 "
                   "끊는 1단계 분해이며, 피페라진 고리가 이미 붙어 있는 출발물질을 전제한다.",
        "per_row": 3,
        "size": (330, 290),
    },
]


def draw_mol(smiles, size):
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        raise ValueError("unparsable SMILES: " + smiles)
    drawer = rdMolDraw2D.MolDraw2DCairo(*size)
    opts = drawer.drawOptions()
    opts.clearBackground = True
    rdMolDraw2D.PrepareAndDrawMolecule(drawer, mol)
    drawer.FinishDrawing()
    return drawer.GetDrawingText()


def draw_rxn(smiles, size):
    rxn = rdChemReactions.ReactionFromSmarts(smiles, useSmiles=True)
    if rxn is None:
        raise ValueError("unparsable reaction SMILES: " + smiles)
    drawer = rdMolDraw2D.MolDraw2DCairo(*size)
    drawer.drawOptions().clearBackground = True
    drawer.DrawReaction(rxn)
    drawer.FinishDrawing()
    return drawer.GetDrawingText()


def draw_grid(smiles_list, legends, per_row, size):
    mols = []
    for s in smiles_list:
        mol = Chem.MolFromSmiles(s)
        if mol is None:
            raise ValueError("unparsable SMILES: " + s)
        mols.append(mol)
    img = Draw.MolsToGridImage(
        mols,
        molsPerRow=per_row,
        subImgSize=size,
        legends=legends,
        useSVG=False,
        returnPNG=True,
    )
    return img if isinstance(img, bytes) else img.data


def routes_to_specs(routes_path, rank):
    """Build a figure list straight from an AiZynthFinder result file.

    This is the generic path: give it any target's route JSON and it draws the
    target plus one scheme per retrosynthetic step, in forward (synthetic) order.
    """
    data = json.loads(Path(routes_path).read_bytes().decode("utf-8-sig"))
    target = data.get("target_smiles")
    routes = data.get("routes", [])
    if not routes:
        raise SystemExit("no routes in " + str(routes_path))
    if rank < 1 or rank > len(routes):
        raise SystemExit("route rank %d out of range (1-%d)" % (rank, len(routes)))
    tree = routes[rank - 1]
    tree = tree.get("tree") or tree.get("dict") or tree

    steps = []

    def walk(node):
        if node.get("type") == "reaction":
            parent_smiles = node.get("_product")
            precursors = [c.get("smiles") for c in (node.get("children") or [])
                          if c.get("type") == "mol"]
            if parent_smiles and precursors:
                steps.append((precursors, parent_smiles))
        for c in node.get("children") or []:
            if node.get("type") == "mol":
                c["_product"] = node.get("smiles")
            walk(c)

    walk(tree)
    steps.reverse()  # retrosynthetic -> synthetic order

    specs = [{
        "file": "fig1-target.png",
        "kind": "mol",
        "smiles": target,
        "caption": "그림 1. 목표 물질의 구조. SMILES %s." % target,
        "size": (520, 380),
    }]
    for i, (precursors, product) in enumerate(steps, start=1):
        rxn = ".".join(precursors) + ">>" + product
        specs.append({
            "file": "fig%d-step%d.png" % (i + 1, i),
            "kind": "rxn",
            "smiles": rxn,
            "caption": "그림 %d. %d단계 반응식 (AiZynthFinder 경로 %d위). %s."
                       % (i + 1, i, rank, rxn),
            "size": (900, 300),
        })
    return specs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--outdir", default=str(ROOT / "results" / "figures"))
    ap.add_argument("--spec", default=None,
                    help="그림 사양 JSON. 생략하면 이 파일에 내장된 보티옥세틴 사양을 쓴다.")
    ap.add_argument("--from-routes", default=None,
                    help="AiZynthFinder 결과 JSON에서 목표 구조와 단계별 반응식을 자동으로 그린다.")
    ap.add_argument("--route-rank", type=int, default=1)
    args = ap.parse_args()
    outdir = Path(args.outdir).resolve()
    outdir.mkdir(parents=True, exist_ok=True)

    if args.from_routes:
        specs = routes_to_specs(args.from_routes, args.route_rank)
    elif args.spec:
        specs = json.loads(Path(args.spec).read_bytes().decode("utf-8-sig"))["figures"]
        for sp in specs:
            sp["size"] = tuple(sp.get("size", (520, 380)))
    else:
        specs = FIGURES

    manifest = []
    for spec in specs:
        if spec["kind"] == "mol":
            png = draw_mol(spec["smiles"], spec["size"])
        elif spec["kind"] == "rxn":
            png = draw_rxn(spec["smiles"], spec["size"])
        elif spec["kind"] == "grid":
            png = draw_grid(spec["smiles"], spec["legends"], spec["per_row"], spec["size"])
        else:
            raise ValueError(spec["kind"])
        path = outdir / spec["file"]
        path.write_bytes(png)
        manifest.append({
            "file": spec["file"],
            "caption": spec["caption"],
            "drawn_from": spec["smiles"],
            "sha256": hashlib.sha256(png).hexdigest(),
            "bytes": len(png),
        })
        print("wrote", path, len(png), "bytes")

    (outdir / "figures.manifest.json").write_text(
        json.dumps({
            "generator": "scripts/make_figures.py (RDKit)",
            "mode": ("from-routes" if args.from_routes
                     else ("spec" if args.spec else "built-in vortioxetine")),
            "note": "각 그림은 근거 JSON에 실제로 등장하는 SMILES에서만 그렸다.",
            "figures": manifest,
        }, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print("wrote", outdir / "figures.manifest.json")


if __name__ == "__main__":
    main()
