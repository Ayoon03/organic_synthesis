# -*- coding: utf-8 -*-
"""Turn the Markdown that Solar Pro 4 wrote into the submitted .docx.

This step only lays the text out.  It never rewrites, trims or reorders a sentence:
the assignment requires the prose to be Solar Pro 4's own, so any change to wording
has to be made by editing the skill prompt and regenerating, not here.

Supported Markdown: ATX headings, paragraphs, bullet and numbered lists, pipe
tables, fenced code, images, and inline **bold** / *italic* / `code`.
"""

import io as _io
import sys as _sys
if hasattr(_sys.stdout, "reconfigure"):
    _sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    _sys.stderr.reconfigure(encoding="utf-8", errors="replace")
import argparse
import hashlib
import json
import re
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Mm, Pt, RGBColor


# SKILL.md 4절의 폭 표와 같은 값이다. 전체 폭으로 넣으면 그림만으로 세 쪽을 쓴다.
FIGURE_WIDTH_MM = {
    "fig1-target.png": 75,
    "fig6-aizynth-disconnections.png": 94,
    "fig4-route-overview.png": 94,
    "fig2-step1-CS-coupling.png": 110,
    "fig3-step2-CN-amination.png": 110,
    "fig5-halide-variants.png": 110,
    "cpk1-bromoiodobenzene.png": 55,
    "cpk2-step2-substrate.png": 55,
    "cpk3-vortioxetine-nitrogens.png": 55,
}

ROOT = Path(__file__).resolve().parents[1]

IMG_RE = re.compile(r"^!\[(?P<alt>[^\]]*)\]\((?P<src>[^)\s]+)\s*(?:\"[^\"]*\")?\)\s*$")
INLINE_RE = re.compile(r"(\*\*.+?\*\*|\*[^*]+?\*|`[^`]+?`)")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.*)$")
BULLET_RE = re.compile(r"^(\s*)[-*+]\s+(.*)$")
NUMBER_RE = re.compile(r"^(\s*)(\d+)[.)]\s+(.*)$")
HR_RE = re.compile(r"^\s*([-*_])\s*(\1\s*){2,}$")


def add_runs(paragraph, text):
    for piece in INLINE_RE.split(text):
        if not piece:
            continue
        if piece.startswith("**") and piece.endswith("**") and len(piece) > 4:
            paragraph.add_run(piece[2:-2]).bold = True
        elif piece.startswith("`") and piece.endswith("`") and len(piece) > 2:
            run = paragraph.add_run(piece[1:-1])
            run.font.name = "Consolas"
            run.font.size = Pt(9)
        elif piece.startswith("*") and piece.endswith("*") and len(piece) > 2:
            paragraph.add_run(piece[1:-1]).italic = True
        else:
            paragraph.add_run(piece)


def split_table_row(line):
    line = line.strip()
    if line.startswith("|"):
        line = line[1:]
    if line.endswith("|"):
        line = line[:-1]
    return [c.strip() for c in line.split("|")]


def is_table_separator(line):
    cells = split_table_row(line)
    return bool(cells) and all(re.fullmatch(r":?-{2,}:?", c) for c in cells)


def check_markdown_gate(md_path):
    """Refuse every DOCX build unless check_numbers reports zero findings."""
    from run_report_pipeline import EVIDENCE

    with tempfile.TemporaryDirectory(prefix="organic-synthesis-check-") as tmp:
        result_path = Path(tmp) / "findings.json"
        cmd = [sys.executable, str(ROOT / "scripts" / "check_numbers.py"),
               "--report", str(Path(md_path).resolve()), "--json-out", str(result_path),
               "--evidence"] + [str(ROOT / item) for item in EVIDENCE]
        result = subprocess.run(cmd, cwd=str(ROOT), stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True,
                                encoding="utf-8", errors="replace")
        if result.stdout:
            print(result.stdout, end="" if result.stdout.endswith("\n") else "\n")
        if result.returncode != 0 or not result_path.is_file():
            print("Checker did not confirm zero findings; DOCX was not saved.")
            return False
        try:
            findings = json.loads(result_path.read_text(encoding="utf-8")).get("findings")
        except (OSError, ValueError, AttributeError) as exc:
            print("Checker result could not be read; DOCX was not saved: %s" % exc)
            return False
        if findings is None or findings:
            count = len(findings) if findings is not None else "unknown"
            print("Checker findings: %s. DOCX was not saved." % count)
            return False
        print("Checker findings: 0. DOCX build may continue.")
        return True


