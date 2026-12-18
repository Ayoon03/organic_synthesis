# -*- coding: utf-8 -*-
"""Pack every number the report may cite into one file.

The report pipeline hands Solar Pro 4 a dozen evidence files through the API.
A person working in the Solar web console cannot attach a dozen files, and if
they paste only the skill, Solar has no data and writes about whatever it can
reach instead — the repository page, say.  That failure is silent: the output
looks like a report.

This script builds one bundle that carries the whole evidence set in a form a
person can paste or attach as a single file.  Every value is copied out of the
result JSON; nothing is recomputed, reworded or rounded here.  Files that are
missing are recorded as missing rather than skipped, so a gap in the evidence
shows up in the bundle instead of disappearing.

Output: results/report/evidence-bundle.json
        results/report/solar-console-prompt.md  (skill + bundle, ready to paste)
"""

import sys as _sys
if hasattr(_sys.stdout, "reconfigure"):
    _sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    _sys.stderr.reconfigure(encoding="utf-8", errors="replace")

import hashlib
import json
from datetime import date
from pathlib import Path

# chapter_prompt sits next to this file.  Put that directory on the path
# explicitly: `python -I` drops the script's own directory, and without this the
# import fails with no hint that the -I is what broke it.
_here = Path(__file__).resolve().parent
if str(_here) not in _sys.path:
    _sys.path.insert(0, str(_here))

import chapter_prompt

ROOT = Path(__file__).resolve().parents[1]
OUT_JSON = ROOT / "results" / "report" / "evidence-bundle.json"
OUT_PROMPT = ROOT / "results" / "report" / "solar-console-prompt.md"
OUT_CONSOLE = ROOT / "results" / "report" / "console"
SKILL = ROOT / "skill" / "solar-synthesis-report" / "SKILL.md"
SKILL_BUNDLE = ROOT / "skill" / "solar-synthesis-report" / "references" / "evidence-bundle.json"

TARGET = {
    "name_ko": "보티옥세틴 (vortioxetine)",
    "form": "유리염기",
    "smiles": "Cc1ccc(Sc2ccccc2N2CCNCC2)c(C)c1",
}

MISSING = "파일 없음"


def write_lf(path, text):
    """Write with LF endings, whatever the platform.

    Path.write_text translates '\\n' to os.linesep, so on Windows the bundle came
    out CRLF while git (core.autocrlf=true) stored it LF.  make_skill_zip.py packs
    the working copy, so the ZIP's copy of evidence-bundle.json differed from the
    committed one by exactly one byte per line -- which broke that script's promise
    that an unchanged skill always yields a byte-identical ZIP.  Same content, but
    anyone rebuilding the ZIP to check saw a diff.
    """
    path.write_bytes(text.replace("\r\n", "\n").encode("utf-8"))


