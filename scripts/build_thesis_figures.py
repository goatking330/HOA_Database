import math
import sqlite3
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps


BASE_DIR = Path(__file__).resolve().parent.parent
FIGURE_DIR = BASE_DIR / "docs" / "thesis_figures"
SCREENSHOT_DIR = BASE_DIR / "docs" / "manual_assets" / "screenshots"
DB_PATH = BASE_DIR / "db" / "DB_V1.db"

PAGE_W = 1800
PAGE_H = 1100
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
GRAY_DARK = (60, 60, 60)
GRAY = (140, 140, 140)
GRAY_LIGHT = (225, 225, 225)
BAR_COLORS = [
    (60, 60, 60),
    (95, 95, 95),
    (130, 130, 130),
    (165, 165, 165),
    (200, 200, 200),
]


def load_font(size=34, bold=False):
    candidates = []
    if bold:
        candidates.extend(
            [
                Path("C:/Windows/Fonts/arialbd.ttf"),
                Path("C:/Windows/Fonts/Arialbd.ttf"),
            ]
        )
    candidates.extend(
        [
            Path("C:/Windows/Fonts/arial.ttf"),
            Path("C:/Windows/Fonts/Arial.ttf"),
        ]
    )
    for path in candidates:
        if path.exists():
            return ImageFont.truetype(str(path), size=size)
    return ImageFont.load_default()


FONT_TITLE = load_font(40, bold=True)
FONT_SUBTITLE = load_font(30, bold=True)
FONT_BODY = load_font(28, bold=False)
FONT_SMALL = load_font(24, bold=False)


def new_canvas(title, subtitle=None):
    image = Image.new("RGB", (PAGE_W, PAGE_H), WHITE)
    draw = ImageDraw.Draw(image)
    draw.text((PAGE_W / 2, 50), title, font=FONT_TITLE, fill=BLACK, anchor="ma")
    if subtitle:
        draw.text((PAGE_W / 2, 100), subtitle, font=FONT_SMALL, fill=GRAY_DARK, anchor="ma")
    return image, draw


def wrap_text(draw, text, font, max_width):
    words = text.split()
    lines = []
    current = ""
    for word in words:
        candidate = word if not current else f"{current} {word}"
        if draw.textlength(candidate, font=font) <= max_width:
            current = candidate
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def draw_box(draw, box, title, body_lines=None, fill=GRAY_LIGHT):
    x0, y0, x1, y1 = box
    draw.rounded_rectangle(box, radius=18, fill=fill, outline=BLACK, width=3)
    draw.text(((x0 + x1) / 2, y0 + 28), title, font=FONT_SUBTITLE, fill=BLACK, anchor="ma")
    if body_lines:
        current_y = y0 + 90
        text_width = (x1 - x0) - 40
        for line in body_lines:
            wrapped = wrap_text(draw, line, FONT_BODY, text_width)
            for subline in wrapped:
                draw.text(((x0 + x1) / 2, current_y), subline, font=FONT_BODY, fill=BLACK, anchor="ma")
                current_y += 42


def draw_arrow(draw, start, end, width=5):
    draw.line([start, end], fill=BLACK, width=width)
    angle = math.atan2(end[1] - start[1], end[0] - start[0])
    arrow_len = 18
    left = (
        end[0] - arrow_len * math.cos(angle - math.pi / 6),
        end[1] - arrow_len * math.sin(angle - math.pi / 6),
    )
    right = (
        end[0] - arrow_len * math.cos(angle + math.pi / 6),
        end[1] - arrow_len * math.sin(angle + math.pi / 6),
    )
    draw.polygon([end, left, right], fill=BLACK)


def draw_label(draw, xy, text):
    draw.text(xy, text, font=FONT_SMALL, fill=BLACK, anchor="ma")


def save(image, name):
    FIGURE_DIR.mkdir(parents=True, exist_ok=True)
    image.save(FIGURE_DIR / name)


