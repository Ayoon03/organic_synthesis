# -*- coding: utf-8 -*-
"""Generate the report one chapter at a time with Solar Pro 4.

Replaces the single call that produced the whole report.  That call sent 43 KB
of instructions and 59 KB of evidence and asked for nine chapters; what came
back on 2026-12-17 had ten chapters in a different order, none of the required
numbers, and no figures.  Instructions at the far end of a long prompt are the
first thing a model stops honouring.

Here each chapter is its own request: the rules, that chapter's instruction, and
only the evidence that chapter cites.  A chapter that comes back wrong is
regenerated on its own, for the price of one chapter instead of the report.

Chapters are independent by design.  None of them is given the text of another,
so a mistake in chapter 3 cannot propagate, and the run can resume after a
failure without redoing what succeeded.  Order and the table of contents come
from outline.json at assembly time, not from the model.

Writes: <outdir>/ch<N>-<slug>.md per chapter, plus chapters.provenance.json.
"""

import sys as _sys
if hasattr(_sys.stdout, "reconfigure"):
    _sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    _sys.stderr.reconfigure(encoding="utf-8", errors="replace")

import argparse
import hashlib
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path

sys_path_root = Path(__file__).resolve().parent
if str(sys_path_root) not in _sys.path:
    _sys.path.insert(0, str(sys_path_root))

import chapter_prompt

ROOT = Path(__file__).resolve().parents[1]
BUNDLE = ROOT / "results" / "report" / "evidence-bundle.json"
ENDPOINT = "https://api.upstage.ai/v1/chat/completions"
MODEL = "solar-pro4-260806"


def call(prompt, key, effort, max_tokens):
    import requests
    payload = {
        "model": MODEL,
        "temperature": 0.1,
        "max_tokens": max_tokens,
        "reasoning_effort": effort,
        "messages": [{"role": "user", "content": prompt}],
    }
    r = requests.post(ENDPOINT,
                      headers={"Authorization": "Bearer " + key,
                               "Content-Type": "application/json"},
                      json=payload, timeout=(30, 600))
    r.raise_for_status()
    response = r.json()
    model = response.get("model", "")
    if not (model == "solar-pro4" or model.startswith("solar-pro4-")):
        raise RuntimeError("Solar Pro 4가 아닌 모델이 응답했다: " + model)
    choice = response["choices"][0]
    reason = choice.get("finish_reason")
    if reason == "length":
        raise RuntimeError(
            "토큰 예산에서 잘렸다 (finish_reason=length). 추론 토큰이 max_tokens에 포함되므로 "
            "--max-tokens를 올리거나 --reasoning-effort를 낮춘다. 현재 %d." % max_tokens)
    if reason != "stop":
        raise RuntimeError("정상 종료가 아니다: %s" % reason)
    content = choice["message"].get("content")
    if not content or not content.strip():
        raise RuntimeError("응답에 본문이 없다")
    return content, response


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--outdir", required=True, help="장별 Markdown을 쓸 폴더")
    ap.add_argument("--bundle", type=Path, default=BUNDLE)
    ap.add_argument("--only", type=int, nargs="*",
                    help="이 장 번호만 생성한다. 한 장이 마음에 들지 않을 때 그 장만 다시 돌린다.")
    ap.add_argument("--prepare-only", action="store_true",
                    help="API를 부르지 않고 보낼 프롬프트만 파일로 쓴다.")
    ap.add_argument("--overwrite", action="store_true",
                    help="이미 있는 장 파일을 덮어쓴다. 기본은 건너뛴다.")
    ap.add_argument("--reasoning-effort", default="max",
                    choices=["none", "minimal", "low", "medium", "high", "xhigh", "max"])
    ap.add_argument("--max-tokens", type=int, default=32768,
                    help="장 하나의 출력 예산. 보고서 전체가 아니라 한 장이므로 65536까지 갈 필요가 없다.")
    args = ap.parse_args()

    if not args.bundle.exists():
        raise SystemExit("근거 묶음이 없다: %s\n먼저 python scripts/make_evidence_bundle.py 를 실행한다."
                         % args.bundle)
    bundle = json.loads(args.bundle.read_text(encoding="utf-8"))
    outline = chapter_prompt.load_outline()
    outdir = Path(args.outdir).resolve()
    outdir.mkdir(parents=True, exist_ok=True)

    key = os.environ.get("UPSTAGE_API_KEY")
    prepare_only = args.prepare_only or not key
    if prepare_only and not args.prepare_only:
        print("UPSTAGE_API_KEY가 없다. 프롬프트만 준비한다.\n")

    wanted = set(args.only or [c["id"] for c in outline["chapters"]])
    records = []
    for chapter in outline["chapters"]:
        if chapter["id"] not in wanted:
            continue
        name = "ch%d-%s" % (chapter["id"], chapter["slug"])
        target = outdir / (name + ".md")
        prompt = chapter_prompt.build(chapter, bundle, outline)

        if prepare_only:
            (outdir / (name + ".prompt.md")).write_text(prompt, encoding="utf-8")
            print("  %-28s 프롬프트 %d자" % (name, len(prompt)))
            continue

        if target.exists() and not args.overwrite:
            print("  %-28s 이미 있음, 건너뜀" % name)
            continue

        print("  %-28s 생성 중 (프롬프트 %d자) ..." % (name, len(prompt)), flush=True)
        started = time.time()
        content, response = call(prompt, key, args.reasoning_effort, args.max_tokens)
        target.write_text(content, encoding="utf-8")
        records.append({
            "chapter": chapter["id"],
            "heading": chapter["heading"],
            "file": target.name,
            "author_model": response.get("model"),
            "response_id": response.get("id"),
            "usage": response.get("usage"),
            "prompt_sha256": hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
            "seconds": round(time.time() - started, 1),
            "chars": len(content),
        })
        print("     %d자, %.0f초" % (len(content), time.time() - started))

    if prepare_only:
        print("\n프롬프트만 준비했다. 키를 설정한 뒤 다시 실행한다.")
        print("콘솔에서 직접 돌리려면 results/report/console/ 아래 파일을 쓴다.")
        return 0

    if records:
        prov = outdir / "chapters.provenance.json"
        existing = []
        if prov.exists():
            existing = json.loads(prov.read_text(encoding="utf-8")).get("chapters", [])
        by_id = {c["chapter"]: c for c in existing}
        for rec in records:
            by_id[rec["chapter"]] = rec
        prov.write_text(json.dumps({
            "generated_at_utc": datetime.now(timezone.utc).isoformat(),
            "requested_model": MODEL,
            "reasoning_effort": args.reasoning_effort,
            "max_tokens": args.max_tokens,
            "temperature": 0.1,
            "outline_version": outline.get("version"),
            "evidence_bundle_sha256": hashlib.sha256(
                args.bundle.read_bytes()).hexdigest(),
            "chapters": [by_id[k] for k in sorted(by_id)],
        }, ensure_ascii=False, indent=1), encoding="utf-8")
        print("\n생성 기록: %s" % prov)
    return 0


if __name__ == "__main__":
    _sys.exit(main())