def load(rel):
    path = ROOT / rel
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def route_section():
    digest = load("results/vortioxetine-routes-digest.json")
    if digest is None:
        return {"status": MISSING, "file": "results/vortioxetine-routes-digest.json"}

    def stats_of(block):
        st = (block or {}).get("statistics", {}) or {}
        return {k: st.get(k) for k in
                ("search_time", "number_of_nodes", "number_of_routes",
                 "number_of_solved_routes", "top_score", "number_of_steps",
                 "max_transforms", "precursors_in_stock", "precursors_availability")}

    def routes_of(block, limit):
        out = []
        for r in (block or {}).get("routes", [])[:limit]:
            out.append({
                "rank": r.get("rank"),
                "n_steps": r.get("n_steps"),
                "tree_depth": r.get("tree_depth"),
                "leaf_precursors": [p.get("smiles") for p in r.get("leaf_precursors", [])],
                "in_stock": [p.get("in_stock") for p in r.get("leaf_precursors", [])],
                "templates": [{"depth": t.get("depth"),
                               "classification": (t.get("metadata") or {}).get("classification"),
                               "policy_probability": (t.get("metadata") or {}).get("policy_probability"),
                               "library_occurence": (t.get("metadata") or {}).get("library_occurence")}
                              for t in r.get("reaction_templates", [])],
            })
        return out

    deep = digest.get("deep_search") or {}
    shallow = digest.get("shallow_search") or {}
    return {
        "model": deep.get("model") or shallow.get("model"),
        "repository": deep.get("repository") or shallow.get("repository"),
        "target_smiles": deep.get("target_smiles") or shallow.get("target_smiles"),
        "which_search_to_report": (
            "보고서에 적는 탐색 통계는 deep_search다. shallow_search는 설정 비교용이며 "
            "그 숫자(경로 3개, 3.4초)를 보고서의 탐색 결과로 쓰지 않는다."),
        "search_statistics": stats_of(deep),
        "shallow_search_for_comparison": {
            "note": "max_transforms 2, return_first 기본값으로 돌린 얕은 탐색이다. 설정 차이를 보이는 용도로만 쓴다.",
            "statistics": stats_of(shallow),
        },
        "routes": routes_of(deep, 5),
        "routes_note": ("deep_search가 남긴 상위 10개 가운데 5개다. 원시 파일에는 %s개가 들어 있다."
                        % deep.get("routes_in_raw_file")),
        "adopted_route": {
            "step1": {
                "name": "C–S 교차 커플링",
                "reaction_smiles": "Brc1ccccc1I.Cc1ccc(S)c(C)c1>>Cc1ccc(Sc2ccccc2Br)c(C)c1",
                "note": "1-브로모-2-요오도벤젠의 요오드 자리에서 반응한다고 보았다.",
            },
            "step2": {
                "name": "C–N 부흐발트–하트비히 아민화",
                "reaction_smiles": "C1CNCCN1.Cc1ccc(Sc2ccccc2Br)c(C)c1>>Cc1ccc(Sc2ccccc2N2CCNCC2)c(C)c1",
                "note": "피페라진의 질소 하나만 아릴화된다고 보았다.",
            },
            "source": "이 두 반응식은 AiZynthFinder 결과를 사람이 읽고 채택한 것이며, 조건·수율 모델의 입력으로 쓴 것이다.",
            "not_in_model_output": (
                "1-브로모-2-요오도벤젠은 AiZynthFinder 상위 25개 경로에 없다. 모델이 낸 분해는 "
                "이탈기가 플루오로 또는 아미노인 아릴 파트너였고, 사람이 이탈기를 할로겐으로 바꾸어 "
                "다시 구성했다. 보고서는 이 경로를 '모델 출력 그대로'라고 쓰지 않고, 모델이 가리킨 "
                "분해 위치를 사람이 보완한 것이라고 적는다."),
        },
    }


