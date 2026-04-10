import argparse
import re
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import RGBColor
from docx.shared import Inches, Mm, Pt


FRONT_PAGE_HEADINGS = {
    "APPROVAL SHEET",
    "ABSTRACT",
    "ACKNOWLEDGEMENT",
    "ACKNOWLEDGMENTS",
    "TABLE OF CONTENTS",
    "LIST OF FIGURES",
    "LIST OF TABLES",
    "LIST OF EQUATIONS",
}

TOC_LIKE_HEADINGS = {
    "TABLE OF CONTENTS",
    "LIST OF FIGURES",
    "LIST OF TABLES",
    "LIST OF EQUATIONS",
}

SKIP_PARAGRAPH_PREFIXES = (
    "Draft note:",
    "Update page numbers after final formatting in Word or PDF.",
    "Table below may be updated with the actual thesis schedule.",
)

PLAIN_LINE_PREFIXES = (
    "Adviser:",
    "Panel Chair:",
    "Panel Member:",
    "Date of Final Defense:",
    "Keywords:",
    "Name:",
    "Address:",
    "Email:",
    "Contact Number:",
)

FIGURE_IMAGE_MAP = {
    "figure_1_1_input_process_output_conceptual_framework": "docs/thesis_figures/figure_1_1_conceptual_framework.png",
    "figure_3_1_high_level_system_perspective": "docs/thesis_figures/figure_3_1_system_perspective.png",
    "figure_4_1_existing_manual_or_semi_manual_workflow": "docs/thesis_figures/figure_4_1_existing_workflow.png",
    "figure_4_2_proposed_system_data_flow": "docs/thesis_figures/figure_4_2_proposed_system_data_flow.png",
    "figure_4_3_actor_and_use_case_summary": "docs/thesis_figures/figure_4_3_actor_use_case_summary.png",
    "figure_4_4_members_directory_screen": "docs/thesis_figures/figure_4_4_members_directory.png",
    "figure_4_5_financial_operations_screen": "docs/thesis_figures/figure_4_5_financial_operations.png",
    "figure_4_6_security_and_rfid_screen": "docs/thesis_figures/figure_4_6_security_rfid.png",
    "figure_4_7_documents_and_permit_processing_screen": "docs/thesis_figures/figure_4_7_documents_permit_processing.png",
    "figure_4_8_hoa_form_builder_screen": "docs/thesis_figures/figure_4_8_form_builder.png",
    "figure_4_9_approvals_queue_screen": "docs/thesis_figures/figure_4_9_approvals_queue.png",
    "figure_4_10_reports_center_screen": "docs/thesis_figures/figure_4_10_reports_center.png",
    "figure_4_11_admin_center_screen": "docs/thesis_figures/figure_4_11_admin_center.png",
    "figure_4_12_settings_and_backups_screen": "docs/thesis_figures/figure_4_12_settings_backups.png",
    "figure_4_13_document_status_distribution": "docs/thesis_figures/figure_4_13_document_status_distribution.png",
    "figure_4_14_access_log_distribution": "docs/thesis_figures/figure_4_14_access_log_distribution.png",
    "figure_4_15_implementation_record_snapshot": "docs/thesis_figures/figure_4_15_implementation_record_snapshot.png",
}


def set_run_font(run, name="Arial", size=11, bold=None, italic=None):
    run.font.name = name
    run.font.size = Pt(size)
    run.font.color.rgb = RGBColor(0, 0, 0)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic
    r_pr = run._element.get_or_add_rPr()
    for attr in ("ascii", "hAnsi", "eastAsia", "cs"):
        r_fonts = r_pr.rFonts
        if r_fonts is None:
            r_fonts = OxmlElement("w:rFonts")
            r_pr.append(r_fonts)
        r_fonts.set(qn(f"w:{attr}"), name)


def set_style_font(style, name="Arial", size=11, bold=False, italic=False):
    style.font.name = name
    style.font.size = Pt(size)
    style.font.bold = bold
    style.font.italic = italic
    style.font.color.rgb = RGBColor(0, 0, 0)
    r_pr = style.element.get_or_add_rPr()
    r_fonts = r_pr.rFonts
    if r_fonts is None:
        r_fonts = OxmlElement("w:rFonts")
        r_pr.append(r_fonts)
    for attr in ("ascii", "hAnsi", "eastAsia", "cs"):
        r_fonts.set(qn(f"w:{attr}"), name)


