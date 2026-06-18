# Created: 2026-06-13
"""docs/CapAssy_기술보고서_최종.md -> docs/CapAssy_기술보고서_최종.docx 변환 스크립트.

Markdown의 제목, 본문, 목록, 표, 코드블록을 python-docx로 변환한다.
한글 글꼴은 맑은 고딕으로 지정한다.
"""
import re
from pathlib import Path

from docx import Document
from docx.shared import Pt, Mm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn

SRC = Path(__file__).resolve().parent.parent / "docs" / "CapAssy_기술보고서_최종.md"
DST = Path(__file__).resolve().parent.parent / "docs" / "CapAssy_기술보고서_최종.docx"

FONT_NAME = "맑은 고딕"


def set_korean_font(run, size=None, bold=None):
    run.font.name = FONT_NAME
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = rpr.makeelement(qn("w:rFonts"), {})
        rpr.append(rfonts)
    rfonts.set(qn("w:eastAsia"), FONT_NAME)
    if size is not None:
        run.font.size = Pt(size)
    if bold is not None:
        run.font.bold = bold


def add_runs_with_inline_formatting(paragraph, text):
    """**bold**와 `code`를 처리하여 paragraph에 run을 추가한다."""
    # split on **bold** and `code` while keeping delimiters
    tokens = re.split(r"(\*\*.+?\*\*|`.+?`)", text)
    for token in tokens:
        if not token:
            continue
        if token.startswith("**") and token.endswith("**"):
            run = paragraph.add_run(token[2:-2])
            set_korean_font(run, bold=True)
        elif token.startswith("`") and token.endswith("`"):
            run = paragraph.add_run(token[1:-1])
            run.font.name = "Consolas"
            set_korean_font(run)
            run.font.name = "Consolas"
        else:
            run = paragraph.add_run(token)
            set_korean_font(run)


def add_heading(doc, text, level):
    heading = doc.add_heading(level=level)
    add_runs_with_inline_formatting(heading, text)
    for run in heading.runs:
        set_korean_font(run, bold=True)
    return heading


def add_table(doc, rows):
    # rows: list of list[str], first row = header, second row = separator(skip)
    header = rows[0]
    data_rows = rows[2:]
    table = doc.add_table(rows=1 + len(data_rows), cols=len(header))
    table.style = "Table Grid"

    for j, cell_text in enumerate(header):
        cell = table.rows[0].cells[j]
        cell.text = ""
        p = cell.paragraphs[0]
        add_runs_with_inline_formatting(p, cell_text.strip())
        for run in p.runs:
            set_korean_font(run, size=9, bold=True)

    for i, row in enumerate(data_rows, start=1):
        for j, cell_text in enumerate(row):
            if j >= len(header):
                continue
            cell = table.rows[i].cells[j]
            cell.text = ""
            p = cell.paragraphs[0]
            add_runs_with_inline_formatting(p, cell_text.strip())
            for run in p.runs:
                set_korean_font(run, size=9)

    doc.add_paragraph()


def main():
    text = SRC.read_text(encoding="utf-8")
    lines = text.splitlines()

    doc = Document()

    section = doc.sections[0]
    section.page_width = Mm(210)
    section.page_height = Mm(297)
    section.left_margin = Mm(25)
    section.right_margin = Mm(25)
    section.top_margin = Mm(25)
    section.bottom_margin = Mm(25)

    normal = doc.styles["Normal"]
    normal.font.name = FONT_NAME
    normal.font.size = Pt(10.5)
    rpr = normal.element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = rpr.makeelement(qn("w:rFonts"), {})
        rpr.append(rfonts)
    rfonts.set(qn("w:eastAsia"), FONT_NAME)

    i = 0
    n = len(lines)
    in_code_block = False
    code_lines = []

    while i < n:
        line = lines[i]

        if line.strip().startswith("```"):
            if not in_code_block:
                in_code_block = True
                code_lines = []
            else:
                in_code_block = False
                p = doc.add_paragraph()
                run = p.add_run("\n".join(code_lines))
                run.font.name = "Consolas"
                run.font.size = Pt(9)
                p.paragraph_format.left_indent = Mm(5)
            i += 1
            continue

        if in_code_block:
            code_lines.append(line)
            i += 1
            continue

        if line.startswith("<!--"):
            i += 1
            continue

        if line.startswith("# "):
            add_heading(doc, line[2:].strip(), level=0)
            i += 1
            continue

        if line.startswith("## "):
            add_heading(doc, line[3:].strip(), level=1)
            i += 1
            continue

        if line.startswith("### "):
            add_heading(doc, line[4:].strip(), level=2)
            i += 1
            continue

        # table: header row + separator row
        if line.strip().startswith("|") and i + 1 < n and re.match(r"^\s*\|[\s:|-]+\|\s*$", lines[i + 1]):
            table_rows = []
            j = i
            while j < n and lines[j].strip().startswith("|"):
                row = [c.strip() for c in lines[j].strip().strip("|").split("|")]
                table_rows.append(row)
                j += 1
            add_table(doc, table_rows)
            i = j
            continue

        # bold standalone line (e.g., **표 1. ...**)
        stripped = line.strip()
        if stripped == "":
            i += 1
            continue

        if stripped.startswith("- "):
            p = doc.add_paragraph(style="List Bullet")
            add_runs_with_inline_formatting(p, stripped[2:].strip())
            i += 1
            continue

        m = re.match(r"^(\d+)\.\s+(.*)$", stripped)
        if m:
            p = doc.add_paragraph(style="List Number")
            add_runs_with_inline_formatting(p, m.group(2))
            i += 1
            continue

        p = doc.add_paragraph()
        add_runs_with_inline_formatting(p, stripped)
        i += 1

    doc.save(DST)
    print(f"Saved: {DST}")


if __name__ == "__main__":
    main()