def build(md_path, out_path, figdir, title):
    if not check_markdown_gate(md_path):
        return None
    text = Path(md_path).read_text(encoding="utf-8")
    lines = text.splitlines()

    doc = Document()
    style = doc.styles["Normal"]
    style.font.name = "맑은 고딕"
    style.font.size = Pt(11)
    style.paragraph_format.space_before = Pt(0)
    style.paragraph_format.space_after = Pt(2)
    style.paragraph_format.line_spacing = 1.0
    for section in doc.sections:
        section.top_margin = Mm(20)
        section.bottom_margin = Mm(20)
        section.left_margin = Mm(20)
        section.right_margin = Mm(20)

    embedded = []
    missing = []
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        if HR_RE.match(stripped):
            i += 1
            continue

        if stripped.startswith("```"):
            fence = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                fence.append(lines[i])
                i += 1
            i += 1
            p = doc.add_paragraph()
            run = p.add_run("\n".join(fence))
            run.font.name = "Consolas"
            run.font.size = Pt(8.5)
            p.paragraph_format.left_indent = Inches(0.25)
            continue

        m = IMG_RE.match(stripped)
        if m:
            src = m.group("src")
            alt = m.group("alt")
            candidate = Path(src)
            if not candidate.is_absolute():
                for base in (Path(figdir), Path(md_path).parent, ROOT):
                    trial = (base / candidate).resolve()
                    if trial.exists():
                        candidate = trial
                        break
                    trial = (base / candidate.name).resolve()
                    if trial.exists():
                        candidate = trial
                        break
                else:
                    # Figures in a subfolder, such as figures/cpk/x.png.
                    found = next(Path(figdir).rglob(candidate.name), None)
                    if found is not None:
                        candidate = found.resolve()
            if candidate.exists():
                p = doc.add_paragraph()
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p.add_run().add_picture(str(candidate), width=Mm(FIGURE_WIDTH_MM.get(candidate.name, 110)))
                if alt:
                    cap = doc.add_paragraph()
                    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    run = cap.add_run(alt)
                    run.font.size = Pt(9)
                    run.font.color.rgb = RGBColor(0x44, 0x44, 0x44)
                embedded.append({"src": src, "resolved": str(candidate), "alt": alt})
            else:
                missing.append(src)
                p = doc.add_paragraph()
                run = p.add_run("[그림 파일을 찾지 못했습니다: %s]" % src)
                run.font.color.rgb = RGBColor(0xBB, 0x00, 0x00)
            i += 1
            continue

        m = HEADING_RE.match(stripped)
        if m:
            level = min(len(m.group(1)), 4)
            doc.add_heading(m.group(2).strip(), level=level)
            i += 1
            continue

        if stripped.startswith("|") and i + 1 < len(lines) and is_table_separator(lines[i + 1]):
            header = split_table_row(lines[i])
            i += 2
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append(split_table_row(lines[i]))
                i += 1
            ncols = max([len(header)] + [len(r) for r in rows])
            table = doc.add_table(rows=1, cols=ncols)
            table.style = "Light Grid Accent 1"
            table.alignment = WD_TABLE_ALIGNMENT.CENTER
            for c in range(ncols):
                cell = table.rows[0].cells[c]
                cell.text = ""
                add_runs(cell.paragraphs[0], header[c] if c < len(header) else "")
                for run in cell.paragraphs[0].runs:
                    run.bold = True
                    run.font.size = Pt(9)
            for r in rows:
                cells = table.add_row().cells
                for c in range(ncols):
                    cells[c].text = ""
                    add_runs(cells[c].paragraphs[0], r[c] if c < len(r) else "")
                    for run in cells[c].paragraphs[0].runs:
                        run.font.size = Pt(9)
            doc.add_paragraph()
            continue

        m = BULLET_RE.match(line)
        if m:
            p = doc.add_paragraph(style="List Bullet")
            if len(m.group(1)) >= 2:
                p.paragraph_format.left_indent = Inches(0.5 + 0.25 * (len(m.group(1)) // 2))
            add_runs(p, m.group(2))
            i += 1
            continue

        m = NUMBER_RE.match(line)
        if m:
            p = doc.add_paragraph(style="List Number")
            add_runs(p, m.group(3))
            i += 1
            continue

        p = doc.add_paragraph()
        add_runs(p, stripped)
        i += 1

    out = Path(out_path).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    evidence_path = ROOT / "skill" / "solar-synthesis-report" / "references" / "evidence-bundle.json"
    evidence_sha = hashlib.sha256(evidence_path.read_bytes()).hexdigest()[:12]
    assembled_at = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    doc.core_properties.comments = (
        "organic_synthesis_pipeline=1; assembled_utc=%s; evidence_sha256=%s; checker_findings=0"
        % (assembled_at, evidence_sha)
    )
    doc.save(str(out))

    words = len(text.split())
    est_pages = round(words / 420 + len(embedded) * 0.42 + 0.5, 1)
    summary = {
        "source_markdown": str(Path(md_path).resolve()),
        "docx": str(out),
        "figures_embedded": embedded,
        "figures_missing": missing,
        "markdown_words": words,
        "estimated_pages": est_pages,
        "page_limit": 20,
        "within_page_limit": est_pages <= 20,
        "note": "본문 문장은 Solar Pro 4가 작성한 Markdown 그대로이며 이 스크립트는 "
                "서식만 적용한다.",
    }
    out.with_suffix(".build.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return summary


def main():
    from _freshness import check_and_report
    if not check_and_report():
        return 1

    ap = argparse.ArgumentParser()
    ap.add_argument("--markdown", required=True)
    ap.add_argument("--output", required=True)
    ap.add_argument("--figdir", default=str(ROOT / "results" / "figures"))
    ap.add_argument("--title", default=None)
    args = ap.parse_args()
    s = build(args.markdown, args.output, args.figdir, args.title)
    if s is None:
        return 2
    return 0 if not s["figures_missing"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