def configure_page(section):
    section.page_width = Mm(210)
    section.page_height = Mm(297)
    section.top_margin = Inches(1.0)
    section.bottom_margin = Inches(1.0)
    section.left_margin = Inches(1.5)
    section.right_margin = Inches(1.0)
    section.header_distance = Inches(0.5)
    section.footer_distance = Inches(0.5)


def ensure_style(document, name, style_type=WD_STYLE_TYPE.PARAGRAPH, base_style=None):
    styles = document.styles
    if name in styles:
        style = styles[name]
    else:
        style = styles.add_style(name, style_type)
    if base_style:
        style.base_style = styles[base_style]
    return style


def configure_styles(document):
    normal = document.styles["Normal"]
    set_style_font(normal, "Arial", 11)
    normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    normal.paragraph_format.first_line_indent = Inches(0.5)
    normal.paragraph_format.line_spacing = 1.5
    normal.paragraph_format.space_before = Pt(0)
    normal.paragraph_format.space_after = Pt(0)

    heading1 = document.styles["Heading 1"]
    set_style_font(heading1, "Arial", 11, bold=True)
    heading1.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    heading1.paragraph_format.first_line_indent = Inches(0)
    heading1.paragraph_format.line_spacing = 1.5
    heading1.paragraph_format.space_before = Pt(0)
    heading1.paragraph_format.space_after = Pt(12)

    heading2 = document.styles["Heading 2"]
    set_style_font(heading2, "Arial", 11, bold=True)
    heading2.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    heading2.paragraph_format.first_line_indent = Inches(0)
    heading2.paragraph_format.line_spacing = 1.5
    heading2.paragraph_format.space_before = Pt(12)
    heading2.paragraph_format.space_after = Pt(6)

    heading3 = document.styles["Heading 3"]
    set_style_font(heading3, "Arial", 11, bold=True)
    heading3.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    heading3.paragraph_format.first_line_indent = Inches(0)
    heading3.paragraph_format.line_spacing = 1.5
    heading3.paragraph_format.space_before = Pt(6)
    heading3.paragraph_format.space_after = Pt(3)

    front = ensure_style(document, "ThesisFrontHeading")
    set_style_font(front, "Arial", 11, bold=True)
    front.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    front.paragraph_format.first_line_indent = Inches(0)
    front.paragraph_format.line_spacing = 1.5
    front.paragraph_format.space_before = Pt(0)
    front.paragraph_format.space_after = Pt(12)

    no_indent = ensure_style(document, "ThesisNoIndent", base_style="Normal")
    set_style_font(no_indent, "Arial", 11)
    no_indent.paragraph_format.first_line_indent = Inches(0)
    no_indent.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    no_indent.paragraph_format.line_spacing = 1.5

    toc_line = ensure_style(document, "ThesisTOCLine", base_style="Normal")
    set_style_font(toc_line, "Arial", 10)
    toc_line.paragraph_format.first_line_indent = Inches(0)
    toc_line.paragraph_format.left_indent = Inches(0)
    toc_line.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    toc_line.paragraph_format.line_spacing = 1.0
    toc_line.paragraph_format.space_before = Pt(0)
    toc_line.paragraph_format.space_after = Pt(0)

    centered = ensure_style(document, "ThesisCentered", base_style="Normal")
    set_style_font(centered, "Arial", 11)
    centered.paragraph_format.first_line_indent = Inches(0)
    centered.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    centered.paragraph_format.line_spacing = 1.5

    bibliography = ensure_style(document, "ThesisBibliography", base_style="Normal")
    set_style_font(bibliography, "Arial", 11)
    bibliography.paragraph_format.first_line_indent = Inches(-0.5)
    bibliography.paragraph_format.left_indent = Inches(0.5)
    bibliography.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    bibliography.paragraph_format.line_spacing = 1.5

    list_style = ensure_style(document, "ThesisList", base_style="Normal")
    set_style_font(list_style, "Arial", 11)
    list_style.paragraph_format.first_line_indent = Inches(-0.25)
    list_style.paragraph_format.left_indent = Inches(0.5)
    list_style.paragraph_format.line_spacing = 1.5

    code_style = ensure_style(document, "ThesisCode", base_style="Normal")
    set_style_font(code_style, "Consolas", 10)
    code_style.paragraph_format.first_line_indent = Inches(0)
    code_style.paragraph_format.left_indent = Inches(0.5)
    code_style.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    code_style.paragraph_format.line_spacing = 1.0

    caption = ensure_style(document, "ThesisCaption", base_style="Normal")
    set_style_font(caption, "Arial", 11, bold=False, italic=False)
    caption.paragraph_format.first_line_indent = Inches(0)
    caption.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    caption.paragraph_format.line_spacing = 1.0
    caption.paragraph_format.space_before = Pt(3)
    caption.paragraph_format.space_after = Pt(12)


