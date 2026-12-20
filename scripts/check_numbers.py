# -*- coding: utf-8 -*-
"""Check that every number in a generated report is backed by the evidence files.

Usage:
  python scripts/check_numbers.py --report results/vortioxetine-report.md \
      --evidence results/report/evidence-bundle.json

This is the invocation the README and docs/SOLAR-CONSOLE.ko.md give.  `python -I`
also works here, because this script imports nothing from the scripts folder, but
do not carry the -I over to the other scripts: make_evidence_bundle.py,
solar_chapters.py and assemble_report.py all import the sibling module
chapter_prompt, and -I drops the script's own directory from sys.path.  Those
three add their directory back explicitly, so they survive it; a new script that
forgets to will not.

The script pulls every numeric literal out of the evidence JSON, builds the set of
values a report may legitimately quote (the raw value plus the same value rounded
to 0, 1 and 2 decimals), then flags any percentage, temperature or score in the
report that is not in that set.  It also fails outright on values that were
measured and then superseded, so a stale number can never slip back in.

Exit code 0 = clean, 1 = findings.  Findings are advisory for a human reader of
the report; they are never auto-edited into the report, because the report text
must stay exactly as Solar Pro 4 wrote it.
"""

import io as _io
import sys as _sys
if hasattr(_sys.stdout, "reconfigure"):
    _sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    _sys.stderr.reconfigure(encoding="utf-8", errors="replace")
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTLINE = ROOT / "skill" / "solar-synthesis-report" / "references" / "outline.json"


def find_outline(explicit, evidence_paths):
    """Locate outline.json even when this script was fetched on its own.

    The skill tells an agent without the repository to download just this file
    from a raw URL.  ROOT is then wherever the download landed, so the default
    path does not exist and every outline-dependent check used to crash.
    """
    candidates = []
    if explicit:
        candidates.append(Path(explicit))
    candidates.append(OUTLINE)
    for ev in evidence_paths:
        here = Path(ev).resolve().parent
        candidates += [here / "outline.json",
                       here / "references" / "outline.json"]
    candidates.append(Path.cwd() / "outline.json")
    for c in candidates:
        if c.is_file():
            return c
    return None

# Values produced by an input ordering that the repository's own data.py showed to
# be wrong (ligand.base.amine.aryl_halide.pd.additive).  They were replaced by the
# repo ordering in vortioxetine-yield-rxnyields-bh-v2.json and must not reappear.
# The step-2 ligand was named Xantphos in five places for two report revisions.
# The SMILES is C44H32P2 with no oxygen: BINAP.  Xantphos (C39H32OP2) is a xanthene,
# and it IS the right name for Parrot's iodo rank 14 and SynthEx's C-S step, so the
# word alone is not the finding - naming it as the adopted step-2 ligand is.
# Xantphos is the correct name in these two places, so a sentence about either is fine.
LIGAND_OK_CONTEXT = (u"C\u2013S", u"C-S", u"SynthEx", u"\uc544\uc774\uc624\ub3c4", u"\uc694\uc624\ub3c4", u"DIPEA", u"\ub2e4\uc774\uc625\uc138\uc778")

WRONG_LIGAND_NEAR = (
    (u"Xantphos", (u"2\ub2e8\uacc4", u"ASKCOS", u"\ucc44\ud0dd", u"\ube0c\ub85c\ubaa8", u"\uc544\ubbfc\ud654"),
     u"2\ub2e8\uacc4 \ub9ac\uac04\ub4dc\ub294 BINAP(C44H32P2)\uc774\ub2e4. Xantphos\ub294 \uc0b0\uc18c\uac00 \ub4e0 \uc794\ud150 \uace8\uaca9(C39H32OP2)\uc73c\ub85c \ub2e4\ub978 \ubb3c\uc9c8\uc774\ub2e4."),
)

RETRACTED = {
    83.43: "rxn_yields iodo, superseded input ordering (now 77.56)",
    78.85: "rxn_yields bromo, superseded input ordering (now 70.10)",
    53.80: "rxn_yields chloro, superseded input ordering (now 43.04)",
}

