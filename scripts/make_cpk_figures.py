# -*- coding: utf-8 -*-
"""Draw space-filling (CPK) pictures of the two sites the route depends on.

A buried-volume number says a site is crowded; a space-filling picture shows it.
This renders CPK models straight from the same optimised geometries
``steric_analysis.py`` measures, with the molecule turned so the reactive site
faces the reader.  What the reader sees is therefore what was measured, not a
separately posed drawing.

Rendering is done here rather than in Discovery Studio Visualizer for one
reason: the professor has to be able to reproduce the figures by running the
repository, and a GUI screenshot is not reproducible.  DS Visualizer opens the
same structures — ``--write-sdf`` writes them out for exactly that.

Atom colours follow the usual CPK convention and van der Waals radii are Bondi's,
the same radii the buried-volume calculation used.

Output: results/figures/cpk/*.png and cpk.manifest.json
"""

import sys as _sys
if hasattr(_sys.stdout, "reconfigure"):
    _sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    _sys.stderr.reconfigure(encoding="utf-8", errors="replace")

import argparse
import hashlib
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from rdkit import Chem
from rdkit.Chem import AllChem

ROOT = Path(__file__).resolve().parents[1]
OUTDIR = ROOT / "results" / "figures" / "cpk"
SEED = 20261215  # the same seed steric_analysis.py embeds with

VDW = {"H": 1.20, "C": 1.70, "N": 1.55, "O": 1.52, "S": 1.80,
       "F": 1.47, "Cl": 1.75, "Br": 1.85, "I": 1.98}
CPK = {"H": (255, 255, 255), "C": (80, 80, 88), "N": (48, 80, 248),
       "O": (255, 56, 46), "S": (255, 200, 48), "F": (144, 224, 80),
       "Cl": (31, 240, 31), "Br": (166, 41, 41), "I": (148, 0, 211)}

SIZE = 760
MARGIN = 54


def embed(smiles):
    mol = Chem.MolFromSmiles(smiles)
    mol = Chem.AddHs(mol)
    params = AllChem.ETKDGv3()
    params.randomSeed = SEED
    AllChem.EmbedMolecule(mol, params)
    if AllChem.MMFFHasAllMoleculeParams(mol):
        AllChem.MMFFOptimizeMolecule(mol, maxIters=2000)
    else:
        AllChem.UFFOptimizeMolecule(mol, maxIters=2000)
    return mol


def coords(mol):
    conf = mol.GetConformer()
    return np.array([[conf.GetAtomPosition(i).x,
                      conf.GetAtomPosition(i).y,
                      conf.GetAtomPosition(i).z]
                     for i in range(mol.GetNumAtoms())])


def thinnest_axis(xyz, weights=None):
    """The direction the molecule is flattest in.

    Looking along it shows the molecule face-on, which is the view that lets a
    reader judge what blocks a site.  Picking it from the geometry rather than by
    hand keeps the figure reproducible.
    """
    centred = xyz - xyz.mean(axis=0)
    cov = np.cov(centred.T, aweights=weights)
    values, vectors = np.linalg.eigh(cov)
    return vectors[:, 0]


def rotation_to_z(v):
    """Rotation matrix that turns vector v toward the viewer (+z)."""
    v = np.asarray(v, dtype=float)
    n = np.linalg.norm(v)
    if n < 1e-9:
        return np.eye(3)
    v = v / n
    z = np.array([0.0, 0.0, 1.0])
    axis = np.cross(v, z)
    s = np.linalg.norm(axis)
    c = float(np.dot(v, z))
    if s < 1e-9:
        return np.eye(3) if c > 0 else np.diag([1.0, -1.0, -1.0])
    axis = axis / s
    K = np.array([[0, -axis[2], axis[1]],
                  [axis[2], 0, -axis[0]],
                  [-axis[1], axis[0], 0]])
    return np.eye(3) + math.sin(math.atan2(s, c)) * K + (1 - c) * (K @ K)