def add_page_number(paragraph):
    paragraph.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run = paragraph.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = "PAGE"
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_end)
    set_run_font(run, "Arial", 11)


def set_page_number_format(section, start=None, fmt=None):
    sect_pr = section._sectPr
    pg_num_type = sect_pr.find(qn("w:pgNumType"))
    if pg_num_type is None:
        pg_num_type = OxmlElement("w:pgNumType")
        sect_pr.append(pg_num_type)
    if start is not None:
        pg_num_type.set(qn("w:start"), str(start))
    if fmt is not None:
        pg_num_type.set(qn("w:fmt"), fmt)


def configure_numbered_header(section, start, fmt):
    configure_page(section)
    section.header.is_linked_to_previous = False
    header_para = section.header.paragraphs[0]
    header_para.text = ""
    header_para.paragraph_format.space_before = Pt(0)
    header_para.paragraph_format.space_after = Pt(0)
    add_page_number(header_para)
    set_page_number_format(section, start=start, fmt=fmt)


def add_inline_runs(paragraph, text):
    pattern = re.compile(r"(\*\*[^*]+\*\*|`[^`]+`|\*[^*]+\*)")
    position = 0
    for match in pattern.finditer(text):
        if match.start() > position:
            run = paragraph.add_run(text[position:match.start()])
            set_run_font(run, "Arial", 11)
        token = match.group(0)
        if token.startswith("**"):
            run = paragraph.add_run(token[2:-2])
            set_run_font(run, "Arial", 11, bold=True)
        elif token.startswith("`"):
            run = paragraph.add_run(token[1:-1])
            set_run_font(run, "Arial", 11)
        else:
            run = paragraph.add_run(token[1:-1])
            set_run_font(run, "Arial", 11, italic=True)
        position = match.end()
    if position < len(text):
        run = paragraph.add_run(text[position:])
        set_run_font(run, "Arial", 11)


def is_special_line(line, toc_like=False):
    stripped = line.strip()
    if not stripped:
        return True
    if stripped == "---":
        return True
    if stripped.startswith("```"):
        return True
    if stripped.startswith("#"):
        return True
    if stripped.startswith("|") and stripped.endswith("|"):
        return True
    if toc_like:
        return False
    if re.match(r"^\s*[-*]\s+", stripped):
        return True
    if re.match(r"^\s*\d+\.\s+", stripped):
        return True
    return False


def is_plain_label_line(stripped):
    if stripped.startswith(PLAIN_LINE_PREFIXES):
        return True
    if re.match(r"^\*\*[^*]+:\*\*", stripped):
        return True
    if re.match(r"^\*\*.+\*\*$", stripped):
        return True
    return False


