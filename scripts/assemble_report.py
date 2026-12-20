# -*- coding: utf-8 -*-
"""Stitch per-chapter answers and insert evidence-backed figures and tables.

Assembly handles figures and tables that have fixed, sourced content. Solar
writes the surrounding explanatory prose; the assembler does not rewrite it.

Figures.  The old prompt asked Solar to write the Markdown image lines itself,
and build_report_docx.py embedded whatever lines it found.  On 2026-12-17 Solar
wrote none, so the docx carried zero figures and the readability marks went with
them.  Here the image lines come from outline.json instead: every figure listed
for a chapter is inserted whether or not Solar mentioned it.  Solar writes the
sentences under a figure; it does not decide whether the figure exists.

Chapter order and the table of contents.  Asking for nine chapters in one answer
produced ten chapters in a different order.  Each chapter is generated on its
own and assembled here in outline order, so the layout cannot drift.

Output: one Markdown file, ready for check_numbers.py and build_report_docx.py.
"""

import sys as _sys
if hasattr(_sys.stdout, "reconfigure"):
    _sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    _sys.stderr.reconfigure(encoding="utf-8", errors="replace")

import argparse
import json
import re
from datetime import date
from pathlib import Path

sys_path_root = Path(__file__).resolve().parent
if str(sys_path_root) not in _sys.path:
    _sys.path.insert(0, str(sys_path_root))

import chapter_prompt

ROOT = Path(__file__).resolve().parents[1]


# Phrases that only a generated prompt carries, never an answer.  The prompt
# folder (results/report/console) and the answer folder hold files with the same
# names, so pointing --chapters at the wrong one assembles a "report" made of
# instructions.  Verification catches it, but several minutes later and without
# saying which mistake was made.
PROMPT_MARKERS = (
    "# 지금 쓸 장:",
    "## 이 장의 근거 (JSON)",
    "너는 Solar Pro 4이고, 보티옥세틴 합성 경로 보고서의",
)


def looks_like_prompt(text):
    return [m for m in PROMPT_MARKERS if m in text]


def placeholder(chapter, why):
    """Stand in for a chapter that has not arrived yet.

    Pasting nine chapters before seeing a single page of output is a long way to
    go on trust.  With --allow-partial the chapters that exist are assembled and
    the rest leave a visible marker, so one pasted chapter is enough to see a real
    docx with its figures in place.
    """
    return ("## %s\n\n> **이 장은 비어 있다. %s.**\n"
            "> 제출본에는 이 자리에 Solar Pro 4가 쓴 본문이 들어가야 한다.\n"
            % (chapter["heading"], why))


def figure_line(fig, captions):
    """An image line plus a visible caption paragraph.

    The alt text is kept to '그림 N' on purpose.  Markdown image syntax has no
    escape for brackets, and one manifest caption contains
    '1-브로모-2-[(2,4-다이메틸페닐)싸이오]벤젠'; with the caption in the alt text the
    ']' ended the alt early and build_report_docx.py stopped recognising the
    line as an image, so that figure vanished from the docx without a word.
    The caption now sits under the figure where a reader can see it anyway.
    """
    caption = captions.get(fig["path"], "")
    line = "![그림 %s](%s)" % (fig["number"], fig["path"])
    if caption:
        return line + "\n\n*" + caption.replace("*", "") + "*"
    return line


def evidence_grid_table(bundle):
    """Format the numeric grid directly from the evidence bundle, in source order."""
    rows = bundle["yields"]["condition_sensitivity"]["both_models_on_the_same_grid"]
    if len(rows) != 12:
        raise ValueError("condition grid must contain 12 evidence rows; found %d" % len(rows))
    lines = [
        "| 리간드 | 염기 | rxn_yields (%) | DRFP (%) | 차이 (%p) |",
        "|---|---|---:|---:|---:|",
    ]
    for row in rows:
        lines.append("| %s | %s | %.2f | %.2f | %.2f |" % (
            row["ligand"], row["base"], float(row["rxn_yields_percent"]),
            float(row["drfp_percent"]), float(row["gap_percentage_points"])))
    return "\n".join(lines)