# A single chloro yield quoted without its notation-sensitivity spread is a finding
# in itself: the Cl prediction moved over 12-64% across equivalent SMILES.
CL_CANONICAL = 43.04
CL_SPREAD_MARKERS = ("12.0", "12,0", "63.9", "64", "민감도", "변동", "범위", "불확실")

NUM_RE = re.compile(r"-?\d+(?:\.\d+)?")
# numbers the report states as a quantity worth checking
CLAIM_RE = re.compile(
    r"(-?\d+(?:\.\d+)?)\s*(%|퍼센트|K\b|°C|℃|eV)"
)
# Counts the report states with a Korean counting suffix, comma grouping included.
# "노드 1,554개" slipped past CLAIM_RE twice: the comma split the number and the
# suffix is not a unit, so a count absent from the evidence was never challenged.
COUNT_RE = re.compile(
    r"(\d{1,3}(?:,\d{3})+|\d{3,})\s*(개|건|회|단계|줄|행)"
)
# Only genuinely ambiguous small integers are waved through (step numbers, counts,
# "3개 후보").  Anything with a decimal point must match the evidence exactly at the
# precision it was written with, so a fabricated "91.3%" cannot pass as "about 91".
TRIVIAL_INTS = set(range(0, 13)) | {100}


def collect_numbers(obj, out):
    if isinstance(obj, dict):
        for v in obj.values():
            collect_numbers(v, out)
    elif isinstance(obj, list):
        for v in obj:
            collect_numbers(v, out)
    elif isinstance(obj, bool):
        return
    elif isinstance(obj, (int, float)):
        out.add(float(obj))
    elif isinstance(obj, str):
        for m in NUM_RE.finditer(obj):
            try:
                out.add(float(m.group()))
            except ValueError:
                pass


def written_decimals(literal):
    return len(literal.split(".")[1]) if "." in literal else 0


def supported(literal, raw_values):
    """True when some evidence number, read at the precision the report wrote it
    with, equals the reported value."""
    val = float(literal)
    nd = written_decimals(literal)
    if nd == 0 and val == int(val) and int(val) in TRIVIAL_INTS:
        return True
    for v in raw_values:
        if round(v, nd) == round(val, nd):
            return True
        # Kelvin in the evidence, Celsius in the report
        if v > 250 and round(v - 273.15, nd) == round(val, nd):
            return True
    return False


# Words that only appear when the model has written about the repository rather
# than about the synthesis.  The 2026-12-17 report was full of them and every
# number check passed, because a document with no numbers has no wrong numbers.
MANUAL_WORDS = [
    "저장소 구성", "저장소 구조", "디렉토리 구조", "주요 디렉토리", "주요 파일",
    "이 저장소는", "본 저장소는", "폴더 구조", "스타", "포크", "클론",
]

# Self-praise belongs to a repository pitch, not to a chapter on model limits.
PRAISE_WORDS = ["모범적", "신뢰도가 높", "우수하다", "뛰어나다", "훌륭하", "체계적으로 구축"]


def chapter_slices(text, outline):
    """Split the report at its chapter headings, in outline order."""
    spans = {}
    marks = []
    for chapter in outline["chapters"]:
        num = chapter["heading"].split(".", 1)[0]
        pattern = re.compile(r"^#{1,3}\s*%s\.\s" % re.escape(num), re.M)
        found = list(pattern.finditer(text))
        # Skip a match inside the table of contents, which is not a heading.
        marks.append((chapter, found[0].start() if found else None))
    for i, (chapter, start) in enumerate(marks):
        if start is None:
            spans[chapter["id"]] = None
            continue
        nxt = None
        for _, later in marks[i + 1:]:
            if later is not None and later > start:
                nxt = later
                break
        spans[chapter["id"]] = text[start:nxt] if nxt else text[start:]
    return spans