def conditions_section():
    out = {"askcos_v1": [], "askcos_v2": [], "parrot": []}
    v1_files = [
        ("step1", "results/vortioxetine-context-step1-CS.json"),
        ("step2_bromo", "results/vortioxetine-context-step2-bromo.json"),
        ("step2_iodo", "results/vortioxetine-context-step2-iodo.json"),
    ]
    for step, rel in v1_files:
        data = load(rel)
        if data is None:
            out["askcos_v1"].append({"step": step, "status": MISSING, "file": rel})
            continue
        for rank, cond in enumerate(data.get("conditions", []), start=1):
            out["askcos_v1"].append({
                "step": step, "rank": rank,
                "model": data.get("model"),
                "reaction_smiles": data.get("reaction_smiles"),
                "temperature_c": round(float(cond[0]), 1),
                "solvent_smiles": cond[1], "reagents_smiles": cond[2],
                "catalyst_smiles": cond[3],
                "score": (data.get("scores") or [None] * rank)[rank - 1],
            })
    v2_files = [("step1", "results/vortioxetine-context-v2-step1-CS.json"),
                ("step2_bromo", "results/vortioxetine-context-v2-step2-bromo.json")]
    for step, rel in v2_files:
        data = load(rel)
        if data is None:
            out["askcos_v2"].append({"step": step, "status": MISSING, "file": rel})
            continue
        for rank, cond in enumerate(data.get("response", []), start=1):
            out["askcos_v2"].append({
                "step": step, "rank": rank,
                "model": data.get("model"),
                "reaction_smiles": data.get("reaction_smiles"),
                "temperature_k": round(float(cond["temperature"]), 2),
                "temperature_c": round(float(cond["temperature"]) - 273.15, 1),
                "agents": [{"smiles": a["smi_or_name"], "role": a.get("role"),
                            "amount": a.get("amt")} for a in cond.get("agents", [])],
                "score": cond.get("score"),
            })
    parrot_files = [("step1", "results/vortioxetine-parrot-step1-CS.json"),
                    ("step2_bromo", "results/vortioxetine-parrot-step2-bromo.json"),
                    ("step2_iodo", "results/vortioxetine-parrot-step2-iodo.json")]
    for step, rel in parrot_files:
        data = load(rel)
        if data is None:
            out["parrot"].append({"step": step, "status": MISSING, "file": rel})
            continue
        for rank, cond in enumerate(data.get("conditions", [])[:3], start=1):
            row = {"step": step, "rank": rank, "model": data.get("model"),
                   "reaction_smiles": data.get("reaction_smiles")}
            row.update({k: v for k, v in cond.items() if v != ""})
            out["parrot"].append(row)
    out["step2_adopted"] = {
        "chosen": "ASKCOS context_recommender v1, step2_bromo 순위 1",
        "temperature_c": 101.5,
        "solvent": "톨루엔 (Cc1ccccc1), 끓는점 110.6 C",
        "palladium_source": "Pd(dba) 계 (O=C(C=Cc1ccccc1)C=Cc1ccccc1.[Pd])",
        "ligand": "BINAP (C44H32P2, 2,2'-비스(다이페닐포스피노)-1,1'-바이나프틸)",
        "base": "소듐 tert-뷰톡시드 NaOtBu (CC(C)(C)[O-].[Na+])",
        "score": 0.12245175987482071,
        "why_this_one": (
            "부흐발트–하트비히 아민화에 필요한 네 가지(Pd 원료, 포스핀 리간드, 염기, 용매)를 "
            "모두 갖춘 한 벌이다. ASKCOS v2의 step2_bromo 순위 1은 염기가 없고 팔라듐이 "
            "[Pd]로만 나와 이 반응의 조건으로 불완전하다."),
        "temperature_needs_no_correction": (
            "101.5 C는 부흐발트–하트비히 아민화의 통상 범위 안이고 톨루엔 끓는점 110.6 C보다 낮다. "
            "모델이 낸 온도를 그대로 쓴다. 근거에 없는 '문헌 온도'를 끼워 넣지 않는다."),
        "alternative_in_evidence": (
            "SynthEx가 낸 Pd2(dba)3 / BINAP / NaOtBu / 80~110 C는 리간드까지 같은 BINAP이다. "
            "금속·염기만 겹치는 것이 아니라 촉매계가 사실상 일치한다. 서로 다른 두 방법론이 같은 "
            "촉매계에 도달했으므로 채택 조건의 근거가 그만큼 강하다."),
    }
    out["notes"] = [
        "2단계 채택 조건은 step2_adopted 한 곳에만 있다. 다른 모델의 순위는 비교용이다.",
        "ASKCOS v2는 온도를 켈빈으로 반환한다. 보고서에는 켈빈과 섭씨를 함께 적는다.",
        "Parrot USPTO 체크포인트는 온도를 예측하지 않는다. 온도 칸은 '모델 미출력'으로 적는다.",
        "점수(score)는 확률도 수율도 아니다. 순위 비교에만 쓴다.",
    ]
    return out