def evidence_homo_lumo_table(bundle):
    """Format the two named molecules from evidence without rounding or derivation."""
    wanted = [
        "1-브로모-2-아이오도벤젠",
        "1-브로모-2-[(2,4-다이메틸페닐)싸이오]벤젠",
    ]
    molecules = bundle["extra_analysis"]["mopac_pm6"]["molecules"]
    by_name = {m.get("name_ko"): m for m in molecules}
    missing = [name for name in wanted if name not in by_name]
    if missing:
        raise ValueError("MOPAC evidence lacks required molecule(s): " + ", ".join(missing))
    lines = ["| 분자 | HOMO (eV) | LUMO (eV) |", "|---|---:|---:|"]
    for name in wanted:
        molecule = by_name[name]
        if molecule.get("homo_ev") is None or molecule.get("lumo_ev") is None:
            raise ValueError("MOPAC evidence lacks HOMO/LUMO for " + name)
        # JSON number values are rendered directly; no rounding or gap calculation.
        lines.append("| %s | %s | %s |" % (
            name, str(molecule["homo_ev"]), str(molecule["lumo_ev"])))
    return "\n".join(lines)


def inject_evidence_table(body, subsection, table, label):
    """Add a sourced table in an empty Solar-authored section without editing prose."""
    lines = body.splitlines()
    pattern = re.compile(r"^#{2,4}\s*" + re.escape(subsection) + r"(?:\s|$)")
    hits = [i for i, line in enumerate(lines) if pattern.match(line)]
    if len(hits) != 1:
        raise ValueError("%s heading must occur exactly once; found %d" % (label, len(hits)))
    start = hits[0]
    next_heading = re.compile(r"^#{2,4}\s*(?:\d+\.\d+|\d+\.)\s+")
    end = next((i for i in range(start + 1, len(lines)) if next_heading.match(lines[i])), len(lines))
    if any(line.lstrip().startswith("|") for line in lines[start + 1:end]):
        raise ValueError("%s section already contains a Solar-authored table; refusing duplicate injection" % label)
    # The table fills a blank slot; Solar's surrounding prose is left byte-for-byte intact.
    lines[start + 1:start + 1] = ["", table, ""]
    return "\n".join(lines)


def load_captions():
    """Captions come from the figure manifests, not from the model."""
    captions = {}
    for rel, prefix in (("results/figures/figures.manifest.json", "figures/"),
                        ("results/figures/cpk/cpk.manifest.json", "figures/cpk/")):
        path = ROOT / rel
        if not path.exists():
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        for fig in data.get("figures", []):
            captions[prefix + fig["file"]] = fig.get("caption", "")
    return captions


def strip_model_images(text):
    """Drop any image line the model wrote.

    It was told not to write them.  If it does anyway the path is usually
    invented, and a wrong path becomes a missing figure in the docx.
    """
    return "\n".join(line for line in text.splitlines()
                     if not re.match(r"^\s*!\[", line))


def place_figures(body, figures, captions):
    """Insert this chapter's figures, wherever the chapter put their captions."""
    lines = body.splitlines()
    placed = set()

    for fig in figures:
        if fig.get("position") != "body":
            continue
        # The chapter was asked for '### 그림 <번호> 설명'.  Put the image just
        # above that heading so the sentences read as its caption.
        pattern = re.compile(r"^#{2,4}\s*그림\s*%s\b" % re.escape(str(fig["number"])))
        for i, line in enumerate(lines):
            if pattern.match(line):
                lines.insert(i, figure_line(fig, captions) + "\n")
                placed.add(fig["path"])
                break

    top = [figure_line(f, captions) for f in figures
           if f.get("position") == "top" and f["path"] not in placed]
    for f in figures:
        if f.get("position") == "top":
            placed.add(f["path"])

    # Anything the chapter never referred to still goes in, at the end, with the
    # manifest caption.  A figure is never silently dropped.
    tail = [figure_line(f, captions) for f in figures if f["path"] not in placed]

    out = []
    if top:
        out.extend(top + [""])
    out.extend(lines)
    if tail:
        out.extend(["", "<!-- 본문에서 언급되지 않아 장 끝에 넣은 그림 -->"] + tail)
    return "\n".join(out)


def normalise_heading(body, heading):
    """Guarantee the chapter opens with its outline heading, exactly once."""
    lines = body.strip().splitlines()
    while lines and not lines[0].strip():
        lines.pop(0)
    if lines and re.match(r"^#{1,3}\s", lines[0]):
        lines[0] = "# " + heading
    else:
        lines.insert(0, "# " + heading)
    return "\n".join(lines)