def check_required(text, outline_path=None):
    """What the report must contain, not just what it must not.

    The number checks alone cannot tell a report from a repository manual: a
    document that cites no numbers breaks no number rule.  These checks fail on
    what is absent — the chapters, the confirmed yields, the figures — which is
    exactly how the 2026-12-17 run went wrong.
    """
    path = outline_path or OUTLINE
    if not Path(path).is_file():
        return [{
            "severity": "error", "kind": "outline_not_found",
            "value": None, "unit": None,
            "reason": "outline.json\uc744 \ucc3e\uc9c0 \ubabb\ud574 \uc7a5 \uad6c\uc131 "
                      "\uac80\uc0ac\ub97c \uac74\ub6f0\uc5c8\ub2e4. --outline\ub85c "
                      "\uacbd\ub85c\ub97c \uc904 \uc218 \uc788\ub2e4.",
            "context": str(path),
        }]
    outline = json.loads(Path(path).read_text(encoding="utf-8"))
    findings = []
    spans = chapter_slices(text, outline)

    for chapter in outline["chapters"]:
        body = spans.get(chapter["id"])
        if body is None:
            findings.append({
                "severity": "error", "kind": "missing_chapter",
                "value": None, "unit": None,
                "reason": "장이 통째로 없다: " + chapter["heading"],
                "context": chapter["heading"],
            })
            continue
        if len(body.strip()) < 400:
            findings.append({
                "severity": "error", "kind": "empty_chapter",
                "value": None, "unit": None,
                "reason": "장이 너무 짧다 (%d자): %s" % (len(body.strip()), chapter["heading"]),
                "context": chapter["heading"],
            })
        for needle in chapter.get("must_contain") or []:
            if needle not in body:
                findings.append({
                    "severity": "error", "kind": "missing_required_content",
                    "value": None, "unit": None,
                    "reason": "%s에 반드시 들어가야 할 '%s'가 없다." % (chapter["heading"], needle),
                    "context": chapter["heading"],
                })

    # The three confirmed step-2 yields.  The last report carried only the
    # retracted ones, which the old checks would have flagged but nothing
    # required the real values to be there at all.
    for value in ("77.56", "70.10", "43.04"):
        if value not in text:
            findings.append({
                "severity": "error", "kind": "missing_confirmed_yield",
                "value": float(value), "unit": "%",
                "reason": "확정 수율 %s %%가 보고서에 없다." % value,
                "context": "",
            })

    expected_figs = sum(len(c.get("figures") or []) for c in outline["chapters"])
    actual_figs = len(re.findall(r"^!\[", text, flags=re.M))
    if actual_figs < expected_figs:
        findings.append({
            "severity": "error", "kind": "missing_figures",
            "value": actual_figs, "unit": None,
            "reason": "그림이 %d장이어야 하는데 %d장이다. 조립 단계(assemble_report.py)를 거쳤는지 확인한다."
                      % (expected_figs, actual_figs),
            "context": "",
        })

    for word in MANUAL_WORDS:
        if word in text:
            findings.append({
                "severity": "error", "kind": "repository_manual",
                "value": None, "unit": None,
                "reason": "저장소 설명서에나 나오는 말이 보고서에 있다: '%s'. 근거 없이 저장소를 "
                          "요약한 글일 수 있다." % word,
                "context": " ".join(text[max(0, text.find(word) - 60):
                                         text.find(word) + 60].split()),
            })

    limits = spans.get(8)
    if limits:
        for word in PRAISE_WORDS:
            if word in limits:
                findings.append({
                    "severity": "error", "kind": "self_praise_in_limits",
                    "value": None, "unit": None,
                    "reason": "한계를 다루는 8장에 자평이 들어 있다: '%s'." % word,
                    "context": " ".join(limits[max(0, limits.find(word) - 60):
                                               limits.find(word) + 60].split()),
                })

    return findings


BODY_LIMIT = 17500
TABLE_LIMIT = 12
ROW_LIMIT = 55


