# Created: 2026-06-13
"""docs/CapAssy_기술보고서_최종.md -> docs/CapAssy_기술보고서_최종.docx 변환 스크립트.

이 스크립트는 검증이 끝난 최종 Markdown 보고서의 문장, 수치, 표, 절 구성을
그대로 Word 문서 형식으로 옮긴다. 내용을 새로 작성하거나 요약하지 않는다.
"""
import re
from pathlib import Path

from docx import Document
from docx.shared import Pt, Mm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.enum.table import WD_ALIGN_VERTICAL
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "docs" / "CapAssy_기술보고서_최종.md"
DST = ROOT / "docs" / "CapAssy_기술보고서_최종.docx"

KOR_FONT = "맑은 고딕"
LAT_FONT = "Arial"

REPORT_TITLE = "Cap Ass'y 조립라인 생산성 및 공정 이상 모니터링 대시보드 개발"
COURSE_NAME = "스마트팩토리응용프로그래밍"
AUTHOR_NAME = "공태웅"
SUBMIT_DATE = ""  # 보고서/프로젝트 자료에서 제출일을 확인할 수 없어 빈칸으로 둔다.


def set_run_fonts(run, size=None, bold=None, color=None):
    run.font.name = LAT_FONT
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    rfonts.set(qn("w:ascii"), LAT_FONT)
    rfonts.set(qn("w:hAnsi"), LAT_FONT)
    rfonts.set(qn("w:eastAsia"), KOR_FONT)
    if size is not None:
        run.font.size = Pt(size)
    if bold is not None:
        run.font.bold = bold
    if color is not None:
        run.font.color.rgb = color


def add_runs_with_inline_formatting(paragraph, text, base_size=None, mono=False):
    """**bold**와 `code`를 처리하여 paragraph에 run을 추가한다."""
    tokens = re.split(r"(\*\*.+?\*\*|`.+?`)", text)
    for token in tokens:
        if not token:
            continue
        if token.startswith("**") and token.endswith("**"):
            run = paragraph.add_run(token[2:-2])
            set_run_fonts(run, size=base_size, bold=True)
        elif token.startswith("`") and token.endswith("`"):
            run = paragraph.add_run(token[1:-1])
            set_run_fonts(run, size=base_size)
            run.font.name = "Consolas"
            rpr = run._element.get_or_add_rPr()
            rfonts = rpr.find(qn("w:rFonts"))
            rfonts.set(qn("w:ascii"), "Consolas")
            rfonts.set(qn("w:hAnsi"), "Consolas")
        else:
            run = paragraph.add_run(token)
            set_run_fonts(run, size=base_size, bold=False)
    if mono:
        for run in paragraph.runs:
            run.font.name = "Consolas"


def set_cell_text(cell, text, bold=False, size=9, align=None):
    cell.text = ""
    p = cell.paragraphs[0]
    if align is not None:
        p.alignment = align
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
    add_runs_with_inline_formatting(p, text, base_size=size)
    if bold:
        for run in p.runs:
            run.font.bold = True
    cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER


def set_repeat_header(row):
    tr = row._tr
    trPr = tr.get_or_add_trPr()
    tblHeader = OxmlElement("w:tblHeader")
    tblHeader.set(qn("w:val"), "true")
    trPr.append(tblHeader)


def add_table(doc, rows, page_width_mm):
    header = rows[0]
    data_rows = rows[2:]
    n_cols = len(header)

    table = doc.add_table(rows=1 + len(data_rows), cols=n_cols)
    table.style = "Table Grid"
    table.autofit = False
    table.allow_autofit = False

    col_width = Mm(page_width_mm / n_cols)
    for col in table.columns:
        col.width = col_width
        for cell in col.cells:
            cell.width = col_width

    for j, cell_text in enumerate(header):
        set_cell_text(
            table.rows[0].cells[j], cell_text.strip(), bold=True, size=9,
            align=WD_ALIGN_PARAGRAPH.CENTER,
        )
    set_repeat_header(table.rows[0])

    for i, row in enumerate(data_rows, start=1):
        for j in range(n_cols):
            cell_text = row[j].strip() if j < len(row) else ""
            set_cell_text(
                table.rows[i].cells[j], cell_text, bold=False, size=9,
                align=WD_ALIGN_PARAGRAPH.CENTER,
            )

    doc.add_paragraph()
    return table


def add_caption(doc, text):
    """표/그림 캡션: 9pt, 가운데 정렬"""
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(6)
    add_runs_with_inline_formatting(p, text, base_size=9)
    for run in p.runs:
        run.font.bold = True
    return p


def add_body_heading(doc, text, level):
    """## -> Heading 1 (14pt, bold), ### -> Heading 2 (12pt, bold)"""
    style_name = "Heading 1" if level == 1 else "Heading 2"
    p = doc.add_paragraph(style=style_name)
    add_runs_with_inline_formatting(p, text)
    size = 14 if level == 1 else 12
    for run in p.runs:
        set_run_fonts(run, size=size, bold=True)
    return p