def main():
    from _freshness import check_and_report
    if not check_and_report():
        return 1

    ap = argparse.ArgumentParser()
    ap.add_argument("--chapters", required=True,
                    help="장별 Markdown이 들어 있는 폴더. 파일 이름은 ch<번호>-*.md 형식이다.")
    ap.add_argument("--output", required=True)
    ap.add_argument("--target", default=None)
    ap.add_argument("--allow-partial", action="store_true",
                    help="아직 받지 못한 장이 있어도 조립한다. 빠진 장은 자리 표시로 남는다. "
                         "한 장만 받아 보고 docx가 어떻게 나오는지 먼저 확인할 때 쓴다.")
    args = ap.parse_args()

    outline = chapter_prompt.load_outline()
    captions = load_captions()
    evidence_path = ROOT / "skill" / "solar-synthesis-report" / "references" / "evidence-bundle.json"
    try:
        evidence_bundle = json.loads(evidence_path.read_text(encoding="utf-8"))
    except Exception as exc:
        print("근거표 주입에 필요한 evidence-bundle.json을 읽지 못했다: %s" % exc)
        return 1
    chapters_dir = Path(args.chapters).resolve()
    target = args.target or outline["target"]["name_ko"]

    missing = []
    prompts = []
    parts = []
    for chapter in outline["chapters"]:
        found = sorted(p for p in chapters_dir.glob("ch%d-*.md" % chapter["id"])
                       if not p.name.endswith(".prompt.md"))
        if not found:
            missing.append(chapter["heading"])
            if args.allow_partial:
                parts.append(placeholder(chapter, "아직 생성되지 않았다"))
            continue
        body = found[0].read_text(encoding="utf-8")
        markers = looks_like_prompt(body)
        if markers:
            prompts.append((found[0].name, markers[0]))
            continue
        body = strip_model_images(body)
        body = normalise_heading(body, chapter["heading"])
        body = place_figures(body, chapter.get("figures") or [], captions)
        try:
            if chapter["id"] == 5:
                body = inject_evidence_table(
                    body, "5.5", evidence_grid_table(evidence_bundle), "5.5 condition grid")
            elif chapter["id"] == 6:
                body = inject_evidence_table(
                    body, "6.3", evidence_homo_lumo_table(evidence_bundle), "6.3 HOMO/LUMO")
        except (KeyError, TypeError, ValueError) as exc:
            print("근거표 주입 실패; assembled Markdown을 저장하지 않는다: %s" % exc)
            return 1
        parts.append(body)

    if prompts:
        print("이 폴더에 든 것은 Solar의 답변이 아니라 프롬프트다. 조립을 멈춘다:")
        print("  %s" % chapters_dir)
        for name, marker in prompts:
            print("  - %s  (프롬프트 표지: '%s')" % (name, marker))
        print("\nresults/report/console/ 은 콘솔에 붙여 넣을 프롬프트 폴더다.")
        print("콘솔에서 받은 답변을 따로 저장한 폴더를 --chapters 에 넘긴다.")
        print("  예: --chapters results/report/r2-chapters")
        return 1

    if missing and not args.allow_partial:
        print("생성되지 않은 장이 있다. 조립을 멈춘다:")
        for m in missing:
            print("  -", m)
        print("\n받은 장만으로 먼저 docx를 보려면 --allow-partial 을 붙인다.")
        return 1

    toc = "\n".join("%d. %s" % (c["id"], c["heading"].split(". ", 1)[-1])
                    for c in outline["chapters"])
    header = """# %s 합성 경로 예측 보고서

| 항목 | 내용 |
|---|---|
| 대상 물질 | %s |
| SMILES | `%s` |
| 작성 모델 | Solar Pro 4 (`solar-pro4`) |
| 작성일 | %s |
| 저장소 | https://github.com/Ayoon03/organic_synthesis |

## 목차

%s
""" % (target, outline["target"]["name_ko"], outline["target"]["smiles"],
       date.today().isoformat(), toc)

    out = Path(args.output).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    text = header.rstrip() + "\n\n" + "\n\n".join(parts) + "\n"
    out.write_text(text, encoding="utf-8")

    n_figs = sum(len(c.get("figures") or []) for c in outline["chapters"])
    embedded = len(re.findall(r"^!\[", text, flags=re.M))
    print("보고서 조립 완료: %s" % out)
    print("  장 %d개, %d자" % (len(parts) - len(missing), len(text)))
    print("  그림 줄 %d개 (장 구성표 기준 %d개)" % (embedded, n_figs))
    if missing:
        print("  아직 비어 있는 장 %d개:" % len(missing))
        for m in missing:
            print("    -", m)
        print("  빈 장에 걸린 그림은 그 장이 올 때 함께 들어간다.")
        return 0
    if embedded != n_figs:
        print("  그림 수가 맞지 않는다. outline.json과 대조한다.")
        return 1
    return 0


if __name__ == "__main__":
    _sys.exit(main())