WRONG_TERMS = {
    "\uc2f8\uc774\ud1a8": "\uc2f8\uc774\uc62c",
    "\uc2f8\uc774\uc624\uc5d0\ud14c\ub974": "\uc2f8\uc774\uc624\uc5d0\ud130",
    "\uc694\uc624\ub3c4": "\uc544\uc774\uc624\ub3c4",
    "\ud53c\ud398\ub77c\uc9c4 \uace0\uae30": "\ud53c\ud398\ub77c\uc9c4 \uace0\ub9ac",
    "\ubc14\uc774\ud398\ub2d0 \uace8\uaca9": "\ub2e4\uc774\uc544\ub9b4 \uc2f8\uc774\uc624\uc5d0\ud130",
    "\uc0b0\ucd9c\ub960": "\uc0b0\ucd9c\uc728",
    "\ubab0\uc544\ubd80\ud53c": "\ub9e4\ubab0 \ubd80\ud53c",
}
ENGLISH_IN_KOREAN = re.compile(
    r"(?<![A-Za-z])([a-z]{4,})(\ud55c|\ub41c\ub2e4|\ud588\ub2e4|\ub418\uc5c8\ub2e4)")
SELF_PRAISE = (
    "\uccb4\uacc4\uc801\uc774\ub2e4",
    "\uc2e0\ub8b0\ub3c4\uac00 \ub192\ub2e4",
    "\ubaa8\ubc94\uc801\uc774\ub2e4",
    "\uc559\uc0c1\ube14\uc774\ub77c",
    "\uc6b0\uc218\ud558\ub2e4",
)
SELF_ADDRESSED = (
    "\uc801\uc9c0 \uc54a\uace0 \ud310\ub2e8\ub9cc",
    "\uc790\ud3c9\ud558\uc9c0 \uc54a\ub294\ub2e4",
    "\ub2e4\uc2dc \uc801\uc9c0 \uc54a\ub294\ub2e4",
    "\uc218\uce58 \uc5c6\uc774 \ud55c \ubb38\uc7a5\uc73c\ub85c",
    "\ud45c\ub85c \ub9cc\ub4e4\uc9c0 \uc54a\ub294\ub2e4",
    "\ube60\ub728\ub9ac\uc9c0 \uc54a\ub294\ub2e4",
    "\uadf8\ub300\ub85c \uc62e\uae34\ub2e4",
)


def check_readability(text):
    """Defects a reader sees at a glance, which no number check looks at.

    The 2026-12-20 report misspelled thiol 15 times, printed a literal '###',
    left JSON keys in mid-sentence, and opened two chapters by reciting the
    instruction it had been given.  Every number in it checked out.
    """
    out = []
    def add(kind, reason, context):
        out.append({"severity": "error", "kind": kind, "value": None,
                    "unit": None, "reason": reason, "context": context})

    for wrong, right in WRONG_TERMS.items():
        n = text.count(wrong)
        if n:
            add("wrong_term",
                "\ud2c0\ub9b0 \uc6a9\uc5b4 '%s' %d\ud68c. '%s'\ub85c \uc4f4\ub2e4." % (wrong, n, right),
                wrong)

    for line in text.split("\n"):
        st = line.strip()
        if st.startswith("#"):
            add("raw_markdown",
                "Markdown \ud45c\uc2dd\uc774 \uae00\uc790\ub85c \ub0a8\uc558\ub2e4. "
                "Word \uc81c\ubaa9 \ubb38\ub2e8\uc73c\ub85c \ub123\ub294\ub2e4.",
                st[:50])
            break

    for m in {mm.group(0) for mm in ENGLISH_IN_KOREAN.finditer(text)}:
        add("english_mixed",
            "\uc601\uc5b4 \ub0b1\ub9d0\uc5d0 \ud55c\uae00 \uc5b4\ubbf8\ub97c \ubd99\uc600\ub2e4: '%s'" % m,
            m)

    m = re.search(r"[A-Za-z]+_[A-Za-z0-9_]*\s*=\s*(?:true|false|\d)", text)
    if m:
        add("json_key_in_prose",
            "\uadfc\uac70 JSON\uc758 \ud45c\uc2dd\uc774 \ubb38\uc7a5\uc5d0 \uadf8\ub300\ub85c \ub4e4\uc5b4\uc654\ub2e4: '%s'" % m.group(0),
            m.group(0))

    for phrase in SELF_PRAISE:
        if phrase in text:
            add("self_praise",
                "\ubaa8\ub378\uc744 \uce6d\ucc2c\ud558\ub294 \ud45c\ud604\uc774 "
                "\uc788\ub2e4: '%s'" % phrase, phrase)

    for phrase in SELF_ADDRESSED:
        if phrase in text:
            add("instruction_voice",
                "\uc9c0\uce68\ubb38\uc774 \ubcf8\ubb38\uc5d0 \uc12e\uc600\ub2e4: '%s'" % phrase,
                phrase)
    directive = re.search(r"[\"“][^\"”\n]{1,40}[\"”]\s*라고 쓴다", text)
    if directive:
        add("instruction_voice", "\uc9c0\uce68\ud615 \uc791\uc131 \ubb38\uad6c\uac00 \ubcf8\ubb38\uc5d0 \uc12e\uc600\ub2e4", directive.group(0))

    for line in text.split("\n"):
        if not line.lstrip().startswith("|"):
            continue
        for cell in line.split("|"):
            tok = cell.strip()
            if len(tok) > 20 and re.match(r"^[A-Za-z0-9@\[\]()=#\\/+.-]+$", tok) \
                    and re.search(r"c1|C1|\[", tok):
                add("smiles_in_table",
                    "\ud45c \uce78\uc5d0 20\uc790\uac00 \ub118\ub294 SMILES\uac00 \uc788\ub2e4. "
                    "\uc774\ub984\uc73c\ub85c \ubc14\uafb8\uace0 \ud45c \uc544\ub798\ub85c \ub0b4\ub9b0\ub2e4.",
                    tok[:40])
                break
    return out