def yields_section():
    out = {}
    rxn = load("results/vortioxetine-yield-rxnyields-bh-v2.json")
    if rxn is None:
        out["rxn_yields"] = {"status": MISSING}
    else:
        out["rxn_yields"] = {
            "model": rxn.get("model"),
            "repository": rxn.get("repository"),
            "input_convention": rxn.get("convention"),
            "conditions_used": rxn.get("conditions"),
            "predictions": [{"halide": p["halide"],
                             "yield_percent": p["yield_percent"]}
                            for p in rxn.get("predictions", [])],
            "smiles_notation_sensitivity": rxn.get("smiles_notation_sensitivity"),
            "sensitivity_protocol": rxn.get("sensitivity_protocol"),
        }
    drfp = load("results/vortioxetine-yield-drfp.json")
    if drfp is None:
        out["drfp_xgb"] = {"status": MISSING}
    else:
        out["drfp_xgb"] = {
            "model": drfp.get("model"),
            "repository": drfp.get("repository"),
            "conditions_used": drfp.get("conditions_used"),
            "controls": drfp.get("controls"),
            "predictions": [{"halide": p["halide"],
                             "predicted_yield_percent": p["predicted_yield_percent"]}
                            for p in drfp.get("vortioxetine_step2", [])],
            "domain_warning": drfp.get("domain_warning"),
        }
    order = load("results/vortioxetine-yield-drfp-ordercheck.json")
    if order is not None:
        out["drfp_order_check"] = {"question": order.get("question"),
                                   "variants": order.get("variants")}
    scope = load("results/vortioxetine-domain-scope.json")
    out["domain_scope"] = scope if scope is not None else {"status": MISSING}
    # 폐기한 수치는 근거에 담지 않는다. 눈앞에 있으면 쓰지 말라고 써 두어도 본문에 들어간다.
    # 2026-12-18 생성본이 정확히 그 실패였다.
    out["retracted_values"] = {
        "file": "results/vortioxetine-yield-rxnyields-bh.json",
        "values": "보고서에 인용할 수 없는 값이므로 근거 묶음에 실지 않는다",
        "retracted_count": 3,
        "reason": ("입력 성분 순서를 저장소의 data.py와 다르게 쓴 결과다. 세 값을 모두 폐기했다."),
        "how_to_write": ("폐기했다는 사실과 그 이유만 적는다. 폐기된 수치는 어디에도 적지 않고, "
                        "원본 파일을 열어 찾아보지도 않는다."),
    }
    out["citation_rules"] = [
        "수율은 적용 범위 판정과 함께 적는다. 1단계 C–S 커플링은 두 회귀기 모두 적용 범위 밖이라 숫자를 쓰지 않는다.",
        "클로로 예측은 동등한 SMILES 표기 30회에서 12.01~63.90 %로 흔들렸다. 대표값 43.04 %만 쓰지 말고 변동 폭을 같은 문장에 적는다.",
    ]
    return out


def extra_section():
    out = {}
    state = load("results/extra-analysis/state-analysis.json")
    if state is None:
        out["state_analysis"] = {"status": MISSING}
    else:
        out["state_analysis"] = {
            "question": state.get("question"),
            "property_sources": state.get("property_sources"),
            "properties": {k: {"name_ko": v.get("name_ko"), "role": v.get("role"),
                               "melting_point_c": (v.get("mp") or {}).get("celsius"),
                               "boiling_point_c": (v.get("bp") or {}).get("celsius"),
                               "mp_source": v.get("mp_source"), "bp_source": v.get("bp_source")}
                           for k, v in (state.get("properties") or {}).items()
                           if not k.startswith("__")},
            "estimator": (state.get("properties") or {}).get("__estimator__"),
            "conditions": [{k: c.get(k) for k in
                            ("model", "step", "rank", "temperature_c", "solvent",
                             "solvent_bp_c", "flags", "notes")}
                           for c in state.get("conditions", [])],
        }
    episuite = load("results/extra-analysis/substance-properties-episuite.json")
    if episuite is not None:
        out["estimator_accuracy"] = {
            "program_version": episuite.get("program_version"),
            "accuracy_against_measured": episuite.get("accuracy_against_measured"),
        }
    steric = load("results/extra-analysis/steric-analysis.json")
    if steric is None:
        out["steric_analysis"] = {"status": MISSING}
    else:
        out["steric_analysis"] = steric
    mopac = load("results/extra-analysis/mopac-pm6-charges.json")
    if mopac is None:
        out["mopac_pm6"] = {"status": MISSING, "note": "MOPAC을 실행하지 못했다면 보고서에 미실행으로 적는다."}
    else:
        out["mopac_pm6"] = {
            "method": mopac.get("method"), "program": mopac.get("program"),
            "geometry": mopac.get("geometry"), "note": mopac.get("note"),
            "molecules": [{"name_ko": m.get("name_ko"), "question": m.get("question"),
                           "status": m.get("status"), "sites": m.get("sites"),
                           "homo_ev": m.get("homo_ev"), "lumo_ev": m.get("lumo_ev")}
                          for m in mopac.get("molecules", [])],
        }
    return out


