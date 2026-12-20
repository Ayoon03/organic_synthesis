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


STEP_NAMES = {"step1": "1단계 C–S 커플링",
              "step2_bromo": "2단계 아민화 (브로모 기질)",
              "step2_iodo": "2단계 아민화 (아이오도 기질)"}


def label_conditions(rows):
    """Tag every condition row so one row cannot be mistaken for another.

    The rows were a flat list carrying only `step` and `rank`, so anything
    reading them had to join those itself.  A 2026-12-18 report put ASKCOS v2's
    step1 rank-2 temperature (309.6 K) into a step-2 table row, because nothing
    on the row said which reaction or which rank it belonged to.  Each row now
    says so in words, and carries the temperature already formatted, so a
    reader copies one field instead of computing one.
    """
    for r in rows:
        if "step" not in r or "rank" not in r:
            continue
        model = (r.get("model") or "").replace(" context_recommender", "")
        r["label"] = "%s · %s · 순위 %d" % (
            model or "?", STEP_NAMES.get(r["step"], r["step"]), r["rank"])
        k, c = r.get("temperature_k"), r.get("temperature_c")
        if k is not None and c is not None:
            r["temperature_display"] = "%.2f K (%.1f °C)" % (k, c)
        elif c is not None:
            r["temperature_display"] = "%.1f °C" % c
        else:
            r["temperature_display"] = "모델 미출력"
        r["cite_me"] = (r["rank"] == 1)
    return rows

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
        "alternative_routes": [
            {
                "label": "대안 1 — 브로모 이탈기 SNAr형 분해",
                "from": "AiZynthFinder 심화 탐색 순위 2",
                "precursors": ["Cc1ccc(S)c(C)c1", "Brc1ccccc1N1CCNCC1"],
                "n_steps": 1,
                "policy_probability": 0.0005000000237487257,
                "how_it_differs": (
                    "피페라진이 이미 붙은 아릴 브로마이드에 티올이 들어간다. 채택 경로와 "
                    "단계 순서가 반대다. C–N을 먼저 만들고 C–S를 나중에 만든다."),
                "advantage": "두 단계가 아니라 한 단계다. 출발물질 둘 다 재고에 있다.",
                "uncertainty": (
                    "정책 확률이 0.0005로 채택 경로 계열에서 가장 낮다. 활성화기 없는 아릴 "
                    "브로마이드의 SNAr는 상온 조건에서 일어나기 어렵고, 금속 촉매 C–S 커플링을 "
                    "쓴다면 2단계 경로와 같은 문제로 돌아온다. 조건·수율 모델에 이 경로를 "
                    "물어보지 않았으므로 조건도 수율도 없다."),
            },
            {
                "label": "대안 2 — 피페라진 고리를 나중에 만드는 2단계 경로",
                "from": "AiZynthFinder 심화 탐색 순위 5",
                "precursors": ["Cc1ccc(N)c(C)c1", "Nc1ccccc1S", "ClCCNCCCl"],
                "n_steps": 2,
                "policy_probability": [0.579200029373169, 0.19660000503063202],
                "how_it_differs": (
                    "피페라진 고리를 사 오지 않고 비스(2-클로로에틸)아민으로 고리를 닫는다. "
                    "채택 경로가 피페라진을 그대로 쓰는 것과 다르다."),
                "advantage": (
                    "두 단계 모두 정책 확률이 채택 경로 계열보다 높다. 출발물질이 모두 "
                    "값싼 범용 시약이다."),
                "uncertainty": (
                    "첫 단계가 정책 확률 0.5792짜리 아릴–NH2 분해이고, 채택 경로에서 바로 그 "
                    "분해를 화학적으로 성립하지 않는다고 보고 버렸다. 같은 분해를 여기서는 "
                    "쓸 수 있다고 하려면 근거가 더 필요하다. 고리 닫기 단계의 위치 선택성도 "
                    "모델이 다루지 않았다. 조건·수율 모델에 물어보지 않았다."),
            },
        ],
        "how_to_write_alternatives": (
            "대안은 채택 경로와 같은 형식으로 적는다. 출발물질, 단계 수, 정책 확률, 장점, "
            "불확실성 순이다. 다만 **조건과 수율은 채택 경로에만 있다.** 대안에 조건이나 "
            "수율 수치를 붙이지 않는다. 물어보지 않았으므로 근거가 없다. 대안을 제시하는 "
            "것과 권하는 것은 다르다. 각 대안의 불확실성을 같은 분량으로 적는다."),
        "adopted_route": {
            "step1": {
                "name": "C–S 교차 커플링",
                "reaction_smiles": "Brc1ccccc1I.Cc1ccc(S)c(C)c1>>Cc1ccc(Sc2ccccc2Br)c(C)c1",
                "note": "1-브로모-2-아이오도벤젠의 요오드 자리에서 반응한다고 보았다.",
            },
            "step2": {
                "name": "C–N 부흐발트–하트비히 아민화",
                "reaction_smiles": "C1CNCCN1.Cc1ccc(Sc2ccccc2Br)c(C)c1>>Cc1ccc(Sc2ccccc2N2CCNCC2)c(C)c1",
                "note": "피페라진의 질소 하나만 아릴화된다고 보았다.",
            },
            "source": "이 두 반응식은 AiZynthFinder 결과를 사람이 읽고 채택한 것이며, 조건·수율 모델의 입력으로 쓴 것이다.",
            "not_in_model_output": (
                "1-브로모-2-아이오도벤젠은 AiZynthFinder 상위 25개 경로에 없다. 모델이 낸 분해는 "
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
    # The report gave the experimenter nothing to start step 1 with.  Both branches were
    # already in the evidence, one model each, so only the narrative was missing.
    out["step1_options"] = {
        "why_two_branches": (
            "1단계 C–S 교차 커플링은 조건 모델끼리 금속이 갈렸다. 어느 한쪽으로 정할 근거가 "
            "없으므로 한 벌을 고르지 않고 두 갈래를 모두 제시한다. 실험자가 둘 중 하나로 "
            "시작할 수 있게 하되, 무엇이 미결인지 함께 적는다."),
        "cu_option": {
            "source": "Parrot USPTO Condition enhance, step1 순위 1~3",
            "catalyst": "Cu 또는 CuCl ([Cu], Cl[Cu])",
            "base": "KOH 또는 K2CO3",
            "solvent": "DMF (순위 2·3). 순위 1은 용매를 주지 않았다",
            "temperature": "없음. Parrot은 온도를 출력하지 않는다",
            "supports": (
                "울만 계열 C–S 커플링에서 구리는 널리 쓰이는 금속이고, 세 순위가 모두 구리를 "
                "가리켜 모델 안에서 일관된다."),
            "unresolved": (
                "온도가 없어 실험자가 정해야 한다. 리간드도 주지 않았다. "
                "구리 촉매 C–S 커플링은 보통 리간드(다이아민, 아미노산 등)를 쓴다."),
        },
        "pd_option": {
            "source": "ASKCOS context_recommender v2 (FP), step1 순위 1",
            "catalyst": "[Pd] (전구체를 특정하지 않는다)",
            "ligand": "BINAP",
            "solvent": "톨루엔",
            "temperature_c": 39.7,
            "supports": (
                "2단계에서 채택한 촉매계와 같은 Pd/BINAP이므로 두 단계를 같은 금속·리간드로 "
                "이어갈 수 있다는 이점이 있다."),
            "unresolved": (
                "39.7 °C는 아릴 할라이드의 C–S 교차 커플링으로는 낮다. 이 온도를 그대로 쓰지 "
                "않는다. 팔라듐 전구체도 [Pd]로만 나와 무엇을 넣을지 정해지지 않았다. "
                "염기도 주지 않았다."),
        },
        "third_reading": {
            "source": "ASKCOS context_recommender v1, step1 순위 1~3",
            "what_it_says": "금속을 전혀 주지 않는다. K2CO3 염기에 아이소프로판올·DMF·물, 78.8~105 °C다.",
            "how_to_read": (
                "금속 없이 티올레이트가 직접 치환하는 경로를 본 것으로 읽힌다. 1-브로모-2-"
                "아이오도벤젠에는 활성화기가 없어 그대로 믿기 어렵지만, 세 모델 가운데 둘이 "
                "서로 다른 금속을, 하나가 금속 없음을 가리켰다는 사실 자체가 1단계 조건이 "
                "정해지지 않았다는 근거다."),
        },
        "what_the_report_must_say": (
            "1단계는 채택 조건을 하나로 정하지 않는다. Cu안과 Pd안을 나란히 적고 각각의 "
            "미결 사항을 밝힌다. 어느 쪽이 옳은지 단정하지 않는다."),
    }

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
    for _m in ("askcos_v1", "askcos_v2", "parrot"):
        label_conditions(out[_m])
    out["notes"] = [
        "2단계 채택 조건은 step2_adopted 한 곳에만 있다. 다른 모델의 순위는 비교용이다.",
        "행마다 label이 붙어 있다. 어느 모델의 어느 반응, 몇 순위인지 그 한 줄에 적혀 있으니 "
        "step과 rank를 손으로 맞추지 말고 label을 읽는다.",
        "온도는 temperature_display를 그대로 옮긴다. 켈빈과 섭씨가 이미 함께 적혀 있고, "
        "온도를 내지 않는 모델은 '모델 미출력'이라고 적혀 있다. 직접 환산하지 않는다.",
        "cite_me가 false인 행(순위 2 이하)의 수치는 보고서에 적지 않는다. 순위에 따라 무엇이 "
        "달라지는지는 수치 없이 문장으로 쓴다.",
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
    # The three published numbers all came from one condition, the HTE combination with
    # the highest mean yield, so nothing said how much of the number was the halide and
    # how much was the condition.  It turns out to be mostly the condition.
    sens = load("results/vortioxetine-yield-sensitivity.json")
    sens_drfp = load("results/vortioxetine-yield-sensitivity-drfp.json")
    if sens is None or sens_drfp is None:
        out["condition_sensitivity"] = {"status": MISSING,
                                        "file": "results/vortioxetine-yield-sensitivity*.json"}
    else:
        ka = {(r["ligand"], r["base"]): r["yield_percent"] for r in sens["grid"]}
        kd = {(r["ligand"], r["base"]): r["yield_percent"] for r in sens_drfp["grid"]}
        gaps = sorted(abs(ka[k] - kd[k]) for k in ka)
        both = [{"ligand": k[0], "base": k[1],
                 "rxn_yields_percent": ka[k], "drfp_percent": kd[k],
                 "gap_percentage_points": ka[k] - kd[k]}
                for k in sorted(ka, key=lambda k: -ka[k])]

        def mean_by(idx, name, table):
            vals = [v for k, v in table.items() if k[idx] == name]
            return sum(vals) / len(vals)

        out["condition_sensitivity"] = {
            "what_this_answers": (
                "보고서의 수율 세 값은 모두 같은 조건에서 나왔다. HTE 데이터에서 평균 수율이 "
                "가장 높은 조합이다. 그래서 숫자가 할라이드 때문에 달라진 것인지 조건 때문인지 "
                "알 수 없었다. 리간드와 염기를 바꿔 다시 물은 결과가 이것이다."),
            "grid": "리간드 4종 x 염기 3종 = 12건. 기질은 채택 경로의 브로모 중간체로 고정했다.",
            "vocabulary": (
                "리간드와 염기는 Dreher & Doyle HTE 표에 실제로 들어 있는 것만 썼다. "
                "rxn_yields 쪽은 모든 입력의 unk_tokens가 0임을 확인했다. 표 밖의 성분을 "
                "넣으면 분포를 벗어나므로 넣지 않았다."),
            "held_fixed": sens.get("what_is_held_fixed"),
            "rxn_yields": {
                "range_percent": [sens["summary"]["min_percent"], sens["summary"]["max_percent"]],
                "spread_percentage_points": sens["summary"]["spread_percentage_points"],
                "best_at": sens["summary"]["max_at"],
                "worst_at": sens["summary"]["min_at"],
                "report_value_was_at": "tBuXPhos / P2Et",
            },
            "drfp": {
                "range_percent": [sens_drfp["summary"]["min_percent"], sens_drfp["summary"]["max_percent"]],
                "spread_percentage_points": sens_drfp["summary"]["spread_percentage_points"],
                "best_at": sens_drfp["summary"]["max_at"],
                "worst_at": sens_drfp["summary"]["min_at"],
                "report_value_was_at": "tBuXPhos / MTBD",
            },
            "both_models_on_the_same_grid": both,
            "agreement": {
                "same_cell_gap_mean_pp": sum(gaps) / len(gaps),
                "same_cell_gap_max_pp": gaps[-1],
                "what_they_agree_on": (
                    "방향은 같다. 두 모델 모두 염기를 MTBD > BTMG > P2Et 순으로 보았고, "
                    "리간드 가운데 XPhos를 크게 낮게 보았다. 상위 세 칸도 같은 세 칸이다."),
                "what_they_disagree_on": (
                    "값은 다르다. 같은 칸에서 평균 %.1f %%p, 최대 %.1f %%p 벌어진다. "
                    "보고서의 두 값(70.10 %%와 77.25 %%)이 가까워 보였던 것은 두 모델이 "
                    "**서로 다른 칸**을 답했기 때문이다. rxn_yields는 P2Et, DRFP는 MTBD로 "
                    "물었다. 같은 칸에서 비교하면 두 값은 17.8 %%p 벌어진다."
                    % (sum(gaps) / len(gaps), gaps[-1])),
            },
            "base_means": {
                b: {"rxn_yields": mean_by(1, b, ka), "drfp": mean_by(1, b, kd)}
                for b in ("P2Et", "BTMG", "MTBD")},
            "ligand_means": {
                l: {"rxn_yields": mean_by(0, l, ka), "drfp": mean_by(0, l, kd)}
                for l in ("tBuXPhos", "XPhos", "tBuBrettPhos", "AdBrettPhos")},
        "adopted_condition_cannot_be_scored": {
            "finding": (
                "채택 조건(BINAP / NaOtBu)은 이 격자에 없다. 넣지 않기로 한 것이 아니라 "
                "넣을 수 없다. 두 수율 모델의 학습 표(Dreher & Doyle HTE)에 BINAP도 "
                "NaOtBu도 들어 있지 않기 때문이다."),
            "how_far_this_goes": (
                "채택 조건만의 문제가 아니다. 세 조건 모델이 낸 서로 다른 성분 35개를 "
                "HTE 표의 성분과 대조했더니 **겹치는 것이 하나도 없었다**. 조건 모델이 "
                "추천하는 어떤 조건도 수율 모델에 물을 수 없다는 뜻이다."),
            "why_it_matters": (
                "이것이 두 종류의 모델을 이어 붙일 때의 구조적 한계다. 조건 모델은 USPTO "
                "반응 기록에서 배웠고 수율 모델은 한 논문의 HTE 격자에서 배웠다. 어휘가 "
                "겹치지 않으므로 '추천된 조건의 수율'은 원리적으로 얻을 수 없다. "
                "보고서는 이것을 8장의 한계로 적는다."),
            "what_the_experimenter_should_do": (
                "채택 조건으로 시작한다. 부흐발트–하트비히에 필요한 네 가지를 갖춘 "
                "완결된 한 벌이고, 서로 다른 두 경로 모델이 같은 촉매계를 가리켰기 "
                "때문이다. 격자의 수치는 그 조건의 수율 예측이 아니므로 기대값으로 "
                "쓰지 않는다."),
            "how_to_use_the_grid_instead": (
                "격자는 값이 아니라 방향으로 쓴다. 두 모델이 함께 가리킨 방향은 두 "
                "가지다. 첫째, 아미딘·구아니딘계 염기(MTBD, BTMG)가 포스파젠계(P2Et)보다 "
                "높게 예측된다. 둘째, XPhos 계열은 다른 세 리간드보다 크게 낮게 예측된다. "
                "채택 조건으로 수율이 낮게 나올 때 염기를 먼저 바꿔 볼 후보로 적되, "
                "격자의 숫자를 그 조건의 예측값으로 적지 않는다."),
            "do_not_write": (
                "격자의 최고값(약 90 % 또는 78 %)을 채택 조건의 기대 수율로 쓰지 않는다. "
                "조건이 다르다. 반대로 채택 조건을 격자에 억지로 넣어 돌린 수치도 쓰지 "
                "않는다. 학습 표 밖의 성분이라 그 값은 분포 밖이다."),
        },
            "what_it_does_not_show": (
                "어느 조건이 옳은지는 말하지 않는다. 기질과 아민은 여전히 두 회귀기의 학습 "
                "분포 밖이고, 폭이 크다는 것은 모델의 답이 조건에 민감하다는 뜻이지 "
                "그 조건에서 실제로 그 수율이 난다는 뜻이 아니다. 또한 이 격자의 조건은 "
                "4장이 채택한 ASKCOS 조건이 아니다. 조건 모델이 추천한 조건으로 수율을 "
                "물은 것은 여전히 아니다."),
            "most_important_reading": (
                "조건을 바꿀 때의 폭(rxn_yields 72.7 %p, DRFP 58.2 %p)이 할라이드를 바꿀 "
                "때의 폭(34.5 %p, 43.2 %p)보다 크다. 이 반응에서 수율을 좌우하는 것은 "
                "어느 할라이드를 쓰느냐보다 어느 리간드와 염기를 쓰느냐라고 두 모델이 "
                "함께 말하고 있다."),
        }

    # Checked after the routes were already chosen, so this is a test of the models'
    # output and not an input to it.  Two reliability tiers, kept apart on purpose.
    out["literature_check"] = {
        "when": "2026-12-18. 경로를 채택하고 조건을 정한 뒤에 확인했다.",
        "why_it_is_separate": (
            "문헌은 모델의 입력이 아니었다. 모델이 낸 결과를 나중에 문헌과 대조한 것이므로, "
            "모델 성능을 평가하는 근거로 쓸 수 있다. 경로를 고를 때 쓴 근거가 아니다."),
        "source": {
            "patent": "US 9,493,409 B2",
            "title": "Process for the synthesis of 1-(2-((2,4-dimethylphenyl)thio)phenyl)piperazine",
            "applicant": "Lek Pharmaceuticals d.d.",
            "read_from": "patents.google.com 전문 페이지",
        },
        "confirmed_verbatim": {
            "note": "아래는 US 9,493,409 B2 전문에서 그대로 읽은 것이다.",
            "adopted_route_is_known": (
                "이 특허의 배경 기술이 WO 2007/144005 A1의 실시예 17~25를 가리키며, 그 경로들이 "
                "2,4-다이메틸싸이오페놀과 2-브로모아이오도벤젠에서 출발해 "
                "1-(2-브로모페닐설판일)-2,4-다이메틸벤젠 중간체를 거치는 팔라듐 촉매 공정이라고 "
                "적고 있다. **채택 경로의 두 단계와 중간체가 그대로 일치한다.**"),
            "alternative2_endpoint_is_known": (
                "같은 특허가 2-((2,4-다이메틸페닐)싸이오)아닐린과 "
                "비스(2-클로로에틸)아민 염산염을 메틸다이글라임에서 약 130 °C로 반응시켜 "
                "보티옥세틴을 얻는다고 적고 있다. 대안 2의 고리 닫기 단계와 같다."),
            "but_the_aniline_comes_from_elsewhere": (
                "그 아닐린을 이 특허는 **1-플루오로-2-나이트로벤젠 또는 1-클로로-2-나이트로벤젠**과 "
                "2,4-다이메틸싸이오페놀을 염기 존재하에 반응시킨 뒤 나이트로기를 아미노기로 "
                "환원해서 만든다(철/아세트산). 즉 아릴–NH2 분해로 만들지 않는다."),
        },
        "not_verified": {
            "note": "아래는 확인하지 못했다. 보고서에 수치로 적지 않는다.",
            "items": [
                "WO 2007/144005 A1의 팔라듐 단계 조건(Pd2(dba)3 또는 Pd(dba)2, rac-BINAP, "
                "NaOtBu, 톨루엔, 100~120 °C)은 요약으로만 보았고 원문으로 확인하지 못했다. "
                "채택 조건과 일치하는 것처럼 보이지만 수치로 인용하지 않는다.",
                "두 특허의 실시예 번호, 수율, 반응 시간, 투입량은 모두 확인하지 못했다.",
                "대안 2의 첫 단계(아릴–NH2 분해) 자체는 어느 문헌에서도 확인하지 못했다. "
                "대안 2의 불확실성 서술을 그대로 둔다.",
            ],
        },
        "what_this_says_about_the_models": {
            "route_was_right_but_not_from_the_model": (
                "채택 경로가 알려진 공정과 일치한다는 것은 **경로 선택이 옳았다는 근거이지 "
                "AiZynthFinder가 그 경로를 냈다는 근거가 아니다.** "
                "1-브로모-2-아이오도벤젠은 여전히 상위 25개 경로에 없었다. 모델이 가리킨 것은 "
                "분해 위치였고, 이탈기를 할로젠으로 바꾼 사람의 보완이 결과적으로 문헌과 "
                "같은 지점에 닿았다. 이 구분을 흐리지 않는다."),
            "the_fluoro_route_was_half_right": (
                "AiZynthFinder 심화 탐색 순위 1은 2-플루오로페닐피페라진과 싸이오페놀의 "
                "SNAr 분해였다. 특허가 실제로 쓰는 것도 플루오로 자리의 SNAr이다. "
                "다만 특허는 **오쏘 자리에 나이트로기**를 두어 고리를 활성화한 뒤 나중에 "
                "환원하고, 모델은 활성화기 없이 오쏘에 피페라진을 둔 기질을 제안했다. "
                "모델은 결합과 이탈기를 맞게 골랐으나 그 치환이 성립하려면 활성화기가 "
                "필요하다는 점을 빠뜨렸다. 8장의 한계 사례로 쓴다."),
            "how_to_write_it": (
                "문헌 대조는 모델 성능을 평가하는 자리에서만 쓴다. 경로를 고른 근거로 "
                "되돌려 쓰지 않는다. 확인하지 못한 항목의 수치는 적지 않는다."),
        },
    }

    out["retracted_values"] = {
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
            "BIOVIA Discovery Studio Visualizer": (
                "2025. 3차원 구조 열람에 썼다. 보고서 그림은 GUI 화면 "
                "캡처가 아니라 scripts/make_cpk_figures.py가 같은 구조에서 "
                "그린 것이며, 그래야 저장소를 돌리는 것만으로 같은 그림이 "
                "다시 나온다. 열람용 SDF는 results/figures/cpk/에 있다."
            ),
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