def parse_blocks(lines):
    blocks = []
    i = 0
    current_context = None
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        if not stripped:
            i += 1
            continue
        if stripped == "---":
            blocks.append(("hr", ""))
            i += 1
            continue
        if stripped.startswith("```"):
            code_lines = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i].rstrip("\n"))
                i += 1
            i += 1
            blocks.append(("code", "\n".join(code_lines).rstrip()))
            continue
        if stripped.startswith("# "):
            text = stripped[2:].strip()
            blocks.append(("h1", text))
            current_context = None
            i += 1
            continue
        if stripped.startswith("## "):
            text = stripped[3:].strip()
            blocks.append(("h2", text))
            current_context = text.upper()
            i += 1
            continue
        if stripped.startswith("### "):
            text = stripped[4:].strip()
            blocks.append(("h3", text))
            i += 1
            continue
        if stripped.startswith("|") and stripped.endswith("|"):
            table_lines = []
            while i < len(lines):
                candidate = lines[i].strip()
                if candidate.startswith("|") and candidate.endswith("|"):
                    table_lines.append(candidate)
                    i += 1
                else:
                    break
            blocks.append(("table", table_lines))
            continue
        if current_context in TOC_LIKE_HEADINGS:
            blocks.append(("tocline", stripped))
            i += 1
            continue
        if is_plain_label_line(stripped):
            blocks.append(("plainline", stripped))
            i += 1
            continue
        if re.match(r"^\s*[-*]\s+", stripped):
            blocks.append(("bullet", re.sub(r"^\s*[-*]\s+", "", stripped)))
            i += 1
            continue
        if re.match(r"^\s*\d+\.\s+", stripped):
            marker = re.match(r"^\s*(\d+\.)\s+(.*)$", stripped)
            blocks.append(("number", (marker.group(1), marker.group(2))))
            i += 1
            continue

        paragraph_lines = [stripped]
        i += 1
        while i < len(lines):
            candidate = lines[i]
            if is_special_line(candidate):
                break
            paragraph_lines.append(candidate.strip())
            i += 1
        blocks.append(("p", " ".join(paragraph_lines)))
    return blocks


def add_table(document, lines):
    rows = []
    for raw in lines:
        parts = [cell.strip() for cell in raw.strip("|").split("|")]
        rows.append(parts)
    if len(rows) < 2:
        return
    if all(set(part.strip()) <= {"-", ":"} for part in rows[1]):
        rows.pop(1)

    table = document.add_table(rows=0, cols=len(rows[0]))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Table Grid"
    for row_index, values in enumerate(rows):
        row_cells = table.add_row().cells
        for cell_index, value in enumerate(values):
            row_cells[cell_index].text = ""
            para = row_cells[cell_index].paragraphs[0]
            para.style = "ThesisNoIndent"
            if row_index == 0:
                run = para.add_run(value)
                set_run_font(run, "Arial", 11, bold=True)
                para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            else:
                add_inline_runs(para, value)
    document.add_paragraph("", style="ThesisNoIndent")


def add_title_page(document, title_lines):
    non_empty = [re.sub(r"^#+\s*", "", line.strip()) for line in title_lines if line.strip()]
    if len(non_empty) < 8:
        raise ValueError("Title page content is incomplete.")

    title = non_empty[0]
    title_follow = []
    body_start_index = 1
    if len(title) > 65:
        # Allow Word to wrap by keeping one paragraph, but keep following lines grouped.
        title_follow = []

    p = document.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(48)
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.first_line_indent = Inches(0)
    run = p.add_run(title)
    set_run_font(run, "Arial", 11, bold=True)

    def center_line(text, space_before=0, bold=False):
        para = document.add_paragraph()
        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        para.paragraph_format.space_before = Pt(space_before)
        para.paragraph_format.space_after = Pt(0)
        para.paragraph_format.line_spacing = 1.5
        para.paragraph_format.first_line_indent = Inches(0)
        run = para.add_run(text)
        set_run_font(run, "Arial", 11, bold=bold)

    center_line(non_empty[1], space_before=140)
    center_line(non_empty[2])
    center_line(non_empty[3])
    center_line(non_empty[4])
    center_line(non_empty[5], space_before=50)
    center_line(non_empty[6])
    center_line(non_empty[7], space_before=50, bold=True)
    if len(non_empty) > 8:
        center_line(non_empty[8], space_before=50)


def figure_key(text):
    normalized = re.sub(r"[^a-z0-9]+", "_", text.strip().lower()).strip("_")
    return normalized


def add_figure(document, image_path, caption):
    image_file = Path(image_path)
    if not image_file.exists():
        p = document.add_paragraph(style="ThesisNoIndent")
        add_inline_runs(p, caption)
        return
    pic_para = document.add_paragraph(style="ThesisNoIndent")
    pic_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = pic_para.add_run()
    run.add_picture(str(image_file), width=Inches(5.5))
    caption_para = document.add_paragraph(caption, style="ThesisCaption")
    caption_para.alignment = WD_ALIGN_PARAGRAPH.CENTER