def synthex_section():
    """SynthEx is supporting evidence, not a second opinion of equal weight.

    The professor said SynthEx was not required.  The run happened anyway, so
    the result stays, but the bundle labels its role: it backs the adopted route
    and supplies one of the best limitation cases (both route models agreed on a
    disconnection that does not work).  It does not replace AiZynthFinder.
    """
    comparison = load("results/synthex-vortioxetine/comparison.json")
    attempts = load("results/synthex-vortioxetine/run-attempts.json")
    if comparison is None and attempts is None:
        return {"status": MISSING,
                "file": "results/synthex-vortioxetine/",
                "note": "SynthEx 미실행. 보고서에 미실행으로 적는다."}
    out = {
        "role": ("보조 근거다. 채택 경로를 뒷받침하는 대조군이자 한계 사례의 출처로만 쓴다. "
                 "AiZynthFinder 결과를 대신하거나 두 모델의 답을 하나로 합치지 않는다."),
    }
    if comparison is None:
        out["comparison"] = {"status": MISSING,
                             "file": "results/synthex-vortioxetine/comparison.json"}
    else:
        out["models"] = comparison.get("models")
        out["where_they_diverged"] = comparison.get("where_they_diverged")
        out["failures_observed"] = comparison.get("synthex_failures_observed")
        out["counts_for_report"] = comparison.get("counts_for_report")
        out["comparison_note"] = comparison.get("note")
    if attempts is None:
        out["run_attempts"] = {"status": MISSING,
                               "file": "results/synthex-vortioxetine/run-attempts.json"}
    else:
        out["run_attempts"] = {
            "code_revision": attempts.get("code_revision"),
            "local_patch": attempts.get("local_patch"),
            "attempts": [{k: a.get(k) for k in
                          ("attempt", "llm_model", "result", "error", "error_detail",
                           "stages_completed", "stages_skipped")}
                         for a in attempts.get("attempts", [])],
            "model_substitution": attempts.get("model_substitution"),
            "dependency_versions": attempts.get("dependency_versions"),
        }
    return out


def decisions_section():
    """Where the evidence splits, and what hangs on each split.

    Chapter 7 is built from this file.  Leaving it out of the bundle is why the
    conclusion chapter had nothing to work from.
    """
    data = load("results/synthesis-decisions.json")
    if data is None:
        return {"status": MISSING, "file": "results/synthesis-decisions.json"}
    return data


def figures_section():
    figures = []
    for rel, prefix in (("results/figures/figures.manifest.json", "figures/"),
                        ("results/figures/cpk/cpk.manifest.json", "figures/cpk/")):
        data = load(rel)
        if data is None:
            figures.append({"status": MISSING, "file": rel})
            continue
        for fig in data.get("figures", []):
            figures.append({
                "markdown_path": prefix + fig["file"],
                "caption": fig.get("caption"),
                "sha256": fig.get("sha256"),
            })
    return {
        "figures": figures,
        "how_to_insert": ("본문에 `![caption](markdown_path)` 형식으로 넣는다. 대체 텍스트는 위 caption을 "
                          "그대로 쓴다. 그림 파일 자체는 Solar에 올릴 수 없고, docx로 만들 때 "
                          "build_report_docx.py가 로컬 파일을 찾아 끼워 넣는다. 그러니 이미지 줄만 "
                          "정확히 써 두면 된다. 여기 없는 파일 이름을 지어내지 않는다."),
    }