def check_size(text):
    """Flag a report that busts the page budget.

    Nothing counted these before.  The 2026-12-20 report came out at 24,111
    characters against the former 11,800 cap and 11 tables against the former 9-table cap -- 27 pages, over
    the assignment's 20 -- and every per-number check still passed.
    """
    out = []
    table_lines = [l for l in text.split("\n") if l.lstrip().startswith("|")]
    rows = [l for l in table_lines if not re.match(r"^\s*\|[\s|:-]+\|\s*$", l)]
    tables = 0
    prev = False
    for line in text.split("\n"):
        is_row = line.lstrip().startswith("|")
        if is_row and not prev:
            tables += 1
        prev = is_row
    body = len("\n".join(
        l for l in text.split("\n") if not l.lstrip().startswith("|")))
    if body > BODY_LIMIT:
        out.append({
            "severity": "error",
            "kind": "over_length",
            "value": body,
            "reason": "\ubcf8\ubb38\uc774 \uc0c1\ud55c %d\uc790\ub97c \ub118\uc5c8\ub2e4. "
                      "20\ucabd\uc744 \ub118\uae38 \uac83\uc774\ub2e4." % BODY_LIMIT,
            "context": "\uc138\uc5b4\ubcf4\ub2c8 %d\uc790" % body,
        })
    if tables > TABLE_LIMIT:
        out.append({
            "severity": "error",
            "kind": "too_many_tables",
            "value": tables,
            "reason": "\ud45c\uac00 \uc0c1\ud55c %d\uac1c\ub97c \ub118\uc5c8\ub2e4." % TABLE_LIMIT,
            "context": "\uc138\uc5b4\ubcf4\ub2c8 %d\uac1c" % tables,
        })
    if len(rows) > ROW_LIMIT:
        out.append({
            "severity": "error",
            "kind": "too_many_rows",
            "value": len(rows),
            "reason": "\ud45c\uc758 \uc804\uccb4 \ud589\uc774 \uc0c1\ud55c %d\ud589\uc744 "
                      "\ub118\uc5c8\ub2e4." % ROW_LIMIT,
            "context": "\uc138\uc5b4\ubcf4\ub2c8 %d\ud589" % len(rows),
        })
    return out


