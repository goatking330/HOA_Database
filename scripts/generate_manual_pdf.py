import os
import io
from datetime import datetime
from pathlib import Path
from xml.sax.saxutils import escape
import re

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Image as PlatypusImage
from reportlab.platypus import PageBreak, PageBreakIfNotEmpty, Paragraph, SimpleDocTemplate, Spacer
from reportlab.platypus import Table, TableStyle


BASE_DIR = Path(__file__).resolve().parents[1]
DOCS_DIR = BASE_DIR / "docs"
MD_PATH = DOCS_DIR / "APPLICATION_MANUAL.md"
PDF_PATH = DOCS_DIR / "APPLICATION_MANUAL.pdf"
FONT_DIR = Path("C:/Windows/Fonts")
FONT_FILES = {
    "body": FONT_DIR / "arial.ttf",
    "bold": FONT_DIR / "arialbd.ttf",
    "mono": FONT_DIR / "cour.ttf",
}


def register_fonts():
    if all(path.exists() for path in FONT_FILES.values()):
        pdfmetrics.registerFont(TTFont("ManualBody", str(FONT_FILES["body"])))
        pdfmetrics.registerFont(TTFont("ManualBold", str(FONT_FILES["bold"])))
        pdfmetrics.registerFont(TTFont("ManualMono", str(FONT_FILES["mono"])))
        return {
            "body": "ManualBody",
            "bold": "ManualBold",
            "mono": "ManualMono",
            "bullet": "\u2022",
        }
    return {
        "body": "Helvetica",
        "bold": "Helvetica-Bold",
        "mono": "Courier",
        "bullet": "-",
    }


FONTS = register_fonts()
CODE_RE = re.compile(r"`([^`]+)`")
IMAGE_RE = re.compile(r"^!\[(.*?)\]\((.*?)\)$")
MINOR_TOC_RE = re.compile(r"^\d+[A-Z]\.")
TOC_SKIP_TERMS = {
    "example",
    "expected output",
    "main parts",
    "what you can do",
    "important note",
    "supported forms",
    "general steps",
    "sample exported hoa pdf output",
    "gate pass note",
    "common exports",
    "admin rfid example",
}
TOC_PART_GROUPS = (
    (
        "Part I. Orientation and Navigation",
        ("1.", "2.", "2A.", "3.", "4."),
    ),
    (
        "Part II. Core Member, Financial, and RFID Operations",
        ("5.", "6.", "7."),
    ),
    (
        "Part III. Documents, Forms, and Approvals",
        ("8.", "9.", "10."),
    ),
    (
        "Part IV. Reports, Administration, and Settings",
        ("11.", "12.", "13."),
    ),
    (
        "Part V. Workflows, Troubleshooting, and Reference",
        ("14.", "15.", "16.", "17.", "18."),
    ),
)


def inline_markup(value: str) -> str:
    escaped = escape(value)
    return CODE_RE.sub(
        lambda match: f'<font name="{FONTS["mono"]}">{escape(match.group(1))}</font>',
        escaped,
    )


def flush_paragraph(buffer, story, body_style):
    if not buffer:
        return
    paragraph = " ".join(part.strip() for part in buffer if part.strip())
    if paragraph:
        story.append(Paragraph(inline_markup(paragraph), body_style))
    buffer.clear()