def build_figure_1_1():
    image, draw = new_canvas("Input-Process-Output Conceptual Framework")
    draw_box(
        draw,
        (120, 260, 520, 780),
        "INPUT",
        [
            "Administrator credentials",
            "Member and finance records",
            "RFID scans and uploaded files",
            "Settings and approval remarks",
        ],
    )
    draw_box(
        draw,
        (700, 230, 1100, 810),
        "PROCESS",
        [
            "Authentication and validation",
            "RFID event logging",
            "Financial computation",
            "Document routing and approval handling",
            "Report generation and backup creation",
        ],
    )
    draw_box(
        draw,
        (1280, 260, 1680, 780),
        "OUTPUT",
        [
            "Updated records and logs",
            "Generated permit and form PDFs",
            "Approval history and delivery logs",
            "Reports, exports, and backups",
        ],
    )
    draw_arrow(draw, (520, 520), (700, 520))
    draw_arrow(draw, (1100, 520), (1280, 520))
    save(image, "figure_1_1_conceptual_framework.png")


def build_figure_3_1():
    image, draw = new_canvas("High-Level System Perspective")
    draw_box(draw, (190, 180, 640, 340), "USERS", ["Superadmin, Staff, and Approver"])
    draw_box(draw, (190, 430, 640, 590), "BROWSER DASHBOARD", ["HTML, CSS, and JavaScript interface"])
    draw_box(
        draw,
        (680, 330, 1210, 690),
        "FLASK APPLICATION SERVICES",
        [
            "Authentication, members, finance",
            "RFID, documents, approvals",
            "Reports, admin center, settings",
        ],
    )
    draw_box(
        draw,
        (1250, 180, 1650, 380),
        "CONNECTED RFID READER",
        ["Windows USB HID device", "For enrollment, access, and attendance"],
    )
    draw_box(
        draw,
        (1250, 500, 1650, 820),
        "DATA AND OUTPUT LAYER",
        ["SQLite or MySQL database", "Uploaded files and PDFs", "Excel exports and backups"],
    )
    draw_arrow(draw, (415, 340), (415, 430))
    draw_arrow(draw, (640, 510), (680, 510))
    draw_arrow(draw, (1210, 400), (1250, 320))
    draw_arrow(draw, (1210, 620), (1250, 620))
    save(image, "figure_3_1_system_perspective.png")


def build_figure_4_1():
    image, draw = new_canvas("Existing Manual or Semi-Manual Workflow")
    draw_box(draw, (120, 210, 470, 360), "REQUESTS", ["Resident forms, permits, and payments"])
    draw_box(draw, (120, 470, 470, 620), "HOA STAFF ENCODING", ["Manual recording and follow-up"])
    draw_box(draw, (620, 160, 980, 320), "SPREADSHEETS", ["Member and finance logs"])
    draw_box(draw, (620, 380, 980, 540), "PAPER FILES", ["Signed forms and attachments"])
    draw_box(draw, (620, 600, 980, 760), "MANUAL LOGS", ["Security and attendance entries"])
    draw_box(draw, (1160, 380, 1560, 540), "MANUAL VERIFICATION", ["Cross-checks, reminders, and approvals"])
    draw_box(draw, (1160, 690, 1560, 850), "OUTPUTS", ["Permits, summaries, and delayed status updates"])
    draw_arrow(draw, (295, 360), (295, 470))
    draw_arrow(draw, (470, 545), (620, 240))
    draw_arrow(draw, (470, 545), (620, 460))
    draw_arrow(draw, (470, 545), (620, 680))
    draw_arrow(draw, (980, 240), (1160, 430))
    draw_arrow(draw, (980, 460), (1160, 460))
    draw_arrow(draw, (980, 680), (1160, 490))
    draw_arrow(draw, (1360, 540), (1360, 690))
    save(image, "figure_4_1_existing_workflow.png")