def build_docx(source_path, target_path):
    raw_lines = source_path.read_text(encoding="utf-8").splitlines()
    divider_index = raw_lines.index("---")
    title_lines = raw_lines[:divider_index]
    body_lines = raw_lines[divider_index + 1 :]

    document = Document()
    configure_page(document.sections[0])
    configure_styles(document)
    add_title_page(document, title_lines)

    front_section = document.add_section(WD_SECTION.NEW_PAGE)
    configure_numbered_header(front_section, start=2, fmt="lowerRoman")

    blocks = parse_blocks(body_lines)
    current_context = None
    front_matter = True
    first_front_heading = True
    main_matter_started = False
    first_chapter = True
    skip_next_code = False

    for block_type, payload in blocks:
        if skip_next_code and block_type not in {"code", "hr"}:
            skip_next_code = False
        if block_type == "hr":
            continue

        if block_type == "h1":
            text = payload
            if text.upper().startswith("CHAPTER "):
                if not main_matter_started:
                    main_section = document.add_section(WD_SECTION.NEW_PAGE)
                    configure_numbered_header(main_section, start=1, fmt="decimal")
                    main_matter_started = True
                    front_matter = False
                    first_chapter = False
                else:
                    document.add_page_break()
                current_context = None
            p = document.add_paragraph(text, style="Heading 1")
            p.paragraph_format.first_line_indent = Inches(0)
            continue

        if block_type == "h2":
            text = payload
            current_context = text.upper()
            if front_matter and current_context in FRONT_PAGE_HEADINGS:
                if not first_front_heading:
                    document.add_page_break()
                first_front_heading = False
                p = document.add_paragraph(text, style="ThesisFrontHeading")
            else:
                p = document.add_paragraph(text, style="Heading 2")
            p.paragraph_format.first_line_indent = Inches(0)
            continue

        if block_type == "h3":
            p = document.add_paragraph(payload, style="Heading 3")
            p.paragraph_format.first_line_indent = Inches(0)
            continue

        if block_type == "code":
            if skip_next_code:
                skip_next_code = False
                continue
            for line in payload.splitlines() or [""]:
                p = document.add_paragraph(style="ThesisCode")
                run = p.add_run(line)
                set_run_font(run, "Consolas", 10)
            document.add_paragraph("", style="ThesisNoIndent")
            continue

        if block_type == "table":
            add_table(document, payload)
            continue

        if block_type == "tocline":
            p = document.add_paragraph(style="ThesisTOCLine")
            add_inline_runs(p, payload)
            continue

        if block_type == "plainline":
            p = document.add_paragraph(style="ThesisNoIndent")
            add_inline_runs(p, payload)
            continue

        if block_type == "bullet":
            p = document.add_paragraph(style="Normal")
            add_inline_runs(p, payload)
            continue

        if block_type == "number":
            marker, text = payload
            p = document.add_paragraph(style="Normal")
            add_inline_runs(p, text)
            continue

        if block_type == "p":
            if any(payload.startswith(prefix) for prefix in SKIP_PARAGRAPH_PREFIXES):
                continue
            if payload.startswith("Figure "):
                key = figure_key(payload)
                image_path = FIGURE_IMAGE_MAP.get(key)
                if image_path:
                    add_figure(document, image_path, payload)
                    skip_next_code = True
                    continue
            if current_context == "BIBLIOGRAPHY":
                p = document.add_paragraph(style="ThesisBibliography")
            elif current_context in TOC_LIKE_HEADINGS:
                p = document.add_paragraph(style="ThesisTOCLine")
            else:
                p = document.add_paragraph(style="Normal")
            add_inline_runs(p, payload)
            continue

    target_path.parent.mkdir(parents=True, exist_ok=True)
    document.save(target_path)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--source",
        default="docs/BARRIOS_FINAL_DEFENSE_MANUSCRIPT.md",
        help="Source markdown file.",
    )
    parser.add_argument(
        "--output",
        default="docs/BARRIOS_FINAL_DEFENSE_MANUSCRIPT.docx",
        help="Output docx file.",
    )
    args = parser.parse_args()

    source_path = Path(args.source)
    output_path = Path(args.output)
    try:
        build_docx(source_path, output_path)
        print(f"Generated {output_path}")
    except PermissionError:
        fallback = output_path.with_name(f"{output_path.stem}_UPDATED{output_path.suffix}")
        build_docx(source_path, fallback)
        print(f"Generated {fallback}")


if __name__ == "__main__":
    main()