def add_code_block(doc, code_lines):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Mm(5)
    p.paragraph_format.line_spacing = 1.0
    p.paragraph_format.space_after = Pt(6)
    run = p.add_run("\n".join(code_lines))
    run.font.name = "Consolas"
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    rfonts.set(qn("w:ascii"), "Consolas")
    rfonts.set(qn("w:hAnsi"), "Consolas")
    rfonts.set(qn("w:eastAsia"), "Consolas")
    run.font.size = Pt(9)
    return p


def add_cover_page(doc):
    # 보고서 제목: 18pt, 굵게, 가운데 정렬
    for _ in range(4):
        doc.add_paragraph()

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(REPORT_TITLE)
    set_run_fonts(run, size=18, bold=True)

    for _ in range(6):
        doc.add_paragraph()

    info_lines = [
        f"교과목명: {COURSE_NAME}",
        f"작성자: {AUTHOR_NAME}",
        f"제출일: {SUBMIT_DATE}",
    ]
    for line in info_lines:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(line)
        set_run_fonts(run, size=12, bold=False)

    doc.add_page_break()


def add_page_number_footer(doc):
    section = doc.sections[0]
    section.different_first_page_header_footer = True

    # 표지(첫 페이지) 바닥글은 비워 둔다.
    first_footer = section.first_page_footer
    for p in list(first_footer.paragraphs):
        p.clear()

    footer = section.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.text = ""

    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = "PAGE"
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")

    run = p.add_run()
    run._r.append(fld_begin)
    run2 = p.add_run()
    run2._r.append(instr)
    run3 = p.add_run()
    run3._r.append(fld_end)
    for r in (run, run2, run3):
        set_run_fonts(r, size=10)


def configure_styles(doc):
    section = doc.sections[0]
    section.page_width = Mm(210)
    section.page_height = Mm(297)
    section.top_margin = Mm(20)
    section.bottom_margin = Mm(20)
    section.left_margin = Mm(25)
    section.right_margin = Mm(25)

    normal = doc.styles["Normal"]
    normal.font.size = Pt(10.5)
    normal.font.name = LAT_FONT
    rpr = normal.element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    rfonts.set(qn("w:ascii"), LAT_FONT)
    rfonts.set(qn("w:hAnsi"), LAT_FONT)
    rfonts.set(qn("w:eastAsia"), KOR_FONT)

    pf = normal.paragraph_format
    pf.line_spacing = 1.5
    pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pf.space_after = Pt(6)

    return section


def main():
    text = SRC.read_text(encoding="utf-8")
    lines = text.splitlines()

    doc = Document()
    section = configure_styles(doc)
    page_width_mm = 210 - 25 - 25  # 좌우 여백 제외 본문 폭

    add_cover_page(doc)
    add_page_number_footer(doc)

    i = 0
    n = len(lines)
    in_code_block = False
    code_lines = []

    while i < n:
        line = lines[i]

        # 코드블록
        if line.strip().startswith("```"):
            if not in_code_block:
                in_code_block = True
                code_lines = []
            else:
                in_code_block = False
                add_code_block(doc, code_lines)
            i += 1
            continue

        if in_code_block:
            code_lines.append(line)
            i += 1
            continue

        # 생성일 주석은 본문에 포함하지 않음
        if line.startswith("<!--"):
            i += 1
            continue

        # 문서 최상위 제목 (#) -> 표지에 이미 반영, 본문에서는 건너뜀
        if line.startswith("# "):
            i += 1
            continue

        # ## -> 제목 1 (14pt, bold)
        if line.startswith("## "):
            add_body_heading(doc, line[3:].strip(), level=1)
            i += 1
            continue

        # ### -> 제목 2 (12pt, bold)
        if line.startswith("### "):
            add_body_heading(doc, line[4:].strip(), level=2)
            i += 1
            continue

        # 표: 헤더행 + 구분행
        if line.strip().startswith("|") and i + 1 < n and re.match(r"^\s*\|[\s:|-]+\|\s*$", lines[i + 1]):
            table_rows = []
            j = i
            while j < n and lines[j].strip().startswith("|"):
                row = [c.strip() for c in lines[j].strip().strip("|").split("|")]
                table_rows.append(row)
                j += 1
            add_table(doc, table_rows, page_width_mm)
            i = j
            continue

        stripped = line.strip()
        if stripped == "":
            i += 1
            continue

        # 표 캡션 (예: **표 1. 입력 데이터 구성**)
        if re.match(r"^\*\*표\s*\d+\.", stripped) or re.match(r"^\*\*그림\s*\d+\.", stripped):
            add_caption(doc, stripped.strip("*"))
            i += 1
            continue

        # 불릿 목록
        if stripped.startswith("- "):
            p = doc.add_paragraph(style="List Bullet")
            add_runs_with_inline_formatting(p, stripped[2:].strip())
            i += 1
            continue

        # 번호 목록
        m = re.match(r"^(\d+)\.\s+(.*)$", stripped)
        if m:
            p = doc.add_paragraph(style="List Number")
            add_runs_with_inline_formatting(p, m.group(2))
            i += 1
            continue

        # 일반 본문 문단
        p = doc.add_paragraph()
        add_runs_with_inline_formatting(p, stripped)
        i += 1

    doc.save(DST)
    print(f"Saved: {DST}")


if __name__ == "__main__":
    main()