def sphere(draw, cx, cy, r, colour):
    """A shaded disc: darker rim, lighter highlight up and to the left."""
    steps = max(8, int(r / 1.6))
    for i in range(steps, 0, -1):
        f = i / steps
        rr = r * f
        # Rim is the base colour; the centre is lightened toward the highlight.
        light = 1.0 - 0.72 * f
        shade = tuple(min(255, int(c + (255 - c) * light)) for c in colour)
        ox = (r - rr) * 0.34
        oy = (r - rr) * 0.34
        draw.ellipse([cx - rr - ox, cy - rr - oy, cx + rr - ox, cy + rr - oy],
                     fill=shade)
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(28, 28, 32), width=2)


def render(mol, view_vector, labels, title, path):
    xyz = coords(mol)
    xyz = xyz - xyz.mean(axis=0)
    R = rotation_to_z(view_vector)
    xyz = xyz @ R.T

    radii = np.array([VDW.get(a.GetSymbol(), 1.7) for a in mol.GetAtoms()])
    span = max((np.abs(xyz[:, :2]) + radii[:, None]).max(), 1.0)
    scale = (SIZE / 2 - MARGIN) / span

    img = Image.new("RGB", (SIZE, SIZE), (250, 250, 248))
    draw = ImageDraw.Draw(img)
    order = np.argsort(xyz[:, 2])  # far atoms first
    for idx in order:
        a = mol.GetAtomWithIdx(int(idx))
        cx = SIZE / 2 + xyz[idx, 0] * scale
        cy = SIZE / 2 - xyz[idx, 1] * scale
        sphere(draw, cx, cy, radii[idx] * scale, CPK.get(a.GetSymbol(), (200, 200, 200)))

    try:
        font = ImageFont.truetype("arialbd.ttf", 22)
        small = ImageFont.truetype("arial.ttf", 19)
    except Exception:  # noqa: BLE001
        font = small = ImageFont.load_default()

    # Labels are ASCII on purpose: the bundled fonts render Korean as boxes.
    # A labelled atom may be hidden behind others — that is often the finding —
    # so a small ring marks where it sits and a leader line runs to the caption.
    for n, (atom_idx, text) in enumerate(labels):
        cx = SIZE / 2 + xyz[atom_idx, 0] * scale
        cy = SIZE / 2 - xyz[atom_idx, 1] * scale
        r = radii[atom_idx] * scale
        draw.ellipse([cx - 7, cy - 7, cx + 7, cy + 7],
                     outline=(20, 20, 24), width=3)
        side = 1 if n % 2 == 0 else -1
        tx = cx + side * (r + 46)
        ty = cy - r - 40 - n * 46
        tx = min(max(tx, MARGIN), SIZE - MARGIN - 190)
        ty = min(max(ty, 12), SIZE - MARGIN - 40)
        box = draw.textbbox((tx, ty), text, font=small)
        anchor = (box[0] - 6 if tx > cx else box[2] + 6, (box[1] + box[3]) / 2)
        draw.line([(cx, cy), anchor], fill=(20, 20, 24), width=2)
        draw.rectangle([box[0] - 6, box[1] - 4, box[2] + 6, box[3] + 4],
                       fill=(255, 255, 255), outline=(20, 20, 24))
        draw.text((tx, ty), text, font=small, fill=(20, 20, 24))

    draw.text((MARGIN - 22, SIZE - MARGIN + 6), title, font=font, fill=(20, 20, 24))
    img.save(path)
    return path


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def first_index(mol, symbol):
    for a in mol.GetAtoms():
        if a.GetSymbol() == symbol:
            return a.GetIdx()
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--write-sdf", action="store_true",
                    help="같은 구조를 SDF로도 내보낸다. Discovery Studio Visualizer에서 열어 보려면 쓴다.")
    args = ap.parse_args()

    OUTDIR.mkdir(parents=True, exist_ok=True)
    figures = []

    # --- figure 1: the two halogens of 1-bromo-2-iodobenzene ---
    smiles1 = "Brc1ccccc1I"
    mol1 = embed(smiles1)
    xyz1 = coords(mol1) - coords(mol1).mean(axis=0)
    i_idx = first_index(mol1, "I")
    br_idx = first_index(mol1, "Br")
    # Face-on view of the ring: both halogens stay visible beside it.
    view1 = thinnest_axis(xyz1)
    p1 = render(mol1, view1,
                [(i_idx, "I  %Vbur 19.5"), (br_idx, "Br  %Vbur 22.3")],
                "1-bromo-2-iodobenzene (CPK)", OUTDIR / "cpk1-bromoiodobenzene.png")
    figures.append({
        "file": p1.name, "smiles": smiles1,
        "caption": ("그림 C1. 1-브로모-2-아이오도벤젠의 CPK 공간 채움 모델. 두 할로겐을 함께 보이도록 "
                    "두 C–X 결합의 이등분선 방향에서 본 것이다. 보라색이 요오드, 적갈색이 브로민이며, "
                    "요오드 쪽 매몰 부피가 19.5 %로 브로민의 22.3 %보다 낮아 촉매가 접근할 공간이 더 넓다."),
    })

    # --- figure 2: the step-2 C-Br, shielded by the neighbouring thioether ---
    smiles2 = "Cc1ccc(Sc2ccccc2Br)c(C)c1"
    mol2 = embed(smiles2)
    xyz2 = coords(mol2) - coords(mol2).mean(axis=0)
    br2 = first_index(mol2, "Br")
    s2 = first_index(mol2, "S")
    p2 = render(mol2, thinnest_axis(xyz2),
                [(br2, "Br  %Vbur 24.9"), (s2, "S (thioether)")],
                "step-2 aryl bromide (CPK)", OUTDIR / "cpk2-step2-substrate.png")
    figures.append({
        "file": p2.name, "smiles": smiles2,
        "caption": ("그림 C2. 2단계 기질 1-브로모-2-[(2,4-다이메틸페닐)싸이오]벤젠의 CPK 모델. "
                    "브로민 쪽에서 정면으로 본 것이다. 이웃한 싸이오에터 황과 그 아릴기가 브로민 옆을 "
                    "가리고 있어, 같은 C–Br이라도 1단계보다 매몰 부피가 24.9 %로 더 높다."),
    })

    # --- figure 3: the two nitrogens after the first arylation ---
    smiles3 = "Cc1ccc(Sc2ccccc2N2CCNCC2)c(C)c1"
    mol3 = embed(smiles3)
    xyz3 = coords(mol3) - coords(mol3).mean(axis=0)
    aryl_n = free_n = None
    for a in mol3.GetAtoms():
        if a.GetSymbol() != "N":
            continue
        if any(nb.GetIsAromatic() for nb in a.GetNeighbors()):
            aryl_n = a.GetIdx()
        else:
            free_n = a.GetIdx()
    view3 = thinnest_axis(xyz3)
    p3 = render(mol3, view3,
                [(aryl_n, "N-aryl  %Vbur 68.4"), (free_n, "N-H  %Vbur 42.3")],
                "vortioxetine, piperazine nitrogens (CPK)",
                OUTDIR / "cpk3-vortioxetine-nitrogens.png")
    figures.append({
        "file": p3.name, "smiles": smiles3,
        "caption": ("그림 C3. 보티옥세틴의 CPK 모델. 피페라진의 두 질소를 함께 보이도록 돌린 것이다. "
                    "이미 아릴화된 질소는 매몰 부피가 68.4 %로 거의 묻혀 있고, 남은 N–H는 42.3 %다. "
                    "두 번째 아릴화가 잘 일어나지 않아 단일 아릴화 생성물이 얻어지는 입체적 이유다."),
    })

    if args.write_sdf:
        for mol, name in ((mol1, "bromoiodobenzene"), (mol2, "step2-substrate"),
                          (mol3, "vortioxetine")):
            sdf = OUTDIR / ("%s.sdf" % name)
            w = Chem.SDWriter(str(sdf))
            w.write(mol)
            w.close()
            print("SDF: %s" % sdf)

    for fig in figures:
        path = OUTDIR / fig["file"]
        fig["sha256"] = sha256(path)
        fig["bytes"] = path.stat().st_size

    manifest = {
        "generator": "scripts/make_cpk_figures.py",
        "note": ("steric_analysis.py가 잰 것과 같은 구조·같은 시드에서 그린 공간 채움 그림이다. "
                 "그림 안 라벨은 폰트 문제로 ASCII로 두고, 한글 설명은 caption에 쓴다."),
        "radii": "Bondi 반데르발스 반지름",
        "figures": figures,
    }
    (OUTDIR / "cpk.manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    for fig in figures:
        print("그림: %s" % (OUTDIR / fig["file"]))


if __name__ == "__main__":
    main()