def main():
    try:
        from _freshness import check_and_report
    except ModuleNotFoundError:
        pass  # 저장소 없이 이 파일만 받아 쓰는 경로. 사본 최신 검사만 건너뛴다.
    else:
        if not check_and_report():
            return 1

    ap = argparse.ArgumentParser()
    ap.add_argument("--report", required=True)
    ap.add_argument("--evidence", nargs="+", required=True)
    ap.add_argument("--json-out", default=None)
    ap.add_argument("--outline", default=None,
                    help="outline.json\uc758 \uacbd\ub85c. \uc774 \ud30c\uc77c\ub9cc \ubc1b\uc544 \uc4f8 \ub54c \uc4f4\ub2e4.")
    args = ap.parse_args()

    raw_values = set()
    ev_files = []
    # The structure, not only the numbers: the subject-aware checks below need to
    # know which row a number came from, which a flat set of values cannot say.
    bundle = {}
    for name in args.evidence:
        p = Path(name).resolve()
        data = json.loads(p.read_bytes().decode("utf-8-sig"))
        collect_numbers(data, raw_values)
        _c = data.get("conditions") if isinstance(data, dict) else None
        if isinstance(_c, dict) and "askcos_v1" in _c and not bundle:
            bundle = data
        ev_files.append(p.name)

    text = Path(args.report).resolve().read_text(encoding="utf-8")
    findings = []

    for word, near, reason in WRONG_LIGAND_NEAR:
        # One sentence at a time.  A wide window caught SynthEx's own C-S proposal,
        # where Xantphos is the right name, just because "2단계" sat 80 characters away.
        for sentence in re.split(r"(?<=[.!?\n])\s*", text):
            if word not in sentence:
                continue
            if any(ok in sentence for ok in LIGAND_OK_CONTEXT):
                continue
            if not any(n in sentence for n in near):
                continue
            findings.append({
                "severity": "error",
                "kind": "wrong_ligand_name",
                "value": word,
                "unit": "",
                "reason": reason,
                "context": " ".join(sentence.split())[:220],
            })

    for m in COUNT_RE.finditer(text):
        plain = m.group(1).replace(",", "")
        start = max(0, m.start() - 70)
        context = " ".join(text[start:m.end() + 40].split())
        if int(plain) in TRIVIAL_INTS:
            continue
        if not supported(plain, raw_values):
            findings.append({
                "severity": "error",
                "kind": "unsupported_count",
                "value": int(plain),
                "unit": m.group(2),
                "reason": "이 개수는 제공된 근거 JSON 어디에도 없다.",
                "context": context,
            })

    for m in CLAIM_RE.finditer(text):
        val = float(m.group(1))
        unit = m.group(2)
        start = max(0, m.start() - 70)
        context = " ".join(text[start:m.end() + 40].split())
        if round(val, 2) in RETRACTED:
            findings.append({
                "severity": "error",
                "kind": "retracted_value",
                "value": val,
                "unit": unit,
                "reason": RETRACTED[round(val, 2)],
                "context": context,
            })
            continue
        if not supported(m.group(1), raw_values):
            findings.append({
                "severity": "error",
                "kind": "unsupported_number",
                "value": val,
                "unit": unit,
                "reason": "이 값은 제공된 근거 JSON 어디에도 없다.",
                "context": context,
            })

    # Every number is checked against the evidence one at a time, so two DIFFERENT
    # values for the SAME thing both pass.  A 2026-12-18 report gave ASKCOS v2's
    # step-2 temperature as 36.5 C in a table and 53.9 C in the sentence under it;
    # 36.5 C is that model's step-1 rank-2 row, which nothing should cite.  These two
    # checks look at a number's SUBJECT, not just whether it exists somewhere.
    cond = (bundle.get("conditions") or {})
    cite_t, off_t = {}, {}
    for model_key in ("askcos_v1", "askcos_v2", "parrot"):
        for row in cond.get(model_key, []):
            if not isinstance(row, dict) or row.get("rank") is None:
                continue
            for temp in (row.get("temperature_c"), row.get("temperature_k")):
                if temp is None:
                    continue
                key = round(float(temp), 1)
                (cite_t if row.get("cite_me") else off_t).setdefault(key, []).append(
                    row.get("label") or "%s %s" % (model_key, row.get("step")))

    for m in re.finditer(r"(\d+(?:\.\d+)?)\s*(?:°\s*)?(?:C|\u2103|K)(?![A-Za-z0-9])", text):
        key = round(float(m.group(1)), 1)
        if key in off_t and key not in cite_t:
            start = max(0, m.start() - 90)
            findings.append({
                "severity": "error",
                "kind": "off_rank_temperature",
                "value": float(m.group(1)),
                "unit": "C/K",
                "reason": ("순위 2 이하 행의 온도다 (%s). 그 행은 cite_me가 false이므로 "
                           "보고서에 수치로 적지 않는다." % ", ".join(sorted(set(off_t[key])))),
                "context": " ".join(text[start:m.end() + 40].split()),
            })

    # A temperature can exist in the evidence and still be the wrong row.  The same
    # report labelled a line "2단계" and put a step-1 temperature in it.  Scope by
    # line: if a line names one step and carries a temperature that belongs only to
    # the other step, the row was read off the wrong line.
    step_t = {"step1": set(), "step2": set()}
    for model_key in ("askcos_v1", "askcos_v2", "parrot"):
        for row in cond.get(model_key, []):
            if not isinstance(row, dict) or not row.get("step"):
                continue
            bucket = "step1" if row["step"] == "step1" else "step2"
            for temp in (row.get("temperature_c"), row.get("temperature_k")):
                if temp is not None:
                    step_t[bucket].add(round(float(temp), 1))
    only1 = step_t["step1"] - step_t["step2"]
    only2 = step_t["step2"] - step_t["step1"]
    for line in text.split("\n"):
        says1, says2 = "1단계" in line, "2단계" in line
        if says1 == says2:
            continue
        wrong, said = (only1, "2단계") if says2 else (only2, "1단계")
        for m in re.finditer(r"(\d+(?:\.\d+)?)\s*(?:°\s*)?(?:C|\u2103|K)(?![A-Za-z0-9])", line):
            v = round(float(m.group(1)), 1)
            if v in wrong:
                findings.append({
                    "severity": "error",
                    "kind": "wrong_step_temperature",
                    "value": float(m.group(1)),
                    "unit": "C/K",
                    "reason": ("%s라고 적은 줄에 다른 단계의 온도가 들어 있다. "
                               "근거에서 이 값은 %s 행에만 있다. 행의 label을 확인한다."
                               % (said, "1단계" if v in only1 else "2단계")),
                    "context": " ".join(line.split())[:150],
                })

    # Three wordings that were each wrong in a way no per-number check can see.
    # 2026-12-19: the report argued Pd prefers the MORE negative halogen and then
    # concluded the LESS negative one reacts first; it claimed both indicators
    # favour iodo when the evidence says the deciding quantity was not computed;
    # and chapter 2 offered the literature comparison as a reason for the choice
    # while chapter 8 said no comparison was made.
    BAD_CLAIMS = [
        (r"\ub450\s*\uc9c0\ud45c\s*\ubaa8\ub450\s*\uc544\uc774\uc624\ub3c4(?:\uac00)?\s*\uc720\ub9ac",
         "overstated_agreement",
         "'두 지표 모두 아이오도가 유리'라는 단정은 근거가 없다. 입체 지표만 아이오도를 가리키고 전자 쪽은 판정할 계산값이 없다."),
        (r"\uc74c\uc218[^.\n]{0,24}\ud560\ub85c\uc820[^.\n]{0,24}\uc120\ud638",
         "bad_electronic_premise",
         "'Pd가 더 음수인 할로젠을 선호한다'는 서술이다. 근거에 없고 통상적 설명도 아니며, "
         "결론(아이오도 유리)과 전제가 서로 어긋난다. 산화적 부가의 전자적 근거는 결합 해리 "
         "에너지이고 이 보고서는 그것을 계산하지 않았다. mopac_pm6.how_to_read를 따른다."),
        (r"\ub450 \uc9c0\ud45c[^.\n]{0,16}\ubaa8\ub450[^.\n]{0,24}\uc544\uc774\uc624\ub3c4",
         "overstated_agreement",
         "'두 지표 모두 아이오도가 유리'라고 적었다. 입체 지표만 아이오도를 가리키고 전자 쪽은 "
         "답이 없다. 정해지지 않은 까닭은 지표 충돌이 아니라 판가름할 양을 재지 않아서다."),
        (r"\ubb38\ud5cc[^.\n]{0,30}(\ub300\uc870\ud558\uc9c0 \uc54a|\ud655\uc778\ud558\uc9c0 \uc54a|\ubcf4\uace0\ub418\uc5b4 \uc788\ub294\uc9c0\ub294 \ud655\uc778)",
         "stale_literature_disclaimer",
         "문헌과 대조하지 않았다고 적었다. 대조했고 결과가 literature_check에 있다. 2장이 문헌 "
         "대조를 선택 근거로 내세우므로 이 문장은 그 근거를 스스로 무효화한다. 한계로 적을 것은 "
         "not_verified의 항목들이다."),
    ]
    for pat, kind, reason in BAD_CLAIMS:
        for m in re.finditer(pat, text):
            start = max(0, m.start() - 70)
            findings.append({
                "severity": "error",
                "kind": kind,
                "value": 0,
                "unit": None,
                "reason": reason,
                "context": " ".join(text[start:m.end() + 60].split()),
            })

    # The three halide yields came from a mid-table cell, not the best one.
    if re.search(r"\ud3c9\uade0 \uc218\uc728\uc774 \uac00\uc7a5 \ub192\uc740 (\uc870\ud569|\ub9ac\uac04\ub4dc\u00b7\uc5fc\uae30)", text):
        findings.append({
            "severity": "error",
            "kind": "wrong_input_condition_basis",
            "value": 0,
            "unit": None,
            "reason": ("수율 모델의 입력을 'HTE에서 평균 수율이 가장 높은 조합'이라고 적었다. "
                       "틀렸다. 세 성분을 묶은 칸으로 보면 rxn_yields는 264개 중 128위(평균 "
                       "35.30 %), DRFP는 5위(67.14 %)이고 최고 조합은 72.11 %다. 리간드와 "
                       "첨가제만 평균이 높은 쪽이고 염기는 두 모델이 다르다."),
            "context": "",
        })

    # chloro yield must carry its uncertainty
    if re.search(r"43\.0\d?", text):
        window_ok = False
        for m in re.finditer(r"43\.0\d?", text):
            window = text[max(0, m.start() - 400):m.end() + 400]
            if any(mark in window for mark in CL_SPREAD_MARKERS):
                window_ok = True
                break
        if not window_ok:
            findings.append({
                "severity": "error",
                "kind": "chloro_without_uncertainty",
                "value": CL_CANONICAL,
                "unit": "%",
                "reason": "클로로 수율을 단일값으로 제시했다. 표기 민감도 범위(약 12~64%)를 "
                          "함께 적어야 한다.",
                "context": "",
            })

    # every figure the report references must exist
    figdir = ROOT / "results" / "figures"
    for m in re.finditer(r"!\[[^\]]*\]\(([^)]+)\)", text):
        ref = m.group(1).strip()
        name = Path(ref).name
        # Figures live in results/figures and in subfolders of it, such as
        # figures/cpk for the space-filling models.  Match on the file name so a
        # report that writes figures/cpk/x.png is checked against the real file.
        if not (figdir / name).exists() and not any(figdir.rglob(name)):
            findings.append({
                "severity": "error",
                "kind": "missing_figure",
                "value": None,
                "unit": None,
                "reason": "보고서가 참조한 그림 파일이 results/figures 에 없다: " + ref,
                "context": ref,
            })

    findings.extend(check_required(
        text, find_outline(args.outline, args.evidence)))

    findings.extend(check_size(text))
    findings.extend(check_readability(text))

    report = {
        "report": str(Path(args.report).resolve()),
        "evidence_files": ev_files,
        "distinct_evidence_numbers": len(raw_values),
        "findings": findings,
        "clean": not findings,
    }
    out = json.dumps(report, ensure_ascii=False, indent=2)
    if args.json_out:
        Path(args.json_out).resolve().write_text(out, encoding="utf-8")
    print(out)
    return 0 if not findings else 1


if __name__ == "__main__":
    sys.exit(main())