def build_figure_4_2():
    image, draw = new_canvas("Proposed System Data Flow")
    draw_box(draw, (120, 240, 460, 430), "USERS", ["Superadmin, Staff, and Approver"])
    draw_box(draw, (120, 610, 460, 800), "RFID READER", ["UID capture for cards and attendance"])
    draw_box(draw, (590, 380, 1010, 590), "BROWSER DASHBOARD", ["Unified HOA operations interface"])
    draw_box(
        draw,
        (1100, 250, 1560, 560),
        "APPLICATION LAYER",
        [
            "Auth, members, finance, RFID",
            "Documents, approvals, reports, settings",
        ],
    )
    draw_box(draw, (1100, 660, 1560, 920), "DATABASE AND OUTPUTS", ["SQLite or MySQL", "Files, PDFs, exports, and backups"])
    draw_arrow(draw, (460, 335), (590, 430))
    draw_arrow(draw, (460, 705), (590, 540))
    draw_arrow(draw, (1010, 485), (1100, 405))
    draw_arrow(draw, (1330, 560), (1330, 660))
    save(image, "figure_4_2_proposed_system_data_flow.png")


def build_figure_4_3():
    image, draw = new_canvas("Actor and Use Case Summary")
    actors = [
        ("SUPERADMIN", 230),
        ("STAFF", 500),
        ("APPROVER", 770),
    ]
    for label, y in actors:
        draw.ellipse((120, y - 30, 180, y + 30), outline=BLACK, width=3)
        draw.line((150, y + 30, 150, y + 110), fill=BLACK, width=3)
        draw.line((115, y + 60, 185, y + 60), fill=BLACK, width=3)
        draw.line((150, y + 110, 115, y + 170), fill=BLACK, width=3)
        draw.line((150, y + 110, 185, y + 170), fill=BLACK, width=3)
        draw.text((230, y + 70), label, font=FONT_BODY, fill=BLACK, anchor="ma")

    use_cases = [
        ("Authenticate administrator", 170),
        ("Manage members and finance", 320),
        ("Assign RFID cards and log events", 470),
        ("Process documents and approvals", 620),
        ("Generate reports and backups", 770),
    ]
    for text, y in use_cases:
        box = (700, y, 1450, y + 90)
        draw.rounded_rectangle(box, radius=40, outline=BLACK, width=3, fill=GRAY_LIGHT)
        draw.text(((box[0] + box[2]) / 2, y + 45), text, font=FONT_BODY, fill=BLACK, anchor="ma")

    for _, ay in actors:
        start = (270, ay + 70)
        for _, uy in use_cases:
            draw.line([start, (700, uy + 45)], fill=GRAY, width=2)

    save(image, "figure_4_3_actor_use_case_summary.png")


def query_counts():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    data = {
        "document_status": [(row["status"], row["count"]) for row in cur.execute("SELECT status, COUNT(*) AS count FROM documents GROUP BY status ORDER BY status")],
        "access_logs": [(row["access_type"], row["count"]) for row in cur.execute("SELECT access_type, COUNT(*) AS count FROM access_logs GROUP BY access_type ORDER BY access_type")],
        "implementation_snapshot": [
            ("Members", cur.execute("SELECT COUNT(*) FROM members").fetchone()[0]),
            ("Documents", cur.execute("SELECT COUNT(*) FROM documents").fetchone()[0]),
            ("Contributions", cur.execute("SELECT COUNT(*) FROM contributions").fetchone()[0]),
            ("Approvals", cur.execute("SELECT COUNT(*) FROM approvals").fetchone()[0]),
            ("Transactions", cur.execute("SELECT COUNT(*) FROM transactions").fetchone()[0]),
            ("Access Logs", cur.execute("SELECT COUNT(*) FROM access_logs").fetchone()[0]),
        ],
    }
    conn.close()
    return data