def build_step_panel(step_number: str, step_text: str, *, text_style, width: float):
    badge_style = ParagraphStyle(
        "ManualStepBadgeStyle",
        parent=text_style,
        fontName=FONTS["bold"],
        fontSize=10,
        leading=12,
        textColor=colors.white,
        alignment=TA_CENTER,
        spaceAfter=0,
    )
    panel_style = ParagraphStyle(
        "ManualStepPanelTextStyle",
        parent=text_style,
        fontSize=10.7,
        leading=13.8,
        textColor=colors.HexColor("#0f172a"),
        spaceAfter=0,
    )
    badge = Paragraph(inline_markup(f"Step {step_number}"), badge_style)
    content = Paragraph(inline_markup(step_text), panel_style)
    table = Table(
        [[badge, content]],
        colWidths=[20 * mm, max(width - (20 * mm), 40 * mm)],
        hAlign="CENTER",
    )
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, 0), colors.HexColor("#1d4ed8")),
                ("BACKGROUND", (1, 0), (1, 0), colors.HexColor("#eff6ff")),
                ("TEXTCOLOR", (0, 0), (0, 0), colors.white),
                ("BOX", (0, 0), (-1, -1), 1, colors.HexColor("#bfdbfe")),
                ("INNERGRID", (0, 0), (-1, -1), 1, colors.HexColor("#bfdbfe")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    return table


def build_story_image(image_path: Path, *, max_width: float, max_height: float):
    reader = ImageReader(str(image_path))
    width, height = reader.getSize()
    scale = min(max_width / width, max_height / height, 1.0)
    image = PlatypusImage(
        str(image_path),
        width=width * scale,
        height=height * scale,
    )
    image.hAlign = "CENTER"
    return image


def should_include_toc_heading(text: str, level: int) -> bool:
    label = str(text or "").strip()
    if not label:
        return False
    lowered = label.lower()
    if any(lowered.startswith(term) for term in TOC_SKIP_TERMS):
        return False
    return level == 0


def compact_toc_label(text: str, level: int) -> str:
    label = str(text or "").strip()
    if not label:
        return label
    if level == 0:
        replacements = {
            "2. What The Application Does": "2. Application Overview",
            "2A. Application Parts At A Glance": "2A. Parts At A Glance",
            "3. User Roles And Sign-In": "3. Roles & Sign-In",
            "4. Dashboard Home": "4. Dashboard",
            "5. Members Section": "5. Members",
            "6. Financial Section": "6. Financial",
            "7. RFID Monitoring Section": "7. RFID",
            "7. Security And RFID Section": "7. Security & RFID",
            "8. Documents Section": "8. Documents",
            "9. HOA Form Builder": "9. Form Builder",
            "10. Approvals Section": "10. Approvals",
            "11. Reports And Exports": "11. Reports & Exports",
            "13. Settings And Backups": "13. Settings & Backups",
            "14. Everyday Example Workflows": "14. Example Workflows",
            "16. Why RFID Is Used In This Application": "16. Why RFID Is Used",
        }
        return replacements.get(label, label.replace(" Section", ""))

    return label


def toc_part_for_label(label: str) -> str | None:
    for part_title, prefixes in TOC_PART_GROUPS:
        if any(label.startswith(prefix) for prefix in prefixes):
            return part_title
    return None


class ManualDocTemplate(SimpleDocTemplate):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.toc_entries = []

    def afterFlowable(self, flowable):
        if not isinstance(flowable, Paragraph):
            return
        style_name = getattr(getattr(flowable, "style", None), "name", "")
        if style_name not in {"ManualH1Style", "ManualH2Style"}:
            return
        heading_text = flowable.getPlainText().strip()
        level = 0 if style_name == "ManualH1Style" else 1
        if should_include_toc_heading(heading_text, level):
            self.toc_entries.append((level, compact_toc_label(heading_text, level), self.page))


def dedupe_toc_entries(entries):
    seen = set()
    deduped = []
    for level, label, page in entries:
        key = (level, label, page)
        if key in seen:
            continue
        seen.add(key)
        deduped.append((level, label, page))
    return deduped


def build_compact_toc_table(entries, *, body_style, heading_style):
    items = dedupe_toc_entries(entries)
    if not items:
        return []

    toc_part = ParagraphStyle(
        "ManualCompactTocPart",
        parent=body_style,
        fontName=FONTS["bold"],
        fontSize=11.3,
        leading=13.0,
        textColor=colors.HexColor("#1d4ed8"),
        spaceBefore=0,
        spaceAfter=0,
    )
    toc_major = ParagraphStyle(
        "ManualCompactTocMajor",
        parent=body_style,
        fontName=FONTS["bold"],
        fontSize=10.4,
        leading=12.0,
        textColor=colors.HexColor("#0f172a"),
    )
    toc_page = ParagraphStyle(
        "ManualCompactTocPage",
        parent=body_style,
        fontName=FONTS["bold"],
        fontSize=10.0,
        leading=11.4,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#1e3a8a"),
    )

    table_rows = []
    row_styles = [
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("ALIGN", (0, 0), (0, -1), "LEFT"),
        ("ALIGN", (1, 0), (1, -1), "LEFT"),
    ]
    last_part = None
    rendered_items = []
    for level, label, page in items:
        part_title = toc_part_for_label(label)
        if part_title and part_title != last_part:
            rendered_items.append(("part", part_title, ""))
            last_part = part_title
        rendered_items.append((level, label, page))

    for index, item in enumerate(rendered_items):
        if item[0] == "part":
            _, label, _ = item
            table_rows.append(
                [
                    Paragraph(inline_markup(label), toc_part),
                    Paragraph("", toc_page),
                ]
            )
            row_styles.append(("TOPPADDING", (0, index), (-1, index), 5 if index > 0 else 1))
            row_styles.append(("BOTTOMPADDING", (0, index), (-1, index), 2))
            continue

        level, label, page = item
        label_style = toc_major
        table_rows.append(
            [
                Paragraph(inline_markup(label), label_style),
                Paragraph(str(page), toc_page),
            ]
        )
        row_styles.append(("TOPPADDING", (0, index), (-1, index), 1))
        row_styles.append(("BOTTOMPADDING", (0, index), (-1, index), 2))

    toc_table = Table(
        table_rows,
        colWidths=[146 * mm, 8 * mm],
        hAlign="LEFT",
    )
    toc_table.setStyle(TableStyle(row_styles))
    return [
        Paragraph("Table of Contents", heading_style),
        toc_table,
    ]


def build_story(text: str, *, toc_entries=None):
    styles = getSampleStyleSheet()
    body = ParagraphStyle(
        "ManualBodyStyle",
        parent=styles["BodyText"],
        fontName=FONTS["body"],
        fontSize=10.4,
        leading=14.6,
        spaceAfter=3,
        textColor=colors.HexColor("#1f2937"),
    )
    title_style = ParagraphStyle(
        "ManualTitleStyle",
        parent=styles["Title"],
        fontName=FONTS["bold"],
        fontSize=20,
        leading=24,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#111827"),
        spaceAfter=12,
    )
    cover_title = ParagraphStyle(
        "ManualCoverTitleStyle",
        parent=title_style,
        fontSize=28,
        leading=34,
        spaceAfter=14,
        textColor=colors.HexColor("#0f172a"),
    )
    cover_subtitle = ParagraphStyle(
        "ManualCoverSubtitleStyle",
        parent=body,
        fontName=FONTS["bold"],
        fontSize=14,
        leading=18,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#1d4ed8"),
        spaceAfter=8,
    )
    cover_meta = ParagraphStyle(
        "ManualCoverMetaStyle",
        parent=body,
        fontSize=10.5,
        leading=14,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#4b5563"),
        spaceAfter=4,
    )
    h1 = ParagraphStyle(
        "ManualH1Style",
        parent=styles["Heading1"],
        fontName=FONTS["bold"],
        fontSize=15,
        leading=18,
        textColor=colors.HexColor("#1e3a8a"),
        spaceBefore=6,
        spaceAfter=5,
    )
    h2 = ParagraphStyle(
        "ManualH2Style",
        parent=styles["Heading2"],
        fontName=FONTS["bold"],
        fontSize=12,
        leading=15,
        textColor=colors.HexColor("#1f2937"),
        spaceBefore=4,
        spaceAfter=3,
    )
    bullet = ParagraphStyle(
        "ManualBulletStyle",
        parent=body,
        leftIndent=14,
        firstLineIndent=0,
        bulletIndent=2,
        spaceAfter=2,
    )
    numbered = ParagraphStyle(
        "ManualNumberedStyle",
        parent=body,
        leftIndent=18,
        firstLineIndent=0,
        bulletIndent=4,
        spaceAfter=2,
    )
    toc_heading = ParagraphStyle(
        "ManualTocHeadingStyle",
        parent=h1,
        fontSize=13,
        spaceBefore=6,
        spaceAfter=6,
    )
    image_caption = ParagraphStyle(
        "ManualImageCaptionStyle",
        parent=body,
        fontSize=8.5,
        leading=11,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#6b7280"),
        spaceAfter=5,
    )

    story = []
    paragraph_buffer = []
    title_added = False
    example_mode = False
    available_width = A4[0] - (24 * mm)
    max_image_height = 220 * mm

    for raw_line in text.splitlines():
        stripped = raw_line.strip()

        if not stripped:
            flush_paragraph(paragraph_buffer, story, body)
            if story and not isinstance(story[-1], Spacer):
                story.append(Spacer(1, 1))
            continue

        if stripped.startswith("# "):
            flush_paragraph(paragraph_buffer, story, body)
            if not title_added:
                document_title = stripped[2:].strip()
                story.append(Spacer(1, 52 * mm))
                story.append(Paragraph(inline_markup(document_title), cover_title))
                story.append(Paragraph("Visual Application Manual", cover_subtitle))
                story.append(Paragraph("HOA Manager Dashboard", cover_meta))
                story.append(
                    Paragraph(
                        inline_markup(
                            f"Updated {datetime.now().strftime('%B %d, %Y')}"
                        ),
                        cover_meta,
                    )
                )
                story.append(PageBreak())
                if toc_entries:
                    story.extend(build_compact_toc_table(toc_entries, body_style=body, heading_style=toc_heading))
                    story.append(PageBreak())
                title_added = True
            else:
                story.append(Paragraph(inline_markup(stripped[2:].strip()), title_style))
            continue

        if stripped.startswith("## "):
            flush_paragraph(paragraph_buffer, story, body)
            example_mode = False
            if title_added:
                story.append(PageBreakIfNotEmpty())
            story.append(Paragraph(inline_markup(stripped[3:].strip()), h1))
            continue

        if stripped.startswith("### "):
            flush_paragraph(paragraph_buffer, story, body)
            heading_text = stripped[4:].strip()
            example_mode = "example" in heading_text.lower() or heading_text.lower().startswith("workflow ")
            story.append(Paragraph(inline_markup(heading_text), h2))
            continue

        image_match = IMAGE_RE.match(stripped)
        if image_match:
            flush_paragraph(paragraph_buffer, story, body)
            caption_text = image_match.group(1).strip()
            relative_path = image_match.group(2).strip()
            image_path = (MD_PATH.parent / relative_path).resolve()
            if image_path.exists():
                image_max_width = available_width
                image_max_height = max_image_height
                lowered_caption = caption_text.lower()
                lowered_name = image_path.name.lower()
                if lowered_name == "07-documents-library.png" and "workflow c steps" in lowered_caption:
                    image_max_width = available_width * 0.82
                    image_max_height = 132 * mm
                elif "-step-" in lowered_name:
                    image_max_width = available_width * 0.84
                    image_max_height = 94 * mm
                elif lowered_name in {"05f-payment-plan-output.png", "05g-rental-output.png"}:
                    image_max_width = available_width * 0.58
                    image_max_height = 92 * mm
                elif "-output" in lowered_name:
                    image_max_width = available_width * 0.70
                    image_max_height = 104 * mm
                elif "focused" in lowered_caption or "-focus" in lowered_name:
                    image_max_width = available_width * 0.68
                    image_max_height = 100 * mm
                elif "diagram" in lowered_caption or "-diagram" in lowered_name or "flow" in lowered_caption:
                    image_max_width = available_width * 0.72
                    image_max_height = 110 * mm
                story.append(
                    build_story_image(
                        image_path,
                        max_width=image_max_width,
                        max_height=image_max_height,
                    )
                )
                if "-step-" in lowered_name:
                    story.append(Spacer(1, 2))
                elif caption_text:
                    story.append(Paragraph(inline_markup(caption_text), image_caption))
                else:
                    story.append(Spacer(1, 4))
            else:
                story.append(
                    Paragraph(
                        inline_markup(f"[Missing image: {relative_path}]"),
                        image_caption,
                    )
                )
            continue

        if stripped.startswith("- "):
            flush_paragraph(paragraph_buffer, story, body)
            story.append(
                Paragraph(
                    inline_markup(stripped[2:].strip()),
                    bullet,
                    bulletText=FONTS["bullet"],
                )
            )
            continue

        numbered_match = re.match(r"^(\d+)\.\s+(.*)$", stripped)
        if numbered_match:
            flush_paragraph(paragraph_buffer, story, body)
            if example_mode:
                story.append(
                    build_step_panel(
                        numbered_match.group(1).strip(),
                        numbered_match.group(2).strip(),
                        text_style=body,
                        width=available_width * 0.84,
                    )
                )
                story.append(Spacer(1, 2))
            else:
                story.append(
                    Paragraph(
                        inline_markup(numbered_match.group(2).strip()),
                        numbered,
                        bulletText=f"{numbered_match.group(1)}.",
                    )
                )
            continue

        paragraph_buffer.append(stripped)

    flush_paragraph(paragraph_buffer, story, body)
    return story


def add_page_number(canvas, doc):
    canvas.saveState()
    canvas.setFont(FONTS["body"], 9)
    canvas.setFillColor(colors.HexColor("#6b7280"))
    canvas.drawRightString(doc.pagesize[0] - 18 * mm, 12 * mm, str(doc.page))
    canvas.restoreState()


def main():
    text = MD_PATH.read_text(encoding="utf-8")
    output_path = Path(os.getenv("MANUAL_PDF_OUTPUT", str(PDF_PATH))).resolve()
    doc_title = "HOA Manager Application Manual"
    for raw_line in text.splitlines():
        stripped = raw_line.strip()
        if stripped.startswith("# "):
            doc_title = stripped[2:].strip() or doc_title
            break
    pass_one_buffer = io.BytesIO()
    first_pass_story = build_story(text, toc_entries=None)
    first_pass_doc = ManualDocTemplate(
        pass_one_buffer,
        pagesize=A4,
        leftMargin=12 * mm,
        rightMargin=12 * mm,
        topMargin=14 * mm,
        bottomMargin=14 * mm,
        title=doc_title,
        author="Codex",
    )
    first_pass_doc.build(first_pass_story, onFirstPage=add_page_number, onLaterPages=add_page_number)
    toc_entries = [
        (level, label, page + 1)
        for level, label, page in dedupe_toc_entries(first_pass_doc.toc_entries)
    ]

    story = build_story(text, toc_entries=toc_entries)
    doc = ManualDocTemplate(
        str(output_path),
        pagesize=A4,
        leftMargin=12 * mm,
        rightMargin=12 * mm,
        topMargin=14 * mm,
        bottomMargin=14 * mm,
        title=doc_title,
        author="Codex",
    )
    doc.build(story, onFirstPage=add_page_number, onLaterPages=add_page_number)
    print(output_path)


if __name__ == "__main__":
    main()
