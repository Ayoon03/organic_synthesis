# -*- coding: utf-8 -*-
"""Condense the AiZynthFinder route trees into a digest small enough to send.

The raw search output (results/vortioxetine-routes-deep.json) is ~84 kB of nested
trees, most of it repeated depiction metadata.  This writes a digest that keeps
exactly the facts a report may cite — search statistics, and for each route its
depth, its leaf precursors, their stock availability and the reaction templates
used — and drops nothing else that a claim could rest on.  The raw files stay on
disk and stay the authority.
"""

import io as _io
import sys as _sys
if hasattr(_sys.stdout, "reconfigure"):
    _sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    _sys.stderr.reconfigure(encoding="utf-8", errors="replace")
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def walk(node, depth=0, acc=None):
    if acc is None:
        acc = {"reactions": [], "leaves": [], "max_depth": 0}
    acc["max_depth"] = max(acc["max_depth"], depth)
    kind = node.get("type")
    children = node.get("children") or []
    if kind == "reaction":
        acc["reactions"].append({
            "depth": depth,
            "template": node.get("smiles"),
            "metadata": {k: v for k, v in (node.get("metadata") or {}).items()
                         if k in ("template_code", "classification", "policy_probability",
                                  "library_occurence", "template_hash")},
        })
    elif kind == "mol":
        if not children:
            acc["leaves"].append({
                "smiles": node.get("smiles"),
                "in_stock": (node.get("in_stock")
                             if node.get("in_stock") is not None
                             else (node.get("metadata") or {}).get("in_stock")),
            })
    for c in children:
        walk(c, depth + 1, acc)
    return acc


def digest_file(path, keep):
    data = json.loads(Path(path).read_bytes().decode("utf-8-sig"))
    routes = []
    for i, r in enumerate(data.get("routes", [])[:keep]):
        tree = r.get("tree") or r.get("dict") or r
        acc = walk(tree)
        n_steps = len(acc["reactions"])
        routes.append({
            "rank": i + 1,
            "n_steps": n_steps,
            "tree_depth": acc["max_depth"],
            "scores": {k: v for k, v in r.items()
                       if k in ("score", "scores", "all_score", "state score")},
            "reaction_templates": acc["reactions"],
            "leaf_precursors": acc["leaves"],
        })
    return {
        "model": data.get("model"),
        "repository": data.get("repository"),
        "target_smiles": data.get("target_smiles"),
        "statistics": data.get("statistics"),
        "routes_in_raw_file": len(data.get("routes", [])),
        "routes_kept_in_digest": len(routes),
        "routes": routes,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--keep", type=int, default=10)
    ap.add_argument("--out", default=str(ROOT / "results" / "vortioxetine-routes-digest.json"))
    args = ap.parse_args()

    out = {
        "note": "AiZynthFinder 원시 탐색 결과의 요약본이다. 원시 파일이 근거의 원본이며, "
                "이 파일은 전송 크기를 줄이기 위한 축약이다.",
        "derived_from": {
            "shallow": "results/vortioxetine-routes.json",
            "deep": "results/vortioxetine-routes-deep.json",
        },
        "generator": "scripts/make_route_digest.py",
        "shallow_search": digest_file(ROOT / "results" / "vortioxetine-routes.json", args.keep),
        "deep_search": digest_file(ROOT / "results" / "vortioxetine-routes-deep.json", args.keep),
    }
    p = Path(args.out).resolve()
    p.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print("wrote", p, p.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