def draw_bar_chart(title, subtitle, labels, values, name):
    image, draw = new_canvas(title, subtitle)
    margin_left = 210
    margin_bottom = 180
    margin_top = 210
    margin_right = 120
    chart_w = PAGE_W - margin_left - margin_right
    chart_h = PAGE_H - margin_top - margin_bottom
    x0 = margin_left
    y0 = PAGE_H - margin_bottom
    draw.line((x0, margin_top, x0, y0), fill=BLACK, width=4)
    draw.line((x0, y0, x0 + chart_w, y0), fill=BLACK, width=4)

    max_value = max(values) if values else 1
    step = max(1, math.ceil(max_value / 5))
    y_scale_max = step * 5
    for i in range(6):
        value = step * i
        y = y0 - (chart_h * value / y_scale_max)
        draw.line((x0 - 10, y, x0 + chart_w, y), fill=GRAY_LIGHT if i else BLACK, width=2)
        draw.text((x0 - 20, y), str(value), font=FONT_SMALL, fill=BLACK, anchor="rm")

    bar_space = chart_w / max(1, len(labels))
    bar_width = min(110, bar_space * 0.55)
    for idx, (label, value) in enumerate(zip(labels, values)):
        cx = x0 + bar_space * (idx + 0.5)
        bar_h = chart_h * value / y_scale_max
        draw.rectangle((cx - bar_width / 2, y0 - bar_h, cx + bar_width / 2, y0), fill=BAR_COLORS[idx % len(BAR_COLORS)], outline=BLACK, width=2)
        draw.text((cx, y0 - bar_h - 12), str(value), font=FONT_SMALL, fill=BLACK, anchor="ms")
        wrapped = wrap_text(draw, label, FONT_SMALL, int(bar_space - 10))
        ty = y0 + 18
        for line in wrapped:
            draw.text((cx, ty), line, font=FONT_SMALL, fill=BLACK, anchor="ma")
            ty += 28
    save(image, name)


def grayscale_screenshot(source_name, target_name):
    src = SCREENSHOT_DIR / source_name
    if not src.exists():
        return
    image = Image.open(src).convert("L").convert("RGB")
    image = ImageOps.expand(image, border=4, fill=BLACK)
    max_size = (1600, 980)
    image.thumbnail(max_size)
    canvas = Image.new("RGB", (1700, 1100), WHITE)
    x = (canvas.width - image.width) // 2
    y = (canvas.height - image.height) // 2
    canvas.paste(image, (x, y))
    save(canvas, target_name)


def main():
    build_figure_1_1()
    build_figure_3_1()
    build_figure_4_1()
    build_figure_4_2()
    build_figure_4_3()

    grayscale_screenshot("03-members-directory.png", "figure_4_4_members_directory.png")
    grayscale_screenshot("05-financial-operations.png", "figure_4_5_financial_operations.png")
    grayscale_screenshot("06-security-rfid.png", "figure_4_6_security_rfid.png")
    grayscale_screenshot("07-documents-library.png", "figure_4_7_documents_permit_processing.png")
    grayscale_screenshot("08-form-builder.png", "figure_4_8_form_builder.png")
    grayscale_screenshot("09-approvals-queue.png", "figure_4_9_approvals_queue.png")
    grayscale_screenshot("10-reports-center.png", "figure_4_10_reports_center.png")
    grayscale_screenshot("11-admin-center.png", "figure_4_11_admin_center.png")
    grayscale_screenshot("12-settings-backups.png", "figure_4_12_settings_backups.png")

    counts = query_counts()
    doc_labels, doc_values = zip(*counts["document_status"])
    draw_bar_chart(
        "Document Status Distribution",
        "Distribution based on current implemented dataset",
        list(doc_labels),
        list(doc_values),
        "figure_4_13_document_status_distribution.png",
    )
    access_labels, access_values = zip(*counts["access_logs"])
    draw_bar_chart(
        "Access Log Distribution",
        "Entry and exit records in the current implementation snapshot",
        list(access_labels),
        list(access_values),
        "figure_4_14_access_log_distribution.png",
    )
    snap_labels, snap_values = zip(*counts["implementation_snapshot"])
    draw_bar_chart(
        "Implementation Record Snapshot",
        "Selected record counts from the active demonstration database",
        list(snap_labels),
        list(snap_values),
        "figure_4_15_implementation_record_snapshot.png",
    )
    print(f"Generated figures in {FIGURE_DIR}")


if __name__ == "__main__":
    main()
