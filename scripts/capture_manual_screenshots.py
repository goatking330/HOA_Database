from __future__ import annotations

import io
import os
import shutil
import sqlite3
import subprocess
import sys
import textwrap
import time
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

import bcrypt
import fitz
from PIL import Image, ImageChops, ImageDraw, ImageFont
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait


BASE_DIR = Path(__file__).resolve().parents[1]
SOURCE_DB_PATH = BASE_DIR / "db" / "DB_V1.db"
ASSET_DIR = BASE_DIR / "docs" / "manual_assets"
SCREENSHOT_DIR = ASSET_DIR / "screenshots"
TEMP_DIR = ASSET_DIR / ".capture"
TEMP_DB_PATH = TEMP_DIR / "manual_capture.db"
PORT = 5077
BASE_URL = f"http://127.0.0.1:{PORT}"
SERVER_START_TIMEOUT = 45
PASSWORD = "ManualDemo123!"
CANVAS_BG = "#f8fafc"
CARD_BG = "#ffffff"
CARD_BORDER = "#dbeafe"
LABEL_BG = "#1d4ed8"
LABEL_TEXT = "#ffffff"
TITLE_TEXT = "#0f172a"
SUBTITLE_TEXT = "#475569"
SECTION_TEXT = "#1e293b"
CANVAS_PADDING = 28
PANEL_PADDING = 18
PANEL_GAP = 20
LABEL_HEIGHT = 34
TITLE_GAP = 18

BROWSERS = [
    (
        "chrome",
        Path("C:/Program Files/Google/Chrome/Application/chrome.exe"),
    ),
    (
        "edge",
        Path("C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"),
    ),
]

FONT_DIR = Path("C:/Windows/Fonts")
PIL_FONT_FILES = {
    "body": FONT_DIR / "arial.ttf",
    "bold": FONT_DIR / "arialbd.ttf",
}

SCREENSHOTS = [
    ("01-auth-portal.png", "auth", "Admin Portal Login and Registration"),
    ("01b-sign-in-diagram.png", "auth", "Sign In Process Diagram"),
    ("01c-sign-in-example-filled.png", "auth", "Sign In Filled Example"),
    ("02-dashboard-home.png", "dashboard", "Dashboard Home Overview"),
    ("02b-dashboard-output.png", "dashboard", "Dashboard Output"),
    ("02c-dashboard-review-diagram.png", "dashboard", "Dashboard Review Diagram"),
    ("03-members-directory.png", "members", "Members Directory"),
    ("04-add-member-modal.png", "add_member", "Add Member Form"),
    ("04b-member-added-output.png", "member_output", "Member Added Output"),
    ("04c-add-member-diagram.png", "member_output", "Add Member Process Diagram"),
    ("05-financial-operations.png", "financial", "Financial Operations"),
    ("05b-financial-output.png", "financial_output", "Monthly Due Output"),
    ("05c-post-payment-diagram.png", "financial_diagram", "Post Payment Process Diagram"),
    ("05d-post-payment-output.png", "financial_post_payment_output", "Post Payment Output"),
    ("05e-transaction-output.png", "financial_transaction_output", "Transaction Output"),
    ("05f-payment-plan-output.png", "financial_plan_output", "Payment Plan Output"),
    ("05g-rental-output.png", "financial_rental_output", "Rental Output"),
    ("05h-standing-output.png", "financial_standing_output", "Member Standing Output"),
    ("06-security-rfid.png", "security", "Security and RFID Monitoring"),
    ("06b-rfid-enrollment-output.png", "rfid_output", "RFID Enrollment Output"),
    ("06c-security-activity-output.png", "security_activity_output", "Security Activity Output"),
    ("06d-rfid-overview-diagram.png", "rfid_diagram", "RFID Overview Diagram"),
    ("06e-rfid-enrollment-flow.png", "rfid_diagram", "RFID Enrollment Flow"),
    ("06f-rfid-attendance-flow.png", "rfid_diagram", "RFID Attendance Flow"),
    ("06g-rfid-access-flow.png", "rfid_diagram", "RFID Access Flow"),
    ("06h-rfid-benefits-diagram.png", "rfid_diagram", "RFID Benefits Diagram"),
    ("07-documents-library.png", "documents", "Document Library and Upload Tools"),
    ("07b-documents-output.png", "documents_output", "Documents Example Output"),
    ("07c-document-upload-diagram.png", "documents_output", "Document Upload Diagram"),
    ("07d-work-permit-process-diagram.png", "documents_output", "Work Permit Process Diagram"),
    ("08-form-builder.png", "builder", "HOA Form Builder"),
    ("08b-form-builder-output.png", "builder_output", "Form Builder Output"),
    ("08h-form-builder-diagram.png", "builder_output", "Form Builder Diagram"),
    ("08c-complaint-pdf-output.png", "builder_pdf_output", "Complaint Form PDF Output"),
    ("08d-work-permit-pdf-output.png", "builder_pdf_output", "Work Permit PDF Output"),
    ("08e-consbond-pdf-output.png", "builder_pdf_output", "ConsBond PDF Output"),
    ("08f-gate-pass-pdf-output.png", "builder_pdf_output", "Gate Pass PDF Output"),
    ("08g-parking-rental-pdf-output.png", "builder_pdf_output", "Parking Rental PDF Output"),
    ("09-approvals-queue.png", "approvals", "Pending Approvals"),
    ("09b-approvals-output.png", "approvals_output", "Approvals Output"),
    ("09c-approvals-diagram.png", "approvals_output", "Approvals Diagram"),
    ("10-reports-center.png", "reports", "Reports and Exports"),
    ("10b-reports-diagram.png", "reports", "Reports Diagram"),
    ("10c-reports-output.png", "reports", "Reports Output"),
    ("11-admin-center.png", "admin_center", "Admin Center"),
    ("11b-admin-center-output.png", "admin_center_output", "Admin Center Output"),
    ("11c-admin-create-diagram.png", "admin_center_output", "Admin Create Diagram"),
    ("11d-admin-rfid-diagram.png", "admin_center_output", "Admin RFID Diagram"),
    ("12-settings-backups.png", "settings", "Settings and Backups"),
    ("12b-settings-output.png", "settings_output", "Settings Output"),
    ("12c-backup-diagram.png", "settings_output", "Backup Diagram"),
    ("14a-workflow-a-steps.png", "workflow", "Workflow A Step Panels"),
    ("14c-workflow-c-steps.png", "workflow", "Workflow C Step Panels"),
    ("14d-workflow-d-steps.png", "workflow", "Workflow D Step Panels"),
]


def ensure_directories() -> None:
    SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
    TEMP_DIR.mkdir(parents=True, exist_ok=True)


def reset_temp_db() -> None:
    if not SOURCE_DB_PATH.exists():
        raise FileNotFoundError(f"Source database not found: {SOURCE_DB_PATH}")
    shutil.copy2(SOURCE_DB_PATH, TEMP_DB_PATH)