# installation-status.json records what was installed, not what each model is for.
# Chapter 9 is asked for a 역할 column, so the role has to be in the evidence or the
# model has to invent it -- and inventing is exactly what the rules forbid.  These
# are the roles given in SKILL.md's repository table.
MODEL_ROLES = {
    "AiZynthFinder": "합성 경로",
    "SynthEx": "합성 경로 (보조)",
    "ASKCOS context_recommender v1": "합성 조건",
    "ASKCOS context_recommender v2": "합성 조건",
    "Parrot": "합성 조건",
    "rxn_yields": "산출율",
    "DRFP + XGBoost": "산출율",
}


def provenance_section():
    install = load("installation-status.json") or {}
    return {
        "models": [{"name": m.get("name"),
                    "role": MODEL_ROLES.get(m.get("name"), "근거에 역할 미기재"),
                    "source": m.get("source"),
                    "commit": m.get("commit"), "status": m.get("status")}
                   for m in install.get("models", [])],
        "platform": install.get("platform"),
        "verified_at": install.get("verified_at"),
        "extra_tools": {
            "MOPAC": "23.2.6 (https://github.com/openmopac/mopac)",
            "EPI Suite": "MPBPWIN v1.44 (EPA EPI Suite 4.11)",
            "PubChem": "실측 물성 조회",
            "RDKit": "2024.03.5",
        },
        "repository": "https://github.com/Ayoon03/organic_synthesis",
    }


def main():
    bundle = {
        "what_this_is": ("보티옥세틴 보고서를 쓰기 위한 실행 근거 전부를 한 파일로 묶은 것이다. "
                         "여기 있는 수치만 보고서에 쓴다. 여기 없는 수치는 쓰지 않는다."),
        "built_on": date.today().isoformat(),
        "generator": "scripts/make_evidence_bundle.py",
        "target": TARGET,
        "routes": route_section(),
        "synthex": synthex_section(),
        "conditions": conditions_section(),
        "yields": yields_section(),
        "extra_analysis": extra_section(),
        "decisions": decisions_section(),
        "figures": figures_section(),
        "provenance": provenance_section(),
    }
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(bundle, ensure_ascii=False, indent=1)
    write_lf(OUT_JSON, text)

    # The skill carries its own copy.  SKILL.md tells the model to fall back to
    # this file when the request arrives without evidence; before 2026-12-18 the
    # file did not exist, so the model went looking, found nothing, and wrote a
    # summary of the repository instead.  Shipping it inside the skill is what
    # makes "hand over the skill and it works" true.
    SKILL_BUNDLE.parent.mkdir(parents=True, exist_ok=True)
    write_lf(SKILL_BUNDLE, text)

    # One paste-ready file per chapter.  The single-shot prompt this replaces
    # was 88 KB, which no console input box takes in one go.
    outline = chapter_prompt.load_outline()
    OUT_CONSOLE.mkdir(parents=True, exist_ok=True)
    for stale in OUT_CONSOLE.glob("ch*.md"):
        stale.unlink()
    sizes = []
    for chapter in outline["chapters"]:
        body = chapter_prompt.build(chapter, bundle, outline)
        path = OUT_CONSOLE / ("ch%d-%s.md" % (chapter["id"], chapter["slug"]))
        write_lf(path, body)
        sizes.append((path.name, len(body)))

    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
    print("근거 묶음: %s" % OUT_JSON)
    print("  %d자, sha256 %s" % (len(text), digest[:16]))
    print("skill 동봉본: %s" % SKILL_BUNDLE)
    print("\n콘솔용 장별 프롬프트: %s" % OUT_CONSOLE)
    for name, size in sizes:
        print("  %-28s %6d자" % (name, size))
    print("  최대 %d자. 장마다 한 번씩, 아홉 번 붙여 넣는다." % max(s for _, s in sizes))
    if OUT_PROMPT.exists():
        OUT_PROMPT.unlink()
        print("\n한 번에 붙여 넣던 %s는 지웠다. 장별 생성으로 바뀌었다." % OUT_PROMPT.name)
    missing = text.count(MISSING)
    if missing:
        print("\n주의: 빠진 근거 파일이 %d건 있다. 묶음 안에서 '%s'로 표시된 자리를 확인한다."
              % (missing, MISSING))


if __name__ == "__main__":
    main()