def upsert_admin(conn: sqlite3.Connection, *, full_name: str, username: str, role: str) -> int:
    password_hash = bcrypt.hashpw(PASSWORD.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
    row = conn.execute(
        "SELECT admin_id FROM admins WHERE username = ?",
        (username,),
    ).fetchone()
    if row:
        admin_id = int(row[0])
        conn.execute(
            "UPDATE admins SET full_name = ?, password_hash = ?, role = ?, is_active = 1 WHERE admin_id = ?",
            (full_name, password_hash, role, admin_id),
        )
        return admin_id

    cursor = conn.execute(
        "INSERT INTO admins (full_name, username, password_hash, role, is_active) VALUES (?, ?, ?, ?, 1)",
        (full_name, username, password_hash, role),
    )
    return int(cursor.lastrowid)


def seed_demo_data() -> dict[str, str]:
    conn = sqlite3.connect(TEMP_DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        superadmin_id = upsert_admin(
            conn,
            full_name="Manual Superadmin",
            username="manual_superadmin",
            role="superadmin",
        )
        upsert_admin(
            conn,
            full_name="Manual Staff",
            username="manual_staff",
            role="staff",
        )
        approver_id = upsert_admin(
            conn,
            full_name="Manual Approver",
            username="manual_approver",
            role="approver",
        )

        member_row = conn.execute(
            "SELECT member_id FROM members ORDER BY member_id ASC LIMIT 1"
        ).fetchone()
        item_row = conn.execute(
            "SELECT item_id, item_name, category, unit_price FROM rentable_items "
            "WHERE COALESCE(is_active, 1) = 1 "
            "ORDER BY CASE WHEN LOWER(item_name) LIKE '%clubhouse%' THEN 0 ELSE 1 END, item_id ASC "
            "LIMIT 1"
        ).fetchone()

        if member_row and conn.execute("SELECT COUNT(*) FROM payment_plans").fetchone()[0] == 0:
            member_id = int(member_row[0])
            total_amount = 4500.0
            installments_count = 3
            installment_amount = round(total_amount / installments_count, 2)
            cursor = conn.execute(
                "INSERT INTO payment_plans "
                "(member_id, title, total_amount, installment_amount, installments_count, start_month, status, created_by) "
                "VALUES (?, ?, ?, ?, ?, ?, 'active', ?)",
                (
                    member_id,
                    "Manual Demo Balance Plan",
                    total_amount,
                    installment_amount,
                    installments_count,
                    "2026-03",
                    superadmin_id,
                ),
            )
            plan_id = int(cursor.lastrowid)
            installments = [
                ("2026-03", installment_amount, installment_amount, "paid"),
                ("2026-04", installment_amount, 0.0, "pending"),
                ("2026-05", installment_amount, 0.0, "pending"),
            ]
            for due_month, amount_due, amount_paid, status in installments:
                conn.execute(
                    "INSERT INTO payment_plan_installments "
                    "(plan_id, due_month, amount_due, amount_paid, status) "
                    "VALUES (?, ?, ?, ?, ?)",
                    (plan_id, due_month, amount_due, amount_paid, status),
                )

        if member_row and item_row and conn.execute("SELECT COUNT(*) FROM rental_orders").fetchone()[0] == 0:
            member_id = int(member_row[0])
            item_id = int(item_row[0])
            unit_price = float(item_row[3] or 0)
            total_amount = round(unit_price * 2, 2)
            conn.execute(
                "INSERT INTO rental_orders "
                "(member_id, item_id, quantity, unit_price, total_amount, paid_amount, status, rental_start, rental_end, notes, created_by) "
                "VALUES (?, ?, ?, ?, ?, ?, 'pending', ?, ?, ?, ?)",
                (
                    member_id,
                    item_id,
                    2,
                    unit_price,
                    total_amount,
                    round(unit_price, 2),
                    "2026-03-25 09:00:00",
                    "2026-03-25 13:00:00",
                    "Manual capture demo rental order.",
                    superadmin_id,
                ),
            )

        if conn.execute("SELECT COUNT(*) FROM dashboard_messages").fetchone()[0] == 0:
            conn.execute(
                "INSERT INTO dashboard_messages "
                "(recipient_admin_id, title, body, link_path, message_type, is_read, created_by) "
                "VALUES (?, ?, ?, ?, 'general', 0, ?)",
                (
                    approver_id,
                    "Manual Review Reminder",
                    "This message is seeded for the visual manual screenshots.",
                    "/approvals",
                    superadmin_id,
                ),
            )

        conn.commit()
    finally:
        conn.close()

    return {
        "superadmin_username": "manual_superadmin",
        "approver_username": "manual_approver",
        "password": PASSWORD,
    }


def start_server() -> subprocess.Popen[str]:
    env = os.environ.copy()
    env["FLASK_DEBUG"] = "1"
    env["JWT_SECRET_KEY"] = "manual-capture-secret"
    env["HOA_DB_PATH"] = str(TEMP_DB_PATH)
    env["HOA_SECURE_COOKIES"] = "0"
    env["PYTHONUTF8"] = "1"
    command = [
        sys.executable,
        "-c",
        (
            "import app; "
            f"app.app.run(host='127.0.0.1', port={PORT}, debug=False, use_reloader=False)"
        ),
    ]
    creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    return subprocess.Popen(
        command,
        cwd=str(BASE_DIR),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        creationflags=creationflags,
    )


def wait_for_server(process: subprocess.Popen[str]) -> None:
    deadline = time.time() + SERVER_START_TIMEOUT
    while time.time() < deadline:
        if process.poll() is not None:
            output = process.stdout.read() if process.stdout else ""
            raise RuntimeError(f"Manual capture server exited early.\n{output}")
        try:
            with urllib.request.urlopen(f"{BASE_URL}/auth", timeout=2):
                return
        except (urllib.error.URLError, TimeoutError):
            time.sleep(0.5)
    raise TimeoutError("Timed out waiting for the manual capture server to start.")


def build_driver() -> webdriver.Remote:
    errors: list[str] = []
    for browser_name, binary_path in BROWSERS:
        if not binary_path.exists():
            errors.append(f"{browser_name}: binary not found at {binary_path}")
            continue
        try:
            if browser_name == "chrome":
                options = webdriver.ChromeOptions()
                options.binary_location = str(binary_path)
                options.add_argument("--headless=new")
                options.add_argument("--disable-gpu")
                options.add_argument("--window-size=1600,2200")
                options.add_argument("--hide-scrollbars")
                options.add_argument("--force-device-scale-factor=1")
                driver = webdriver.Chrome(options=options)
            else:
                options = webdriver.EdgeOptions()
                options.binary_location = str(binary_path)
                options.add_argument("--headless=new")
                options.add_argument("--disable-gpu")
                options.add_argument("--window-size=1600,2200")
                options.add_argument("--hide-scrollbars")
                options.add_argument("--force-device-scale-factor=1")
                driver = webdriver.Edge(options=options)
            driver.set_window_size(1600, 2200)
            return driver
        except Exception as exc:  # pragma: no cover - environment-dependent
            errors.append(f"{browser_name}: {exc}")
    raise RuntimeError("Unable to create a headless browser.\n" + "\n".join(errors))


def wait_for_visible_section(driver: webdriver.Remote, section_id: str, timeout: int = 20):
    wait = WebDriverWait(driver, timeout)

    def _section_ready(_driver):
        element = _driver.find_element(By.ID, section_id)
        return element if "hidden" not in (element.get_attribute("class") or "") else False

    return wait.until(_section_ready)


def capture_element(driver: webdriver.Remote, element, file_name: str) -> None:
    target_path = SCREENSHOT_DIR / file_name
    driver.execute_script("arguments[0].scrollIntoView({block: 'start'});", element)
    time.sleep(0.5)
    element.screenshot(str(target_path))


def get_pil_font(size: int, *, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    key = "bold" if bold else "body"
    font_path = PIL_FONT_FILES[key]
    if font_path.exists():
        return ImageFont.truetype(str(font_path), size=size)
    return ImageFont.load_default()


def element_to_image(driver: webdriver.Remote, element) -> Image.Image:
    driver.execute_script("arguments[0].scrollIntoView({block: 'start'});", element)
    time.sleep(0.35)
    return Image.open(io.BytesIO(element.screenshot_as_png)).convert("RGB")


def pad_image(
    image: Image.Image,
    *,
    padding: int = 14,
    background: tuple[int, int, int] = (255, 255, 255),
    border_color: str = "#d1d5db",
) -> Image.Image:
    canvas = Image.new(
        "RGB",
        (image.width + (padding * 2), image.height + (padding * 2)),
        background,
    )
    canvas.paste(image, (padding, padding))
    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle(
        (1, 1, canvas.width - 2, canvas.height - 2),
        radius=14,
        outline=border_color,
        width=2,
    )
    return canvas


def combine_images(
    images: list[Image.Image],
    *,
    direction: str = "horizontal",
    gap: int = 14,
    background: tuple[int, int, int] = (255, 255, 255),
) -> Image.Image:
    if not images:
        raise ValueError("At least one image is required.")
    if len(images) == 1:
        return images[0]

    if direction == "vertical":
        width = max(image.width for image in images)
        height = sum(image.height for image in images) + (gap * (len(images) - 1))
        canvas = Image.new("RGB", (width, height), background)
        y = 0
        for image in images:
            x = int((width - image.width) / 2)
            canvas.paste(image, (x, y))
            y += image.height + gap
        return canvas

    width = sum(image.width for image in images) + (gap * (len(images) - 1))
    height = max(image.height for image in images)
    canvas = Image.new("RGB", (width, height), background)
    x = 0
    for image in images:
        y = int((height - image.height) / 2)
        canvas.paste(image, (x, y))
        x += image.width + gap
    return canvas


def element_snippet(driver: webdriver.Remote, element, *, padding: int = 14) -> Image.Image:
    return pad_image(
        trim_panel_whitespace(element_to_image(driver, element), bottom_padding=8),
        padding=padding,
    )


def snippet_by_id(driver: webdriver.Remote, element_id: str, *, padding: int = 14) -> Image.Image:
    return element_snippet(driver, driver.find_element(By.ID, element_id), padding=padding)


def save_step_sequence(prefix: str, panels: list[tuple[str, Image.Image]]) -> None:
    for index, (_label, image) in enumerate(panels, start=1):
        image.save(SCREENSHOT_DIR / f"{prefix}-step-{index}.png")


def get_element_rect(driver: webdriver.Remote, element) -> dict[str, float]:
    return driver.execute_script(
        """
        const rect = arguments[0].getBoundingClientRect();
        return {
            left: rect.left,
            top: rect.top,
            width: rect.width,
            height: rect.height,
        };
        """,
        element,
    )


def clamp(value: float, lower: float, upper: float) -> float:
    return max(lower, min(value, upper))


def annotate_panel_image(
    panel_image: Image.Image,
    panel_rect: dict[str, float],
    target_rects: list[dict[str, float]],
    *,
    callout_text: str | None = None,
) -> Image.Image:
    annotated = panel_image.convert("RGBA")
    overlay = Image.new("RGBA", annotated.size, (255, 255, 255, 0))
    draw = ImageDraw.Draw(overlay)
    scale_x = annotated.width / max(panel_rect["width"], 1)
    scale_y = annotated.height / max(panel_rect["height"], 1)

    target_boxes: list[tuple[int, int, int, int]] = []
    for target_rect in target_rects:
        left = int((target_rect["left"] - panel_rect["left"]) * scale_x)
        top = int((target_rect["top"] - panel_rect["top"]) * scale_y)
        right = int((target_rect["left"] + target_rect["width"] - panel_rect["left"]) * scale_x)
        bottom = int((target_rect["top"] + target_rect["height"] - panel_rect["top"]) * scale_y)
        padding = 10
        left = int(clamp(left - padding, 0, annotated.width - 1))
        top = int(clamp(top - padding, 0, annotated.height - 1))
        right = int(clamp(right + padding, left + 1, annotated.width - 1))
        bottom = int(clamp(bottom + padding, top + 1, annotated.height - 1))
        target_boxes.append((left, top, right, bottom))
        draw.rounded_rectangle(
            (left, top, right, bottom),
            radius=16,
            fill=(251, 191, 36, 42),
            outline=(29, 78, 216, 255),
            width=5,
        )

    if target_boxes:
        first_box = target_boxes[0]
        target_cx = int((first_box[0] + first_box[2]) / 2)
        target_cy = int((first_box[1] + first_box[3]) / 2)
        bubble_font = get_pil_font(20, bold=True)
        bubble_text = callout_text or "Focus here"
        bubble_bbox = draw.textbbox((0, 0), bubble_text, font=bubble_font)
        bubble_width = int(bubble_bbox[2] - bubble_bbox[0]) + 26
        bubble_height = int(bubble_bbox[3] - bubble_bbox[1]) + 18
        bubble_x = 24
        bubble_y = 24
        if target_cy < 120:
            bubble_y = max(24, annotated.height - bubble_height - 24)
        if target_cx < bubble_width + 60:
            bubble_x = int(clamp(target_cx + 26, 24, annotated.width - bubble_width - 24))
        draw.rounded_rectangle(
            (bubble_x, bubble_y, bubble_x + bubble_width, bubble_y + bubble_height),
            radius=18,
            fill=(29, 78, 216, 235),
        )
        draw.text(
            (bubble_x + 13, bubble_y + 8),
            bubble_text,
            fill=(255, 255, 255, 255),
            font=bubble_font,
        )
        arrow_start_x = bubble_x + bubble_width
        arrow_start_y = bubble_y + int(bubble_height / 2)
        if target_cx < bubble_x:
            arrow_start_x = bubble_x
        arrow_color = (29, 78, 216, 255)
        draw.line((arrow_start_x, arrow_start_y, target_cx, target_cy), fill=arrow_color, width=5)
        arrow_size = 14
        draw.polygon(
            [
                (target_cx, target_cy),
                (target_cx - arrow_size, target_cy - 6),
                (target_cx - arrow_size + 2, target_cy + 9),
            ],
            fill=arrow_color,
        )

    annotated = Image.alpha_composite(annotated, overlay)
    return annotated.convert("RGB")


def highlighted_panel(
    driver: webdriver.Remote,
    panel_element,
    target_elements,
    *,
    callout_text: str,
) -> Image.Image:
    if not isinstance(target_elements, (list, tuple)):
        target_elements = [target_elements]
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", panel_element)
    time.sleep(0.4)
    panel_image = Image.open(io.BytesIO(panel_element.screenshot_as_png)).convert("RGB")
    panel_rect = get_element_rect(driver, panel_element)
    target_rects = [get_element_rect(driver, target) for target in target_elements]
    return annotate_panel_image(panel_image, panel_rect, target_rects, callout_text=callout_text)


def highlighted_panel_by_id(
    driver: webdriver.Remote,
    panel_id: str,
    target_ids: list[str] | str,
    *,
    callout_text: str,
) -> Image.Image:
    panel_element = driver.find_element(By.ID, panel_id)
    if isinstance(target_ids, str):
        target_ids = [target_ids]
    targets = [driver.find_element(By.ID, target_id) for target_id in target_ids]
    return highlighted_panel(driver, panel_element, targets, callout_text=callout_text)


def resolve_capture_element(driver: webdriver.Remote, locator):
    if hasattr(locator, "tag_name"):
        return locator
    if isinstance(locator, tuple) and len(locator) == 2:
        by, value = locator
        return driver.find_element(by, value)
    return driver.find_element(By.ID, locator)


def highlighted_step_panel(
    driver: webdriver.Remote,
    panel_locator,
    target_locators,
    *,
    callout_text: str,
) -> Image.Image:
    panel_element = resolve_capture_element(driver, panel_locator)
    is_single_locator_tuple = (
        isinstance(target_locators, tuple)
        and len(target_locators) == 2
        and isinstance(target_locators[0], str)
    )
    if hasattr(target_locators, "tag_name") or is_single_locator_tuple:
        target_locators = [target_locators]
    elif not isinstance(target_locators, (list, tuple)):
        target_locators = [target_locators]
    targets = [resolve_capture_element(driver, locator) for locator in target_locators]
    return highlighted_panel(driver, panel_element, targets, callout_text=callout_text)


def highlighted_nearest_card_step(
    driver: webdriver.Remote,
    anchor_id: str,
    *,
    callout_text: str,
    target_locators=None,
    rounded: bool = False,
) -> Image.Image:
    panel_element = closest_rounded_card(driver, anchor_id) if rounded else closest_white_card(driver, anchor_id)
    targets = target_locators if target_locators is not None else [anchor_id]
    return highlighted_step_panel(driver, panel_element, targets, callout_text=callout_text)


def closest_card_for_element(driver: webdriver.Remote, element):
    return driver.execute_script(
        """
        let node = arguments[0];
        while (node) {
            const classes = typeof node.className === 'string' ? node.className : '';
            if (
                classes.includes('rounded-2xl') ||
                classes.includes('rounded-xl') ||
                classes.includes('rounded-lg')
            ) {
                return node;
            }
            node = node.parentElement;
        }
        return arguments[0];
        """,
        element,
    )


def save_focus_strip(
    file_name: str,
    panels: list[tuple[str, Image.Image]],
    *,
    title: str,
    subtitle: str,
    columns: int = 1,
) -> None:
    if not panels:
        raise ValueError("At least one panel is required to build a focus strip.")

    title_font = get_pil_font(28, bold=True)
    subtitle_font = get_pil_font(16)
    label_font = get_pil_font(16, bold=True)
    columns = max(columns, 1)
    target_inner_width = 720 if columns > 1 else max(image.width for _, image in panels)

    prepared_panels: list[tuple[str, Image.Image]] = []
    for label, image in panels:
        if image.width > target_inner_width:
            scale = target_inner_width / image.width
            resized = image.resize(
                (int(image.width * scale), int(image.height * scale)),
                Image.Resampling.LANCZOS,
            )
        else:
            resized = image
        prepared_panels.append((label, resized))

    draw_probe = ImageDraw.Draw(Image.new("RGB", (10, 10), CANVAS_BG))
    title_height = int(draw_probe.textbbox((0, 0), title, font=title_font)[3])
    subtitle_height = int(draw_probe.textbbox((0, 0), subtitle, font=subtitle_font)[3])
    panel_inner_width = max(image.width for _, image in prepared_panels)
    card_width = panel_inner_width + (PANEL_PADDING * 2)
    total_width = (card_width * columns) + (PANEL_GAP * (columns - 1)) + (CANVAS_PADDING * 2)
    total_height = CANVAS_PADDING + title_height + subtitle_height + TITLE_GAP + 8

    rows: list[list[tuple[str, Image.Image]]] = []
    for index in range(0, len(prepared_panels), columns):
        rows.append(prepared_panels[index:index + columns])

    row_heights: list[int] = []
    for row in rows:
        max_card_height = max((PANEL_PADDING * 2) + LABEL_HEIGHT + 12 + image.height for _, image in row)
        row_heights.append(max_card_height)
        total_height += max_card_height + PANEL_GAP
    total_height -= PANEL_GAP
    total_height += CANVAS_PADDING

    canvas = Image.new("RGB", (total_width, total_height), CANVAS_BG)
    draw = ImageDraw.Draw(canvas)

    y = CANVAS_PADDING
    draw.text((CANVAS_PADDING, y), title, fill=TITLE_TEXT, font=title_font)
    y += title_height + 6
    draw.text((CANVAS_PADDING, y), subtitle, fill=SUBTITLE_TEXT, font=subtitle_font)
    y += subtitle_height + TITLE_GAP

    for row_index, row in enumerate(rows):
        row_height = row_heights[row_index]
        for col_index, (label, image) in enumerate(row):
            card_x = CANVAS_PADDING + (col_index * (card_width + PANEL_GAP))
            card_y = y
            card_height = (PANEL_PADDING * 2) + LABEL_HEIGHT + 12 + image.height
            draw.rounded_rectangle(
                (card_x, card_y, card_x + card_width, card_y + row_height),
                radius=20,
                fill=CARD_BG,
                outline=CARD_BORDER,
                width=2,
            )

            label_x = card_x + PANEL_PADDING
            label_y = card_y + PANEL_PADDING
            label_bbox = draw.textbbox((0, 0), label, font=label_font)
            label_width = int(label_bbox[2] - label_bbox[0]) + 24
            draw.rounded_rectangle(
                (label_x, label_y, label_x + label_width, label_y + LABEL_HEIGHT),
                radius=14,
                fill=LABEL_BG,
            )
            draw.text((label_x + 12, label_y + 8), label, fill=LABEL_TEXT, font=label_font)

            image_x = card_x + PANEL_PADDING
            image_y = label_y + LABEL_HEIGHT + 12
            canvas.paste(image, (image_x, image_y))

        y += row_height + PANEL_GAP

    canvas.save(SCREENSHOT_DIR / file_name)


def save_process_diagram(
    file_name: str,
    *,
    title: str,
    subtitle: str,
    steps: list[str],
    output_text: str | None = None,
    step_symbols: list[str] | None = None,
    output_symbol: str | None = None,
) -> None:
    title_font = get_pil_font(30, bold=True)
    subtitle_font = get_pil_font(17)
    step_font = get_pil_font(18)
    step_body_font = get_pil_font(18)
    output_font = get_pil_font(18, bold=True)
    output_body_font = get_pil_font(17)

    width = 1180
    card_width = width - (CANVAS_PADDING * 2)
    number_circle = 48
    wrap_width = 52
    title_height = 36
    subtitle_height = 22
    y = CANVAS_PADDING + title_height + subtitle_height + 28
    total_height = y + CANVAS_PADDING

    wrapped_steps: list[list[str]] = []
    for step in steps:
        wrapped = textwrap.wrap(step, width=wrap_width) or [step]
        wrapped_steps.append(wrapped)
        total_height += 54 + (len(wrapped) * 22) + 38

    if output_text:
        wrapped_output = textwrap.wrap(output_text, width=68) or [output_text]
        total_height += 68 + (len(wrapped_output) * 24) + 20
    else:
        wrapped_output = []

    canvas = Image.new("RGB", (width, total_height), CANVAS_BG)
    draw = ImageDraw.Draw(canvas)

    draw.text((CANVAS_PADDING, CANVAS_PADDING), title, fill=TITLE_TEXT, font=title_font)
    draw.text((CANVAS_PADDING, CANVAS_PADDING + title_height + 4), subtitle, fill=SUBTITLE_TEXT, font=subtitle_font)

    for index, wrapped in enumerate(wrapped_steps, start=1):
        box_height = 54 + (len(wrapped) * 22)
        card_x = CANVAS_PADDING
        card_y = y
        draw.rounded_rectangle(
            (card_x, card_y, card_x + card_width, card_y + box_height),
            radius=22,
            fill=CARD_BG,
            outline=CARD_BORDER,
            width=2,
        )

        circle_x = card_x + 18
        circle_y = card_y + 16
        draw.ellipse(
            (circle_x, circle_y, circle_x + number_circle, circle_y + number_circle),
            fill=LABEL_BG,
        )
        number_text = str(index)
        number_bbox = draw.textbbox((0, 0), number_text, font=step_font)
        number_w = number_bbox[2] - number_bbox[0]
        number_h = number_bbox[3] - number_bbox[1]
        draw.text(
            (
                circle_x + ((number_circle - number_w) / 2),
                circle_y + ((number_circle - number_h) / 2) - 2,
            ),
            number_text,
            fill=LABEL_TEXT,
            font=step_font,
        )

        icon_x = circle_x + number_circle + 16
        icon_size = 42
        symbol = step_symbols[index - 1] if step_symbols and len(step_symbols) >= index else None
        if symbol:
            draw.rounded_rectangle(
                (icon_x, circle_y + 3, icon_x + icon_size, circle_y + 3 + icon_size),
                radius=14,
                fill="#eff6ff",
                outline="#bfdbfe",
                width=2,
            )
            draw_diagram_symbol(
                draw,
                icon_x + 7,
                circle_y + 10,
                icon_size - 14,
                symbol,
                color="#1d4ed8",
            )
            text_x = icon_x + icon_size + 18
        else:
            text_x = circle_x + number_circle + 22
        text_y = card_y + 16
        for line in wrapped:
            draw.text((text_x, text_y), line, fill=SECTION_TEXT, font=step_body_font)
            text_y += 22

        next_y = card_y + box_height + 10
        if index < len(wrapped_steps) or wrapped_output:
            arrow_x = width // 2
            draw.line((arrow_x, card_y + box_height, arrow_x, next_y + 12), fill="#93c5fd", width=5)
            draw.polygon(
                [
                    (arrow_x - 10, next_y + 10),
                    (arrow_x + 10, next_y + 10),
                    (arrow_x, next_y + 24),
                ],
                fill="#60a5fa",
            )
        y += box_height + 38

    if wrapped_output:
        output_height = 64 + (len(wrapped_output) * 24)
        draw.rounded_rectangle(
            (CANVAS_PADDING, y, CANVAS_PADDING + card_width, y + output_height),
            radius=24,
            fill="#ecfdf5",
            outline="#86efac",
            width=2,
        )
        output_x = CANVAS_PADDING + 24
        if output_symbol:
            draw.rounded_rectangle(
                (output_x, y + 12, output_x + 42, y + 54),
                radius=14,
                fill="#d1fae5",
                outline="#86efac",
                width=2,
            )
            draw_diagram_symbol(draw, output_x + 7, y + 19, 28, output_symbol, color="#047857")
            draw.text((output_x + 56, y + 18), "Expected Output", fill="#047857", font=output_font)
            output_y = y + 48
        else:
            draw.text((output_x, y + 18), "Expected Output", fill="#047857", font=output_font)
            output_y = y + 48
        for line in wrapped_output:
            draw.text((CANVAS_PADDING + 24, output_y), line, fill="#065f46", font=output_body_font)
            output_y += 24

    canvas.save(SCREENSHOT_DIR / file_name)


def save_lane_flow_diagram(
    file_name: str,
    *,
    title: str,
    subtitle: str,
    column_titles: tuple[str, str, str],
    lanes: list[dict[str, str]],
    header_symbols: tuple[str, str, str] | None = None,
) -> None:
    title_font = get_pil_font(28, bold=True)
    subtitle_font = get_pil_font(16)
    header_font = get_pil_font(16, bold=True)
    lane_font = get_pil_font(15, bold=True)
    card_font = get_pil_font(16)

    width = 1380
    column_gap = 54
    box_width = 360
    lane_label_width = 170
    left_margin = CANVAS_PADDING
    columns_x = [
        left_margin + lane_label_width + 26,
        left_margin + lane_label_width + 26 + box_width + column_gap,
        left_margin + lane_label_width + 26 + (box_width + column_gap) * 2,
    ]

    wrapped_lanes: list[dict[str, object]] = []
    total_height = CANVAS_PADDING + 92
    for lane in lanes:
        wrapped_source = textwrap.wrap(lane["source"], width=30) or [lane["source"]]
        wrapped_action = textwrap.wrap(lane["action"], width=30) or [lane["action"]]
        wrapped_result = textwrap.wrap(lane["result"], width=30) or [lane["result"]]
        wrapped_lanes.append(
            {
                "label": lane["label"],
                "color": lane["color"],
                "source": wrapped_source,
                "action": wrapped_action,
                "result": wrapped_result,
            }
        )
        max_lines = max(len(wrapped_source), len(wrapped_action), len(wrapped_result))
        total_height += 84 + (max_lines * 24) + 36
    total_height += CANVAS_PADDING

    canvas = Image.new("RGB", (width, total_height), CANVAS_BG)
    draw = ImageDraw.Draw(canvas)
    draw.text((CANVAS_PADDING, CANVAS_PADDING), title, fill=TITLE_TEXT, font=title_font)
    draw.text((CANVAS_PADDING, CANVAS_PADDING + 40), subtitle, fill=SUBTITLE_TEXT, font=subtitle_font)

    header_y = CANVAS_PADDING + 78
    for index, header in enumerate(column_titles):
        header_x = columns_x[index]
        draw.rounded_rectangle(
            (header_x, header_y, header_x + box_width, header_y + 42),
            radius=18,
            fill="#dbeafe",
            outline="#93c5fd",
            width=2,
        )
        symbol = header_symbols[index] if header_symbols else None
        if symbol:
            chip_x = header_x + 18
            chip_y = header_y + 7
            draw.rounded_rectangle(
                (chip_x, chip_y, chip_x + 28, chip_y + 28),
                radius=10,
                fill="#ffffff",
                outline="#93c5fd",
                width=2,
            )
            draw_diagram_symbol(draw, chip_x + 4, chip_y + 4, 20, symbol, color="#1e3a8a")
            draw.text((chip_x + 40, header_y + 10), header, fill="#1e3a8a", font=header_font)
        else:
            header_bbox = draw.textbbox((0, 0), header, font=header_font)
            header_w = header_bbox[2] - header_bbox[0]
            header_h = header_bbox[3] - header_bbox[1]
            draw.text(
                (header_x + ((box_width - header_w) / 2), header_y + ((42 - header_h) / 2) - 1),
                header,
                fill="#1e3a8a",
                font=header_font,
            )

    y = header_y + 62
    for lane in wrapped_lanes:
        source_lines = lane["source"]
        action_lines = lane["action"]
        result_lines = lane["result"]
        max_lines = max(len(source_lines), len(action_lines), len(result_lines))
        box_height = 48 + (max_lines * 24)

        label_x = left_margin
        label_y = y + max((box_height - 44) // 2, 0)
        label_color = str(lane["color"])
        draw.rounded_rectangle(
            (label_x, label_y, label_x + lane_label_width, label_y + 44),
            radius=20,
            fill=label_color,
        )
        label_text = str(lane["label"])
        lane_symbol = lane.get("symbol")
        if lane_symbol:
            chip_x = label_x + 10
            chip_y = label_y + 8
            draw.rounded_rectangle(
                (chip_x, chip_y, chip_x + 28, chip_y + 28),
                radius=10,
                fill="#ffffff",
            )
            draw_diagram_symbol(draw, chip_x + 4, chip_y + 4, 20, str(lane_symbol), color=label_color)
            draw.text((chip_x + 40, label_y + 11), label_text, fill="#ffffff", font=lane_font)
        else:
            label_bbox = draw.textbbox((0, 0), label_text, font=lane_font)
            label_w = label_bbox[2] - label_bbox[0]
            label_h = label_bbox[3] - label_bbox[1]
            draw.text(
                (
                    label_x + ((lane_label_width - label_w) / 2),
                    label_y + ((44 - label_h) / 2) - 1,
                ),
                label_text,
                fill="#ffffff",
                font=lane_font,
            )

        cards = [source_lines, action_lines, result_lines]
        for column_index, lines in enumerate(cards):
            card_x = columns_x[column_index]
            draw.rounded_rectangle(
                (card_x, y, card_x + box_width, y + box_height),
                radius=20,
                fill=CARD_BG,
                outline=CARD_BORDER,
                width=2,
            )
            text_y = y + 20
            for line in lines:
                draw.text((card_x + 20, text_y), line, fill=SECTION_TEXT, font=card_font)
                text_y += 24

        mid_y = y + (box_height / 2)
        arrow_specs = [
            (columns_x[0] + box_width, columns_x[1]),
            (columns_x[1] + box_width, columns_x[2]),
        ]
        for start_x, end_x in arrow_specs:
            arrow_start = start_x + 12
            arrow_end = end_x - 16
            draw.line((arrow_start, mid_y, arrow_end, mid_y), fill="#60a5fa", width=6)
            draw.polygon(
                [
                    (arrow_end - 2, mid_y - 11),
                    (arrow_end - 2, mid_y + 11),
                    (arrow_end + 16, mid_y),
                ],
                fill="#3b82f6",
            )

        y += box_height + 36

    canvas.save(SCREENSHOT_DIR / file_name)


def draw_diagram_symbol(
    draw: ImageDraw.ImageDraw,
    x: int,
    y: int,
    size: int,
    symbol: str,
    *,
    color: str,
) -> None:
    stroke = max(2, size // 11)
    left = x
    top = y
    right = x + size
    bottom = y + size
    mid_x = (left + right) / 2
    mid_y = (top + bottom) / 2

    if symbol == "dashboard":
        draw.rounded_rectangle((left + 1, top + 2, right - 1, bottom - 1), radius=5, outline=color, width=stroke)
        draw.line((left + 4, top + 9, right - 4, top + 9), fill=color, width=stroke)
        draw.rectangle((left + 6, top + 13, mid_x - 2, bottom - 6), outline=color, width=stroke)
        draw.rectangle((mid_x + 2, top + 13, right - 6, bottom - 6), outline=color, width=stroke)
    elif symbol == "reader":
        draw.rounded_rectangle((left + 4, top + 4, right - 4, bottom - 4), radius=6, outline=color, width=stroke)
        draw.line((left + 8, bottom - 10, right - 8, bottom - 10), fill=color, width=stroke)
        draw.arc((left + 9, top + 8, right - 9, bottom - 12), 210, 330, fill=color, width=stroke)
    elif symbol == "card":
        draw.rounded_rectangle((left + 3, top + 6, right - 3, bottom - 6), radius=5, outline=color, width=stroke)
        draw.rectangle((left + 8, top + 11, left + 14, top + 17), outline=color, width=stroke)
        draw.line((left + 18, top + 15, right - 8, top + 15), fill=color, width=stroke)
        draw.line((left + 8, top + 22, right - 8, top + 22), fill=color, width=stroke)
    elif symbol == "scan":
        draw.rounded_rectangle((left + 4, top + 8, mid_x + 2, bottom - 8), radius=4, outline=color, width=stroke)
        for offset in (4, 9, 14):
            draw.arc((mid_x - 2 + offset, top + 6, right + offset - 6, bottom - 6), 250, 110, fill=color, width=stroke)
    elif symbol == "user":
        draw.ellipse((mid_x - 7, top + 4, mid_x + 7, top + 18), outline=color, width=stroke)
        draw.arc((left + 6, top + 14, right - 6, bottom - 4), 200, 340, fill=color, width=stroke)
    elif symbol == "meeting":
        draw.rounded_rectangle((left + 3, top + 5, right - 3, bottom - 3), radius=4, outline=color, width=stroke)
        draw.line((left + 8, top + 2, left + 8, top + 9), fill=color, width=stroke)
        draw.line((right - 8, top + 2, right - 8, top + 9), fill=color, width=stroke)
        draw.line((left + 4, top + 12, right - 4, top + 12), fill=color, width=stroke)
        draw.line((left + 8, top + 18, right - 8, top + 18), fill=color, width=stroke)
        draw.line((left + 8, top + 24, mid_x, top + 24), fill=color, width=stroke)
    elif symbol == "gate":
        draw.line((left + 6, top + 4, left + 6, bottom - 4), fill=color, width=stroke)
        draw.line((right - 6, top + 4, right - 6, bottom - 4), fill=color, width=stroke)
        draw.line((left + 6, top + 6, right - 6, top + 6), fill=color, width=stroke)
        draw.line((left + 11, top + 10, left + 11, bottom - 4), fill=color, width=stroke)
        draw.line((mid_x, top + 10, mid_x, bottom - 4), fill=color, width=stroke)
        draw.line((right - 11, top + 10, right - 11, bottom - 4), fill=color, width=stroke)
    elif symbol == "log":
        for line_y in (top + 8, top + 15, top + 22):
            draw.ellipse((left + 4, line_y - 2, left + 8, line_y + 2), fill=color)
            draw.line((left + 12, line_y, right - 4, line_y), fill=color, width=stroke)
    elif symbol == "output":
        draw.rounded_rectangle((left + 4, top + 3, right - 6, bottom - 3), radius=4, outline=color, width=stroke)
        draw.line((right - 12, top + 3, right - 6, top + 9), fill=color, width=stroke)
        draw.line((mid_x - 6, bottom - 11, mid_x - 1, bottom - 6), fill=color, width=stroke)
        draw.line((mid_x - 1, bottom - 6, right - 8, top + 13), fill=color, width=stroke)
    elif symbol == "clock":
        draw.ellipse((left + 4, top + 4, right - 4, bottom - 4), outline=color, width=stroke)
        draw.line((mid_x, mid_y, mid_x, top + 10), fill=color, width=stroke)
        draw.line((mid_x, mid_y, right - 10, mid_y), fill=color, width=stroke)
    elif symbol == "identity":
        draw.rounded_rectangle((left + 4, top + 4, right - 4, bottom - 4), radius=4, outline=color, width=stroke)
        draw.ellipse((left + 8, top + 8, left + 18, top + 18), outline=color, width=stroke)
        draw.line((left + 22, top + 11, right - 8, top + 11), fill=color, width=stroke)
        draw.line((left + 22, top + 18, right - 8, top + 18), fill=color, width=stroke)
        draw.line((left + 8, top + 24, right - 8, top + 24), fill=color, width=stroke)
    elif symbol == "control":
        draw.line((left + 6, top + 10, right - 10, top + 10), fill=color, width=stroke)
        draw.polygon([(right - 12, top + 5), (right - 4, top + 10), (right - 12, top + 15)], fill=color)
        draw.line((right - 6, bottom - 10, left + 10, bottom - 10), fill=color, width=stroke)
        draw.polygon([(left + 12, bottom - 15), (left + 4, bottom - 10), (left + 12, bottom - 5)], fill=color)
    elif symbol == "document":
        draw.rounded_rectangle((left + 5, top + 3, right - 7, bottom - 3), radius=4, outline=color, width=stroke)
        draw.line((right - 13, top + 3, right - 7, top + 9), fill=color, width=stroke)
        draw.line((left + 10, top + 14, right - 10, top + 14), fill=color, width=stroke)
        draw.line((left + 10, top + 20, right - 10, top + 20), fill=color, width=stroke)
        draw.line((left + 10, top + 26, mid_x + 2, top + 26), fill=color, width=stroke)
    elif symbol == "upload":
        draw.line((mid_x, bottom - 7, mid_x, top + 10), fill=color, width=stroke)
        draw.polygon([(mid_x - 8, top + 17), (mid_x, top + 7), (mid_x + 8, top + 17)], fill=color)
        draw.line((left + 7, bottom - 8, right - 7, bottom - 8), fill=color, width=stroke)
        draw.line((left + 11, bottom - 13, left + 7, bottom - 8), fill=color, width=stroke)
        draw.line((right - 11, bottom - 13, right - 7, bottom - 8), fill=color, width=stroke)
    elif symbol == "download":
        draw.line((mid_x, top + 7, mid_x, bottom - 15), fill=color, width=stroke)
        draw.polygon([(mid_x - 8, bottom - 18), (mid_x, bottom - 8), (mid_x + 8, bottom - 18)], fill=color)
        draw.line((left + 7, bottom - 6, right - 7, bottom - 6), fill=color, width=stroke)
        draw.line((left + 11, bottom - 11, left + 7, bottom - 6), fill=color, width=stroke)
        draw.line((right - 11, bottom - 11, right - 7, bottom - 6), fill=color, width=stroke)
    elif symbol == "settings":
        draw.ellipse((mid_x - 6, mid_y - 6, mid_x + 6, mid_y + 6), outline=color, width=stroke)
        for dx, dy in ((0, -12), (10, -7), (10, 7), (0, 12), (-10, 7), (-10, -7)):
            draw.line((mid_x + dx * 0.55, mid_y + dy * 0.55, mid_x + dx, mid_y + dy), fill=color, width=stroke)
    elif symbol == "memberplus":
        draw.ellipse((left + 6, top + 5, left + 18, top + 17), outline=color, width=stroke)
        draw.arc((left + 3, top + 13, left + 21, bottom - 6), 200, 340, fill=color, width=stroke)
        draw.line((right - 11, top + 10, right - 11, bottom - 8), fill=color, width=stroke)
        draw.line((right - 17, mid_y + 1, right - 5, mid_y + 1), fill=color, width=stroke)
    elif symbol == "backup":
        draw.rounded_rectangle((left + 5, top + 6, right - 5, bottom - 6), radius=5, outline=color, width=stroke)
        draw.line((left + 10, top + 12, right - 10, top + 12), fill=color, width=stroke)
        draw.line((mid_x, top + 15, mid_x, bottom - 14), fill=color, width=stroke)
        draw.polygon([(mid_x - 6, bottom - 18), (mid_x, bottom - 10), (mid_x + 6, bottom - 18)], fill=color)
    elif symbol == "check":
        draw.line((left + 6, mid_y, left + 13, bottom - 8), fill=color, width=stroke)
        draw.line((left + 13, bottom - 8, right - 6, top + 8), fill=color, width=stroke)
    else:
        draw.ellipse((left + 7, top + 7, right - 7, bottom - 7), outline=color, width=stroke)


def save_cropped_element(file_name: str, image: Image.Image, *, top: int = 0, bottom: int | None = None) -> None:
    crop_image(image, top=top, bottom=bottom).save(SCREENSHOT_DIR / file_name)


def section_panel(driver: webdriver.Remote, element_id: str) -> Image.Image:
    element = closest_white_card(driver, element_id)
    return trim_panel_whitespace(element_to_image(driver, element))


def rounded_panel(driver: webdriver.Remote, element_id: str) -> Image.Image:
    element = closest_rounded_card(driver, element_id)
    return trim_panel_whitespace(element_to_image(driver, element))


def build_focus_panels(driver: webdriver.Remote, panel_specs: list[tuple[str, str]]) -> list[tuple[str, Image.Image]]:
    return [(label, section_panel(driver, element_id)) for label, element_id in panel_specs]


def crop_image(image: Image.Image, *, top: int = 0, bottom: int | None = None) -> Image.Image:
    lower_bound = bottom if bottom is not None else image.height
    return image.crop((0, max(top, 0), image.width, max(min(lower_bound, image.height), 1)))


def crop_image_ratio(image: Image.Image, start_ratio: float, end_ratio: float) -> Image.Image:
    top = int(image.height * max(0.0, min(start_ratio, 1.0)))
    bottom = int(image.height * max(0.0, min(end_ratio, 1.0)))
    if bottom <= top:
        bottom = image.height
    return crop_image(image, top=top, bottom=bottom)


def trim_panel_whitespace(image: Image.Image, *, bottom_padding: int = 20) -> Image.Image:
    background = Image.new("RGB", image.size, (255, 255, 255))
    diff = ImageChops.difference(image, background)
    bbox = diff.getbbox()
    if not bbox:
        return image
    lower_bound = min(image.height, bbox[3] + bottom_padding)
    return image.crop((0, 0, image.width, max(lower_bound, 1)))


def paint_manual_mock_charts(driver: webdriver.Remote, section: str) -> None:
    driver.execute_script(
        """
        const section = arguments[0];

        function setupCanvas(id) {
            const canvas = document.getElementById(id);
            if (!canvas) {
                return null;
            }
            const rect = canvas.getBoundingClientRect();
            const width = Math.max(Math.floor(rect.width || canvas.width || 420), 320);
            const height = Math.max(Math.floor(rect.height || canvas.height || 220), 180);
            canvas.width = width;
            canvas.height = height;
            const ctx = canvas.getContext('2d');
            ctx.clearRect(0, 0, width, height);
            ctx.fillStyle = '#ffffff';
            ctx.fillRect(0, 0, width, height);
            return { canvas, ctx, width, height };
        }

        function drawAxes(ctx, width, height, left = 44, right = 20, top = 16, bottom = 26) {
            ctx.strokeStyle = '#cbd5e1';
            ctx.lineWidth = 1;
            ctx.beginPath();
            ctx.moveTo(left, top);
            ctx.lineTo(left, height - bottom);
            ctx.lineTo(width - right, height - bottom);
            ctx.stroke();
            return { left, right, top, bottom, plotWidth: width - left - right, plotHeight: height - top - bottom };
        }

        function drawGroupedBars(id, labels, datasets) {
            const meta = setupCanvas(id);
            if (!meta) return;
            const { ctx, width, height } = meta;
            const area = drawAxes(ctx, width, height);
            const maxValue = Math.max(1, ...datasets.flatMap((set) => set.values)) * 1.15;
            const groupWidth = area.plotWidth / Math.max(labels.length, 1);
            const barWidth = Math.min(26, (groupWidth / Math.max(datasets.length, 1)) * 0.55);

            labels.forEach((label, index) => {
                const groupStart = area.left + (groupWidth * index);
                datasets.forEach((set, setIndex) => {
                    const value = Number(set.values[index] || 0);
                    const barHeight = (value / maxValue) * area.plotHeight;
                    const x = groupStart + 12 + (setIndex * (barWidth + 6));
                    const y = area.top + area.plotHeight - barHeight;
                    ctx.fillStyle = set.color;
                    ctx.fillRect(x, y, barWidth, barHeight);
                });
                ctx.fillStyle = '#64748b';
                ctx.font = '12px Arial';
                ctx.textAlign = 'center';
                ctx.fillText(label, groupStart + (groupWidth / 2), height - 8);
            });

            datasets.forEach((set, index) => {
                const legendX = area.left + (index * 128);
                ctx.fillStyle = set.color;
                ctx.fillRect(legendX, 8, 14, 14);
                ctx.fillStyle = '#334155';
                ctx.font = '12px Arial';
                ctx.textAlign = 'left';
                ctx.fillText(set.label, legendX + 20, 19);
            });
        }

        function drawLineChart(id, labels, values, color, fillColor = null) {
            const meta = setupCanvas(id);
            if (!meta) return;
            const { ctx, width, height } = meta;
            const area = drawAxes(ctx, width, height);
            const maxValue = Math.max(1, ...values) * 1.15;
            const stepX = labels.length > 1 ? area.plotWidth / (labels.length - 1) : area.plotWidth;
            const points = values.map((value, index) => {
                const x = area.left + (stepX * index);
                const y = area.top + area.plotHeight - ((Number(value || 0) / maxValue) * area.plotHeight);
                return { x, y, value: Number(value || 0) };
            });

            if (fillColor && points.length) {
                ctx.beginPath();
                ctx.moveTo(points[0].x, area.top + area.plotHeight);
                points.forEach((point) => ctx.lineTo(point.x, point.y));
                ctx.lineTo(points[points.length - 1].x, area.top + area.plotHeight);
                ctx.closePath();
                ctx.fillStyle = fillColor;
                ctx.fill();
            }

            ctx.beginPath();
            points.forEach((point, index) => {
                if (index === 0) ctx.moveTo(point.x, point.y);
                else ctx.lineTo(point.x, point.y);
            });
            ctx.strokeStyle = color;
            ctx.lineWidth = 3;
            ctx.stroke();

            points.forEach((point, index) => {
                ctx.fillStyle = '#ffffff';
                ctx.beginPath();
                ctx.arc(point.x, point.y, 5, 0, Math.PI * 2);
                ctx.fill();
                ctx.strokeStyle = color;
                ctx.lineWidth = 3;
                ctx.stroke();
                ctx.fillStyle = '#64748b';
                ctx.font = '12px Arial';
                ctx.textAlign = 'center';
                ctx.fillText(labels[index], point.x, height - 8);
            });
        }

        function drawDoughnut(id, values, colors) {
            const meta = setupCanvas(id);
            if (!meta) return;
            const { ctx, width, height } = meta;
            const total = values.reduce((sum, value) => sum + Number(value || 0), 0) || 1;
            const centerX = width / 2;
            const centerY = (height / 2) - 8;
            const radius = Math.min(width, height) * 0.28;
            const innerRadius = radius * 0.58;
            let start = -Math.PI / 2;

            values.forEach((value, index) => {
                const slice = (Number(value || 0) / total) * Math.PI * 2;
                ctx.beginPath();
                ctx.moveTo(centerX, centerY);
                ctx.arc(centerX, centerY, radius, start, start + slice);
                ctx.closePath();
                ctx.fillStyle = colors[index];
                ctx.fill();
                start += slice;
            });

            ctx.beginPath();
            ctx.arc(centerX, centerY, innerRadius, 0, Math.PI * 2);
            ctx.fillStyle = '#ffffff';
            ctx.fill();
        }

        function drawStackedBars(id, labels, stacks) {
            const meta = setupCanvas(id);
            if (!meta) return;
            const { ctx, width, height } = meta;
            const area = drawAxes(ctx, width, height);
            const totals = labels.map((_, index) => stacks.reduce((sum, stack) => sum + Number(stack.values[index] || 0), 0));
            const maxValue = Math.max(1, ...totals) * 1.15;
            const groupWidth = area.plotWidth / Math.max(labels.length, 1);
            const barWidth = Math.min(42, groupWidth * 0.48);

            labels.forEach((label, index) => {
                const x = area.left + (groupWidth * index) + ((groupWidth - barWidth) / 2);
                let currentBottom = area.top + area.plotHeight;
                stacks.forEach((stack) => {
                    const value = Number(stack.values[index] || 0);
                    const barHeight = (value / maxValue) * area.plotHeight;
                    ctx.fillStyle = stack.color;
                    ctx.fillRect(x, currentBottom - barHeight, barWidth, barHeight);
                    currentBottom -= barHeight;
                });
                ctx.fillStyle = '#64748b';
                ctx.font = '12px Arial';
                ctx.textAlign = 'center';
                ctx.fillText(label, x + (barWidth / 2), height - 8);
            });

            stacks.forEach((stack, index) => {
                const legendX = area.left + (index * 110);
                ctx.fillStyle = stack.color;
                ctx.fillRect(legendX, 8, 14, 14);
                ctx.fillStyle = '#334155';
                ctx.font = '12px Arial';
                ctx.textAlign = 'left';
                ctx.fillText(stack.label, legendX + 20, 19);
            });
        }

        if (section === 'dashboard') {
            drawGroupedBars('financialChart', ['Jan', 'Feb', 'Mar', 'Apr'], [
                { label: 'Income', values: [42000, 46800, 45100, 49750], color: '#22c55e' },
                { label: 'Expenses', values: [30500, 32200, 31850, 33600], color: '#ef4444' },
            ]);
            drawLineChart('accessChart', ['6AM', '9AM', '12PM', '3PM', '6PM', '9PM'], [5, 18, 14, 21, 17, 9], '#6366f1', 'rgba(99, 102, 241, 0.12)');
        } else if (section === 'financial') {
            drawGroupedBars('incomeExpenseChart', ['Jan', 'Feb', 'Mar', 'Apr'], [
                { label: 'Income', values: [52000, 54800, 57200, 60500], color: '#22c55e' },
                { label: 'Expenses', values: [30100, 32600, 34400, 35250], color: '#ef4444' },
            ]);
            drawGroupedBars('collectionChart', ['Jan', 'Feb', 'Mar', 'Apr'], [
                { label: 'Collections', values: [38100, 40250, 43600, 47150], color: '#6366f1' },
                { label: 'Receivables', values: [11900, 10650, 8900, 6250], color: '#f97316' },
            ]);
            drawDoughnut('standingCompositionChart', [18, 8, 4], ['#22c55e', '#ef4444', '#64748b']);
            const total = document.getElementById('standingCompositionTotal');
            const note = document.getElementById('standingCompositionNote');
            const window = document.getElementById('standingCompositionWindow');
            const incomeTotal = document.getElementById('incomeExpenseTotalIncome');
            const expenseTotal = document.getElementById('incomeExpenseTotalExpense');
            const incomeAverage = document.getElementById('incomeExpenseAverageIncome');
            const expenseAverage = document.getElementById('incomeExpenseAverageExpense');
            const collectionRate = document.getElementById('standingCollectionRate');
            const collectionRateSubtext = document.getElementById('standingCollectionRateSubtext');
            const paidMembers = document.getElementById('standingPaidMembers');
            const paidMembersSubtext = document.getElementById('standingPaidMembersSubtext');
            const receivable = document.getElementById('standingAccountsReceivable');
            const receivableSubtext = document.getElementById('standingAccountsReceivableSubtext');
            const collectionSummaryNote = document.getElementById('collectionChartSummaryNote');
            const collectionBreakdownBody = document.getElementById('financialCollectionBreakdownBody');
            if (total) total.textContent = '30 members';
            if (note) note.textContent = 'Good 60.0% (18) | Delinquent 26.7% (8) | Dormant 13.3% (4)';
            if (window) window.textContent = 'Up-to-Date (Feb 2026 to Apr 2026)';
            if (incomeTotal) incomeTotal.textContent = 'Php 224,500.00';
            if (expenseTotal) expenseTotal.textContent = 'Php 132,350.00';
            if (incomeAverage) incomeAverage.textContent = 'Php 56,125.00';
            if (expenseAverage) expenseAverage.textContent = 'Php 33,087.50';
            if (collectionRate) collectionRate.textContent = '56.7%';
            if (collectionRateSubtext) collectionRateSubtext.textContent = '61.4% due collected | Up-to-Date (Feb 2026 to Apr 2026)';
            if (paidMembers) paidMembers.textContent = '17 / 30';
            if (paidMembersSubtext) paidMembersSubtext.textContent = 'Fully paid in Up-to-Date (Feb 2026 to Apr 2026)';
            if (receivable) receivable.textContent = 'Php 18,450.00';
            if (receivableSubtext) receivableSubtext.textContent = '13 unpaid or partial account(s) | Up-to-Date (Feb 2026 to Apr 2026)';
            if (collectionSummaryNote) collectionSummaryNote.textContent = '17 of 30 members fully paid | Receivables Php 18,450.00 | Up-to-Date (Feb 2026 to Apr 2026)';
            if (collectionBreakdownBody) {
                collectionBreakdownBody.innerHTML = `
                    <tr><td class="py-3 pr-3 font-medium text-gray-800">Jan</td><td class="py-3 px-3 text-gray-700">Php 38,100.00</td><td class="py-3 px-3 text-gray-700">19 / 30</td><td class="py-3 px-3 text-gray-700">63.3%</td><td class="py-3 pl-3 text-gray-700">Php 11,900.00</td></tr>
                    <tr><td class="py-3 pr-3 font-medium text-gray-800">Feb</td><td class="py-3 px-3 text-gray-700">Php 40,250.00</td><td class="py-3 px-3 text-gray-700">20 / 30</td><td class="py-3 px-3 text-gray-700">66.7%</td><td class="py-3 pl-3 text-gray-700">Php 10,650.00</td></tr>
                    <tr><td class="py-3 pr-3 font-medium text-gray-800">Mar</td><td class="py-3 px-3 text-gray-700">Php 43,600.00</td><td class="py-3 px-3 text-gray-700">22 / 30</td><td class="py-3 px-3 text-gray-700">73.3%</td><td class="py-3 pl-3 text-gray-700">Php 8,900.00</td></tr>
                    <tr><td class="py-3 pr-3 font-medium text-gray-800">Apr</td><td class="py-3 px-3 text-gray-700">Php 47,150.00</td><td class="py-3 px-3 text-gray-700">24 / 30</td><td class="py-3 px-3 text-gray-700">80.0%</td><td class="py-3 pl-3 text-gray-700">Php 6,250.00</td></tr>
                `;
            }
            const periodLabel = document.getElementById('financeStandingPeriodLabel');
            if (periodLabel) periodLabel.textContent = 'Up-to-Date (Feb 2026 to Apr 2026)';
            const breakdown = document.getElementById('rentalProceedsSummaryList');
            const noteEl = document.getElementById('rentalProceedsPeriodNote');
            const monthEl = document.getElementById('rentalProceedsMonthTotal');
            const quarterEl = document.getElementById('rentalProceedsQuarterTotal');
            const yearEl = document.getElementById('rentalProceedsYearTotal');
            if (monthEl) monthEl.textContent = 'Php 8,350.00';
            if (quarterEl) quarterEl.textContent = 'Php 21,900.00';
            if (yearEl) yearEl.textContent = 'Php 63,550.00';
            if (noteEl) noteEl.textContent = 'Showing month breakdown.';
            if (breakdown) {
                breakdown.innerHTML = `
                    <div class="flex items-center justify-between rounded-lg border px-3 py-2"><span class="text-sm text-gray-700">Parking</span><span class="text-sm font-medium text-gray-900">Php 3,500.00</span></div>
                    <div class="flex items-center justify-between rounded-lg border px-3 py-2"><span class="text-sm text-gray-700">Clubhouse</span><span class="text-sm font-medium text-gray-900">Php 2,150.00</span></div>
                    <div class="flex items-center justify-between rounded-lg border px-3 py-2"><span class="text-sm text-gray-700">Basketball Court</span><span class="text-sm font-medium text-gray-900">Php 1,500.00</span></div>
                    <div class="flex items-center justify-between rounded-lg border px-3 py-2"><span class="text-sm text-gray-700">Tables & Chairs</span><span class="text-sm font-medium text-gray-900">Php 1,200.00</span></div>
                `;
            }
        } else if (section === 'reports') {
            drawGroupedBars('annualReportChart', ['Nov', 'Dec', 'Jan', 'Feb', 'Mar', 'Apr'], [
                { label: 'Income', values: [41000, 43200, 45500, 47000, 48900, 51200], color: '#22c55e' },
                { label: 'Expenses', values: [30100, 29800, 31500, 32600, 33400, 34250], color: '#ef4444' },
            ]);
            drawLineChart('attendanceChart', ['Mar 24', 'Mar 26', 'Mar 28', 'Mar 30', 'Apr 1', 'Apr 3'], [14, 22, 18, 26, 19, 24], '#f59e0b', 'rgba(245, 158, 11, 0.14)');
            drawStackedBars('rentalReportChart', ['Nov', 'Dec', 'Jan', 'Feb', 'Mar', 'Apr'], [
                { label: 'Parking', values: [2200, 2400, 2600, 2800, 3000, 3500], color: '#3b82f6' },
                { label: 'Clubhouse', values: [1200, 0, 1500, 1500, 2150, 1500], color: '#10b981' },
                { label: 'Basketball', values: [0, 1500, 0, 1500, 1500, 1500], color: '#f97316' },
            ]);
            const periodLabel = document.getElementById('rentalReportPeriodLabel');
            const periodTotal = document.getElementById('rentalReportPeriodTotal');
            const breakdown = document.getElementById('rentalReportBreakdownList');
            if (periodLabel) periodLabel.textContent = 'CURRENT QUARTER';
            if (periodTotal) periodTotal.textContent = 'Php 21,900.00';
            if (breakdown) {
                breakdown.innerHTML = `
                    <div class="flex items-center justify-between rounded-lg border px-3 py-2"><span class="text-sm text-gray-700">Parking</span><span class="text-sm font-medium text-gray-900">Php 9,900.00</span></div>
                    <div class="flex items-center justify-between rounded-lg border px-3 py-2"><span class="text-sm text-gray-700">Clubhouse</span><span class="text-sm font-medium text-gray-900">Php 6,150.00</span></div>
                    <div class="flex items-center justify-between rounded-lg border px-3 py-2"><span class="text-sm text-gray-700">Basketball Court</span><span class="text-sm font-medium text-gray-900">Php 4,500.00</span></div>
                    <div class="flex items-center justify-between rounded-lg border px-3 py-2"><span class="text-sm text-gray-700">Tables & Chairs</span><span class="text-sm font-medium text-gray-900">Php 1,350.00</span></div>
                `;
            }
        }
        """,
        section,
    )


def closest_white_card(driver: webdriver.Remote, element_id: str):
    return driver.execute_script(
        """
        const element = document.getElementById(arguments[0]);
        if (!element) return null;
        let node = element;
        while (node) {
            const classes = typeof node.className === 'string' ? node.className : '';
            if (classes.includes('bg-white') && classes.includes('rounded-2xl')) {
                return node;
            }
            node = node.parentElement;
        }
        return element;
        """,
        element_id,
    )


def closest_rounded_card(driver: webdriver.Remote, element_id: str):
    return driver.execute_script(
        """
        const element = document.getElementById(arguments[0]);
        if (!element) return null;
        return element.closest('.rounded-2xl, .rounded-xl, .rounded-lg') || element;
        """,
        element_id,
    )


def click_section(driver: webdriver.Remote, section_id: str):
    button = driver.find_element(By.CSS_SELECTOR, f"button[data-section='{section_id}']")
    driver.execute_script("arguments[0].click();", button)
    time.sleep(0.8)
    return wait_for_visible_section(driver, section_id)


def save_pdf_preview(pdf_bytes: bytes, file_name: str) -> None:
    preview_path = SCREENSHOT_DIR / file_name
    document = fitz.open(stream=pdf_bytes, filetype="pdf")
    try:
        page = document.load_page(0)
        pixmap = page.get_pixmap(matrix=fitz.Matrix(2.0, 2.0), alpha=False)
        pixmap.save(str(preview_path))
    finally:
        document.close()


def generate_sample_pdf_output_previews() -> None:
    os.environ["JWT_SECRET_KEY"] = "manual-capture-secret"
    os.environ["HOA_DB_PATH"] = str(TEMP_DB_PATH)
    os.environ["HOA_SECURE_COOKIES"] = "0"
    os.environ["PYTHONUTF8"] = "1"

    import importlib

    if str(BASE_DIR) not in sys.path:
        sys.path.insert(0, str(BASE_DIR))
    app_module = importlib.import_module("app")
    preview_specs = [
            {
                "key": "complaint_form",
                "image_name": "08c-complaint-pdf-output.png",
                "signature_name": "Ana Rivera",
                "signature_role": "Complainant",
                "values": {
                    "complainant_email": "ana.rivera@example.com",
                    "complaint_type": "security",
                    "last_name": "Rivera",
                    "first_name": "Ana",
                    "block_number": "A",
                    "lot_number": "101",
                    "membership_status": "good_standing",
                    "complaint_details": "Repeated late-night gate blocking and loud noise after curfew.",
                },
            },
            {
                "key": "work_permit",
                "image_name": "08d-work-permit-pdf-output.png",
                "signature_name": "Ana Rivera",
                "signature_role": "Applicant",
                "values": {
                    "homeowner_name": "Ana Rivera",
                    "house_number": "A-101",
                    "email_address": "ana.rivera@example.com",
                    "contact_number": "09171234567",
                    "start_date": "2026-04-05",
                    "completion_date": "2026-04-12",
                    "work_items": ["canopy", "minor_house_repair"],
                    "contractor_name": "Delta Builders",
                    "contractor_company": "Delta Builders Inc.",
                    "contractor_contact_number": "09181112223",
                    "contractor_email": "operations@deltabuilders.test",
                    "workers_list": "Joel Cruz\nMarco Lim\nPia Ramos",
                    "requirements": ["construction_bond_receipt", "admin_fee_receipt", "drawing_layout"],
                },
            },
            {
                "key": "consbond_form",
                "image_name": "08e-consbond-pdf-output.png",
                "signature_name": "Ana Rivera",
                "signature_role": "Applicant",
                "values": {
                    "homeowner_name": "Ana Rivera",
                    "house_number": "A-101",
                    "email_address": "ana.rivera@example.com",
                    "contact_number": "09171234567",
                    "date_filed": "2026-03-31",
                    "work_items": ["canopy", "minor_house_repair"],
                    "scope_summary": "Canopy installation and minor repainting of the service area.",
                    "requirements": ["permit_to_occupy", "signed_certificate_of_unit_acceptance"],
                },
            },
            {
                "key": "gate_pass",
                "image_name": "08f-gate-pass-pdf-output.png",
                "signature_name": "Ana Rivera",
                "signature_role": "Applicant",
                "values": {
                    "contractor_name": "Delta Builders",
                    "homeowner_name": "Ana Rivera",
                    "house_number": "A-101",
                    "gate_date": "2026-04-05",
                    "time_in": "08:00",
                    "time_out": "17:00",
                    "items_manifest": [
                        {"description": "Steel bars", "quantity": "12", "unit": "pcs"},
                        {"description": "Cement bags", "quantity": "10", "unit": "bags"},
                    ],
                },
            },
            {
                "key": "parking_rental",
                "image_name": "08g-parking-rental-pdf-output.png",
                "signature_name": "Ana Rivera",
                "signature_role": "Applicant",
                "values": {
                    "homeowner_name": "Ana Rivera",
                    "house_number": "A-101",
                    "contact_number": "09171234567",
                    "reservation_date": "2026-04-01",
                    "date_of_use": "2026-04-10",
                    "parking_type": "daily",
                    "vehicle_type": "car",
                    "vehicle_count": 1,
                    "registered_slot": "PP-12",
                },
            },
        ]

    with app_module.app.app_context():
        conn = app_module.get_db()
        member_row = conn.execute(
            "SELECT member_id FROM members ORDER BY member_id ASC LIMIT 1"
        ).fetchone()
        if not member_row:
            raise RuntimeError("No member record is available for HOA PDF preview generation.")
        member_record = app_module.load_member_form_profile(conn, int(member_row["member_id"]))
        if not member_record:
            raise RuntimeError("Unable to load a member profile for HOA PDF preview generation.")

        shared_package_reference = None
        for spec in preview_specs:
            template_record = app_module.resolve_form_builder_template(spec["key"])
            values, validation_error = app_module.validate_form_builder_values(
                template_record,
                spec["values"],
                member_record=member_record,
            )
            if validation_error:
                raise RuntimeError(
                    f"Failed to validate sample values for {spec['key']}: {validation_error}"
                )

            if app_module.is_permit_package_template(template_record["key"]):
                shared_package_reference = shared_package_reference or app_module.resolve_permit_package_reference(
                    conn,
                    template_record["key"],
                    member_record["member_id"],
                )
                if app_module.normalize_document_category(template_record["key"]) == "gate_pass":
                    values["work_permit_number"] = shared_package_reference
                else:
                    values["package_reference_no"] = shared_package_reference

            pdf_bytes = app_module.build_form_builder_pdf(
                template_record=template_record,
                member_record=member_record,
                field_values=values,
                signature_name=spec["signature_name"],
                signature_role=spec["signature_role"],
                signature_image_bytes=None,
            )
            save_pdf_preview(pdf_bytes, spec["image_name"])


def login(driver: webdriver.Remote, *, username: str, password: str) -> None:
    wait = WebDriverWait(driver, 20)
    driver.get(f"{BASE_URL}/auth")
    wait.until(EC.visibility_of_element_located((By.ID, "loginUsername"))).clear()
    driver.find_element(By.ID, "loginUsername").send_keys(username)
    driver.find_element(By.ID, "loginPassword").clear()
    driver.find_element(By.ID, "loginPassword").send_keys(password)
    driver.find_element(By.CSS_SELECTOR, "#loginForm button[type='submit']").click()
    wait.until(EC.url_contains("/dashboard"))
    wait_for_visible_section(driver, "dashboard")
    time.sleep(1.2)


def capture_manual_screenshots(credentials: dict[str, str]) -> None:
    driver = build_driver()
    wait = WebDriverWait(driver, 20)
    try:
        driver.get(f"{BASE_URL}/auth")
        auth_panel = wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, "body > div")))
        capture_element(driver, auth_panel, "01-auth-portal.png")

        login_username = wait.until(EC.visibility_of_element_located((By.ID, "loginUsername")))
        login_password = driver.find_element(By.ID, "loginPassword")
        login_button = driver.find_element(By.CSS_SELECTOR, "#loginForm button[type='submit']")
        login_username.clear()
        login_username.send_keys("staff.demo")
        login_password.clear()
        login_password.send_keys("ExamplePass123")
        sign_in_open_panel = highlighted_panel(driver, auth_panel, login_username, callout_text="Open the Sign In page")
        sign_in_panels = [
            ("Step 1 Username", highlighted_panel(driver, auth_panel, login_username, callout_text="Enter username")),
            ("Step 2 Password", highlighted_panel(driver, auth_panel, login_password, callout_text="Enter password")),
            ("Step 3 Sign In", highlighted_panel(driver, auth_panel, login_button, callout_text="Click Sign In")),
        ]
        save_step_sequence("01c-sign-in", sign_in_panels)
        save_focus_strip(
            "01c-sign-in-example-filled.png",
            sign_in_panels,
            title="Actual Sign-In Example",
            subtitle="Each step keeps the full sign-in panel visible and highlights the control used in that step.",
            columns=2,
        )

        login(
            driver,
            username=credentials["superadmin_username"],
            password=credentials["password"],
        )

        dashboard = wait_for_visible_section(driver, "dashboard")
        paint_manual_mock_charts(driver, "dashboard")
        save_focus_strip(
            "02-dashboard-home.png",
            build_focus_panels(
                driver,
                [
                    ("Summary Cards", "statCollectionRate"),
                    ("Financial Overview", "financialChart"),
                    ("Access Events Today", "accessChart"),
                    ("Active Alerts", "dashboardSecurityIncidentsList"),
                ],
            ),
            title="Dashboard Home Overview",
            subtitle="Focused dashboard view showing summary cards, live charts, and alert panels.",
            columns=2,
        )
        sign_in_flow_panels = [
            ("Step 1 Open Sign In", sign_in_open_panel),
            ("Step 2 Username", sign_in_panels[0][1]),
            ("Step 3 Password", sign_in_panels[1][1]),
            ("Step 4 Sign In", sign_in_panels[2][1]),
            (
                "Step 5 Dashboard Opens",
                highlighted_nearest_card_step(
                    driver,
                    "statTotalMembers",
                    callout_text="Dashboard opens after sign-in",
                    rounded=True,
                ),
            ),
        ]
        save_step_sequence("01b-sign-in", sign_in_flow_panels)
        save_focus_strip(
            "01b-sign-in-diagram.png",
            sign_in_flow_panels,
            title="Sign In Flow",
            subtitle="Each step uses the full panel view so the reader can see where the input or click happens.",
            columns=2,
        )
        driver.execute_script(
            """
            const totalMembers = document.getElementById('statTotalMembers');
            const totalMembersSub = document.getElementById('statTotalMembersSubtext');
            const collectionRate = document.getElementById('statCollectionRate');
            const collectionSub = document.getElementById('statCollectionRateSubtext');
            const securityEvents = document.getElementById('statSecurityEvents');
            const securitySub = document.getElementById('statSecurityEventsSubtext');
            const pendingApprovals = document.getElementById('statPendingApprovals');
            const pendingSub = document.getElementById('statPendingApprovalsSubtext');
            const recentTransactions = document.getElementById('dashboardRecentTransactionsList');
            const incidents = document.getElementById('dashboardSecurityIncidentsList');
            if (totalMembers) totalMembers.textContent = '128';
            if (totalMembersSub) totalMembersSub.innerHTML = '<span>3 new members this month</span>';
            if (collectionRate) collectionRate.textContent = '82%';
            if (collectionSub) collectionSub.innerHTML = '<span>96 of 117 paid this month</span>';
            if (securityEvents) securityEvents.textContent = '4';
            if (securitySub) securitySub.innerHTML = '<span>1 flagged incident today</span>';
            if (pendingApprovals) pendingApprovals.textContent = '7';
            if (pendingSub) pendingSub.innerHTML = '<span>3 permit packages need review</span>';
            if (recentTransactions) {
                recentTransactions.innerHTML = `
                    <div class="border rounded-lg p-3">
                        <p class="text-sm font-medium text-gray-800">Maria Santos - Current Due Payment</p>
                        <p class="text-xs text-gray-500 mt-1">Php 3,500.00 posted today</p>
                    </div>
                    <div class="border rounded-lg p-3">
                        <p class="text-sm font-medium text-gray-800">Canopy Work Permit Admin Fee</p>
                        <p class="text-xs text-gray-500 mt-1">Php 500.00 recorded today</p>
                    </div>
                `;
            }
            if (incidents) {
                incidents.innerHTML = `
                    <div class="border rounded-lg p-3 bg-amber-50">
                        <p class="text-sm font-medium text-gray-800">Unknown RFID Access Attempt</p>
                        <p class="text-xs text-gray-500 mt-1">Gate 1 | 11:42 PM</p>
                    </div>
                    <div class="border rounded-lg p-3">
                        <p class="text-sm font-medium text-gray-800">No Bond Release Filed Yet</p>
                        <p class="text-xs text-gray-500 mt-1">1 completed permit still waiting for release form</p>
                    </div>
                `;
            }
            """
        )
        paint_manual_mock_charts(driver, "dashboard")
        save_focus_strip(
            "02b-dashboard-output.png",
            build_focus_panels(
                driver,
                [
                    ("Top Summary Cards", "statTotalMembers"),
                    ("Financial Overview", "financialChart"),
                    ("Access Events Today", "accessChart"),
                    ("Pending Approvals", "statPendingApprovals"),
                    ("Security Alerts", "dashboardSecurityIncidentsList"),
                ],
            ),
            title="Dashboard Output",
            subtitle="Focused output showing current dashboard totals, chart visuals, and active alerts.",
            columns=2,
        )
        dashboard_review_panels = [
            (
                "Step 1 Summary Card",
                highlighted_nearest_card_step(
                    driver,
                    "statTotalMembers",
                    callout_text="Start with the summary cards",
                    rounded=True,
                ),
            ),
            (
                "Step 2 Pending Card",
                highlighted_nearest_card_step(
                    driver,
                    "statPendingApprovals",
                    callout_text="Check pending approvals",
                    rounded=True,
                ),
            ),
            (
                "Step 3 Financial Chart",
                highlighted_nearest_card_step(
                    driver,
                    "financialChart",
                    callout_text="Review the financial overview",
                    rounded=True,
                ),
            ),
            (
                "Step 4 Alerts",
                highlighted_nearest_card_step(
                    driver,
                    "dashboardSecurityIncidentsList",
                    callout_text="Review active alerts",
                ),
            ),
        ]
        save_step_sequence("02c-dashboard-review", dashboard_review_panels)
        save_focus_strip(
            "02c-dashboard-review-diagram.png",
            dashboard_review_panels,
            title="Dashboard Review Steps",
            subtitle="Each step shows the whole dashboard panel while highlighting the part you should review first.",
            columns=2,
        )

        members = click_section(driver, "members")
        save_cropped_element(
            "03-members-directory.png",
            element_to_image(driver, members),
            bottom=1080,
        )

        add_member_btn = wait.until(EC.element_to_be_clickable((By.ID, "addMemberBtn")))
        driver.execute_script("arguments[0].click();", add_member_btn)
        add_member_modal = wait.until(
            EC.visibility_of_element_located((By.CSS_SELECTOR, "#addMemberModal > div:last-child"))
        )
        driver.execute_script(
            """
            const setValue = (id, value) => {
                const element = document.getElementById(id);
                if (!element) return;
                element.value = value;
                element.dispatchEvent(new Event('input', { bubbles: true }));
                element.dispatchEvent(new Event('change', { bubbles: true }));
            };
            setValue('memberFirstName', 'Maria');
            setValue('memberLastName', 'Santos');
            setValue('memberEmail', 'maria.santos@example.com');
            setValue('memberJoinedDate', '2026-04-01');
            setValue('memberStreetAddress', 'Bamboo Street');
            setValue('memberBlockNumber', '2');
            setValue('memberLotNumber', '3');
            setValue('memberContact', '09171234567');
            setValue('memberCategory', 'new');
            setValue('memberUnitType', 'inner_unit');
            if (typeof updateMemberUnitPreview === 'function') {
                updateMemberUnitPreview('memberStreetAddress', 'memberBlockNumber', 'memberLotNumber', 'memberUnit');
            }
            """,
        )
        time.sleep(0.5)
        add_member_modal_image = element_to_image(driver, add_member_modal)
        add_member_step_panels = [
            (
                "Step 1 Name",
                highlighted_panel(
                    driver,
                    add_member_modal,
                    [driver.find_element(By.ID, "memberFirstName"), driver.find_element(By.ID, "memberLastName")],
                    callout_text="Enter first and last name",
                ),
            ),
            (
                "Step 2 Profile",
                highlighted_panel(
                    driver,
                    add_member_modal,
                    [
                        driver.find_element(By.ID, "memberEmail"),
                        driver.find_element(By.ID, "memberJoinedDate"),
                        driver.find_element(By.ID, "memberCategory"),
                    ],
                    callout_text="Fill the profile details",
                ),
            ),
            (
                "Step 3 Address",
                highlighted_panel(
                    driver,
                    add_member_modal,
                    [
                        driver.find_element(By.ID, "memberStreetAddress"),
                        driver.find_element(By.ID, "memberBlockNumber"),
                        driver.find_element(By.ID, "memberLotNumber"),
                    ],
                    callout_text="Enter the address fields",
                ),
            ),
            (
                "Step 4 Unit And Contact",
                highlighted_panel(
                    driver,
                    add_member_modal,
                    [driver.find_element(By.ID, "memberUnit"), driver.find_element(By.ID, "memberContact")],
                    callout_text="Review the unit and contact",
                ),
            ),
            (
                "Step 5 Save",
                highlighted_panel(
                    driver,
                    add_member_modal,
                    driver.find_element(By.CSS_SELECTOR, "#addMemberForm button[type='submit']"),
                    callout_text="Click Add Member",
                ),
            ),
        ]
        capture_element(driver, add_member_modal, "04-add-member-modal.png")
        driver.execute_script("closeModal('addMember');")
        time.sleep(0.5)
        driver.execute_script(
            """
            const tbody = document.getElementById('membersTableBody');
            const countText = document.getElementById('membersCountText');
            if (tbody) {
                tbody.innerHTML = `
                    <tr class="hover:bg-gray-50">
                        <td class="py-4">
                            <div class="flex items-center gap-3">
                                <div class="w-10 h-10 rounded-full bg-gradient-to-br from-blue-500 to-cyan-600 flex items-center justify-center text-white font-bold text-sm">MS</div>
                                <div>
                                    <p class="font-medium">Maria Santos</p>
                                    <p class="text-sm text-gray-500">maria.santos@example.com</p>
                                    <p class="text-xs text-gray-400">Current monthly due: Php 1,000.00</p>
                                </div>
                            </div>
                        </td>
                        <td class="py-4">Bamboo Street Blk 2 Lot 3 UNIT: NVD-02-03</td>
                        <td class="py-4"><span class="bg-gray-100 text-gray-600 px-2 py-1 rounded text-sm">Not Assigned</span></td>
                        <td class="py-4">09171234567</td>
                        <td class="py-4"><span class="px-2 py-1 rounded text-xs bg-green-100 text-green-700">active</span></td>
                        <td class="py-4 text-sm text-gray-500">Just now</td>
                    </tr>
                `;
            }
            if (countText) {
                countText.textContent = 'Showing 1 of 1 members';
            }
            """
        )
        members = wait_for_visible_section(driver, "members")
        member_row = driver.find_element(By.CSS_SELECTOR, "#membersTableBody tr:first-child")
        member_row_image = trim_panel_whitespace(element_to_image(driver, driver.find_element(By.ID, "membersTableBody")))
        add_member_step_panels.append(
            (
                "Step 6 Member Added",
                highlighted_panel(
                    driver,
                    closest_white_card(driver, "membersCountText"),
                    member_row,
                    callout_text="New member appears here",
                ),
            )
        )
        save_step_sequence("04c-add-member", add_member_step_panels)
        save_focus_strip(
            "04c-add-member-diagram.png",
            add_member_step_panels,
            title="Add Member Steps",
            subtitle="Each step shows the exact fields and saved row used when adding one new member.",
            columns=2,
        )
        save_focus_strip(
            "04b-member-added-output.png",
            [
                ("Member Count Updated", trim_panel_whitespace(element_to_image(driver, driver.find_element(By.ID, "membersCountText")))),
                ("New Member Row", member_row_image),
            ],
            title="Member Added Output",
            subtitle="Focused output after a new member appears in the directory and the member count refreshes.",
            columns=1,
        )

        financial = click_section(driver, "financial")
        paint_manual_mock_charts(driver, "financial")
        save_focus_strip(
            "05-financial-operations.png",
            build_focus_panels(
                driver,
                [
                    ("Post Payment", "financialContributionAmount"),
                    ("Income Totals & Averages", "incomeExpenseTotalIncome"),
                    ("Income vs Expenses", "incomeExpenseChart"),
                    ("Collection Rate", "standingCollectionRate"),
                    ("Standing Mix", "standingCompositionChart"),
                    ("Collection by Month", "collectionChart"),
                    ("Monthly Snapshot", "financialCollectionBreakdownBody"),
                    ("Payment Plans", "paymentPlansList"),
                    ("Rental Proceeds", "rentalProceedsSummaryList"),
                ],
            ),
            title="Financial Operations",
            subtitle="Focused financial view with chart panels, collection metrics, plans, and rental proceeds.",
            columns=2,
        )
        driver.execute_script(
            """
            const dueEffectiveDate = document.getElementById('financeDueEffectiveDate');
            const dueAmount = document.getElementById('financeMonthlyDueAmount');
            const dueEndorsedBy = document.getElementById('financeDueEndorsedBy');
            const dueApprovedBy = document.getElementById('financeDueApprovedBy');
            const dueNotes = document.getElementById('financeDueNotes');
            const duesStatus = document.getElementById('financeYearlyDuesStatus');
            const duesList = document.getElementById('financeYearlyDuesList');
            const paymentStatus = document.getElementById('financialContributionStatus');
            const paymentHint = document.getElementById('financialContributionPolicyHint');
            const standingBody = document.getElementById('financeStandingBody');
            const standingStatus = document.getElementById('financeStandingStatus');
            const plansList = document.getElementById('paymentPlansList');
            const rentalOrdersList = document.getElementById('rentalOrdersList');
            const transactionStatus = document.getElementById('financialTransactionStatus');
            const transactionsBody = document.getElementById('financialTransactionsBody');
            const financialCountText = document.getElementById('financialCountText');
            const incomeTotal = document.getElementById('incomeExpenseTotalIncome');
            const expenseTotal = document.getElementById('incomeExpenseTotalExpense');
            const incomeAverage = document.getElementById('incomeExpenseAverageIncome');
            const expenseAverage = document.getElementById('incomeExpenseAverageExpense');
            const collectionRate = document.getElementById('standingCollectionRate');
            const collectionRateSubtext = document.getElementById('standingCollectionRateSubtext');
            const paidMembers = document.getElementById('standingPaidMembers');
            const paidMembersSubtext = document.getElementById('standingPaidMembersSubtext');
            const receivable = document.getElementById('standingAccountsReceivable');
            const receivableSubtext = document.getElementById('standingAccountsReceivableSubtext');
            const collectionBreakdownBody = document.getElementById('financialCollectionBreakdownBody');
            const collectionSummaryNote = document.getElementById('collectionChartSummaryNote');
            if (dueEffectiveDate) dueEffectiveDate.value = '2026-07-01';
            if (dueAmount) {
                dueAmount.value = '1000';
            }
            if (dueEndorsedBy) dueEndorsedBy.value = 'Board Finance Committee';
            if (dueApprovedBy) dueApprovedBy.value = 'Board of Directors';
            if (dueNotes) dueNotes.value = 'Board-approved mid-year update.';
            if (duesStatus) {
                duesStatus.className = 'text-sm text-green-600';
                duesStatus.textContent = 'Monthly due change saved.';
            }
            if (duesList) {
                duesList.innerHTML = `
                    <div class="flex items-center justify-between rounded-lg border px-3 py-2">
                        <span class="text-sm text-gray-700">2026-07-01</span>
                        <span class="text-sm font-medium text-gray-900">Php 1,000.00</span>
                    </div>
                    <div class="flex items-center justify-between rounded-lg border px-3 py-2">
                        <span class="text-sm text-gray-700">2026-02-01</span>
                        <span class="text-sm font-medium text-gray-900">Php 900.00</span>
                    </div>
                `;
            }
            if (paymentHint) {
                paymentHint.textContent = 'Payments post as running credit. Php 1,000.00 is deducted monthly for the active year, and extra credit carries forward.';
            }
            if (paymentStatus) {
                paymentStatus.className = 'text-sm text-green-600';
                paymentStatus.textContent = 'Payment recorded. The member ledger will auto-apply the credit across monthly dues and carry any extra forward.';
            }
            if (standingBody) {
                standingBody.innerHTML = `
                    <tr>
                        <td class="py-3 text-sm">Maria Santos</td>
                        <td class="py-3 text-sm text-gray-500">Bamboo Street Blk 2 Lot 3 UNIT: NVD-02-03</td>
                        <td class="py-3 text-sm">0</td>
                        <td class="py-3 text-sm">Php 0.00<div class="text-xs text-green-600">Credit Php 500.00</div></td>
                        <td class="py-3 text-sm"><span class="px-2 py-1 rounded text-xs bg-green-100 text-green-700">Good Standing</span></td>
                    </tr>
                    <tr>
                        <td class="py-3 text-sm">Jose Reyes</td>
                        <td class="py-3 text-sm text-gray-500">Cedar Lane Blk 5 Lot 11 UNIT: NVD-05-11</td>
                        <td class="py-3 text-sm">3</td>
                        <td class="py-3 text-sm">Php 3,000.00</td>
                        <td class="py-3 text-sm"><span class="px-2 py-1 rounded text-xs bg-red-100 text-red-700">Delinquent</span></td>
                    </tr>
                    <tr>
                        <td class="py-3 text-sm">Ana Rivera</td>
                        <td class="py-3 text-sm text-gray-500">Acacia Road Blk 1 Lot 4 UNIT: NVD-01-04</td>
                        <td class="py-3 text-sm">2</td>
                        <td class="py-3 text-sm">Php 2,000.00</td>
                        <td class="py-3 text-sm"><span class="px-2 py-1 rounded text-xs bg-purple-100 text-purple-700">Dormant</span></td>
                    </tr>
                `;
            }
            if (standingStatus) {
                standingStatus.className = 'text-sm text-gray-500 mt-4';
                standingStatus.textContent = 'Up-to-Date | Good: 1 | Delinquent: 1 | Dormant: 1 | Showing 3 member(s)';
            }
            if (plansList) {
                plansList.innerHTML = `
                    <div class="border rounded-lg p-3">
                        <p class="text-sm font-medium text-gray-800">Outstanding Balance Plan - 24 Months</p>
                        <p class="text-xs text-gray-500 mt-1">Brian Santos | Php 10,124.50 total | 24 months</p>
                        <p class="text-xs text-indigo-600 mt-2">Estimated monthly installment: Php 421.86</p>
                    </div>
                `;
            }
            if (rentalOrdersList) {
                rentalOrdersList.innerHTML = `
                    <div class="border rounded-lg p-3">
                        <p class="text-sm font-medium text-gray-800">Clubhouse Rental</p>
                        <p class="text-xs text-gray-500 mt-1">Ana Rivera | 2026-04-15 1:00 PM to 7:00 PM</p>
                        <p class="text-xs text-green-700 mt-2">Rate locked at Php 2,150.00 including cash bond.</p>
                    </div>
                `;
            }
            if (transactionsBody) {
                transactionsBody.innerHTML = `
                    <tr class="divide-y">
                        <td class="py-3 text-sm">CON-101</td>
                        <td class="py-3 text-sm">2026-03-31</td>
                        <td class="py-3 text-sm">Member Payment - Maria Santos</td>
                        <td class="py-3 text-sm">Income</td>
                        <td class="py-3 text-sm">Php 3,500.00</td>
                        <td class="py-3 text-sm"><span class="px-2 py-1 rounded text-xs bg-green-100 text-green-700">posted</span></td>
                    </tr>
                    <tr class="divide-y">
                        <td class="py-3 text-sm">TXN-77</td>
                        <td class="py-3 text-sm">2026-03-31</td>
                        <td class="py-3 text-sm">Admin Fee - Maria Santos canopy permit</td>
                        <td class="py-3 text-sm">Income</td>
                        <td class="py-3 text-sm">Php 500.00</td>
                        <td class="py-3 text-sm"><span class="px-2 py-1 rounded text-xs bg-blue-100 text-blue-700">recorded</span></td>
                    </tr>
                `;
            }
            if (transactionStatus) {
                transactionStatus.className = 'text-sm text-green-600';
                transactionStatus.textContent = 'Transaction recorded successfully.';
            }
            if (financialCountText) {
                financialCountText.textContent = 'Showing 2 of 2 transactions';
            }
            if (incomeTotal) incomeTotal.textContent = 'Php 224,500.00';
            if (expenseTotal) expenseTotal.textContent = 'Php 132,350.00';
            if (incomeAverage) incomeAverage.textContent = 'Php 56,125.00';
            if (expenseAverage) expenseAverage.textContent = 'Php 33,087.50';
            if (collectionRate) collectionRate.textContent = '56.7%';
            if (collectionRateSubtext) collectionRateSubtext.textContent = '61.4% due collected | Up-to-Date (Feb 2026 to Apr 2026)';
            if (paidMembers) paidMembers.textContent = '17 / 30';
            if (paidMembersSubtext) paidMembersSubtext.textContent = 'Fully paid in Up-to-Date (Feb 2026 to Apr 2026)';
            if (receivable) receivable.textContent = 'Php 18,450.00';
            if (receivableSubtext) receivableSubtext.textContent = '13 unpaid or partial account(s) | Up-to-Date (Feb 2026 to Apr 2026)';
            if (collectionSummaryNote) {
                collectionSummaryNote.textContent = '17 of 30 members fully paid | Receivables Php 18,450.00 | Up-to-Date (Feb 2026 to Apr 2026)';
            }
            if (collectionBreakdownBody) {
                collectionBreakdownBody.innerHTML = `
                    <tr><td class="py-3 pr-3 font-medium text-gray-800">Jan</td><td class="py-3 px-3 text-gray-700">Php 38,100.00</td><td class="py-3 px-3 text-gray-700">19 / 30</td><td class="py-3 px-3 text-gray-700">63.3%</td><td class="py-3 pl-3 text-gray-700">Php 11,900.00</td></tr>
                    <tr><td class="py-3 pr-3 font-medium text-gray-800">Feb</td><td class="py-3 px-3 text-gray-700">Php 40,250.00</td><td class="py-3 px-3 text-gray-700">20 / 30</td><td class="py-3 px-3 text-gray-700">66.7%</td><td class="py-3 pl-3 text-gray-700">Php 10,650.00</td></tr>
                    <tr><td class="py-3 pr-3 font-medium text-gray-800">Mar</td><td class="py-3 px-3 text-gray-700">Php 43,600.00</td><td class="py-3 px-3 text-gray-700">22 / 30</td><td class="py-3 px-3 text-gray-700">73.3%</td><td class="py-3 pl-3 text-gray-700">Php 8,900.00</td></tr>
                    <tr><td class="py-3 pr-3 font-medium text-gray-800">Apr</td><td class="py-3 px-3 text-gray-700">Php 47,150.00</td><td class="py-3 px-3 text-gray-700">24 / 30</td><td class="py-3 px-3 text-gray-700">80.0%</td><td class="py-3 pl-3 text-gray-700">Php 6,250.00</td></tr>
                `;
            }
            """
        )
        paint_manual_mock_charts(driver, "financial")
        time.sleep(0.6)
        monthly_due_card = closest_white_card(driver, "financeDueEffectiveDate")
        monthly_due_step_panels = [
            (
                "Step 1 Effective Date",
                highlighted_panel(
                    driver,
                    monthly_due_card,
                    driver.find_element(By.ID, "financeDueEffectiveDate"),
                    callout_text="Set the effective date",
                ),
            ),
            (
                "Step 2 Monthly Due",
                highlighted_panel(
                    driver,
                    monthly_due_card,
                    driver.find_element(By.ID, "financeMonthlyDueAmount"),
                    callout_text="Enter the monthly due",
                ),
            ),
            (
                "Step 3 Endorsed By",
                highlighted_panel(
                    driver,
                    monthly_due_card,
                    driver.find_element(By.ID, "financeDueEndorsedBy"),
                    callout_text="Enter who endorsed it",
                ),
            ),
            (
                "Step 4 Approved By",
                highlighted_panel(
                    driver,
                    monthly_due_card,
                    driver.find_element(By.ID, "financeDueApprovedBy"),
                    callout_text="Enter who approved it",
                ),
            ),
            (
                "Step 5 Save Due Rate",
                highlighted_panel(
                    driver,
                    monthly_due_card,
                    driver.find_element(By.CSS_SELECTOR, "#financeYearlyDuesForm button[type='submit']"),
                    callout_text="Save the due rate",
                ),
            ),
        ]
        save_step_sequence("05b-monthly-due", monthly_due_step_panels)
        save_focus_strip(
            "05b-financial-output.png",
            [("Saved Dues Change", section_panel(driver, "financeYearlyDuesList"))],
            title="Monthly Due Output",
            subtitle="Expected output after saving a new monthly due schedule entry.",
        )
        driver.execute_script(
            """
            const member = document.getElementById('financialContributionMember');
            const amount = document.getElementById('financialContributionAmount');
            const scope = document.getElementById('financialContributionScope');
            const coverage = document.getElementById('financialContributionCoverageMode');
            const method = document.getElementById('financialContributionMethod');
            const reference = document.getElementById('financialContributionReference');
            if (member) {
                member.innerHTML = '<option value=\"1\">Maria Santos</option>';
                member.value = '1';
                member.dispatchEvent(new Event('change', { bubbles: true }));
            }
            if (amount) amount.value = '2000';
            if (scope) scope.value = 'current';
            if (coverage) coverage.value = 'monthly';
            if (method) method.value = 'cash';
            if (reference) reference.value = 'OR-2026-0410';
            """
        )
        post_payment_card = closest_white_card(driver, "financialContributionMember")
        post_payment_step_panels = [
            (
                "Step 1 Active Rate",
                highlighted_nearest_card_step(
                    driver,
                    "financeYearlyDuesList",
                    callout_text="Confirm the active due rate",
                ),
            ),
            (
                "Step 2 Select Member",
                highlighted_panel(
                    driver,
                    post_payment_card,
                    driver.find_element(By.ID, "financialContributionMember"),
                    callout_text="Select the member",
                ),
            ),
            (
                "Step 3 Enter Amount",
                highlighted_panel(
                    driver,
                    post_payment_card,
                    driver.find_element(By.ID, "financialContributionAmount"),
                    callout_text="Enter the amount paid",
                ),
            ),
            (
                "Step 4 Scope And Coverage",
                highlighted_panel(
                    driver,
                    post_payment_card,
                    [
                        driver.find_element(By.ID, "financialContributionScope"),
                        driver.find_element(By.ID, "financialContributionCoverageMode"),
                    ],
                    callout_text="Choose scope and coverage",
                ),
            ),
            (
                "Step 5 Method And Reference",
                highlighted_panel(
                    driver,
                    post_payment_card,
                    [
                        driver.find_element(By.ID, "financialContributionMethod"),
                        driver.find_element(By.ID, "financialContributionReference"),
                    ],
                    callout_text="Add method and reference",
                ),
            ),
            (
                "Step 6 Post Payment",
                highlighted_panel(
                    driver,
                    post_payment_card,
                    driver.find_element(By.CSS_SELECTOR, "#financialContributionForm button[type='submit']"),
                    callout_text="Click Post Payment",
                ),
            ),
            (
                "Step 7 Review Result",
                highlighted_nearest_card_step(
                    driver,
                    "financeStandingBody",
                    callout_text="Review the updated standing",
                ),
            ),
        ]
        save_step_sequence("05c-post-payment", post_payment_step_panels)
        save_focus_strip(
            "05c-post-payment-diagram.png",
            post_payment_step_panels,
            title="Post Payment Steps",
            subtitle="Each step shows the exact control that changes while posting one member payment.",
            columns=2,
        )
        save_focus_strip(
            "05d-post-payment-output.png",
            build_focus_panels(
                driver,
                [
                    ("Payment Saved", "financialContributionStatus"),
                    ("Member Standing", "financeStandingBody"),
                    ("Ledger Entry", "financialTransactionsBody"),
                ],
            ),
            title="Post Payment Output",
            subtitle="Expected output after a payment is posted and the finance view refreshes.",
            columns=1,
        )
        driver.execute_script(
            """
            const group = document.getElementById('financialTransactionGroup');
            const type = document.getElementById('financialTransactionType');
            const amount = document.getElementById('financialTransactionAmount');
            const member = document.getElementById('financialTransactionMember');
            const documentId = document.getElementById('financialTransactionDocumentId');
            const description = document.getElementById('financialTransactionDescription');
            if (group) {
                group.value = 'construction_admin_fee';
                group.dispatchEvent(new Event('change', { bubbles: true }));
            }
            if (type) type.value = 'income';
            if (amount) amount.value = '500';
            if (member) {
                member.innerHTML = '<option value=\"1\">Maria Santos</option>';
                member.value = '1';
            }
            if (documentId) documentId.value = '18';
            if (description) description.value = 'Canopy permit admin fee';
            """
        )
        transaction_card = closest_white_card(driver, "financialTransactionGroup")
        transaction_step_panels = [
            (
                "Step 1 Flow",
                highlighted_panel(
                    driver,
                    transaction_card,
                    driver.find_element(By.ID, "financialTransactionGroup"),
                    callout_text="Choose the transaction flow",
                ),
            ),
            (
                "Step 2 Amount",
                highlighted_panel(
                    driver,
                    transaction_card,
                    driver.find_element(By.ID, "financialTransactionAmount"),
                    callout_text="Enter the amount",
                ),
            ),
            (
                "Step 3 Member",
                highlighted_panel(
                    driver,
                    transaction_card,
                    driver.find_element(By.ID, "financialTransactionMember"),
                    callout_text="Select the member",
                ),
            ),
            (
                "Step 4 Related Document",
                highlighted_panel(
                    driver,
                    transaction_card,
                    driver.find_element(By.ID, "financialTransactionDocumentId"),
                    callout_text="Link the related document",
                ),
            ),
            (
                "Step 5 Description",
                highlighted_panel(
                    driver,
                    transaction_card,
                    driver.find_element(By.ID, "financialTransactionDescription"),
                    callout_text="Describe the transaction",
                ),
            ),
            (
                "Step 6 Save Transaction",
                highlighted_panel(
                    driver,
                    transaction_card,
                    driver.find_element(By.CSS_SELECTOR, "#financialTransactionForm button[type='submit']"),
                    callout_text="Save the transaction",
                ),
            ),
        ]
        save_step_sequence("05e-transaction", transaction_step_panels)
        save_focus_strip(
            "05e-transaction-output.png",
            build_focus_panels(
                driver,
                [
                    ("Transaction Saved", "financialTransactionStatus"),
                    ("Transaction Ledger", "financialTransactionsBody"),
                ],
            ),
            title="Transaction Output",
            subtitle="Expected output after recording an income or expense transaction.",
            columns=1,
        )
        driver.execute_script(
            """
            const planMember = document.getElementById('paymentPlanMember');
            const installments = document.getElementById('paymentPlanInstallments');
            const startMonth = document.getElementById('paymentPlanStartMonth');
            const title = document.getElementById('paymentPlanTitle');
            if (planMember) {
                planMember.innerHTML = '<option value=\"2\">Brian Santos</option>';
                planMember.value = '2';
                planMember.dispatchEvent(new Event('change', { bubbles: true }));
            }
            if (installments) installments.value = '24';
            if (startMonth) startMonth.value = '2026-05';
            if (title) title.value = 'Brian Santos 24-Month Recovery Plan';
            const estimate = document.getElementById('paymentPlanEstimate');
            const display = document.getElementById('paymentPlanOutstandingDisplay');
            const note = document.getElementById('paymentPlanOutstandingNote');
            if (display) display.textContent = 'Php 10,124.50';
            if (note) note.textContent = 'Outstanding balance loaded from member ledger.';
            if (estimate) estimate.textContent = '24 months | Approx. Php 421.85 per month';
            """
        )
        payment_plan_card = closest_white_card(driver, "paymentPlanMember")
        payment_plan_step_panels = [
            (
                "Step 1 Member",
                highlighted_panel(
                    driver,
                    payment_plan_card,
                    driver.find_element(By.ID, "paymentPlanMember"),
                    callout_text="Select the member",
                ),
            ),
            (
                "Step 2 Outstanding Balance",
                highlighted_panel(
                    driver,
                    payment_plan_card,
                    driver.find_element(By.ID, "paymentPlanOutstandingDisplay"),
                    callout_text="Review the outstanding balance",
                ),
            ),
            (
                "Step 3 Plan Term",
                highlighted_panel(
                    driver,
                    payment_plan_card,
                    driver.find_element(By.ID, "paymentPlanInstallments"),
                    callout_text="Choose the plan term",
                ),
            ),
            (
                "Step 4 Start Month",
                highlighted_panel(
                    driver,
                    payment_plan_card,
                    driver.find_element(By.ID, "paymentPlanStartMonth"),
                    callout_text="Set the start month",
                ),
            ),
            (
                "Step 5 Plan Title",
                highlighted_panel(
                    driver,
                    payment_plan_card,
                    driver.find_element(By.ID, "paymentPlanTitle"),
                    callout_text="Enter the plan title",
                ),
            ),
            (
                "Step 6 Create Plan",
                highlighted_panel(
                    driver,
                    payment_plan_card,
                    driver.find_element(By.CSS_SELECTOR, "#paymentPlanForm button[type='submit']"),
                    callout_text="Create the payment plan",
                ),
            ),
        ]
        save_step_sequence("05f-payment-plan", payment_plan_step_panels)
        save_focus_strip(
            "05f-payment-plan-output.png",
            [("Payment Plan Saved", section_panel(driver, "paymentPlansList"))],
            title="Payment Plan Output",
            subtitle="Expected output after creating a payment plan from a member's outstanding balance.",
        )
        save_focus_strip(
            "05g-rental-output.png",
            [("Rental Order Saved", section_panel(driver, "rentalOrdersList"))],
            title="Rental Output",
            subtitle="Expected output after saving a rental request and pricing it under HOA rules.",
        )
        driver.execute_script(
            """
            const item = document.getElementById('rentalItemSelect');
            const memberId = document.getElementById('rentalOrderMemberId');
            const term = document.getElementById('rentalOrderTerm');
            const start = document.getElementById('rentalOrderStart');
            const end = document.getElementById('rentalOrderEnd');
            const notes = document.getElementById('rentalOrderNotes');
            if (item) {
                item.innerHTML = '<option value=\"clubhouse\">Clubhouse</option>';
                item.value = 'clubhouse';
                item.dispatchEvent(new Event('change', { bubbles: true }));
            }
            if (memberId) memberId.value = '1';
            if (term) term.value = 'event';
            if (start) start.value = '2026-04-18T13:00';
            if (end) end.value = '2026-04-18T19:00';
            if (notes) notes.value = 'Birthday celebration';
            """
        )
        rental_card = closest_white_card(driver, "rentalItemSelect")
        rental_step_panels = [
            (
                "Step 1 Rental Type",
                highlighted_panel(
                    driver,
                    rental_card,
                    driver.find_element(By.ID, "rentalItemSelect"),
                    callout_text="Choose the rental type",
                ),
            ),
            (
                "Step 2 Member ID",
                highlighted_panel(
                    driver,
                    rental_card,
                    driver.find_element(By.ID, "rentalOrderMemberId"),
                    callout_text="Enter the member ID",
                ),
            ),
            (
                "Step 3 Term",
                highlighted_panel(
                    driver,
                    rental_card,
                    driver.find_element(By.ID, "rentalOrderTerm"),
                    callout_text="Choose the rental term",
                ),
            ),
            (
                "Step 4 Date And Time",
                highlighted_panel(
                    driver,
                    rental_card,
                    [driver.find_element(By.ID, "rentalOrderStart"), driver.find_element(By.ID, "rentalOrderEnd")],
                    callout_text="Set the date and time",
                ),
            ),
            (
                "Step 5 Notes",
                highlighted_panel(
                    driver,
                    rental_card,
                    driver.find_element(By.ID, "rentalOrderNotes"),
                    callout_text="Add rental notes",
                ),
            ),
            (
                "Step 6 Create Order",
                highlighted_panel(
                    driver,
                    rental_card,
                    driver.find_element(By.CSS_SELECTOR, "#rentalOrderForm button[type='submit']"),
                    callout_text="Create the order",
                ),
            ),
            (
                "Step 7 Saved Order",
                highlighted_nearest_card_step(
                    driver,
                    "rentalOrdersList",
                    callout_text="Review the saved rental order",
                ),
            ),
        ]
        save_step_sequence("05g-rental", rental_step_panels)
        save_focus_strip(
            "14d-workflow-d-steps.png",
            rental_step_panels,
            title="Workflow D Step Panels",
            subtitle="Each rental step shows the exact field that changes before the order appears in the list.",
            columns=2,
        )
        save_focus_strip(
            "05h-standing-output.png",
            build_focus_panels(
                driver,
                [
                    ("Standing Mix", "standingCompositionChart"),
                    ("Member Standing Updated", "financeStandingBody"),
                ],
            ),
            title="Member Standing Output",
            subtitle="Expected output after member standing is recalculated and the standing mix chart refreshes.",
            columns=2,
        )

        security = click_section(driver, "security")
        save_lane_flow_diagram(
            "06d-rfid-overview-diagram.png",
            title="RFID Overview Diagram",
            subtitle="How one reader tap becomes enrollment, attendance, or access records inside the dashboard.",
            column_titles=("What Happens At The Reader", "What The Dashboard Does", "What You See After"),
            header_symbols=("scan", "dashboard", "output"),
            lanes=[
                {
                    "label": "Enrollment",
                    "color": "#1d4ed8",
                    "symbol": "card",
                    "source": "A staff user starts capture and taps an unassigned RFID card on the local reader.",
                    "action": "The Security tab reads the UID and prepares it for linking to the selected member or admin account.",
                    "result": "The Captured Card field fills in and the card can be assigned to that account.",
                },
                {
                    "label": "Attendance",
                    "color": "#7c3aed",
                    "symbol": "meeting",
                    "source": "A member taps an assigned card while an attendance session is open in Meeting Attendance.",
                    "action": "The system matches the UID to the member and writes an attendance record for the active session.",
                    "result": "Attendance count increases and the member is listed under the active or recent meeting session.",
                },
                {
                    "label": "Access",
                    "color": "#059669",
                    "symbol": "gate",
                    "source": "A member or admin taps an assigned card during RFID access monitoring on the connected reader.",
                    "action": "The dashboard records the resulting access event and updates the RFID monitoring panels.",
                    "result": "Access Log refreshes and Incidents update when the event is unusual, denied, or off-hours.",
                },
            ],
        )
        driver.execute_script(
            """
            const targetType = document.getElementById('rfidEnrollmentTargetType');
            const targetId = document.getElementById('rfidEnrollmentTargetId');
            if (targetType) targetType.value = 'member';
            if (targetId) {
                targetId.innerHTML = '<option value=\"1\">Maria Santos (Bamboo Street Blk 2 Lot 3)</option>';
                targetId.value = '1';
            }
            """
        )
        save_focus_strip(
            "06-security-rfid.png",
            build_focus_panels(
                driver,
                [
                    ("RFID Enrollment", "rfidEnrollmentCard"),
                    ("Meeting Attendance", "meetingReaderStatus"),
                    ("Access Status", "securityAccessPointsStatus"),
                    ("Access Log", "securityAccessLogList"),
                ],
            ),
            title="Security And RFID",
            subtitle="Focused view of card enrollment, meeting attendance, and access monitoring.",
            columns=2,
        )
        rfid_enrollment_card = driver.find_element(By.ID, "rfidEnrollmentCard")
        driver.execute_script(
            """
            document.getElementById('rfidEnrollmentUid').textContent = '04A1B2C3D4';
            document.getElementById('rfidEnrollmentMeta').textContent = 'Captured from local reader for Maria Santos (B-203).';
            document.getElementById('rfidEnrollmentStatus').className = 'text-sm mt-4 text-green-600';
            document.getElementById('rfidEnrollmentStatus').textContent = 'UID captured. Click Assign Card to link it to the selected account.';
            document.getElementById('rfidEnrollmentScannerState').textContent = 'Capture complete';
            document.getElementById('rfidEnrollmentCountdown').textContent = 'Review the captured UID, then assign the card.';
            document.getElementById('rfidEnrollmentAssignBtn').disabled = false;
            """
        )
        rfid_enrollment_step_panels = [
            (
                "Step 1 Target Type",
                highlighted_panel(
                    driver,
                    rfid_enrollment_card,
                    driver.find_element(By.ID, "rfidEnrollmentTargetType"),
                    callout_text="Choose the target type",
                ),
            ),
            (
                "Step 2 Target Account",
                highlighted_panel(
                    driver,
                    rfid_enrollment_card,
                    driver.find_element(By.ID, "rfidEnrollmentTargetId"),
                    callout_text="Select the target account",
                ),
            ),
            (
                "Step 3 Start Capture",
                highlighted_panel(
                    driver,
                    rfid_enrollment_card,
                    driver.find_element(By.ID, "rfidEnrollmentStartBtn"),
                    callout_text="Start card capture",
                ),
            ),
            (
                "Step 4 Captured UID",
                highlighted_panel(
                    driver,
                    rfid_enrollment_card,
                    driver.find_element(By.ID, "rfidEnrollmentUid"),
                    callout_text="Review the captured UID",
                ),
            ),
            (
                "Step 5 Assign Card",
                highlighted_panel(
                    driver,
                    rfid_enrollment_card,
                    driver.find_element(By.ID, "rfidEnrollmentAssignBtn"),
                    callout_text="Assign the captured card",
                ),
            ),
        ]
        save_step_sequence("06e-rfid-enrollment", rfid_enrollment_step_panels)
        save_focus_strip(
            "06e-rfid-enrollment-flow.png",
            rfid_enrollment_step_panels,
            title="RFID Enrollment Flow",
            subtitle="Each step keeps the full RFID enrollment panel visible and highlights the control being used.",
            columns=2,
        )
        save_focus_strip(
            "06b-rfid-enrollment-output.png",
            [("Captured Card Ready To Assign", section_panel(driver, "rfidEnrollmentCard"))],
            title="RFID Enrollment Output",
            subtitle="What the enrollment card should show after the reader captures a UID successfully.",
        )
        driver.execute_script(
            """
            const meetingTitle = document.getElementById('meetingSessionTitle');
            if (meetingTitle) meetingTitle.value = 'HOA General Meeting';
            """
        )
        meeting_card = closest_white_card(driver, "meetingSessionTitle")
        save_focus_strip(
            "14a-workflow-a-steps.png",
            [
                ("Step 1 Member Name", add_member_step_panels[0][1]),
                ("Step 2 Member Saved", add_member_step_panels[5][1]),
                ("Step 3 RFID Target", rfid_enrollment_step_panels[0][1]),
                ("Step 4 Start Capture", rfid_enrollment_step_panels[2][1]),
                ("Step 5 Captured UID", rfid_enrollment_step_panels[3][1]),
                ("Step 6 Assign Card", rfid_enrollment_step_panels[4][1]),
            ],
            title="Workflow A Step Panels",
            subtitle="Each workflow step keeps the main panel visible so the reader can follow the member-to-RFID flow more easily.",
            columns=2,
        )
        save_step_sequence(
            "14a-workflow-a",
            [
                ("Step 1 Member Name", add_member_step_panels[0][1]),
                ("Step 2 Member Saved", add_member_step_panels[5][1]),
                ("Step 3 RFID Target", rfid_enrollment_step_panels[0][1]),
                ("Step 4 Start Capture", rfid_enrollment_step_panels[2][1]),
                ("Step 5 Captured UID", rfid_enrollment_step_panels[3][1]),
                ("Step 6 Assign Card", rfid_enrollment_step_panels[4][1]),
            ],
        )
        driver.execute_script(
            """
            document.getElementById('meetingActiveTitle').textContent = 'HOA General Meeting';
            document.getElementById('meetingActiveMeta').textContent = 'Started 2026-03-31 7:00 PM | Recorder: Manual Staff';
            document.getElementById('meetingActiveAttendance').textContent = 'Attendance: 18';
            document.getElementById('meetingReaderStatus').className = 'text-sm text-green-600 mt-3';
            document.getElementById('meetingReaderStatus').textContent = 'Attendance logged for Maria Santos.';
            document.getElementById('meetingReaderScanBtn').disabled = false;
            document.getElementById('meetingCloseBtn').disabled = false;
            document.getElementById('meetingSessionsList').innerHTML = `
                <div class="border rounded-lg p-3">
                    <p class="text-sm font-medium text-gray-800">HOA General Meeting</p>
                    <p class="text-xs text-gray-500 mt-1">18 attendees | active session</p>
                </div>
                <div class="border rounded-lg p-3">
                    <p class="text-sm font-medium text-gray-800">Committee Meeting</p>
                    <p class="text-xs text-gray-500 mt-1">12 attendees | closed</p>
                </div>
            `;
            document.getElementById('securityAccessPointsStatus').innerHTML = `
                <div class="rounded-xl border bg-green-50 px-4 py-3">
                    <p class="text-xs uppercase tracking-wide text-gray-500">Readers</p>
                    <p class="text-lg font-semibold text-gray-800 mt-1">2 / 2 Active</p>
                </div>
                <div class="rounded-xl border bg-blue-50 px-4 py-3">
                    <p class="text-xs uppercase tracking-wide text-gray-500">Cards</p>
                    <p class="text-lg font-semibold text-gray-800 mt-1">184 Assigned</p>
                </div>
                <div class="rounded-xl border bg-indigo-50 px-4 py-3">
                    <p class="text-xs uppercase tracking-wide text-gray-500">Access Today</p>
                    <p class="text-lg font-semibold text-gray-800 mt-1">126 Events</p>
                </div>
                <div class="rounded-xl border bg-amber-50 px-4 py-3">
                    <p class="text-xs uppercase tracking-wide text-gray-500">Incidents</p>
                    <p class="text-lg font-semibold text-gray-800 mt-1">3 Needs Review</p>
                </div>
            `;
            document.getElementById('securityAccessLogList').innerHTML = `
                <div class="border rounded-lg p-3">
                    <p class="text-sm font-medium text-gray-800">Maria Santos</p>
                    <p class="text-xs text-gray-500 mt-1">Entry | Gate 1 | 7:14 PM</p>
                </div>
                <div class="border rounded-lg p-3">
                    <p class="text-sm font-medium text-gray-800">Jose Reyes</p>
                    <p class="text-xs text-gray-500 mt-1">Exit | Gate 1 | 6:52 PM</p>
                </div>
            `;
            document.getElementById('securityIncidentsList').innerHTML = `
                <div class="border rounded-lg p-3 bg-amber-50">
                    <p class="text-sm font-medium text-gray-800">Off-hours Access Event</p>
                    <p class="text-xs text-gray-600 mt-1">Unknown RFID attempted entry at 11:42 PM.</p>
                </div>
            `;
            """
        )
        rfid_attendance_step_panels = [
            (
                "Step 1 Session Title",
                highlighted_panel(
                    driver,
                    meeting_card,
                    driver.find_element(By.ID, "meetingSessionTitle"),
                    callout_text="Enter the meeting title",
                ),
            ),
            (
                "Step 2 Start Session",
                highlighted_panel(
                    driver,
                    meeting_card,
                    driver.find_element(By.CSS_SELECTOR, "#meetingStartForm button[type='submit']"),
                    callout_text="Start the meeting session",
                ),
            ),
            (
                "Step 3 Scan Attendance",
                highlighted_panel(
                    driver,
                    meeting_card,
                    driver.find_element(By.ID, "meetingReaderScanBtn"),
                    callout_text="Scan attendance with the reader",
                ),
            ),
            (
                "Step 4 Attendance Count",
                highlighted_panel(
                    driver,
                    meeting_card,
                    driver.find_element(By.ID, "meetingActiveAttendance"),
                    callout_text="Attendance count updates here",
                ),
            ),
            (
                "Step 5 Session Saved",
                highlighted_nearest_card_step(
                    driver,
                    "meetingSessionsList",
                    callout_text="Review the saved session list",
                ),
            ),
        ]
        save_step_sequence("06f-rfid-attendance", rfid_attendance_step_panels)
        save_focus_strip(
            "06f-rfid-attendance-flow.png",
            rfid_attendance_step_panels,
            title="RFID Meeting Attendance Flow",
            subtitle="Each step shows the actual meeting-attendance control used during one RFID attendance session.",
            columns=2,
        )
        rfid_access_step_panels = [
            (
                "Step 1 Reader Status",
                highlighted_nearest_card_step(
                    driver,
                    "securityAccessPointsStatus",
                    callout_text="Check reader and access status",
                ),
            ),
            (
                "Step 2 Access Log",
                highlighted_nearest_card_step(
                    driver,
                    "securityAccessLogList",
                    callout_text="Review the access log",
                ),
            ),
            (
                "Step 3 Incident Check",
                highlighted_nearest_card_step(
                    driver,
                    "securityIncidentsList",
                    callout_text="Check incident follow-up",
                ),
            ),
        ]
        save_step_sequence("06g-rfid-access", rfid_access_step_panels)
        save_focus_strip(
            "06g-rfid-access-flow.png",
            rfid_access_step_panels,
            title="RFID Access Review Flow",
            subtitle="Use these snippets to review reader status, the latest access log, and incident follow-up from the RFID tab.",
            columns=2,
        )
        time.sleep(0.6)
        save_focus_strip(
            "06c-security-activity-output.png",
            build_focus_panels(
                driver,
                [
                    ("Meeting Attendance Logged", "meetingReaderStatus"),
                    ("Access Event Logged", "securityAccessLogList"),
                    ("Incident Highlight", "securityIncidentsList"),
                ],
            ),
            title="Security Activity Output",
            subtitle="Expected output after attendance and access events are read by RFID and written to the dashboard.",
            columns=2,
        )
        save_lane_flow_diagram(
            "06h-rfid-benefits-diagram.png",
            title="Why RFID Helps In Daily HOA Operations",
            subtitle="The app benefit comes from what each scan records, not just from the card tap itself.",
            column_titles=("RFID Action", "What The App Records", "Why It Helps"),
            header_symbols=("scan", "log", "check"),
            lanes=[
                {
                    "label": "Identity",
                    "color": "#1d4ed8",
                    "symbol": "identity",
                    "source": "A card is scanned instead of typing a person's name every time.",
                    "action": "The dashboard reads one UID already linked to a specific member or admin record.",
                    "result": "This speeds up routine tasks and reduces mis-typed names or wrong account matches.",
                },
                {
                    "label": "Timestamp",
                    "color": "#0f766e",
                    "symbol": "clock",
                    "source": "The scan happens at the reader during a real attendance or access event.",
                    "action": "The system stores the exact time, user, and workflow where that UID was used.",
                    "result": "This creates a clearer audit trail for meetings, gate events, and follow-up review.",
                },
                {
                    "label": "Control",
                    "color": "#7c3aed",
                    "symbol": "control",
                    "source": "The same card can be reused across enrollment, meetings, and access monitoring.",
                    "action": "Each scan updates the correct dashboard panel, log, and status view automatically.",
                    "result": "Staff can manage more people with fewer manual steps and more consistent records.",
                },
            ],
        )

        documents = click_section(driver, "documents")
        save_focus_strip(
            "07-documents-library.png",
            build_focus_panels(
                driver,
                [
                    ("Document Library", "documentsList"),
                    ("Upload And Rules", "documentFileInput"),
                    ("Permit Packages", "workPermitPackageList"),
                    ("Process Work Permit", "permitProcessingMemberSummary"),
                    ("Permit Delivery", "permitDeliveryList"),
                ],
            ),
            title="Documents Workflow",
            subtitle="Focused view of the document list, upload tools, permit package tracking, and permit processing flow.",
            columns=2,
        )
        driver.execute_script(
            """
            const fileName = document.getElementById('documentFileName');
            const type = document.getElementById('documentType');
            const memberId = document.getElementById('documentMemberId');
            if (fileName) fileName.value = 'Work Permit - Maria Santos - 20263-001.pdf';
            if (type) type.value = 'work_permit';
            if (memberId) memberId.value = '1';
            """
        )
        driver.execute_script(
            """
            const documentsList = document.getElementById('documentsList');
            const packageList = document.getElementById('workPermitPackageList');
            const releaseList = document.getElementById('constructionReleaseList');
            const processingSummary = document.getElementById('permitProcessingMemberSummary');
            const deliveryList = document.getElementById('permitDeliveryList');
            const deliveryStatus = document.getElementById('permitDeliveryStatus');
            const permitSelect = document.getElementById('permitProcessingDocumentSelect');
            const reviewRemarks = document.getElementById('workPermitReviewRemarks');
            const reviewStatus = document.getElementById('workPermitReviewStatus');
            const bondAmount = document.getElementById('constructionBondAmount');
            const adminFee = document.getElementById('constructionBondAdminFee');
            const bondRemarks = document.getElementById('constructionBondRemarks');
            const bondStatus = document.getElementById('constructionBondStatus');
            const deliveryPackage = document.getElementById('permitDocumentSelect');
            const deliveryChannel = document.getElementById('permitDeliveryChannel');
            const deliveryEmail = document.getElementById('permitRecipientEmail');
            const deliveryMessage = document.getElementById('permitDeliveryMessage');
            if (documentsList) {
                documentsList.innerHTML = `
                    <div class="border rounded-xl p-4 bg-indigo-50">
                        <div class="flex items-center justify-between gap-3">
                            <div>
                                <p class="text-sm font-medium text-gray-800">Work Permit - Maria Santos - 20263-001.pdf</p>
                                <p class="text-xs text-gray-500 mt-1">Permit Package | Uploaded by Manual Staff</p>
                            </div>
                            <span class="px-2 py-1 rounded text-xs bg-green-100 text-green-700">approved</span>
                        </div>
                    </div>
                `;
            }
            if (permitSelect) {
                permitSelect.innerHTML = '<option value=\"20263-001\">Maria Santos - 20263-001</option>';
                permitSelect.value = '20263-001';
            }
            if (deliveryPackage) {
                deliveryPackage.innerHTML = '<option value=\"20263-001\">Maria Santos - 20263-001</option>';
                deliveryPackage.value = '20263-001';
            }
            if (deliveryChannel) deliveryChannel.value = 'email';
            if (deliveryEmail) deliveryEmail.value = 'maria.santos@example.com';
            if (deliveryMessage) deliveryMessage.value = 'Approved canopy package attached.';
            if (packageList) {
                packageList.innerHTML = `
                    <div class="border rounded-xl p-4 bg-green-50">
                        <div class="flex items-center justify-between gap-3">
                            <div>
                                <p class="text-sm font-medium text-gray-800">Maria Santos (B-203)</p>
                                <p class="text-xs text-gray-500">Package Ref: 20263-001</p>
                            </div>
                            <span class="px-2 py-1 rounded text-xs bg-green-100 text-green-700">Ready</span>
                        </div>
                        <p class="text-xs text-gray-600 mt-2">Work Permit, ConsBond Form, and Gate Pass are complete. Fees recorded.</p>
                    </div>
                `;
            }
            if (releaseList) {
                releaseList.innerHTML = `
                    <div class="border rounded-xl p-4 bg-amber-50">
                        <p class="text-sm font-medium text-gray-800">Jose Reyes (C-110)</p>
                        <p class="text-xs text-gray-600 mt-1">Construction Bond Release still due after approved work.</p>
                    </div>
                `;
            }
            if (processingSummary) {
                processingSummary.innerHTML = `
                    <p class="text-sm font-medium text-gray-800">Work Permit Ref: 20263-001</p>
                    <p class="text-xs text-gray-500 mt-1">Contractor, workers, layout, and other requirements checked.</p>
                    <p class="text-xs text-gray-500 mt-1">Construction bond: Php 2,000 | Admin fee: Php 500</p>
                `;
            }
            if (reviewRemarks) reviewRemarks.value = 'All canopy requirements complete.';
            if (reviewStatus) {
                reviewStatus.className = 'text-sm text-green-600';
                reviewStatus.textContent = 'Work permit review saved.';
            }
            if (bondAmount) bondAmount.value = '2000';
            if (adminFee) adminFee.value = '500';
            if (bondRemarks) bondRemarks.value = 'Minor works canopy package.';
            if (bondStatus) {
                bondStatus.className = 'text-sm text-green-600';
                bondStatus.textContent = 'Construction bond saved.';
            }
            if (deliveryList) {
                deliveryList.innerHTML = `
                    <div class="border rounded-lg p-3">
                        <p class="text-sm font-medium text-gray-800">Work Permit 20263-001</p>
                        <p class="text-xs text-gray-500 mt-1">Delivered by email to maria.santos@example.com</p>
                    </div>
                `;
            }
            if (deliveryStatus) {
                deliveryStatus.className = 'text-sm mt-2 text-green-600';
                deliveryStatus.textContent = 'Permit delivered successfully.';
            }
            """
        )
        document_upload_step_panels = [
            (
                "Step 1 Document Type",
                highlighted_nearest_card_step(
                    driver,
                    "documentType",
                    callout_text="Choose the document type",
                ),
            ),
            (
                "Step 2 Member ID",
                highlighted_nearest_card_step(
                    driver,
                    "documentType",
                    target_locators=["documentMemberId"],
                    callout_text="Select the member",
                ),
            ),
            (
                "Step 3 Choose File",
                highlighted_nearest_card_step(
                    driver,
                    "documentType",
                    target_locators=["documentFileInput"],
                    callout_text="Choose the file to upload",
                ),
            ),
            (
                "Step 4 Upload",
                highlighted_step_panel(
                    driver,
                    closest_white_card(driver, "documentType"),
                    (By.CSS_SELECTOR, "#addDocumentForm button[type='submit']"),
                    callout_text="Upload the document",
                ),
            ),
            (
                "Step 5 Library Updated",
                highlighted_nearest_card_step(
                    driver,
                    "documentsList",
                    callout_text="Review the updated library",
                ),
            ),
        ]
        save_step_sequence("07c-document-upload", document_upload_step_panels)
        save_focus_strip(
            "07c-document-upload-diagram.png",
            document_upload_step_panels,
            title="Document Upload Flow",
            subtitle="Each step shows the exact upload control used when adding one permit-linked document.",
            columns=2,
        )
        workflow_c_documents_panels = [
            (
                "Step 1 Uploaded Forms",
                highlighted_nearest_card_step(
                    driver,
                    "documentsList",
                    callout_text="Review the uploaded forms",
                ),
            ),
            (
                "Step 2 Package Reference",
                highlighted_nearest_card_step(
                    driver,
                    "workPermitPackageList",
                    callout_text="Confirm the shared package reference",
                ),
            ),
            (
                "Step 3 Select Package",
                highlighted_nearest_card_step(
                    driver,
                    "permitProcessingDocumentSelect",
                    callout_text="Select the permit package",
                ),
            ),
            (
                "Step 4 Work Permit Review",
                highlighted_step_panel(
                    driver,
                    (By.CSS_SELECTOR, "#workPermitReviewForm"),
                    [
                        (By.CSS_SELECTOR, "#workPermitReviewForm .grid"),
                        (By.CSS_SELECTOR, "#workPermitReviewForm button[type='submit']"),
                    ],
                    callout_text="Review requirements and save",
                ),
            ),
            (
                "Step 5 Construction Bond",
                highlighted_step_panel(
                    driver,
                    (By.CSS_SELECTOR, "#constructionBondForm"),
                    [
                        "constructionBondAmount",
                        "constructionBondAdminFee",
                        (By.CSS_SELECTOR, "#constructionBondForm button[type='submit']"),
                    ],
                    callout_text="Enter bond and admin fee, then save",
                ),
            ),
        ]
        save_focus_strip(
            "07d-work-permit-process-diagram.png",
            workflow_c_documents_panels,
            title="Work Permit Processing Steps",
            subtitle="Each step shows the exact permit-monitoring control used during work-permit review and construction-bond recording.",
            columns=2,
        )
        save_step_sequence("07d-work-permit", workflow_c_documents_panels)
        save_focus_strip(
            "07b-documents-output.png",
            build_focus_panels(
                driver,
                [
                    ("Uploaded Document", "documentsList"),
                    ("Permit Package Ready", "workPermitPackageList"),
                    ("Release Follow-Up", "constructionReleaseList"),
                    ("Processing Complete", "permitProcessingMemberSummary"),
                    ("Permit Delivered", "permitDeliveryList"),
                ],
            ),
            title="Documents Example Output",
            subtitle="Expected output after forms are uploaded, the permit package is processed, and delivery is recorded.",
            columns=2,
        )
        permit_delivery_step_panels = [
            (
                "Step 1 Approved Package",
                highlighted_step_panel(
                    driver,
                    (By.CSS_SELECTOR, "#permitDeliveryForm"),
                    "permitDocumentSelect",
                    callout_text="Choose the approved package",
                ),
            ),
            (
                "Step 2 Channel",
                highlighted_step_panel(
                    driver,
                    (By.CSS_SELECTOR, "#permitDeliveryForm"),
                    "permitDeliveryChannel",
                    callout_text="Choose the delivery channel",
                ),
            ),
            (
                "Step 3 Recipient",
                highlighted_step_panel(
                    driver,
                    (By.CSS_SELECTOR, "#permitDeliveryForm"),
                    "permitRecipientEmail",
                    callout_text="Enter the recipient",
                ),
            ),
            (
                "Step 4 Message",
                highlighted_step_panel(
                    driver,
                    (By.CSS_SELECTOR, "#permitDeliveryForm"),
                    "permitDeliveryMessage",
                    callout_text="Add the delivery message",
                ),
            ),
            (
                "Step 5 Send Package",
                highlighted_step_panel(
                    driver,
                    (By.CSS_SELECTOR, "#permitDeliveryForm"),
                    (By.CSS_SELECTOR, "#permitDeliveryForm button[type='submit']"),
                    callout_text="Send the permit package",
                ),
            ),
            (
                "Step 6 Delivery History",
                highlighted_nearest_card_step(
                    driver,
                    "permitDeliveryList",
                    callout_text="Review delivery history",
                ),
            ),
        ]
        save_step_sequence("07i-permit-delivery", permit_delivery_step_panels)

        builder_btn = wait.until(EC.element_to_be_clickable((By.ID, "documentToolTabBuilderBtn")))
        driver.execute_script("arguments[0].click();", builder_btn)
        wait.until(lambda d: "hidden" not in d.find_element(By.ID, "documentToolBuilderTab").get_attribute("class"))
        driver.execute_script(
            """
            const templateSelect = document.getElementById('formBuilderTemplateSelect');
            const memberSelect = document.getElementById('formBuilderMemberSelect');
            const meta = document.getElementById('formBuilderTemplateMeta');
            const fields = document.getElementById('formBuilderFields');
            const status = document.getElementById('formBuilderStatus');
            if (templateSelect) {
                templateSelect.innerHTML = `
                    <option value="complaint_form">Complaint Form</option>
                    <option value="work_permit">Work Permit</option>
                `;
                templateSelect.value = 'complaint_form';
            }
            if (memberSelect) {
                memberSelect.innerHTML = '<option value="1">Ana Rivera (A-101)</option>';
                memberSelect.value = '1';
            }
            if (meta) {
                meta.innerHTML = `
                    <p class="text-sm font-medium text-gray-800">Complaint Form</p>
                    <p class="text-xs text-gray-600 mt-1">Guided entry for complaint details, member information, and signature before export.</p>
                `;
            }
            if (fields) {
                fields.innerHTML = `
                    <div>
                        <label class="block text-xs text-gray-500 mb-1">Type of Complaint</label>
                        <select class="w-full px-4 py-2 border rounded-lg">
                            <option>Noise Complaint</option>
                        </select>
                    </div>
                    <div>
                        <label class="block text-xs text-gray-500 mb-1">Email Address</label>
                        <input class="w-full px-4 py-2 border rounded-lg" value="ana.rivera@example.com" />
                    </div>
                    <div>
                        <label class="block text-xs text-gray-500 mb-1">Last Name</label>
                        <input class="w-full px-4 py-2 border rounded-lg" value="Rivera" />
                    </div>
                    <div>
                        <label class="block text-xs text-gray-500 mb-1">First Name</label>
                        <input class="w-full px-4 py-2 border rounded-lg" value="Ana" />
                    </div>
                    <div>
                        <label class="block text-xs text-gray-500 mb-1">Block Number</label>
                        <input class="w-full px-4 py-2 border rounded-lg" value="A" />
                    </div>
                    <div>
                        <label class="block text-xs text-gray-500 mb-1">Lot Number</label>
                        <input class="w-full px-4 py-2 border rounded-lg" value="101" />
                    </div>
                    <div class="md:col-span-2">
                        <label class="block text-xs text-gray-500 mb-1">Complaint Narrative</label>
                        <textarea class="w-full px-4 py-2 border rounded-lg" rows="4">Vehicle obstruction and repeated late-night noise disturbance.</textarea>
                    </div>
                `;
            }
            if (status) {
                status.className = 'text-sm text-gray-500';
                status.textContent = 'Choose a form, fill the details, and export the document.';
            }
            """
        )
        time.sleep(1.2)
        builder_panel = driver.find_element(By.ID, "documentToolBuilderTab")
        save_focus_strip(
            "08-form-builder.png",
            [("Form Builder Inputs", element_to_image(driver, builder_panel))],
            title="HOA Form Builder",
            subtitle="Focused view of the active form template, guided fields, and signature area.",
        )
        driver.execute_script(
            """
            const status = document.getElementById('formBuilderStatus');
            const name = document.getElementById('formBuilderDocumentName');
            const signatureName = document.getElementById('formBuilderSignatureName');
            const signatureRole = document.getElementById('formBuilderSignatureRole');
            if (signatureName) signatureName.value = 'Liza Cruz';
            if (signatureRole) signatureRole.value = 'Complainant';
            if (name) {
                name.value = 'Complaint Form - Maria Santos.pdf';
            }
            if (status) {
                status.className = 'text-sm text-green-600';
                status.textContent = 'Export complete. Complaint Form - Maria Santos.pdf was saved to Documents.';
            }
            """
        )
        time.sleep(0.6)
        form_builder_card = closest_white_card(driver, "formBuilderTemplateSelect")
        form_builder_step_panels = [
            (
                "Step 1 Choose Form",
                highlighted_panel(
                    driver,
                    form_builder_card,
                    driver.find_element(By.ID, "formBuilderTemplateSelect"),
                    callout_text="Choose the HOA form",
                ),
            ),
            (
                "Step 2 Select Member",
                highlighted_panel(
                    driver,
                    form_builder_card,
                    driver.find_element(By.ID, "formBuilderMemberSelect"),
                    callout_text="Select the member",
                ),
            ),
            (
                "Step 3 Fill Fields",
                highlighted_panel(
                    driver,
                    form_builder_card,
                    driver.find_element(By.ID, "formBuilderFields"),
                    callout_text="Fill the form fields",
                ),
            ),
            (
                "Step 4 Signatory",
                highlighted_panel(
                    driver,
                    form_builder_card,
                    [driver.find_element(By.ID, "formBuilderSignatureName"), driver.find_element(By.ID, "formBuilderSignatureRole")],
                    callout_text="Enter the signatory details",
                ),
            ),
            (
                "Step 5 Export",
                highlighted_panel(
                    driver,
                    form_builder_card,
                    driver.find_element(By.ID, "formBuilderExportBtn"),
                    callout_text="Export the form",
                ),
            ),
        ]
        save_step_sequence("08h-form-builder", form_builder_step_panels)
        save_focus_strip(
            "08h-form-builder-diagram.png",
            form_builder_step_panels,
            title="HOA Form Builder Flow",
            subtitle="Each step shows the exact selector, field area, or button used when exporting one HOA form.",
            columns=2,
        )
        save_focus_strip(
            "08b-form-builder-output.png",
            [("Export Success", element_to_image(driver, builder_panel))],
            title="Form Builder Output",
            subtitle="Expected output after exporting an HOA form into the Documents section.",
        )

        approvals = click_section(driver, "approvals")
        save_focus_strip(
            "09-approvals-queue.png",
            build_focus_panels(
                driver,
                [
                    ("Pending Queue", "pendingApprovalsList"),
                    ("Approval History", "approvalHistoryBody"),
                ],
            ),
            title="Approvals Queue",
            subtitle="Focused view of pending documents and the decision history table.",
            columns=2,
        )
        driver.execute_script(
            """
            const pending = document.getElementById('pendingApprovalsList');
            const history = document.getElementById('approvalHistoryBody');
            if (pending) {
                pending.innerHTML = `
                    <div id="manualPendingApprovalCard" class="border rounded-xl p-4 bg-green-50">
                        <div class="flex items-center justify-between gap-3">
                            <div>
                                <p class="text-sm font-medium text-gray-800">Work Permit - Maria Santos</p>
                                <p class="text-xs text-gray-500 mt-1">Package Ref: 20263-001 | Ready for approval</p>
                            </div>
                            <span class="px-2 py-1 rounded text-xs bg-green-100 text-green-700">Ready</span>
                        </div>
                        <div class="mt-3 flex gap-2">
                            <button id="manualApprovePendingBtn" type="button" class="px-3 py-2 rounded-lg bg-green-600 text-white text-sm">Approve</button>
                            <button id="manualRejectPendingBtn" type="button" class="px-3 py-2 rounded-lg border border-red-300 text-red-700 text-sm">Reject</button>
                        </div>
                    </div>
                `;
            }
            if (history) {
                history.innerHTML = `
                    <tr>
                        <td class="py-3 text-sm">APP-18</td>
                        <td class="py-3 text-sm">Work Permit - Maria Santos</td>
                        <td class="py-3 text-sm">Manual Staff</td>
                        <td class="py-3 text-sm">2026-03-31</td>
                        <td class="py-3 text-sm"><span class="px-2 py-1 rounded text-xs bg-green-100 text-green-700">approved</span></td>
                    </tr>
                `;
            }
            """
        )
        time.sleep(0.6)
        approval_card = driver.find_element(By.ID, "manualPendingApprovalCard")
        approvals_step_panels = [
            (
                "Step 1 Pending Record",
                highlighted_panel(
                    driver,
                    approval_card,
                    approval_card,
                    callout_text="Review the pending record",
                ),
            ),
            (
                "Step 2 Approve",
                highlighted_panel(
                    driver,
                    approval_card,
                    driver.find_element(By.ID, "manualApprovePendingBtn"),
                    callout_text="Approve the record here",
                ),
            ),
            (
                "Step 3 Reject",
                highlighted_panel(
                    driver,
                    approval_card,
                    driver.find_element(By.ID, "manualRejectPendingBtn"),
                    callout_text="Reject it here if needed",
                ),
            ),
            (
                "Step 4 Decision Saved",
                highlighted_nearest_card_step(
                    driver,
                    "approvalHistoryBody",
                    callout_text="Decision appears in history",
                ),
            ),
        ]
        save_step_sequence("09c-approvals", approvals_step_panels)
        save_focus_strip(
            "09c-approvals-diagram.png",
            approvals_step_panels,
            title="Approval Review Flow",
            subtitle="Each step shows the exact approval card, action button, and saved history row used in the approval flow.",
            columns=2,
        )
        save_focus_strip(
            "09b-approvals-output.png",
            build_focus_panels(
                driver,
                [
                    ("Approved Package", "pendingApprovalsList"),
                    ("Decision Saved", "approvalHistoryBody"),
                ],
            ),
            title="Approvals Output",
            subtitle="Expected output after an approver reviews and records a permit decision.",
            columns=2,
        )
        save_focus_strip(
            "14c-workflow-c-steps.png",
            workflow_c_documents_panels + [
                ("Step 6 Approval Card", approvals_step_panels[0][1]),
                ("Step 7 Approve", approvals_step_panels[1][1]),
            ],
            title="Workflow C Step Panels",
            subtitle="Each workflow step shows the specific upload, permit, bond, and approval control used while processing one permit package.",
            columns=2,
        )
        save_step_sequence(
            "14c-workflow-c",
            workflow_c_documents_panels + [
                ("Step 6 Approval Card", approvals_step_panels[0][1]),
                ("Step 7 Approve", approvals_step_panels[1][1]),
            ],
        )

        reports = click_section(driver, "reports")
        paint_manual_mock_charts(driver, "reports")
        driver.execute_script(
            """
            const cards = document.querySelectorAll('#reports .border.rounded-xl.p-4');
            if (cards[0]) cards[0].id = 'reportMemberStatsCard';
            if (cards[1]) cards[1].id = 'reportFinancialSummaryCard';
            if (cards[2]) cards[2].id = 'reportSecurityAuditCard';
            if (cards[3]) cards[3].id = 'reportRentalsSummaryCard';
            if (cards[4]) cards[4].id = 'reportCashTurnoverCard';
            const panels = document.querySelectorAll('#reports .bg-white.rounded-2xl.p-6.shadow-sm');
            for (const panel of panels) {
                const heading = panel.querySelector('h3');
                if (heading && heading.textContent && heading.textContent.includes('Generate Custom Reports')) {
                    panel.id = 'reportExportToolsCard';
                }
            }
            """
        )
        save_focus_strip(
            "10-reports-center.png",
            build_focus_panels(
                driver,
                [
                    ("Financial Trend", "annualReportChart"),
                    ("Security Access Trend", "attendanceChart"),
                    ("Rental Proceeds by Type", "rentalReportChart"),
                    ("Rental Breakdown", "rentalReportBreakdownList"),
                    ("Member Report Export", "reportMemberStatsCard"),
                    ("Audit Export", "reportSecurityAuditCard"),
                ],
            ),
            title="Reports And Exports",
            subtitle="Focused reports view showing chart panels together with export-ready report actions.",
            columns=2,
        )
        member_export_button = driver.find_element(By.CSS_SELECTOR, "#reportMemberStatsCard button")
        financial_summary_button = driver.find_element(By.CSS_SELECTOR, "#reportFinancialSummaryCard button")
        security_summary_button = driver.find_element(By.CSS_SELECTOR, "#reportSecurityAuditCard button")
        rental_summary_button = driver.find_element(By.CSS_SELECTOR, "#reportRentalsSummaryCard button")
        audit_export_button = driver.find_element(By.CSS_SELECTOR, "button[onclick='downloadAuditTrail()']")
        reports_step_panels = [
            (
                "Step 1 Members Export",
                highlighted_step_panel(
                    driver,
                    "reportExportToolsCard",
                    [member_export_button, "reportMemberStatsCard"],
                    callout_text="Download the member report",
                ),
            ),
            (
                "Step 2 Financial CSV",
                highlighted_step_panel(
                    driver,
                    "reportExportToolsCard",
                    [financial_summary_button, "reportFinancialSummaryCard"],
                    callout_text="Download the financial CSV",
                ),
            ),
            (
                "Step 3 Security CSV",
                highlighted_step_panel(
                    driver,
                    "reportExportToolsCard",
                    [security_summary_button, "reportSecurityAuditCard"],
                    callout_text="Download the security CSV",
                ),
            ),
            (
                "Step 4 Rental CSV",
                highlighted_step_panel(
                    driver,
                    "reportExportToolsCard",
                    [rental_summary_button, "reportRentalsSummaryCard"],
                    callout_text="Download the rental CSV",
                ),
            ),
            (
                "Step 5 Audit Trail CSV",
                highlighted_step_panel(
                    driver,
                    "reportExportToolsCard",
                    audit_export_button,
                    callout_text="Download the audit trail CSV",
                ),
            ),
        ]
        save_step_sequence("10b-reports", reports_step_panels)
        save_focus_strip(
            "10b-reports-diagram.png",
            reports_step_panels,
            title="Report Export Flow",
            subtitle="Each step shows the exact report button used to download a member, financial, security, rental, or audit export.",
            columns=2,
        )
        driver.execute_script(
            """
            const financialBtn = document.getElementById('reportFinancialDownloadBtn');
            const securityBtn = document.getElementById('reportSecurityDownloadBtn');
            const memberCard = document.getElementById('reportMemberStatsCard');
            if (financialBtn) {
                financialBtn.innerHTML = '<span>Financial CSV Ready: financial_report_2026-04.csv</span>';
                financialBtn.className = 'w-full mt-4 flex items-center justify-center gap-2 px-4 py-2 border rounded-lg bg-green-50 text-green-700';
            }
            if (securityBtn) {
                securityBtn.innerHTML = '<span>Security CSV Ready: security_report_2026-04.csv</span>';
                securityBtn.className = 'w-full mt-4 flex items-center justify-center gap-2 px-4 py-2 border rounded-lg bg-blue-50 text-blue-700';
            }
            if (memberCard) {
                memberCard.innerHTML += '<p class="mt-3 text-xs text-green-700">Latest export: members_report_2026-04.csv</p>';
            }
            """
        )
        paint_manual_mock_charts(driver, "reports")
        save_focus_strip(
            "10c-reports-output.png",
            build_focus_panels(
                driver,
                [
                    ("Financial Trend", "annualReportChart"),
                    ("Rental Proceeds", "rentalReportChart"),
                    ("Financial Export Ready", "reportFinancialDownloadBtn"),
                    ("Security Export Ready", "reportSecurityDownloadBtn"),
                    ("Member Report Ready", "reportMemberStatsCard"),
                ],
            ),
            title="Reports Output",
            subtitle="Focused output showing chart panels beside the export controls used to trigger and confirm downloads.",
            columns=2,
        )

        admin_center = click_section(driver, "adminCenter")
        save_focus_strip(
            "11-admin-center.png",
            build_focus_panels(
                driver,
                [
                    ("Create Admin", "createAdminStatus"),
                    ("Admin Directory", "adminUsersBody"),
                    ("Admin RFID Cards", "adminRfidCardsBody"),
                ],
            ),
            title="Admin Center",
            subtitle="Focused view of admin creation, admin directory management, and RFID assignment.",
            columns=2,
        )
        driver.execute_script(
            """
            const fullName = document.getElementById('createAdminFullName');
            const username = document.getElementById('createAdminUsername');
            const password = document.getElementById('createAdminPassword');
            const role = document.getElementById('createAdminRole');
            const adminSelect = document.getElementById('adminRfidAdminSelect');
            const uidInput = document.getElementById('adminRfidUidInput');
            if (fullName) fullName.value = 'Carla Mendoza';
            if (username) username.value = 'carla.approver';
            if (password) password.value = 'ApproverPass123';
            if (role) role.value = 'approver';
            if (adminSelect) {
                adminSelect.innerHTML = '<option value=\"7\">Carla Mendoza</option>';
                adminSelect.value = '7';
            }
            if (uidInput) uidInput.value = '04A1B2C3D4';
            """
        )
        create_admin_card = closest_white_card(driver, "createAdminFullName")
        admin_create_step_panels = [
            (
                "Step 1 Full Name",
                highlighted_panel(
                    driver,
                    create_admin_card,
                    driver.find_element(By.ID, "createAdminFullName"),
                    callout_text="Enter the full name",
                ),
            ),
            (
                "Step 2 Username",
                highlighted_panel(
                    driver,
                    create_admin_card,
                    driver.find_element(By.ID, "createAdminUsername"),
                    callout_text="Enter the username",
                ),
            ),
            (
                "Step 3 Password",
                highlighted_panel(
                    driver,
                    create_admin_card,
                    driver.find_element(By.ID, "createAdminPassword"),
                    callout_text="Enter the password",
                ),
            ),
            (
                "Step 4 Role",
                highlighted_panel(
                    driver,
                    create_admin_card,
                    driver.find_element(By.ID, "createAdminRole"),
                    callout_text="Choose the role",
                ),
            ),
            (
                "Step 5 Create Admin",
                highlighted_panel(
                    driver,
                    create_admin_card,
                    driver.find_element(By.CSS_SELECTOR, "#createAdminForm button[type='submit']"),
                    callout_text="Create the admin account",
                ),
            ),
        ]
        save_step_sequence("11c-admin-create", admin_create_step_panels)
        save_focus_strip(
            "11c-admin-create-diagram.png",
            admin_create_step_panels,
            title="Create Admin Flow",
            subtitle="Each step shows the exact field or button used to create a new admin account.",
            columns=2,
        )
        admin_rfid_card = closest_white_card(driver, "adminRfidAdminSelect")
        admin_rfid_step_panels = [
            (
                "Step 1 Admin Account",
                highlighted_panel(
                    driver,
                    admin_rfid_card,
                    driver.find_element(By.ID, "adminRfidAdminSelect"),
                    callout_text="Select the admin account",
                ),
            ),
            (
                "Step 2 Read UID",
                highlighted_panel(
                    driver,
                    admin_rfid_card,
                    driver.find_element(By.ID, "adminRfidReadBtn"),
                    callout_text="Read the RFID UID",
                ),
            ),
            (
                "Step 3 Captured UID",
                highlighted_panel(
                    driver,
                    admin_rfid_card,
                    driver.find_element(By.ID, "adminRfidUidInput"),
                    callout_text="Review the captured UID",
                ),
            ),
            (
                "Step 4 Assign RFID",
                highlighted_panel(
                    driver,
                    admin_rfid_card,
                    driver.find_element(By.CSS_SELECTOR, "#adminRfidAssignForm button[type='submit']"),
                    callout_text="Assign the RFID card",
                ),
            ),
        ]
        save_step_sequence("11d-admin-rfid", admin_rfid_step_panels)
        save_focus_strip(
            "11d-admin-rfid-diagram.png",
            admin_rfid_step_panels,
            title="Admin RFID Assignment Flow",
            subtitle="Each step shows the exact selector, reader button, UID field, or save button used for admin RFID assignment.",
            columns=2,
        )
        driver.execute_script(
            """
            const adminBody = document.getElementById('adminUsersBody');
            const rfidBody = document.getElementById('adminRfidCardsBody');
            const auditBody = document.getElementById('auditLogsBody');
            if (adminBody) {
                adminBody.innerHTML = `
                    <tr>
                        <td class="py-3 text-sm">Manual Approver</td>
                        <td class="py-3 text-sm">manual_approver</td>
                        <td class="py-3 text-sm">approver</td>
                        <td class="py-3 text-sm"><span class="px-2 py-1 rounded text-xs bg-green-100 text-green-700">active</span></td>
                        <td class="py-3 text-sm">2026-03-31</td>
                        <td class="py-3 text-sm">Created</td>
                    </tr>
                `;
            }
            if (rfidBody) {
                rfidBody.innerHTML = `
                    <tr>
                        <td class="px-3 py-3 text-sm">Manual Approver</td>
                        <td class="px-3 py-3 text-sm">approver</td>
                        <td class="px-3 py-3 text-sm font-mono">04A1B2C3D4</td>
                        <td class="px-3 py-3 text-sm">2026-03-31</td>
                        <td class="px-3 py-3 text-sm">Assigned</td>
                    </tr>
                `;
            }
            if (auditBody) {
                auditBody.innerHTML = `
                    <tr>
                        <td class="px-3 py-3 text-sm">2026-03-31 8:05 PM</td>
                        <td class="px-3 py-3 text-sm">Manual Superadmin</td>
                        <td class="px-3 py-3 text-sm">create</td>
                        <td class="px-3 py-3 text-sm">admins</td>
                        <td class="px-3 py-3 text-sm">7</td>
                        <td class="px-3 py-3 text-sm">Created Manual Approver</td>
                    </tr>
                `;
            }
            """
        )
        time.sleep(0.6)
        save_focus_strip(
            "11b-admin-center-output.png",
            build_focus_panels(
                driver,
                [
                    ("Admin Created", "adminUsersBody"),
                    ("RFID Linked", "adminRfidCardsBody"),
                    ("Audit Trail", "auditLogsBody"),
                ],
            ),
            title="Admin Center Output",
            subtitle="Expected output after creating an admin account, linking RFID, and writing the action to audit history.",
            columns=2,
        )

        settings = click_section(driver, "settings")
        save_focus_strip(
            "12-settings-backups.png",
            build_focus_panels(
                driver,
                [
                    ("Settings Form", "settingsStatus"),
                    ("Backup Tools", "backupList"),
                ],
            ),
            title="Settings And Backups",
            subtitle="Focused view of system settings and the backup controls used in daily operations.",
            columns=2,
        )
        driver.execute_script(
            """
            const backupList = document.getElementById('backupList');
            const status = document.getElementById('settingsStatus');
            if (backupList) {
                backupList.innerHTML = `
                    <div class="border rounded-lg p-3">
                        <p class="text-sm font-medium text-gray-800">backup_20260331_2000.db</p>
                        <p class="text-xs text-gray-500 mt-1">Created just now | ready for download</p>
                    </div>
                    <div class="border rounded-lg p-3">
                        <p class="text-sm font-medium text-gray-800">backup_20260330_0200.db</p>
                        <p class="text-xs text-gray-500 mt-1">Auto backup</p>
                    </div>
                `;
            }
            if (status) {
                status.className = 'text-sm text-green-600';
                status.textContent = 'Settings saved and backup list refreshed.';
            }
            """
        )
        time.sleep(0.6)
        backup_settings_card = closest_white_card(driver, "settingsBackupTime")
        backup_step_panels = [
            (
                "Step 1 Backup Time",
                highlighted_panel(
                    driver,
                    backup_settings_card,
                    driver.find_element(By.ID, "settingsBackupTime"),
                    callout_text="Set the backup time",
                ),
            ),
            (
                "Step 2 Retention",
                highlighted_panel(
                    driver,
                    backup_settings_card,
                    driver.find_element(By.ID, "settingsBackupRetention"),
                    callout_text="Set the retention days",
                ),
            ),
            (
                "Step 3 Create Backup",
                highlighted_panel(
                    driver,
                    backup_settings_card,
                    driver.find_element(By.ID, "createBackupBtn"),
                    callout_text="Create a backup now",
                ),
            ),
            (
                "Step 4 Backup List",
                highlighted_nearest_card_step(
                    driver,
                    "backupList",
                    callout_text="Review the backup list",
                ),
            ),
            (
                "Step 5 Status",
                highlighted_nearest_card_step(
                    driver,
                    "settingsStatus",
                    callout_text="Status appears here",
                ),
            ),
        ]
        save_step_sequence("12c-backup", backup_step_panels)
        save_focus_strip(
            "12c-backup-diagram.png",
            backup_step_panels,
            title="Backup Creation Flow",
            subtitle="Each step shows the exact setting, button, and saved backup entry used during backup creation.",
            columns=2,
        )
        save_focus_strip(
            "12b-settings-output.png",
            build_focus_panels(
                driver,
                [
                    ("Saved Settings", "settingsStatus"),
                    ("Backup List Updated", "backupList"),
                ],
            ),
            title="Settings Output",
            subtitle="Expected output after saving settings and refreshing the backup list.",
            columns=2,
        )
    finally:
        driver.quit()


def main() -> None:
    ensure_directories()
    reset_temp_db()
    credentials = seed_demo_data()
    generate_sample_pdf_output_previews()
    server = start_server()
    try:
        wait_for_server(server)
        capture_manual_screenshots(credentials)
    finally:
        if server.poll() is None:
            server.terminate()
            try:
                server.wait(timeout=10)
            except subprocess.TimeoutExpired:
                server.kill()
                server.wait(timeout=10)
    for file_name, _key, caption in SCREENSHOTS:
        path = SCREENSHOT_DIR / file_name
        status = "OK" if path.exists() else "MISSING"
        print(f"{status}: {caption} -> {path}")


if __name__ == "__main__":
    main()
