import os
import json
import csv
import io
import smtplib
import re
import base64
import binascii
import mimetypes
import math
import time
import threading
from ipaddress import ip_address
from datetime import UTC, datetime, timedelta
from functools import wraps
from pathlib import Path
from uuid import uuid4
from email.message import EmailMessage
from xml.sax.saxutils import escape as xml_escape
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


import bcrypt
from flask import Flask, jsonify, make_response, render_template, request, send_file
from flask_cors import CORS
from flask_jwt_extended import (
    JWTManager,
    create_access_token,
    create_refresh_token,
    get_jwt,
    get_jwt_identity,
    jwt_required,
    set_access_cookies,
    set_refresh_cookies,
    unset_jwt_cookies,
    verify_jwt_in_request,
)
from werkzeug.utils import secure_filename

try:
    from openpyxl import Workbook, load_workbook

    OPENPYXL_AVAILABLE = True
except ModuleNotFoundError:  # pragma: no cover
    OPENPYXL_AVAILABLE = False

try:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.platypus import Image as PdfImage, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    REPORTLAB_AVAILABLE = True
except ModuleNotFoundError:  # pragma: no cover
    REPORTLAB_AVAILABLE = False

try:
    import pymupdf

    PYMUPDF_AVAILABLE = True
except ModuleNotFoundError:  # pragma: no cover
    PYMUPDF_AVAILABLE = False

try:
    from PIL import Image as PillowImage

    PILLOW_AVAILABLE = True
except ModuleNotFoundError:  # pragma: no cover
    PILLOW_AVAILABLE = False

try:
    from db import (
        DatabaseError,
        IntegrityError,
        close_db,
        db_engine,
        get_db,
        init_app as init_db,
    )
except ModuleNotFoundError:  # pragma: no cover
    from .db import (
        DatabaseError,
        IntegrityError,
        close_db,
        db_engine,
        get_db,
        init_app as init_db,
    )

try:
    from hoa_form_config import (
        BASKETBALL_BASE_RATE,
        CLUBHOUSE_ADDITIONAL_HOURLY_RATE,
        CLUBHOUSE_BASE_RATE,
        CLUBHOUSE_CASH_BOND,
        CONSBOND_REQUIREMENT_OPTIONS,
        DEFAULT_RENTAL_ITEMS,
        DOCUMENT_TEMPLATE_LIBRARY,
        FIXED_RENTAL_ITEM_RATES,
        FORM_BUILDER_TEMPLATES,
        FORM_CONTROL_PREFIXES,
        PARKING_RENTAL_RATES,
        RENTAL_RULE_GUIDANCE,
        RENTAL_TERM_LABELS,
        TRANSACTION_GROUP_LABELS,
        WORK_PERMIT_REQUIREMENT_OPTIONS,
        WORK_SCOPE_OPTIONS,
    )
except ModuleNotFoundError:  # pragma: no cover
    from .hoa_form_config import (
        BASKETBALL_BASE_RATE,
        CLUBHOUSE_ADDITIONAL_HOURLY_RATE,
        CLUBHOUSE_BASE_RATE,
        CLUBHOUSE_CASH_BOND,
        CONSBOND_REQUIREMENT_OPTIONS,
        DEFAULT_RENTAL_ITEMS,
        DOCUMENT_TEMPLATE_LIBRARY,
        FIXED_RENTAL_ITEM_RATES,
        FORM_BUILDER_TEMPLATES,
        FORM_CONTROL_PREFIXES,
        PARKING_RENTAL_RATES,
        RENTAL_RULE_GUIDANCE,
        RENTAL_TERM_LABELS,
        TRANSACTION_GROUP_LABELS,
        WORK_PERMIT_REQUIREMENT_OPTIONS,
        WORK_SCOPE_OPTIONS,
    )

LOCAL_RFID_READER_IMPORT_ERROR = None
LOCAL_RFID_READER_SUPPORTED = False
DEFAULT_LOCAL_RFID_READER_VENDOR_ID = 0x0416
DEFAULT_LOCAL_RFID_READER_PRODUCT_ID = 0xB030

try:
    from rfid_reader import (
        RFIDReader,
        RFIDReaderError,
        RFIDReaderNotFoundError,
        TARGET_PRODUCT_ID as DEFAULT_LOCAL_RFID_READER_PRODUCT_ID,
        TARGET_VENDOR_ID as DEFAULT_LOCAL_RFID_READER_VENDOR_ID,
    )

    LOCAL_RFID_READER_SUPPORTED = True
except Exception:
    try:
        from .rfid_reader import (
            RFIDReader,
            RFIDReaderError,
            RFIDReaderNotFoundError,
            TARGET_PRODUCT_ID as DEFAULT_LOCAL_RFID_READER_PRODUCT_ID,
            TARGET_VENDOR_ID as DEFAULT_LOCAL_RFID_READER_VENDOR_ID,
        )

        LOCAL_RFID_READER_SUPPORTED = True
    except Exception as rfid_reader_import_error:  # pragma: no cover
        RFIDReader = None

        class RFIDReaderError(RuntimeError):
            pass

        class RFIDReaderNotFoundError(RFIDReaderError):
            pass

        LOCAL_RFID_READER_IMPORT_ERROR = str(rfid_reader_import_error)

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_DB_PATH = BASE_DIR / "db" / "DB_V1.db"
DEFAULT_EXCEL_TEMPLATE = BASE_DIR / "HOA_Financial_Report_Template.xlsx"
DEFAULT_EXPORT_FILE = BASE_DIR / "exports" / "HOA_Report_Output.xlsx"
DEFAULT_HOA_FILES_DIR = BASE_DIR / "HOAFiles"
DEFAULT_DOCUMENT_UPLOAD_DIR = BASE_DIR / "uploads" / "documents"
DEFAULT_DOCUMENT_ALLOWED_EXTENSIONS = (
    "pdf,doc,docx,xls,xlsx,csv,txt,png,jpg,jpeg"
)
VALID_ADMIN_ROLES = {"superadmin", "staff", "approver"}
VALID_ACCESS_TYPES = {"entry", "exit"}
VALID_TRANSACTION_TYPES = {"income", "expense"}
VALID_TRANSACTION_GROUPS = {
    "general",
    "construction_bond_held",
    "construction_admin_fee",
    "construction_bond_release",
    "rental_payment",
    "parking_fee",
    "fine_income",
    "contribution",
    "membership_fee",
}
TRANSACTION_GROUP_ALIASES = {
    "work_permit_cash_bond": "construction_bond_held",
    "work_permit_admin_fee": "construction_admin_fee",
}
CONSTRUCTION_BOND_HELD_GROUPS = {
    "construction_bond_held",
    "work_permit_cash_bond",
}
CONSTRUCTION_ADMIN_FEE_GROUPS = {
    "construction_admin_fee",
    "work_permit_admin_fee",
}
OFFICE_INCOME_EXCLUDED_GROUPS = frozenset(CONSTRUCTION_BOND_HELD_GROUPS)
OFFICE_EXPENSE_EXCLUDED_GROUPS = frozenset({"construction_bond_release"})
INCOME_ONLY_TRANSACTION_GROUPS = frozenset(
    {
        "construction_bond_held",
        "construction_admin_fee",
        "rental_payment",
        "parking_fee",
        "fine_income",
        "membership_fee",
        "contribution",
    }
)
EXPENSE_ONLY_TRANSACTION_GROUPS = frozenset({"construction_bond_release"})
RENTAL_PROCEEDS_TYPE_ORDER = (
    "parking",
    "clubhouse",
    "basketball_court",
    "tables",
    "chairs",
    "other",
)
RENTAL_PROCEEDS_TYPE_LABELS = {
    "parking": "Parking",
    "clubhouse": "Clubhouse",
    "basketball_court": "Basketball Court",
    "tables": "Tables",
    "chairs": "Chairs",
    "other": "Other Rentals",
}
DEFAULT_RFID_AUTO_APPROVE_TYPES = "meeting,notice,announcement"
MYSQL_BACKUP_TABLE_ORDER = [
    "admins",
    "members",
    "rfid_cards",
    "admin_rfid_cards",
    "meeting_sessions",
    "meeting_attendance",
    "access_logs",
    "contributions",
    "transactions",
    "documents",
    "document_form_data",
    "approvals",
    "work_permit_processing",
    "audit_trail",
    "payments",
    "payment_plans",
    "payment_plan_installments",
    "rentable_items",
    "rental_orders",
    "rental_payments",
    "cash_turnovers",
    "dashboard_messages",
    "permit_deliveries",
    "app_settings",
    "auth_login_attempts",
    "revoked_tokens",
    "schema_migrations",
]
VALID_PAYMENT_SCOPES = {"current", "advance", "arrears", "plan", "rental"}
VALID_STANDING_STATUSES = {"good_standing", "delinquent", "dormant"}
VALID_MEMBER_CATEGORIES = {"new", "old"}
VALID_PAYMENT_COVERAGE_MODES = {
    "monthly",
    "quarterly",
    "semi_annual",
    "yearly",
    "up_to_date",
}
VALID_PAYMENT_PLAN_TERMS = (24, 18, 12, 6)
NEW_MEMBER_AUTO_DAYS = 180
NEW_MEMBER_MIN_ADVANCE_MONTHS = 6
NEW_MEMBER_MEMBERSHIP_FEE = 1000.0
WORK_PERMIT_REQUIRED_TYPES = ("work_permit", "consbond_form", "gate_pass")
CONSTRUCTION_RELEASE_TYPE = "construction_bond_release"
RENTAL_FORM_TYPES = {
    "parking_rental",
    "clubhouse_rental",
    "basketball_court_rental",
    "annex_a_guest_list",
    "tables_chairs_rental",
}
MEMBER_BOUND_DOCUMENT_TYPES = set(WORK_PERMIT_REQUIRED_TYPES) | {
    CONSTRUCTION_RELEASE_TYPE,
    "complaint_form",
    *RENTAL_FORM_TYPES,
}
DOCUMENT_TYPE_LABELS = {
    "financial": "Financial",
    "legal": "Legal",
    "meeting": "Meeting Minutes",
    "general": "General",
    "complaint_form": "Complaint Form",
    "work_permit": "Work Permit",
    "consbond_form": "ConsBond Form",
    "gate_pass": "Gate Pass",
    "construction_bond_release": "Construction Bond Release",
    "parking_rental": "Parking Rental Form",
    "clubhouse_rental": "Clubhouse Rental Form",
    "basketball_court_rental": "Basketball Court Rental Form",
    "annex_a_guest_list": "Annex A Guest List",
    "tables_chairs_rental": "Tables and Chairs Rental",
}
DOCUMENT_TYPE_ALIASES = {
    "complaint form": "complaint_form",
    "complaint": "complaint_form",
    "complaint_form": "complaint_form",
    "work permit": "work_permit",
    "work_permit": "work_permit",
    "consbond form": "consbond_form",
    "consbond appform": "consbond_form",
    "consbond app form": "consbond_form",
    "construction bond application": "consbond_form",
    "construction bond form": "consbond_form",
    "construction_bond_form": "consbond_form",
    "gate pass": "gate_pass",
    "gate_pass": "gate_pass",
    "construction bond release": "construction_bond_release",
    "construction_bond_release": "construction_bond_release",
    "parking rental": "parking_rental",
    "pay parking rental": "parking_rental",
    "parking_rental": "parking_rental",
    "clubhouse rental": "clubhouse_rental",
    "clubhouse_rental": "clubhouse_rental",
    "basketball court rental": "basketball_court_rental",
    "basketball_court_rental": "basketball_court_rental",
    "annex a guest list": "annex_a_guest_list",
    "annex_a_guest_list": "annex_a_guest_list",
    "tables and chairs rental": "tables_chairs_rental",
    "tables/chairs rental": "tables_chairs_rental",
    "tables_chairs_rental": "tables_chairs_rental",
}
DOCUMENT_FILTER_GROUPS = {
    "financial": {"financial"},
    "legal": {"legal"},
    "meeting": {"meeting"},
    "general": {"general", "complaint_form"},
    "permit": set(WORK_PERMIT_REQUIRED_TYPES),
    "compliance": {CONSTRUCTION_RELEASE_TYPE},
    "rental": set(RENTAL_FORM_TYPES),
}
DOCUMENT_RULE_NOTES = {
    "complaint_form": "Use this to document a homeowner complaint with details and signature.",
    "work_permit": "Approve once the permit package is on file and the construction requirements in the form have been checked, such as layout/design, contractor details, and workers' IDs.",
    "consbond_form": "Approve once the required construction bond and admin fee are recorded. The construction bond is held during the work and later returned through the Construction Bond Release form.",
    "gate_pass": "Approve after the related work permit and construction bond are approved so the listed materials can be allowed entry.",
    "construction_bond_release": "File after construction is completed and inspected, including any violations, deductions, remarks, and release total.",
    "parking_rental": "Homeowners-only parking form. Use daily or monthly terms at Php 200/day or Php 3,500/month on the registered slot.",
    "clubhouse_rental": "Event-only form. File at least 1 day before use, stay within 50 guests and 20 non-residents, and end by 10:00 PM.",
    "basketball_court_rental": "Event-only form. File at least 1 day before use, stay within 6:00 AM-8:00 PM, and use a guest list for non-residents.",
    "annex_a_guest_list": "Use this app form when a guest list is required for non-resident guests.",
    "tables_chairs_rental": "Use this app form to track tables and chairs requests, delivery, and return.",
}
PARKING_UNIT_TYPE_LABELS = {
    "inner_unit": "Inner Unit",
    "inner_end_unit": "Inner-End Unit",
    "corner_unit": "Corner Unit",
}
PARKING_UNIT_TYPE_LIMITS = {
    "inner_unit": {"car": 1, "motorcycle": 1},
    "inner_end_unit": {"car": 1, "motorcycle": 3},
    "corner_unit": {"car": 3, "motorcycle": 3},
}
def env_flag(name, default=False):
    raw_value = os.getenv(name)
    if raw_value is None or str(raw_value).strip() == "":
        return default
    return str(raw_value).strip().lower() in {"1", "true", "yes", "on"}


def env_int(name, default, minimum=None, maximum=None):
    raw_value = os.getenv(name)
    if raw_value is None or str(raw_value).strip() == "":
        return default
    try:
        parsed = int(str(raw_value).strip(), 0)
    except (TypeError, ValueError):
        return default
    if minimum is not None and parsed < minimum:
        return default
    if maximum is not None and parsed > maximum:
        return default
    return parsed


def load_env_file(env_path):
    path = Path(env_path)
    if not path.exists():
        return

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)
        key = key.strip().lstrip("\ufeff")
        if key.lower().startswith("export "):
            key = key[7:].strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


load_env_file(BASE_DIR.parent / ".env")

app = Flask(__name__)
app.config["SEND_FILE_MAX_AGE_DEFAULT"] = 0
running_tests = bool(os.getenv("PYTEST_CURRENT_TEST"))
debug_mode_enabled = os.getenv("FLASK_DEBUG", "0") == "1"

raw_cors_origins = os.getenv(
    "HOA_CORS_ORIGINS",
    "http://127.0.0.1:5000,http://localhost:5000",
)
cors_origins = [item.strip() for item in raw_cors_origins.split(",") if item.strip()]
if "*" in cors_origins:
    CORS(app)
else:
    CORS(app, resources={r"/*": {"origins": cors_origins}})


@app.after_request
def apply_response_security_headers(response):
    if (
        request.path in {"/", "/auth", "/dashboard"}
        or request.path.startswith("/auth/")
    ):
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"

    csp = "; ".join(
        [
            "default-src 'self'",
            "base-uri 'self'",
            "form-action 'self'",
            "frame-ancestors 'none'",
            "object-src 'none'",
            "img-src 'self' data: blob:",
            (
                "script-src 'self' 'unsafe-inline' 'unsafe-eval' "
                "https://cdn.tailwindcss.com https://unpkg.com https://cdn.jsdelivr.net"
            ),
            "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com",
            "font-src 'self' https://fonts.gstatic.com data:",
            "connect-src 'self'",
        ]
    )
    response.headers.setdefault("Content-Security-Policy", csp)
    response.headers.setdefault("Referrer-Policy", "same-origin")
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Cross-Origin-Opener-Policy", "same-origin")
    response.headers.setdefault("Cross-Origin-Resource-Policy", "same-origin")
    response.headers.setdefault("X-Permitted-Cross-Domain-Policies", "none")
    response.headers.setdefault(
        "Permissions-Policy",
        "camera=(), geolocation=(), microphone=(), payment=(), usb=()",
    )
    if request.is_secure or bool(app.config.get("HOA_SECURE_COOKIES", False)):
        response.headers.setdefault(
            "Strict-Transport-Security",
            "max-age=31536000; includeSubDomains",
        )
    return response

default_jwt_secret = "change_this_to_a_long_random_32_char_secret"
app.config["JWT_SECRET_KEY"] = os.getenv("JWT_SECRET_KEY", default_jwt_secret)
app.config["SECRET_KEY"] = os.getenv("FLASK_SECRET_KEY", app.config["JWT_SECRET_KEY"])
app.config["HOA_DB_ENGINE"] = os.getenv("HOA_DB_ENGINE", "sqlite").strip().lower()
app.config["HOA_DB_PATH"] = os.getenv("HOA_DB_PATH", str(DEFAULT_DB_PATH))
app.config["HOA_EXCEL_TEMPLATE"] = os.getenv(
    "HOA_EXCEL_TEMPLATE", str(DEFAULT_EXCEL_TEMPLATE)
)
app.config["HOA_EXPORT_FILE"] = os.getenv("HOA_EXPORT_FILE", str(DEFAULT_EXPORT_FILE))
app.config["HOA_DOCUMENT_UPLOAD_DIR"] = os.getenv(
    "HOA_DOCUMENT_UPLOAD_DIR", str(DEFAULT_DOCUMENT_UPLOAD_DIR)
)
app.config["HOA_UNIT_PREFIX"] = (
    str(os.getenv("HOA_UNIT_PREFIX", "NVD") or "NVD").strip().upper() or "NVD"
)
app.config["HOA_TIMEZONE"] = str(
    os.getenv("HOA_TIMEZONE", "Asia/Singapore") or "Asia/Singapore"
).strip() or "Asia/Singapore"
app.config["HOA_DOCUMENT_ALLOWED_EXTENSIONS"] = os.getenv(
    "HOA_DOCUMENT_ALLOWED_EXTENSIONS", DEFAULT_DOCUMENT_ALLOWED_EXTENSIONS
)
app.config["HOA_RFID_INGEST_KEY"] = os.getenv("HOA_RFID_INGEST_KEY", "").strip()
app.config["HOA_LOCAL_RFID_READER_ENABLED"] = env_flag(
    "HOA_LOCAL_RFID_READER_ENABLED",
    default=bool(LOCAL_RFID_READER_SUPPORTED and os.name == "nt"),
)
app.config["HOA_LOCAL_RFID_READER_VENDOR_ID"] = env_int(
    "HOA_LOCAL_RFID_READER_VENDOR_ID",
    DEFAULT_LOCAL_RFID_READER_VENDOR_ID,
    minimum=0,
    maximum=0xFFFF,
)
app.config["HOA_LOCAL_RFID_READER_PRODUCT_ID"] = env_int(
    "HOA_LOCAL_RFID_READER_PRODUCT_ID",
    DEFAULT_LOCAL_RFID_READER_PRODUCT_ID,
    minimum=0,
    maximum=0xFFFF,
)
app.config["HOA_LOCAL_RFID_READER_READ_TIMEOUT_MS"] = env_int(
    "HOA_LOCAL_RFID_READER_READ_TIMEOUT_MS",
    300,
    minimum=50,
    maximum=5000,
)
app.config["HOA_LOCAL_RFID_READER_WRITE_TIMEOUT_MS"] = env_int(
    "HOA_LOCAL_RFID_READER_WRITE_TIMEOUT_MS",
    1000,
    minimum=100,
    maximum=5000,
)
app.config["HOA_LOCAL_RFID_CAPTURE_WAIT_MS"] = env_int(
    "HOA_LOCAL_RFID_CAPTURE_WAIT_MS",
    2500,
    minimum=500,
    maximum=15000,
)
app.config["HOA_LOCAL_RFID_CAPTURE_RETRY_INTERVAL_MS"] = env_int(
    "HOA_LOCAL_RFID_CAPTURE_RETRY_INTERVAL_MS",
    120,
    minimum=25,
    maximum=2000,
)
app.config["HOA_TRUST_X_FORWARDED_FOR"] = env_flag(
    "HOA_TRUST_X_FORWARDED_FOR", default=False
)
app.config["HOA_ALLOW_INITIAL_SUPERADMIN_BOOTSTRAP"] = env_flag(
    "HOA_ALLOW_INITIAL_SUPERADMIN_BOOTSTRAP",
    default=debug_mode_enabled or running_tests,
)
app.config["HOA_SECURE_COOKIES"] = env_flag("HOA_SECURE_COOKIES", default=False)
app.config["HOA_RFID_AUTO_APPROVE_TYPES"] = os.getenv(
    "HOA_RFID_AUTO_APPROVE_TYPES", DEFAULT_RFID_AUTO_APPROVE_TYPES
)
try:
    rfid_debounce_seconds = int(os.getenv("HOA_RFID_DEBOUNCE_SECONDS", "3"))
except ValueError:
    rfid_debounce_seconds = 3
if rfid_debounce_seconds < 0:
    rfid_debounce_seconds = 3
if rfid_debounce_seconds > 60:
    rfid_debounce_seconds = 60
app.config["HOA_RFID_DEBOUNCE_SECONDS"] = rfid_debounce_seconds
try:
    rfid_enrollment_window_seconds = int(
        os.getenv("HOA_RFID_ENROLLMENT_WINDOW_SECONDS", "90")
    )
except ValueError:
    rfid_enrollment_window_seconds = 90
if rfid_enrollment_window_seconds < 15:
    rfid_enrollment_window_seconds = 15
if rfid_enrollment_window_seconds > 300:
    rfid_enrollment_window_seconds = 300
app.config["HOA_RFID_ENROLLMENT_WINDOW_SECONDS"] = rfid_enrollment_window_seconds
try:
    document_max_mb = int(os.getenv("HOA_DOCUMENT_MAX_MB", "10"))
except ValueError:
    document_max_mb = 10
if document_max_mb < 1:
    document_max_mb = 10
app.config["HOA_DOCUMENT_MAX_MB"] = document_max_mb
app.config["MAX_CONTENT_LENGTH"] = document_max_mb * 1024 * 1024
app.config["JSON_SORT_KEYS"] = False
app.config["TEMPLATES_AUTO_RELOAD"] = True
app.jinja_env.auto_reload = True

LOCAL_RFID_READER_LOCK = threading.Lock()

try:
    access_token_minutes = int(os.getenv("HOA_JWT_ACCESS_MINUTES", "30"))
except ValueError:
    access_token_minutes = 30
if access_token_minutes < 5:
    access_token_minutes = 30

try:
    refresh_token_days = int(os.getenv("HOA_JWT_REFRESH_DAYS", "7"))
except ValueError:
    refresh_token_days = 7
if refresh_token_days < 1:
    refresh_token_days = 7

app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(minutes=access_token_minutes)
app.config["JWT_REFRESH_TOKEN_EXPIRES"] = timedelta(days=refresh_token_days)
app.config["JWT_TOKEN_LOCATION"] = ["headers", "cookies"]
app.config["JWT_ACCESS_COOKIE_NAME"] = "hoa_access"
app.config["JWT_REFRESH_COOKIE_NAME"] = "hoa_refresh"
app.config["JWT_ACCESS_COOKIE_PATH"] = "/"
app.config["JWT_REFRESH_COOKIE_PATH"] = "/auth/refresh"
app.config["JWT_COOKIE_CSRF_PROTECT"] = False
app.config["JWT_COOKIE_SAMESITE"] = "Strict"
app.config["JWT_COOKIE_SECURE"] = bool(app.config["HOA_SECURE_COOKIES"])
if (
    app.config["JWT_SECRET_KEY"] == default_jwt_secret
    and not debug_mode_enabled
    and not running_tests
):
    raise RuntimeError(
        "JWT_SECRET_KEY is required in non-debug mode. "
        "Set it in your environment or .env file."
    )

jwt = JWTManager(app)
init_db(app)


def runtime_table_columns(db, table_name):
    if db_engine() == "mysql":
        rows = db.execute(f"SHOW COLUMNS FROM {table_name}").fetchall()
        return {str(row["Field"]).lower() for row in rows}
    rows = db.execute(f"PRAGMA table_info({table_name})").fetchall()
    return {str(row["name"]).lower() for row in rows}


def ensure_mysql_index(db, table_name, index_name, columns_csv):
    row = db.execute(
        "SELECT 1 AS found "
        "FROM information_schema.statistics "
        "WHERE table_schema = DATABASE() AND table_name = ? AND index_name = ? "
        "LIMIT 1",
        (table_name, index_name),
    ).fetchone()
    if row:
        return
    db.execute(f"CREATE INDEX {index_name} ON {table_name}({columns_csv})")


def ensure_runtime_schema():
    with app.app_context():
        db = get_db()
        engine = db_engine()
        try:
            admin_columns = runtime_table_columns(db, "admins")
        except DatabaseError as exc:
            if engine == "mysql":
                raise RuntimeError(
                    "MySQL base schema is missing. Import Application/db/db_V1_mysql.sql first."
                ) from exc
            raise
        if "is_active" not in admin_columns:
            if engine == "mysql":
                db.execute(
                    "ALTER TABLE admins ADD COLUMN is_active TINYINT(1) NOT NULL DEFAULT 1"
                )
            else:
                db.execute(
                    "ALTER TABLE admins ADD COLUMN is_active INTEGER NOT NULL DEFAULT 1"
                )
        if "token_invalid_before" not in admin_columns:
            if engine == "mysql":
                db.execute("ALTER TABLE admins ADD COLUMN token_invalid_before DATETIME")
            else:
                db.execute("ALTER TABLE admins ADD COLUMN token_invalid_before TEXT")
        if "token_version" not in admin_columns:
            if engine == "mysql":
                db.execute(
                    "ALTER TABLE admins ADD COLUMN token_version INT NOT NULL DEFAULT 0"
                )
            else:
                db.execute(
                    "ALTER TABLE admins ADD COLUMN token_version INTEGER NOT NULL DEFAULT 0"
                )

        member_columns = runtime_table_columns(db, "members")
        if "street_address" not in member_columns:
            if engine == "mysql":
                db.execute("ALTER TABLE members ADD COLUMN street_address VARCHAR(255)")
            else:
                db.execute("ALTER TABLE members ADD COLUMN street_address TEXT")
        if "block_number" not in member_columns:
            if engine == "mysql":
                db.execute("ALTER TABLE members ADD COLUMN block_number VARCHAR(40)")
            else:
                db.execute("ALTER TABLE members ADD COLUMN block_number TEXT")
        if "lot_number" not in member_columns:
            if engine == "mysql":
                db.execute("ALTER TABLE members ADD COLUMN lot_number VARCHAR(40)")
            else:
                db.execute("ALTER TABLE members ADD COLUMN lot_number TEXT")
        if "unit_type" not in member_columns:
            if engine == "mysql":
                db.execute("ALTER TABLE members ADD COLUMN unit_type VARCHAR(40)")
            else:
                db.execute("ALTER TABLE members ADD COLUMN unit_type TEXT")
        if "registered_parking_slot" not in member_columns:
            if engine == "mysql":
                db.execute("ALTER TABLE members ADD COLUMN registered_parking_slot VARCHAR(120)")
            else:
                db.execute("ALTER TABLE members ADD COLUMN registered_parking_slot TEXT")
        if "monthly_due" not in member_columns:
            if engine == "mysql":
                db.execute(
                    "ALTER TABLE members ADD COLUMN monthly_due DECIMAL(14,2) NOT NULL DEFAULT 0"
                )
            else:
                db.execute(
                    "ALTER TABLE members ADD COLUMN monthly_due REAL NOT NULL DEFAULT 0"
                )
        if "joined_date" not in member_columns:
            if engine == "mysql":
                db.execute("ALTER TABLE members ADD COLUMN joined_date DATE NULL")
            else:
                db.execute("ALTER TABLE members ADD COLUMN joined_date TEXT")
        if "member_category" not in member_columns:
            if engine == "mysql":
                db.execute(
                    "ALTER TABLE members ADD COLUMN member_category VARCHAR(20) NOT NULL DEFAULT 'old'"
                )
            else:
                db.execute(
                    "ALTER TABLE members ADD COLUMN member_category TEXT NOT NULL DEFAULT 'old'"
                )
        if engine == "mysql":
            db.execute(
                "UPDATE members SET joined_date = DATE(created_at) "
                "WHERE joined_date IS NULL AND created_at IS NOT NULL"
            )
        else:
            db.execute(
                "UPDATE members SET joined_date = substr(created_at, 1, 10) "
                "WHERE (joined_date IS NULL OR TRIM(joined_date) = '') "
                "AND created_at IS NOT NULL"
            )
        db.execute(
            "UPDATE members SET member_category = 'old' "
            "WHERE member_category IS NULL OR TRIM(member_category) = ''"
        )

        contribution_columns = runtime_table_columns(db, "contributions")
        if "billing_month" not in contribution_columns:
            if engine == "mysql":
                db.execute("ALTER TABLE contributions ADD COLUMN billing_month VARCHAR(7)")
            else:
                db.execute("ALTER TABLE contributions ADD COLUMN billing_month TEXT")
        if "allocation_type" not in contribution_columns:
            if engine == "mysql":
                db.execute(
                    "ALTER TABLE contributions ADD COLUMN allocation_type "
                    "ENUM('current','advance','arrears','plan','rental') NOT NULL DEFAULT 'current'"
                )
            else:
                db.execute(
                    "ALTER TABLE contributions ADD COLUMN allocation_type TEXT "
                    "NOT NULL DEFAULT 'current' "
                    "CHECK(allocation_type IN ('current','advance','arrears','plan','rental'))"
                )
        if "coverage_mode" not in contribution_columns:
            if engine == "mysql":
                db.execute(
                    "ALTER TABLE contributions ADD COLUMN coverage_mode VARCHAR(40) NOT NULL DEFAULT 'monthly'"
                )
            else:
                db.execute(
                    "ALTER TABLE contributions ADD COLUMN coverage_mode TEXT NOT NULL DEFAULT 'monthly'"
                )
        if "coverage_months" not in contribution_columns:
            if engine == "mysql":
                db.execute(
                    "ALTER TABLE contributions ADD COLUMN coverage_months INT NOT NULL DEFAULT 1"
                )
            else:
                db.execute(
                    "ALTER TABLE contributions ADD COLUMN coverage_months INTEGER NOT NULL DEFAULT 1"
                )

        document_form_data_columns = runtime_table_columns(db, "document_form_data")
        if "package_reference_no" not in document_form_data_columns:
            if engine == "mysql":
                db.execute(
                    "ALTER TABLE document_form_data ADD COLUMN package_reference_no VARCHAR(32)"
                )
            else:
                db.execute(
                    "ALTER TABLE document_form_data ADD COLUMN package_reference_no TEXT"
                )

        transaction_columns = runtime_table_columns(db, "transactions")
        if "transaction_group" not in transaction_columns:
            if engine == "mysql":
                db.execute(
                    "ALTER TABLE transactions ADD COLUMN transaction_group "
                    "VARCHAR(80) NOT NULL DEFAULT 'general'"
                )
            else:
                db.execute(
                    "ALTER TABLE transactions ADD COLUMN transaction_group TEXT "
                    "NOT NULL DEFAULT 'general'"
                )
        if "member_id" not in transaction_columns:
            if engine == "mysql":
                db.execute("ALTER TABLE transactions ADD COLUMN member_id INT NULL")
            else:
                db.execute("ALTER TABLE transactions ADD COLUMN member_id INTEGER")
        if "related_document_id" not in transaction_columns:
            if engine == "mysql":
                db.execute(
                    "ALTER TABLE transactions ADD COLUMN related_document_id INT NULL"
                )
            else:
                db.execute(
                    "ALTER TABLE transactions ADD COLUMN related_document_id INTEGER"
                )
        if "related_document_type" not in transaction_columns:
            if engine == "mysql":
                db.execute(
                    "ALTER TABLE transactions ADD COLUMN related_document_type VARCHAR(120) NULL"
                )
            else:
                db.execute(
                    "ALTER TABLE transactions ADD COLUMN related_document_type TEXT"
                )
        db.execute(
            "UPDATE transactions SET transaction_group = 'construction_bond_held' "
            "WHERE transaction_group = 'work_permit_cash_bond'"
        )
        db.execute(
            "UPDATE transactions SET transaction_group = 'construction_admin_fee' "
            "WHERE transaction_group = 'work_permit_admin_fee'"
        )

        document_columns = runtime_table_columns(db, "documents")
        if "mime_type" not in document_columns:
            if engine == "mysql":
                db.execute("ALTER TABLE documents ADD COLUMN mime_type VARCHAR(255)")
            else:
                db.execute("ALTER TABLE documents ADD COLUMN mime_type TEXT")
        if "file_size" not in document_columns:
            if engine == "mysql":
                db.execute("ALTER TABLE documents ADD COLUMN file_size BIGINT")
            else:
                db.execute("ALTER TABLE documents ADD COLUMN file_size INTEGER")

        rental_order_columns = runtime_table_columns(db, "rental_orders")
        if "rental_term" not in rental_order_columns:
            if engine == "mysql":
                db.execute(
                    "ALTER TABLE rental_orders ADD COLUMN rental_term VARCHAR(40) NULL"
                )
            else:
                db.execute(
                    "ALTER TABLE rental_orders ADD COLUMN rental_term TEXT"
                )

        work_permit_processing_columns = runtime_table_columns(db, "work_permit_processing")
        if "contractor_ids_checked" not in work_permit_processing_columns:
            if engine == "mysql":
                db.execute(
                    "ALTER TABLE work_permit_processing ADD COLUMN contractor_ids_checked TINYINT(1) NOT NULL DEFAULT 0"
                )
            else:
                db.execute(
                    "ALTER TABLE work_permit_processing ADD COLUMN contractor_ids_checked INTEGER NOT NULL DEFAULT 0"
                )
        if "worker_ids_checked" not in work_permit_processing_columns:
            if engine == "mysql":
                db.execute(
                    "ALTER TABLE work_permit_processing ADD COLUMN worker_ids_checked TINYINT(1) NOT NULL DEFAULT 0"
                )
            else:
                db.execute(
                    "ALTER TABLE work_permit_processing ADD COLUMN worker_ids_checked INTEGER NOT NULL DEFAULT 0"
                )
        if "worker_signatures_checked" not in work_permit_processing_columns:
            if engine == "mysql":
                db.execute(
                    "ALTER TABLE work_permit_processing ADD COLUMN worker_signatures_checked TINYINT(1) NOT NULL DEFAULT 0"
                )
            else:
                db.execute(
                    "ALTER TABLE work_permit_processing ADD COLUMN worker_signatures_checked INTEGER NOT NULL DEFAULT 0"
                )

        if engine == "mysql":
            db.execute(
                "CREATE TABLE IF NOT EXISTS admin_rfid_cards ("
                "  card_id INT AUTO_INCREMENT PRIMARY KEY,"
                "  admin_id INT NOT NULL,"
                "  rfid_uid VARCHAR(120) NOT NULL UNIQUE,"
                "  pin_hash VARCHAR(255),"
                "  is_active TINYINT(1) NOT NULL DEFAULT 1,"
                "  issued_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,"
                "  CONSTRAINT fk_admin_rfid_cards_admin FOREIGN KEY (admin_id) "
                "    REFERENCES admins(admin_id) ON DELETE CASCADE"
                ") ENGINE=InnoDB"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS rfid_enrollment_sessions ("
                "  enrollment_id INT AUTO_INCREMENT PRIMARY KEY,"
                "  requested_by INT NOT NULL,"
                "  status VARCHAR(40) NOT NULL DEFAULT 'pending',"
                "  requested_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,"
                "  expires_at DATETIME NULL,"
                "  scanned_rfid_uid VARCHAR(120) NULL,"
                "  scan_source VARCHAR(40) NULL,"
                "  scan_reader_id VARCHAR(120) NULL,"
                "  scanned_at DATETIME NULL,"
                "  assigned_target_type VARCHAR(40) NULL,"
                "  assigned_target_id INT NULL,"
                "  assigned_at DATETIME NULL,"
                "  CONSTRAINT fk_rfid_enrollment_sessions_admin FOREIGN KEY (requested_by) "
                "    REFERENCES admins(admin_id) ON DELETE CASCADE"
                ") ENGINE=InnoDB"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS meeting_sessions ("
                "  session_id INT AUTO_INCREMENT PRIMARY KEY,"
                "  title VARCHAR(255) NOT NULL,"
                "  status ENUM('active','closed') NOT NULL DEFAULT 'active',"
                "  started_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,"
                "  ended_at DATETIME NULL,"
                "  created_by INT NULL,"
                "  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,"
                "  CONSTRAINT fk_meeting_sessions_admin FOREIGN KEY (created_by) "
                "    REFERENCES admins(admin_id)"
                ") ENGINE=InnoDB"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS meeting_attendance ("
                "  attendance_id INT AUTO_INCREMENT PRIMARY KEY,"
                "  session_id INT NOT NULL,"
                "  member_id INT NULL,"
                "  rfid_uid VARCHAR(120) NOT NULL,"
                "  reader_id VARCHAR(120) NULL,"
                "  source VARCHAR(40) NULL DEFAULT 'rfid',"
                "  scanned_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,"
                "  UNIQUE KEY uq_meeting_attendance_session_uid (session_id, rfid_uid),"
                "  CONSTRAINT fk_meeting_attendance_session FOREIGN KEY (session_id) "
                "    REFERENCES meeting_sessions(session_id) ON DELETE CASCADE,"
                "  CONSTRAINT fk_meeting_attendance_member FOREIGN KEY (member_id) "
                "    REFERENCES members(member_id)"
                ") ENGINE=InnoDB"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS app_settings ("
                "  setting_key VARCHAR(120) PRIMARY KEY,"
                "  setting_value TEXT,"
                "  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP "
                "    ON UPDATE CURRENT_TIMESTAMP"
                ") ENGINE=InnoDB"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS monthly_due_schedule ("
                "  schedule_id INT AUTO_INCREMENT PRIMARY KEY,"
                "  effective_date DATE NOT NULL,"
                "  monthly_due DECIMAL(14,2) NOT NULL DEFAULT 0.00,"
                "  endorsed_by VARCHAR(255),"
                "  approved_by VARCHAR(255),"
                "  notes TEXT,"
                "  created_by INT,"
                "  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,"
                "  CONSTRAINT fk_monthly_due_schedule_admin FOREIGN KEY (created_by) "
                "    REFERENCES admins(admin_id)"
                ") ENGINE=InnoDB"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS auth_login_attempts ("
                "  identifier VARCHAR(255) PRIMARY KEY,"
                "  failed_count INT NOT NULL DEFAULT 0,"
                "  locked_until DATETIME,"
                "  last_failed_at DATETIME,"
                "  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP "
                "    ON UPDATE CURRENT_TIMESTAMP"
                ") ENGINE=InnoDB"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS revoked_tokens ("
                "  jti VARCHAR(255) PRIMARY KEY,"
                "  token_type VARCHAR(32) NOT NULL,"
                "  revoked_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,"
                "  expires_at DATETIME,"
                "  admin_id INT"
                ") ENGINE=InnoDB"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS schema_migrations ("
                "  version INT PRIMARY KEY,"
                "  name VARCHAR(255) NOT NULL,"
                "  applied_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP"
                ") ENGINE=InnoDB"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS payment_plans ("
                "  plan_id INT AUTO_INCREMENT PRIMARY KEY,"
                "  member_id INT NOT NULL,"
                "  title VARCHAR(255),"
                "  total_amount DECIMAL(14,2) NOT NULL,"
                "  installment_amount DECIMAL(14,2) NOT NULL,"
                "  installments_count INT NOT NULL,"
                "  start_month VARCHAR(7) NOT NULL,"
                "  status ENUM('active','completed','cancelled','defaulted') NOT NULL DEFAULT 'active',"
                "  created_by INT,"
                "  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,"
                "  CONSTRAINT fk_payment_plans_member FOREIGN KEY (member_id) REFERENCES members(member_id),"
                "  CONSTRAINT fk_payment_plans_admin FOREIGN KEY (created_by) REFERENCES admins(admin_id)"
                ") ENGINE=InnoDB"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS payment_plan_installments ("
                "  installment_id INT AUTO_INCREMENT PRIMARY KEY,"
                "  plan_id INT NOT NULL,"
                "  due_month VARCHAR(7) NOT NULL,"
                "  amount_due DECIMAL(14,2) NOT NULL,"
                "  amount_paid DECIMAL(14,2) NOT NULL DEFAULT 0.00,"
                "  status ENUM('pending','paid','late') NOT NULL DEFAULT 'pending',"
                "  paid_at DATETIME NULL,"
                "  contribution_id INT NULL,"
                "  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,"
                "  UNIQUE KEY uq_plan_installment_month (plan_id, due_month),"
                "  CONSTRAINT fk_plan_installments_plan FOREIGN KEY (plan_id) "
                "    REFERENCES payment_plans(plan_id) ON DELETE CASCADE"
                ") ENGINE=InnoDB"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS rentable_items ("
                "  item_id INT AUTO_INCREMENT PRIMARY KEY,"
                "  item_name VARCHAR(255) NOT NULL UNIQUE,"
                "  category VARCHAR(120),"
                "  unit_price DECIMAL(14,2) NOT NULL DEFAULT 0.00,"
                "  is_active TINYINT(1) NOT NULL DEFAULT 1,"
                "  created_by INT,"
                "  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,"
                "  CONSTRAINT fk_rentable_items_admin FOREIGN KEY (created_by) REFERENCES admins(admin_id)"
                ") ENGINE=InnoDB"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS rental_orders ("
                "  order_id INT AUTO_INCREMENT PRIMARY KEY,"
                "  member_id INT NULL,"
                "  item_id INT NOT NULL,"
                "  quantity INT NOT NULL DEFAULT 1,"
                "  unit_price DECIMAL(14,2) NOT NULL DEFAULT 0.00,"
                "  total_amount DECIMAL(14,2) NOT NULL DEFAULT 0.00,"
                "  paid_amount DECIMAL(14,2) NOT NULL DEFAULT 0.00,"
                "  status ENUM('pending','active','paid','cancelled') NOT NULL DEFAULT 'pending',"
                "  rental_start DATETIME NULL,"
                "  rental_end DATETIME NULL,"
                "  notes TEXT,"
                "  created_by INT,"
                "  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,"
                "  CONSTRAINT fk_rental_orders_member FOREIGN KEY (member_id) REFERENCES members(member_id),"
                "  CONSTRAINT fk_rental_orders_item FOREIGN KEY (item_id) REFERENCES rentable_items(item_id),"
                "  CONSTRAINT fk_rental_orders_admin FOREIGN KEY (created_by) REFERENCES admins(admin_id)"
                ") ENGINE=InnoDB"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS rental_payments ("
                "  rental_payment_id INT AUTO_INCREMENT PRIMARY KEY,"
                "  order_id INT NOT NULL,"
                "  amount DECIMAL(14,2) NOT NULL,"
                "  payment_method VARCHAR(80),"
                "  reference_no VARCHAR(120),"
                "  transaction_id INT,"
                "  recorded_by INT,"
                "  paid_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,"
                "  CONSTRAINT fk_rental_payments_order FOREIGN KEY (order_id) "
                "    REFERENCES rental_orders(order_id) ON DELETE CASCADE,"
                "  CONSTRAINT fk_rental_payments_tx FOREIGN KEY (transaction_id) REFERENCES transactions(transaction_id),"
                "  CONSTRAINT fk_rental_payments_admin FOREIGN KEY (recorded_by) REFERENCES admins(admin_id)"
                ") ENGINE=InnoDB"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS document_form_data ("
                "  document_id INT PRIMARY KEY,"
                "  template_key VARCHAR(120) NOT NULL,"
                "  field_values LONGTEXT,"
                "  package_reference_no VARCHAR(32),"
                "  signature_name VARCHAR(255),"
                "  signature_role VARCHAR(255),"
                "  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,"
                "  CONSTRAINT fk_document_form_data_document FOREIGN KEY (document_id) "
                "    REFERENCES documents(document_id) ON DELETE CASCADE"
                ") ENGINE=InnoDB"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS work_permit_processing ("
                "  processing_id INT AUTO_INCREMENT PRIMARY KEY,"
                "  document_id INT NOT NULL UNIQUE,"
                "  member_id INT NOT NULL,"
                "  contractor_checked TINYINT(1) NOT NULL DEFAULT 0,"
                "  workers_checked TINYINT(1) NOT NULL DEFAULT 0,"
                "  layout_checked TINYINT(1) NOT NULL DEFAULT 0,"
                "  other_requirements_checked TINYINT(1) NOT NULL DEFAULT 0,"
                "  contractor_ids_checked TINYINT(1) NOT NULL DEFAULT 0,"
                "  worker_ids_checked TINYINT(1) NOT NULL DEFAULT 0,"
                "  worker_signatures_checked TINYINT(1) NOT NULL DEFAULT 0,"
                "  cash_bond_amount DECIMAL(14,2) NOT NULL DEFAULT 0.00,"
                "  admin_fee_amount DECIMAL(14,2) NOT NULL DEFAULT 0.00,"
                "  cash_bond_transaction_id INT NULL,"
                "  admin_fee_transaction_id INT NULL,"
                "  remarks TEXT,"
                "  processed_by INT,"
                "  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,"
                "  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP "
                "    ON UPDATE CURRENT_TIMESTAMP,"
                "  CONSTRAINT fk_work_permit_processing_document FOREIGN KEY (document_id) "
                "    REFERENCES documents(document_id) ON DELETE CASCADE,"
                "  CONSTRAINT fk_work_permit_processing_member FOREIGN KEY (member_id) "
                "    REFERENCES members(member_id),"
                "  CONSTRAINT fk_work_permit_processing_cash_tx FOREIGN KEY (cash_bond_transaction_id) "
                "    REFERENCES transactions(transaction_id),"
                "  CONSTRAINT fk_work_permit_processing_admin_tx FOREIGN KEY (admin_fee_transaction_id) "
                "    REFERENCES transactions(transaction_id),"
                "  CONSTRAINT fk_work_permit_processing_admin FOREIGN KEY (processed_by) "
                "    REFERENCES admins(admin_id)"
                ") ENGINE=InnoDB"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS cash_turnovers ("
                "  turnover_id INT AUTO_INCREMENT PRIMARY KEY,"
                "  turnover_no VARCHAR(80),"
                "  date_from DATE NOT NULL,"
                "  date_to DATE NOT NULL,"
                "  cash_in_rows LONGTEXT,"
                "  cash_out_rows LONGTEXT,"
                "  cash_in_total DECIMAL(14,2) NOT NULL DEFAULT 0.00,"
                "  cash_out_total DECIMAL(14,2) NOT NULL DEFAULT 0.00,"
                "  net_total DECIMAL(14,2) NOT NULL DEFAULT 0.00,"
                "  remarks TEXT,"
                "  created_by INT,"
                "  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,"
                "  CONSTRAINT fk_cash_turnovers_admin FOREIGN KEY (created_by) REFERENCES admins(admin_id)"
                ") ENGINE=InnoDB"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS dashboard_messages ("
                "  message_id INT AUTO_INCREMENT PRIMARY KEY,"
                "  recipient_admin_id INT NOT NULL,"
                "  title VARCHAR(255) NOT NULL,"
                "  body TEXT,"
                "  link_path VARCHAR(255),"
                "  message_type VARCHAR(80) NOT NULL DEFAULT 'general',"
                "  is_read TINYINT(1) NOT NULL DEFAULT 0,"
                "  read_at DATETIME NULL,"
                "  created_by INT,"
                "  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,"
                "  CONSTRAINT fk_dashboard_messages_recipient FOREIGN KEY (recipient_admin_id) REFERENCES admins(admin_id),"
                "  CONSTRAINT fk_dashboard_messages_admin FOREIGN KEY (created_by) REFERENCES admins(admin_id)"
                ") ENGINE=InnoDB"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS permit_deliveries ("
                "  delivery_id INT AUTO_INCREMENT PRIMARY KEY,"
                "  document_id INT NOT NULL,"
                "  channel ENUM('email','dashboard') NOT NULL,"
                "  recipient_email VARCHAR(255),"
                "  recipient_admin_id INT,"
                "  status ENUM('queued','sent','failed') NOT NULL DEFAULT 'queued',"
                "  message TEXT,"
                "  error_message TEXT,"
                "  sent_at DATETIME NULL,"
                "  created_by INT,"
                "  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,"
                "  CONSTRAINT fk_permit_deliveries_document FOREIGN KEY (document_id) REFERENCES documents(document_id),"
                "  CONSTRAINT fk_permit_deliveries_recipient FOREIGN KEY (recipient_admin_id) REFERENCES admins(admin_id),"
                "  CONSTRAINT fk_permit_deliveries_admin FOREIGN KEY (created_by) REFERENCES admins(admin_id)"
                ") ENGINE=InnoDB"
            )
            ensure_mysql_index(
                db, "access_logs", "idx_access_logs_member_time", "member_id, access_time"
            )
            ensure_mysql_index(
                db,
                "contributions",
                "idx_contributions_member_time",
                "member_id, contributed_at",
            )
            ensure_mysql_index(
                db, "transactions", "idx_transactions_time", "recorded_at"
            )
            ensure_mysql_index(
                db,
                "transactions",
                "idx_transactions_group_member",
                "transaction_group, member_id",
            )
            ensure_mysql_index(
                db,
                "documents",
                "idx_documents_status_uploaded",
                "status, uploaded_at",
            )
            ensure_mysql_index(
                db,
                "work_permit_processing",
                "idx_work_permit_processing_member",
                "member_id, updated_at",
            )
            ensure_mysql_index(
                db, "approvals", "idx_approvals_action_time", "action_time"
            )
            ensure_mysql_index(
                db, "audit_trail", "idx_audit_action_time", "action_time"
            )
            ensure_mysql_index(
                db, "admin_rfid_cards", "idx_admin_rfid_cards_admin", "admin_id"
            )
            ensure_mysql_index(
                db,
                "rfid_enrollment_sessions",
                "idx_rfid_enrollment_sessions_status_requested",
                "status, requested_at",
            )
            ensure_mysql_index(
                db, "meeting_sessions", "idx_meeting_sessions_status", "status"
            )
            ensure_mysql_index(
                db,
                "meeting_attendance",
                "idx_meeting_attendance_session_scanned",
                "session_id, scanned_at",
            )
            ensure_mysql_index(
                db,
                "contributions",
                "idx_contributions_member_billing_month",
                "member_id, billing_month",
            )
            ensure_mysql_index(
                db, "payment_plans", "idx_payment_plans_member_status", "member_id, status"
            )
            ensure_mysql_index(
                db,
                "payment_plan_installments",
                "idx_plan_installments_plan_status",
                "plan_id, status",
            )
            ensure_mysql_index(
                db, "rentable_items", "idx_rentable_items_active", "is_active"
            )
            ensure_mysql_index(
                db,
                "rental_orders",
                "idx_rental_orders_status_created",
                "status, created_at",
            )
            ensure_mysql_index(
                db,
                "rental_payments",
                "idx_rental_payments_order_paid",
                "order_id, paid_at",
            )
            ensure_mysql_index(
                db,
                "dashboard_messages",
                "idx_dashboard_messages_recipient_read",
                "recipient_admin_id, is_read",
            )
            ensure_mysql_index(
                db,
                "permit_deliveries",
                "idx_permit_deliveries_document_created",
                "document_id, created_at",
            )
            ensure_mysql_index(
                db,
                "monthly_due_schedule",
                "idx_monthly_due_schedule_effective_date",
                "effective_date",
            )
            ensure_mysql_index(
                db,
                "cash_turnovers",
                "idx_cash_turnovers_date_range",
                "date_from, date_to",
            )
        else:
            db.execute(
                "CREATE TABLE IF NOT EXISTS admin_rfid_cards ("
                "  card_id INTEGER PRIMARY KEY AUTOINCREMENT,"
                "  admin_id INTEGER NOT NULL,"
                "  rfid_uid TEXT NOT NULL UNIQUE,"
                "  pin_hash TEXT,"
                "  is_active INTEGER NOT NULL DEFAULT 1,"
                "  issued_at TEXT DEFAULT (datetime('now')),"
                "  FOREIGN KEY (admin_id) REFERENCES admins(admin_id) ON DELETE CASCADE"
                ")"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS rfid_enrollment_sessions ("
                "  enrollment_id INTEGER PRIMARY KEY AUTOINCREMENT,"
                "  requested_by INTEGER NOT NULL,"
                "  status TEXT NOT NULL DEFAULT 'pending' "
                "    CHECK(status IN ('pending','completed','assigned','cancelled','expired')),"
                "  requested_at TEXT DEFAULT (datetime('now')),"
                "  expires_at TEXT,"
                "  scanned_rfid_uid TEXT,"
                "  scan_source TEXT,"
                "  scan_reader_id TEXT,"
                "  scanned_at TEXT,"
                "  assigned_target_type TEXT,"
                "  assigned_target_id INTEGER,"
                "  assigned_at TEXT,"
                "  FOREIGN KEY (requested_by) REFERENCES admins(admin_id) ON DELETE CASCADE"
                ")"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS meeting_sessions ("
                "  session_id INTEGER PRIMARY KEY AUTOINCREMENT,"
                "  title TEXT NOT NULL,"
                "  status TEXT NOT NULL DEFAULT 'active' CHECK(status IN ('active','closed')),"
                "  started_at TEXT DEFAULT (datetime('now')),"
                "  ended_at TEXT,"
                "  created_by INTEGER,"
                "  created_at TEXT DEFAULT (datetime('now')),"
                "  FOREIGN KEY (created_by) REFERENCES admins(admin_id)"
                ")"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS meeting_attendance ("
                "  attendance_id INTEGER PRIMARY KEY AUTOINCREMENT,"
                "  session_id INTEGER NOT NULL,"
                "  member_id INTEGER,"
                "  rfid_uid TEXT NOT NULL,"
                "  reader_id TEXT,"
                "  source TEXT DEFAULT 'rfid',"
                "  scanned_at TEXT DEFAULT (datetime('now')),"
                "  UNIQUE(session_id, rfid_uid),"
                "  FOREIGN KEY (session_id) REFERENCES meeting_sessions(session_id) ON DELETE CASCADE,"
                "  FOREIGN KEY (member_id) REFERENCES members(member_id)"
                ")"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS app_settings ("
                "  setting_key TEXT PRIMARY KEY,"
                "  setting_value TEXT,"
                "  updated_at TEXT DEFAULT (datetime('now'))"
                ")"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS monthly_due_schedule ("
                "  schedule_id INTEGER PRIMARY KEY AUTOINCREMENT,"
                "  effective_date TEXT NOT NULL,"
                "  monthly_due REAL NOT NULL DEFAULT 0,"
                "  endorsed_by TEXT,"
                "  approved_by TEXT,"
                "  notes TEXT,"
                "  created_by INTEGER,"
                "  created_at TEXT DEFAULT (datetime('now')),"
                "  FOREIGN KEY (created_by) REFERENCES admins(admin_id)"
                ")"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS auth_login_attempts ("
                "  identifier TEXT PRIMARY KEY,"
                "  failed_count INTEGER NOT NULL DEFAULT 0,"
                "  locked_until TEXT,"
                "  last_failed_at TEXT,"
                "  updated_at TEXT DEFAULT (datetime('now'))"
                ")"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS revoked_tokens ("
                "  jti TEXT PRIMARY KEY,"
                "  token_type TEXT NOT NULL,"
                "  revoked_at TEXT DEFAULT (datetime('now')),"
                "  expires_at TEXT,"
                "  admin_id INTEGER"
                ")"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS schema_migrations ("
                "  version INTEGER PRIMARY KEY,"
                "  name TEXT NOT NULL,"
                "  applied_at TEXT DEFAULT (datetime('now'))"
                ")"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS payment_plans ("
                "  plan_id INTEGER PRIMARY KEY AUTOINCREMENT,"
                "  member_id INTEGER NOT NULL,"
                "  title TEXT,"
                "  total_amount REAL NOT NULL,"
                "  installment_amount REAL NOT NULL,"
                "  installments_count INTEGER NOT NULL,"
                "  start_month TEXT NOT NULL,"
                "  status TEXT NOT NULL DEFAULT 'active' "
                "    CHECK(status IN ('active','completed','cancelled','defaulted')),"
                "  created_by INTEGER,"
                "  created_at TEXT DEFAULT (datetime('now')),"
                "  FOREIGN KEY (member_id) REFERENCES members(member_id),"
                "  FOREIGN KEY (created_by) REFERENCES admins(admin_id)"
                ")"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS payment_plan_installments ("
                "  installment_id INTEGER PRIMARY KEY AUTOINCREMENT,"
                "  plan_id INTEGER NOT NULL,"
                "  due_month TEXT NOT NULL,"
                "  amount_due REAL NOT NULL,"
                "  amount_paid REAL NOT NULL DEFAULT 0,"
                "  status TEXT NOT NULL DEFAULT 'pending' "
                "    CHECK(status IN ('pending','paid','late')),"
                "  paid_at TEXT,"
                "  contribution_id INTEGER,"
                "  created_at TEXT DEFAULT (datetime('now')),"
                "  UNIQUE(plan_id, due_month),"
                "  FOREIGN KEY (plan_id) REFERENCES payment_plans(plan_id) ON DELETE CASCADE"
                ")"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS rentable_items ("
                "  item_id INTEGER PRIMARY KEY AUTOINCREMENT,"
                "  item_name TEXT NOT NULL UNIQUE,"
                "  category TEXT,"
                "  unit_price REAL NOT NULL DEFAULT 0,"
                "  is_active INTEGER NOT NULL DEFAULT 1,"
                "  created_by INTEGER,"
                "  created_at TEXT DEFAULT (datetime('now')),"
                "  FOREIGN KEY (created_by) REFERENCES admins(admin_id)"
                ")"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS rental_orders ("
                "  order_id INTEGER PRIMARY KEY AUTOINCREMENT,"
                "  member_id INTEGER,"
                "  item_id INTEGER NOT NULL,"
                "  quantity INTEGER NOT NULL DEFAULT 1,"
                "  unit_price REAL NOT NULL DEFAULT 0,"
                "  total_amount REAL NOT NULL DEFAULT 0,"
                "  paid_amount REAL NOT NULL DEFAULT 0,"
                "  status TEXT NOT NULL DEFAULT 'pending' "
                "    CHECK(status IN ('pending','active','paid','cancelled')),"
                "  rental_start TEXT,"
                "  rental_end TEXT,"
                "  notes TEXT,"
                "  created_by INTEGER,"
                "  created_at TEXT DEFAULT (datetime('now')),"
                "  FOREIGN KEY (member_id) REFERENCES members(member_id),"
                "  FOREIGN KEY (item_id) REFERENCES rentable_items(item_id),"
                "  FOREIGN KEY (created_by) REFERENCES admins(admin_id)"
                ")"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS rental_payments ("
                "  rental_payment_id INTEGER PRIMARY KEY AUTOINCREMENT,"
                "  order_id INTEGER NOT NULL,"
                "  amount REAL NOT NULL,"
                "  payment_method TEXT,"
                "  reference_no TEXT,"
                "  transaction_id INTEGER,"
                "  recorded_by INTEGER,"
                "  paid_at TEXT DEFAULT (datetime('now')),"
                "  FOREIGN KEY (order_id) REFERENCES rental_orders(order_id) ON DELETE CASCADE,"
                "  FOREIGN KEY (transaction_id) REFERENCES transactions(transaction_id),"
                "  FOREIGN KEY (recorded_by) REFERENCES admins(admin_id)"
                ")"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS document_form_data ("
                "  document_id INTEGER PRIMARY KEY,"
                "  template_key TEXT NOT NULL,"
                "  field_values TEXT,"
                "  package_reference_no TEXT,"
                "  signature_name TEXT,"
                "  signature_role TEXT,"
                "  created_at TEXT DEFAULT (datetime('now')),"
                "  FOREIGN KEY (document_id) REFERENCES documents(document_id) ON DELETE CASCADE"
                ")"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS work_permit_processing ("
                "  processing_id INTEGER PRIMARY KEY AUTOINCREMENT,"
                "  document_id INTEGER NOT NULL UNIQUE,"
                "  member_id INTEGER NOT NULL,"
                "  contractor_checked INTEGER NOT NULL DEFAULT 0,"
                "  workers_checked INTEGER NOT NULL DEFAULT 0,"
                "  layout_checked INTEGER NOT NULL DEFAULT 0,"
                "  other_requirements_checked INTEGER NOT NULL DEFAULT 0,"
                "  contractor_ids_checked INTEGER NOT NULL DEFAULT 0,"
                "  worker_ids_checked INTEGER NOT NULL DEFAULT 0,"
                "  worker_signatures_checked INTEGER NOT NULL DEFAULT 0,"
                "  cash_bond_amount REAL NOT NULL DEFAULT 0,"
                "  admin_fee_amount REAL NOT NULL DEFAULT 0,"
                "  cash_bond_transaction_id INTEGER,"
                "  admin_fee_transaction_id INTEGER,"
                "  remarks TEXT,"
                "  processed_by INTEGER,"
                "  created_at TEXT DEFAULT (datetime('now')),"
                "  updated_at TEXT DEFAULT (datetime('now')),"
                "  FOREIGN KEY (document_id) REFERENCES documents(document_id) ON DELETE CASCADE,"
                "  FOREIGN KEY (member_id) REFERENCES members(member_id),"
                "  FOREIGN KEY (cash_bond_transaction_id) REFERENCES transactions(transaction_id),"
                "  FOREIGN KEY (admin_fee_transaction_id) REFERENCES transactions(transaction_id),"
                "  FOREIGN KEY (processed_by) REFERENCES admins(admin_id)"
                ")"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS cash_turnovers ("
                "  turnover_id INTEGER PRIMARY KEY AUTOINCREMENT,"
                "  turnover_no TEXT,"
                "  date_from TEXT NOT NULL,"
                "  date_to TEXT NOT NULL,"
                "  cash_in_rows TEXT,"
                "  cash_out_rows TEXT,"
                "  cash_in_total REAL NOT NULL DEFAULT 0,"
                "  cash_out_total REAL NOT NULL DEFAULT 0,"
                "  net_total REAL NOT NULL DEFAULT 0,"
                "  remarks TEXT,"
                "  created_by INTEGER,"
                "  created_at TEXT DEFAULT (datetime('now')),"
                "  FOREIGN KEY (created_by) REFERENCES admins(admin_id)"
                ")"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS dashboard_messages ("
                "  message_id INTEGER PRIMARY KEY AUTOINCREMENT,"
                "  recipient_admin_id INTEGER NOT NULL,"
                "  title TEXT NOT NULL,"
                "  body TEXT,"
                "  link_path TEXT,"
                "  message_type TEXT NOT NULL DEFAULT 'general',"
                "  is_read INTEGER NOT NULL DEFAULT 0,"
                "  read_at TEXT,"
                "  created_by INTEGER,"
                "  created_at TEXT DEFAULT (datetime('now')),"
                "  FOREIGN KEY (recipient_admin_id) REFERENCES admins(admin_id),"
                "  FOREIGN KEY (created_by) REFERENCES admins(admin_id)"
                ")"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS permit_deliveries ("
                "  delivery_id INTEGER PRIMARY KEY AUTOINCREMENT,"
                "  document_id INTEGER NOT NULL,"
                "  channel TEXT NOT NULL CHECK(channel IN ('email','dashboard')),"
                "  recipient_email TEXT,"
                "  recipient_admin_id INTEGER,"
                "  status TEXT NOT NULL DEFAULT 'queued' "
                "    CHECK(status IN ('queued','sent','failed')),"
                "  message TEXT,"
                "  error_message TEXT,"
                "  sent_at TEXT,"
                "  created_by INTEGER,"
                "  created_at TEXT DEFAULT (datetime('now')),"
                "  FOREIGN KEY (document_id) REFERENCES documents(document_id),"
                "  FOREIGN KEY (recipient_admin_id) REFERENCES admins(admin_id),"
                "  FOREIGN KEY (created_by) REFERENCES admins(admin_id)"
                ")"
            )
            db.execute(
                "CREATE INDEX IF NOT EXISTS idx_access_logs_member_time ON access_logs(member_id, access_time)"
            )
            db.execute(
                "CREATE INDEX IF NOT EXISTS idx_contributions_member_time ON contributions(member_id, contributed_at)"
            )
            db.execute(
                "CREATE INDEX IF NOT EXISTS idx_transactions_time ON transactions(recorded_at)"
            )
            db.execute(
                "CREATE INDEX IF NOT EXISTS idx_transactions_group_member "
                "ON transactions(transaction_group, member_id)"
            )
            db.execute(
                "CREATE INDEX IF NOT EXISTS idx_documents_status_uploaded ON documents(status, uploaded_at)"
            )
            db.execute(
                "CREATE INDEX IF NOT EXISTS idx_work_permit_processing_member "
                "ON work_permit_processing(member_id, updated_at)"
            )
            db.execute(
                "CREATE INDEX IF NOT EXISTS idx_approvals_action_time ON approvals(action_time)"
            )
            db.execute(
                "CREATE INDEX IF NOT EXISTS idx_audit_action_time ON audit_trail(action_time)"
            )
            db.execute(
                "CREATE INDEX IF NOT EXISTS idx_admin_rfid_cards_admin ON admin_rfid_cards(admin_id)"
            )
            db.execute(
                "CREATE INDEX IF NOT EXISTS idx_rfid_enrollment_sessions_status_requested "
                "ON rfid_enrollment_sessions(status, requested_at)"
            )
            db.execute(
                "CREATE INDEX IF NOT EXISTS idx_meeting_sessions_status ON meeting_sessions(status)"
            )
            db.execute(
                "CREATE INDEX IF NOT EXISTS idx_meeting_attendance_session_scanned ON meeting_attendance(session_id, scanned_at)"
            )
            db.execute(
                "CREATE INDEX IF NOT EXISTS idx_contributions_member_billing_month "
                "ON contributions(member_id, billing_month)"
            )
            db.execute(
                "CREATE INDEX IF NOT EXISTS idx_payment_plans_member_status "
                "ON payment_plans(member_id, status)"
            )
            db.execute(
                "CREATE INDEX IF NOT EXISTS idx_plan_installments_plan_status "
                "ON payment_plan_installments(plan_id, status)"
            )
            db.execute(
                "CREATE INDEX IF NOT EXISTS idx_rentable_items_active ON rentable_items(is_active)"
            )
            db.execute(
                "CREATE INDEX IF NOT EXISTS idx_rental_orders_status_created "
                "ON rental_orders(status, created_at)"
            )
            db.execute(
                "CREATE INDEX IF NOT EXISTS idx_rental_payments_order_paid "
                "ON rental_payments(order_id, paid_at)"
            )
            db.execute(
                "CREATE INDEX IF NOT EXISTS idx_dashboard_messages_recipient_read "
                "ON dashboard_messages(recipient_admin_id, is_read)"
            )
            db.execute(
                "CREATE INDEX IF NOT EXISTS idx_permit_deliveries_document_created "
                "ON permit_deliveries(document_id, created_at)"
            )
            db.execute(
                "CREATE INDEX IF NOT EXISTS idx_monthly_due_schedule_effective_date "
                "ON monthly_due_schedule(effective_date)"
            )
            db.execute(
                "CREATE INDEX IF NOT EXISTS idx_cash_turnovers_date_range "
                "ON cash_turnovers(date_from, date_to)"
            )

        legacy_due_rows = db.execute(
            "SELECT setting_key, setting_value "
            "FROM app_settings "
            "WHERE setting_key LIKE ? "
            "ORDER BY setting_key ASC",
            ("monthly_due_year:%",),
        ).fetchall()
        existing_due_schedule_count = db.execute(
            "SELECT COUNT(*) AS count FROM monthly_due_schedule"
        ).fetchone()["count"]
        if existing_due_schedule_count == 0:
            for row in legacy_due_rows:
                setting_key = str(row["setting_key"] or "").strip()
                if not setting_key.startswith("monthly_due_year:"):
                    continue
                try:
                    target_year = int(setting_key.removeprefix("monthly_due_year:"))
                except (TypeError, ValueError):
                    continue
                if target_year < 2000 or target_year > 2100:
                    continue
                try:
                    monthly_due = float(row["setting_value"])
                except (TypeError, ValueError):
                    continue
                if monthly_due < 0:
                    continue
                if engine == "mysql":
                    db.execute(
                        "INSERT INTO monthly_due_schedule "
                        "(effective_date, monthly_due, notes, created_at) "
                        "VALUES (?, ?, ?, CURRENT_TIMESTAMP)",
                        (
                            f"{target_year:04d}-01-01",
                            float(monthly_due),
                            "Migrated from yearly monthly due settings.",
                        ),
                    )
                else:
                    db.execute(
                        "INSERT INTO monthly_due_schedule "
                        "(effective_date, monthly_due, notes, created_at) "
                        "VALUES (?, ?, ?, datetime('now'))",
                        (
                            f"{target_year:04d}-01-01",
                            float(monthly_due),
                            "Migrated from yearly monthly due settings.",
                        ),
                    )

        settings_defaults = {
            "hoa_name": os.getenv("HOA_NAME", "Sunset Gardens Community"),
            "fiscal_year_start": os.getenv("HOA_FISCAL_YEAR_START", "February"),
            "fiscal_year_end": os.getenv("HOA_FISCAL_YEAR_END", "January"),
            "email_notifications": os.getenv("HOA_EMAIL_NOTIFICATIONS", "1"),
            "security_alerts": os.getenv("HOA_SECURITY_ALERTS", "1"),
            "document_reminders": os.getenv("HOA_DOCUMENT_REMINDERS", "1"),
            "auto_backup_enabled": os.getenv("HOA_AUTO_BACKUP_ENABLED", "0"),
            "auto_backup_time": os.getenv("HOA_AUTO_BACKUP_TIME", "02:00"),
            "retention_backups": os.getenv("HOA_BACKUP_RETENTION", "14"),
            "active_readers": os.getenv("HOA_ACTIVE_READERS", "8"),
            "total_readers": os.getenv("HOA_TOTAL_READERS", "8"),
            "dues_window_start_day": os.getenv("HOA_DUES_WINDOW_START_DAY", "1"),
            "dues_window_end_day": os.getenv("HOA_DUES_WINDOW_END_DAY", "10"),
            "dues_allow_advance": os.getenv("HOA_DUES_ALLOW_ADVANCE", "1"),
            "dues_advance_max_months": os.getenv("HOA_DUES_ADVANCE_MAX_MONTHS", "6"),
        }
        db.executemany(
            "INSERT OR IGNORE INTO app_settings (setting_key, setting_value) VALUES (?, ?)",
            list(settings_defaults.items()),
        )
        existing_rental_items = db.execute(
            "SELECT item_id, item_name FROM rentable_items"
        ).fetchall()
        rental_name_map = {
            str(row["item_name"] or "").strip().lower(): int(row["item_id"])
            for row in existing_rental_items
        }
        for item in DEFAULT_RENTAL_ITEMS:
            canonical_name = str(item["item_name"]).strip()
            lookup_names = [canonical_name.lower(), *item.get("aliases", ())]
            existing_item_id = next(
                (rental_name_map[name] for name in lookup_names if name in rental_name_map),
                None,
            )
            if existing_item_id:
                db.execute(
                    "UPDATE rentable_items "
                    "SET item_name = ?, category = ?, unit_price = ?, is_active = 1 "
                    "WHERE item_id = ?",
                    (
                        canonical_name,
                        item["category"],
                        float(item["unit_price"]),
                        existing_item_id,
                    ),
                )
            else:
                db.execute(
                    "INSERT INTO rentable_items (item_name, category, unit_price, is_active, created_by) "
                    "VALUES (?, ?, ?, 1, ?)",
                    (
                        canonical_name,
                        item["category"],
                        float(item["unit_price"]),
                        None,
                    ),
                )
        db.execute(
            "INSERT OR IGNORE INTO schema_migrations (version, name) VALUES (?, ?)",
            (1, "runtime_schema_bootstrap"),
        )
        db.execute(
            "INSERT OR IGNORE INTO schema_migrations (version, name) VALUES (?, ?)",
            (2, "permit_processing_finance_extensions"),
        )
        db.commit()


ensure_runtime_schema()


def maybe_run_startup_backup():
    with app.app_context():
        if not settings_bool("auto_backup_enabled", False):
            return
        today_prefix = utc_now().strftime("%Y%m%d")
        existing_today = any(
            item.name.startswith(f"hoa_backup_{today_prefix}")
            for item in backup_directory().glob(backup_glob_pattern())
            if item.is_file()
        )
        if not existing_today:
            create_db_backup("auto")


def error_response(message, status_code=400):
    return jsonify({"message": message}), status_code


@app.errorhandler(413)
def payload_too_large(_error):
    return error_response(
        f"Uploaded file is too large. Limit is {app.config['HOA_DOCUMENT_MAX_MB']} MB.",
        413,
    )


def roles_required(*allowed_roles):
    allowed = {str(role).strip().lower() for role in allowed_roles}

    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            admin_id = current_admin_id()
            if not admin_id:
                return error_response("Invalid token identity.", 401)
            auth_state = load_admin_auth_state(admin_id)
            if not auth_state:
                return error_response("Admin not found.", 401)
            if not bool(auth_state.get("is_active")):
                return error_response("Account is deactivated.", 403)
            role = str(auth_state.get("role") or "").strip().lower()
            if role not in allowed:
                return error_response("Forbidden: insufficient role permissions.", 403)
            return func(*args, **kwargs)

        return wrapper

    return decorator


def current_admin_id():
    return parse_int(get_jwt_identity(), default=None, minimum=1)


def load_admin_auth_state(admin_id, db=None):
    target_admin_id = parse_int(admin_id, default=None, minimum=1)
    if not target_admin_id:
        return None
    connection = db or get_db()
    row = connection.execute(
        "SELECT admin_id, role, COALESCE(is_active, 1) AS is_active, "
        "COALESCE(token_version, 0) AS token_version, token_invalid_before "
        "FROM admins WHERE admin_id = ?",
        (target_admin_id,),
    ).fetchone()
    if not row:
        return None
    return dict(row)


def utc_now():
    return datetime.now(UTC).replace(tzinfo=None)


def utc_from_timestamp(value):
    return datetime.fromtimestamp(float(value), UTC).replace(tzinfo=None)


def hoa_timezone():
    tz_name = str(app.config.get("HOA_TIMEZONE") or "Asia/Singapore").strip() or "Asia/Singapore"
    try:
        return ZoneInfo(tz_name)
    except ZoneInfoNotFoundError:  # pragma: no cover
        return UTC


def local_now():
    return datetime.now(UTC).astimezone(hoa_timezone())


def format_sql_datetime(value):
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d %H:%M:%S")
    parsed = parse_sql_datetime(value)
    if parsed:
        return parsed.strftime("%Y-%m-%d %H:%M:%S")
    return str(value or "").strip()


def utc_sql_to_local(value):
    parsed = parse_sql_datetime(value)
    if not parsed:
        return None
    return parsed.replace(tzinfo=UTC).astimezone(hoa_timezone())


def local_day_range_utc(target_date=None):
    target = target_date or local_now().date()
    tz = hoa_timezone()
    start_local = datetime(target.year, target.month, target.day, tzinfo=tz)
    end_local = start_local + timedelta(days=1)
    return (
        start_local.astimezone(UTC).replace(tzinfo=None),
        end_local.astimezone(UTC).replace(tzinfo=None),
    )


def classify_access_event(access_time, member_status=None):
    local_dt = utc_sql_to_local(access_time)
    normalized_status = str(member_status or "active").strip().lower()
    off_hours = bool(local_dt and (local_dt.hour < 5 or local_dt.hour > 22))
    inactive_member = normalized_status == "inactive"
    return {
        "local_datetime": local_dt,
        "local_day_key": local_dt.strftime("%Y-%m-%d") if local_dt else None,
        "off_hours": off_hours,
        "inactive_member": inactive_member,
        "is_incident": inactive_member or off_hours,
    }


def fetch_access_log_rows(db, start_utc=None, end_utc=None, *, limit=None):
    conditions = []
    params = []
    if start_utc is not None:
        conditions.append("l.access_time >= ?")
        params.append(format_sql_datetime(start_utc))
    if end_utc is not None:
        conditions.append("l.access_time < ?")
        params.append(format_sql_datetime(end_utc))
    where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""
    query = (
        "SELECT "
        "  l.log_id, l.member_id, l.rfid_uid, l.access_type, l.access_time, "
        "  m.full_name, m.house_number, COALESCE(m.status, 'active') AS member_status "
        "FROM access_logs l "
        "LEFT JOIN members m ON m.member_id = l.member_id "
        f"{where_clause} "
        "ORDER BY datetime(l.access_time) DESC, l.log_id DESC"
    )
    if limit is not None:
        query += " LIMIT ?"
        params.append(limit)
    return db.execute(query, tuple(params)).fetchall()


def build_security_day_buckets(db, days):
    days = max(int(days or 1), 1)
    today = local_now().date()
    first_day = today - timedelta(days=days - 1)
    start_utc, _ = local_day_range_utc(first_day)
    _, end_utc = local_day_range_utc(today)
    rows = fetch_access_log_rows(db, start_utc=start_utc, end_utc=end_utc)
    buckets = {}
    for offset in range(days):
        day = first_day + timedelta(days=offset)
        buckets[day.strftime("%Y-%m-%d")] = {
            "total_events": 0,
            "inactive_member_events": 0,
            "off_hour_events": 0,
            "entry": 0,
            "exit": 0,
            "incidents": 0,
        }
    for row in rows:
        flags = classify_access_event(row["access_time"], row.get("member_status"))
        day_key = flags["local_day_key"]
        if day_key not in buckets:
            continue
        bucket = buckets[day_key]
        bucket["total_events"] += 1
        if str(row.get("access_type") or "").strip().lower() == "entry":
            bucket["entry"] += 1
        elif str(row.get("access_type") or "").strip().lower() == "exit":
            bucket["exit"] += 1
        if flags["inactive_member"]:
            bucket["inactive_member_events"] += 1
        if flags["off_hours"]:
            bucket["off_hour_events"] += 1
        if flags["is_incident"]:
            bucket["incidents"] += 1
    return buckets


def invalidate_admin_tokens(admin_id, *, db=None, at_time=None):
    target_admin_id = parse_int(admin_id, default=None, minimum=1)
    if not target_admin_id:
        return
    connection = db or get_db()
    invalid_before = (at_time or utc_now()).strftime("%Y-%m-%d %H:%M:%S")
    connection.execute(
        "UPDATE admins "
        "SET token_invalid_before = ?, token_version = COALESCE(token_version, 0) + 1 "
        "WHERE admin_id = ?",
        (invalid_before, target_admin_id),
    )


def parse_json(required_fields=None):
    data = request.get_json(silent=True)
    if data is None:
        return None, error_response("Request body must be valid JSON.", 400)

    missing_fields = []
    for field in required_fields or []:
        value = data.get(field)
        if value is None:
            missing_fields.append(field)
        elif isinstance(value, str) and not value.strip():
            missing_fields.append(field)

    if missing_fields:
        return None, error_response(
            f"Missing required fields: {', '.join(missing_fields)}", 400
        )
    return data, None


def normalize_hash(password_hash):
    if isinstance(password_hash, str):
        return password_hash.encode("utf-8")
    return password_hash


def serialize_admin_payload(
    *,
    admin_id,
    full_name,
    username,
    role,
    is_active,
    login_method=None,
):
    payload = {
        "admin_id": admin_id,
        "full_name": full_name,
        "username": username,
        "role": role,
        "is_active": bool(is_active),
    }
    if login_method:
        payload["login_method"] = login_method
    return payload


def build_admin_tokens(admin_id, role, token_version):
    claims = {
        "role": role,
        "token_version": int(token_version or 0),
    }
    access_token = create_access_token(
        identity=str(admin_id),
        additional_claims=claims,
    )
    refresh_token = create_refresh_token(
        identity=str(admin_id),
        additional_claims=claims,
    )
    return access_token, refresh_token


def make_auth_response(*, admin_payload, access_token, refresh_token=None, message=None):
    body = {"admin": admin_payload}
    if message:
        body["message"] = message
    response = make_response(jsonify(body))
    set_access_cookies(response, access_token)
    if refresh_token:
        set_refresh_cookies(response, refresh_token)
    return response


def make_refresh_response(access_token):
    response = make_response(jsonify({"message": "Session refreshed."}))
    set_access_cookies(response, access_token)
    return response


def make_logout_response(message="Session logged out."):
    response = make_response(jsonify({"message": message}))
    unset_jwt_cookies(response)
    return response


def parse_amount(value):
    try:
        amount = float(value)
    except (TypeError, ValueError):
        return None
    if amount <= 0:
        return None
    return amount


def parse_int(value, default=None, minimum=None, maximum=None):
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        return default

    if minimum is not None and parsed < minimum:
        return default
    if maximum is not None and parsed > maximum:
        return default
    return parsed


def parse_bool(value, default=False):
    if isinstance(value, bool):
        return value
    if value is None:
        return default
    if isinstance(value, (int, float)):
        return value != 0
    if isinstance(value, str):
        normalized = value.strip().lower()
        if normalized in {"1", "true", "yes", "y", "on"}:
            return True
        if normalized in {"0", "false", "no", "n", "off"}:
            return False
    return default


def document_allowed_extensions():
    raw = str(app.config.get("HOA_DOCUMENT_ALLOWED_EXTENSIONS", ""))
    return {item.strip().lower() for item in raw.split(",") if item.strip()}


def normalize_document_category(value):
    raw = str(value or "").strip().lower()
    if not raw:
        return "general"
    compact = re.sub(r"[^a-z0-9]+", "_", raw).strip("_")
    return DOCUMENT_TYPE_ALIASES.get(raw, DOCUMENT_TYPE_ALIASES.get(compact, compact or "general"))


def document_type_label(value):
    normalized = normalize_document_category(value)
    if normalized in DOCUMENT_TYPE_LABELS:
        return DOCUMENT_TYPE_LABELS[normalized]
    return normalized.replace("_", " ").title() or "General"


def document_group_for_type(value):
    normalized = normalize_document_category(value)
    for group_name, allowed_types in DOCUMENT_FILTER_GROUPS.items():
        if normalized in allowed_types:
            return group_name
    if normalized in {"financial", "legal", "meeting", "general"}:
        return normalized
    return "general"


def document_requires_member(value):
    return normalize_document_category(value) in MEMBER_BOUND_DOCUMENT_TYPES


def document_rule_note(value):
    return DOCUMENT_RULE_NOTES.get(normalize_document_category(value))


def document_filter_types(category):
    return DOCUMENT_FILTER_GROUPS.get(str(category or "").strip().lower(), set())


def fixed_rental_item_rate(item_name):
    normalized = str(item_name or "").strip().lower()
    if normalized in {"rent tables", "tables"}:
        return FIXED_RENTAL_ITEM_RATES["tables"]
    if normalized in {"rent chairs", "chairs"}:
        return FIXED_RENTAL_ITEM_RATES["chairs"]
    return None


def normalize_transaction_group(value):
    raw = str(value or "").strip().lower()
    if not raw:
        return "general"
    compact = re.sub(r"[^a-z0-9]+", "_", raw).strip("_")
    compact = TRANSACTION_GROUP_ALIASES.get(compact, compact)
    if compact in VALID_TRANSACTION_GROUPS:
        return compact
    return "general"


def transaction_group_label(value):
    normalized = normalize_transaction_group(value)
    return TRANSACTION_GROUP_LABELS.get(
        normalized, normalized.replace("_", " ").title() or "General Entry"
    )


def sql_in_clause(column_name, values, *, negate=False):
    normalized_values = [str(value).strip() for value in values if str(value).strip()]
    if not normalized_values:
        return "", []
    operator = "NOT IN" if negate else "IN"
    placeholders = ", ".join("?" for _ in normalized_values)
    return f" AND COALESCE({column_name}, 'general') {operator} ({placeholders})", normalized_values


def transaction_amount_total(db, *, tx_type=None, include_groups=None, exclude_groups=None):
    query = "SELECT COALESCE(SUM(amount), 0) AS total FROM transactions WHERE 1 = 1"
    params = []
    if tx_type:
        query += " AND type = ?"
        params.append(str(tx_type).strip().lower())
    include_sql, include_params = sql_in_clause(
        "transaction_group",
        include_groups or (),
        negate=False,
    )
    exclude_sql, exclude_params = sql_in_clause(
        "transaction_group",
        exclude_groups or (),
        negate=True,
    )
    row = db.execute(
        query + include_sql + exclude_sql,
        (*params, *include_params, *exclude_params),
    ).fetchone()
    if not row:
        return 0.0
    return float(row["total"] or 0)


def normalize_rental_term(value):
    raw = str(value or "").strip().lower()
    compact = re.sub(r"[^a-z0-9]+", "_", raw).strip("_")
    if compact in RENTAL_TERM_LABELS:
        return compact
    return None


def rental_term_label(value):
    normalized = normalize_rental_term(value)
    return RENTAL_TERM_LABELS.get(normalized)


def default_rental_term_for_item(item_name=None, category=None):
    normalized_category = normalize_document_category(category)
    normalized_name = str(item_name or "").strip().lower()
    if normalized_category == "parking" or "parking" in normalized_name:
        return "daily"
    if normalized_category in {"clubhouse", "basketball_court", "basketball"}:
        return "event"
    return "per_unit"


def rental_rule_guidance(document_type):
    return RENTAL_RULE_GUIDANCE.get(normalize_document_category(document_type), {})


def rental_proceeds_type_for_item(item_name=None, category=None):
    normalized_category = normalize_document_category(category)
    normalized_name = str(item_name or "").strip().lower()
    compact_name = re.sub(r"[^a-z0-9]+", " ", normalized_name).strip()
    if normalized_category == "parking" or "parking" in compact_name:
        return "parking"
    if normalized_category == "clubhouse" or "clubhouse" in compact_name:
        return "clubhouse"
    if normalized_category in {"basketball_court", "basketball"} or "basketball" in compact_name:
        return "basketball_court"
    if compact_name in {"tables", "rent tables"} or "table" in compact_name:
        return "tables"
    if compact_name in {"chairs", "rent chairs"} or "chair" in compact_name:
        return "chairs"
    return "other"


def rental_proceeds_type_label(value):
    normalized = str(value or "").strip().lower()
    return RENTAL_PROCEEDS_TYPE_LABELS.get(
        normalized, normalized.replace("_", " ").title() or "Other Rentals"
    )


def rental_duration_hours(start_at, end_at):
    if not start_at or not end_at:
        return None
    return max((end_at - start_at).total_seconds() / 3600.0, 0.0)


def resolve_hoa_template_record(template_key):
    normalized_key = normalize_document_category(template_key)
    for record in DOCUMENT_TEMPLATE_LIBRARY:
        if record["key"] == normalized_key:
            path = (DEFAULT_HOA_FILES_DIR / record["file_name"]).resolve()
            try:
                path.relative_to(DEFAULT_HOA_FILES_DIR.resolve())
            except ValueError:
                return None
            return {
                **record,
                "available": path.exists() and path.is_file(),
                "download_path": f"/documents/templates/{record['key']}/download",
                "path": path,
            }
    return None


def document_template_payloads():
    payload = []
    for record in DOCUMENT_TEMPLATE_LIBRARY:
        resolved = resolve_hoa_template_record(record["key"])
        if not resolved:
            continue
        payload.append(
            {
                "key": resolved["key"],
                "label": resolved["label"],
                "document_type": resolved["document_type"],
                "document_type_label": document_type_label(resolved["document_type"]),
                "group": resolved["group"],
                "file_name": resolved["file_name"],
                "rule_note": resolved["rule_note"],
                "available": bool(resolved["available"]),
                "download_path": resolved["download_path"],
            }
        )
    return payload


def guess_mimetype(value, default=None):
    guessed, _ = mimetypes.guess_type(str(value or "").strip())
    return guessed or default


def resolve_form_builder_template(template_key):
    normalized_key = normalize_document_category(template_key)
    for record in FORM_BUILDER_TEMPLATES:
        if record["key"] != normalized_key:
            continue
        source_template = resolve_hoa_template_record(record["key"])
        app_native = record["key"] in {"annex_a_guest_list", "tables_chairs_rental"}
        return {
            **record,
            "source_template": source_template,
            "app_native": app_native,
        }
    return None


def form_builder_template_payloads():
    payload = []
    for record in FORM_BUILDER_TEMPLATES:
        resolved = resolve_form_builder_template(record["key"])
        source_template = resolved.get("source_template") if resolved else None
        app_native = bool(resolved.get("app_native")) if resolved else False
        payload.append(
            {
                "key": record["key"],
                "label": record["label"],
                "description": record["description"],
                "document_type": record["document_type"],
                "document_type_label": document_type_label(record["document_type"]),
                "group": record["group"],
                "member_required": bool(record.get("member_required")),
                "default_signature_role": record.get("default_signature_role") or "Applicant",
                "rule_note": record.get("rule_note"),
                "export_enabled": bool(PYMUPDF_AVAILABLE),
                "source_template": {
                    "available": bool(source_template and source_template.get("available")),
                    "file_name": source_template.get("file_name") if source_template else None,
                    "download_path": source_template.get("download_path") if source_template else None,
                    "app_native": app_native,
                },
                "fields": [
                    {
                        "name": field["name"],
                        "label": field["label"],
                        "type": field.get("type", "text"),
                        "required": bool(field.get("required")),
                        "placeholder": field.get("placeholder"),
                        "rows": field.get("rows"),
                        "prefill": field.get("prefill"),
                        "minimum": field.get("minimum"),
                        "options": [
                            {
                                "value": option.get("value"),
                                "label": option.get("label"),
                            }
                            for option in field.get("options", ())
                        ],
                    }
                    for field in record.get("fields", ())
                ],
            }
        )
    return payload


def load_member_form_profile(db, member_id):
    target_member_id = parse_int(member_id, default=None, minimum=1)
    if not target_member_id:
        return None
    row = db.execute(
        "SELECT member_id, full_name, house_number, street_address, block_number, lot_number, "
        "unit_type, registered_parking_slot, contact_number, email, status "
        "FROM members WHERE member_id = ?",
        (target_member_id,),
    ).fetchone()
    if not row:
        return None
    profile = serialize_member_record(row)
    standing_row = next(
        (
            item
            for item in build_member_financial_snapshot(db, include_inactive=True)["members"]
            if int(item["member_id"]) == target_member_id
        ),
        None,
    )
    standing = normalize_standing_status((standing_row or {}).get("standing"))
    profile["standing"] = standing
    profile["updated_association_dues"] = standing == "good_standing"
    return profile


def normalize_form_builder_text(value, *, multiline=False):
    raw = str(value or "")
    if multiline:
        normalized = raw.replace("\r\n", "\n").replace("\r", "\n").strip()
        return normalized or None
    normalized = " ".join(raw.split())
    return normalized or None

def derive_form_builder_prefill_value(member_record, prefill_key):
    if not member_record:
        return None
    normalized_key = str(prefill_key or "").strip().lower()
    full_name = normalize_form_builder_text(member_record.get("full_name")) or ""
    name_parts = [part for part in full_name.split(" ") if part]
    street_address, block_value, lot_value = resolve_member_address_parts(member_record)

    if normalized_key == "first_name":
        return name_parts[0] if name_parts else None
    if normalized_key == "last_name":
        if len(name_parts) >= 2:
            return " ".join(name_parts[1:])
        return name_parts[0] if name_parts else None
    if normalized_key == "street_address":
        return street_address
    if normalized_key == "block_number":
        return block_value
    if normalized_key == "lot_number":
        return lot_value
    return member_record.get(prefill_key)


def normalize_form_builder_option_value(value):
    return normalize_document_category(str(value or "").strip()) if value not in (None, "") else ""


def allowed_field_option_values(field):
    return {
        normalize_form_builder_text(option.get("value")) or ""
        for option in field.get("options", ())
        if normalize_form_builder_text(option.get("value"))
    }


def parse_form_builder_field_value(field, raw_value):
    field_type = str(field.get("type") or "text").strip().lower()
    if raw_value in (None, ""):
        return None, None

    if field_type == "textarea":
        return normalize_form_builder_text(raw_value, multiline=True), None
    if field_type == "manifest_rows":
        max_rows = parse_int(field.get("max_rows"), default=10, minimum=1) or 10
        manifest_rows = parse_gate_pass_manifest_rows(raw_value, max_rows=max_rows)
        return serialize_gate_pass_manifest_rows(manifest_rows), None
    if field_type in {"text", "tel", "email", "date", "time"}:
        return normalize_form_builder_text(raw_value), None
    if field_type == "select":
        normalized = normalize_form_builder_text(raw_value)
        allowed_values = allowed_field_option_values(field)
        if allowed_values and normalized not in allowed_values:
            return None, f"{field['label']} has an invalid selection."
        return normalized, None
    if field_type == "checkbox_group":
        if not isinstance(raw_value, (list, tuple, set)):
            return None, f"{field['label']} must be a list of selections."
        cleaned = []
        allowed_values = allowed_field_option_values(field)
        for item in raw_value:
            normalized = normalize_form_builder_text(item)
            if not normalized:
                continue
            if allowed_values and normalized not in allowed_values:
                return None, f"{field['label']} contains an invalid selection."
            cleaned.append(normalized)
        return cleaned, None
    if field_type == "integer":
        parsed = parse_int(raw_value, default=None, minimum=field.get("minimum"))
        if parsed is None:
            return None, f"{field['label']} must be a whole number."
        return parsed, None
    if field_type in {"number", "currency"}:
        parsed = parse_float(raw_value, default=None, minimum=field.get("minimum"))
        if parsed is None:
            return None, f"{field['label']} must be a valid number."
        return parsed, None
    return normalize_form_builder_text(raw_value, multiline=field_type == "textarea"), None


def validate_form_builder_values(template_record, values, member_record=None):
    if not isinstance(values, dict):
        return None, "values must be a JSON object."

    cleaned = {}
    for field in template_record.get("fields", ()):
        raw_value = values.get(field["name"])
        if raw_value in (None, "", []) and member_record and field.get("prefill"):
            raw_value = derive_form_builder_prefill_value(member_record, field.get("prefill"))
        parsed_value, error_message = parse_form_builder_field_value(field, raw_value)
        if error_message:
            return None, error_message
        if field.get("required") and parsed_value in (None, "", []):
            return None, f"{field['label']} is required."
        cleaned[field["name"]] = parsed_value

    template_key = normalize_document_category(template_record.get("key"))
    if template_key == "work_permit":
        start_date = parse_form_builder_date_value(cleaned.get("start_date"))
        completion_date = parse_form_builder_date_value(cleaned.get("completion_date"))
        if start_date and completion_date and completion_date < start_date:
            return None, "Completion Date must be on or after Start Date."
        workers = split_form_builder_lines(cleaned.get("workers_list"), max_items=5)
        worker_signatures = split_form_builder_lines(cleaned.get("worker_signatures"), max_items=10)
        if worker_signatures and not workers:
            return None, "Workers List is required when worker signature notes are provided."

    if template_key == "gate_pass":
        time_in = parse_flexible_time_value(cleaned.get("time_in"))
        time_out = parse_flexible_time_value(cleaned.get("time_out"))
        if time_in and time_out and minutes_since_midnight(time_out) < minutes_since_midnight(time_in):
            return None, "OUT Time must be later than or equal to IN Time."

    if template_key == "consbond_form":
        cleaned["association_dues_updated"] = member_is_updated_in_association_dues(member_record)

    if template_key == "construction_bond_release":
        has_violation = str(cleaned.get("has_violation") or "").strip().lower() or None
        if has_violation not in {None, "yes", "no"}:
            return None, "Any Violation? must be Yes or No."
        cleaned["has_violation"] = has_violation
        if has_violation == "yes" and not normalize_form_builder_text(cleaned.get("violation_description"), multiline=True):
            return None, "Violation Description is required when a violation is reported."
        bond_amount = float(cleaned.get("construction_bond_amount") or 0)
        penalty_amount = float(cleaned.get("penalty_amount") or 0)
        other_deductions = float(cleaned.get("other_deductions") or 0)
        if cleaned.get("total_amount") in (None, "") and bond_amount > 0:
            cleaned["total_amount"] = round(max(bond_amount - penalty_amount - other_deductions, 0.0), 2)
        evaluation_result = str(cleaned.get("evaluation_result") or "").strip().lower() or None
        if evaluation_result not in {None, "pending", "approved", "rejected"}:
            return None, "Evaluation Result must be Pending Evaluation, Approved for Release, or Rejected / Hold."
        cleaned["evaluation_result"] = evaluation_result
        if evaluation_result == "rejected" and not normalize_form_builder_text(cleaned.get("remarks"), multiline=True):
            return None, "Remarks are required when the release request is rejected or placed on hold."
        if cleaned.get("amount_to_return") in (None, "") and cleaned.get("total_amount") not in (None, ""):
            cleaned["amount_to_return"] = round(float(cleaned.get("total_amount") or 0), 2)

    if template_key in {"parking_rental", "clubhouse_rental", "basketball_court_rental"}:
        reservation_date = parse_form_builder_date_value(cleaned.get("reservation_date"))
        use_date = parse_form_builder_date_value(cleaned.get("date_of_use"))
        if reservation_date and use_date and (use_date - reservation_date).days < 1:
            return None, "Reservation Date must be at least 1 day before Date of Use."

    if template_key == "annex_a_guest_list":
        related_form_type = normalize_document_category(cleaned.get("related_form_type"))
        if related_form_type not in {"clubhouse_rental", "basketball_court_rental"}:
            return None, "Related Rental Form must be either Clubhouse Rental or Basketball Court Rental."
        cleaned["related_form_type"] = related_form_type
        guest_lines = split_form_builder_lines(cleaned.get("guest_list_names"), max_items=100)
        if not guest_lines:
            return None, "Guest List must include at least one guest entry."

    if template_key == "clubhouse_rental":
        guest_count = parse_int(cleaned.get("guest_count"), default=0, minimum=0)
        non_resident_guest_count = parse_int(
            cleaned.get("non_resident_guest_count"), default=0, minimum=0
        )
        if guest_count is not None and guest_count > 50:
            return None, "Estimated No. of Guest cannot exceed 50 for the clubhouse."
        if non_resident_guest_count is not None and non_resident_guest_count > 20:
            return None, "Non-Resident Guests cannot exceed 20 for the clubhouse."
        if (
            guest_count is not None
            and non_resident_guest_count is not None
            and non_resident_guest_count > guest_count
        ):
            return None, "Non-Resident Guests cannot exceed the total guest count."
        if non_resident_guest_count and str(cleaned.get("guest_list_attached") or "").strip().lower() != "yes":
            return None, "Guest List Attached? must be Yes when non-resident guests are included."
        guest_lines = split_form_builder_lines(cleaned.get("guest_list_names"), max_items=100)
        if non_resident_guest_count and not guest_lines:
            return None, "Guest List is required when non-resident guests are included."
        start_time, end_time = parse_form_builder_time_range(cleaned.get("use_time"))
        if not start_time or not end_time:
            return None, "Time must use a definite range like 2:00 PM - 7:00 PM."
        if minutes_since_midnight(end_time) <= minutes_since_midnight(start_time):
            return None, "Clubhouse end time must be later than the start time."
        if minutes_since_midnight(end_time) > (22 * 60):
            return None, "Clubhouse activities must end on or before 10:00 PM."

    if template_key == "basketball_court_rental":
        guest_count = parse_int(cleaned.get("guest_count"), default=0, minimum=0)
        non_resident_guest_count = parse_int(
            cleaned.get("non_resident_guest_count"), default=0, minimum=0
        )
        if (
            guest_count is not None
            and non_resident_guest_count is not None
            and non_resident_guest_count > guest_count
        ):
            return None, "Non-Resident Guests cannot exceed the total guest count."
        if non_resident_guest_count and str(cleaned.get("guest_list_attached") or "").strip().lower() != "yes":
            return None, "Guest List Attached? must be Yes when non-resident guests are included."
        guest_lines = split_form_builder_lines(cleaned.get("guest_list_names"), max_items=100)
        if non_resident_guest_count and not guest_lines:
            return None, "Guest List is required when non-resident guests are included."
        start_time, end_time = parse_form_builder_time_range(cleaned.get("use_time"))
        if not start_time or not end_time:
            return None, "Time must use a definite range like 6:00 AM - 9:00 AM."
        start_minutes = minutes_since_midnight(start_time)
        end_minutes = minutes_since_midnight(end_time)
        if end_minutes <= start_minutes:
            return None, "Basketball court end time must be later than the start time."
        if start_minutes < (6 * 60) or end_minutes > (20 * 60):
            return None, "Basketball court use must stay within 6:00 AM to 8:00 PM."
        max_hours = 5 if member_is_updated_in_association_dues(member_record) else 3
        duration_hours = (end_minutes - start_minutes) / 60.0
        if duration_hours - max_hours > 0.009:
            return None, (
                f"Basketball court rentals can last up to {max_hours} hour(s) for this member based on association-dues standing."
            )
    if template_key == "parking_rental":
        vehicle_type = str(cleaned.get("vehicle_type") or "").strip().lower() or None
        if vehicle_type not in {"car", "motorcycle"}:
            return None, "Vehicle Type must be Car or Motorcycle."
        cleaned["vehicle_type"] = vehicle_type
        vehicle_count = parse_int(cleaned.get("vehicle_count"), default=None, minimum=1)
        if vehicle_count is None:
            return None, "Vehicle Count must be at least 1."
        cleaned["vehicle_count"] = vehicle_count
    if template_key == "tables_chairs_rental":
        tables_qty = parse_int(cleaned.get("tables_qty"), default=0, minimum=0)
        chairs_qty = parse_int(cleaned.get("chairs_qty"), default=0, minimum=0)
        if (tables_qty or 0) <= 0 and (chairs_qty or 0) <= 0:
            return None, "Tables and Chairs Rental must request at least one table or one chair."
        cleaned["tables_qty"] = tables_qty
        cleaned["chairs_qty"] = chairs_qty
        delivery_time = parse_flexible_time_value(cleaned.get("delivery_time"))
        return_time = parse_flexible_time_value(cleaned.get("return_time"))
        if delivery_time and return_time and minutes_since_midnight(return_time) < minutes_since_midnight(delivery_time):
            return None, "Return Time must be later than or equal to Delivery Time."
    return cleaned, None


def decode_signature_data_url(data_url):
    raw = str(data_url or "").strip()
    if not raw:
        return None, None
    match = re.match(r"^data:image\/[a-zA-Z0-9.+-]+;base64,(.+)$", raw)
    if not match:
        return None, "signature_data_url must be a base64-encoded image."
    try:
        image_bytes = base64.b64decode(match.group(1), validate=True)
    except (ValueError, binascii.Error):
        return None, "signature_data_url could not be decoded."
    if not image_bytes:
        return None, "signature_data_url is empty."
    return image_bytes, None


def build_generated_form_file_name(template_record, member_record=None, custom_name=None):
    base_name = normalize_form_builder_text(custom_name)
    if not base_name:
        member_label = None
        if member_record:
            member_label = normalize_form_builder_text(
                member_record.get("full_name") or f"Member {member_record.get('member_id')}"
            )
        pieces = [template_record["label"]]
        if member_label:
            pieces.append(member_label)
        pieces.append(utc_now().strftime("%Y-%m-%d"))
        base_name = " - ".join(piece for piece in pieces if piece)
    if not base_name.lower().endswith(".pdf"):
        base_name = f"{base_name}.pdf"
    return base_name


def build_form_control_number(template_key):
    prefix = FORM_CONTROL_PREFIXES.get(normalize_document_category(template_key), "HOA")
    return f"{prefix}-{utc_now().strftime('%Y%m%d%H%M')}"


def is_permit_package_template(template_key):
    return normalize_document_category(template_key) in set(WORK_PERMIT_REQUIRED_TYPES)


def normalize_package_reference_no(value):
    return normalize_form_builder_text(value)


def package_reference_from_field_values(template_key, field_values):
    normalized_template = normalize_document_category(template_key)
    values = field_values if isinstance(field_values, dict) else {}
    if normalized_template == "gate_pass":
        return normalize_package_reference_no(values.get("work_permit_number"))
    if normalized_template in {"work_permit", "consbond_form"}:
        return normalize_package_reference_no(values.get("package_reference_no"))
    return None


def next_permit_package_reference(db, issued_at=None):
    issued_at = issued_at or datetime.now()
    year_label = str(int(issued_at.year))
    rows = db.execute(
        "SELECT package_reference_no FROM document_form_data "
        "WHERE package_reference_no IS NOT NULL AND package_reference_no LIKE ?",
        (f"{year_label}%",),
    ).fetchall()
    max_series = 0
    pattern = re.compile(rf"^{re.escape(year_label)}\d{{1,2}}-(\d{{3,}})$")
    for row in rows:
        match = pattern.match(str(row["package_reference_no"] or "").strip())
        if not match:
            continue
        max_series = max(max_series, int(match.group(1)))
    return f"{issued_at.year}{issued_at.month}-{max_series + 1:03d}"


def load_member_permit_package_summaries(db, member_id):
    target_member_id = parse_int(member_id, default=None, minimum=1)
    if not target_member_id:
        return []
    rows = db.execute(
        "SELECT "
        "  d.document_id, d.member_id, d.file_type, d.status, d.uploaded_at, "
        "  df.template_key, df.package_reference_no, df.field_values "
        "FROM documents d "
        "LEFT JOIN document_form_data df ON df.document_id = d.document_id "
        "WHERE d.member_id = ? "
        "ORDER BY datetime(d.uploaded_at) DESC, d.document_id DESC",
        (target_member_id,),
    ).fetchall()
    grouped = {}
    for row in rows:
        document_type = normalize_document_category(row["file_type"])
        if document_type not in WORK_PERMIT_REQUIRED_TYPES:
            continue
        form_values = deserialize_audit_value(row["field_values"])
        if not isinstance(form_values, dict):
            form_values = {}
        package_reference_no = (
            normalize_package_reference_no(row["package_reference_no"])
            or package_reference_from_field_values(row["template_key"], form_values)
        )
        if not package_reference_no:
            continue
        summary = grouped.setdefault(
            package_reference_no,
            {
                "package_reference_no": package_reference_no,
                "document_types": set(),
                "documents": {},
                "latest_uploaded_at": row["uploaded_at"],
            },
        )
        summary["document_types"].add(document_type)
        summary["documents"].setdefault(document_type, dict(row))
        if str(row["uploaded_at"] or "") > str(summary.get("latest_uploaded_at") or ""):
            summary["latest_uploaded_at"] = row["uploaded_at"]
    payload = []
    required_types = set(WORK_PERMIT_REQUIRED_TYPES)
    for summary in grouped.values():
        summary["missing_types"] = sorted(required_types - summary["document_types"])
        latest_work_permit = summary["documents"].get("work_permit") or {}
        latest_work_permit_status = str(
            latest_work_permit.get("status") or ""
        ).strip().lower()
        summary["complete"] = (
            not summary["missing_types"] and latest_work_permit_status == "approved"
        )
        payload.append(summary)
    payload.sort(
        key=lambda item: str(item.get("latest_uploaded_at") or ""),
        reverse=True,
    )
    return payload


def resolve_permit_package_reference(db, template_key, member_id, explicit_reference=None):
    normalized_template = normalize_document_category(template_key)
    explicit = normalize_package_reference_no(explicit_reference)
    if explicit:
        return explicit
    package_summaries = load_member_permit_package_summaries(db, member_id)
    latest_summary = package_summaries[0] if package_summaries else None
    if latest_summary and not latest_summary.get("complete"):
        return latest_summary["package_reference_no"]
    return next_permit_package_reference(db)


def format_form_export_date(value):
    if not value:
        return ""
    try:
        return datetime.strptime(str(value), "%Y-%m-%d").strftime("%m/%d/%Y")
    except ValueError:
        return str(value)


def format_form_export_time(value):
    if not value:
        return ""
    try:
        return datetime.strptime(str(value), "%H:%M").strftime("%I:%M %p").lstrip("0")
    except ValueError:
        return str(value)


def format_form_export_currency(value):
    if value in (None, ""):
        return ""
    try:
        return f"{float(value):,.2f}"
    except (TypeError, ValueError):
        return str(value)


def parse_form_builder_date_value(value):
    raw = normalize_form_builder_text(value)
    if not raw:
        return None
    try:
        return datetime.strptime(raw, "%Y-%m-%d").date()
    except ValueError:
        return None


def parse_flexible_time_value(value):
    raw = normalize_form_builder_text(value)
    if not raw:
        return None
    normalized = raw.upper().replace(".", "")
    normalized = re.sub(r"\s+", " ", normalized).strip()
    for fmt in ("%H:%M", "%I:%M %p", "%I %p", "%I%p", "%I:%M%p"):
        try:
            return datetime.strptime(normalized, fmt).time()
        except ValueError:
            continue
    return None


def parse_form_builder_time_range(value):
    raw = normalize_form_builder_text(value)
    if not raw:
        return None, None
    parts = re.split(r"\s*(?:-|–|—|\bto\b)\s*", raw, maxsplit=1, flags=re.IGNORECASE)
    if len(parts) != 2:
        return None, None
    start_time = parse_flexible_time_value(parts[0])
    end_time = parse_flexible_time_value(parts[1])
    if not start_time or not end_time:
        return None, None
    return start_time, end_time


def minutes_since_midnight(time_value):
    if not time_value:
        return None
    return (int(time_value.hour) * 60) + int(time_value.minute)


def member_is_updated_in_association_dues(member_record):
    if not member_record:
        return False
    if "updated_association_dues" in member_record:
        return bool(parse_bool(member_record.get("updated_association_dues"), default=False))
    return normalize_standing_status(member_record.get("standing")) == "good_standing"


def split_form_builder_lines(value, max_items=None):
    items = []
    for line in str(value or "").replace("\r", "\n").split("\n"):
        normalized = normalize_form_builder_text(line)
        if normalized:
            items.append(normalized)
    if max_items is not None:
        return items[:max_items]
    return items


def serialize_gate_pass_manifest_rows(rows):
    if not rows:
        return None
    lines = []
    for description, quantity, unit in rows:
        description = normalize_form_builder_text(description)
        quantity = normalize_form_builder_text(quantity)
        unit = normalize_form_builder_text(unit)
        if not description:
            continue
        parts = [description]
        if quantity or unit:
            parts.append(quantity or "")
        if unit:
            parts.append(unit)
        lines.append(" | ".join(parts))
    return "\n".join(lines) or None


def parse_gate_pass_manifest_rows(value, max_rows=10):
    rows = []
    if isinstance(value, dict):
        value = [value]
    if isinstance(value, (list, tuple)):
        for item in value:
            if isinstance(item, dict):
                description = normalize_form_builder_text(item.get("description"))
                quantity = normalize_form_builder_text(item.get("quantity"))
                unit = normalize_form_builder_text(item.get("unit"))
            elif isinstance(item, (list, tuple)):
                description = normalize_form_builder_text(item[0] if len(item) > 0 else None)
                quantity = normalize_form_builder_text(item[1] if len(item) > 1 else None)
                unit = normalize_form_builder_text(item[2] if len(item) > 2 else None)
            else:
                description = normalize_form_builder_text(item)
                quantity = ""
                unit = ""
            if not any((description, quantity, unit)):
                continue
            rows.append((description or "", quantity or "", unit or ""))
        return rows[:max_rows]
    for line in split_form_builder_lines(value, max_items=max_rows):
        parts = [normalize_form_builder_text(part) for part in line.split("|")]
        parts = [part for part in parts if part]
        if not parts:
            continue
        description = parts[0]
        quantity = parts[1] if len(parts) > 1 else ""
        unit = parts[2] if len(parts) > 2 else ""
        rows.append((description, quantity, unit))
    return rows[:max_rows]


def work_scope_option_map():
    return {option["value"]: option for option in WORK_SCOPE_OPTIONS}


def selected_work_scope_options(values):
    selected = values.get("work_items") or []
    option_lookup = work_scope_option_map()
    return [option_lookup[item] for item in selected if item in option_lookup]


def selected_option_labels(field_values, field_name, option_source):
    selected = set(field_values.get(field_name) or [])
    return [option["label"] for option in option_source if option["value"] in selected]


def compute_consbond_totals(field_values):
    selected_options = selected_work_scope_options(field_values)
    bond_total = sum(float(option.get("bond_amount") or 0) for option in selected_options)
    admin_fee = 0.0
    dues_updated = parse_bool(field_values.get("association_dues_updated"), default=False)
    if any(option.get("category") == "major" for option in selected_options):
        admin_fee = 1000.0 if dues_updated else 2500.0
    elif any(option.get("category") == "minor" for option in selected_options):
        admin_fee = 500.0 if dues_updated else 1000.0
    return bond_total, admin_fee


def load_document_form_data_record(db, document_id):
    target_document_id = parse_int(document_id, default=None, minimum=1)
    if not target_document_id:
        return None
    row = db.execute(
        "SELECT document_id, template_key, field_values, package_reference_no, signature_name, signature_role, created_at "
        "FROM document_form_data WHERE document_id = ?",
        (target_document_id,),
    ).fetchone()
    if not row:
        return None
    payload = dict(row)
    field_values = deserialize_audit_value(payload.get("field_values"))
    payload["field_values"] = field_values if isinstance(field_values, dict) else {}
    payload["package_reference_no"] = (
        normalize_package_reference_no(payload.get("package_reference_no"))
        or package_reference_from_field_values(
            payload.get("template_key"), payload["field_values"]
        )
    )
    return payload


def build_work_permit_package_description(
    member_name,
    house_number,
    fee_label,
    *,
    package_reference_no=None,
    include_package_note=True,
):
    member_label = str(member_name or "").strip() or "Member"
    if house_number:
        member_label = f"{member_label} ({house_number})"
    description = f"Permit Package - {fee_label} - {member_label}"
    if package_reference_no:
        description += f" | Ref {package_reference_no}"
    if include_package_note:
        description += " | Work Permit / Construction Bond / Gate Pass"
    return description


def upsert_transaction_record(
    db,
    *,
    transaction_id=None,
    tx_type,
    amount,
    recorded_by,
    description=None,
    transaction_group="general",
    member_id=None,
    related_document_id=None,
    related_document_type=None,
):
    normalized_group = normalize_transaction_group(transaction_group)
    normalized_document_type = (
        normalize_document_category(related_document_type)
        if related_document_type not in (None, "")
        else None
    )
    rounded_amount = round(float(amount or 0), 2)
    clean_member_id = parse_int(member_id, default=None, minimum=1)
    clean_document_id = parse_int(related_document_id, default=None, minimum=1)
    clean_description = str(description or "").strip() or None

    if transaction_id:
        existing = db.execute(
            "SELECT transaction_id, type, description, amount, recorded_by, transaction_group, "
            "member_id, related_document_id, related_document_type, recorded_at "
            "FROM transactions WHERE transaction_id = ?",
            (transaction_id,),
        ).fetchone()
    else:
        existing = None

    payload = {
        "type": tx_type,
        "description": clean_description,
        "amount": rounded_amount,
        "recorded_by": recorded_by,
        "transaction_group": normalized_group,
        "member_id": clean_member_id,
        "related_document_id": clean_document_id,
        "related_document_type": normalized_document_type,
    }

    if existing:
        db.execute(
            "UPDATE transactions "
            "SET type = ?, description = ?, amount = ?, recorded_by = ?, transaction_group = ?, "
            "member_id = ?, related_document_id = ?, related_document_type = ? "
            "WHERE transaction_id = ?",
            (
                tx_type,
                clean_description,
                rounded_amount,
                recorded_by,
                normalized_group,
                clean_member_id,
                clean_document_id,
                normalized_document_type,
                int(existing["transaction_id"]),
            ),
        )
        log_audit(
            action_type="update",
            table_name="transactions",
            record_id=int(existing["transaction_id"]),
            old_value=dict(existing),
            new_value={**payload, "transaction_id": int(existing["transaction_id"])},
            admin_id=recorded_by,
        )
        return int(existing["transaction_id"])

    cursor = db.execute(
        "INSERT INTO transactions "
        "(type, description, amount, recorded_by, transaction_group, member_id, related_document_id, related_document_type) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (
            tx_type,
            clean_description,
            rounded_amount,
            recorded_by,
            normalized_group,
            clean_member_id,
            clean_document_id,
            normalized_document_type,
        ),
    )
    transaction_id = int(cursor.lastrowid)
    log_audit(
        action_type="create",
        table_name="transactions",
        record_id=transaction_id,
        old_value=None,
        new_value={**payload, "transaction_id": transaction_id},
        admin_id=recorded_by,
    )
    return transaction_id


def build_work_permit_processing_context(db, document_id, member_id=None):
    target_document_id = parse_int(document_id, default=None, minimum=1)
    target_member_id = parse_int(member_id, default=None, minimum=1)
    if not target_document_id:
        return {
            "package_reference_no": None,
            "suggested_cash_bond": 0.0,
            "suggested_admin_fee": 0.0,
            "contractor_name": None,
            "contractor_company": None,
            "contractor_id_reference": None,
            "workers": [],
            "worker_count": 0,
            "worker_signature_notes": [],
            "worker_signature_count": 0,
            "worker_id_notes": None,
            "work_items": [],
            "work_requirements": [],
            "consbond_requirements": [],
            "layout_attached": False,
            "contractor_id_attached": False,
            "worker_ids_attached": False,
            "latest_consbond_document_id": None,
            "latest_gate_pass_document_id": None,
        }

    work_form_data = load_document_form_data_record(db, target_document_id)
    package_reference_no = normalize_package_reference_no(
        (work_form_data or {}).get("package_reference_no")
    )
    grouped_docs = (
        load_member_documents_by_type(db, target_member_id) if target_member_id else {}
    )
    consbond_doc = latest_member_document_of_type(
        grouped_docs,
        "consbond_form",
        accepted_statuses={"approved", "pending"},
        package_reference_no=package_reference_no,
    )
    gate_pass_doc = latest_member_document_of_type(
        grouped_docs,
        "gate_pass",
        accepted_statuses={"approved", "pending"},
        package_reference_no=package_reference_no,
    )
    consbond_form_data = (
        load_document_form_data_record(db, consbond_doc["document_id"])
        if consbond_doc
        else None
    )
    fee_source_values = (
        (consbond_form_data or {}).get("field_values")
        or (work_form_data or {}).get("field_values")
        or {}
    )
    if target_member_id and "association_dues_updated" not in fee_source_values:
        member_profile = load_member_form_profile(db, target_member_id)
        if member_profile:
            fee_source_values = {
                **fee_source_values,
                "association_dues_updated": member_is_updated_in_association_dues(member_profile),
            }
    suggested_cash_bond, suggested_admin_fee = compute_consbond_totals(fee_source_values)
    work_form_values = (work_form_data or {}).get("field_values") or {}
    workers = split_form_builder_lines(work_form_values.get("workers_list"), max_items=5)
    worker_signature_notes = split_form_builder_lines(
        work_form_values.get("worker_signatures"),
        max_items=10,
    )
    work_requirements = selected_option_labels(
        work_form_values, "requirements", WORK_PERMIT_REQUIREMENT_OPTIONS
    )
    consbond_requirements = selected_option_labels(
        (consbond_form_data or {}).get("field_values") or {},
        "requirements",
        CONSBOND_REQUIREMENT_OPTIONS,
    )
    return {
        "package_reference_no": package_reference_no,
        "suggested_cash_bond": round(float(suggested_cash_bond or 0), 2),
        "suggested_construction_bond": round(float(suggested_cash_bond or 0), 2),
        "suggested_admin_fee": round(float(suggested_admin_fee or 0), 2),
        "contractor_name": normalize_form_builder_text(
            work_form_values.get("contractor_name")
        ),
        "contractor_company": normalize_form_builder_text(
            work_form_values.get("contractor_company")
        ),
        "contractor_id_reference": normalize_form_builder_text(
            work_form_values.get("contractor_id_reference")
        ),
        "workers": workers,
        "worker_count": len(workers),
        "worker_signature_notes": worker_signature_notes,
        "worker_signature_count": len(worker_signature_notes),
        "worker_id_notes": normalize_form_builder_text(
            work_form_values.get("workers_id_notes"),
            multiline=True,
        ),
        "work_items": [option["label"] for option in selected_work_scope_options(fee_source_values)],
        "work_requirements": work_requirements,
        "consbond_requirements": consbond_requirements,
        "layout_attached": "Drawing/Layout" in work_requirements,
        "contractor_id_attached": "Contractor ID / Valid ID" in work_requirements
        or bool(normalize_form_builder_text(work_form_values.get("contractor_id_reference"))),
        "worker_ids_attached": "Workers' IDs" in work_requirements
        or bool(normalize_form_builder_text(work_form_values.get("workers_id_notes"), multiline=True)),
        "latest_consbond_document_id": int(consbond_doc["document_id"]) if consbond_doc else None,
        "latest_gate_pass_document_id": int(gate_pass_doc["document_id"]) if gate_pass_doc else None,
    }


def load_work_permit_processing_record(db, document_id):
    target_document_id = parse_int(document_id, default=None, minimum=1)
    if not target_document_id:
        return None
    row = db.execute(
        "SELECT processing_id, document_id, member_id, contractor_checked, workers_checked, "
        "layout_checked, other_requirements_checked, contractor_ids_checked, worker_ids_checked, "
        "worker_signatures_checked, cash_bond_amount, admin_fee_amount, "
        "cash_bond_transaction_id, admin_fee_transaction_id, remarks, processed_by, created_at, updated_at "
        "FROM work_permit_processing WHERE document_id = ?",
        (target_document_id,),
    ).fetchone()
    if not row:
        return None
    payload = dict(row)
    for key in (
        "contractor_checked",
        "workers_checked",
        "layout_checked",
        "other_requirements_checked",
        "contractor_ids_checked",
        "worker_ids_checked",
        "worker_signatures_checked",
    ):
        payload[key] = bool(payload.get(key))
    payload["cash_bond_amount"] = round(float(payload.get("cash_bond_amount") or 0), 2)
    payload["admin_fee_amount"] = round(float(payload.get("admin_fee_amount") or 0), 2)
    return payload


def build_work_permit_processing_state(db, document_id, member_id=None):
    checklist_items = (
        ("contractor_checked", "Contractor details check"),
        ("workers_checked", "Workers list check"),
        ("layout_checked", "Layout/drawing check"),
        ("other_requirements_checked", "Other form requirements check"),
        ("contractor_ids_checked", "Contractor ID check"),
        ("worker_ids_checked", "Workers ID check"),
        ("worker_signatures_checked", "Worker signatures check"),
    )
    snapshot = build_work_permit_processing_context(db, document_id, member_id)
    record = load_work_permit_processing_record(db, document_id)

    suggested_construction_bond = round(float(snapshot["suggested_cash_bond"] or 0), 2)
    suggested_admin_fee = round(float(snapshot["suggested_admin_fee"] or 0), 2)
    checklist_missing = [label for _, label in checklist_items]
    construction_bond_missing = []
    if suggested_construction_bond > 0.009:
        construction_bond_missing.append("Construction bond recording")
    if suggested_admin_fee > 0.009:
        construction_bond_missing.append("Construction admin fee recording")

    if not record:
        missing = checklist_missing + construction_bond_missing
        return {
            "exists": False,
            "document_id": parse_int(document_id, default=None, minimum=1),
            "member_id": parse_int(member_id, default=None, minimum=1),
            "checklist_complete": False,
            "fees_recorded": False,
            "work_permit_ready": False,
            "construction_bond_ready": not construction_bond_missing,
            "package_ready": False,
            "cash_bond_amount": suggested_construction_bond,
            "construction_bond_amount": suggested_construction_bond,
            "admin_fee_amount": suggested_admin_fee,
            "cash_bond_recorded": False,
            "construction_bond_recorded": False,
            "admin_fee_recorded": False,
            "cash_bond_transaction_id": None,
            "construction_bond_transaction_id": None,
            "admin_fee_transaction_id": None,
            "checklist_missing_labels": checklist_missing,
            "financial_missing_labels": construction_bond_missing,
            "work_permit_missing_labels": checklist_missing,
            "consbond_missing_labels": construction_bond_missing,
            "missing_labels": missing,
            "ready_for_approval": False,
            "remarks": None,
            "snapshot": snapshot,
        }

    checklist_missing = [label for key, label in checklist_items if not bool(record.get(key))]
    cash_bond_amount = round(float(record.get("cash_bond_amount") or 0), 2)
    admin_fee_amount = round(float(record.get("admin_fee_amount") or 0), 2)
    cash_bond_recorded = bool(record.get("cash_bond_transaction_id")) or cash_bond_amount <= 0.009
    admin_fee_recorded = bool(record.get("admin_fee_transaction_id")) or admin_fee_amount <= 0.009
    construction_bond_missing = []
    if not cash_bond_recorded:
        construction_bond_missing.append("Construction bond recording")
    if not admin_fee_recorded:
        construction_bond_missing.append("Construction admin fee recording")
    missing = checklist_missing + construction_bond_missing
    work_permit_ready = not checklist_missing
    construction_bond_ready = not construction_bond_missing
    return {
        "exists": True,
        "document_id": int(record["document_id"]),
        "member_id": int(record["member_id"]),
        "checklist_complete": work_permit_ready,
        "fees_recorded": construction_bond_ready,
        "work_permit_ready": work_permit_ready,
        "construction_bond_ready": construction_bond_ready,
        "package_ready": work_permit_ready and construction_bond_ready,
        "cash_bond_amount": cash_bond_amount,
        "construction_bond_amount": cash_bond_amount,
        "admin_fee_amount": admin_fee_amount,
        "cash_bond_recorded": cash_bond_recorded,
        "construction_bond_recorded": cash_bond_recorded,
        "admin_fee_recorded": admin_fee_recorded,
        "cash_bond_transaction_id": parse_int(
            record.get("cash_bond_transaction_id"), default=None, minimum=1
        ),
        "construction_bond_transaction_id": parse_int(
            record.get("cash_bond_transaction_id"), default=None, minimum=1
        ),
        "admin_fee_transaction_id": parse_int(
            record.get("admin_fee_transaction_id"), default=None, minimum=1
        ),
        "remarks": record.get("remarks"),
        "processed_by": parse_int(record.get("processed_by"), default=None, minimum=1),
        "updated_at": record.get("updated_at"),
        "checklist_missing_labels": checklist_missing,
        "financial_missing_labels": construction_bond_missing,
        "work_permit_missing_labels": checklist_missing,
        "consbond_missing_labels": construction_bond_missing,
        "missing_labels": missing,
        "ready_for_approval": not missing,
        "snapshot": snapshot,
        **record,
    }


def pdf_search_rect(page, needle, occurrence=0):
    matches = page.search_for(str(needle or "").strip())
    if occurrence < len(matches):
        return matches[occurrence]
    return None


def pdf_insert_textbox(page, rect, text, *, font_size=8, align=0):
    content = str(text or "").strip()
    if not content:
        return
    page.insert_textbox(
        rect,
        content,
        fontsize=font_size,
        fontname="helv",
        color=(0, 0, 0),
        align=align,
    )


def pdf_insert_after_label(
    page,
    label,
    text,
    *,
    next_label=None,
    right=None,
    occurrence=0,
    next_occurrence=0,
    font_size=8,
    top_pad=0,
    bottom_pad=3,
):
    content = str(text or "").strip()
    if not content:
        return
    label_rect = pdf_search_rect(page, label, occurrence=occurrence)
    if not label_rect:
        return
    right_edge = right
    if right_edge is None and next_label:
        next_rect = pdf_search_rect(page, next_label, occurrence=next_occurrence)
        if next_rect:
            right_edge = next_rect.x0 - 4
    if right_edge is None:
        right_edge = page.rect.width - 28
    rect = pymupdf.Rect(
        label_rect.x1 + 4,
        label_rect.y0 + top_pad,
        right_edge,
        label_rect.y1 + bottom_pad,
    )
    if "\n" not in content and len(content) <= 90 and bottom_pad <= 8:
        page.insert_text(
            (rect.x0, label_rect.y1 - 1),
            content,
            fontsize=font_size,
            fontname="helv",
            color=(0, 0, 0),
        )
        return
    pdf_insert_textbox(page, rect, content, font_size=font_size)


def pdf_mark_checkbox_label(page, label, *, template_key=None, occurrence=0):
    label_text = str(label or "").strip()
    if template_key:
        option = work_scope_option_map().get(label_text)
        if option:
            label_text = option.get("template_labels", {}).get(template_key) or option.get("label")
    rect = pdf_search_rect(page, label_text, occurrence=occurrence)
    if not rect:
        return
    page.insert_text(
        (rect.x0 - 11, rect.y1 - 1),
        "X",
        fontsize=10,
        fontname="helv",
        color=(0, 0, 0),
    )


def pdf_insert_lines(page, *, x0, x1, start_y, line_height, values, font_size=7.5, max_lines=None):
    rows = list(values or [])
    if max_lines is not None:
        rows = rows[:max_lines]
    for index, value in enumerate(rows):
        y0 = start_y + (line_height * index)
        rect = pymupdf.Rect(x0, y0, x1, y0 + line_height)
        pdf_insert_textbox(page, rect, value, font_size=font_size)


def pdf_insert_signature_block(page, anchor_label, typed_name, signature_image_bytes=None, *, occurrence=-1):
    rects = page.search_for(anchor_label)
    if not rects:
        return
    label_rect = rects[occurrence]
    name_rect = pymupdf.Rect(label_rect.x0 - 22, label_rect.y0 - 12, label_rect.x1 + 22, label_rect.y0 - 1)
    if signature_image_bytes:
        image_rect = pymupdf.Rect(label_rect.x0 - 20, label_rect.y0 - 34, label_rect.x1 + 20, label_rect.y0 - 12)
        try:
            page.insert_image(image_rect, stream=signature_image_bytes, keep_proportion=True)
        except Exception:  # pragma: no cover
            pass
    pdf_insert_textbox(page, name_rect, typed_name, font_size=7.2, align=1)


def render_work_permit_template(doc, field_values, signature_name, signature_image_bytes=None):
    page = doc[0]
    shared_reference = normalize_package_reference_no(
        field_values.get("package_reference_no")
    ) or build_form_control_number("work_permit")
    pdf_insert_after_label(page, "Work Permit No:", shared_reference, next_label="Start Date:")
    pdf_insert_after_label(page, "Start Date:", format_form_export_date(field_values.get("start_date")), next_label="Completion Date:")
    pdf_insert_after_label(page, "Completion Date:", format_form_export_date(field_values.get("completion_date")), right=page.rect.width - 38)
    pdf_insert_after_label(page, "Homeowner's Name:", field_values.get("homeowner_name"), next_label="Contact Number:")
    pdf_insert_after_label(page, "Contact Number:", field_values.get("contact_number"), right=page.rect.width - 38)
    pdf_insert_after_label(page, "House Number:", field_values.get("house_number"), next_label="Email Address:")
    pdf_insert_after_label(page, "Email Address:", field_values.get("email_address"), right=page.rect.width - 38)

    for option in selected_work_scope_options(field_values):
        pdf_mark_checkbox_label(page, option["value"], template_key="work_permit")

    pdf_insert_after_label(page, "Name:", field_values.get("contractor_name"), next_label="Contact Number:", occurrence=1)
    pdf_insert_after_label(page, "Contact Number:", field_values.get("contractor_contact_number"), right=page.rect.width - 38, occurrence=1)
    pdf_insert_after_label(page, "Company:", field_values.get("contractor_company"), next_label="Email Address:")
    pdf_insert_after_label(page, "Email Address:", field_values.get("contractor_email"), right=page.rect.width - 38, occurrence=1)

    pdf_insert_lines(
        page,
        x0=78,
        x1=350,
        start_y=498,
        line_height=17,
        values=split_form_builder_lines(field_values.get("workers_list"), max_items=5),
        font_size=7.4,
        max_lines=5,
    )

    for requirement in selected_option_labels(field_values, "requirements", WORK_PERMIT_REQUIREMENT_OPTIONS):
        pdf_mark_checkbox_label(page, requirement)

    pdf_insert_signature_block(page, "HOMEOWNER", signature_name, signature_image_bytes, occurrence=0)
    pdf_insert_signature_block(
        page,
        "CONTRACTOR",
        field_values.get("contractor_name") or signature_name,
        None,
        occurrence=-1,
    )


def render_consbond_template(doc, field_values, signature_name, signature_image_bytes=None):
    page = doc[0]
    shared_reference = normalize_package_reference_no(
        field_values.get("package_reference_no")
    ) or build_form_control_number("consbond_form")
    pdf_insert_after_label(page, "Control No:", shared_reference, next_label="Date Filed:")
    pdf_insert_after_label(page, "Date Filed:", format_form_export_date(field_values.get("date_filed")), right=page.rect.width - 48)
    pdf_insert_after_label(page, "Homeowner's Name:", field_values.get("homeowner_name"), next_label="Contact Number:")
    pdf_insert_after_label(page, "Contact Number:", field_values.get("contact_number"), right=page.rect.width - 48)
    pdf_insert_after_label(page, "House Number:", field_values.get("house_number"), next_label="Email Address:")
    pdf_insert_after_label(page, "Email Address:", field_values.get("email_address"), right=page.rect.width - 48)

    for option in selected_work_scope_options(field_values):
        pdf_mark_checkbox_label(page, option["value"], template_key="consbond_form")

    bond_total, admin_fee = compute_consbond_totals(field_values)
    scope_summary = normalize_form_builder_text(field_values.get("scope_summary"), multiline=True)
    if not scope_summary:
        scope_summary = ", ".join(option["label"] for option in selected_work_scope_options(field_values))
    pdf_insert_after_label(page, "SCOPE OR WORK:", scope_summary, right=page.rect.width - 48, font_size=7.2)
    pdf_insert_after_label(page, "TOTAL", format_form_export_currency(bond_total + admin_fee), right=page.rect.width - 48)

    for requirement in selected_option_labels(field_values, "requirements", CONSBOND_REQUIREMENT_OPTIONS):
        pdf_mark_checkbox_label(page, requirement)

    pdf_insert_signature_block(page, "HOMEOWNER", signature_name, signature_image_bytes, occurrence=0)


def render_gate_pass_template(doc, field_values, signature_name, signature_image_bytes=None):
    page = doc[0]
    manifest_rows = parse_gate_pass_manifest_rows(field_values.get("items_manifest"), max_rows=10)
    time_rects = page.search_for("(TIME)")
    for copy_index in range(2):
        pdf_insert_after_label(page, "Contractor's Name:", field_values.get("contractor_name"), next_label="Date:", occurrence=copy_index)
        pdf_insert_after_label(page, "Date:", format_form_export_date(field_values.get("gate_date")), right=page.rect.width - 44, occurrence=copy_index)
        pdf_insert_after_label(page, "Homeowner's Name:", field_values.get("homeowner_name"), right=390, occurrence=copy_index)
        pdf_insert_after_label(page, "House Number:", field_values.get("house_number"), next_label="Work Permit No:", occurrence=copy_index)
        pdf_insert_after_label(page, "Work Permit No:", field_values.get("work_permit_number"), right=page.rect.width - 92, occurrence=copy_index)

        time_offset = copy_index * 2
        if time_offset < len(time_rects):
            pdf_insert_textbox(page, pymupdf.Rect(time_rects[time_offset].x0 - 10, time_rects[time_offset].y0 - 12, time_rects[time_offset].x1 + 18, time_rects[time_offset].y0 + 1), format_form_export_time(field_values.get("time_in")), font_size=6.5, align=1)
        if (time_offset + 1) < len(time_rects):
            pdf_insert_textbox(page, pymupdf.Rect(time_rects[time_offset + 1].x0 - 10, time_rects[time_offset + 1].y0 - 12, time_rects[time_offset + 1].x1 + 18, time_rects[time_offset + 1].y0 + 1), format_form_export_time(field_values.get("time_out")), font_size=6.5, align=1)

        start_y = 208 if copy_index == 0 else 589
        for row_index, row in enumerate(manifest_rows):
            y0 = start_y + (15.5 * row_index)
            pdf_insert_textbox(page, pymupdf.Rect(186, y0, 320, y0 + 14), row[0], font_size=7.0)
            pdf_insert_textbox(page, pymupdf.Rect(330, y0, 426, y0 + 14), row[1], font_size=7.0, align=1)
            pdf_insert_textbox(page, pymupdf.Rect(444, y0, 536, y0 + 14), row[2], font_size=7.0, align=1)

        pdf_insert_signature_block(page, "Contractor Rep.", signature_name, signature_image_bytes, occurrence=copy_index)


def render_construction_release_template(doc, field_values, signature_name, signature_image_bytes=None):
    page = doc[0]
    pdf_insert_after_label(page, "Control No: RCBR -", build_form_control_number("construction_bond_release"), next_label="Date:")
    pdf_insert_after_label(page, "Date:", format_form_export_date(field_values.get("request_date")), right=page.rect.width - 90)
    pdf_insert_after_label(page, "Homeowner's Name:", field_values.get("homeowner_name"), next_label="Block")
    pdf_insert_after_label(page, "Block", field_values.get("block_number"), next_label="Lot")
    pdf_insert_after_label(page, "Lot", field_values.get("lot_number"), right=page.rect.width - 85)
    pdf_insert_after_label(page, "Project", field_values.get("project_title"), next_label="Scope of Work")
    pdf_insert_after_label(page, "Scope of Work", field_values.get("scope_of_work"), right=page.rect.width - 85, font_size=7.2)

    pdf_insert_after_label(page, "Ref No", field_values.get("construction_bond_ref_no"), next_label="Ref No", occurrence=0, next_occurrence=1)
    pdf_insert_after_label(page, "Amount", format_form_export_currency(field_values.get("construction_bond_amount")), next_label="Amount", occurrence=0, next_occurrence=1)
    pdf_insert_after_label(page, "Date", format_form_export_date(field_values.get("construction_bond_date")), next_label="Date", occurrence=1, next_occurrence=2)
    pdf_insert_after_label(page, "Ref No", field_values.get("admin_fee_ref_no"), right=page.rect.width - 112, occurrence=1)
    pdf_insert_after_label(page, "Amount", format_form_export_currency(field_values.get("admin_fee_amount")), right=page.rect.width - 112, occurrence=1)
    pdf_insert_after_label(page, "Date", format_form_export_date(field_values.get("admin_fee_date")), right=page.rect.width - 112, occurrence=2)

    has_violation = str(field_values.get("has_violation") or "").strip().lower()
    if has_violation == "yes":
        pdf_mark_checkbox_label(page, "YES", occurrence=0)
    elif has_violation == "no":
        pdf_mark_checkbox_label(page, "NO", occurrence=2)

    penalty_amount = (
        float(field_values.get("penalty_amount"))
        if field_values.get("penalty_amount") not in (None, "")
        else None
    )
    other_deductions = (
        float(field_values.get("other_deductions"))
        if field_values.get("other_deductions") not in (None, "")
        else None
    )
    total_amount = field_values.get("total_amount")
    if total_amount in (None, "") and field_values.get("construction_bond_amount") not in (None, ""):
        total_amount = max(
            float(field_values.get("construction_bond_amount") or 0)
            - float(penalty_amount or 0)
            - float(other_deductions or 0),
            0.0,
        )
    amount_to_return = field_values.get("amount_to_return")
    if amount_to_return not in (None, ""):
        total_amount = amount_to_return

    pdf_insert_after_label(
        page,
        "If yes, description of violation",
        field_values.get("violation_description"),
        right=page.rect.width - 90,
        font_size=7.0,
    )
    pdf_insert_after_label(page, "Penalty Amount", format_form_export_currency(penalty_amount), right=page.rect.width - 90)
    pdf_insert_after_label(page, "Other Deductions", format_form_export_currency(other_deductions), right=page.rect.width - 90)
    pdf_insert_after_label(page, "Total Amount", format_form_export_currency(total_amount), right=page.rect.width - 90)
    pdf_insert_after_label(page, "Remarks", field_values.get("remarks"), right=page.rect.width - 90, font_size=7.0, bottom_pad=18)
    pdf_insert_after_label(page, "Inspcted by:", field_values.get("inspected_by"), next_label="Approved by:")
    pdf_insert_after_label(page, "Approved by:", field_values.get("approved_by"), right=page.rect.width - 92)

    pdf_insert_signature_block(page, "Signature of unit owner over printed name", signature_name, signature_image_bytes, occurrence=0)
    pdf_insert_signature_block(page, "Signature of unit owner over printed name", signature_name, signature_image_bytes, occurrence=1)


def render_parking_rental_template(doc, field_values, signature_name, signature_image_bytes=None):
    page = doc[0]
    pdf_insert_after_label(page, "Pay Parking No: PPR -", build_form_control_number("parking_rental"), next_label="Reservation Date:")
    pdf_insert_after_label(page, "Reservation Date:", format_form_export_date(field_values.get("reservation_date")), right=page.rect.width - 36)
    pdf_insert_after_label(page, "Homeowner's Name:", field_values.get("homeowner_name"), next_label="Date of use:")
    pdf_insert_after_label(page, "Date of use:", format_form_export_date(field_values.get("date_of_use")), right=page.rect.width - 36)
    pdf_insert_after_label(page, "House No:", field_values.get("house_number"), next_label="Contact Number:")
    pdf_insert_after_label(page, "Contact Number:", field_values.get("contact_number"), next_label="Parking Type (Daily/Monthly):")
    pdf_insert_after_label(page, "Parking Type (Daily/Monthly):", str(field_values.get("parking_type") or "").title(), right=page.rect.width - 36)
    pdf_insert_signature_block(page, "Homeowner", signature_name, signature_image_bytes, occurrence=-1)


def render_clubhouse_rental_template(doc, field_values, signature_name, signature_image_bytes=None):
    page = doc[0]
    pdf_insert_after_label(page, "Clubhouse Rental No: CHR -", build_form_control_number("clubhouse_rental"), next_label="Reservation Date:")
    pdf_insert_after_label(page, "Reservation Date:", format_form_export_date(field_values.get("reservation_date")), right=page.rect.width - 36)
    pdf_insert_after_label(page, "Homeowner's Name:", field_values.get("homeowner_name"), next_label="Date of use:")
    pdf_insert_after_label(page, "Date of use:", format_form_export_date(field_values.get("date_of_use")), next_label="Time:")
    pdf_insert_after_label(page, "Time:", field_values.get("use_time"), right=page.rect.width - 36)
    pdf_insert_after_label(page, "House No:", field_values.get("house_number"), next_label="Contact Number:")
    pdf_insert_after_label(page, "Contact Number:", field_values.get("contact_number"), next_label="Estimated No. of Guest:")
    pdf_insert_after_label(page, "Estimated No. of Guest:", field_values.get("guest_count"), right=page.rect.width - 36)
    pdf_insert_after_label(page, "Purpose:", field_values.get("purpose"), right=page.rect.width - 36, font_size=7.1, bottom_pad=18)
    pdf_insert_signature_block(page, "Homeowner", signature_name, signature_image_bytes, occurrence=-1)


def render_basketball_rental_template(doc, field_values, signature_name, signature_image_bytes=None):
    page = doc[0]
    pdf_insert_after_label(page, "Basketball Court Rental No: BHR -", build_form_control_number("basketball_court_rental"), next_label="Reservation Date:")
    pdf_insert_after_label(page, "Reservation Date:", format_form_export_date(field_values.get("reservation_date")), right=page.rect.width - 36)
    pdf_insert_after_label(page, "Homeowner's Name:", field_values.get("homeowner_name"), next_label="Date of use:")
    pdf_insert_after_label(page, "Date of use:", format_form_export_date(field_values.get("date_of_use")), next_label="Time:")
    pdf_insert_after_label(page, "Time:", field_values.get("use_time"), right=page.rect.width - 36)
    pdf_insert_after_label(page, "House No:", field_values.get("house_number"), next_label="Contact Number:")
    pdf_insert_after_label(page, "Contact Number:", field_values.get("contact_number"), next_label="Estimated No. of Guest:")
    pdf_insert_after_label(page, "Estimated No. of Guest:", field_values.get("guest_count"), right=page.rect.width - 36)
    pdf_insert_after_label(page, "Purpose:", field_values.get("purpose"), right=page.rect.width - 36, font_size=7.1, bottom_pad=18)
    pdf_insert_signature_block(page, "Homeowner", signature_name, signature_image_bytes, occurrence=-1)


def build_app_native_form_pdf(title, field_rows, *, subtitle_lines=None):
    doc = pymupdf.open()
    try:
        page = doc.new_page(width=595, height=842)
        y = 50
        page.insert_text((50, y), "NAVONA DAVAO HOMEOWNERS ASSOCIATION, INC.", fontsize=14, fontname="helv")
        y += 24
        page.insert_text((50, y), str(title or "Generated HOA Form"), fontsize=18, fontname="helv")
        y += 24
        for line in subtitle_lines or ():
            if not str(line or "").strip():
                continue
            page.insert_text((50, y), str(line), fontsize=10, fontname="helv", color=(0.25, 0.25, 0.25))
            y += 14
        y += 8
        for label, value in field_rows:
            normalized_value = value
            if isinstance(normalized_value, (list, tuple)):
                normalized_value = "\n".join(str(item) for item in normalized_value if str(item or "").strip())
            normalized_value = str(normalized_value or "").strip() or "-"
            page.insert_text((50, y), f"{label}:", fontsize=10, fontname="helv")
            textbox = pymupdf.Rect(180, y - 2, 540, min(y + 84, 794))
            page.insert_textbox(textbox, normalized_value, fontsize=10, fontname="helv", align=0)
            lines = max(normalized_value.count("\n") + 1, math.ceil(len(normalized_value) / 62))
            y += max(24, min(lines, 6) * 14)
            if y > 760:
                page = doc.new_page(width=595, height=842)
                y = 50
        return doc.tobytes(garbage=4, deflate=True)
    finally:
        doc.close()


def format_form_builder_value(field, value):
    if value in (None, ""):
        return "-"
    field_type = str(field.get("type") or "text").strip().lower()
    if field_type == "manifest_rows":
        rows = parse_gate_pass_manifest_rows(value)
        return ", ".join(
            " ".join(part for part in (description, quantity, unit) if part)
            for description, quantity, unit in rows
        ) or "-"
    if field_type == "currency":
        return f"Php {float(value):,.2f}"
    if field_type == "integer":
        return f"{int(value):,}"
    if field_type == "number":
        number = float(value)
        if number.is_integer():
            return f"{int(number):,}"
        return f"{number:,.2f}"
    if field_type == "date":
        try:
            parsed = datetime.strptime(str(value), "%Y-%m-%d")
            return parsed.strftime("%B %d, %Y").replace(" 0", " ")
        except ValueError:
            return str(value)
    if field_type == "time":
        try:
            parsed = datetime.strptime(str(value), "%H:%M")
            return parsed.strftime("%I:%M %p").lstrip("0")
        except ValueError:
            return str(value)
    return str(value)


def paragraph_html(value):
    text = str(value or "-")
    return xml_escape(text).replace("\n", "<br/>")


def build_form_builder_pdf(
    *,
    template_record,
    member_record,
    field_values,
    signature_name,
    signature_role,
    signature_image_bytes=None,
):
    if not PYMUPDF_AVAILABLE:
        raise RuntimeError("Template-based PDF export support is not installed.")

    source_template = template_record.get("source_template") or resolve_hoa_template_record(template_record["key"])
    template_key = normalize_document_category(template_record["key"])

    if template_key == "complaint_form":
        if not PILLOW_AVAILABLE or not source_template or not source_template.get("available"):
            raise RuntimeError("Complaint form template is not available on this server.")
        with PillowImage.open(source_template["path"]) as image:
            original_width, original_height = image.size
        target_width = 554
        scale = target_width / float(original_width or 1)
        target_height = original_height * scale
        doc = pymupdf.open()
        page = doc.new_page(width=target_width, height=target_height)
        page.insert_image(page.rect, filename=str(source_template["path"]))

        def scaled_rect(x0, y0, x1, y1):
            return pymupdf.Rect(x0 * scale, y0 * scale, x1 * scale, y1 * scale)

        pdf_insert_textbox(page, scaled_rect(12, 140, 250, 160), field_values.get("complainant_email"), font_size=9)
        complaint_type_y = {
            "security": 212,
            "cleanliness_ordinances": 245,
            "accounting": 278,
            "other": 311,
        }
        selected_type = str(field_values.get("complaint_type") or "").strip().lower()
        if selected_type in complaint_type_y:
            page.insert_text((18 * scale, complaint_type_y[selected_type] * scale), "X", fontsize=10, fontname="helv", color=(0, 0, 0))
        pdf_insert_textbox(page, scaled_rect(12, 388, 180, 408), field_values.get("last_name"), font_size=9)
        pdf_insert_textbox(page, scaled_rect(12, 479, 180, 499), field_values.get("first_name"), font_size=9)
        pdf_insert_textbox(page, scaled_rect(12, 570, 95, 590), field_values.get("block_number"), font_size=9)
        pdf_insert_textbox(page, scaled_rect(12, 660, 95, 680), field_values.get("lot_number"), font_size=9)
        membership_y = {
            "good_standing": 704,
            "delinquent": 734,
            "conditional": 764,
        }
        membership_value = str(field_values.get("membership_status") or "").strip().lower()
        if membership_value in membership_y:
            page.insert_text((18 * scale, membership_y[membership_value] * scale), "X", fontsize=10, fontname="helv", color=(0, 0, 0))
        pdf_insert_textbox(page, scaled_rect(12, 742, 258, 786), field_values.get("complaint_details"), font_size=8)
        try:
            return doc.tobytes(garbage=4, deflate=True)
        finally:
            doc.close()

    if template_key == "annex_a_guest_list":
        guest_entries = split_form_builder_lines(field_values.get("guest_list_names"), max_items=100)
        return build_app_native_form_pdf(
            "Annex A Guest List",
            [
                ("Homeowner", field_values.get("homeowner_name")),
                ("House No", field_values.get("house_number")),
                ("Related Rental Form", document_type_label(field_values.get("related_form_type"))),
                ("Date of Use", field_values.get("date_of_use")),
                ("Event Purpose", field_values.get("event_purpose")),
                ("Guest List", guest_entries),
                ("Prepared By", signature_name),
                ("Role", signature_role),
            ],
            subtitle_lines=("App-native support form for non-resident guest monitoring.",),
        )

    if template_key == "tables_chairs_rental":
        return build_app_native_form_pdf(
            "Tables and Chairs Rental",
            [
                ("Homeowner", field_values.get("homeowner_name")),
                ("House No", field_values.get("house_number")),
                ("Contact Number", field_values.get("contact_number")),
                ("Date of Use", field_values.get("date_of_use")),
                ("Delivery Time", field_values.get("delivery_time")),
                ("Return Time", field_values.get("return_time")),
                ("Tables", field_values.get("tables_qty")),
                ("Chairs", field_values.get("chairs_qty")),
                ("Purpose", field_values.get("purpose")),
                ("Notes", field_values.get("notes")),
                ("Prepared By", signature_name),
                ("Role", signature_role),
            ],
            subtitle_lines=("App-native rental form used when no original HOA PDF exists.",),
        )

    if not source_template or not source_template.get("available"):
        raise RuntimeError("The selected HOA template file is not available on this server.")

    doc = pymupdf.open(str(source_template["path"]))
    try:
        renderers = {
            "work_permit": render_work_permit_template,
            "consbond_form": render_consbond_template,
            "gate_pass": render_gate_pass_template,
            "construction_bond_release": render_construction_release_template,
            "parking_rental": render_parking_rental_template,
            "clubhouse_rental": render_clubhouse_rental_template,
            "basketball_court_rental": render_basketball_rental_template,
        }
        renderer = renderers.get(template_key)
        if not renderer:
            raise RuntimeError("No template renderer is configured for this HOA form.")
        renderer(doc, field_values, signature_name, signature_image_bytes)
        return doc.tobytes(garbage=4, deflate=True)
    finally:
        doc.close()


def load_member_documents_by_type(db, member_id):
    target_member_id = parse_int(member_id, default=None, minimum=1)
    if not target_member_id:
        return {}
    rows = db.execute(
        "SELECT "
        "  d.document_id, d.member_id, d.file_name, d.file_type, d.status, d.uploaded_at, "
        "  df.template_key, df.package_reference_no, df.field_values "
        "FROM documents d "
        "LEFT JOIN document_form_data df ON df.document_id = d.document_id "
        "WHERE d.member_id = ? "
        "ORDER BY datetime(d.uploaded_at) DESC, d.document_id DESC",
        (target_member_id,),
    ).fetchall()
    grouped = {}
    for row in rows:
        record = dict(row)
        normalized_type = normalize_document_category(record["file_type"])
        field_values = deserialize_audit_value(record.get("field_values"))
        if not isinstance(field_values, dict):
            field_values = {}
        record["template_key"] = normalize_document_category(record.get("template_key"))
        record["package_reference_no"] = (
            normalize_package_reference_no(record.get("package_reference_no"))
            or package_reference_from_field_values(record.get("template_key"), field_values)
        )
        grouped.setdefault(normalized_type, []).append(record)
    return grouped


def build_work_permit_rule_status(db, member_id, current_document_id=None):
    target_member_id = parse_int(member_id, default=None, minimum=1)
    required_documents = []
    processing_document_id = parse_int(current_document_id, default=None, minimum=1)
    current_document = None
    current_document_type = None
    current_form_data = None
    current_package_reference = None
    if processing_document_id:
        current_document = db.execute(
            "SELECT document_id, member_id, status, file_type, uploaded_at "
            "FROM documents WHERE document_id = ?",
            (processing_document_id,),
        ).fetchone()
        if current_document:
            current_document_type = normalize_document_category(
                current_document["file_type"]
            )
            target_member_id = target_member_id or parse_int(
                current_document["member_id"], default=None, minimum=1
            )
        current_form_data = load_document_form_data_record(db, processing_document_id)
        current_package_reference = normalize_package_reference_no(
            (current_form_data or {}).get("package_reference_no")
        )
    if not target_member_id:
        processing_state = build_work_permit_processing_state(
            db,
            processing_document_id if current_document_type == "work_permit" else None,
            None,
        )
        document_statuses = {}
        for doc_type in WORK_PERMIT_REQUIRED_TYPES:
            missing_labels = []
            if doc_type == "work_permit":
                missing_labels = list(processing_state.get("work_permit_missing_labels") or [])
            elif doc_type == "consbond_form":
                missing_labels = list(processing_state.get("consbond_missing_labels") or [])
            elif doc_type == "gate_pass":
                missing_labels = ["Approved Work Permit", "Approved Construction Bond"]
            required_documents.append(
                {
                    "document_type": doc_type,
                    "label": document_type_label(doc_type),
                    "present": doc_type == current_document_type and bool(current_document_id),
                    "approved": False,
                    "document_id": current_document_id if doc_type == current_document_type else None,
                    "status": "pending" if doc_type == current_document_type and current_document_id else None,
                }
            )
            document_statuses[doc_type] = {
                "ready_for_approval": False,
                "missing_labels": missing_labels,
            }
        return {
            "member_required": True,
            "ready_for_approval": False,
            "current_document_type": current_document_type,
            "package_reference_no": current_package_reference,
            "required_documents": required_documents,
            "processing": processing_state,
            "document_statuses": document_statuses,
            "work_permit_ready_for_approval": False,
            "consbond_ready_for_approval": False,
            "gate_pass_ready_for_approval": False,
            "delivery_ready": False,
            "delivery_missing_labels": [
                document_type_label("work_permit"),
                document_type_label("consbond_form"),
                document_type_label("gate_pass"),
            ],
            "missing_approved_requirements": document_statuses.get(
                current_document_type or "work_permit",
                {"missing_labels": []},
            )["missing_labels"],
        }

    grouped = load_member_documents_by_type(db, target_member_id)
    if processing_document_id is None:
        latest_work_permit = latest_member_document_of_type(
            grouped,
            "work_permit",
            accepted_statuses={"approved", "pending"},
        )
        if latest_work_permit is None:
            latest_work_permit = latest_member_document_of_type(grouped, "work_permit")
        if latest_work_permit:
            processing_document_id = int(latest_work_permit["document_id"])
            current_package_reference = normalize_package_reference_no(
                latest_work_permit.get("package_reference_no")
            )
    elif current_document_type != "work_permit":
        processing_document_id = None
        related_work_permit = latest_member_document_of_type(
            grouped,
            "work_permit",
            accepted_statuses={"approved", "pending"},
            package_reference_no=current_package_reference,
        )
        if related_work_permit:
            processing_document_id = int(related_work_permit["document_id"])
        elif current_package_reference is None:
            fallback_work_permit = latest_member_document_of_type(
                grouped,
                "work_permit",
                accepted_statuses={"approved", "pending"},
            )
            if fallback_work_permit:
                processing_document_id = int(fallback_work_permit["document_id"])
                current_package_reference = normalize_package_reference_no(
                    fallback_work_permit.get("package_reference_no")
                )

    if processing_document_id and not current_package_reference:
        related_processing_doc = db.execute(
            "SELECT df.package_reference_no, df.template_key, df.field_values "
            "FROM document_form_data df WHERE df.document_id = ?",
            (processing_document_id,),
        ).fetchone()
        if related_processing_doc:
            related_values = deserialize_audit_value(related_processing_doc["field_values"])
            if not isinstance(related_values, dict):
                related_values = {}
            current_package_reference = (
                normalize_package_reference_no(related_processing_doc["package_reference_no"])
                or package_reference_from_field_values(
                    related_processing_doc["template_key"],
                    related_values,
                )
            )

    required_document_map = {}
    for doc_type in WORK_PERMIT_REQUIRED_TYPES:
        doc_id = None
        approved = False
        present = False
        status = None

        if doc_type == current_document_type and current_document:
            present = True
            doc_id = int(current_document["document_id"])
            status = str(current_document["status"] or "").strip().lower() or "pending"
            approved = status == "approved"
            if doc_type == "work_permit":
                processing_document_id = doc_id
        else:
            approved_row = latest_member_document_of_type(
                grouped,
                doc_type,
                accepted_statuses={"approved"},
                package_reference_no=current_package_reference,
            )
            present_row = approved_row or latest_member_document_of_type(
                grouped,
                doc_type,
                accepted_statuses={"approved", "pending"},
                package_reference_no=current_package_reference,
            )
            if present_row is None and current_package_reference is None:
                present_row = latest_member_document_of_type(grouped, doc_type)
            if present_row:
                present = True
                approved = approved_row is not None
                doc_id = int(present_row["document_id"])
                status = str(present_row.get("status") or "").strip().lower() or None
                if doc_type == "work_permit" and processing_document_id is None:
                    processing_document_id = doc_id

        required_documents.append(
            {
                "document_type": doc_type,
                "label": document_type_label(doc_type),
                "present": present,
                "approved": approved,
                "document_id": doc_id,
                "status": status,
            }
        )
        required_document_map[doc_type] = required_documents[-1]

    processing_state = build_work_permit_processing_state(
        db, processing_document_id, target_member_id
    )
    work_permit_missing = [
        item["label"]
        for item in required_documents
        if item["document_type"] in {"consbond_form", "gate_pass"} and not item["present"]
    ]
    work_permit_missing.extend(processing_state.get("work_permit_missing_labels") or [])

    consbond_missing = []
    if not required_document_map.get("work_permit", {}).get("present"):
        consbond_missing.append(document_type_label("work_permit"))
    consbond_missing.extend(processing_state.get("consbond_missing_labels") or [])

    gate_pass_missing = []
    if not required_document_map.get("work_permit", {}).get("approved"):
        gate_pass_missing.append("Approved Work Permit")
    if not required_document_map.get("consbond_form", {}).get("approved"):
        gate_pass_missing.append("Approved Construction Bond")

    document_statuses = {
        "work_permit": {
            "ready_for_approval": not work_permit_missing,
            "missing_labels": work_permit_missing,
        },
        "consbond_form": {
            "ready_for_approval": not consbond_missing,
            "missing_labels": consbond_missing,
        },
        "gate_pass": {
            "ready_for_approval": not gate_pass_missing,
            "missing_labels": gate_pass_missing,
        },
    }
    delivery_missing_labels = [
        item["label"] for item in required_documents if not item["approved"]
    ]
    active_document_type = (
        current_document_type
        if current_document_type in WORK_PERMIT_REQUIRED_TYPES
        else "work_permit"
    )
    missing_approved_requirements = list(
        document_statuses.get(active_document_type, {}).get("missing_labels") or []
    )
    return {
        "member_required": False,
        "ready_for_approval": document_statuses["work_permit"]["ready_for_approval"],
        "current_document_type": active_document_type,
        "package_reference_no": current_package_reference,
        "required_documents": required_documents,
        "document_statuses": document_statuses,
        "work_permit_ready_for_approval": document_statuses["work_permit"]["ready_for_approval"],
        "consbond_ready_for_approval": document_statuses["consbond_form"]["ready_for_approval"],
        "gate_pass_ready_for_approval": document_statuses["gate_pass"]["ready_for_approval"],
        "delivery_ready": not delivery_missing_labels,
        "delivery_missing_labels": delivery_missing_labels,
        "missing_approved_requirements": missing_approved_requirements,
        "processing": processing_state,
    }


def build_construction_release_due_rows(db, limit=12):
    rows = db.execute(
        "SELECT "
        "  d.document_id, d.member_id, d.file_type, d.status, d.uploaded_at, "
        "  m.full_name, m.house_number, "
        "  df.template_key, df.package_reference_no, df.field_values "
        "FROM documents d "
        "LEFT JOIN members m ON m.member_id = d.member_id "
        "LEFT JOIN document_form_data df ON df.document_id = d.document_id "
        "WHERE d.member_id IS NOT NULL "
        "ORDER BY datetime(d.uploaded_at) DESC, d.document_id DESC"
    ).fetchall()
    package_map = {}
    for row in rows:
        record = dict(row)
        normalized_type = normalize_document_category(record["file_type"])
        member_id = parse_int(record["member_id"], default=None, minimum=1)
        if not member_id:
            continue
        field_values = deserialize_audit_value(record.get("field_values"))
        if not isinstance(field_values, dict):
            field_values = {}
        package_reference_no = (
            normalize_package_reference_no(record.get("package_reference_no"))
            or package_reference_from_field_values(record.get("template_key"), field_values)
        )
        if not package_reference_no:
            continue
        status = str(record["status"] or "").strip().lower()
        package_key = (member_id, package_reference_no)
        package_record = package_map.setdefault(
            package_key,
            {
                "member_id": member_id,
                "package_reference_no": package_reference_no,
                "full_name": record.get("full_name"),
                "house_number": record.get("house_number"),
                "latest_work_permit": None,
                "latest_release": None,
            },
        )
        if normalized_type == "work_permit" and status == "approved":
            if not package_record["latest_work_permit"]:
                package_record["latest_work_permit"] = record
        elif normalized_type == CONSTRUCTION_RELEASE_TYPE and status in {"pending", "approved"}:
            if not package_record["latest_release"]:
                package_record["latest_release"] = record

    due_rows = []
    for package_record in package_map.values():
        permit_row = package_record.get("latest_work_permit")
        if not permit_row:
            continue
        release_row = package_record.get("latest_release")
        permit_stamp = str(permit_row.get("uploaded_at") or "")
        release_stamp = str((release_row or {}).get("uploaded_at") or "")
        if release_row and release_stamp >= permit_stamp:
            continue
        due_rows.append(
            {
                "member_id": package_record["member_id"],
                "package_reference_no": package_record["package_reference_no"],
                "full_name": package_record.get("full_name"),
                "house_number": package_record.get("house_number"),
                "work_permit_document_id": int(permit_row["document_id"]),
                "latest_work_permit_at": permit_row.get("uploaded_at"),
                "latest_release_document_id": int(release_row["document_id"]) if release_row else None,
                "latest_release_at": (release_row or {}).get("uploaded_at"),
            }
        )

    due_rows.sort(
        key=lambda item: (
            str(item.get("latest_work_permit_at") or ""),
            str(item.get("full_name") or ""),
        ),
        reverse=True,
    )
    return due_rows[:limit]


def build_construction_bond_monitoring(db):
    processed_rows = db.execute(
        "SELECT "
        "  wpp.processing_id, wpp.document_id, wpp.member_id, wpp.cash_bond_amount, "
        "  wpp.admin_fee_amount, wpp.created_at, wpp.updated_at, "
        "  d.status AS work_permit_status, "
        "  m.full_name, m.house_number, "
        "  df.package_reference_no, df.template_key, df.field_values "
        "FROM work_permit_processing wpp "
        "LEFT JOIN documents d ON d.document_id = wpp.document_id "
        "LEFT JOIN members m ON m.member_id = wpp.member_id "
        "LEFT JOIN document_form_data df ON df.document_id = wpp.document_id "
        "ORDER BY datetime(COALESCE(wpp.updated_at, wpp.created_at)) DESC, wpp.processing_id DESC"
    ).fetchall()
    release_rows = db.execute(
        "SELECT "
        "  d.document_id, d.member_id, d.file_type, d.status, d.uploaded_at, "
        "  df.package_reference_no, df.template_key, df.field_values "
        "FROM documents d "
        "LEFT JOIN document_form_data df ON df.document_id = d.document_id "
        "WHERE d.member_id IS NOT NULL "
        "ORDER BY datetime(d.uploaded_at) DESC, d.document_id DESC"
    ).fetchall()

    now = utc_now()
    quarter_start_month = ((now.month - 1) // 3) * 3 + 1
    month_start = datetime(now.year, now.month, 1)
    quarter_start = datetime(now.year, quarter_start_month, 1)
    year_start = datetime(now.year, 1, 1)

    processed_counts = {"month": 0, "quarter": 0, "year": 0}
    completed_counts = {"month": 0, "quarter": 0, "year": 0}
    unrequested_total = 0.0

    release_index = set()
    latest_release_by_key = {}
    for row in release_rows:
        record = dict(row)
        if normalize_document_category(record.get("file_type")) != CONSTRUCTION_RELEASE_TYPE:
            continue
        field_values = deserialize_audit_value(record.get("field_values"))
        if not isinstance(field_values, dict):
            field_values = {}
        package_reference_no = (
            normalize_package_reference_no(record.get("package_reference_no"))
            or package_reference_from_field_values(record.get("template_key"), field_values)
        )
        member_id = parse_int(record.get("member_id"), default=None, minimum=1)
        if not member_id or not package_reference_no:
            continue
        release_key = (member_id, package_reference_no)
        previous_release = latest_release_by_key.get(release_key)
        previous_dt = parse_sql_datetime((previous_release or {}).get("uploaded_at"))
        current_dt = parse_sql_datetime(record.get("uploaded_at"))
        if previous_release is None or (current_dt and (previous_dt is None or current_dt >= previous_dt)):
            amount_to_return = round(
                float(
                    field_values.get("amount_to_return")
                    if field_values.get("amount_to_return") not in (None, "")
                    else field_values.get("total_amount") or 0
                ),
                2,
            )
            latest_release_by_key[release_key] = {
                "document_id": int(record["document_id"]),
                "status": str(record.get("status") or "").strip().lower() or None,
                "uploaded_at": record.get("uploaded_at"),
                "evaluation_result": str(field_values.get("evaluation_result") or "").strip().lower() or None,
                "amount_to_return": amount_to_return,
                "approved_by": normalize_member_text(field_values.get("approved_by")),
                "inspection_date": normalize_iso_date(field_values.get("inspection_date")),
            }
        if str(record["status"] or "").strip().lower() in {"pending", "approved"}:
            release_index.add(release_key)
        if str(record["status"] or "").strip().lower() == "approved":
            uploaded_at = parse_sql_datetime(record.get("uploaded_at"))
            if uploaded_at and uploaded_at >= year_start:
                completed_counts["year"] += 1
                if uploaded_at >= quarter_start:
                    completed_counts["quarter"] += 1
                if uploaded_at >= month_start:
                    completed_counts["month"] += 1

    records = []
    requested_count = 0
    released_count = 0
    for row in processed_rows:
        record = dict(row)
        processed_at = parse_sql_datetime(record.get("updated_at") or record.get("created_at"))
        if processed_at and processed_at >= year_start:
            processed_counts["year"] += 1
            if processed_at >= quarter_start:
                processed_counts["quarter"] += 1
            if processed_at >= month_start:
                processed_counts["month"] += 1
        member_id = parse_int(record.get("member_id"), default=None, minimum=1)
        field_values = deserialize_audit_value(record.get("field_values"))
        if not isinstance(field_values, dict):
            field_values = {}
        package_reference_no = (
            normalize_package_reference_no(record.get("package_reference_no"))
            or package_reference_from_field_values(record.get("template_key"), field_values)
        )
        if not member_id or not package_reference_no:
            continue
        release_info = latest_release_by_key.get((member_id, package_reference_no)) or {}
        release_status = str(release_info.get("status") or "").strip().lower() or None
        requested_for_release = release_status in {"pending", "approved"}
        if requested_for_release:
            requested_count += 1
        if release_status == "approved":
            released_count += 1
        if not requested_for_release:
            unrequested_total += float(record.get("cash_bond_amount") or 0)
        if release_status == "approved":
            bond_state = "released"
        elif release_status == "pending":
            bond_state = "release_pending"
        elif release_status == "rejected":
            bond_state = "release_rejected"
        else:
            bond_state = "held"
        records.append(
            {
                "processing_id": int(record["processing_id"]),
                "document_id": int(record["document_id"]),
                "member_id": member_id,
                "full_name": record.get("full_name"),
                "house_number": record.get("house_number"),
                "package_reference_no": package_reference_no,
                "cash_bond_amount": round(float(record.get("cash_bond_amount") or 0.0), 2),
                "admin_fee_amount": round(float(record.get("admin_fee_amount") or 0.0), 2),
                "processed_at": (processed_at or utc_now()).strftime("%Y-%m-%d %H:%M:%S"),
                "work_permit_status": str(record.get("work_permit_status") or "").strip().lower() or None,
                "release_document_id": release_info.get("document_id"),
                "release_status": release_status,
                "release_uploaded_at": release_info.get("uploaded_at"),
                "release_evaluation_result": release_info.get("evaluation_result"),
                "release_amount_to_return": round(float(release_info.get("amount_to_return") or 0.0), 2),
                "release_approved_by": release_info.get("approved_by"),
                "release_inspection_date": release_info.get("inspection_date"),
                "bond_state": bond_state,
                "requested_for_release": requested_for_release,
                "pending_return_amount": round(
                    0.0 if requested_for_release else float(record.get("cash_bond_amount") or 0.0),
                    2,
                ),
            }
        )

    held_total = transaction_amount_total(
        db,
        tx_type="income",
        include_groups=CONSTRUCTION_BOND_HELD_GROUPS,
    )
    returned_total = transaction_amount_total(
        db,
        tx_type="expense",
        include_groups={"construction_bond_release"},
    )
    return {
        "processed": processed_counts,
        "completed": completed_counts,
        "held_total": round(held_total, 2),
        "returned_total": round(returned_total, 2),
        "unreleased_total": round(max(held_total - returned_total, 0), 2),
        "unrequested_total": round(unrequested_total, 2),
        "requested_count": requested_count,
        "released_count": released_count,
        "records": records[:12],
    }


def build_rental_proceeds_report(db, month_count=6):
    keys = month_keys(month_count)
    now = utc_now()
    quarter = ((now.month - 1) // 3) + 1
    month_start = datetime(now.year, now.month, 1)
    quarter_start = datetime(now.year, ((now.month - 1) // 3) * 3 + 1, 1)
    year_start = datetime(now.year, 1, 1)
    type_totals = {
        key: {
            "key": key,
            "label": rental_proceeds_type_label(key),
            "month_total": 0.0,
            "quarter_total": 0.0,
            "year_total": 0.0,
            "all_time_total": 0.0,
        }
        for key in RENTAL_PROCEEDS_TYPE_ORDER
    }
    monthly_series = {
        key: {month_key: 0.0 for month_key in keys}
        for key in RENTAL_PROCEEDS_TYPE_ORDER
    }
    rows = db.execute(
        "SELECT "
        "  rp.rental_payment_id, rp.amount, rp.paid_at, "
        "  ro.order_id, ro.member_id, ro.rental_term, "
        "  ri.item_name, ri.category, "
        "  t.recorded_at AS transaction_recorded_at "
        "FROM rental_payments rp "
        "LEFT JOIN rental_orders ro ON ro.order_id = rp.order_id "
        "LEFT JOIN rentable_items ri ON ri.item_id = ro.item_id "
        "LEFT JOIN transactions t ON t.transaction_id = rp.transaction_id "
        "ORDER BY datetime(COALESCE(rp.paid_at, t.recorded_at)) DESC, rp.rental_payment_id DESC"
    ).fetchall()
    for row in rows:
        record = dict(row)
        paid_at = parse_sql_datetime(record.get("paid_at")) or parse_sql_datetime(
            record.get("transaction_recorded_at")
        )
        amount = round(float(record.get("amount") or 0.0), 2)
        if amount <= 0.0:
            continue
        report_type = rental_proceeds_type_for_item(
            record.get("item_name"), record.get("category")
        )
        type_summary = type_totals.setdefault(
            report_type,
            {
                "key": report_type,
                "label": rental_proceeds_type_label(report_type),
                "month_total": 0.0,
                "quarter_total": 0.0,
                "year_total": 0.0,
                "all_time_total": 0.0,
            },
        )
        type_summary["all_time_total"] += amount
        if paid_at:
            month_key = paid_at.strftime("%Y-%m")
            if report_type not in monthly_series:
                monthly_series[report_type] = {key: 0.0 for key in keys}
            if month_key in monthly_series[report_type]:
                monthly_series[report_type][month_key] += amount
            if paid_at >= month_start:
                type_summary["month_total"] += amount
            if paid_at >= quarter_start:
                type_summary["quarter_total"] += amount
            if paid_at >= year_start:
                type_summary["year_total"] += amount

    type_rows = []
    for report_type, summary in type_totals.items():
        series = monthly_series.get(report_type, {key: 0.0 for key in keys})
        summary["month_total"] = round(float(summary["month_total"]), 2)
        summary["quarter_total"] = round(float(summary["quarter_total"]), 2)
        summary["year_total"] = round(float(summary["year_total"]), 2)
        summary["all_time_total"] = round(float(summary["all_time_total"]), 2)
        summary["monthly_series"] = [round(float(series[key]), 2) for key in keys]
        type_rows.append(summary)
    type_rows.sort(
        key=lambda item: (
            float(item.get("year_total") or 0.0),
            float(item.get("quarter_total") or 0.0),
            float(item.get("month_total") or 0.0),
            item.get("label") or "",
        ),
        reverse=True,
    )
    totals = {
        "month": round(sum(float(item["month_total"]) for item in type_rows), 2),
        "quarter": round(sum(float(item["quarter_total"]) for item in type_rows), 2),
        "year": round(sum(float(item["year_total"]) for item in type_rows), 2),
        "all_time": round(sum(float(item["all_time_total"]) for item in type_rows), 2),
    }
    return {
        "period_labels": {
            "month": month_start.strftime("%B %Y"),
            "quarter": f"Q{quarter} {now.year}",
            "year": str(now.year),
        },
        "totals": totals,
        "types": type_rows,
        "monthly_labels": [month_label(key) for key in keys],
    }


def build_cash_turnover_snapshot(db, date_from=None, date_to=None):
    today = local_now().strftime("%Y-%m-%d")
    start_date = normalize_iso_date(date_from) or today
    end_date = normalize_iso_date(date_to) or start_date
    if end_date < start_date:
        start_date, end_date = end_date, start_date

    cash_in_rows = []
    contribution_rows = db.execute(
        "SELECT c.contribution_id, c.member_id, c.amount, c.payment_method, c.reference_no, "
        "c.billing_month, c.allocation_type, c.coverage_mode, c.coverage_months, c.contributed_at, "
        "m.full_name, m.house_number "
        "FROM contributions c "
        "LEFT JOIN members m ON m.member_id = c.member_id "
        "WHERE date(c.contributed_at) BETWEEN ? AND ? "
        "ORDER BY datetime(c.contributed_at) ASC, c.contribution_id ASC",
        (start_date, end_date),
    ).fetchall()
    for row in contribution_rows:
        item = dict(row)
        cash_in_rows.append(
            {
                "source": "contribution",
                "reference_id": f"CON-{item['contribution_id']}",
                "event_time": item.get("contributed_at"),
                "received_from": item.get("full_name") or f"Member #{item.get('member_id')}",
                "block_lot": item.get("house_number"),
                "specifics": payment_scope_label(item.get("allocation_type") or "current"),
                "amount": round(float(item.get("amount") or 0.0), 2),
                "receipt_type": "REF" if item.get("reference_no") else "",
                "receipt_number": item.get("reference_no"),
            }
        )

    income_rows = db.execute(
        "SELECT t.transaction_id, t.type, t.transaction_group, t.description, t.amount, t.recorded_at, "
        "m.full_name, m.house_number "
        "FROM transactions t "
        "LEFT JOIN members m ON m.member_id = t.member_id "
        "WHERE date(t.recorded_at) BETWEEN ? AND ? "
        "ORDER BY datetime(t.recorded_at) ASC, t.transaction_id ASC",
        (start_date, end_date),
    ).fetchall()
    cash_out_rows = []
    for row in income_rows:
        item = dict(row)
        tx_type = str(item.get("type") or "").strip().lower()
        if tx_type == "income":
            cash_in_rows.append(
                {
                    "source": "transaction",
                    "reference_id": f"TXN-{item['transaction_id']}",
                    "event_time": item.get("recorded_at"),
                    "received_from": item.get("full_name") or "Office Income",
                    "block_lot": item.get("house_number"),
                    "specifics": item.get("description") or transaction_group_label(item.get("transaction_group")),
                    "amount": round(float(item.get("amount") or 0.0), 2),
                    "receipt_type": "",
                    "receipt_number": None,
                }
            )
        elif tx_type == "expense":
            cash_out_rows.append(
                {
                    "source": "transaction",
                    "reference_id": f"TXN-{item['transaction_id']}",
                    "event_time": item.get("recorded_at"),
                    "description": item.get("description") or transaction_group_label(item.get("transaction_group")),
                    "expense_date": normalize_iso_date(item.get("recorded_at")),
                    "amount": round(float(item.get("amount") or 0.0), 2),
                }
            )

    cash_in_total = round(sum(float(item.get("amount") or 0.0) for item in cash_in_rows), 2)
    cash_out_total = round(sum(float(item.get("amount") or 0.0) for item in cash_out_rows), 2)
    return {
        "date_from": start_date,
        "date_to": end_date,
        "range_label": start_date if start_date == end_date else f"{start_date} to {end_date}",
        "cash_in_rows": cash_in_rows,
        "cash_out_rows": cash_out_rows,
        "cash_in_total": cash_in_total,
        "cash_out_total": cash_out_total,
        "net_total": round(cash_in_total - cash_out_total, 2),
    }


def latest_member_document_of_type(
    grouped_docs,
    document_type,
    accepted_statuses=None,
    package_reference_no=None,
):
    rows = grouped_docs.get(normalize_document_category(document_type), [])
    if not rows:
        return None
    normalized_reference = normalize_package_reference_no(package_reference_no)
    if normalized_reference:
        rows = [
            row
            for row in rows
            if normalize_package_reference_no(row.get("package_reference_no"))
            == normalized_reference
        ]
        if not rows:
            return None
    if accepted_statuses:
        accepted = {
            str(status).strip().lower()
            for status in accepted_statuses
            if str(status).strip()
        }
        for row in rows:
            row_status = str(row.get("status") or "").strip().lower()
            if row_status in accepted:
                return row
        return None
    return rows[0]


def required_rental_document_type_for_item(item_name=None, category=None):
    normalized_category = normalize_document_category(category)
    normalized_name = str(item_name or "").strip().lower()
    if normalized_category == "parking" or "parking" in normalized_name:
        return "parking_rental"
    if normalized_category == "clubhouse" or "clubhouse" in normalized_name:
        return "clubhouse_rental"
    if normalized_category in {"basketball_court", "basketball"} or "basketball" in normalized_name:
        return "basketball_court_rental"
    if "table" in normalized_name or "chair" in normalized_name:
        return "tables_chairs_rental"
    return None


def latest_member_document_with_form_data(
    db,
    member_id,
    document_type,
    *,
    accepted_statuses=None,
    package_reference_no=None,
):
    grouped_docs = load_member_documents_by_type(db, member_id)
    document = latest_member_document_of_type(
        grouped_docs,
        document_type,
        accepted_statuses=accepted_statuses,
        package_reference_no=package_reference_no,
    )
    if not document:
        return None, {}
    form_data = load_document_form_data_record(db, document.get("document_id")) or {}
    field_values = form_data.get("field_values") or {}
    if not isinstance(field_values, dict):
        field_values = {}
    return document, field_values


def guest_list_entries_from_form_values(field_values):
    return split_form_builder_lines((field_values or {}).get("guest_list_names"), max_items=100)


def find_related_annex_guest_list(db, member_id, related_form_type=None, use_date=None):
    document, field_values = latest_member_document_with_form_data(
        db,
        member_id,
        "annex_a_guest_list",
        accepted_statuses={"approved", "pending"},
    )
    if not document:
        return None, {}
    normalized_related_type = normalize_document_category((field_values or {}).get("related_form_type"))
    target_related_type = normalize_document_category(related_form_type)
    if target_related_type and normalized_related_type != target_related_type:
        return None, {}
    target_use_date = normalize_iso_date(use_date)
    annex_use_date = normalize_iso_date((field_values or {}).get("date_of_use"))
    if target_use_date and annex_use_date and annex_use_date != target_use_date:
        return None, {}
    return document, field_values


def parking_entitlement_check(member_record, vehicle_type, vehicle_count):
    normalized_type = normalize_parking_unit_type((member_record or {}).get("unit_type"))
    if not normalized_type:
        return {
            "allowed": False,
            "message": "Set the member's unit type first so parking entitlement can be checked.",
            "max_allowed": 0,
        }
    limits = parking_unit_type_limits(normalized_type)
    max_allowed = int(limits.get(vehicle_type) or 0)
    if max_allowed <= 0:
        return {
            "allowed": False,
            "message": f"{parking_unit_type_label(normalized_type) or 'This unit'} is not configured for {vehicle_type} parking requests.",
            "max_allowed": 0,
        }
    if vehicle_count > max_allowed:
        return {
            "allowed": False,
            "message": f"{parking_unit_type_label(normalized_type)} allows up to {max_allowed} {vehicle_type}(s) only.",
            "max_allowed": max_allowed,
        }
    return {
        "allowed": True,
        "message": f"{parking_unit_type_label(normalized_type)} allows up to {max_allowed} {vehicle_type}(s).",
        "max_allowed": max_allowed,
    }


def find_rental_schedule_conflict(db, *, item_id=None, category=None, rental_start=None, rental_end=None):
    if not rental_start or not rental_end:
        return None
    rows = db.execute(
        "SELECT ro.order_id, ro.item_id, ro.member_id, ro.status, ro.rental_start, ro.rental_end, "
        "ri.item_name, ri.category, m.full_name, m.house_number "
        "FROM rental_orders ro "
        "LEFT JOIN rentable_items ri ON ri.item_id = ro.item_id "
        "LEFT JOIN members m ON m.member_id = ro.member_id "
        "WHERE ro.status != 'cancelled' AND ro.rental_start IS NOT NULL AND ro.rental_end IS NOT NULL "
        "ORDER BY datetime(ro.created_at) DESC, ro.order_id DESC"
    ).fetchall()
    target_item_id = parse_int(item_id, default=None, minimum=1)
    target_category = normalize_document_category(category)
    for row in rows:
        row_item_id = parse_int(row.get("item_id"), default=None, minimum=1)
        row_category = normalize_document_category(row.get("category"))
        if target_item_id and row_item_id and row_item_id != target_item_id and row_category != target_category:
            continue
        existing_start = parse_sql_datetime(row.get("rental_start"))
        existing_end = parse_sql_datetime(row.get("rental_end"))
        if not existing_start or not existing_end:
            continue
        if rental_start < existing_end and rental_end > existing_start:
            return dict(row)
    return None


def build_rental_requirement_status(db, member_id, *, item_row=None):
    required_doc_type = required_rental_document_type_for_item(
        (item_row or {}).get("item_name"),
        (item_row or {}).get("category"),
    )
    default_term = default_rental_term_for_item(
        (item_row or {}).get("item_name"),
        (item_row or {}).get("category"),
    )
    if not required_doc_type:
        return {
            "document_required": False,
            "required_document_type": None,
            "required_document_label": None,
            "document_status": None,
            "document_id": None,
            "can_create_order": True,
            "default_rental_term": default_term,
            "message": "No HOA PDF form is required for this rental item.",
        }

    required_label = document_type_label(required_doc_type)
    target_member_id = parse_int(member_id, default=None, minimum=1)
    if not target_member_id:
        return {
            "document_required": True,
            "required_document_type": required_doc_type,
            "required_document_label": required_label,
            "document_status": None,
            "document_id": None,
            "can_create_order": False,
            "default_rental_term": default_term,
            "message": f"Member ID is required so the dashboard can verify the {required_label}.",
        }

    grouped_docs = load_member_documents_by_type(db, target_member_id)
    latest_doc = latest_member_document_of_type(
        grouped_docs,
        required_doc_type,
        accepted_statuses={"approved", "pending"},
    )
    if latest_doc is None:
        latest_doc = latest_member_document_of_type(grouped_docs, required_doc_type)

    if not latest_doc:
        return {
            "document_required": True,
            "required_document_type": required_doc_type,
            "required_document_label": required_label,
            "document_status": None,
            "document_id": None,
            "can_create_order": False,
            "default_rental_term": default_term,
            "message": f"{required_label} must be uploaded for this member before creating the rental order.",
        }

    latest_status = str(latest_doc.get("status") or "").strip().lower() or None
    form_data = load_document_form_data_record(db, latest_doc.get("document_id")) or {}
    form_values = form_data.get("field_values") or {}
    if not isinstance(form_values, dict):
        form_values = {}
    if latest_status == "rejected":
        return {
            "document_required": True,
            "required_document_type": required_doc_type,
            "required_document_label": required_label,
            "document_status": latest_status,
            "document_id": int(latest_doc["document_id"]),
            "form_values": form_values,
            "can_create_order": False,
            "default_rental_term": default_term,
            "message": f"The latest {required_label} was rejected. Upload a new form for this member.",
        }

    guidance = rental_rule_guidance(required_doc_type)
    usage_note = ""
    if guidance.get("rate_note"):
        usage_note += f" {guidance['rate_note']}"
    if guidance.get("usage_note"):
        usage_note += str(guidance["usage_note"])

    return {
        "document_required": True,
        "required_document_type": required_doc_type,
        "required_document_label": required_label,
        "document_status": latest_status,
        "document_id": int(latest_doc["document_id"]),
        "form_values": form_values,
        "can_create_order": True,
        "default_rental_term": default_term,
        "message": (
            f"{required_label} is on file and pending review.{usage_note}"
            if latest_status == "pending"
            else f"{required_label} is approved and on file.{usage_note}"
        ),
    }


def build_pending_work_permit_package_rows(db, limit=20):
    rows = db.execute(
        "SELECT "
        "  d.document_id, d.member_id, d.file_name, d.file_type, d.status, d.uploaded_at, "
        "  m.full_name AS member_name, m.house_number, m.email "
        "FROM documents d "
        "LEFT JOIN members m ON m.member_id = d.member_id "
        "WHERE d.status = 'pending' "
        "ORDER BY datetime(d.uploaded_at) DESC, d.document_id DESC "
        "LIMIT 300"
    ).fetchall()
    payload = []
    seen_packages = set()
    for row in rows:
        if normalize_document_category(row["file_type"]) != "work_permit":
            continue
        package_status = build_work_permit_rule_status(
            db, row["member_id"], current_document_id=row["document_id"]
        )
        package_key = (
            parse_int(row["member_id"], default=None, minimum=1),
            package_status.get("package_reference_no") or int(row["document_id"]),
        )
        if package_key in seen_packages:
            continue
        seen_packages.add(package_key)
        payload.append(
            {
                "document_id": int(row["document_id"]),
                "member_id": parse_int(row["member_id"], default=None, minimum=1),
                "package_reference_no": package_status.get("package_reference_no"),
                "file_name": row["file_name"],
                "uploaded_at": row["uploaded_at"],
                "member_name": row["member_name"],
                "house_number": row["house_number"],
                "email": row["email"],
                "ready_for_approval": bool(package_status["ready_for_approval"]),
                "missing_requirement_labels": package_status["missing_approved_requirements"],
                "required_documents": package_status["required_documents"],
                "document_statuses": package_status.get("document_statuses", {}),
                "delivery_ready": bool(package_status.get("delivery_ready")),
                "processing": package_status.get("processing"),
            }
        )
        if len(payload) >= limit:
            break
    return payload


def build_eligible_work_permit_delivery_rows(db, limit=50):
    rows = db.execute(
        "SELECT "
        "  d.document_id, d.member_id, d.file_name, d.file_type, d.status, d.uploaded_at, "
        "  m.full_name AS member_name, m.house_number, m.email "
        "FROM documents d "
        "LEFT JOIN members m ON m.member_id = d.member_id "
        "WHERE d.status = 'approved' "
        "ORDER BY datetime(d.uploaded_at) DESC, d.document_id DESC "
        "LIMIT 300"
    ).fetchall()
    delivery_map = {
        int(row["document_id"]): dict(row)
        for row in db.execute(
            "SELECT "
            "  document_id, "
            "  COUNT(*) AS delivery_count, "
            "  MAX(COALESCE(sent_at, created_at)) AS last_delivery_at "
            "FROM permit_deliveries "
            "GROUP BY document_id"
        ).fetchall()
    }
    payload = []
    seen_packages = set()
    for row in rows:
        if normalize_document_category(row["file_type"]) != "work_permit":
            continue
        document_id = int(row["document_id"])
        package_status = build_work_permit_rule_status(
            db, row["member_id"], current_document_id=document_id
        )
        if not package_status.get("delivery_ready"):
            continue
        package_key = (
            parse_int(row["member_id"], default=None, minimum=1),
            package_status.get("package_reference_no") or document_id,
        )
        if package_key in seen_packages:
            continue
        seen_packages.add(package_key)
        delivery = delivery_map.get(document_id, {})
        payload.append(
            {
                "document_id": document_id,
                "member_id": parse_int(row["member_id"], default=None, minimum=1),
                "package_reference_no": package_status.get("package_reference_no"),
                "file_name": row["file_name"],
                "uploaded_at": row["uploaded_at"],
                "member_name": row["member_name"],
                "house_number": row["house_number"],
                "email": row["email"],
                "delivery_count": int(delivery.get("delivery_count") or 0),
                "last_delivery_at": delivery.get("last_delivery_at"),
                "required_documents": package_status.get("required_documents", []),
            }
        )
        if len(payload) >= limit:
            break
    return payload


def build_member_document_rule_profile(db, member_id, *, item_id=None):
    target_member_id = parse_int(member_id, default=None, minimum=1)
    if not target_member_id:
        return None
    member = db.execute(
        "SELECT member_id, full_name, house_number, email, status "
        "FROM members WHERE member_id = ?",
        (target_member_id,),
    ).fetchone()
    if not member:
        return None

    grouped_docs = load_member_documents_by_type(db, target_member_id)
    rental_form_statuses = []
    for doc_type in sorted(RENTAL_FORM_TYPES):
        latest_doc = latest_member_document_of_type(
            grouped_docs,
            doc_type,
            accepted_statuses={"approved", "pending"},
        )
        if latest_doc is None:
            latest_doc = latest_member_document_of_type(grouped_docs, doc_type)
        rental_form_statuses.append(
            {
                "document_type": doc_type,
                "label": document_type_label(doc_type),
                "document_id": int(latest_doc["document_id"]) if latest_doc else None,
                "status": (str(latest_doc.get("status") or "").strip().lower() or None)
                if latest_doc
                else None,
                "uploaded_at": latest_doc.get("uploaded_at") if latest_doc else None,
                "on_file": bool(latest_doc)
                and str(latest_doc.get("status") or "").strip().lower() != "rejected",
            }
        )

    selected_rental_requirement = None
    if item_id is not None:
        rental_item = db.execute(
            "SELECT item_id, item_name, category, unit_price, COALESCE(is_active, 1) AS is_active "
            "FROM rentable_items WHERE item_id = ?",
            (item_id,),
        ).fetchone()
        if rental_item:
            selected_rental_requirement = {
                "item_id": int(rental_item["item_id"]),
                "item_name": rental_item["item_name"],
                "category": rental_item["category"],
                **build_rental_requirement_status(db, target_member_id, item_row=dict(rental_item)),
            }

    work_permit_package = build_work_permit_rule_status(db, target_member_id)
    latest_permit = latest_member_document_of_type(
        grouped_docs,
        "work_permit",
        accepted_statuses={"approved", "pending"},
    )
    latest_release = latest_member_document_of_type(
        grouped_docs,
        CONSTRUCTION_RELEASE_TYPE,
        accepted_statuses={"approved", "pending"},
    )
    release_due = False
    if latest_permit and str(latest_permit.get("status") or "").strip().lower() == "approved":
        permit_stamp = str(latest_permit.get("uploaded_at") or "")
        release_stamp = str((latest_release or {}).get("uploaded_at") or "")
        release_due = not latest_release or release_stamp < permit_stamp

    return {
        "member": dict(member),
        "work_permit_package": work_permit_package,
        "construction_release_due": release_due,
        "rental_form_statuses": rental_form_statuses,
        "selected_rental_requirement": selected_rental_requirement,
    }


def build_document_rule_summary(db):
    pending_work_permits = db.execute(
        "SELECT document_id, member_id, file_type, status FROM documents "
        "WHERE status = 'pending' "
        "ORDER BY datetime(uploaded_at) DESC, document_id DESC"
    ).fetchall()
    blocked = 0
    ready = 0
    for row in pending_work_permits:
        if normalize_document_category(row["file_type"]) != "work_permit":
            continue
        package_status = build_work_permit_rule_status(
            db, row["member_id"], current_document_id=row["document_id"]
        )
        if package_status["ready_for_approval"]:
            ready += 1
        else:
            blocked += 1

    due_rows = build_construction_release_due_rows(db)
    bond_monitoring = build_construction_bond_monitoring(db)
    return {
        "work_permit_requirements": [
            document_type_label(item) for item in WORK_PERMIT_REQUIRED_TYPES
        ],
        "pending_work_permit_ready": ready,
        "pending_work_permit_blocked": blocked,
        "construction_release_due_count": len(due_rows),
        "construction_release_due_members": due_rows,
        "permit_monitoring": bond_monitoring,
        "parking_rates": PARKING_RENTAL_RATES,
        "clubhouse_rate": CLUBHOUSE_BASE_RATE,
        "clubhouse_extra_hour_rate": CLUBHOUSE_ADDITIONAL_HOURLY_RATE,
        "clubhouse_cash_bond": CLUBHOUSE_CASH_BOND,
        "basketball_rate": BASKETBALL_BASE_RATE,
        "tables_rate": FIXED_RENTAL_ITEM_RATES["tables"],
        "chairs_rate": FIXED_RENTAL_ITEM_RATES["chairs"],
    }


def build_documents_summary_payload(db):
    total = db.execute("SELECT COUNT(*) AS count FROM documents").fetchone()["count"]
    pending = db.execute(
        "SELECT COUNT(*) AS count FROM documents WHERE status = 'pending'"
    ).fetchone()["count"]
    approved = db.execute(
        "SELECT COUNT(*) AS count FROM documents WHERE status = 'approved'"
    ).fetchone()["count"]
    rejected = db.execute(
        "SELECT COUNT(*) AS count FROM documents WHERE status = 'rejected'"
    ).fetchone()["count"]
    uploaded_this_month = db.execute(
        "SELECT COUNT(*) AS count FROM documents "
        "WHERE strftime('%Y-%m', uploaded_at) = strftime('%Y-%m', 'now')"
    ).fetchone()["count"]
    file_type_buckets = db.execute(
        "SELECT COUNT(DISTINCT LOWER(COALESCE(file_type, 'unknown'))) AS count FROM documents"
    ).fetchone()["count"]
    return {
        "total_documents": total,
        "pending_documents": pending,
        "approved_documents": approved,
        "rejected_documents": rejected,
        "uploaded_this_month": uploaded_this_month,
        "file_type_categories": file_type_buckets,
        **build_document_rule_summary(db),
    }


def build_document_rules_payload(db, limit=20):
    return {
        "summary": build_documents_summary_payload(db),
        "templates": document_template_payloads(),
        "work_permit_packages": build_pending_work_permit_package_rows(db, limit=limit),
        "construction_release_due": build_construction_release_due_rows(db, limit=limit),
        "eligible_work_permits": build_eligible_work_permit_delivery_rows(db, limit=limit),
        "rental_rules": {
            "required_forms": [
                {
                    "document_type": "parking_rental",
                    "label": document_type_label("parking_rental"),
                    "items": ["Parking Rental"],
                    "terms": ["daily", "monthly"],
                    "rate_note": RENTAL_RULE_GUIDANCE["parking_rental"]["rate_note"],
                    "usage_note": RENTAL_RULE_GUIDANCE["parking_rental"]["usage_note"].strip(),
                },
                {
                    "document_type": "clubhouse_rental",
                    "label": document_type_label("clubhouse_rental"),
                    "items": ["Clubhouse Rental"],
                    "terms": ["event"],
                    "rate_note": RENTAL_RULE_GUIDANCE["clubhouse_rental"]["rate_note"],
                    "usage_note": RENTAL_RULE_GUIDANCE["clubhouse_rental"]["usage_note"].strip(),
                },
                {
                    "document_type": "basketball_court_rental",
                    "label": document_type_label("basketball_court_rental"),
                    "items": ["Basketball Court Rental"],
                    "terms": ["event"],
                    "rate_note": RENTAL_RULE_GUIDANCE["basketball_court_rental"]["rate_note"],
                    "usage_note": RENTAL_RULE_GUIDANCE["basketball_court_rental"]["usage_note"].strip(),
                },
            ],
            "parking_rates": PARKING_RENTAL_RATES,
            "clubhouse_rate": CLUBHOUSE_BASE_RATE,
            "clubhouse_extra_hour_rate": CLUBHOUSE_ADDITIONAL_HOURLY_RATE,
            "clubhouse_cash_bond": CLUBHOUSE_CASH_BOND,
            "basketball_rate": BASKETBALL_BASE_RATE,
            "tables_rate": FIXED_RENTAL_ITEM_RATES["tables"],
            "chairs_rate": FIXED_RENTAL_ITEM_RATES["chairs"],
        },
    }


def enrich_document_record(db, row):
    document = dict(row)
    normalized_type = normalize_document_category(document.get("file_type"))
    document["file_type"] = normalized_type
    document["file_type_label"] = document_type_label(normalized_type)
    document["document_group"] = document_group_for_type(normalized_type)
    document["rule_note"] = document_rule_note(normalized_type)
    document["package_reference_no"] = None
    if normalized_type in WORK_PERMIT_REQUIRED_TYPES:
        form_data = load_document_form_data_record(db, document.get("document_id"))
        document["package_reference_no"] = normalize_package_reference_no(
            (form_data or {}).get("package_reference_no")
        )
    if normalized_type in WORK_PERMIT_REQUIRED_TYPES:
        package_status = build_work_permit_rule_status(
            db, document.get("member_id"), current_document_id=document.get("document_id")
        )
        document_statuses = package_status.get("document_statuses", {})
        current_status = document_statuses.get(
            normalized_type,
            {
                "ready_for_approval": package_status.get("ready_for_approval"),
                "missing_labels": package_status.get("missing_approved_requirements", []),
            },
        )
        document["approval_ready"] = bool(current_status.get("ready_for_approval"))
        document["missing_requirement_labels"] = current_status.get("missing_labels") or []
        document["required_documents"] = package_status["required_documents"]
        document["package_reference_no"] = package_status.get("package_reference_no")
    else:
        document["approval_ready"] = True
        document["missing_requirement_labels"] = []
        document["required_documents"] = []
    return document


def parse_member_id(value):
    if value in (None, "", "null"):
        return None
    return parse_int(value, default=None, minimum=1)


def parse_member_status(value):
    status = str(value or "").strip().lower()
    if status in {"active", "inactive"}:
        return status
    return None


def resolve_document_path(stored_path):
    raw = str(stored_path or "").strip()
    if not raw:
        return None
    path = Path(raw)
    if not path.is_absolute():
        path = (BASE_DIR / path).resolve()
        if not path.exists():
            legacy_raw = raw.replace("\\", "/")
            legacy_prefix = "Application/uploads/"
            if legacy_raw.startswith(legacy_prefix):
                migrated_path = (BASE_DIR / legacy_raw.removeprefix("Application/")).resolve()
                if migrated_path.exists():
                    return migrated_path
    else:
        path = path.resolve()
    return path


def resolve_document_upload_dir():
    upload_dir = Path(app.config["HOA_DOCUMENT_UPLOAD_DIR"]).expanduser()
    if not upload_dir.is_absolute():
        upload_dir = (BASE_DIR / upload_dir).resolve()
    else:
        upload_dir = upload_dir.resolve()
    return upload_dir


def serialize_audit_value(value):
    if value is None:
        return None
    if isinstance(value, str):
        return value
    return json.dumps(value, ensure_ascii=True, default=str)


def deserialize_audit_value(value):
    if value is None:
        return None
    raw = str(value).strip()
    if not raw:
        return None
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return raw


def log_audit(
    action_type,
    table_name,
    record_id=None,
    old_value=None,
    new_value=None,
    admin_id=None,
):
    db = get_db()
    db.execute(
        "INSERT INTO audit_trail (admin_id, action_type, table_name, record_id, old_value, new_value) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (
            admin_id,
            action_type,
            table_name,
            record_id,
            serialize_audit_value(old_value),
            serialize_audit_value(new_value),
        ),
    )


def parse_float(value, default=None, minimum=None):
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        return default
    if minimum is not None and parsed < minimum:
        return default
    return parsed


def get_setting_value(key, default=None):
    db = get_db()
    row = db.execute(
        "SELECT setting_value FROM app_settings WHERE setting_key = ?",
        (str(key),),
    ).fetchone()
    if not row:
        return default
    return row["setting_value"]


def set_setting_value(key, value):
    db = get_db()
    db.execute(
        "INSERT INTO app_settings (setting_key, setting_value, updated_at) "
        "VALUES (?, ?, datetime('now')) "
        "ON CONFLICT(setting_key) DO UPDATE SET setting_value = excluded.setting_value, updated_at = datetime('now')",
        (str(key), str(value)),
    )


def get_settings_snapshot():
    db = get_db()
    rows = db.execute(
        "SELECT setting_key, setting_value FROM app_settings ORDER BY setting_key ASC"
    ).fetchall()
    return {row["setting_key"]: row["setting_value"] for row in rows}


def settings_bool(key, fallback=False):
    return parse_bool(get_setting_value(key, "1" if fallback else "0"), default=fallback)


def current_time_sql():
    return utc_now().strftime("%Y-%m-%d %H:%M:%S")


def parse_sql_datetime(value):
    if not value:
        return None
    raw = str(value).strip()
    for fmt in (
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%d %H:%M",
        "%Y-%m-%dT%H:%M",
    ):
        try:
            return datetime.strptime(raw, fmt)
        except ValueError:
            continue
    return None


def get_client_ip():
    def parse_ip(value):
        candidate = str(value or "").split(",")[0].strip()
        if not candidate:
            return None
        try:
            return str(ip_address(candidate))
        except ValueError:
            return None

    if bool(app.config.get("HOA_TRUST_X_FORWARDED_FOR", False)):
        forwarded_ip = parse_ip(request.headers.get("X-Forwarded-For", ""))
        if forwarded_ip:
            return forwarded_ip

    remote_ip = parse_ip(request.remote_addr)
    return remote_ip or "unknown"


def normalize_rfid_uid(value):
    return str(value or "").strip().upper()


def validate_rfid_ingest_key(*, require_configured=True):
    expected = str(app.config.get("HOA_RFID_INGEST_KEY", "")).strip()
    if not expected:
        return not require_configured
    provided = str(request.headers.get("X-RFID-API-Key") or "").strip()
    return provided == expected


def local_rfid_reader_enabled():
    return bool(app.config.get("HOA_LOCAL_RFID_READER_ENABLED", False))


def serialize_local_rfid_reader_device(device):
    if not device:
        return None
    return {
        "path": getattr(device, "path", None),
        "vendor_id": getattr(device, "vendor_id", None),
        "product_id": getattr(device, "product_id", None),
        "manufacturer": getattr(device, "manufacturer", None),
        "product": getattr(device, "product", None),
        "serial_number": getattr(device, "serial_number", None),
        "usage_page": getattr(device, "usage_page", None),
        "usage": getattr(device, "usage", None),
        "input_report_length": getattr(device, "input_report_length", None),
        "output_report_length": getattr(device, "output_report_length", None),
    }


def local_rfid_reader_status_payload(*, device=None, message=None):
    enabled = local_rfid_reader_enabled()
    supported = bool(LOCAL_RFID_READER_SUPPORTED and RFIDReader is not None)
    connected = bool(device)
    default_message = (
        "Connected to the local RFID reader."
        if connected
        else "No compatible local RFID reader was detected on this PC."
    )
    if not enabled:
        default_message = "Local RFID reader integration is disabled."
    elif not supported:
        default_message = "Local RFID reader support is unavailable in this app environment."

    payload = {
        "enabled": enabled,
        "supported": supported,
        "connected": connected,
        "device": serialize_local_rfid_reader_device(device),
        "message": str(message or default_message),
    }
    if LOCAL_RFID_READER_IMPORT_ERROR and not supported:
        payload["details"] = LOCAL_RFID_READER_IMPORT_ERROR
    return payload


def build_local_rfid_reader():
    if not local_rfid_reader_enabled():
        raise RFIDReaderError("Local RFID reader integration is disabled.")
    if not LOCAL_RFID_READER_SUPPORTED or RFIDReader is None:
        raise RFIDReaderError(
            LOCAL_RFID_READER_IMPORT_ERROR
            or "Local RFID reader support is unavailable in this app environment."
        )
    return RFIDReader(
        vendor_id=env_int(
            "HOA_LOCAL_RFID_READER_VENDOR_ID",
            app.config.get(
                "HOA_LOCAL_RFID_READER_VENDOR_ID",
                DEFAULT_LOCAL_RFID_READER_VENDOR_ID,
            ),
            minimum=0,
            maximum=0xFFFF,
        ),
        product_id=env_int(
            "HOA_LOCAL_RFID_READER_PRODUCT_ID",
            app.config.get(
                "HOA_LOCAL_RFID_READER_PRODUCT_ID",
                DEFAULT_LOCAL_RFID_READER_PRODUCT_ID,
            ),
            minimum=0,
            maximum=0xFFFF,
        ),
        read_timeout_ms=parse_int(
            app.config.get("HOA_LOCAL_RFID_READER_READ_TIMEOUT_MS"),
            default=300,
            minimum=50,
            maximum=5000,
        ),
        write_timeout_ms=parse_int(
            app.config.get("HOA_LOCAL_RFID_READER_WRITE_TIMEOUT_MS"),
            default=1000,
            minimum=100,
            maximum=5000,
        ),
    )


def get_local_rfid_reader_status():
    if not local_rfid_reader_enabled():
        return local_rfid_reader_status_payload()
    if not LOCAL_RFID_READER_SUPPORTED or RFIDReader is None:
        return local_rfid_reader_status_payload()
    try:
        device = build_local_rfid_reader().find_device()
    except Exception as exc:
        return local_rfid_reader_status_payload(message=f"Local RFID reader error: {exc}")
    return local_rfid_reader_status_payload(device=device)


def read_local_rfid_reader_until_card():
    reader = build_local_rfid_reader()
    wait_ms = parse_int(
        app.config.get("HOA_LOCAL_RFID_CAPTURE_WAIT_MS"),
        default=2500,
        minimum=500,
        maximum=15000,
    )
    retry_interval_ms = parse_int(
        app.config.get("HOA_LOCAL_RFID_CAPTURE_RETRY_INTERVAL_MS"),
        default=120,
        minimum=25,
        maximum=2000,
    )
    deadline = time.monotonic() + (wait_ms / 1000.0)
    last_result = None
    while True:
        last_result = reader.poll()
        if last_result.uid:
            return last_result
        if time.monotonic() >= deadline:
            return last_result
        time.sleep(max(retry_interval_ms, 0) / 1000.0)


def read_local_rfid_reader_response_payload(result, *, message=None):
    device = result.device if getattr(result, "device", None) else None
    return {
        "captured": bool(result.uid),
        "rfid_uid": result.uid,
        "message": str(
            message
            or (
                "RFID card captured from the connected local reader."
                if result.uid
                else "No card was detected on the connected local reader."
            )
        ),
        "reader_status": local_rfid_reader_status_payload(
            device=device,
            message="Connected to the local RFID reader.",
        ),
        "read_summary": result.summary,
        "status_label": result.status_label,
        "status_word_hex": result.status_word_hex,
        "target_count": result.target_count,
        "read_hex": result.read_hex,
        "payload_hex": result.payload_hex,
    }


def resolve_access_type_for_uid(db, uid, requested_access_type):
    normalized = str(requested_access_type or "").strip().lower()
    if normalized in VALID_ACCESS_TYPES:
        return normalized, None
    if normalized not in {"", "auto"}:
        return None, "Invalid access_type. Use 'entry', 'exit', or 'auto'."

    last_row = db.execute(
        "SELECT access_type FROM access_logs WHERE rfid_uid = ? "
        "ORDER BY datetime(access_time) DESC, log_id DESC LIMIT 1",
        (uid,),
    ).fetchone()
    if not last_row:
        return "entry", None

    last_type = str(last_row["access_type"] or "").strip().lower()
    if last_type == "entry":
        return "exit", None
    return "entry", None


def should_ignore_duplicate_scan(db, uid, access_type):
    debounce_seconds = parse_int(
        app.config.get("HOA_RFID_DEBOUNCE_SECONDS"),
        default=3,
        minimum=0,
        maximum=60,
    )
    if debounce_seconds <= 0:
        return False, None

    last_row = db.execute(
        "SELECT log_id, access_time FROM access_logs "
        "WHERE rfid_uid = ? AND access_type = ? "
        "ORDER BY datetime(access_time) DESC, log_id DESC LIMIT 1",
        (uid, access_type),
    ).fetchone()
    if not last_row:
        return False, None

    last_seen = parse_sql_datetime(last_row["access_time"])
    if not last_seen:
        return False, None
    elapsed = (utc_now() - last_seen).total_seconds()
    if elapsed < debounce_seconds:
        return True, int(last_row["log_id"])
    return False, None


def ingest_rfid_event(
    *,
    uid,
    requested_access_type="auto",
    source="ingest",
    reader_id=None,
    allow_unknown=True,
    audit_admin_id=None,
):
    normalized_uid = normalize_rfid_uid(uid)
    if not normalized_uid:
        return None, "rfid_uid is required.", 400

    db = get_db()
    access_type, access_error = resolve_access_type_for_uid(
        db, normalized_uid, requested_access_type
    )
    if access_error:
        return None, access_error, 400

    duplicate, duplicate_log_id = should_ignore_duplicate_scan(
        db, normalized_uid, access_type
    )
    if duplicate:
        enrollment_session = attach_scan_to_pending_rfid_enrollment_session(
            db,
            normalized_uid,
            source=source,
            reader_id=reader_id,
        )
        if enrollment_session:
            db.commit()
        return (
            {
                "log_id": duplicate_log_id,
                "rfid_uid": normalized_uid,
                "access_type": access_type,
                "source": source,
                "reader_id": str(reader_id or "").strip() or None,
                "recognized": None,
                "granted": None,
                "member": None,
                "result": "ignored",
                "reason": "Duplicate scan ignored by debounce window.",
                "duplicate_ignored": True,
                "event_time": current_time_sql(),
                "enrollment_captured": bool(enrollment_session),
            },
            None,
            200,
        )

    card_row = db.execute(
        "SELECT "
        "  rc.card_id, rc.member_id, rc.rfid_uid, "
        "  m.full_name, m.house_number, COALESCE(m.status, 'active') AS member_status "
        "FROM rfid_cards rc "
        "LEFT JOIN members m ON m.member_id = rc.member_id "
        "WHERE rc.rfid_uid = ?",
        (normalized_uid,),
    ).fetchone()
    recognized = card_row is not None
    member_status = (
        str(card_row["member_status"]).strip().lower() if recognized else "unknown"
    )
    granted = bool(recognized and member_status == "active")

    if not recognized and not allow_unknown:
        return None, "Card not registered.", 404

    member_id = int(card_row["member_id"]) if recognized and card_row["member_id"] else None
    cursor = db.execute(
        "INSERT INTO access_logs (member_id, rfid_uid, access_type) VALUES (?, ?, ?)",
        (member_id, normalized_uid, access_type),
    )
    log_id = cursor.lastrowid

    if granted:
        result = "granted"
        reason = "Access granted."
    elif recognized:
        result = "denied"
        reason = "Access denied: member is inactive."
    else:
        result = "denied"
        reason = "Access denied: card not registered."

    payload = {
        "log_id": log_id,
        "rfid_uid": normalized_uid,
        "access_type": access_type,
        "source": source,
        "reader_id": str(reader_id or "").strip() or None,
        "recognized": recognized,
        "granted": granted,
        "member": (
            {
                "member_id": member_id,
                "full_name": card_row["full_name"],
                "house_number": card_row["house_number"],
                "status": member_status,
            }
            if recognized
            else None
        ),
        "result": result,
        "reason": reason,
        "duplicate_ignored": False,
        "event_time": current_time_sql(),
    }
    enrollment_session = attach_scan_to_pending_rfid_enrollment_session(
        db,
        normalized_uid,
        source=source,
        reader_id=reader_id,
    )
    payload["enrollment_captured"] = bool(enrollment_session)

    if not granted:
        log_audit(
            action_type="rfid_denied",
            table_name="access_logs",
            record_id=log_id,
            old_value=None,
            new_value=payload,
            admin_id=audit_admin_id,
        )
    db.commit()
    return payload, None, 200


def auth_throttle_config():
    max_attempts = parse_int(os.getenv("HOA_AUTH_MAX_ATTEMPTS"), default=5, minimum=3, maximum=20)
    lock_minutes = parse_int(os.getenv("HOA_AUTH_LOCK_MINUTES"), default=15, minimum=1, maximum=240)
    return max_attempts, lock_minutes


def auth_login_identifier(username):
    normalized_username = str(username or "").strip().lower()
    return f"{normalized_username}|{get_client_ip()}"


def get_login_attempt(identifier):
    db = get_db()
    return db.execute(
        "SELECT identifier, failed_count, locked_until FROM auth_login_attempts WHERE identifier = ?",
        (identifier,),
    ).fetchone()


def clear_login_attempt(identifier):
    db = get_db()
    db.execute("DELETE FROM auth_login_attempts WHERE identifier = ?", (identifier,))


def register_login_failure(identifier):
    db = get_db()
    max_attempts, lock_minutes = auth_throttle_config()
    row = get_login_attempt(identifier)
    failed_count = int(row["failed_count"] or 0) + 1 if row else 1
    lock_until = None
    if failed_count >= max_attempts:
        lock_until = utc_now() + timedelta(minutes=lock_minutes)
    db.execute(
        "INSERT INTO auth_login_attempts (identifier, failed_count, locked_until, last_failed_at, updated_at) "
        "VALUES (?, ?, ?, datetime('now'), datetime('now')) "
        "ON CONFLICT(identifier) DO UPDATE SET "
        "failed_count = excluded.failed_count, "
        "locked_until = excluded.locked_until, "
        "last_failed_at = datetime('now'), "
        "updated_at = datetime('now')",
        (
            identifier,
            failed_count,
            lock_until.strftime("%Y-%m-%d %H:%M:%S") if lock_until else None,
        ),
    )
    return failed_count, lock_until


def login_is_locked(identifier):
    row = get_login_attempt(identifier)
    if not row:
        return False, None
    lock_until = parse_sql_datetime(row["locked_until"])
    if not lock_until:
        return False, None
    if utc_now() >= lock_until:
        clear_login_attempt(identifier)
        return False, None
    return True, lock_until


def rfid_enrollment_session_select_sql():
    return (
        "SELECT "
        "  res.enrollment_id, res.requested_by, res.status, res.requested_at, res.expires_at, "
        "  res.scanned_rfid_uid, res.scan_source, res.scan_reader_id, res.scanned_at, "
        "  res.assigned_target_type, res.assigned_target_id, res.assigned_at, "
        "  a.full_name AS requested_by_name, a.username AS requested_by_username "
        "FROM rfid_enrollment_sessions res "
        "LEFT JOIN admins a ON a.admin_id = res.requested_by "
    )


def serialize_rfid_enrollment_session(row):
    if not row:
        return None
    payload = dict(row)
    status = str(payload.get("status") or "").strip().lower()
    expires_at = parse_sql_datetime(payload.get("expires_at"))
    seconds_remaining = 0
    if status == "pending" and expires_at:
        seconds_remaining = max(int((expires_at - utc_now()).total_seconds()), 0)
    payload["seconds_remaining"] = seconds_remaining
    payload["has_scan"] = bool(str(payload.get("scanned_rfid_uid") or "").strip())
    return payload


def expire_pending_rfid_enrollment_sessions(db):
    db.execute(
        "UPDATE rfid_enrollment_sessions "
        "SET status = 'expired' "
        "WHERE status = 'pending' AND expires_at IS NOT NULL AND expires_at <= ?",
        (current_time_sql(),),
    )


def get_active_rfid_enrollment_session(db):
    expire_pending_rfid_enrollment_sessions(db)
    return db.execute(
        f"{rfid_enrollment_session_select_sql()} "
        "WHERE res.status = 'pending' "
        "ORDER BY res.requested_at DESC, res.enrollment_id DESC LIMIT 1"
    ).fetchone()


def get_pending_rfid_enrollment_session_for_admin(db, admin_id):
    admin_id = parse_int(admin_id, default=None, minimum=1)
    if not admin_id:
        return None
    expire_pending_rfid_enrollment_sessions(db)
    return db.execute(
        f"{rfid_enrollment_session_select_sql()} "
        "WHERE res.requested_by = ? AND res.status = 'pending' "
        "ORDER BY res.requested_at DESC, res.enrollment_id DESC LIMIT 1",
        (admin_id,),
    ).fetchone()


def get_latest_rfid_enrollment_session_for_admin(db, admin_id):
    admin_id = parse_int(admin_id, default=None, minimum=1)
    if not admin_id:
        return None
    expire_pending_rfid_enrollment_sessions(db)
    return db.execute(
        f"{rfid_enrollment_session_select_sql()} "
        "WHERE res.requested_by = ? "
        "ORDER BY res.requested_at DESC, res.enrollment_id DESC LIMIT 1",
        (admin_id,),
    ).fetchone()


def attach_scan_to_pending_rfid_enrollment_session(db, uid, source=None, reader_id=None):
    normalized_uid = normalize_rfid_uid(uid)
    if not normalized_uid:
        return None
    pending = get_active_rfid_enrollment_session(db)
    if not pending:
        return None
    scanned_at = current_time_sql()
    db.execute(
        "UPDATE rfid_enrollment_sessions "
        "SET status = 'completed', scanned_rfid_uid = ?, scan_source = ?, "
        "    scan_reader_id = ?, scanned_at = ? "
        "WHERE enrollment_id = ? AND status = 'pending'",
        (
            normalized_uid,
            str(source or "").strip() or None,
            str(reader_id or "").strip() or None,
            scanned_at,
            pending["enrollment_id"],
        ),
    )
    return db.execute(
        f"{rfid_enrollment_session_select_sql()} "
        "WHERE res.enrollment_id = ? LIMIT 1",
        (pending["enrollment_id"],),
    ).fetchone()


def assign_admin_rfid_card_record(
    *, admin_id, rfid_uid, replace_existing=False, actor_admin_id=None
):
    admin_id = parse_int(admin_id, default=None, minimum=1)
    if not admin_id:
        return None, "admin_id must be a positive integer.", 400

    uid = normalize_rfid_uid(rfid_uid)
    if not uid:
        return None, "rfid_uid is required.", 400

    db = get_db()
    admin_row = db.execute(
        "SELECT admin_id, full_name, username, role, COALESCE(is_active, 1) AS is_active "
        "FROM admins WHERE admin_id = ?",
        (admin_id,),
    ).fetchone()
    if not admin_row:
        return None, "Admin not found.", 404
    if not bool(admin_row["is_active"]):
        return None, "Cannot assign RFID card to deactivated admin.", 409

    existing_uid = db.execute(
        "SELECT card_id, admin_id FROM admin_rfid_cards "
        "WHERE rfid_uid = ? AND COALESCE(is_active, 1) = 1 "
        "ORDER BY datetime(issued_at) DESC, card_id DESC LIMIT 1",
        (uid,),
    ).fetchone()
    if existing_uid and int(existing_uid["admin_id"]) != admin_id:
        return None, "RFID UID is already assigned to another admin.", 409

    existing_admin = db.execute(
        "SELECT card_id, rfid_uid, pin_hash FROM admin_rfid_cards "
        "WHERE admin_id = ? AND COALESCE(is_active, 1) = 1 "
        "ORDER BY datetime(issued_at) DESC, card_id DESC LIMIT 1",
        (admin_id,),
    ).fetchone()
    pin_hash = None

    if (
        existing_admin
        and not replace_existing
        and normalize_rfid_uid(existing_admin["rfid_uid"]) != uid
    ):
        return (
            None,
            "Admin already has an RFID card. Set replace_existing=true to replace it.",
            409,
        )

    if existing_admin:
        db.execute(
            "UPDATE admin_rfid_cards "
            "SET rfid_uid = ?, pin_hash = ?, is_active = 1, issued_at = datetime('now') "
            "WHERE card_id = ?",
            (uid, None, existing_admin["card_id"]),
        )
        card_id = existing_admin["card_id"]
        action_type = "update"
        old_value = {
            "card_id": existing_admin["card_id"],
            "admin_id": admin_id,
            "rfid_uid": existing_admin["rfid_uid"],
        }
        status_code = 200
    else:
        cursor = db.execute(
            "INSERT INTO admin_rfid_cards (admin_id, rfid_uid, pin_hash, is_active) "
            "VALUES (?, ?, ?, 1)",
            (admin_id, uid, pin_hash),
        )
        card_id = cursor.lastrowid
        action_type = "create"
        old_value = None
        status_code = 201

    card = db.execute(
        "SELECT card_id, admin_id, rfid_uid, COALESCE(is_active, 1) AS is_active, issued_at "
        "FROM admin_rfid_cards WHERE card_id = ?",
        (card_id,),
    ).fetchone()
    log_audit(
        action_type=action_type,
        table_name="admin_rfid_cards",
        record_id=card_id,
        old_value=old_value,
        new_value={
            **dict(card),
            "has_pin": False,
        },
        admin_id=actor_admin_id,
    )
    return (
        {"message": "Admin RFID card assigned.", "card": dict(card)},
        None,
        status_code,
    )


def assign_member_rfid_card_record(
    *, member_id, rfid_uid, replace_existing=False, actor_admin_id=None
):
    member_id = parse_int(member_id, default=None, minimum=1)
    if not member_id:
        return None, "member_id must be a positive integer.", 400

    uid = normalize_rfid_uid(rfid_uid)
    if not uid:
        return None, "rfid_uid is required.", 400

    db = get_db()
    member = db.execute(
        "SELECT member_id FROM members WHERE member_id = ?",
        (member_id,),
    ).fetchone()
    if not member:
        return None, "Member not found.", 404

    uid_row = db.execute(
        "SELECT card_id, member_id FROM rfid_cards WHERE rfid_uid = ?",
        (uid,),
    ).fetchone()
    if uid_row and int(uid_row["member_id"]) != member_id:
        return None, "RFID UID is already assigned to another member.", 409

    existing_member_card = db.execute(
        "SELECT card_id, rfid_uid FROM rfid_cards WHERE member_id = ? "
        "ORDER BY datetime(issued_at) DESC, card_id DESC LIMIT 1",
        (member_id,),
    ).fetchone()

    if uid_row and int(uid_row["member_id"]) == member_id:
        card = db.execute(
            "SELECT card_id, member_id, rfid_uid, issued_at FROM rfid_cards WHERE card_id = ?",
            (uid_row["card_id"],),
        ).fetchone()
        return (
            {
                "message": "RFID card already assigned to this member.",
                "card": dict(card),
            },
            None,
            200,
        )

    if existing_member_card and not replace_existing:
        return (
            None,
            "Member already has an RFID card. Set replace_existing=true to replace it.",
            409,
        )

    if existing_member_card:
        db.execute(
            "UPDATE rfid_cards SET rfid_uid = ?, issued_at = datetime('now') WHERE card_id = ?",
            (uid, existing_member_card["card_id"]),
        )
        card_id = existing_member_card["card_id"]
        message = "RFID card updated for member."
        status_code = 200
        old_audit_value = {
            "card_id": existing_member_card["card_id"],
            "member_id": member_id,
            "rfid_uid": existing_member_card["rfid_uid"],
        }
    else:
        cursor = db.execute(
            "INSERT INTO rfid_cards (member_id, rfid_uid) VALUES (?, ?)",
            (member_id, uid),
        )
        card_id = cursor.lastrowid
        message = "RFID card assigned to member."
        status_code = 201
        old_audit_value = None

    card = db.execute(
        "SELECT card_id, member_id, rfid_uid, issued_at FROM rfid_cards WHERE card_id = ?",
        (card_id,),
    ).fetchone()
    log_audit(
        action_type="update" if existing_member_card else "create",
        table_name="rfid_cards",
        record_id=card_id,
        old_value=old_audit_value,
        new_value=dict(card),
        admin_id=actor_admin_id,
    )
    return {"message": message, "card": dict(card)}, None, status_code


def configured_rfid_auto_approve_types():
    raw = str(
        app.config.get("HOA_RFID_AUTO_APPROVE_TYPES", DEFAULT_RFID_AUTO_APPROVE_TYPES)
    )
    values = [normalize_document_category(item) for item in raw.split(",") if item.strip()]
    return {item for item in values if item}


def get_admin_rfid_card_record(db, uid):
    return db.execute(
        "SELECT "
        "  arc.card_id, arc.admin_id, arc.rfid_uid, COALESCE(arc.is_active, 1) AS card_is_active, arc.issued_at, "
        "  a.full_name, a.username, a.role, COALESCE(a.is_active, 1) AS admin_is_active, "
        "  COALESCE(a.token_version, 0) AS token_version "
        "FROM admin_rfid_cards arc "
        "LEFT JOIN admins a ON a.admin_id = arc.admin_id "
        "WHERE arc.rfid_uid = ? "
        "ORDER BY datetime(arc.issued_at) DESC, arc.card_id DESC LIMIT 1",
        (uid,),
    ).fetchone()


def authenticate_admin_via_rfid(uid, required_roles=None):
    normalized_uid = normalize_rfid_uid(uid)
    if not normalized_uid:
        return None, "rfid_uid is required.", 400

    db = get_db()
    row = get_admin_rfid_card_record(db, normalized_uid)
    if not row or not bool(row["card_is_active"]):
        return None, "Invalid RFID credentials.", 401
    if not bool(row["admin_is_active"]):
        return None, "Account is deactivated.", 403

    role = str(row["role"] or "").strip().lower()
    normalized_roles = {str(item).strip().lower() for item in (required_roles or set())}
    if normalized_roles and role not in normalized_roles:
        return None, "Forbidden: insufficient role permissions.", 403

    return dict(row), None, 200


def authorize_rfid_admin_request(required_roles):
    normalized_roles = {str(item).strip().lower() for item in (required_roles or set())}
    ingest_key_configured = bool(str(app.config.get("HOA_RFID_INGEST_KEY") or "").strip())
    if ingest_key_configured and validate_rfid_ingest_key():
        return {"mode": "ingest", "actor_admin_id": None}, None, None

    try:
        verify_jwt_in_request()
    except Exception:
        return None, "Unauthorized RFID approval request.", 401

    actor_admin_id = current_admin_id()
    auth_state = load_admin_auth_state(actor_admin_id)
    if not auth_state:
        return None, "Admin not found.", 401
    if not bool(auth_state.get("is_active")):
        return None, "Account is deactivated.", 403

    actor_role = str(auth_state.get("role") or "").strip().lower()
    if normalized_roles and actor_role not in normalized_roles:
        return None, "Forbidden: insufficient role permissions.", 403
    return {"mode": "jwt", "actor_admin_id": actor_admin_id}, None, None


def get_active_meeting_session(db):
    return db.execute(
        "SELECT session_id, title, status, started_at, ended_at, created_by "
        "FROM meeting_sessions "
        "WHERE status = 'active' "
        "ORDER BY datetime(started_at) DESC, session_id DESC LIMIT 1"
    ).fetchone()


def resolve_meeting_session(db, session_id=None):
    if session_id is not None:
        row = db.execute(
            "SELECT session_id, title, status, started_at, ended_at, created_by "
            "FROM meeting_sessions WHERE session_id = ?",
            (session_id,),
        ).fetchone()
    else:
        row = get_active_meeting_session(db)
    return row


def mark_meeting_attendance(*, uid, session_id=None, reader_id=None, source="rfid"):
    normalized_uid = normalize_rfid_uid(uid)
    if not normalized_uid:
        return None, "rfid_uid is required.", 400

    db = get_db()
    session = resolve_meeting_session(db, session_id=session_id)
    if not session:
        return None, "No meeting session found.", 404
    if str(session["status"]).strip().lower() != "active":
        return None, "Meeting session is not active.", 409

    card = db.execute(
        "SELECT "
        "  rc.card_id, rc.member_id, rc.rfid_uid, "
        "  m.full_name, m.house_number, COALESCE(m.status, 'active') AS member_status "
        "FROM rfid_cards rc "
        "LEFT JOIN members m ON m.member_id = rc.member_id "
        "WHERE rc.rfid_uid = ?",
        (normalized_uid,),
    ).fetchone()
    if not card:
        return None, "Card not registered to a member.", 404
    if str(card["member_status"]).strip().lower() != "active":
        return None, "Member is inactive and cannot be marked present.", 403

    existing = db.execute(
        "SELECT attendance_id, scanned_at FROM meeting_attendance "
        "WHERE session_id = ? AND rfid_uid = ? "
        "ORDER BY datetime(scanned_at) DESC, attendance_id DESC LIMIT 1",
        (session["session_id"], normalized_uid),
    ).fetchone()
    if existing:
        return (
            {
                "attendance_id": existing["attendance_id"],
                "session_id": session["session_id"],
                "session_title": session["title"],
                "rfid_uid": normalized_uid,
                "member": {
                    "member_id": card["member_id"],
                    "full_name": card["full_name"],
                    "house_number": card["house_number"],
                },
                "result": "already_marked",
                "reason": "Attendance already marked for this meeting.",
                "scanned_at": existing["scanned_at"],
            },
            None,
            200,
        )

    cursor = db.execute(
        "INSERT INTO meeting_attendance (session_id, member_id, rfid_uid, reader_id, source) "
        "VALUES (?, ?, ?, ?, ?)",
        (
            session["session_id"],
            card["member_id"],
            normalized_uid,
            str(reader_id or "").strip() or None,
            str(source or "").strip() or "rfid",
        ),
    )
    attendance_id = cursor.lastrowid
    payload = {
        "attendance_id": attendance_id,
        "session_id": session["session_id"],
        "session_title": session["title"],
        "rfid_uid": normalized_uid,
        "member": {
            "member_id": card["member_id"],
            "full_name": card["full_name"],
            "house_number": card["house_number"],
        },
        "result": "marked_present",
        "reason": "Attendance marked.",
        "scanned_at": current_time_sql(),
    }
    db.commit()
    return payload, None, 201


def backup_directory():
    configured = os.getenv("HOA_BACKUP_DIR", str(BASE_DIR / "backups"))
    path = Path(configured).expanduser()
    if not path.is_absolute():
        path = (BASE_DIR / path).resolve()
    else:
        path = path.resolve()
    path.mkdir(parents=True, exist_ok=True)
    return path


def backup_file_extension():
    return ".db" if db_engine() == "sqlite" else ".json"


def backup_glob_pattern():
    return f"hoa_backup_*{backup_file_extension()}"


def backup_name_is_valid(file_name):
    return file_name.startswith("hoa_backup_") and file_name.endswith(
        backup_file_extension()
    )


def cleanup_old_backups():
    retention = parse_int(get_setting_value("retention_backups", "14"), default=14, minimum=1, maximum=365)
    directory = backup_directory()
    backups = sorted(
        [item for item in directory.glob(backup_glob_pattern()) if item.is_file()],
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    for old_file in backups[retention:]:
        try:
            old_file.unlink()
        except OSError:
            continue


def create_db_backup(reason="manual"):
    stamp = utc_now().strftime("%Y%m%d_%H%M%S")
    extension = backup_file_extension()
    target_path = backup_directory() / f"hoa_backup_{stamp}_{reason}{extension}"

    if db_engine() == "sqlite":
        source_path = Path(app.config["HOA_DB_PATH"]).resolve()
        if not source_path.exists():
            return None
        source_conn = source_path
        target_conn = target_path
        import sqlite3  # local import so MySQL mode does not depend on sqlite internals

        source_db = sqlite3.connect(str(source_conn))
        target_db = sqlite3.connect(str(target_conn))
        try:
            source_db.backup(target_db)
        finally:
            target_db.close()
            source_db.close()
    else:
        db = get_db()
        table_rows = db.execute("SHOW TABLES").fetchall()
        tables_payload = {}
        for row in table_rows:
            table_name = next(iter(dict(row).values()), None)
            if not table_name:
                continue
            rows = db.execute(f"SELECT * FROM `{table_name}`").fetchall()
            tables_payload[table_name] = [dict(item) for item in rows]

        payload = {
            "engine": "mysql",
            "database": os.getenv("HOA_MYSQL_DATABASE", ""),
            "generated_at": utc_now().strftime("%Y-%m-%d %H:%M:%S"),
            "tables": tables_payload,
        }
        target_path.write_text(
            json.dumps(payload, ensure_ascii=True, default=str, indent=2),
            encoding="utf-8",
        )

    cleanup_old_backups()
    return target_path


def restore_mysql_backup(source_path):
    raw = source_path.read_text(encoding="utf-8")
    payload = json.loads(raw)
    tables = payload.get("tables")
    if not isinstance(tables, dict):
        raise ValueError("Invalid backup payload: missing tables.")

    db = get_db()
    selected_tables = list(MYSQL_BACKUP_TABLE_ORDER)

    db.execute("SET FOREIGN_KEY_CHECKS = 0")
    try:
        for table_name in reversed(selected_tables):
            db.execute(f"DELETE FROM `{table_name}`")

        for table_name in selected_tables:
            table_rows = tables.get(table_name) or []
            if not table_rows:
                continue
            first_row = table_rows[0]
            if not isinstance(first_row, dict):
                continue
            columns = [str(column) for column in first_row.keys()]
            if not columns:
                continue

            column_sql = ", ".join([f"`{column}`" for column in columns])
            placeholder_sql = ", ".join(["?"] * len(columns))
            insert_sql = (
                f"INSERT INTO `{table_name}` ({column_sql}) VALUES ({placeholder_sql})"
            )
            values = []
            for row in table_rows:
                if not isinstance(row, dict):
                    continue
                values.append(tuple(row.get(column) for column in columns))
            if values:
                db.executemany(insert_sql, values)

        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        try:
            db.execute("SET FOREIGN_KEY_CHECKS = 1")
            db.commit()
        except Exception:
            pass


def csv_response(filename, headers, rows):
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(headers)
    for row in rows:
        writer.writerow(row)
    payload = buffer.getvalue().encode("utf-8")
    return (
        payload,
        200,
        {
            "Content-Type": "text/csv; charset=utf-8",
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Cache-Control": "no-store",
        },
    )


@jwt.token_in_blocklist_loader
def is_token_revoked(_jwt_header, jwt_payload):
    db = get_db()
    jti = jwt_payload.get("jti")
    if jti:
        row = db.execute("SELECT 1 FROM revoked_tokens WHERE jti = ?", (jti,)).fetchone()
        if row is not None:
            return True

    admin_id = parse_int(jwt_payload.get("sub"), default=None, minimum=1)
    if not admin_id:
        return False
    admin_state = load_admin_auth_state(admin_id, db=db)
    if not admin_state:
        return True

    token_version = parse_int(jwt_payload.get("token_version"), default=None, minimum=0)
    current_version = parse_int(admin_state.get("token_version"), default=0, minimum=0)
    if token_version is not None and int(token_version) != int(current_version):
        return True

    invalid_before = parse_sql_datetime(admin_state.get("token_invalid_before"))
    if not invalid_before:
        return False

    issued_at_raw = jwt_payload.get("iat")
    if issued_at_raw is None:
        return False
    try:
        issued_at = utc_from_timestamp(int(issued_at_raw))
    except (TypeError, ValueError, OSError):
        return False
    return issued_at < invalid_before


maybe_run_startup_backup()


def month_keys(count=6):
    now = utc_now()
    year = now.year
    month = now.month
    keys = []

    for offset in reversed(range(count)):
        y = year
        m = month - offset
        while m <= 0:
            y -= 1
            m += 12
        keys.append(f"{y:04d}-{m:02d}")
    return keys


def month_label(month_key):
    return datetime.strptime(month_key, "%Y-%m").strftime("%b")


def day_keys(count=12):
    now = local_now().date()
    keys = []
    for offset in reversed(range(count)):
        day = now.fromordinal(now.toordinal() - offset)
        keys.append(day.strftime("%Y-%m-%d"))
    return keys


def day_label(day_key):
    return datetime.strptime(day_key, "%Y-%m-%d").strftime("%b %d")


MONTH_KEY_RE = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")


def normalize_month_key(value, default=None):
    raw = str(value or "").strip()
    if not raw:
        return default
    if not MONTH_KEY_RE.match(raw):
        return default
    return raw


def month_key_add(month_key, offset_months):
    normalized = normalize_month_key(month_key)
    if not normalized:
        return None
    year = int(normalized[:4])
    month = int(normalized[5:7])
    absolute = (year * 12 + (month - 1)) + int(offset_months or 0)
    next_year = absolute // 12
    next_month = (absolute % 12) + 1
    return f"{next_year:04d}-{next_month:02d}"


def month_key_diff(start_key, end_key):
    start = normalize_month_key(start_key)
    end = normalize_month_key(end_key)
    if not start or not end:
        return None
    start_total = int(start[:4]) * 12 + int(start[5:7])
    end_total = int(end[:4]) * 12 + int(end[5:7])
    return end_total - start_total


def iter_month_keys(start_key, end_key):
    normalized_start = normalize_month_key(start_key)
    normalized_end = normalize_month_key(end_key)
    if not normalized_start or not normalized_end:
        return []
    diff = month_key_diff(normalized_start, normalized_end)
    if diff is None or diff < 0:
        return []
    return [month_key_add(normalized_start, step) for step in range(diff + 1)]


def split_amount_evenly(total_amount, parts):
    count = parse_int(parts, default=1, minimum=1, maximum=120) or 1
    amount = float(total_amount or 0)
    if count <= 1:
        return [round(amount, 2)]
    base = round(amount / count, 2)
    values = [base for _ in range(count)]
    values[-1] = round(amount - (base * (count - 1)), 2)
    return values


def normalize_payment_scope(value):
    normalized = str(value or "").strip().lower()
    if normalized in VALID_PAYMENT_SCOPES:
        return normalized
    return None


def payment_scope_label(value):
    labels = {
        "current": "Current Due",
        "advance": "Advance Due",
        "arrears": "Outstanding Balance",
        "plan": "Payment Plan",
        "rental": "Rental",
    }
    normalized = normalize_payment_scope(value) or "current"
    return labels.get(normalized, normalized.replace("_", " ").title())


def normalize_payment_coverage_mode(value, default="monthly"):
    normalized = str(value or "").strip().lower()
    normalized = re.sub(r"[^a-z0-9]+", "_", normalized).strip("_")
    if normalized in VALID_PAYMENT_COVERAGE_MODES:
        return normalized
    return default if default in VALID_PAYMENT_COVERAGE_MODES else "monthly"


def normalize_standing_period(value, default="up_to_date"):
    normalized = normalize_payment_coverage_mode(value, default=default)
    if normalized in VALID_PAYMENT_COVERAGE_MODES:
        return normalized
    return default if default in VALID_PAYMENT_COVERAGE_MODES else "up_to_date"


def normalize_standing_status(value):
    normalized = str(value or "").strip().lower()
    if normalized in VALID_STANDING_STATUSES:
        return normalized
    return None


def normalize_member_category(value, default=None):
    normalized = str(value or "").strip().lower()
    normalized = re.sub(r"[^a-z0-9]+", "_", normalized).strip("_")
    if normalized in VALID_MEMBER_CATEGORIES:
        return normalized
    return default


def parse_month_name_value(value):
    raw = str(value or "").strip()
    if not raw:
        return None
    for fmt in ("%B", "%b"):
        try:
            return datetime.strptime(raw, fmt).month
        except ValueError:
            continue
    return None


def fiscal_year_start_for(target_date=None):
    reference = target_date or utc_now()
    raw_start = (
        get_setting_value("fiscal_year_start", app.config.get("HOA_FISCAL_YEAR_START", "January"))
        if "app" in globals()
        else "January"
    )
    normalized_start = normalize_iso_date(raw_start)
    if normalized_start:
        parsed = datetime.strptime(normalized_start, "%Y-%m-%d")
        month_value = parsed.month
        day_value = parsed.day
    else:
        month_value = parse_month_name_value(raw_start) or 1
        day_value = 1
    fiscal_year = reference.year
    if (reference.month, reference.day) < (month_value, day_value):
        fiscal_year -= 1
    return reference.replace(
        year=fiscal_year,
        month=month_value,
        day=day_value,
        hour=0,
        minute=0,
        second=0,
        microsecond=0,
    )


def month_key_display(month_key):
    normalized = normalize_month_key(month_key)
    if not normalized:
        return "Unknown"
    return datetime.strptime(normalized, "%Y-%m").strftime("%b %Y")


def standing_period_window(period_mode=None, reference_datetime=None):
    reference = reference_datetime or utc_now()
    normalized_mode = normalize_standing_period(period_mode, default="up_to_date")
    end_month = reference.strftime("%Y-%m")

    if normalized_mode == "monthly":
        start_month = end_month
        label = "Monthly"
    elif normalized_mode == "quarterly":
        start_month = month_key_add(end_month, -2) or end_month
        label = "Quarterly"
    elif normalized_mode == "semi_annual":
        start_month = month_key_add(end_month, -5) or end_month
        label = "Semi-Annual"
    elif normalized_mode == "yearly":
        start_month = month_key_add(end_month, -11) or end_month
        label = "Yearly"
    else:
        start_month = fiscal_year_start_for(reference).strftime("%Y-%m")
        label = "Up-to-Date"

    month_count = (month_key_diff(start_month, end_month) or 0) + 1
    range_label = (
        month_key_display(start_month)
        if start_month == end_month
        else f"{month_key_display(start_month)} to {month_key_display(end_month)}"
    )
    return {
        "mode": normalized_mode,
        "label": label,
        "short_label": label,
        "range_label": range_label,
        "display_label": f"{label} ({range_label})",
        "start_month": start_month,
        "end_month": end_month,
        "month_count": max(month_count, 1),
    }


def infer_member_category_from_joined_date(joined_date, reference_date=None):
    joined = normalize_iso_date(joined_date)
    if not joined:
        return "old"
    reference = (reference_date or utc_now()).date()
    parsed_joined = datetime.strptime(joined, "%Y-%m-%d").date()
    age_days = (reference - parsed_joined).days
    if age_days <= NEW_MEMBER_AUTO_DAYS:
        return "new"
    return "old"


def normalize_iso_date(value, default=None):
    raw = str(value or "").strip()
    if not raw:
        return default
    for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%Y-%m", "%Y/%m"):
        try:
            parsed = datetime.strptime(raw, fmt)
            if fmt in {"%Y-%m", "%Y/%m"}:
                parsed = parsed.replace(day=1)
            return parsed.strftime("%Y-%m-%d")
        except ValueError:
            continue
    parsed_datetime = parse_sql_datetime(raw)
    if parsed_datetime:
        return parsed_datetime.strftime("%Y-%m-%d")
    return default


def normalize_member_text(value):
    normalized = " ".join(str(value or "").split())
    return normalized or None


def normalize_parking_unit_type(value, default=None):
    raw = str(value or "").strip().lower()
    if raw in PARKING_UNIT_TYPE_LABELS:
        return raw
    alias_map = {
        "inner": "inner_unit",
        "inner_unit": "inner_unit",
        "inner unit": "inner_unit",
        "inner-end": "inner_end_unit",
        "inner end": "inner_end_unit",
        "inner-end unit": "inner_end_unit",
        "inner_end_unit": "inner_end_unit",
        "corner": "corner_unit",
        "corner unit": "corner_unit",
        "corner_unit": "corner_unit",
    }
    return alias_map.get(raw, default)


def parking_unit_type_label(value):
    normalized = normalize_parking_unit_type(value)
    return PARKING_UNIT_TYPE_LABELS.get(normalized)


def parking_unit_type_limits(value):
    normalized = normalize_parking_unit_type(value)
    limits = PARKING_UNIT_TYPE_LIMITS.get(normalized, {})
    return {
        "car": int(limits.get("car") or 0),
        "motorcycle": int(limits.get("motorcycle") or 0),
    }


def parse_house_number_components(value):
    raw = normalize_member_text(value) or ""
    if not raw:
        return None, None
    block_match = re.search(r"\bblk\.?\s*([a-z0-9-]+)", raw, flags=re.IGNORECASE)
    if not block_match:
        block_match = re.search(r"\bblock\s*([a-z0-9-]+)", raw, flags=re.IGNORECASE)
    lot_match = re.search(r"\blot\s*([a-z0-9-]+)", raw, flags=re.IGNORECASE)
    block_value = block_match.group(1) if block_match else None
    lot_value = lot_match.group(1) if lot_match else None
    return block_value, lot_value


def infer_street_address_from_house_number(value):
    raw = normalize_member_text(value) or ""
    if not raw:
        return None
    trimmed = re.split(r"\b(?:blk\.?|block)\s*[a-z0-9-]+", raw, maxsplit=1, flags=re.IGNORECASE)[0]
    trimmed = re.split(r"\bunit\s*:", trimmed, maxsplit=1, flags=re.IGNORECASE)[0]
    cleaned = trimmed.strip(" ,.-")
    return cleaned or None


def format_unit_segment(value):
    raw = str(value or "").strip()
    numeric_value = parse_int(raw, default=None, minimum=0, maximum=9999)
    if numeric_value is not None:
        return f"{numeric_value:02d}"
    compact = re.sub(r"[^A-Za-z0-9]+", "", raw).upper()
    return compact or "00"


def build_member_unit_label(street_address, block_number, lot_number):
    street = normalize_member_text(street_address)
    block = normalize_member_text(block_number)
    lot = normalize_member_text(lot_number)
    if not (street and block and lot):
        return None
    unit_prefix = str(app.config.get("HOA_UNIT_PREFIX", "NVD") or "NVD").strip().upper() or "NVD"
    return (
        f"{street} Blk {block} Lot {lot} UNIT: "
        f"{unit_prefix}-{format_unit_segment(block)}-{format_unit_segment(lot)}"
    )


def resolve_member_address_parts(member_record):
    street_address = normalize_member_text((member_record or {}).get("street_address"))
    block_number = normalize_member_text((member_record or {}).get("block_number"))
    lot_number = normalize_member_text((member_record or {}).get("lot_number"))
    legacy_house_number = normalize_member_text((member_record or {}).get("house_number"))
    legacy_block, legacy_lot = parse_house_number_components(legacy_house_number)
    if not street_address:
        street_address = infer_street_address_from_house_number(legacy_house_number)
    if not block_number:
        block_number = legacy_block
    if not lot_number:
        lot_number = legacy_lot
    return street_address, block_number, lot_number


def serialize_member_record(row):
    item = dict(row)
    street_address, block_number, lot_number = resolve_member_address_parts(item)
    item["street_address"] = street_address
    item["block_number"] = block_number
    item["lot_number"] = lot_number
    item["unit_type"] = normalize_parking_unit_type(item.get("unit_type"))
    item["unit_type_label"] = parking_unit_type_label(item.get("unit_type"))
    item["registered_parking_slot"] = normalize_member_text(
        item.get("registered_parking_slot")
    )
    item["house_number"] = (
        build_member_unit_label(street_address, block_number, lot_number)
        or normalize_member_text(item.get("house_number"))
    )
    item["unit_number"] = item["house_number"]
    item["joined_date"] = normalize_iso_date(item.get("joined_date")) or normalize_iso_date(
        item.get("created_at")
    )
    stored_category = normalize_member_category(item.get("member_category"))
    item["member_category"] = stored_category or infer_member_category_from_joined_date(
        item.get("joined_date")
    )
    return item


def normalize_member_address_payload(data, *, existing_record=None, require_complete=False):
    payload = data or {}
    explicit_structured = any(
        field in payload for field in ("street_address", "block_number", "lot_number")
    )
    street_address = normalize_member_text(payload.get("street_address"))
    block_number = normalize_member_text(payload.get("block_number"))
    lot_number = normalize_member_text(payload.get("lot_number"))
    legacy_house_number = normalize_member_text(payload.get("house_number"))

    if explicit_structured:
        if not (street_address and block_number and lot_number):
            return None, "Street address, block number, and lot number are required."
        house_number = build_member_unit_label(street_address, block_number, lot_number)
    else:
        if existing_record:
            merged_record = dict(existing_record)
            if legacy_house_number is not None:
                merged_record["house_number"] = legacy_house_number
            street_address, block_number, lot_number = resolve_member_address_parts(merged_record)
            house_number = (
                build_member_unit_label(street_address, block_number, lot_number)
                or normalize_member_text(merged_record.get("house_number"))
            )
        else:
            if legacy_house_number:
                street_address = infer_street_address_from_house_number(legacy_house_number)
                block_number, lot_number = parse_house_number_components(legacy_house_number)
            house_number = (
                build_member_unit_label(street_address, block_number, lot_number)
                or legacy_house_number
            )

    if require_complete and not house_number:
        return (
            None,
            "Street address, block number, and lot number are required to generate the unit number.",
        )

    return {
        "street_address": street_address,
        "block_number": block_number,
        "lot_number": lot_number,
        "house_number": house_number,
    }, None


def monthly_due_schedule_snapshot(db):
    rows = db.execute(
        "SELECT "
        "  s.schedule_id, s.effective_date, s.monthly_due, s.endorsed_by, s.approved_by, "
        "  s.notes, s.created_by, s.created_at, a.full_name AS created_by_name "
        "FROM monthly_due_schedule s "
        "LEFT JOIN admins a ON a.admin_id = s.created_by "
        "ORDER BY s.effective_date DESC, s.created_at DESC, s.schedule_id DESC"
    ).fetchall()
    items = []
    for row in rows:
        effective_date = normalize_iso_date(row["effective_date"])
        monthly_due = parse_float(row["monthly_due"], default=None, minimum=0.0)
        if not effective_date or monthly_due is None:
            continue
        items.append(
            {
                "schedule_id": int(row["schedule_id"]),
                "effective_date": effective_date,
                "effective_month": effective_date[:7],
                "monthly_due": round(float(monthly_due), 2),
                "endorsed_by": normalize_member_text(row["endorsed_by"]),
                "approved_by": normalize_member_text(row["approved_by"]),
                "notes": normalize_member_text(row["notes"]),
                "created_by": row["created_by"],
                "created_by_name": row["created_by_name"],
                "created_at": row["created_at"],
            }
        )
    today = utc_now().strftime("%Y-%m-%d")
    current_item = next(
        (item for item in items if str(item["effective_date"]) <= today),
        items[0] if items else None,
    )
    return {
        "current_year": utc_now().year,
        "current_monthly_due": round(float((current_item or {}).get("monthly_due") or 0.0), 2),
        "current_effective_date": (current_item or {}).get("effective_date"),
        "items": items,
    }


def resolve_monthly_due_amount(schedule_items, *, target_month_key=None, target_date=None, default=0.0):
    items = list(schedule_items or [])
    if target_date:
        normalized_target_date = normalize_iso_date(target_date)
        if normalized_target_date:
            for item in items:
                if str(item.get("effective_date") or "") <= normalized_target_date:
                    return round(float(item.get("monthly_due") or 0.0), 2)
    normalized_month_key = normalize_month_key(target_month_key)
    if normalized_month_key:
        for item in items:
                if str(item.get("effective_month") or "") <= normalized_month_key:
                    return round(float(item.get("monthly_due") or 0.0), 2)
    return round(float(default or 0.0), 2)


def payment_coverage_months(
    coverage_mode,
    *,
    billing_month,
    joined_date=None,
    reference_datetime=None,
):
    normalized_mode = normalize_payment_coverage_mode(coverage_mode)
    if normalized_mode == "monthly":
        return 1, billing_month
    if normalized_mode == "quarterly":
        return 3, billing_month
    if normalized_mode == "semi_annual":
        return 6, billing_month
    if normalized_mode == "yearly":
        return 12, billing_month

    reference = reference_datetime or utc_now()
    start_date = fiscal_year_start_for(reference)
    joined_month = normalize_month_key((normalize_iso_date(joined_date) or "")[:7])
    start_month = start_date.strftime("%Y-%m")
    if joined_month and joined_month > start_month:
        start_month = joined_month
    diff = month_key_diff(start_month, billing_month)
    months_count = (diff + 1) if diff is not None and diff >= 0 else 1
    return max(months_count, 1), start_month


def finance_policy_snapshot():
    start_day = parse_int(
        get_setting_value("dues_window_start_day", "1"),
        default=1,
        minimum=1,
        maximum=28,
    )
    end_day = parse_int(
        get_setting_value("dues_window_end_day", "10"),
        default=10,
        minimum=1,
        maximum=31,
    )
    if end_day < start_day:
        end_day = start_day
    allow_advance = settings_bool("dues_allow_advance", True)
    max_advance_months = parse_int(
        get_setting_value("dues_advance_max_months", "6"),
        default=6,
        minimum=0,
        maximum=36,
    )
    return {
        "window_start_day": start_day,
        "window_end_day": end_day,
        "allow_advance": bool(allow_advance),
        "max_advance_months": max_advance_months,
        "effective_month": utc_now().strftime("%Y-%m"),
    }


def send_email_message(to_email, subject, body):
    recipient = str(to_email or "").strip()
    if not recipient:
        return False, "Recipient email is required."

    host = str(os.getenv("HOA_SMTP_HOST", "")).strip()
    if not host:
        return False, "SMTP host is not configured."

    port = parse_int(os.getenv("HOA_SMTP_PORT", "587"), default=587, minimum=1, maximum=65535)
    username = str(os.getenv("HOA_SMTP_USER", "")).strip()
    password = str(os.getenv("HOA_SMTP_PASSWORD", ""))
    from_email = str(os.getenv("HOA_SMTP_FROM", username or "no-reply@hoa.local")).strip()
    use_tls = parse_bool(os.getenv("HOA_SMTP_TLS", "1"), default=True)

    message = EmailMessage()
    message["From"] = from_email
    message["To"] = recipient
    message["Subject"] = str(subject or "HOA Work Permit")
    message.set_content(str(body or "").strip())

    try:
        with smtplib.SMTP(host=host, port=port, timeout=15) as server:
            if use_tls:
                server.starttls()
            if username:
                server.login(username, password)
            server.send_message(message)
        return True, None
    except Exception as exc:
        return False, str(exc)


def grouped_contributions_by_month(db):
    rows = db.execute(
        "SELECT "
        "  member_id, "
        "  COALESCE(NULLIF(TRIM(billing_month), ''), strftime('%Y-%m', contributed_at)) AS month_key, "
        "  COALESCE(SUM(amount), 0) AS total_amount "
        "FROM contributions "
        "GROUP BY member_id, month_key"
    ).fetchall()
    grouped = {}
    for row in rows:
        member_id = parse_int(row["member_id"], default=None, minimum=1)
        month_key = normalize_month_key(row["month_key"])
        if not member_id or not month_key:
            continue
        grouped.setdefault(member_id, {})[month_key] = float(row["total_amount"] or 0)
    return grouped


def grouped_due_credits_by_month(db):
    rows = db.execute(
        "SELECT "
        "  member_id, "
        "  COALESCE(NULLIF(TRIM(billing_month), ''), strftime('%Y-%m', contributed_at)) AS month_key, "
        "  COALESCE(SUM(amount), 0) AS total_amount "
        "FROM contributions "
        "WHERE COALESCE(allocation_type, 'current') IN ('current', 'advance') "
        "GROUP BY member_id, month_key"
    ).fetchall()
    grouped = {}
    for row in rows:
        member_id = parse_int(row["member_id"], default=None, minimum=1)
        month_key = normalize_month_key(row["month_key"])
        if not member_id or not month_key:
            continue
        grouped.setdefault(member_id, {})[month_key] = float(row["total_amount"] or 0)
    return grouped


def grouped_contribution_totals_by_member(db):
    rows = db.execute(
        "SELECT member_id, COALESCE(SUM(amount), 0) AS total_amount "
        "FROM contributions "
        "GROUP BY member_id"
    ).fetchall()
    totals = {}
    for row in rows:
        member_id = parse_int(row["member_id"], default=None, minimum=1)
        if not member_id:
            continue
        totals[member_id] = float(row["total_amount"] or 0)
    return totals


def grouped_arrears_payments_by_member(db):
    rows = db.execute(
        "SELECT member_id, COALESCE(SUM(amount), 0) AS total_amount "
        "FROM contributions "
        "WHERE COALESCE(allocation_type, 'current') = 'arrears' "
        "GROUP BY member_id"
    ).fetchall()
    totals = {}
    for row in rows:
        member_id = parse_int(row["member_id"], default=None, minimum=1)
        if not member_id:
            continue
        totals[member_id] = float(row["total_amount"] or 0)
    return totals


def build_member_financial_snapshot(db, include_inactive=False, standing_period=None):
    where_clause = "" if include_inactive else "WHERE COALESCE(status, 'active') = 'active'"
    member_rows = db.execute(
        "SELECT member_id, full_name, house_number, street_address, block_number, lot_number, "
        "status, created_at, joined_date, member_category, COALESCE(monthly_due, 0) AS monthly_due "
        f"FROM members {where_clause} "
        "ORDER BY datetime(created_at) ASC, member_id ASC"
    ).fetchall()

    now = utc_now()
    current_month_key = now.strftime("%Y-%m")
    standing_period_info = standing_period_window(standing_period, reference_datetime=now) if standing_period else None
    policy = finance_policy_snapshot()
    count_current_as_overdue = now.day > int(policy["window_end_day"])
    due_credit_map = grouped_due_credits_by_month(db)
    arrears_payment_totals = grouped_arrears_payments_by_member(db)
    contribution_totals = grouped_contribution_totals_by_member(db)
    dues_schedule = monthly_due_schedule_snapshot(db)
    dues_schedule_items = dues_schedule["items"]
    current_due_amount = round(float(dues_schedule.get("current_monthly_due") or 0.0), 2)

    summary = {
        "month_key": current_month_key,
        "policy": policy,
        "dues_schedule": {
            "current_year": dues_schedule["current_year"],
            "current_monthly_due": dues_schedule["current_monthly_due"],
            "current_effective_date": dues_schedule.get("current_effective_date"),
            "items": dues_schedule["items"],
        },
        "total_due": 0.0,
        "total_paid": 0.0,
        "total_due_window": 0.0,
        "total_paid_window": 0.0,
        "arrears_total": 0.0,
        "members_with_arrears": 0,
        "members_with_credit": 0,
        "open_credit_total": 0.0,
        "members_paid_this_month": 0,
        "members_fully_paid_in_window": 0,
        "members_with_payment_in_window": 0,
        "standing_counts": {
            "good_standing": 0,
            "delinquent": 0,
            "dormant": 0,
        },
        "standing_period": standing_period_info,
        "members": [],
    }

    for member in member_rows:
        member_record = serialize_member_record(member)
        member_id = int(member_record["member_id"])
        legacy_monthly_due = float(member_record.get("monthly_due") or 0)
        joined_date = normalize_iso_date(member_record.get("joined_date")) or normalize_iso_date(
            member_record.get("created_at")
        ) or now.strftime("%Y-%m-%d")
        start_month = joined_date[:7]
        if standing_period_info:
            window_start_month = standing_period_info["start_month"]
            if start_month < window_start_month:
                start_month = window_start_month
        member_category = normalize_member_category(member_record.get("member_category")) or infer_member_category_from_joined_date(
            joined_date,
            reference_date=now,
        )
        full_months = iter_month_keys(start_month, current_month_key)
        if not full_months:
            full_months = [current_month_key]

        months_for_overdue = list(full_months)
        if not count_current_as_overdue and months_for_overdue and months_for_overdue[-1] == current_month_key:
            months_for_overdue = months_for_overdue[:-1]

        applied_by_month = {month_key: 0.0 for month_key in full_months}
        due_by_month = {}
        for month_key in full_months:
            due_amount = resolve_monthly_due_amount(
                dues_schedule_items,
                target_month_key=month_key,
                default=legacy_monthly_due,
            )
            due_by_month[month_key] = round(due_amount, 2)
        outstanding_by_month = {month_key: float(due_by_month.get(month_key, 0.0)) for month_key in full_months}
        remaining_forward_credit = 0.0
        member_due_credits = due_credit_map.get(member_id, {})
        for credit_month in sorted(member_due_credits.keys()):
            available_credit = round(float(member_due_credits.get(credit_month) or 0.0), 2)
            if available_credit <= 0.009:
                continue
            applicable_months = [month_key for month_key in full_months if month_key >= credit_month]
            for month_key in applicable_months:
                if available_credit <= 0.009:
                    break
                outstanding_amount = float(outstanding_by_month.get(month_key, 0.0))
                if outstanding_amount <= 0.009:
                    continue
                applied_amount = round(min(outstanding_amount, available_credit), 2)
                applied_by_month[month_key] = round(float(applied_by_month.get(month_key, 0.0)) + applied_amount, 2)
                outstanding_by_month[month_key] = round(max(outstanding_amount - applied_amount, 0.0), 2)
                available_credit = round(available_credit - applied_amount, 2)
            if available_credit > 0.009:
                remaining_forward_credit = round(remaining_forward_credit + available_credit, 2)

        paid_this_month = float(applied_by_month.get(current_month_key, 0))
        due_this_month = float(
            due_by_month.get(
                current_month_key,
                resolve_monthly_due_amount(
                    dues_schedule_items,
                    target_date=now.strftime("%Y-%m-%d"),
                    target_month_key=current_month_key,
                    default=legacy_monthly_due,
                ),
            )
        )
        due_total_window = sum(float(due_by_month.get(month_key, 0)) for month_key in full_months)
        paid_total_window = sum(float(applied_by_month.get(month_key, 0)) for month_key in full_months)

        base_arrears_total = 0.0
        unpaid_months = []
        for month_key in months_for_overdue:
            short = float(outstanding_by_month.get(month_key, 0))
            if short > 0.009:
                base_arrears_total += short
                unpaid_months.append(month_key)

        arrears_payment_total = round(float(arrears_payment_totals.get(member_id, 0.0)), 2)
        arrears_total = round(max(base_arrears_total - arrears_payment_total, 0.0), 2)
        excess_arrears_credit = round(max(arrears_payment_total - base_arrears_total, 0.0), 2)
        payment_activity_total = round(float(contribution_totals.get(member_id, 0.0)), 2)

        oldest_overdue_due = (
            float(due_by_month.get(unpaid_months[0], 0.0))
            if unpaid_months
            else float(due_this_month or 0.0)
        )
        due_reference_amount = max(
            float(current_due_amount or 0.0),
            oldest_overdue_due,
            float(due_this_month or 0.0),
            0.01,
        )
        unpaid_month_count = int(math.ceil(arrears_total / due_reference_amount)) if arrears_total > 0.009 else 0
        no_payment_streak = unpaid_month_count
        three_month_threshold = round(max(float(current_due_amount or due_reference_amount or 0.0), 0.0) * 3, 2)
        if due_total_window <= 0.009:
            standing = "good_standing"
        elif member_category == "old" and payment_activity_total <= 0.009 and base_arrears_total > 0.009:
            standing = "dormant"
        elif arrears_total - three_month_threshold > 0.009:
            standing = "delinquent"
        else:
            standing = "good_standing"

        if arrears_total > 0.009:
            summary["members_with_arrears"] += 1
        open_credit = round(max(remaining_forward_credit, 0.0) + excess_arrears_credit, 2)
        if open_credit > 0.009:
            summary["members_with_credit"] += 1
            summary["open_credit_total"] += open_credit
        if due_this_month > 0 and paid_this_month + 0.009 >= due_this_month:
            summary["members_paid_this_month"] += 1
        if due_total_window > 0.009 and paid_total_window + 0.009 >= due_total_window:
            summary["members_fully_paid_in_window"] += 1
        if paid_total_window > 0.009:
            summary["members_with_payment_in_window"] += 1

        summary["standing_counts"][standing] += 1
        summary["total_due"] += due_this_month
        summary["total_paid"] += paid_this_month
        summary["total_due_window"] += due_total_window
        summary["total_paid_window"] += paid_total_window
        summary["arrears_total"] += arrears_total
        summary["members"].append(
            {
                "member_id": member_id,
                "full_name": member_record["full_name"],
                "house_number": member_record["house_number"],
                "street_address": member_record.get("street_address"),
                "block_number": member_record.get("block_number"),
                "lot_number": member_record.get("lot_number"),
                "status": member_record["status"],
                "joined_date": joined_date,
                "member_category": member_category,
                "monthly_due": round(due_this_month, 2),
                "legacy_monthly_due": round(legacy_monthly_due, 2),
                "paid_this_month": round(paid_this_month, 2),
                "due_this_month": round(due_this_month, 2),
                "arrears": round(arrears_total, 2),
                "base_arrears": round(base_arrears_total, 2),
                "arrears_paid_total": arrears_payment_total,
                "payment_activity_total": payment_activity_total,
                "open_credit": open_credit,
                "unpaid_months_count": unpaid_month_count,
                "no_payment_streak_months": no_payment_streak,
                "next_unpaid_month": unpaid_months[0] if unpaid_months else None,
                "three_month_threshold": three_month_threshold,
                "standing": standing,
                "total_due_window": round(due_total_window, 2),
                "total_paid_window": round(paid_total_window, 2),
                "standing_period": standing_period_info,
            }
        )

    summary["total_due"] = round(summary["total_due"], 2)
    summary["total_paid"] = round(summary["total_paid"], 2)
    summary["total_due_window"] = round(summary["total_due_window"], 2)
    summary["total_paid_window"] = round(summary["total_paid_window"], 2)
    summary["arrears_total"] = round(summary["arrears_total"], 2)
    summary["open_credit_total"] = round(summary["open_credit_total"], 2)
    summary["collection_rate_due"] = (
        round((summary["total_paid"] / summary["total_due"]) * 100, 1)
        if summary["total_due"] > 0
        else 0.0
    )
    summary["collection_rate_due_window"] = (
        round((summary["total_paid_window"] / summary["total_due_window"]) * 100, 1)
        if summary["total_due_window"] > 0
        else 0.0
    )
    total_members = len(summary["members"])
    summary["collection_rate_members_window"] = (
        round((summary["members_fully_paid_in_window"] / total_members) * 100, 1)
        if total_members > 0
        else 0.0
    )
    summary["members_in_window"] = total_members
    return summary


def build_monthly_collection_breakdown(db, count=6, include_inactive=False):
    keys = month_keys(count)
    if not keys:
        return {
            "labels": [],
            "items": [],
            "amount_series": [],
            "paid_members_series": [],
            "receivable_series": [],
        }

    where_clause = "" if include_inactive else "WHERE COALESCE(status, 'active') = 'active'"
    member_rows = db.execute(
        "SELECT member_id, created_at, joined_date, COALESCE(monthly_due, 0) AS monthly_due "
        f"FROM members {where_clause} "
        "ORDER BY datetime(created_at) ASC, member_id ASC"
    ).fetchall()
    due_credit_map = grouped_due_credits_by_month(db)
    dues_schedule = monthly_due_schedule_snapshot(db)
    dues_schedule_items = dues_schedule["items"]
    range_start = keys[0]
    range_end = keys[-1]
    monthly_totals = {
        month_key: {
            "month_key": month_key,
            "label": month_label(month_key),
            "total_due": 0.0,
            "total_paid": 0.0,
            "members_paid": 0,
            "active_members": 0,
            "members_unpaid": 0,
            "accounts_receivable": 0.0,
            "collection_rate_due": 0.0,
            "collection_rate_members": 0.0,
        }
        for month_key in keys
    }

    for member in member_rows:
        member_id = int(member["member_id"])
        legacy_monthly_due = float(member["monthly_due"] or 0.0)
        joined_date = normalize_iso_date(member["joined_date"]) or normalize_iso_date(
            member["created_at"]
        ) or utc_now().strftime("%Y-%m-%d")
        start_month = max(joined_date[:7], range_start)
        full_months = iter_month_keys(start_month, range_end)
        if not full_months:
            continue

        due_by_month = {}
        outstanding_by_month = {}
        applied_by_month = {month_key: 0.0 for month_key in full_months}
        for month_key in full_months:
            due_amount = resolve_monthly_due_amount(
                dues_schedule_items,
                target_month_key=month_key,
                default=legacy_monthly_due,
            )
            due_by_month[month_key] = round(float(due_amount or 0.0), 2)
            outstanding_by_month[month_key] = due_by_month[month_key]

        member_due_credits = due_credit_map.get(member_id, {})
        for credit_month in sorted(member_due_credits.keys()):
            available_credit = round(float(member_due_credits.get(credit_month) or 0.0), 2)
            if available_credit <= 0.009:
                continue
            applicable_months = [month_key for month_key in full_months if month_key >= credit_month]
            for month_key in applicable_months:
                if available_credit <= 0.009:
                    break
                outstanding_amount = float(outstanding_by_month.get(month_key, 0.0))
                if outstanding_amount <= 0.009:
                    continue
                applied_amount = round(min(outstanding_amount, available_credit), 2)
                applied_by_month[month_key] = round(float(applied_by_month.get(month_key, 0.0)) + applied_amount, 2)
                outstanding_by_month[month_key] = round(max(outstanding_amount - applied_amount, 0.0), 2)
                available_credit = round(available_credit - applied_amount, 2)

        for month_key in full_months:
            due_amount = round(float(due_by_month.get(month_key, 0.0)), 2)
            if due_amount <= 0.009:
                continue
            paid_amount = round(float(applied_by_month.get(month_key, 0.0)), 2)
            receivable_amount = round(max(due_amount - paid_amount, 0.0), 2)
            bucket = monthly_totals[month_key]
            bucket["active_members"] += 1
            bucket["total_due"] += due_amount
            bucket["total_paid"] += paid_amount
            bucket["accounts_receivable"] += receivable_amount
            if paid_amount + 0.009 >= due_amount:
                bucket["members_paid"] += 1
            else:
                bucket["members_unpaid"] += 1

    items = []
    for month_key in keys:
        bucket = monthly_totals[month_key]
        active_members = int(bucket["active_members"] or 0)
        bucket["total_due"] = round(float(bucket["total_due"]), 2)
        bucket["total_paid"] = round(float(bucket["total_paid"]), 2)
        bucket["accounts_receivable"] = round(float(bucket["accounts_receivable"]), 2)
        bucket["collection_rate_due"] = (
            round((bucket["total_paid"] / bucket["total_due"]) * 100, 1)
            if bucket["total_due"] > 0
            else 0.0
        )
        bucket["collection_rate_members"] = (
            round((float(bucket["members_paid"]) / active_members) * 100, 1)
            if active_members > 0
            else 0.0
        )
        items.append(bucket)

    return {
        "labels": [item["label"] for item in items],
        "items": items,
        "amount_series": [round(float(item["total_paid"]), 2) for item in items],
        "paid_members_series": [int(item["members_paid"]) for item in items],
        "receivable_series": [round(float(item["accounts_receivable"]), 2) for item in items],
    }


@app.route("/")
def home():
    return render_template("hoa-auth.html")


@app.route("/auth")
def auth_portal():
    return render_template("hoa-auth.html")


@app.route("/dashboard")
def dashboard_page():
    return render_template("hoa-dashboard.html")


@app.route("/preview/admin-view")
def preview_admin_view():
    return render_template("hoa-admin-view.html")


@app.route("/preview/superadmin-view")
def preview_superadmin_view():
    return render_template("hoa-superadmin-view.html")


@app.route("/health")
def health():
    feature_status = {
        "excel_export": bool(OPENPYXL_AVAILABLE),
        "hoa_pdf_export": bool(PYMUPDF_AVAILABLE),
        "complaint_image_export": bool(PILLOW_AVAILABLE),
        "hoa_files_dir_present": DEFAULT_HOA_FILES_DIR.exists(),
    }
    try:
        db = get_db()
        db.execute("SELECT 1").fetchone()
        return jsonify(
            {
                "status": "ok",
                "database": "ok",
                "db_engine": db_engine(),
                "features": feature_status,
            }
        )
    except DatabaseError:
        return (
            jsonify(
                {
                    "status": "degraded",
                    "database": "error",
                    "message": "Database check failed.",
                    "features": feature_status,
                }
            ),
            503,
        )


def settings_payload():
    snapshot = get_settings_snapshot()
    total_readers = parse_int(snapshot.get("total_readers"), default=8, minimum=1)
    active_readers = parse_int(
        snapshot.get("active_readers"),
        default=total_readers,
        minimum=0,
        maximum=total_readers,
    )
    return {
        "hoa_name": snapshot.get("hoa_name", "Sunset Gardens Community"),
        "fiscal_year_start": snapshot.get("fiscal_year_start", "January"),
        "fiscal_year_end": snapshot.get("fiscal_year_end", "December"),
        "email_notifications": settings_bool("email_notifications", True),
        "security_alerts": settings_bool("security_alerts", True),
        "document_reminders": settings_bool("document_reminders", True),
        "auto_backup_enabled": settings_bool("auto_backup_enabled", False),
        "auto_backup_time": snapshot.get("auto_backup_time", "02:00"),
        "retention_backups": parse_int(snapshot.get("retention_backups"), default=14, minimum=1, maximum=365),
        "total_readers": total_readers,
        "active_readers": active_readers,
    }


def valid_hhmm(value):
    raw = str(value or "").strip()
    parts = raw.split(":")
    if len(parts) != 2:
        return False
    hours = parse_int(parts[0], default=None, minimum=0, maximum=23)
    minutes = parse_int(parts[1], default=None, minimum=0, maximum=59)
    return hours is not None and minutes is not None


@app.route("/settings", methods=["GET"])
@jwt_required()
@roles_required("superadmin", "staff", "approver")
def get_settings():
    data = settings_payload()
    backup_files = sorted(
        [item for item in backup_directory().glob(backup_glob_pattern()) if item.is_file()],
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    data["backup_count"] = len(backup_files)
    return jsonify(data)


@app.route("/settings", methods=["PATCH"])
@jwt_required()
@roles_required("superadmin")
def update_settings():
    data, error = parse_json()
    if error:
        return error

    allowed_keys = {
        "hoa_name",
        "fiscal_year_start",
        "fiscal_year_end",
        "email_notifications",
        "security_alerts",
        "document_reminders",
        "auto_backup_enabled",
        "auto_backup_time",
        "retention_backups",
        "total_readers",
        "active_readers",
    }
    incoming_keys = [key for key in data.keys() if key in allowed_keys]
    if not incoming_keys:
        return error_response("No supported settings provided.", 400)

    old_state = settings_payload()
    changes = {}
    for key in incoming_keys:
        value = data.get(key)
        if key in {"hoa_name", "fiscal_year_start", "fiscal_year_end"}:
            text = str(value or "").strip()
            if not text:
                return error_response(f"{key} cannot be empty.", 400)
            changes[key] = text
        elif key in {"email_notifications", "security_alerts", "document_reminders", "auto_backup_enabled"}:
            parsed = parse_bool(value, default=None)
            if parsed is None:
                return error_response(f"{key} must be boolean.", 400)
            changes[key] = "1" if parsed else "0"
        elif key == "auto_backup_time":
            if not valid_hhmm(value):
                return error_response("auto_backup_time must be HH:MM (24-hour).", 400)
            changes[key] = str(value).strip()
        elif key == "retention_backups":
            parsed = parse_int(value, default=None, minimum=1, maximum=365)
            if parsed is None:
                return error_response("retention_backups must be between 1 and 365.", 400)
            changes[key] = str(parsed)
        elif key == "total_readers":
            parsed = parse_int(value, default=None, minimum=1, maximum=1000)
            if parsed is None:
                return error_response("total_readers must be between 1 and 1000.", 400)
            changes[key] = str(parsed)
        elif key == "active_readers":
            parsed = parse_int(value, default=None, minimum=0, maximum=1000)
            if parsed is None:
                return error_response("active_readers must be between 0 and 1000.", 400)
            changes[key] = str(parsed)

    total_readers_next = parse_int(changes.get("total_readers", old_state["total_readers"]), default=old_state["total_readers"], minimum=1)
    active_readers_next = parse_int(changes.get("active_readers", old_state["active_readers"]), default=old_state["active_readers"], minimum=0, maximum=total_readers_next)
    if active_readers_next > total_readers_next:
        return error_response("active_readers cannot exceed total_readers.", 400)
    changes["total_readers"] = str(total_readers_next)
    changes["active_readers"] = str(active_readers_next)

    db = get_db()
    for key, value in changes.items():
        set_setting_value(key, value)
    db.commit()

    cleanup_old_backups()
    new_state = settings_payload()
    log_audit(
        action_type="update",
        table_name="app_settings",
        record_id=0,
        old_value=old_state,
        new_value=new_state,
        admin_id=current_admin_id(),
    )
    db.commit()
    return jsonify({"message": "Settings updated.", "settings": new_state})


@app.route("/admin/backups", methods=["GET"])
@jwt_required()
@roles_required("superadmin")
def list_backups():
    directory = backup_directory()
    files = sorted(
        [item for item in directory.glob(backup_glob_pattern()) if item.is_file()],
        key=lambda path: path.stat().st_mtime,
        reverse=True,
    )
    results = []
    for item in files:
        stat = item.stat()
        results.append(
            {
                "file_name": item.name,
                "size_bytes": stat.st_size,
                "created_at": utc_from_timestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
            }
        )
    return jsonify(results)


@app.route("/admin/backups/create", methods=["POST"])
@jwt_required()
@roles_required("superadmin")
def create_backup():
    backup_path = create_db_backup("manual")
    if backup_path is None:
        return error_response("Database source not found for backup.", 404)

    db = get_db()
    log_audit(
        action_type="create",
        table_name="database_backups",
        record_id=0,
        old_value=None,
        new_value={"file_name": backup_path.name},
        admin_id=current_admin_id(),
    )
    db.commit()
    return jsonify({"message": "Backup created.", "file_name": backup_path.name})


@app.route("/admin/backups/<path:file_name>/download", methods=["GET"])
@jwt_required()
@roles_required("superadmin")
def download_backup(file_name):
    safe_name = Path(file_name).name
    if not backup_name_is_valid(safe_name):
        return error_response("Invalid backup filename.", 400)
    path = (backup_directory() / safe_name).resolve()
    try:
        path.relative_to(backup_directory())
    except ValueError:
        return error_response("Invalid backup path.", 400)
    if not path.exists() or not path.is_file():
        return error_response("Backup file not found.", 404)
    return send_file(str(path), as_attachment=True, download_name=safe_name)


@app.route("/admin/backups/restore", methods=["POST"])
@jwt_required()
@roles_required("superadmin")
def restore_backup():
    data, error = parse_json(["file_name"])
    if error:
        return error

    safe_name = Path(str(data.get("file_name") or "")).name
    if not backup_name_is_valid(safe_name):
        return error_response("Invalid backup filename.", 400)

    source_path = (backup_directory() / safe_name).resolve()
    try:
        source_path.relative_to(backup_directory())
    except ValueError:
        return error_response("Invalid backup path.", 400)
    if not source_path.exists() or not source_path.is_file():
        return error_response("Backup file not found.", 404)

    close_db()
    if db_engine() == "sqlite":
        target_path = Path(app.config["HOA_DB_PATH"]).resolve()
        import sqlite3  # local import to keep top-level engine-agnostic

        source_conn = sqlite3.connect(str(source_path))
        target_conn = sqlite3.connect(str(target_path))
        try:
            source_conn.backup(target_conn)
        finally:
            target_conn.close()
            source_conn.close()
    else:
        try:
            restore_mysql_backup(source_path)
        except ValueError as exc:
            return error_response(str(exc), 400)
        except Exception:
            return error_response("Failed to restore MySQL backup.", 500)

    db = get_db()
    actor_admin_id = current_admin_id()
    actor_exists = (
        db.execute("SELECT admin_id FROM admins WHERE admin_id = ?", (actor_admin_id,)).fetchone()
        if actor_admin_id
        else None
    )
    safe_actor_admin_id = actor_admin_id if actor_exists else None

    audit_warning = None
    try:
        log_audit(
            action_type="restore",
            table_name="database_backups",
            record_id=0,
            old_value=None,
            new_value={"file_name": safe_name},
            admin_id=safe_actor_admin_id,
        )
        db.commit()
    except DatabaseError:
        db.rollback()
        audit_warning = "Backup restored but audit entry could not be written."

    payload = {"message": "Backup restored.", "file_name": safe_name}
    if audit_warning:
        payload["warning"] = audit_warning
    return jsonify(payload)


@app.route("/audit/logs", methods=["GET"])
@jwt_required()
@roles_required("superadmin")
def audit_logs():
    db = get_db()
    limit = parse_int(request.args.get("limit"), default=100, minimum=1, maximum=1000)
    offset = parse_int(request.args.get("offset"), default=0, minimum=0)
    table_name = (request.args.get("table_name") or "").strip()
    action_type = (request.args.get("action_type") or "").strip()
    admin_id_filter = parse_int(request.args.get("admin_id"), default=None, minimum=1)

    conditions = []
    params = []
    if table_name:
        conditions.append("a.table_name = ?")
        params.append(table_name)
    if action_type:
        conditions.append("a.action_type = ?")
        params.append(action_type)
    if admin_id_filter is not None:
        conditions.append("a.admin_id = ?")
        params.append(admin_id_filter)
    where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""

    total = db.execute(
        f"SELECT COUNT(*) AS count FROM audit_trail a {where_clause}",
        tuple(params),
    ).fetchone()["count"]

    rows = db.execute(
        "SELECT "
        "  a.audit_id, a.admin_id, a.action_type, a.table_name, a.record_id, "
        "  a.old_value, a.new_value, a.action_time, "
        "  COALESCE(ad.full_name, 'System') AS admin_name "
        "FROM audit_trail a "
        "LEFT JOIN admins ad ON ad.admin_id = a.admin_id "
        f"{where_clause} "
        "ORDER BY datetime(a.action_time) DESC, a.audit_id DESC "
        "LIMIT ? OFFSET ?",
        (*params, limit, offset),
    ).fetchall()
    items = []
    for row in rows:
        payload = dict(row)
        payload["old_value"] = deserialize_audit_value(payload.get("old_value"))
        payload["new_value"] = deserialize_audit_value(payload.get("new_value"))
        items.append(payload)
    return jsonify({"total": total, "limit": limit, "offset": offset, "items": items})


@app.route("/audit/export", methods=["GET"])
@jwt_required()
@roles_required("superadmin")
def audit_export():
    db = get_db()
    limit = parse_int(request.args.get("limit"), default=5000, minimum=1, maximum=10000)
    rows = db.execute(
        "SELECT audit_id, admin_id, action_type, table_name, record_id, old_value, new_value, action_time "
        "FROM audit_trail ORDER BY datetime(action_time) DESC, audit_id DESC LIMIT ?",
        (limit,),
    ).fetchall()
    csv_rows = [
        [
            row["audit_id"],
            row["admin_id"],
            row["action_type"],
            row["table_name"],
            row["record_id"],
            row["old_value"],
            row["new_value"],
            row["action_time"],
        ]
        for row in rows
    ]
    return csv_response(
        filename=f"audit_trail_{utc_now().strftime('%Y%m%d_%H%M%S')}.csv",
        headers=["audit_id", "admin_id", "action_type", "table_name", "record_id", "old_value", "new_value", "action_time"],
        rows=csv_rows,
    )


@app.route("/reports/members", methods=["GET"])
@jwt_required()
@roles_required("superadmin", "staff")
def report_members():
    db = get_db()
    dues_snapshot = monthly_due_schedule_snapshot(db)
    rows = db.execute(
        "SELECT member_id, full_name, house_number, street_address, block_number, lot_number, "
        "unit_type, registered_parking_slot, contact_number, email, status, joined_date, member_category, "
        "COALESCE(monthly_due, 0) AS monthly_due, created_at "
        "FROM members ORDER BY datetime(created_at) DESC, member_id DESC"
    ).fetchall()
    payload = []
    for row in rows:
        item = serialize_member_record(row)
        legacy_monthly_due = round(float(item.get("monthly_due") or 0), 2)
        item["legacy_monthly_due"] = legacy_monthly_due
        item["monthly_due"] = round(
            resolve_monthly_due_amount(
                dues_snapshot["items"],
                target_date=utc_now().strftime("%Y-%m-%d"),
                target_month_key=utc_now().strftime("%Y-%m"),
                default=legacy_monthly_due,
            ),
            2,
        )
        payload.append(item)
    output_format = (request.args.get("format") or "csv").strip().lower()
    if output_format == "json":
        return jsonify(payload)
    return csv_response(
        filename=f"members_report_{utc_now().strftime('%Y%m%d_%H%M%S')}.csv",
        headers=[
            "member_id",
            "full_name",
            "street_address",
            "block_number",
            "lot_number",
            "house_number",
            "unit_type",
            "registered_parking_slot",
            "contact_number",
            "email",
            "joined_date",
            "member_category",
            "status",
            "monthly_due",
            "created_at",
        ],
        rows=[
            [
                row["member_id"],
                row["full_name"],
                row.get("street_address"),
                row.get("block_number"),
                row.get("lot_number"),
                row["house_number"],
                row.get("unit_type"),
                row.get("registered_parking_slot"),
                row["contact_number"],
                row["email"],
                row.get("joined_date"),
                row.get("member_category"),
                row["status"],
                row["monthly_due"],
                row["created_at"],
            ]
            for row in payload
        ],
    )


@app.route("/reports/financial", methods=["GET"])
@jwt_required()
@roles_required("superadmin", "staff")
def report_financial():
    db = get_db()
    held_bond_total = transaction_amount_total(
        db,
        tx_type="income",
        include_groups=CONSTRUCTION_BOND_HELD_GROUPS,
    )
    returned_bond_total = transaction_amount_total(
        db,
        tx_type="expense",
        include_groups={"construction_bond_release"},
    )
    finance = {
        "contributions_total": float(
            db.execute("SELECT COALESCE(SUM(amount), 0) AS total FROM contributions").fetchone()["total"]
        ),
        "income_total": transaction_amount_total(
            db,
            tx_type="income",
            exclude_groups=OFFICE_INCOME_EXCLUDED_GROUPS,
        ),
        "expense_total": transaction_amount_total(
            db,
            tx_type="expense",
            exclude_groups=OFFICE_EXPENSE_EXCLUDED_GROUPS,
        ),
        "held_bond_total": held_bond_total,
        "returned_bond_total": returned_bond_total,
    }
    finance["net_balance"] = round(
        finance["contributions_total"] + finance["income_total"] - finance["expense_total"], 2
    )
    dues = current_month_dues_snapshot(db)
    permit_monitoring = build_construction_bond_monitoring(db)
    rental_proceeds = build_rental_proceeds_report(db)
    keys = month_keys(6)
    income_by_month = {key: 0.0 for key in keys}
    expense_by_month = {key: 0.0 for key in keys}
    contribution_rows = db.execute(
        "SELECT strftime('%Y-%m', contributed_at) AS month_key, SUM(amount) AS total "
        "FROM contributions GROUP BY month_key"
    ).fetchall()
    for row in contribution_rows:
        key = row["month_key"]
        if key in income_by_month:
            income_by_month[key] += float(row["total"] or 0)
    transaction_rows = db.execute(
        "SELECT strftime('%Y-%m', recorded_at) AS month_key, type, transaction_group, SUM(amount) AS total "
        "FROM transactions GROUP BY month_key, type, transaction_group"
    ).fetchall()
    for row in transaction_rows:
        key = row["month_key"]
        if key not in income_by_month:
            continue
        amount = float(row["total"] or 0)
        group = normalize_transaction_group(row.get("transaction_group"))
        if row["type"] == "income" and group not in OFFICE_INCOME_EXCLUDED_GROUPS:
            income_by_month[key] += amount
        elif row["type"] == "expense" and group not in OFFICE_EXPENSE_EXCLUDED_GROUPS:
            expense_by_month[key] += amount

    output_format = (request.args.get("format") or "csv").strip().lower()
    if output_format == "json":
        return jsonify(
            {
                "summary": finance,
                "dues": dues,
                "permit_monitoring": permit_monitoring,
                "rental_proceeds": rental_proceeds,
                "monthly_labels": [month_label(key) for key in keys],
                "income_series": [round(income_by_month[key], 2) for key in keys],
                "expense_series": [round(expense_by_month[key], 2) for key in keys],
            }
        )

    rows = [
        ["contributions_total", round(finance["contributions_total"], 2)],
        ["income_total", round(finance["income_total"], 2)],
        ["expense_total", round(finance["expense_total"], 2)],
        ["held_bond_total", round(finance["held_bond_total"], 2)],
        ["returned_bond_total", round(finance["returned_bond_total"], 2)],
        ["net_balance", finance["net_balance"]],
        ["due_month", dues["month_key"]],
        ["due_total", dues["total_due"]],
        ["due_paid", dues["total_paid"]],
        ["due_collection_rate", dues["collection_rate_due"]],
        ["arrears_total", dues["arrears_total"]],
        ["members_with_arrears", dues["members_with_arrears"]],
    ]
    return csv_response(
        filename=f"financial_report_{utc_now().strftime('%Y%m%d_%H%M%S')}.csv",
        headers=["metric", "value"],
        rows=rows,
    )


@app.route("/reports/rentals", methods=["GET"])
@jwt_required()
@roles_required("superadmin", "staff")
def report_rentals():
    db = get_db()
    rental_proceeds = build_rental_proceeds_report(db)
    output_format = (request.args.get("format") or "csv").strip().lower()
    if output_format == "json":
        return jsonify(rental_proceeds)

    rows = [
        [
            item["label"],
            item["month_total"],
            item["quarter_total"],
            item["year_total"],
            item["all_time_total"],
        ]
        for item in rental_proceeds["types"]
    ]
    return csv_response(
        filename=f"rental_proceeds_{utc_now().strftime('%Y%m%d_%H%M%S')}.csv",
        headers=["rental_type", "month_total", "quarter_total", "year_total", "all_time_total"],
        rows=rows,
    )


@app.route("/reports/cash-turnover", methods=["GET"])
@jwt_required()
@roles_required("superadmin", "staff")
def report_cash_turnover():
    db = get_db()
    output_format = (request.args.get("format") or "csv").strip().lower()
    turnover_id = parse_int(request.args.get("turnover_id"), default=None, minimum=1)
    turnover_no = None

    if turnover_id:
        row = db.execute(
            "SELECT turnover_id, turnover_no, date_from, date_to, cash_in_rows, cash_out_rows, "
            "cash_in_total, cash_out_total, net_total, remarks, created_by, created_at "
            "FROM cash_turnovers WHERE turnover_id = ?",
            (turnover_id,),
        ).fetchone()
        if not row:
            return error_response("Cash turnover snapshot not found.", 404)
        snapshot = {
            "date_from": row["date_from"],
            "date_to": row["date_to"],
            "range_label": row["date_from"]
            if row["date_from"] == row["date_to"]
            else f"{row['date_from']} to {row['date_to']}",
            "cash_in_rows": deserialize_audit_value(row["cash_in_rows"]) or [],
            "cash_out_rows": deserialize_audit_value(row["cash_out_rows"]) or [],
            "cash_in_total": round(float(row["cash_in_total"] or 0.0), 2),
            "cash_out_total": round(float(row["cash_out_total"] or 0.0), 2),
            "net_total": round(float(row["net_total"] or 0.0), 2),
            "remarks": row.get("remarks"),
            "saved_turnover_id": int(row["turnover_id"]),
            "saved_turnover_no": row.get("turnover_no"),
            "saved_created_at": row.get("created_at"),
        }
        turnover_no = normalize_member_text(row.get("turnover_no"))
    else:
        snapshot = build_cash_turnover_snapshot(
            db,
            date_from=request.args.get("date_from") or request.args.get("date"),
            date_to=request.args.get("date_to") or request.args.get("date"),
        )
        turnover_no = normalize_member_text(request.args.get("turnover_no"))

    if output_format == "json":
        return jsonify(
            {
                "turnover_no": turnover_no,
                **snapshot,
            }
        )

    csv_rows = [
        ["turnover_no", turnover_no or ""],
        ["range", snapshot["range_label"]],
        ["date_from", snapshot["date_from"]],
        ["date_to", snapshot["date_to"]],
        ["cash_in_total", snapshot["cash_in_total"]],
        ["cash_out_total", snapshot["cash_out_total"]],
        ["net_total", snapshot["net_total"]],
        [],
        ["cash_in_entries"],
        ["reference_id", "event_time", "received_from", "block_lot", "specifics", "amount", "receipt_type", "receipt_number"],
    ]
    for item in snapshot["cash_in_rows"]:
        csv_rows.append(
            [
                item.get("reference_id"),
                item.get("event_time"),
                item.get("received_from"),
                item.get("block_lot"),
                item.get("specifics"),
                item.get("amount"),
                item.get("receipt_type"),
                item.get("receipt_number"),
            ]
        )
    csv_rows.extend(
        [
            [],
            ["cash_out_entries"],
            ["reference_id", "event_time", "description", "expense_date", "amount"],
        ]
    )
    for item in snapshot["cash_out_rows"]:
        csv_rows.append(
            [
                item.get("reference_id"),
                item.get("event_time"),
                item.get("description"),
                item.get("expense_date"),
                item.get("amount"),
            ]
        )
    return csv_response(
        filename=f"cash_turnover_{utc_now().strftime('%Y%m%d_%H%M%S')}.csv",
        headers=["col1", "col2", "col3", "col4", "col5", "col6", "col7", "col8"],
        rows=csv_rows,
    )


@app.route("/reports/security", methods=["GET"])
@jwt_required()
@roles_required("superadmin", "staff")
def report_security():
    db = get_db()
    days = parse_int(request.args.get("days"), default=30, minimum=1, maximum=120)
    buckets = build_security_day_buckets(db, days)
    ordered_day_keys = sorted(buckets.keys(), reverse=True)
    payload = [
        {
            "day_key": day_key,
            "total_events": buckets[day_key]["total_events"],
            "inactive_member_events": buckets[day_key]["inactive_member_events"],
            "off_hour_events": buckets[day_key]["off_hour_events"],
        }
        for day_key in ordered_day_keys
    ]
    output_format = (request.args.get("format") or "csv").strip().lower()
    if output_format == "json":
        return jsonify({"days": days, "rows": payload})
    return csv_response(
        filename=f"security_report_{utc_now().strftime('%Y%m%d_%H%M%S')}.csv",
        headers=["day", "total_events", "inactive_member_events", "off_hour_events"],
        rows=[
            [row["day_key"], row["total_events"], row["inactive_member_events"], row["off_hour_events"]]
            for row in payload
        ],
    )


@app.route("/auth/register", methods=["POST"])
def register():
    data, error = parse_json(["full_name", "username", "password"])
    if error:
        return error

    db = get_db()
    admin_count = db.execute("SELECT COUNT(*) AS count FROM admins").fetchone()["count"]
    if admin_count == 0 and not bool(
        app.config.get("HOA_ALLOW_INITIAL_SUPERADMIN_BOOTSTRAP", False)
    ):
        return error_response(
            "Initial superadmin bootstrap is disabled. "
            "Set HOA_ALLOW_INITIAL_SUPERADMIN_BOOTSTRAP=1 for first-time setup.",
            503,
        )
    actor_admin_id = None
    if admin_count > 0:
        try:
            verify_jwt_in_request()
        except Exception:
            return error_response(
                "Registration is restricted. Login as superadmin to create admins.",
                401,
            )

        caller_role = get_jwt().get("role")
        if caller_role != "superadmin":
            return error_response("Only superadmin can register new admins.", 403)
        actor_admin_id = current_admin_id()

    role = data.get("role", "staff")
    if role not in VALID_ADMIN_ROLES:
        return error_response("Invalid role.", 400)
    if admin_count == 0 and role != "superadmin":
        return error_response("First admin must be a superadmin.", 400)

    if len(data["password"]) < 8:
        return error_response("Password must be at least 8 characters.", 400)

    password_hash = bcrypt.hashpw(
        data["password"].encode("utf-8"), bcrypt.gensalt()
    ).decode("utf-8")

    try:
        cursor = db.execute(
            "INSERT INTO admins (full_name, username, password_hash, role, is_active) "
            "VALUES (?, ?, ?, ?, 1)",
            (
                data["full_name"].strip(),
                data["username"].strip(),
                password_hash,
                role,
            ),
        )
        new_admin_id = cursor.lastrowid
        log_audit(
            action_type="create",
            table_name="admins",
            record_id=new_admin_id,
            old_value=None,
            new_value={
                "admin_id": new_admin_id,
                "full_name": data["full_name"].strip(),
                "username": data["username"].strip(),
                "role": role,
                "is_active": 1,
            },
            admin_id=actor_admin_id,
        )
        db.commit()
    except IntegrityError:
        return error_response("Username already exists.", 409)

    return jsonify({"message": "Admin registered"}), 201


@app.route("/auth/login", methods=["POST"])
def login():
    data, error = parse_json(["username", "password"])
    if error:
        return error

    username = data["username"].strip()
    identifier = auth_login_identifier(username)
    is_locked, lock_until = login_is_locked(identifier)
    if is_locked and lock_until:
        return error_response(
            f"Too many failed attempts. Try again after {lock_until.strftime('%Y-%m-%d %H:%M:%S')} UTC.",
            429,
        )

    db = get_db()
    user = db.execute(
        "SELECT admin_id, full_name, username, role, password_hash, "
        "COALESCE(token_version, 0) AS token_version, "
        "COALESCE(is_active, 1) AS is_active "
        "FROM admins WHERE username = ?",
        (username,),
    ).fetchone()

    if not user or not bcrypt.checkpw(
        data["password"].encode("utf-8"), normalize_hash(user["password_hash"])
    ):
        failed_count, lock_state = register_login_failure(identifier)
        max_attempts, _lock_minutes = auth_throttle_config()
        db.commit()
        if lock_state:
            return error_response(
                "Too many failed attempts. Login has been temporarily locked.",
                429,
            )
        remaining = max(max_attempts - failed_count, 0)
        return error_response(
            f"Invalid credentials. {remaining} attempt(s) remaining before temporary lock.",
            401,
        )
    if not bool(user["is_active"]):
        return error_response("Account is deactivated. Contact a superadmin.", 403)

    clear_login_attempt(identifier)
    db.commit()
    access_token, refresh_token = build_admin_tokens(
        user["admin_id"], user["role"], user["token_version"]
    )
    return make_auth_response(
        admin_payload=serialize_admin_payload(
            admin_id=user["admin_id"],
            full_name=user["full_name"],
            username=user["username"],
            role=user["role"],
            is_active=user["is_active"],
        ),
        access_token=access_token,
        refresh_token=refresh_token,
        message="Login successful.",
    )


@app.route("/auth/login/rfid", methods=["POST"])
def login_rfid():
    data, error = parse_json(["rfid_uid"])
    if error:
        return error

    uid = normalize_rfid_uid(data.get("rfid_uid"))
    identifier = auth_login_identifier(f"rfid:{uid}")
    is_locked, lock_until = login_is_locked(identifier)
    if is_locked and lock_until:
        return error_response(
            f"Too many failed attempts. Try again after {lock_until.strftime('%Y-%m-%d %H:%M:%S')} UTC.",
            429,
        )

    admin_row, auth_error, auth_code = authenticate_admin_via_rfid(
        uid=uid,
        required_roles=VALID_ADMIN_ROLES,
    )
    db = get_db()
    if auth_error:
        failed_count, lock_state = register_login_failure(identifier)
        max_attempts, _lock_minutes = auth_throttle_config()
        db.commit()
        if lock_state:
            return error_response(
                "Too many failed attempts. Login has been temporarily locked.",
                429,
            )
        remaining = max(max_attempts - failed_count, 0)
        if auth_code == 403:
            return error_response(auth_error, auth_code)
        return error_response(
            f"{auth_error} {remaining} attempt(s) remaining before temporary lock.",
            401,
        )

    clear_login_attempt(identifier)
    db.commit()
    access_token, refresh_token = build_admin_tokens(
        admin_row["admin_id"],
        admin_row["role"],
        admin_row.get("token_version", 0),
    )
    return make_auth_response(
        admin_payload=serialize_admin_payload(
            admin_id=admin_row["admin_id"],
            full_name=admin_row["full_name"],
            username=admin_row["username"],
            role=admin_row["role"],
            is_active=admin_row["admin_is_active"],
            login_method="rfid",
        ),
        access_token=access_token,
        refresh_token=refresh_token,
        message="RFID login successful.",
    )


@app.route("/auth/refresh", methods=["POST"])
@jwt_required(refresh=True)
def auth_refresh():
    admin_id = current_admin_id()
    if not admin_id:
        return error_response("Invalid refresh token identity.", 401)

    db = get_db()
    user = db.execute(
        "SELECT admin_id, role, COALESCE(is_active, 1) AS is_active, "
        "COALESCE(token_version, 0) AS token_version "
        "FROM admins WHERE admin_id = ?",
        (admin_id,),
    ).fetchone()
    if not user:
        return error_response("Admin not found.", 404)
    if not bool(user["is_active"]):
        return error_response("Account is deactivated.", 403)

    access_token = create_access_token(
        identity=str(user["admin_id"]),
        additional_claims={
            "role": user["role"],
            "token_version": int(user["token_version"] or 0),
        },
    )
    return make_refresh_response(access_token)


@app.route("/auth/logout", methods=["POST"])
@jwt_required()
def auth_logout():
    claims = get_jwt()
    jti = claims.get("jti")
    token_type = claims.get("type", "access")
    exp = claims.get("exp")
    expires_at = None
    if exp:
        try:
            expires_at = utc_from_timestamp(int(exp)).strftime("%Y-%m-%d %H:%M:%S")
        except (TypeError, ValueError, OSError):
            expires_at = None

    db = get_db()
    if jti:
        db.execute(
            "INSERT OR IGNORE INTO revoked_tokens (jti, token_type, expires_at, admin_id) VALUES (?, ?, ?, ?)",
            (jti, token_type, expires_at, current_admin_id()),
        )
    invalidate_admin_tokens(current_admin_id(), db=db)
    db.commit()
    return make_logout_response()


@app.route("/auth/me", methods=["GET"])
@jwt_required()
def auth_me():
    admin_id = current_admin_id()
    if not admin_id:
        return error_response("Invalid token identity.", 401)

    db = get_db()
    user = db.execute(
        "SELECT admin_id, full_name, username, role, COALESCE(is_active, 1) AS is_active, created_at "
        "FROM admins WHERE admin_id = ?",
        (admin_id,),
    ).fetchone()
    if not user:
        return error_response("Admin not found.", 404)
    if not bool(user["is_active"]):
        return error_response("Account is deactivated.", 403)

    return jsonify({"admin": dict(user)})


@app.route("/auth/admins", methods=["GET"])
@jwt_required()
@roles_required("superadmin")
def auth_admins():
    db = get_db()
    rows = db.execute(
        "SELECT admin_id, full_name, username, role, COALESCE(is_active, 1) AS is_active, created_at "
        "FROM admins ORDER BY datetime(created_at) DESC, admin_id DESC"
    ).fetchall()
    return jsonify([dict(row) for row in rows])


@app.route("/auth/admins/rfid-options", methods=["GET"])
@jwt_required()
@roles_required("superadmin", "staff")
def auth_admin_rfid_options():
    db = get_db()
    rows = db.execute(
        "SELECT admin_id, full_name, username, role, COALESCE(is_active, 1) AS is_active "
        "FROM admins "
        "WHERE COALESCE(is_active, 1) = 1 "
        "ORDER BY LOWER(COALESCE(full_name, username, '')), admin_id ASC"
    ).fetchall()
    return jsonify([dict(row) for row in rows])


@app.route("/auth/admins/<int:admin_id>/role", methods=["PATCH"])
@jwt_required()
@roles_required("superadmin")
def update_admin_role(admin_id):
    data, error = parse_json(["role"])
    if error:
        return error

    role = str(data.get("role", "")).strip().lower()
    if role not in VALID_ADMIN_ROLES:
        return error_response("Invalid role.", 400)

    db = get_db()
    admin_row = db.execute(
        "SELECT admin_id, full_name, username, role, COALESCE(is_active, 1) AS is_active "
        "FROM admins WHERE admin_id = ?",
        (admin_id,),
    ).fetchone()
    if not admin_row:
        return error_response("Admin not found.", 404)

    current_role = str(admin_row["role"]).lower()
    if current_role == role:
        return jsonify({"message": "Role already set."})

    if current_role == "superadmin" and role != "superadmin" and bool(admin_row["is_active"]):
        active_superadmins = db.execute(
            "SELECT COUNT(*) AS count FROM admins "
            "WHERE role = 'superadmin' AND COALESCE(is_active, 1) = 1"
        ).fetchone()["count"]
        if active_superadmins <= 1:
            return error_response("At least one active superadmin is required.", 409)

    db.execute("UPDATE admins SET role = ? WHERE admin_id = ?", (role, admin_id))
    invalidate_admin_tokens(admin_id, db=db)
    log_audit(
        action_type="update",
        table_name="admins",
        record_id=admin_id,
        old_value={"role": current_role},
        new_value={"role": role},
        admin_id=current_admin_id(),
    )
    db.commit()
    return jsonify({"message": "Admin role updated."})


@app.route("/auth/admins/<int:admin_id>/status", methods=["PATCH"])
@jwt_required()
@roles_required("superadmin")
def update_admin_status(admin_id):
    data, error = parse_json(["is_active"])
    if error:
        return error

    parsed_status = parse_bool(data.get("is_active"), default=None)
    if parsed_status is None:
        return error_response("is_active must be a boolean.", 400)
    new_is_active = 1 if parsed_status else 0

    db = get_db()
    admin_row = db.execute(
        "SELECT admin_id, role, COALESCE(is_active, 1) AS is_active, username "
        "FROM admins WHERE admin_id = ?",
        (admin_id,),
    ).fetchone()
    if not admin_row:
        return error_response("Admin not found.", 404)

    current_is_active = int(admin_row["is_active"] or 0)
    if current_is_active == new_is_active:
        return jsonify({"message": "Admin status already set."})

    actor_id = current_admin_id()
    if actor_id == admin_id and new_is_active == 0:
        return error_response("You cannot deactivate your own account.", 409)

    if (
        str(admin_row["role"]).lower() == "superadmin"
        and current_is_active == 1
        and new_is_active == 0
    ):
        active_superadmins = db.execute(
            "SELECT COUNT(*) AS count FROM admins "
            "WHERE role = 'superadmin' AND COALESCE(is_active, 1) = 1"
        ).fetchone()["count"]
        if active_superadmins <= 1:
            return error_response("At least one active superadmin is required.", 409)

    db.execute(
        "UPDATE admins SET is_active = ? WHERE admin_id = ?",
        (new_is_active, admin_id),
    )
    invalidate_admin_tokens(admin_id, db=db)
    log_audit(
        action_type="update",
        table_name="admins",
        record_id=admin_id,
        old_value={"is_active": current_is_active},
        new_value={"is_active": new_is_active},
        admin_id=actor_id,
    )
    db.commit()
    return jsonify({"message": "Admin status updated."})


@app.route("/auth/admins/<int:admin_id>/reset-password", methods=["POST"])
@jwt_required()
@roles_required("superadmin")
def reset_admin_password(admin_id):
    data, error = parse_json(["password"])
    if error:
        return error

    password = str(data.get("password", ""))
    if len(password) < 8:
        return error_response("Password must be at least 8 characters.", 400)

    db = get_db()
    admin_row = db.execute(
        "SELECT admin_id, username FROM admins WHERE admin_id = ?",
        (admin_id,),
    ).fetchone()
    if not admin_row:
        return error_response("Admin not found.", 404)

    password_hash = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode(
        "utf-8"
    )
    db.execute(
        "UPDATE admins SET password_hash = ? WHERE admin_id = ?",
        (password_hash, admin_id),
    )
    invalidate_admin_tokens(admin_id, db=db)
    log_audit(
        action_type="password_reset",
        table_name="admins",
        record_id=admin_id,
        old_value=None,
        new_value={"password_reset": True},
        admin_id=current_admin_id(),
    )
    db.commit()
    return jsonify({"message": "Admin password reset."})


@app.route("/auth/rfid/cards", methods=["GET"])
@jwt_required()
@roles_required("superadmin")
def auth_rfid_cards():
    db = get_db()
    rows = db.execute(
        "SELECT "
        "  arc.card_id, arc.admin_id, arc.rfid_uid, COALESCE(arc.is_active, 1) AS is_active, arc.issued_at, "
        "  a.full_name, a.username, a.role, COALESCE(a.is_active, 1) AS admin_is_active "
        "FROM admin_rfid_cards arc "
        "LEFT JOIN admins a ON a.admin_id = arc.admin_id "
        "ORDER BY datetime(arc.issued_at) DESC, arc.card_id DESC"
    ).fetchall()
    return jsonify([dict(row) for row in rows])


@app.route("/auth/rfid/assign", methods=["POST"])
@jwt_required()
@roles_required("superadmin")
def auth_rfid_assign():
    data, error = parse_json(["admin_id", "rfid_uid"])
    if error:
        return error
    payload, failure_message, status_code = assign_admin_rfid_card_record(
        admin_id=data.get("admin_id"),
        rfid_uid=data.get("rfid_uid"),
        replace_existing=parse_bool(data.get("replace_existing"), default=False),
        actor_admin_id=current_admin_id(),
    )
    if failure_message:
        return error_response(failure_message, status_code)
    get_db().commit()
    return jsonify(payload), status_code


@app.route("/auth/rfid/cards/<int:card_id>", methods=["DELETE"])
@jwt_required()
@roles_required("superadmin")
def auth_rfid_revoke(card_id):
    db = get_db()
    card = db.execute(
        "SELECT card_id, admin_id, rfid_uid FROM admin_rfid_cards WHERE card_id = ?",
        (card_id,),
    ).fetchone()
    if not card:
        return error_response("Admin RFID card not found.", 404)

    old_value = dict(card)
    db.execute("DELETE FROM admin_rfid_cards WHERE card_id = ?", (card_id,))
    log_audit(
        action_type="delete",
        table_name="admin_rfid_cards",
        record_id=card_id,
        old_value=old_value,
        new_value=None,
        admin_id=current_admin_id(),
    )
    db.commit()
    return jsonify({"message": "Admin RFID card revoked."})


@app.route("/members", methods=["POST"])
@jwt_required()
@roles_required("superadmin", "staff")
def add_member():
    data, error = parse_json(["full_name", "contact_number"])
    if error:
        return error

    address_payload, address_error = normalize_member_address_payload(
        data,
        require_complete=True,
    )
    if address_error:
        return error_response(address_error, 400)

    joined_date = normalize_iso_date(data.get("joined_date")) or utc_now().strftime("%Y-%m-%d")
    requested_category = normalize_member_category(data.get("member_category"))
    member_category = requested_category or infer_member_category_from_joined_date(joined_date)

    db = get_db()
    unit_type = normalize_parking_unit_type(data.get("unit_type"))
    registered_parking_slot = (
        normalize_member_text(data.get("registered_parking_slot"))
        or normalize_member_text(data.get("parking_slot"))
    )
    cursor = db.execute(
        "INSERT INTO members "
        "(full_name, house_number, street_address, block_number, lot_number, unit_type, registered_parking_slot, contact_number, email, joined_date, member_category) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (
            data["full_name"].strip(),
            address_payload["house_number"],
            address_payload["street_address"],
            address_payload["block_number"],
            address_payload["lot_number"],
            unit_type,
            registered_parking_slot,
            data["contact_number"].strip(),
            (data.get("email") or "").strip() or None,
            joined_date,
            member_category,
        ),
    )
    member_id = cursor.lastrowid
    log_audit(
        action_type="create",
        table_name="members",
        record_id=member_id,
        old_value=None,
        new_value={
            "member_id": member_id,
            "full_name": data["full_name"].strip(),
            "street_address": address_payload["street_address"],
            "block_number": address_payload["block_number"],
            "lot_number": address_payload["lot_number"],
            "house_number": address_payload["house_number"],
            "unit_type": unit_type,
            "registered_parking_slot": registered_parking_slot,
            "contact_number": data["contact_number"].strip(),
            "email": (data.get("email") or "").strip() or None,
            "joined_date": joined_date,
            "member_category": member_category,
            "status": "active",
        },
        admin_id=current_admin_id(),
    )
    db.commit()

    return jsonify({"message": "Member added", "member_id": member_id}), 201


@app.route("/members", methods=["GET"])
@jwt_required()
@roles_required("superadmin", "staff")
def get_members():
    db = get_db()
    wants_paginated = parse_bool(request.args.get("paginated"), default=False)
    dues_snapshot = monthly_due_schedule_snapshot(db)
    today_iso = utc_now().strftime("%Y-%m-%d")
    current_month_key = utc_now().strftime("%Y-%m")
    select_sql = (
        "SELECT "
        "  m.member_id, m.full_name, m.house_number, m.street_address, m.block_number, m.lot_number, "
        "  m.unit_type, m.registered_parking_slot, "
        "  m.contact_number, m.email, m.status, "
        "  m.total_balance, m.monthly_due, m.joined_date, m.member_category, m.created_at, "
        "  rc.card_id AS rfid_card_id, rc.rfid_uid "
        "FROM members m "
        "LEFT JOIN rfid_cards rc ON rc.card_id = ("
        "  SELECT rc2.card_id FROM rfid_cards rc2 "
        "  WHERE rc2.member_id = m.member_id "
        "  ORDER BY datetime(rc2.issued_at) DESC, rc2.card_id DESC LIMIT 1"
        ") "
    )
    order_sql = "ORDER BY date(COALESCE(m.joined_date, m.created_at)) DESC, m.member_id DESC"

    if wants_paginated:
        limit = parse_int(request.args.get("limit"), default=20, minimum=1, maximum=200)
        offset = parse_int(request.args.get("offset"), default=0, minimum=0)
        total = db.execute("SELECT COUNT(*) AS count FROM members").fetchone()["count"]
        members = db.execute(
            f"{select_sql}{order_sql} LIMIT ? OFFSET ?",
            (limit, offset),
        ).fetchall()
        items = []
        for row in members:
            item = serialize_member_record(row)
            legacy_monthly_due = round(float(item.get("monthly_due") or 0), 2)
            item["legacy_monthly_due"] = legacy_monthly_due
            item["monthly_due"] = round(
                resolve_monthly_due_amount(
                    dues_snapshot["items"],
                    target_date=today_iso,
                    target_month_key=current_month_key,
                    default=legacy_monthly_due,
                ),
                2,
            )
            items.append(item)
        return jsonify(
            {
                "items": items,
                "total": total,
                "limit": limit,
                "offset": offset,
            }
        )

    members = db.execute(f"{select_sql}{order_sql}").fetchall()
    items = []
    for row in members:
        item = serialize_member_record(row)
        legacy_monthly_due = round(float(item.get("monthly_due") or 0), 2)
        item["legacy_monthly_due"] = legacy_monthly_due
        item["monthly_due"] = round(
            resolve_monthly_due_amount(
                dues_snapshot["items"],
                target_date=today_iso,
                target_month_key=current_month_key,
                default=legacy_monthly_due,
            ),
            2,
        )
        items.append(item)
    return jsonify(items)


@app.route("/members/<int:member_id>", methods=["PATCH"])
@jwt_required()
@roles_required("superadmin", "staff")
def update_member(member_id):
    data, error = parse_json()
    if error:
        return error

    db = get_db()
    member = db.execute(
        "SELECT member_id, full_name, house_number, street_address, block_number, lot_number, "
        "unit_type, registered_parking_slot, contact_number, email, monthly_due, joined_date, member_category, status "
        "FROM members WHERE member_id = ?",
        (member_id,),
    ).fetchone()
    if not member:
        return error_response("Member not found.", 404)

    updates = {}
    if "full_name" in data:
        full_name = str(data.get("full_name") or "").strip()
        if not full_name:
            return error_response("full_name cannot be empty.", 400)
        updates["full_name"] = full_name
    if "contact_number" in data:
        updates["contact_number"] = str(data.get("contact_number") or "").strip() or None
    if "email" in data:
        updates["email"] = str(data.get("email") or "").strip() or None
    if "unit_type" in data:
        raw_unit_type = str(data.get("unit_type") or "").strip()
        normalized_unit_type = normalize_parking_unit_type(raw_unit_type)
        if raw_unit_type and not normalized_unit_type:
            return error_response("unit_type must be inner_unit, inner_end_unit, or corner_unit.", 400)
        updates["unit_type"] = normalized_unit_type
    if "registered_parking_slot" in data or "parking_slot" in data:
        updates["registered_parking_slot"] = (
            normalize_member_text(data.get("registered_parking_slot"))
            or normalize_member_text(data.get("parking_slot"))
        )
    if "joined_date" in data:
        joined_date = normalize_iso_date(data.get("joined_date"))
        if not joined_date:
            return error_response("joined_date must be a valid date.", 400)
        updates["joined_date"] = joined_date
    if "member_category" in data:
        requested_category = normalize_member_category(data.get("member_category"))
        raw_category = str(data.get("member_category") or "").strip().lower()
        if raw_category not in {"", "auto"} and not requested_category:
            return error_response("member_category must be 'new', 'old', or 'auto'.", 400)
        updates["member_category"] = requested_category or infer_member_category_from_joined_date(
            updates.get("joined_date") or member["joined_date"] or utc_now().strftime("%Y-%m-%d")
        )
    if any(field in data for field in ("street_address", "block_number", "lot_number", "house_number")):
        address_payload, address_error = normalize_member_address_payload(
            data,
            existing_record=dict(member),
            require_complete=True,
        )
        if address_error:
            return error_response(address_error, 400)
        updates["street_address"] = address_payload["street_address"]
        updates["block_number"] = address_payload["block_number"]
        updates["lot_number"] = address_payload["lot_number"]
        updates["house_number"] = address_payload["house_number"]

    if not updates:
        return error_response(
            "No updatable fields provided. Use full_name, street_address, block_number, lot_number, unit_type, registered_parking_slot, contact_number, email, joined_date, or member_category.",
            400,
        )

    changed_columns = {k: v for k, v in updates.items() if member[k] != v}
    if not changed_columns:
        return jsonify({"message": "Member already up to date."})

    set_clause = ", ".join(f"{column} = ?" for column in changed_columns.keys())
    db.execute(
        f"UPDATE members SET {set_clause} WHERE member_id = ?",
        (*changed_columns.values(), member_id),
    )
    log_audit(
        action_type="update",
        table_name="members",
        record_id=member_id,
        old_value={key: member[key] for key in changed_columns.keys()},
        new_value=changed_columns,
        admin_id=current_admin_id(),
    )
    db.commit()
    return jsonify({"message": "Member updated."})


@app.route("/members/<int:member_id>/status", methods=["PATCH"])
@jwt_required()
@roles_required("superadmin", "staff")
def update_member_status(member_id):
    data, error = parse_json(["status"])
    if error:
        return error

    new_status = parse_member_status(data.get("status"))
    if new_status is None:
        return error_response("status must be either 'active' or 'inactive'.", 400)

    db = get_db()
    member = db.execute(
        "SELECT member_id, status FROM members WHERE member_id = ?",
        (member_id,),
    ).fetchone()
    if not member:
        return error_response("Member not found.", 404)

    current_status = parse_member_status(member["status"]) or "active"
    if current_status == new_status:
        return jsonify({"message": "Member status already set."})

    db.execute(
        "UPDATE members SET status = ? WHERE member_id = ?",
        (new_status, member_id),
    )
    log_audit(
        action_type="update",
        table_name="members",
        record_id=member_id,
        old_value={"status": current_status},
        new_value={"status": new_status},
        admin_id=current_admin_id(),
    )
    db.commit()
    return jsonify({"message": "Member status updated."})


@app.route("/rfid/scan", methods=["POST"])
@jwt_required()
@roles_required("superadmin", "staff")
def scan():
    data, error = parse_json(["rfid_uid"])
    if error:
        return error

    payload, failure_message, status_code = ingest_rfid_event(
        uid=data.get("rfid_uid"),
        requested_access_type=data.get("access_type", "auto"),
        source="dashboard",
        reader_id=data.get("reader_id"),
        allow_unknown=False,
        audit_admin_id=current_admin_id(),
    )
    if failure_message:
        return error_response(failure_message, status_code)
    return jsonify(payload), status_code


@app.route("/rfid/ingest", methods=["POST"])
def rfid_ingest():
    if not str(app.config.get("HOA_RFID_INGEST_KEY") or "").strip():
        return error_response("RFID ingest key is not configured.", 503)
    if not validate_rfid_ingest_key():
        return error_response("Unauthorized RFID ingest key.", 401)

    data, error = parse_json(["rfid_uid"])
    if error:
        return error

    payload, failure_message, status_code = ingest_rfid_event(
        uid=data.get("rfid_uid"),
        requested_access_type=data.get("access_type", "auto"),
        source="ingest",
        reader_id=data.get("reader_id"),
        allow_unknown=True,
        audit_admin_id=None,
    )
    if failure_message:
        return error_response(failure_message, status_code)
    return jsonify(payload), status_code


@app.route("/rfid/cards", methods=["GET"])
@jwt_required()
@roles_required("superadmin", "staff")
def rfid_cards():
    db = get_db()
    rows = db.execute(
        "SELECT "
        "  rc.card_id, rc.member_id, rc.rfid_uid, rc.issued_at, "
        "  m.full_name, m.house_number, COALESCE(m.status, 'active') AS member_status "
        "FROM rfid_cards rc "
        "LEFT JOIN members m ON m.member_id = rc.member_id "
        "ORDER BY datetime(rc.issued_at) DESC, rc.card_id DESC"
    ).fetchall()
    return jsonify([dict(row) for row in rows])


@app.route("/rfid/cards/assign", methods=["POST"])
@jwt_required()
@roles_required("superadmin", "staff")
def assign_rfid_card():
    data, error = parse_json(["member_id", "rfid_uid"])
    if error:
        return error
    payload, failure_message, status_code = assign_member_rfid_card_record(
        member_id=data.get("member_id"),
        rfid_uid=data.get("rfid_uid"),
        replace_existing=parse_bool(data.get("replace_existing"), default=False),
        actor_admin_id=current_admin_id(),
    )
    if failure_message:
        return error_response(failure_message, status_code)
    get_db().commit()
    return jsonify(payload), status_code


@app.route("/rfid/reader/status", methods=["GET"])
@jwt_required()
@roles_required("superadmin", "staff")
def rfid_reader_status():
    return jsonify(get_local_rfid_reader_status())


@app.route("/rfid/reader/read", methods=["POST"])
@jwt_required()
@roles_required("superadmin", "staff")
def rfid_reader_read():
    reader_status = get_local_rfid_reader_status()
    if not (
        reader_status.get("enabled")
        and reader_status.get("supported")
        and reader_status.get("connected")
    ):
        return jsonify(
            {
                "captured": False,
                "message": reader_status.get("message")
                or "Local RFID reader is not ready.",
                "reader_status": reader_status,
            }
        )

    if not LOCAL_RFID_READER_LOCK.acquire(blocking=False):
        return jsonify(
            {
                "captured": False,
                "busy": True,
                "message": "Local RFID reader is busy reading another request.",
                "reader_status": reader_status,
            }
        )

    try:
        result = read_local_rfid_reader_until_card()
    except RFIDReaderNotFoundError:
        return jsonify(
            {
                "captured": False,
                "message": "No compatible local RFID reader was detected on this PC.",
                "reader_status": get_local_rfid_reader_status(),
            }
        )
    except Exception as exc:
        return error_response(f"Local RFID reader error: {exc}", 500)
    finally:
        LOCAL_RFID_READER_LOCK.release()

    return jsonify(read_local_rfid_reader_response_payload(result))


@app.route("/rfid/enrollment/session", methods=["GET"])
@jwt_required()
@roles_required("superadmin", "staff")
def rfid_enrollment_session():
    db = get_db()
    actor_admin_id = current_admin_id()
    current_session = get_latest_rfid_enrollment_session_for_admin(db, actor_admin_id)
    active_session = get_active_rfid_enrollment_session(db)
    busy = bool(
        active_session
        and int(active_session["requested_by"] or 0) != int(actor_admin_id or 0)
    )
    db.commit()
    return jsonify(
        {
            "session": serialize_rfid_enrollment_session(current_session),
            "busy": busy,
            "active_session": (
                serialize_rfid_enrollment_session(active_session) if busy else None
            ),
        }
    )


@app.route("/rfid/enrollment/start", methods=["POST"])
@jwt_required()
@roles_required("superadmin", "staff")
def rfid_enrollment_start():
    db = get_db()
    actor_admin_id = current_admin_id()
    pending_session = get_pending_rfid_enrollment_session_for_admin(db, actor_admin_id)
    if pending_session:
        db.commit()
        return jsonify(
            {
                "message": "RFID capture already waiting for the next scan.",
                "session": serialize_rfid_enrollment_session(pending_session),
            }
        )

    active_session = get_active_rfid_enrollment_session(db)
    if active_session and int(active_session["requested_by"] or 0) != int(
        actor_admin_id or 0
    ):
        db.commit()
        return error_response(
            "Another RFID capture is already waiting for the next scan. Try again after it finishes or is cancelled.",
            409,
        )

    expires_at = (
        utc_now()
        + timedelta(
            seconds=parse_int(
                app.config.get("HOA_RFID_ENROLLMENT_WINDOW_SECONDS"),
                default=90,
                minimum=15,
                maximum=300,
            )
        )
    ).strftime("%Y-%m-%d %H:%M:%S")
    cursor = db.execute(
        "INSERT INTO rfid_enrollment_sessions (requested_by, status, expires_at) "
        "VALUES (?, 'pending', ?)",
        (actor_admin_id, expires_at),
    )
    session = db.execute(
        f"{rfid_enrollment_session_select_sql()} "
        "WHERE res.enrollment_id = ? LIMIT 1",
        (cursor.lastrowid,),
    ).fetchone()
    db.commit()
    return (
        jsonify(
            {
                "message": "RFID capture started. Tap the card on the scanner now.",
                "session": serialize_rfid_enrollment_session(session),
            }
        ),
        201,
    )


@app.route("/rfid/enrollment/read", methods=["POST"])
@jwt_required()
@roles_required("superadmin", "staff")
def rfid_enrollment_read():
    db = get_db()
    actor_admin_id = current_admin_id()
    session = get_pending_rfid_enrollment_session_for_admin(db, actor_admin_id)
    if not session:
        latest_session = get_latest_rfid_enrollment_session_for_admin(db, actor_admin_id)
        db.commit()
        return jsonify(
            {
                "captured": False,
                "message": "No pending RFID capture is active right now.",
                "session": serialize_rfid_enrollment_session(latest_session),
                "reader_status": get_local_rfid_reader_status(),
            }
        )

    reader_status = get_local_rfid_reader_status()
    if not (
        reader_status.get("enabled")
        and reader_status.get("supported")
        and reader_status.get("connected")
    ):
        db.commit()
        return jsonify(
            {
                "captured": False,
                "message": reader_status.get("message")
                or "Local RFID reader is not ready.",
                "session": serialize_rfid_enrollment_session(session),
                "reader_status": reader_status,
            }
        )

    if not LOCAL_RFID_READER_LOCK.acquire(blocking=False):
        db.commit()
        return jsonify(
            {
                "captured": False,
                "busy": True,
                "message": "Local RFID reader is busy reading another request.",
                "session": serialize_rfid_enrollment_session(session),
                "reader_status": reader_status,
            }
        )

    try:
        result = read_local_rfid_reader_until_card()
    except RFIDReaderNotFoundError:
        reader_status = get_local_rfid_reader_status()
        db.commit()
        return jsonify(
            {
                "captured": False,
                "message": reader_status.get("message")
                or "No compatible local RFID reader was detected on this PC.",
                "session": serialize_rfid_enrollment_session(session),
                "reader_status": reader_status,
            }
        )
    except Exception as exc:
        db.commit()
        return error_response(f"Local RFID reader error: {exc}", 500)
    finally:
        LOCAL_RFID_READER_LOCK.release()

    read_payload = read_local_rfid_reader_response_payload(
        result,
        message=(
            "RFID card captured from the connected local reader."
            if result.uid
            else "Waiting for card tap on the connected RFID reader."
        ),
    )

    if not result.uid:
        db.commit()
        return jsonify(
            {
                **read_payload,
                "session": serialize_rfid_enrollment_session(session),
            }
        )

    device = result.device if getattr(result, "device", None) else None
    reader_label = (
        str(getattr(device, "serial_number", "") or "").strip()
        or str(getattr(device, "product", "") or "").strip()
        or "local_reader"
    )
    updated_session = attach_scan_to_pending_rfid_enrollment_session(
        db,
        result.uid,
        source="local_reader",
        reader_id=reader_label,
    )
    db.commit()
    return jsonify(
        {
            **read_payload,
            "session": serialize_rfid_enrollment_session(updated_session),
        }
    )


@app.route("/rfid/enrollment/cancel", methods=["POST"])
@jwt_required()
@roles_required("superadmin", "staff")
def rfid_enrollment_cancel():
    db = get_db()
    actor_admin_id = current_admin_id()
    session = get_pending_rfid_enrollment_session_for_admin(db, actor_admin_id)
    if not session:
        return error_response("No pending RFID capture was found.", 404)

    db.execute(
        "UPDATE rfid_enrollment_sessions SET status = 'cancelled' WHERE enrollment_id = ?",
        (session["enrollment_id"],),
    )
    updated_session = db.execute(
        f"{rfid_enrollment_session_select_sql()} "
        "WHERE res.enrollment_id = ? LIMIT 1",
        (session["enrollment_id"],),
    ).fetchone()
    db.commit()
    return jsonify(
        {
            "message": "RFID capture cancelled.",
            "session": serialize_rfid_enrollment_session(updated_session),
        }
    )

@app.route("/rfid/enrollment/assign", methods=["POST"])
@jwt_required()
@roles_required("superadmin", "staff")
def rfid_enrollment_assign():
    data, error = parse_json(["target_type", "target_id"])
    if error:
        return error

    target_type = str(data.get("target_type") or "").strip().lower()
    if target_type not in {"member", "admin"}:
        return error_response("target_type must be either 'member' or 'admin'.", 400)

    target_id = parse_int(data.get("target_id"), default=None, minimum=1)
    if not target_id:
        return error_response("target_id must be a positive integer.", 400)

    session_id = parse_int(data.get("session_id"), default=None, minimum=1)
    replace_existing = parse_bool(data.get("replace_existing"), default=True)
    db = get_db()
    actor_admin_id = current_admin_id()
    if session_id:
        session = db.execute(
            f"{rfid_enrollment_session_select_sql()} "
            "WHERE res.enrollment_id = ? AND res.requested_by = ? LIMIT 1",
            (session_id, actor_admin_id),
        ).fetchone()
    else:
        session = get_latest_rfid_enrollment_session_for_admin(db, actor_admin_id)
    if not session:
        return error_response("RFID capture session not found.", 404)

    session_status = str(session["status"] or "").strip().lower()
    scanned_uid = normalize_rfid_uid(session["scanned_rfid_uid"])
    if session_status == "assigned":
        return error_response("This captured RFID card was already assigned.", 409)
    if session_status != "completed" or not scanned_uid:
        return error_response(
            "No captured RFID card is ready yet. Start a capture and tap the card on the scanner first.",
            409,
        )

    if target_type == "admin":
        payload, failure_message, status_code = assign_admin_rfid_card_record(
            admin_id=target_id,
            rfid_uid=scanned_uid,
            replace_existing=replace_existing,
            actor_admin_id=actor_admin_id,
        )
    else:
        payload, failure_message, status_code = assign_member_rfid_card_record(
            member_id=target_id,
            rfid_uid=scanned_uid,
            replace_existing=replace_existing,
            actor_admin_id=actor_admin_id,
        )
    if failure_message:
        return error_response(failure_message, status_code)

    assigned_at = current_time_sql()
    db.execute(
        "UPDATE rfid_enrollment_sessions "
        "SET status = 'assigned', assigned_target_type = ?, assigned_target_id = ?, assigned_at = ? "
        "WHERE enrollment_id = ?",
        (target_type, target_id, assigned_at, session["enrollment_id"]),
    )
    updated_session = db.execute(
        f"{rfid_enrollment_session_select_sql()} "
        "WHERE res.enrollment_id = ? LIMIT 1",
        (session["enrollment_id"],),
    ).fetchone()
    db.commit()
    return (
        jsonify(
            {
                **payload,
                "captured_uid": scanned_uid,
                "session": serialize_rfid_enrollment_session(updated_session),
            }
        ),
        status_code,
    )


@app.route("/rfid/cards/member/<int:member_id>", methods=["DELETE"])
@jwt_required()
@roles_required("superadmin", "staff")
def revoke_rfid_card(member_id):
    db = get_db()
    card = db.execute(
        "SELECT card_id, member_id, rfid_uid FROM rfid_cards WHERE member_id = ? "
        "ORDER BY datetime(issued_at) DESC, card_id DESC LIMIT 1",
        (member_id,),
    ).fetchone()
    if not card:
        return error_response("No RFID card assigned to this member.", 404)

    old_value = dict(card)
    db.execute("DELETE FROM rfid_cards WHERE card_id = ?", (card["card_id"],))
    log_audit(
        action_type="delete",
        table_name="rfid_cards",
        record_id=card["card_id"],
        old_value=old_value,
        new_value=None,
        admin_id=current_admin_id(),
    )
    db.commit()
    return jsonify(
        {
            "message": "RFID card revoked.",
            "card": {
                "card_id": card["card_id"],
                "member_id": card["member_id"],
                "rfid_uid": card["rfid_uid"],
            },
        }
    )


@app.route("/meetings/sessions", methods=["GET"])
@jwt_required()
@roles_required("superadmin", "staff")
def meeting_sessions():
    db = get_db()
    limit = parse_int(request.args.get("limit"), default=20, minimum=1, maximum=200)
    rows = db.execute(
        "SELECT "
        "  ms.session_id, ms.title, ms.status, ms.started_at, ms.ended_at, ms.created_by, "
        "  COALESCE(a.full_name, 'System') AS created_by_name, "
        "  COALESCE(att.total_attendance, 0) AS total_attendance "
        "FROM meeting_sessions ms "
        "LEFT JOIN admins a ON a.admin_id = ms.created_by "
        "LEFT JOIN ("
        "  SELECT session_id, COUNT(*) AS total_attendance "
        "  FROM meeting_attendance GROUP BY session_id"
        ") att ON att.session_id = ms.session_id "
        "ORDER BY datetime(ms.started_at) DESC, ms.session_id DESC "
        "LIMIT ?",
        (limit,),
    ).fetchall()
    return jsonify([dict(row) for row in rows])


@app.route("/meetings/sessions", methods=["POST"])
@jwt_required()
@roles_required("superadmin", "staff")
def start_meeting_session():
    data = request.get_json(silent=True) or {}
    title = str(data.get("title") or "").strip()
    if not title:
        title = f"HOA Meeting {utc_now().strftime('%Y-%m-%d %H:%M')}"

    db = get_db()
    active = get_active_meeting_session(db)
    if active:
        return error_response(
            f"Meeting '{active['title']}' is already active. Close it first.",
            409,
        )

    cursor = db.execute(
        "INSERT INTO meeting_sessions (title, status, created_by) VALUES (?, 'active', ?)",
        (title, current_admin_id()),
    )
    session_id = cursor.lastrowid
    session = db.execute(
        "SELECT session_id, title, status, started_at, ended_at, created_by "
        "FROM meeting_sessions WHERE session_id = ?",
        (session_id,),
    ).fetchone()
    log_audit(
        action_type="create",
        table_name="meeting_sessions",
        record_id=session_id,
        old_value=None,
        new_value=dict(session),
        admin_id=current_admin_id(),
    )
    db.commit()
    return jsonify({"message": "Meeting session started.", "session": dict(session)}), 201


@app.route("/meetings/sessions/active", methods=["GET"])
@jwt_required()
@roles_required("superadmin", "staff")
def active_meeting_session():
    db = get_db()
    session = get_active_meeting_session(db)
    if not session:
        return jsonify({"active": None})

    attendance_count = db.execute(
        "SELECT COUNT(*) AS count FROM meeting_attendance WHERE session_id = ?",
        (session["session_id"],),
    ).fetchone()["count"]
    return jsonify({"active": {**dict(session), "attendance_count": attendance_count}})


@app.route("/meetings/sessions/<int:session_id>/close", methods=["POST"])
@jwt_required()
@roles_required("superadmin", "staff")
def close_meeting_session(session_id):
    db = get_db()
    session = db.execute(
        "SELECT session_id, title, status, started_at, ended_at FROM meeting_sessions WHERE session_id = ?",
        (session_id,),
    ).fetchone()
    if not session:
        return error_response("Meeting session not found.", 404)
    if str(session["status"]).strip().lower() != "active":
        return error_response("Meeting session is already closed.", 409)

    db.execute(
        "UPDATE meeting_sessions SET status = 'closed', ended_at = datetime('now') WHERE session_id = ?",
        (session_id,),
    )
    updated = db.execute(
        "SELECT session_id, title, status, started_at, ended_at FROM meeting_sessions WHERE session_id = ?",
        (session_id,),
    ).fetchone()
    log_audit(
        action_type="update",
        table_name="meeting_sessions",
        record_id=session_id,
        old_value=dict(session),
        new_value=dict(updated),
        admin_id=current_admin_id(),
    )
    db.commit()
    return jsonify({"message": "Meeting session closed.", "session": dict(updated)})


@app.route("/meetings/attendance/rfid", methods=["POST"])
def meeting_attendance_rfid():
    authorized = False
    actor_admin_id = None
    ingest_key_configured = bool(str(app.config.get("HOA_RFID_INGEST_KEY") or "").strip())
    if ingest_key_configured and validate_rfid_ingest_key():
        authorized = True
    else:
        try:
            verify_jwt_in_request()
            if get_jwt().get("role") in {"superadmin", "staff"}:
                authorized = True
                actor_admin_id = current_admin_id()
        except Exception:
            authorized = False

    if not authorized:
        return error_response("Unauthorized meeting RFID request.", 401)

    data, error = parse_json(["rfid_uid"])
    if error:
        return error

    session_id = parse_int(data.get("session_id"), default=None, minimum=1)
    payload, failure_message, status_code = mark_meeting_attendance(
        uid=data.get("rfid_uid"),
        session_id=session_id,
        reader_id=data.get("reader_id"),
        source=data.get("source") or "meeting_rfid",
    )
    if failure_message:
        return error_response(failure_message, status_code)

    if payload.get("result") == "marked_present":
        db = get_db()
        log_audit(
            action_type="meeting_attendance_scan",
            table_name="meeting_attendance",
            record_id=payload["attendance_id"],
            old_value=None,
            new_value=payload,
            admin_id=actor_admin_id,
        )
        db.commit()

    return jsonify(payload), status_code


@app.route("/finance/payments", methods=["POST"])
@app.route("/finance/contribute", methods=["POST"])
@jwt_required()
@roles_required("superadmin", "staff")
def add_contribution():
    data, error = parse_json(["member_id", "amount"])
    if error:
        return error

    member_id = parse_int(data.get("member_id"), default=None, minimum=1)
    if not member_id:
        return error_response("member_id must be a positive integer.", 400)

    amount = parse_amount(data["amount"])
    if amount is None:
        return error_response("Amount must be a positive number.", 400)

    payment_method = (data.get("payment_method") or "").strip() or None
    reference_no = (data.get("reference_no") or "").strip() or None

    payment_scope = normalize_payment_scope(
        data.get("payment_scope") or data.get("allocation_type") or "current"
    )
    if payment_scope is None:
        return error_response(
            "payment_scope must be one of: current, advance, arrears, plan, rental.",
            400,
        )
    coverage_mode = normalize_payment_coverage_mode(data.get("coverage_mode"), default="monthly")

    current_month = utc_now().strftime("%Y-%m")
    billing_month = normalize_month_key(data.get("billing_month"))
    if billing_month is None:
        billing_month = current_month

    db = get_db()
    member = db.execute(
        "SELECT member_id, full_name, total_balance, COALESCE(monthly_due, 0) AS monthly_due, "
        "joined_date, member_category "
        "FROM members WHERE member_id = ?",
        (member_id,),
    ).fetchone()
    if not member:
        return error_response("Member not found.", 404)

    dues_schedule = monthly_due_schedule_snapshot(db)
    member_joined_date = normalize_iso_date(member["joined_date"]) or utc_now().strftime("%Y-%m-%d")
    member_category = normalize_member_category(member["member_category"]) or infer_member_category_from_joined_date(
        member_joined_date
    )
    dues_count = db.execute(
        "SELECT COUNT(*) AS count FROM contributions WHERE member_id = ?",
        (member_id,),
    ).fetchone()["count"]

    minimum_due_amount = 0.0
    coverage_months = 1
    billing_month_start = billing_month
    membership_fee_amount = 0.0
    contribution_amount = round(float(amount), 2)

    if payment_scope in {"current", "advance"}:
        coverage_months, billing_month_start = payment_coverage_months(
            coverage_mode,
            billing_month=billing_month,
            joined_date=member_joined_date,
            reference_datetime=utc_now(),
        )
        current_due_amount = round(
            resolve_monthly_due_amount(
                dues_schedule.get("items", []),
                target_date=utc_now().strftime("%Y-%m-%d"),
                target_month_key=billing_month_start,
                default=float(member["monthly_due"] or 0),
            ),
            2,
        )
        minimum_due_amount = round(current_due_amount * coverage_months, 2)

        if member_category == "new" and int(dues_count or 0) == 0:
            if coverage_months < NEW_MEMBER_MIN_ADVANCE_MONTHS:
                return error_response(
                    "New members must pay at least 6 months in advance plus the Php 1,000 membership fee.",
                    400,
                )
            membership_fee_amount = round(NEW_MEMBER_MEMBERSHIP_FEE, 2)

        required_total_amount = round(minimum_due_amount + membership_fee_amount, 2)
        if round(float(amount), 2) + 0.009 < required_total_amount:
            return error_response(
                (
                    f"Amount must be at least {required_total_amount:.2f}. "
                    f"This covers {coverage_months} month(s)"
                    + (
                        f" plus the Php {membership_fee_amount:.2f} membership fee"
                        if membership_fee_amount > 0
                        else ""
                    )
                    + ". Any excess on dues will carry forward."
                ),
                400,
            )
        contribution_amount = round(float(amount) - membership_fee_amount, 2)
    elif payment_scope == "arrears":
        coverage_mode = "monthly"
        coverage_months = 1
        billing_month_start = billing_month

    contribution_cursor = db.execute(
        "INSERT INTO contributions "
        "(member_id, amount, payment_method, reference_no, billing_month, allocation_type, coverage_mode, coverage_months) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (
            member_id,
            contribution_amount,
            payment_method,
            reference_no,
            billing_month_start,
            payment_scope,
            coverage_mode,
            coverage_months,
        ),
    )
    inserted_ids = [int(contribution_cursor.lastrowid)]

    membership_fee_transaction_id = None
    if membership_fee_amount > 0.009:
        membership_fee_transaction_id = upsert_transaction_record(
            db,
            tx_type="income",
            amount=membership_fee_amount,
            recorded_by=current_admin_id(),
            description=f"Membership Fee - {member['full_name']}",
            transaction_group="membership_fee",
            member_id=member_id,
        )

    db.execute(
        "UPDATE members SET total_balance = total_balance + ? WHERE member_id = ?",
        (contribution_amount, member_id),
    )

    new_balance = float(member["total_balance"] or 0) + contribution_amount
    log_audit(
        action_type="create",
        table_name="contributions",
        record_id=inserted_ids[0] if inserted_ids else None,
        old_value=None,
        new_value={
            "member_id": member_id,
            "amount_total": round(amount, 2),
            "dues_amount": contribution_amount,
            "coverage_mode": coverage_mode,
            "coverage_months": coverage_months,
            "payment_scope": payment_scope,
            "billing_month_reference": billing_month_start,
            "allocation_strategy": "running_credit_fifo",
            "contribution_ids": inserted_ids,
            "payment_method": payment_method,
            "reference_no": reference_no,
            "minimum_due_amount": minimum_due_amount,
            "membership_fee_amount": membership_fee_amount,
            "membership_fee_transaction_id": membership_fee_transaction_id,
            "member_category": member_category,
            "new_member_balance": round(new_balance, 2),
        },
        admin_id=current_admin_id(),
    )
    db.commit()
    return (
        jsonify(
            {
                "message": (
                    "Outstanding balance payment recorded. It will reduce the member's total arrears balance."
                    if payment_scope == "arrears"
                    else (
                        "Payment recorded. The member ledger will apply the dues coverage and carry any excess forward."
                        if membership_fee_amount <= 0
                        else "New member package recorded. Dues will carry forward and the membership fee was logged separately."
                    )
                ),
                "member_id": member_id,
                "payment_scope": payment_scope,
                "coverage_mode": coverage_mode,
                "coverage_months": coverage_months,
                "billing_month_start": billing_month_start,
                "contribution_ids": inserted_ids,
                "total_amount": round(amount, 2),
                "dues_amount": round(contribution_amount, 2),
                "membership_fee_amount": membership_fee_amount,
                "minimum_due_amount": minimum_due_amount,
            }
        ),
        201,
    )


@app.route("/finance/member/<int:member_id>", methods=["GET"])
@jwt_required()
@roles_required("superadmin", "staff")
def member_finance(member_id):
    db = get_db()
    contributions = db.execute(
        "SELECT contribution_id, member_id, amount, payment_method, reference_no, "
        "billing_month, allocation_type, coverage_mode, coverage_months, contributed_at "
        "FROM contributions WHERE member_id = ? "
        "ORDER BY datetime(contributed_at) DESC, contribution_id DESC",
        (member_id,),
    ).fetchall()
    return jsonify([dict(row) for row in contributions])


@app.route("/finance/transaction", methods=["POST"])
@jwt_required()
@roles_required("superadmin", "staff")
def add_transaction():
    data, error = parse_json(["type", "amount"])
    if error:
        return error

    tx_type = data["type"].strip().lower()
    if tx_type not in VALID_TRANSACTION_TYPES:
        return error_response("Invalid type. Use 'income' or 'expense'.", 400)

    amount = parse_amount(data["amount"])
    if amount is None:
        return error_response("Amount must be a positive number.", 400)

    recorded_by = current_admin_id()
    if not recorded_by:
        return error_response("Unable to resolve authenticated admin.", 401)

    db = get_db()
    member_id = parse_int(data.get("member_id"), default=None, minimum=1)
    if member_id:
        member = db.execute(
            "SELECT member_id FROM members WHERE member_id = ?",
            (member_id,),
        ).fetchone()
        if not member:
            return error_response("Member not found.", 404)

    transaction_group = normalize_transaction_group(data.get("transaction_group"))
    related_document_id = parse_int(data.get("related_document_id"), default=None, minimum=1)
    related_document_type = None
    related_member_name = None
    related_house_number = None
    if (
        transaction_group in CONSTRUCTION_BOND_HELD_GROUPS
        or transaction_group in CONSTRUCTION_ADMIN_FEE_GROUPS
    ) and not related_document_id:
        return error_response(
            "Permit-related financial entries must reference a work permit document.",
            400,
        )
    if transaction_group == "construction_bond_release" and not related_document_id:
        return error_response(
            "Construction bond return entries must reference the related Construction Bond Release document.",
            400,
        )
    if transaction_group in INCOME_ONLY_TRANSACTION_GROUPS and tx_type != "income":
        return error_response(
            f"{transaction_group_label(transaction_group)} must be recorded as income.",
            400,
        )
    if transaction_group in EXPENSE_ONLY_TRANSACTION_GROUPS and tx_type != "expense":
        return error_response(
            f"{transaction_group_label(transaction_group)} must be recorded as expense.",
            400,
        )
    if related_document_id:
        doc = db.execute(
            "SELECT d.document_id, d.file_type, d.member_id, m.full_name AS member_name, m.house_number "
            "FROM documents d "
            "LEFT JOIN members m ON m.member_id = d.member_id "
            "WHERE d.document_id = ?",
            (related_document_id,),
        ).fetchone()
        if not doc:
            return error_response("Related document not found.", 404)
        related_document_type = normalize_document_category(doc["file_type"])
        related_member_name = doc["member_name"]
        related_house_number = doc["house_number"]
        if member_id and parse_int(doc["member_id"], default=None, minimum=1) not in {None, member_id}:
            return error_response(
                "The selected document belongs to a different member record.",
                409,
            )
        if (
            transaction_group in CONSTRUCTION_BOND_HELD_GROUPS
            or transaction_group in CONSTRUCTION_ADMIN_FEE_GROUPS
        ) and related_document_type != "work_permit":
            return error_response(
                "Permit-related transaction groups must point to a work permit document.",
                400,
            )
        if transaction_group == "construction_bond_release" and related_document_type != CONSTRUCTION_RELEASE_TYPE:
            return error_response(
                "Construction bond return entries must point to a Construction Bond Release document.",
                400,
            )
        if member_id is None:
            member_id = parse_int(doc["member_id"], default=None, minimum=1)

    description = (data.get("description") or "").strip() or None
    if tx_type == "expense" and not description:
        return error_response("Description is required for expense entries.", 400)
    if transaction_group == "fine_income" and not description:
        return error_response("Description is required for fine or penalty entries.", 400)
    if not description and transaction_group in CONSTRUCTION_BOND_HELD_GROUPS:
        description = build_work_permit_package_description(
            related_member_name,
            related_house_number,
            "Construction Bond",
        )
    elif not description and transaction_group in CONSTRUCTION_ADMIN_FEE_GROUPS:
        description = build_work_permit_package_description(
            related_member_name,
            related_house_number,
            "Admin Fee",
        )
    elif not description and transaction_group == "construction_bond_release":
        description = build_work_permit_package_description(
            related_member_name,
            related_house_number,
            "Construction Bond Return",
        )
    elif not description and transaction_group == "parking_fee":
        description = "Parking Fee"
    elif not description and transaction_group == "rental_payment":
        description = "Rental Income"
    elif not description and transaction_group == "membership_fee":
        description = "Membership Fee"
    elif not description and transaction_group == "contribution":
        description = "Contribution"
    elif not description and transaction_group == "general" and tx_type == "income":
        description = "General Income"
    elif not description and transaction_group == "general" and tx_type == "expense":
        description = "General Expense"
    if isinstance(description, tuple):
        description = description[0]
    if not description and tx_type == "expense":
        return error_response("Description is required for expense entries.", 400)

    transaction_id = upsert_transaction_record(
        db,
        tx_type=tx_type,
        amount=amount,
        recorded_by=recorded_by,
        description=description,
        transaction_group=transaction_group,
        member_id=member_id,
        related_document_id=related_document_id,
        related_document_type=related_document_type,
    )
    db.commit()
    return jsonify({"message": "Transaction recorded", "transaction_id": transaction_id}), 201


@app.route("/finance/transactions", methods=["GET"])
@jwt_required()
@roles_required("superadmin", "staff")
def all_transactions():
    db = get_db()
    wants_paginated = parse_bool(request.args.get("paginated"), default=False)
    if not wants_paginated:
        rows = db.execute(
            "SELECT transaction_id, type, description, amount, recorded_by, recorded_at, "
            "transaction_group, member_id, related_document_id, related_document_type "
            "FROM transactions ORDER BY datetime(recorded_at) DESC, transaction_id DESC"
        ).fetchall()
        return jsonify([dict(r) for r in rows])

    limit = parse_int(request.args.get("limit"), default=20, minimum=1, maximum=200)
    offset = parse_int(request.args.get("offset"), default=0, minimum=0)
    category = (request.args.get("category") or "all").strip().lower()
    if category not in {"all", "income", "expense"}:
        return error_response("category must be one of: all, income, expense.", 400)

    ledger_from = (
        "FROM ("
        "  SELECT "
        "    'TXN' AS ref_prefix, "
        "    t.transaction_id AS ref_num, "
        "    t.recorded_at AS event_time, "
        "    COALESCE(t.description, CASE WHEN t.type='income' THEN 'Income Entry' ELSE 'Expense Entry' END) AS description, "
        "    t.type AS category, "
        "    t.amount AS amount, "
        "    'Completed' AS status, "
        "    m.full_name AS member_name, "
        "    t.member_id AS member_id, "
        "    t.transaction_group AS transaction_group, "
        "    t.related_document_id AS related_document_id, "
        "    t.related_document_type AS related_document_type, "
        "    d.file_name AS related_document_name "
        "  FROM transactions t "
        "  LEFT JOIN members m ON m.member_id = t.member_id "
        "  LEFT JOIN documents d ON d.document_id = t.related_document_id "
        "  UNION ALL "
        "  SELECT "
        "    'CON' AS ref_prefix, "
        "    c.contribution_id AS ref_num, "
        "    c.contributed_at AS event_time, "
        "    NULL AS description, "
        "    'income' AS category, "
        "    c.amount AS amount, "
        "    'Completed' AS status, "
        "    m.full_name AS member_name, "
        "    c.member_id AS member_id, "
        "    'contribution' AS transaction_group, "
        "    NULL AS related_document_id, "
        "    NULL AS related_document_type, "
        "    NULL AS related_document_name "
        "  FROM contributions c "
        "  LEFT JOIN members m ON m.member_id = c.member_id"
        ") ledger "
    )

    conditions = []
    params = []
    if category != "all":
        conditions.append("ledger.category = ?")
        params.append(category)
    where_sql = f"WHERE {' AND '.join(conditions)} " if conditions else ""

    total = db.execute(
        f"SELECT COUNT(*) AS count {ledger_from}{where_sql}",
        tuple(params),
    ).fetchone()["count"]
    rows = db.execute(
        "SELECT "
        "  ledger.ref_prefix, ledger.ref_num, ledger.event_time, ledger.description, "
        "  ledger.category, ledger.amount, ledger.status, ledger.member_name, ledger.member_id, "
        "  ledger.transaction_group, ledger.related_document_id, ledger.related_document_type, ledger.related_document_name "
        f"{ledger_from}{where_sql}"
        "ORDER BY datetime(ledger.event_time) DESC, ledger.ref_num DESC "
        "LIMIT ? OFFSET ?",
        (*params, limit, offset),
    ).fetchall()

    items = []
    for row in rows:
        payload = dict(row)
        ref_prefix = payload.pop("ref_prefix")
        ref_num = payload.pop("ref_num")
        member_name = (payload.pop("member_name") or "").strip()
        member_id = payload.pop("member_id")
        transaction_group = payload.get("transaction_group")
        if ref_prefix == "CON":
            member_label = member_name or (f"Member #{member_id}" if member_id else "Member")
            payload["description"] = f"Member Payment - {member_label}"
        payload["ref_id"] = f"{ref_prefix}-{ref_num}"
        payload["status"] = payload.get("status") or "Completed"
        payload["transaction_group"] = normalize_transaction_group(transaction_group)
        payload["transaction_group_label"] = transaction_group_label(transaction_group)
        payload["member_name"] = member_name or None
        payload["member_id"] = member_id
        items.append(payload)

    return jsonify(
        {
            "items": items,
            "total": total,
            "limit": limit,
            "offset": offset,
            "category": category,
        }
    )


@app.route("/finance/cash-turnover", methods=["GET"])
@jwt_required()
@roles_required("superadmin", "staff")
def finance_cash_turnover_preview():
    db = get_db()
    snapshot = build_cash_turnover_snapshot(
        db,
        date_from=request.args.get("date_from") or request.args.get("date"),
        date_to=request.args.get("date_to") or request.args.get("date"),
    )
    return jsonify(snapshot)


@app.route("/finance/cash-turnovers", methods=["GET"])
@jwt_required()
@roles_required("superadmin", "staff")
def finance_cash_turnovers():
    db = get_db()
    limit = parse_int(request.args.get("limit"), default=20, minimum=1, maximum=200)
    rows = db.execute(
        "SELECT ct.turnover_id, ct.turnover_no, ct.date_from, ct.date_to, ct.cash_in_total, ct.cash_out_total, "
        "ct.net_total, ct.remarks, ct.created_by, ct.created_at, "
        "COALESCE(a.full_name, a.username) AS created_by_name "
        "FROM cash_turnovers ct "
        "LEFT JOIN admins a ON a.admin_id = ct.created_by "
        "ORDER BY date(ct.date_to) DESC, datetime(ct.created_at) DESC, ct.turnover_id DESC "
        "LIMIT ?",
        (limit,),
    ).fetchall()
    return jsonify([dict(row) for row in rows])


@app.route("/finance/cash-turnovers", methods=["POST"])
@jwt_required()
@roles_required("superadmin", "staff")
def create_cash_turnover():
    data = request.get_json(silent=True) or {}
    db = get_db()
    snapshot = build_cash_turnover_snapshot(
        db,
        date_from=data.get("date_from") or data.get("date"),
        date_to=data.get("date_to") or data.get("date"),
    )
    turnover_no = normalize_member_text(data.get("turnover_no"))
    remarks = normalize_member_text(data.get("remarks"))
    if not turnover_no:
        existing_count = db.execute("SELECT COUNT(*) AS count FROM cash_turnovers").fetchone()["count"]
        turnover_no = f"{int(existing_count or 0) + 1:04d}"

    cursor = db.execute(
        "INSERT INTO cash_turnovers "
        "(turnover_no, date_from, date_to, cash_in_rows, cash_out_rows, cash_in_total, cash_out_total, net_total, remarks, created_by) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (
            turnover_no,
            snapshot["date_from"],
            snapshot["date_to"],
            serialize_audit_value(snapshot["cash_in_rows"]),
            serialize_audit_value(snapshot["cash_out_rows"]),
            snapshot["cash_in_total"],
            snapshot["cash_out_total"],
            snapshot["net_total"],
            remarks,
            current_admin_id(),
        ),
    )
    turnover_id = int(cursor.lastrowid)
    log_audit(
        action_type="create",
        table_name="cash_turnovers",
        record_id=turnover_id,
        old_value=None,
        new_value={
            "turnover_id": turnover_id,
            "turnover_no": turnover_no,
            "date_from": snapshot["date_from"],
            "date_to": snapshot["date_to"],
            "cash_in_total": snapshot["cash_in_total"],
            "cash_out_total": snapshot["cash_out_total"],
            "net_total": snapshot["net_total"],
            "remarks": remarks,
        },
        admin_id=current_admin_id(),
    )
    db.commit()
    return jsonify(
        {
            "message": "Cash turnover snapshot saved.",
            "turnover_id": turnover_id,
            "turnover_no": turnover_no,
            "snapshot": snapshot,
        }
    ), 201


def current_month_dues_snapshot(db):
    snapshot = build_member_financial_snapshot(db, include_inactive=False)
    return {
        "month_key": snapshot["month_key"],
        "total_due": snapshot["total_due"],
        "total_paid": snapshot["total_paid"],
        "arrears_total": snapshot["arrears_total"],
        "members_with_arrears": snapshot["members_with_arrears"],
        "members_with_credit": snapshot["members_with_credit"],
        "open_credit_total": snapshot["open_credit_total"],
        "collection_rate_due": snapshot["collection_rate_due"],
        "members_paid_this_month": snapshot["members_paid_this_month"],
        "standing_counts": snapshot["standing_counts"],
        "policy": snapshot["policy"],
        "dues_schedule": snapshot["dues_schedule"],
        "members": snapshot["members"],
    }


@app.route("/finance/summary", methods=["GET"])
@jwt_required()
@roles_required("superadmin", "staff")
def finance_summary():
    db = get_db()
    standing_period = normalize_standing_period(request.args.get("standing_period"), default="up_to_date")

    contribution_income = db.execute(
        "SELECT COALESCE(SUM(amount), 0) AS total FROM contributions"
    ).fetchone()["total"]
    transaction_income = transaction_amount_total(
        db,
        tx_type="income",
        exclude_groups=OFFICE_INCOME_EXCLUDED_GROUPS,
    )
    total_expenses = transaction_amount_total(
        db,
        tx_type="expense",
        exclude_groups=OFFICE_EXPENSE_EXCLUDED_GROUPS,
    )
    held_bond_total = transaction_amount_total(
        db,
        tx_type="income",
        include_groups=CONSTRUCTION_BOND_HELD_GROUPS,
    )
    returned_bond_total = transaction_amount_total(
        db,
        tx_type="expense",
        include_groups={"construction_bond_release"},
    )

    total_collected = float(contribution_income) + float(transaction_income)
    total_expenses = float(total_expenses)
    net_balance = total_collected - total_expenses
    outstanding = abs(net_balance) if net_balance < 0 else 0.0
    reserve_fund = net_balance if net_balance > 0 else 0.0

    keys = month_keys(6)
    income_by_month = {k: 0.0 for k in keys}
    expense_by_month = {k: 0.0 for k in keys}

    contribution_rows = db.execute(
        "SELECT strftime('%Y-%m', contributed_at) AS month_key, SUM(amount) AS total "
        "FROM contributions GROUP BY month_key"
    ).fetchall()
    for row in contribution_rows:
        key = row["month_key"]
        if key in income_by_month:
            income_by_month[key] += float(row["total"] or 0)

    transaction_rows = db.execute(
        "SELECT strftime('%Y-%m', recorded_at) AS month_key, type, transaction_group, SUM(amount) AS total "
        "FROM transactions GROUP BY month_key, type, transaction_group"
    ).fetchall()
    for row in transaction_rows:
        key = row["month_key"]
        if key not in income_by_month:
            continue
        amount = float(row["total"] or 0)
        group = normalize_transaction_group(row.get("transaction_group"))
        if row["type"] == "income" and group not in OFFICE_INCOME_EXCLUDED_GROUPS:
            income_by_month[key] += amount
        elif row["type"] == "expense" and group not in OFFICE_EXPENSE_EXCLUDED_GROUPS:
            expense_by_month[key] += amount

    recent_activity = db.execute(
        "SELECT * FROM ("
        "  SELECT "
        "    'TXN-' || t.transaction_id AS ref_id, "
        "    t.recorded_at AS event_time, "
        "    COALESCE(t.description, CASE WHEN t.type='income' THEN 'Income Entry' ELSE 'Expense Entry' END) AS description, "
        "    t.type AS category, "
        "    t.amount AS amount, "
        "    'Completed' AS status "
        "  FROM transactions t "
        "  UNION ALL "
        "  SELECT "
        "    'CON-' || c.contribution_id AS ref_id, "
        "    c.contributed_at AS event_time, "
        "    'Member Payment - ' || COALESCE(m.full_name, 'Member #' || c.member_id) AS description, "
        "    'income' AS category, "
        "    c.amount AS amount, "
        "    'Completed' AS status "
        "  FROM contributions c "
        "  LEFT JOIN members m ON m.member_id = c.member_id"
        ") ledger "
        "ORDER BY datetime(event_time) DESC LIMIT 25"
    ).fetchall()
    dues_snapshot = current_month_dues_snapshot(db)
    standing_snapshot = build_member_financial_snapshot(
        db,
        include_inactive=False,
        standing_period=standing_period,
    )
    monthly_collection_breakdown = build_monthly_collection_breakdown(db)
    permit_monitoring = build_construction_bond_monitoring(db)
    rental_proceeds = build_rental_proceeds_report(db)
    income_total_last_six = round(sum(float(income_by_month[k]) for k in keys), 2)
    expense_total_last_six = round(sum(float(expense_by_month[k]) for k in keys), 2)
    period_total_members = int(standing_snapshot.get("members_in_window") or len(standing_snapshot.get("members", [])))
    members_fully_paid = int(standing_snapshot.get("members_fully_paid_in_window") or 0)
    members_with_payment = int(standing_snapshot.get("members_with_payment_in_window") or 0)
    members_unpaid_or_partial = max(period_total_members - members_fully_paid, 0)
    standing_overview = {
        "period_label": (standing_snapshot.get("standing_period") or {}).get("display_label")
        or standing_period_window(standing_period).get("display_label"),
        "total_members": period_total_members,
        "members_fully_paid": members_fully_paid,
        "members_with_payment": members_with_payment,
        "members_unpaid_or_partial": members_unpaid_or_partial,
        "collection_rate_members": round(float(standing_snapshot.get("collection_rate_members_window") or 0.0), 1),
        "collection_rate_due": round(float(standing_snapshot.get("collection_rate_due_window") or 0.0), 1),
        "total_due": round(float(standing_snapshot.get("total_due_window") or 0.0), 2),
        "total_paid": round(float(standing_snapshot.get("total_paid_window") or 0.0), 2),
        "accounts_receivable": round(float(standing_snapshot.get("arrears_total") or 0.0), 2),
    }

    return jsonify(
        {
            "total_collected": round(total_collected, 2),
            "total_expenses": round(total_expenses, 2),
            "net_balance": round(net_balance, 2),
            "outstanding": round(outstanding, 2),
            "reserve_fund": round(reserve_fund, 2),
            "held_bond_total": round(float(held_bond_total), 2),
            "returned_bond_total": round(float(returned_bond_total), 2),
            "unreleased_bond_total": round(max(float(held_bond_total) - float(returned_bond_total), 0), 2),
            "monthly_labels": [month_label(k) for k in keys],
            "income_series": [round(income_by_month[k], 2) for k in keys],
            "expense_series": [round(expense_by_month[k], 2) for k in keys],
            "income_total_last_six": income_total_last_six,
            "expense_total_last_six": expense_total_last_six,
            "income_average_last_six": round(income_total_last_six / len(keys), 2) if keys else 0.0,
            "expense_average_last_six": round(expense_total_last_six / len(keys), 2) if keys else 0.0,
            "recent_transactions": [dict(r) for r in recent_activity],
            "current_month_dues": dues_snapshot,
            "standing_overview": standing_overview,
            "monthly_collection_breakdown": monthly_collection_breakdown,
            "permit_monitoring": permit_monitoring,
            "rental_proceeds": rental_proceeds,
            "standing_counts": standing_snapshot.get(
                "standing_counts",
                {"good_standing": 0, "delinquent": 0, "dormant": 0},
            ),
            "standing_period": standing_snapshot.get("standing_period"),
            "dues_schedule": dues_snapshot.get("dues_schedule", monthly_due_schedule_snapshot(db)),
        }
    )


@app.route("/finance/dues/summary", methods=["GET"])
@jwt_required()
@roles_required("superadmin", "staff")
def finance_dues_summary():
    db = get_db()
    snapshot = current_month_dues_snapshot(db)
    members = sorted(
        snapshot["members"],
        key=lambda row: (float(row["arrears"]), row["full_name"] or ""),
        reverse=True,
    )
    return jsonify(
        {
            "month_key": snapshot["month_key"],
            "total_due": snapshot["total_due"],
            "total_paid": snapshot["total_paid"],
            "arrears_total": snapshot["arrears_total"],
            "members_with_arrears": snapshot["members_with_arrears"],
            "collection_rate_due": snapshot["collection_rate_due"],
            "members_paid_this_month": snapshot.get("members_paid_this_month", 0),
            "standing_counts": snapshot.get(
                "standing_counts",
                {"good_standing": 0, "delinquent": 0, "dormant": 0},
            ),
            "policy": snapshot.get("policy", finance_policy_snapshot()),
            "dues_schedule": snapshot.get("dues_schedule", monthly_due_schedule_snapshot(db)),
            "members": members,
        }
    )


@app.route("/finance/yearly-dues", methods=["GET"])
@app.route("/finance/monthly-due-schedule", methods=["GET"])
@jwt_required()
@roles_required("superadmin", "staff", "approver")
def get_finance_yearly_dues():
    db = get_db()
    snapshot = monthly_due_schedule_snapshot(db)
    return jsonify(
        {
            "current_monthly_due": snapshot["current_monthly_due"],
            "current_effective_date": snapshot.get("current_effective_date"),
            "items": snapshot["items"],
        }
    )


@app.route("/finance/yearly-dues", methods=["PATCH"])
@app.route("/finance/monthly-due-schedule", methods=["PATCH"])
@jwt_required()
@roles_required("superadmin", "staff")
def update_finance_yearly_dues():
    data, error = parse_json(["effective_date", "monthly_due", "endorsed_by", "approved_by"])
    if error:
        return error

    effective_date = normalize_iso_date(data.get("effective_date"))
    if not effective_date:
        return error_response("effective_date must be a valid date.", 400)
    monthly_due = parse_float(data.get("monthly_due"), default=None, minimum=0.0)
    if monthly_due is None:
        return error_response("monthly_due must be zero or greater.", 400)
    endorsed_by = normalize_member_text(data.get("endorsed_by"))
    approved_by = normalize_member_text(data.get("approved_by"))
    notes = normalize_member_text(data.get("notes"))
    if not endorsed_by:
        return error_response("endorsed_by is required.", 400)
    if not approved_by:
        return error_response("approved_by is required.", 400)

    db = get_db()
    cursor = db.execute(
        "INSERT INTO monthly_due_schedule "
        "(effective_date, monthly_due, endorsed_by, approved_by, notes, created_by, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        (
            effective_date,
            float(monthly_due),
            endorsed_by,
            approved_by,
            notes,
            current_admin_id(),
            current_time_sql(),
        ),
    )
    schedule_id = cursor.lastrowid
    snapshot = monthly_due_schedule_snapshot(db)
    item = next(
        (row for row in snapshot["items"] if int(row["schedule_id"]) == int(schedule_id)),
        None,
    )
    log_audit(
        action_type="create",
        table_name="monthly_due_schedule",
        record_id=schedule_id,
        old_value=None,
        new_value=item
        or {
            "schedule_id": schedule_id,
            "effective_date": effective_date,
            "monthly_due": round(float(monthly_due), 2),
            "endorsed_by": endorsed_by,
            "approved_by": approved_by,
            "notes": notes,
        },
        admin_id=current_admin_id(),
    )
    db.commit()
    return jsonify(
        {
            "message": "Monthly due schedule saved.",
            "item": item,
            "current_monthly_due": snapshot["current_monthly_due"],
            "current_effective_date": snapshot.get("current_effective_date"),
            "items": snapshot["items"],
        }
    )


@app.route("/finance/policy", methods=["GET"])
@jwt_required()
@roles_required("superadmin", "staff", "approver")
def get_finance_policy():
    return jsonify(finance_policy_snapshot())


@app.route("/finance/policy", methods=["PATCH"])
@jwt_required()
@roles_required("superadmin", "staff")
def update_finance_policy():
    data, error = parse_json()
    if error:
        return error

    old_policy = finance_policy_snapshot()
    window_start_day = parse_int(
        data.get("window_start_day", old_policy["window_start_day"]),
        default=old_policy["window_start_day"],
        minimum=1,
        maximum=28,
    )
    window_end_day = parse_int(
        data.get("window_end_day", old_policy["window_end_day"]),
        default=old_policy["window_end_day"],
        minimum=1,
        maximum=31,
    )
    if window_end_day < window_start_day:
        return error_response(
            "window_end_day must be greater than or equal to window_start_day.", 400
        )

    allow_advance = parse_bool(
        data.get("allow_advance", old_policy["allow_advance"]),
        default=bool(old_policy["allow_advance"]),
    )
    max_advance_months = parse_int(
        data.get("max_advance_months", old_policy["max_advance_months"]),
        default=old_policy["max_advance_months"],
        minimum=0,
        maximum=36,
    )
    if max_advance_months is None:
        return error_response("max_advance_months must be between 0 and 36.", 400)

    next_policy = {
        "window_start_day": window_start_day,
        "window_end_day": window_end_day,
        "allow_advance": bool(allow_advance),
        "max_advance_months": max_advance_months,
        "effective_month": old_policy["effective_month"],
    }
    if next_policy == old_policy:
        return jsonify({"message": "Finance policy already up to date.", "policy": next_policy})

    db = get_db()
    set_setting_value("dues_window_start_day", window_start_day)
    set_setting_value("dues_window_end_day", window_end_day)
    set_setting_value("dues_allow_advance", 1 if allow_advance else 0)
    set_setting_value("dues_advance_max_months", max_advance_months)
    log_audit(
        action_type="update",
        table_name="app_settings",
        record_id=None,
        old_value=old_policy,
        new_value=next_policy,
        admin_id=current_admin_id(),
    )
    db.commit()
    return jsonify({"message": "Finance policy updated.", "policy": next_policy})


@app.route("/finance/standing", methods=["GET"])
@jwt_required()
@roles_required("superadmin", "staff")
def finance_standing():
    db = get_db()
    include_inactive = parse_bool(request.args.get("include_inactive"), default=False)
    status_filter = normalize_standing_status(request.args.get("status"))
    standing_period = normalize_standing_period(request.args.get("standing_period"), default="up_to_date")
    limit = parse_int(request.args.get("limit"), default=200, minimum=1, maximum=1000)
    offset = parse_int(request.args.get("offset"), default=0, minimum=0)

    snapshot = build_member_financial_snapshot(
        db,
        include_inactive=include_inactive,
        standing_period=standing_period,
    )
    members = list(snapshot["members"])
    if status_filter:
        members = [row for row in members if row.get("standing") == status_filter]

    members.sort(
        key=lambda row: (
            int(row.get("unpaid_months_count") or 0),
            float(row.get("arrears") or 0),
            str(row.get("full_name") or ""),
        ),
        reverse=True,
    )
    total = len(members)
    paged = members[offset : offset + limit]
    return jsonify(
        {
            "items": paged,
            "total": total,
            "limit": limit,
            "offset": offset,
            "standing_counts": snapshot["standing_counts"],
            "standing_period": snapshot.get("standing_period"),
            "policy": snapshot["policy"],
            "dues_schedule": snapshot.get("dues_schedule", monthly_due_schedule_snapshot(db)),
        }
    )


@app.route("/finance/member/<int:member_id>/profile", methods=["GET"])
@jwt_required()
@roles_required("superadmin", "staff")
def finance_member_profile(member_id):
    db = get_db()
    member_row = db.execute(
        "SELECT member_id, full_name, house_number, street_address, block_number, lot_number, "
        "contact_number, email, status, "
        "COALESCE(monthly_due, 0) AS monthly_due, COALESCE(total_balance, 0) AS total_balance, created_at "
        "FROM members WHERE member_id = ?",
        (member_id,),
    ).fetchone()
    if not member_row:
        return error_response("Member not found.", 404)

    member = serialize_member_record(member_row)
    snapshot = build_member_financial_snapshot(db, include_inactive=True)
    standing_row = next(
        (row for row in snapshot["members"] if int(row["member_id"]) == int(member_id)),
        None,
    )
    member["legacy_monthly_due"] = round(float(member.get("monthly_due") or 0), 2)
    member["monthly_due"] = round(
        float(
            (standing_row or {}).get(
                "monthly_due",
                snapshot.get("dues_schedule", {}).get("current_monthly_due", 0.0),
            )
            or 0.0
        ),
        2,
    )
    plans = db.execute(
        "SELECT plan_id, title, total_amount, installment_amount, installments_count, start_month, status, created_at "
        "FROM payment_plans WHERE member_id = ? "
        "ORDER BY datetime(created_at) DESC, plan_id DESC",
        (member_id,),
    ).fetchall()
    return jsonify(
        {
            "member": member,
            "standing": standing_row,
            "payment_plans": [dict(row) for row in plans],
            "policy": snapshot["policy"],
            "dues_schedule": snapshot.get("dues_schedule", monthly_due_schedule_snapshot(db)),
        }
    )


@app.route("/finance/payment-plans", methods=["POST"])
@jwt_required()
@roles_required("superadmin", "staff")
def create_payment_plan():
    data, error = parse_json(["member_id", "installments_count"])
    if error:
        return error

    member_id = parse_int(data.get("member_id"), default=None, minimum=1)
    if not member_id:
        return error_response("member_id must be a positive integer.", 400)
    installments_count = parse_int(
        data.get("installments_count"), default=None, minimum=1, maximum=max(VALID_PAYMENT_PLAN_TERMS)
    )
    if installments_count not in VALID_PAYMENT_PLAN_TERMS:
        allowed_terms = ", ".join(str(term) for term in VALID_PAYMENT_PLAN_TERMS)
        return error_response(f"installments_count must be one of: {allowed_terms}.", 400)

    start_month = normalize_month_key(
        data.get("start_month"), default=utc_now().strftime("%Y-%m")
    )
    if not start_month:
        return error_response("start_month must use YYYY-MM format.", 400)

    db = get_db()
    member = db.execute(
        "SELECT member_id, full_name FROM members WHERE member_id = ?",
        (member_id,),
    ).fetchone()
    if not member:
        return error_response("Member not found.", 404)
    active_plan = db.execute(
        "SELECT plan_id FROM payment_plans "
        "WHERE member_id = ? AND status IN ('active', 'defaulted') "
        "ORDER BY datetime(created_at) DESC, plan_id DESC LIMIT 1",
        (member_id,),
    ).fetchone()
    if active_plan:
        return error_response(
            "This member already has an active payment plan. Finish or close it before creating another one.",
            409,
        )

    snapshot = build_member_financial_snapshot(db, include_inactive=True)
    standing_row = next(
        (row for row in snapshot["members"] if int(row.get("member_id") or 0) == member_id),
        None,
    )
    total_amount = round(float((standing_row or {}).get("arrears") or 0.0), 2)
    if total_amount <= 0.009:
        return error_response(
            "This member has no outstanding balance to place on a payment plan.",
            409,
        )

    title = (data.get("title") or "").strip() or (
        f"Outstanding Balance Plan - {installments_count} Months"
    )
    installment_values = split_amount_evenly(total_amount, installments_count)
    installment_amount = round(total_amount / installments_count, 2)

    cursor = db.execute(
        "INSERT INTO payment_plans "
        "(member_id, title, total_amount, installment_amount, installments_count, start_month, status, created_by) "
        "VALUES (?, ?, ?, ?, ?, ?, 'active', ?)",
        (
            member_id,
            title,
            total_amount,
            installment_amount,
            installments_count,
            start_month,
            current_admin_id(),
        ),
    )
    plan_id = cursor.lastrowid
    installments_payload = []
    for index, amount_due in enumerate(installment_values):
        due_month = month_key_add(start_month, index)
        installments_payload.append((plan_id, due_month, amount_due))
    db.executemany(
        "INSERT INTO payment_plan_installments (plan_id, due_month, amount_due, status) "
        "VALUES (?, ?, ?, 'pending')",
        installments_payload,
    )

    created_plan = db.execute(
        "SELECT plan_id, member_id, title, total_amount, installment_amount, installments_count, "
        "start_month, status, created_at "
        "FROM payment_plans WHERE plan_id = ?",
        (plan_id,),
    ).fetchone()
    created_installments = db.execute(
        "SELECT installment_id, plan_id, due_month, amount_due, amount_paid, status, paid_at "
        "FROM payment_plan_installments WHERE plan_id = ? "
        "ORDER BY due_month ASC, installment_id ASC",
        (plan_id,),
    ).fetchall()
    log_audit(
        action_type="create",
        table_name="payment_plans",
        record_id=plan_id,
        old_value=None,
        new_value={
            "plan": dict(created_plan),
            "installments": [dict(item) for item in created_installments],
        },
        admin_id=current_admin_id(),
    )
    db.commit()
    return (
        jsonify(
            {
                "message": "Payment plan created from the member's outstanding balance.",
                "plan": dict(created_plan),
                "installments": [dict(item) for item in created_installments],
            }
        ),
        201,
    )


@app.route("/finance/payment-plans", methods=["GET"])
@jwt_required()
@roles_required("superadmin", "staff")
def list_payment_plans():
    member_id = parse_int(request.args.get("member_id"), default=None, minimum=1)
    status_filter = str(request.args.get("status") or "").strip().lower()
    if status_filter and status_filter not in {"active", "completed", "cancelled", "defaulted"}:
        return error_response(
            "status must be one of: active, completed, cancelled, defaulted.", 400
        )
    limit = parse_int(request.args.get("limit"), default=100, minimum=1, maximum=500)

    conditions = []
    params = []
    if member_id:
        conditions.append("pp.member_id = ?")
        params.append(member_id)
    if status_filter:
        conditions.append("pp.status = ?")
        params.append(status_filter)
    where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""

    db = get_db()
    rows = db.execute(
        "SELECT "
        "  pp.plan_id, pp.member_id, pp.title, pp.total_amount, pp.installment_amount, pp.installments_count, "
        "  pp.start_month, pp.status, pp.created_at, "
        "  m.full_name, m.house_number, "
        "  COALESCE(inst.pending_count, 0) AS pending_installments, "
        "  COALESCE(inst.paid_count, 0) AS paid_installments, "
        "  COALESCE(inst.amount_paid, 0) AS amount_paid "
        "FROM payment_plans pp "
        "LEFT JOIN members m ON m.member_id = pp.member_id "
        "LEFT JOIN ("
        "  SELECT "
        "    plan_id, "
        "    SUM(CASE WHEN status = 'pending' THEN 1 ELSE 0 END) AS pending_count, "
        "    SUM(CASE WHEN status = 'paid' THEN 1 ELSE 0 END) AS paid_count, "
        "    SUM(COALESCE(amount_paid, 0)) AS amount_paid "
        "  FROM payment_plan_installments "
        "  GROUP BY plan_id"
        ") inst ON inst.plan_id = pp.plan_id "
        f"{where_clause} "
        "ORDER BY datetime(pp.created_at) DESC, pp.plan_id DESC "
        "LIMIT ?",
        (*params, limit),
    ).fetchall()
    return jsonify([dict(row) for row in rows])


@app.route("/finance/payment-plans/<int:plan_id>/pay", methods=["POST"])
@jwt_required()
@roles_required("superadmin", "staff")
def pay_payment_plan(plan_id):
    data = request.get_json(silent=True) or {}
    requested_amount_raw = data.get("amount")
    requested_amount = (
        parse_amount(requested_amount_raw)
        if requested_amount_raw not in (None, "")
        else None
    )
    payment_method = (data.get("payment_method") or "").strip() or None
    reference_no = (data.get("reference_no") or "").strip() or None

    db = get_db()
    plan = db.execute(
        "SELECT plan_id, member_id, status FROM payment_plans WHERE plan_id = ?",
        (plan_id,),
    ).fetchone()
    if not plan:
        return error_response("Payment plan not found.", 404)
    if str(plan["status"]).lower() not in {"active", "defaulted"}:
        return error_response("Payment plan is not payable.", 409)

    installments = db.execute(
        "SELECT installment_id, due_month, amount_due, amount_paid, status "
        "FROM payment_plan_installments WHERE plan_id = ? "
        "ORDER BY due_month ASC, installment_id ASC",
        (plan_id,),
    ).fetchall()
    if not installments:
        return error_response("Payment plan has no installments.", 409)

    outstanding_by_installment = []
    outstanding_total = 0.0
    for item in installments:
        due = float(item["amount_due"] or 0)
        paid = float(item["amount_paid"] or 0)
        outstanding = max(due - paid, 0.0)
        outstanding_by_installment.append((item, outstanding))
        outstanding_total += outstanding

    if outstanding_total <= 0.009:
        db.execute(
            "UPDATE payment_plans SET status = 'completed' WHERE plan_id = ?",
            (plan_id,),
        )
        db.commit()
        return jsonify({"message": "Payment plan is already completed."})

    if requested_amount is None:
        first_outstanding = next(
            (amount for _row, amount in outstanding_by_installment if amount > 0.009),
            0.0,
        )
        requested_amount = round(first_outstanding, 2)
    if requested_amount is None or requested_amount <= 0:
        return error_response("amount must be a positive number.", 400)
    if requested_amount - outstanding_total > 0.009:
        return error_response(
            f"amount exceeds outstanding balance ({outstanding_total:.2f}).", 400
        )

    remaining = float(requested_amount)
    applied_total = 0.0
    applied_rows = []
    contribution_ids = []

    for installment, outstanding in outstanding_by_installment:
        if remaining <= 0.009:
            break
        if outstanding <= 0.009:
            continue
        to_apply = round(min(outstanding, remaining), 2)
        if to_apply <= 0:
            continue

        new_amount_paid = round(float(installment["amount_paid"] or 0) + to_apply, 2)
        next_status = (
            "paid"
            if new_amount_paid + 0.009 >= float(installment["amount_due"] or 0)
            else "pending"
        )
        paid_at = current_time_sql() if next_status == "paid" else None
        db.execute(
            "UPDATE payment_plan_installments "
            "SET amount_paid = ?, status = ?, paid_at = ? "
            "WHERE installment_id = ?",
            (
                new_amount_paid,
                next_status,
                paid_at,
                installment["installment_id"],
            ),
        )

        contribution_cursor = db.execute(
            "INSERT INTO contributions "
            "(member_id, amount, payment_method, reference_no, billing_month, allocation_type) "
            "VALUES (?, ?, ?, ?, ?, 'plan')",
            (
                plan["member_id"],
                to_apply,
                payment_method,
                reference_no,
                installment["due_month"],
            ),
        )
        contribution_ids.append(int(contribution_cursor.lastrowid))
        applied_rows.append(
            {
                "installment_id": int(installment["installment_id"]),
                "due_month": installment["due_month"],
                "amount_applied": to_apply,
                "amount_paid": new_amount_paid,
                "status": next_status,
            }
        )
        applied_total = round(applied_total + to_apply, 2)
        remaining = round(remaining - to_apply, 2)

    if applied_total <= 0.009:
        return error_response("No outstanding installment was payable.", 409)

    db.execute(
        "UPDATE members SET total_balance = total_balance + ? WHERE member_id = ?",
        (applied_total, plan["member_id"]),
    )

    pending_remaining = db.execute(
        "SELECT COUNT(*) AS count FROM payment_plan_installments "
        "WHERE plan_id = ? AND (amount_due - amount_paid) > 0.009",
        (plan_id,),
    ).fetchone()["count"]
    plan_status = "completed" if int(pending_remaining or 0) == 0 else "active"
    db.execute("UPDATE payment_plans SET status = ? WHERE plan_id = ?", (plan_status, plan_id))

    log_audit(
        action_type="update",
        table_name="payment_plans",
        record_id=plan_id,
        old_value=None,
        new_value={
            "plan_id": plan_id,
            "applied_total": applied_total,
            "remaining_unapplied": max(remaining, 0),
            "plan_status": plan_status,
            "contribution_ids": contribution_ids,
            "installments": applied_rows,
        },
        admin_id=current_admin_id(),
    )
    db.commit()
    return jsonify(
        {
            "message": "Payment plan payment recorded.",
            "plan_id": plan_id,
            "member_id": int(plan["member_id"]),
            "applied_total": applied_total,
            "plan_status": plan_status,
            "contribution_ids": contribution_ids,
            "installments": applied_rows,
        }
    )


@app.route("/rentals/items", methods=["GET"])
@jwt_required()
@roles_required("superadmin", "staff", "approver")
def rental_items():
    include_inactive = parse_bool(request.args.get("include_inactive"), default=False)
    where_clause = "" if include_inactive else "WHERE COALESCE(is_active, 1) = 1"
    db = get_db()
    rows = db.execute(
        "SELECT item_id, item_name, category, unit_price, COALESCE(is_active, 1) AS is_active, created_at "
        f"FROM rentable_items {where_clause} "
        "ORDER BY datetime(created_at) DESC, item_id DESC"
    ).fetchall()
    payload = []
    for row in rows:
        item = dict(row)
        fixed_rate = fixed_rental_item_rate(item.get("item_name"))
        required_doc_type = required_rental_document_type_for_item(
            item.get("item_name"), item.get("category")
        )
        default_term = default_rental_term_for_item(
            item.get("item_name"), item.get("category")
        )
        item["price_locked"] = fixed_rate is not None
        item["rate_note"] = (
            f"Fixed at Php {fixed_rate:.2f} per unit."
            if fixed_rate is not None
            else None
        )
        item["default_rental_term"] = default_term
        item["default_rental_term_label"] = rental_term_label(default_term)
        item["quantity_locked"] = default_term == "event"
        item["required_document_type"] = required_doc_type
        item["required_document_label"] = (
            document_type_label(required_doc_type) if required_doc_type else None
        )
        payload.append(item)
    return jsonify(payload)


@app.route("/rentals/items", methods=["POST"])
@jwt_required()
@roles_required("superadmin", "staff")
def create_rental_item():
    data, error = parse_json(["item_name", "unit_price"])
    if error:
        return error

    item_name = str(data.get("item_name") or "").strip()
    if not item_name:
        return error_response("item_name is required.", 400)
    unit_price = parse_float(data.get("unit_price"), default=None, minimum=0)
    if unit_price is None:
        return error_response("unit_price must be a non-negative number.", 400)
    category = str(data.get("category") or "").strip() or None
    is_active = 1 if parse_bool(data.get("is_active"), default=True) else 0
    fixed_rate = fixed_rental_item_rate(item_name)
    if fixed_rate is not None and round(float(unit_price), 2) != round(float(fixed_rate), 2):
        return error_response(
            f"{item_name.strip()} must keep its fixed HOA rate of {fixed_rate:.2f}.",
            400,
        )
    if fixed_rate is not None:
        unit_price = fixed_rate
        if str(item_name).strip().lower() in {"rent tables", "tables"}:
            item_name = "Tables"
            category = category or "furniture"
        elif str(item_name).strip().lower() in {"rent chairs", "chairs"}:
            item_name = "Chairs"
            category = category or "furniture"

    db = get_db()
    try:
        cursor = db.execute(
            "INSERT INTO rentable_items (item_name, category, unit_price, is_active, created_by) "
            "VALUES (?, ?, ?, ?, ?)",
            (item_name, category, unit_price, is_active, current_admin_id()),
        )
    except IntegrityError:
        return error_response("Rental item with the same name already exists.", 409)

    item_id = cursor.lastrowid
    item = db.execute(
        "SELECT item_id, item_name, category, unit_price, COALESCE(is_active, 1) AS is_active, created_at "
        "FROM rentable_items WHERE item_id = ?",
        (item_id,),
    ).fetchone()
    log_audit(
        action_type="create",
        table_name="rentable_items",
        record_id=item_id,
        old_value=None,
        new_value=dict(item),
        admin_id=current_admin_id(),
    )
    db.commit()
    return jsonify({"message": "Rental item created.", "item": dict(item)}), 201


@app.route("/rentals/orders", methods=["GET"])
@jwt_required()
@roles_required("superadmin", "staff")
def rental_orders():
    db = get_db()
    status_filter = str(request.args.get("status") or "").strip().lower()
    if status_filter and status_filter not in {"pending", "active", "paid", "cancelled"}:
        return error_response(
            "status must be one of: pending, active, paid, cancelled.", 400
        )
    member_id = parse_int(request.args.get("member_id"), default=None, minimum=1)
    limit = parse_int(request.args.get("limit"), default=100, minimum=1, maximum=500)

    conditions = []
    params = []
    if status_filter:
        conditions.append("ro.status = ?")
        params.append(status_filter)
    if member_id:
        conditions.append("ro.member_id = ?")
        params.append(member_id)
    where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""

    rows = db.execute(
        "SELECT "
        "  ro.order_id, ro.member_id, ro.item_id, ro.quantity, ro.unit_price, ro.total_amount, ro.paid_amount, "
        "  ro.status, ro.rental_start, ro.rental_end, ro.rental_term, ro.notes, ro.created_at, "
        "  ri.item_name, ri.category, "
        "  m.full_name, m.house_number "
        "FROM rental_orders ro "
        "LEFT JOIN rentable_items ri ON ri.item_id = ro.item_id "
        "LEFT JOIN members m ON m.member_id = ro.member_id "
        f"{where_clause} "
        "ORDER BY datetime(ro.created_at) DESC, ro.order_id DESC "
        "LIMIT ?",
        (*params, limit),
    ).fetchall()
    payload = []
    for row in rows:
        order = dict(row)
        required_doc_type = required_rental_document_type_for_item(
            order.get("item_name"), order.get("category")
        )
        order["rental_term"] = (
            normalize_rental_term(order.get("rental_term"))
            or default_rental_term_for_item(order.get("item_name"), order.get("category"))
        )
        order["rental_term_label"] = rental_term_label(order["rental_term"])
        order["required_document_type"] = required_doc_type
        order["required_document_label"] = (
            document_type_label(required_doc_type) if required_doc_type else None
        )
        payload.append(order)
    return jsonify(payload)


@app.route("/rentals/orders", methods=["POST"])
@jwt_required()
@roles_required("superadmin", "staff")
def create_rental_order():
    data, error = parse_json(["item_id", "quantity"])
    if error:
        return error

    item_id = parse_int(data.get("item_id"), default=None, minimum=1)
    if item_id is None:
        return error_response("item_id must be a positive integer.", 400)
    quantity = parse_int(data.get("quantity"), default=None, minimum=1, maximum=1000)
    if quantity is None:
        return error_response("quantity must be between 1 and 1000.", 400)
    member_id = parse_int(data.get("member_id"), default=None, minimum=1)
    unit_price_override = parse_float(data.get("unit_price"), default=None, minimum=0)
    rental_start = str(data.get("rental_start") or "").strip() or None
    rental_end = str(data.get("rental_end") or "").strip() or None
    rental_term = normalize_rental_term(data.get("rental_term"))
    notes = str(data.get("notes") or "").strip() or None

    db = get_db()
    item = db.execute(
        "SELECT item_id, item_name, category, unit_price, COALESCE(is_active, 1) AS is_active "
        "FROM rentable_items WHERE item_id = ?",
        (item_id,),
    ).fetchone()
    if not item:
        return error_response("Rental item not found.", 404)
    if not bool(item["is_active"]):
        return error_response("Rental item is inactive.", 409)
    default_term = default_rental_term_for_item(item["item_name"], item["category"])
    if rental_term is None:
        rental_term = default_term

    member_record = None
    if member_id:
        member = db.execute(
            "SELECT member_id FROM members WHERE member_id = ?",
            (member_id,),
        ).fetchone()
        if not member:
            return error_response("Member not found.", 404)
        member_record = load_member_form_profile(db, member_id)

    rental_requirement = build_rental_requirement_status(db, member_id, item_row=dict(item))
    if not rental_requirement["can_create_order"]:
        return error_response(rental_requirement["message"], 409)
    rental_form_values = rental_requirement.get("form_values") or {}
    if not isinstance(rental_form_values, dict):
        rental_form_values = {}

    parsed_start = parse_sql_datetime(rental_start)
    parsed_end = parse_sql_datetime(rental_end)
    if parsed_start and parsed_end and parsed_end < parsed_start:
        return error_response("rental_end must be later than rental_start.", 400)

    unit_price = (
        float(unit_price_override)
        if unit_price_override is not None
        else float(item["unit_price"] or 0)
    )
    fixed_rate = fixed_rental_item_rate(item["item_name"])
    category = normalize_document_category(item["category"])
    locked_rate = None

    if fixed_rate is not None:
        if unit_price_override is not None and round(float(unit_price_override), 2) != round(float(fixed_rate), 2):
            return error_response(
                f"{item['item_name']} uses a fixed HOA rate of {fixed_rate:.2f} per unit.",
                400,
            )
        unit_price = float(fixed_rate)
    if default_term == "event":
        rental_term = "event"
        if quantity != 1:
            return error_response(
                f"{item['item_name']} is reserved per event, so quantity must be 1.",
                400,
            )
        if not parsed_start or not parsed_end:
            return error_response(
                f"{item['item_name']} requires a definite start and end date/time.",
                400,
            )
        if parsed_start.date() != parsed_end.date():
            return error_response(
                f"{item['item_name']} must use a single Date of Use.",
                400,
            )
    elif default_term == "daily":
        if rental_term not in {"daily", "monthly"}:
            return error_response(
                "Parking rentals must be tagged as either daily or monthly.",
                400,
            )
    else:
        rental_term = default_term

    if category == "parking":
        locked_rate = PARKING_RENTAL_RATES.get(rental_term)
        if locked_rate is None:
            return error_response("Parking rentals must use either the daily or monthly HOA rate.", 400)
        if not member_record:
            return error_response("Parking rentals must be linked to a member so the unit entitlement can be checked.", 409)
        vehicle_type = str(rental_form_values.get("vehicle_type") or "").strip().lower() or "car"
        requested_vehicle_count = parse_int(
            rental_form_values.get("vehicle_count"),
            default=quantity,
            minimum=1,
        ) or quantity
        entitlement = parking_entitlement_check(member_record, vehicle_type, requested_vehicle_count)
        if not entitlement["allowed"]:
            return error_response(entitlement["message"], 409)
        registered_slot = normalize_member_text(
            rental_form_values.get("registered_slot")
        ) or normalize_member_text(member_record.get("registered_parking_slot"))
        if not registered_slot:
            return error_response(
                "Parking rentals require the member's registered parking slot to be recorded in the member profile or parking form.",
                409,
            )
    elif category == "clubhouse":
        if not parsed_start or not parsed_end:
            return error_response("Clubhouse rentals require a definite start and end date/time.", 400)
        end_minutes = (parsed_end.hour * 60) + parsed_end.minute
        if end_minutes > (22 * 60):
            return error_response("Clubhouse activities must end on or before 10:00 PM.", 400)
        duration_hours = rental_duration_hours(parsed_start, parsed_end)
        if duration_hours is None or duration_hours <= 0:
            return error_response("Clubhouse rental duration must be greater than zero.", 400)
        conflict = find_rental_schedule_conflict(
            db,
            item_id=item_id,
            category=category,
            rental_start=parsed_start,
            rental_end=parsed_end,
        )
        if conflict:
            return error_response(
                f"Clubhouse is already reserved for {conflict.get('full_name') or 'another booking'} during the selected time.",
                409,
            )
        non_resident_guest_count = parse_int(
            rental_form_values.get("non_resident_guest_count"),
            default=0,
            minimum=0,
        ) or 0
        if non_resident_guest_count > 0 and not guest_list_entries_from_form_values(rental_form_values):
            annex_doc, annex_values = find_related_annex_guest_list(
                db,
                member_id,
                related_form_type="clubhouse_rental",
                use_date=rental_form_values.get("date_of_use"),
            )
            if not annex_doc or not guest_list_entries_from_form_values(annex_values):
                return error_response(
                    "Clubhouse rentals with non-resident guests require the guest list in the form or an Annex A guest list document.",
                    409,
                )
        purpose_text = str(rental_form_values.get("purpose") or "").strip().lower()
        if any(keyword in purpose_text for keyword in ("political", "charitable", "civic")):
            return error_response(
                "Clubhouse rentals are for private parties or private functions only, not civic, charitable, or political activities.",
                409,
            )
        extra_hours = max(math.ceil(max(duration_hours - 5.0, 0.0) - 1e-9), 0)
        locked_rate = CLUBHOUSE_BASE_RATE + (extra_hours * CLUBHOUSE_ADDITIONAL_HOURLY_RATE) + CLUBHOUSE_CASH_BOND
    elif category in {"basketball_court", "basketball"}:
        if not parsed_start or not parsed_end:
            return error_response("Basketball court rentals require a definite start and end date/time.", 400)
        start_minutes = (parsed_start.hour * 60) + parsed_start.minute
        end_minutes = (parsed_end.hour * 60) + parsed_end.minute
        if start_minutes < (6 * 60) or end_minutes > (20 * 60):
            return error_response("Basketball court rentals must stay within 6:00 AM to 8:00 PM.", 400)
        duration_hours = rental_duration_hours(parsed_start, parsed_end)
        if duration_hours is None or duration_hours <= 0:
            return error_response("Basketball court rental duration must be greater than zero.", 400)
        max_hours = 5 if member_is_updated_in_association_dues(member_record) else 3
        if duration_hours - max_hours > 0.009:
            return error_response(
                f"Basketball court rentals can last up to {max_hours} hour(s) for this member based on association-dues standing.",
                400,
            )
        conflict = find_rental_schedule_conflict(
            db,
            item_id=item_id,
            category=category,
            rental_start=parsed_start,
            rental_end=parsed_end,
        )
        if conflict:
            return error_response(
                f"Basketball court is already reserved for {conflict.get('full_name') or 'another booking'} during the selected time.",
                409,
            )
        non_resident_guest_count = parse_int(
            rental_form_values.get("non_resident_guest_count"),
            default=0,
            minimum=0,
        ) or 0
        if non_resident_guest_count > 0 and not guest_list_entries_from_form_values(rental_form_values):
            annex_doc, annex_values = find_related_annex_guest_list(
                db,
                member_id,
                related_form_type="basketball_court_rental",
                use_date=rental_form_values.get("date_of_use"),
            )
            if not annex_doc or not guest_list_entries_from_form_values(annex_values):
                return error_response(
                    "Basketball court rentals with non-resident guests require the guest list in the form or an Annex A guest list document.",
                    409,
                )
        locked_rate = BASKETBALL_BASE_RATE

    if locked_rate is not None:
        if unit_price_override is not None and round(float(unit_price_override), 2) != round(float(locked_rate), 2):
            return error_response(
                f"{item['item_name']} uses a fixed HOA rate of {locked_rate:.2f} for the selected rental terms.",
                400,
            )
        unit_price = float(locked_rate)

    total_amount = round(unit_price * quantity, 2)
    cursor = db.execute(
        "INSERT INTO rental_orders "
        "(member_id, item_id, quantity, unit_price, total_amount, paid_amount, status, rental_start, rental_end, rental_term, notes, created_by) "
        "VALUES (?, ?, ?, ?, ?, 0, 'pending', ?, ?, ?, ?, ?)",
        (
            member_id,
            item_id,
            quantity,
            unit_price,
            total_amount,
            rental_start,
            rental_end,
            rental_term,
            notes,
            current_admin_id(),
        ),
    )
    order_id = cursor.lastrowid
    order = db.execute(
        "SELECT order_id, member_id, item_id, quantity, unit_price, total_amount, paid_amount, status, rental_start, rental_end, rental_term, notes, created_at "
        "FROM rental_orders WHERE order_id = ?",
        (order_id,),
    ).fetchone()
    log_audit(
        action_type="create",
        table_name="rental_orders",
        record_id=order_id,
        old_value=None,
        new_value={**dict(order), "documentation_rule": rental_requirement},
        admin_id=current_admin_id(),
    )
    db.commit()
    return jsonify(
        {
            "message": "Rental order created.",
            "order": dict(order),
            "documentation_rule": rental_requirement,
        }
    ), 201


@app.route("/rentals/orders/<int:order_id>/pay", methods=["POST"])
@jwt_required()
@roles_required("superadmin", "staff")
def pay_rental_order(order_id):
    data = request.get_json(silent=True) or {}
    payment_method = (data.get("payment_method") or "").strip() or None
    reference_no = (data.get("reference_no") or "").strip() or None

    db = get_db()
    order = db.execute(
        "SELECT "
        "  ro.order_id, ro.member_id, ro.item_id, ro.quantity, ro.unit_price, ro.total_amount, ro.paid_amount, ro.status, "
        "  ri.item_name, ri.category "
        "FROM rental_orders ro "
        "LEFT JOIN rentable_items ri ON ri.item_id = ro.item_id "
        "WHERE ro.order_id = ?",
        (order_id,),
    ).fetchone()
    if not order:
        return error_response("Rental order not found.", 404)
    if str(order["status"]).lower() == "cancelled":
        return error_response("Cannot pay a cancelled rental order.", 409)
    if str(order["status"]).lower() == "paid":
        return error_response("Rental order is already fully paid.", 409)

    total_amount = float(order["total_amount"] or 0)
    paid_amount = float(order["paid_amount"] or 0)
    outstanding = round(max(total_amount - paid_amount, 0.0), 2)
    if outstanding <= 0.009:
        return error_response("No outstanding amount for this rental order.", 409)

    amount = parse_float(data.get("amount"), default=outstanding, minimum=0.01)
    if amount is None:
        return error_response("amount must be a positive number.", 400)
    if amount - outstanding > 0.009:
        return error_response(f"amount exceeds outstanding balance ({outstanding:.2f}).", 400)

    recorded_by = current_admin_id()
    transaction_group = (
        "parking_fee"
        if normalize_document_category(order.get("category")) == "parking"
        else "rental_payment"
    )
    description = (
        f"Parking Fee - {order['item_name'] or 'Item'} (Order #{order_id})"
        if transaction_group == "parking_fee"
        else f"Rental Income - {order['item_name'] or 'Item'} (Order #{order_id})"
    )
    transaction_id = upsert_transaction_record(
        db,
        tx_type="income",
        amount=amount,
        recorded_by=recorded_by,
        description=description,
        transaction_group=transaction_group,
        member_id=order["member_id"],
    )

    new_paid_amount = round(paid_amount + amount, 2)
    new_status = "paid" if new_paid_amount + 0.009 >= total_amount else "active"
    db.execute(
        "UPDATE rental_orders SET paid_amount = ?, status = ? WHERE order_id = ?",
        (new_paid_amount, new_status, order_id),
    )
    payment_cursor = db.execute(
        "INSERT INTO rental_payments "
        "(order_id, amount, payment_method, reference_no, transaction_id, recorded_by) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (order_id, amount, payment_method, reference_no, transaction_id, recorded_by),
    )
    log_audit(
        action_type="update",
        table_name="rental_orders",
        record_id=order_id,
        old_value={"paid_amount": paid_amount, "status": order["status"]},
        new_value={
            "paid_amount": new_paid_amount,
            "status": new_status,
            "rental_payment_id": int(payment_cursor.lastrowid),
            "transaction_id": int(transaction_id),
            "amount_paid_now": round(amount, 2),
        },
        admin_id=recorded_by,
    )
    db.commit()
    return jsonify(
        {
            "message": "Rental payment recorded.",
            "order_id": order_id,
            "transaction_id": int(transaction_id),
            "rental_payment_id": int(payment_cursor.lastrowid),
            "paid_amount": new_paid_amount,
            "status": new_status,
            "outstanding": round(max(total_amount - new_paid_amount, 0), 2),
        }
    )


@app.route("/permits/process", methods=["POST"])
@jwt_required()
@roles_required("superadmin", "staff")
def process_work_permit():
    data, error = parse_json(["document_id"])
    if error:
        return error

    document_id = parse_int(data.get("document_id"), default=None, minimum=1)
    if not document_id:
        return error_response("document_id must be a positive integer.", 400)

    recorded_by = current_admin_id()
    db = get_db()
    document = db.execute(
        "SELECT d.document_id, d.member_id, d.file_name, d.file_type, d.status, "
        "m.full_name AS member_name, m.house_number "
        "FROM documents d "
        "LEFT JOIN members m ON m.member_id = d.member_id "
        "WHERE d.document_id = ?",
        (document_id,),
    ).fetchone()
    if not document:
        return error_response("Work permit document not found.", 404)
    if normalize_document_category(document["file_type"]) != "work_permit":
        return error_response("Only work permit documents can be processed here.", 409)
    if not parse_int(document["member_id"], default=None, minimum=1):
        return error_response("Work permit must be linked to a member record.", 409)
    if str(document["status"] or "").strip().lower() == "rejected":
        return error_response("Rejected work permits cannot be processed.", 409)

    member_id = int(document["member_id"])
    existing = load_work_permit_processing_record(db, document_id)
    previous_state = existing or {}
    section = str(data.get("section") or "").strip().lower() or None
    if section not in {None, "work_permit", "construction_bond"}:
        return error_response("section must be either 'work_permit' or 'construction_bond'.", 400)

    def resolve_bool_field(field_name):
        if field_name not in data:
            return bool((existing or {}).get(field_name))
        return parse_bool(data.get(field_name), default=False)

    def resolve_amount_field(field_name):
        if field_name not in data:
            try:
                return round(float((existing or {}).get(field_name) or 0.0), 2)
            except (TypeError, ValueError):
                return 0.0
        return parse_float(data.get(field_name), default=0, minimum=0)

    cash_bond_amount = resolve_amount_field("cash_bond_amount")
    admin_fee_amount = resolve_amount_field("admin_fee_amount")
    if cash_bond_amount is None or admin_fee_amount is None:
        return error_response("construction bond and admin fee must be zero or greater.", 400)

    work_form_data = load_document_form_data_record(db, document_id)
    package_reference_no = normalize_package_reference_no(
        (work_form_data or {}).get("package_reference_no")
    )
    contractor_checked = resolve_bool_field("contractor_checked")
    workers_checked = resolve_bool_field("workers_checked")
    layout_checked = resolve_bool_field("layout_checked")
    other_requirements_checked = resolve_bool_field("other_requirements_checked")
    contractor_ids_checked = resolve_bool_field("contractor_ids_checked")
    worker_ids_checked = resolve_bool_field("worker_ids_checked")
    worker_signatures_checked = resolve_bool_field("worker_signatures_checked")
    remarks = (
        str(data.get("remarks") or "").strip() or None
        if "remarks" in data
        else (str((existing or {}).get("remarks") or "").strip() or None)
    )

    cash_transaction_id = None
    if cash_bond_amount > 0.009 or (existing or {}).get("cash_bond_transaction_id"):
        cash_transaction_id = upsert_transaction_record(
            db,
            transaction_id=(existing or {}).get("cash_bond_transaction_id"),
            tx_type="income",
            amount=cash_bond_amount,
            recorded_by=recorded_by,
            description=build_work_permit_package_description(
                document["member_name"],
                document["house_number"],
                "Construction Bond",
                package_reference_no=package_reference_no,
            ),
            transaction_group="construction_bond_held",
            member_id=member_id,
            related_document_id=document_id,
            related_document_type="work_permit",
        )
    admin_transaction_id = None
    if admin_fee_amount > 0.009 or (existing or {}).get("admin_fee_transaction_id"):
        admin_transaction_id = upsert_transaction_record(
            db,
            transaction_id=(existing or {}).get("admin_fee_transaction_id"),
            tx_type="income",
            amount=admin_fee_amount,
            recorded_by=recorded_by,
            description=build_work_permit_package_description(
                document["member_name"],
                document["house_number"],
                "Admin Fee",
                package_reference_no=package_reference_no,
            ),
            transaction_group="construction_admin_fee",
            member_id=member_id,
            related_document_id=document_id,
            related_document_type="work_permit",
        )

    now = current_time_sql()
    if existing:
        db.execute(
            "UPDATE work_permit_processing "
            "SET member_id = ?, contractor_checked = ?, workers_checked = ?, layout_checked = ?, "
            "other_requirements_checked = ?, contractor_ids_checked = ?, worker_ids_checked = ?, worker_signatures_checked = ?, cash_bond_amount = ?, admin_fee_amount = ?, "
            "cash_bond_transaction_id = ?, admin_fee_transaction_id = ?, remarks = ?, processed_by = ?, updated_at = ? "
            "WHERE document_id = ?",
            (
                member_id,
                int(contractor_checked),
                int(workers_checked),
                int(layout_checked),
                int(other_requirements_checked),
                int(contractor_ids_checked),
                int(worker_ids_checked),
                int(worker_signatures_checked),
                round(float(cash_bond_amount), 2),
                round(float(admin_fee_amount), 2),
                cash_transaction_id,
                admin_transaction_id,
                remarks,
                recorded_by,
                now,
                document_id,
            ),
        )
        processing_id = int(existing["processing_id"])
        log_audit(
            action_type="update",
            table_name="work_permit_processing",
            record_id=processing_id,
            old_value=previous_state,
            new_value={
                "processing_id": processing_id,
                "document_id": document_id,
                "member_id": member_id,
                "contractor_checked": contractor_checked,
                "workers_checked": workers_checked,
                "layout_checked": layout_checked,
                "other_requirements_checked": other_requirements_checked,
                "contractor_ids_checked": contractor_ids_checked,
                "worker_ids_checked": worker_ids_checked,
                "worker_signatures_checked": worker_signatures_checked,
                "cash_bond_amount": round(float(cash_bond_amount), 2),
                "admin_fee_amount": round(float(admin_fee_amount), 2),
                "cash_bond_transaction_id": cash_transaction_id,
                "admin_fee_transaction_id": admin_transaction_id,
                "remarks": remarks,
                "processed_by": recorded_by,
                "updated_at": now,
            },
            admin_id=recorded_by,
        )
    else:
        cursor = db.execute(
            "INSERT INTO work_permit_processing "
            "(document_id, member_id, contractor_checked, workers_checked, layout_checked, other_requirements_checked, contractor_ids_checked, worker_ids_checked, worker_signatures_checked, "
            "cash_bond_amount, admin_fee_amount, cash_bond_transaction_id, admin_fee_transaction_id, remarks, processed_by, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                document_id,
                member_id,
                int(contractor_checked),
                int(workers_checked),
                int(layout_checked),
                int(other_requirements_checked),
                int(contractor_ids_checked),
                int(worker_ids_checked),
                int(worker_signatures_checked),
                round(float(cash_bond_amount), 2),
                round(float(admin_fee_amount), 2),
                cash_transaction_id,
                admin_transaction_id,
                remarks,
                recorded_by,
                now,
                now,
            ),
        )
        processing_id = int(cursor.lastrowid)
        log_audit(
            action_type="create",
            table_name="work_permit_processing",
            record_id=processing_id,
            old_value=None,
            new_value={
                "processing_id": processing_id,
                "document_id": document_id,
                "member_id": member_id,
                "contractor_checked": contractor_checked,
                "workers_checked": workers_checked,
                "layout_checked": layout_checked,
                "other_requirements_checked": other_requirements_checked,
                "contractor_ids_checked": contractor_ids_checked,
                "worker_ids_checked": worker_ids_checked,
                "worker_signatures_checked": worker_signatures_checked,
                "cash_bond_amount": round(float(cash_bond_amount), 2),
                "admin_fee_amount": round(float(admin_fee_amount), 2),
                "cash_bond_transaction_id": cash_transaction_id,
                "admin_fee_transaction_id": admin_transaction_id,
                "remarks": remarks,
                "processed_by": recorded_by,
                "created_at": now,
                "updated_at": now,
            },
            admin_id=recorded_by,
        )

    processing_state = build_work_permit_processing_state(db, document_id, member_id)
    db.commit()
    return jsonify(
        {
            "message": (
                "Work permit review saved."
                if section == "work_permit"
                else (
                    "Construction bond record saved."
                    if section == "construction_bond"
                    else "Permit package monitoring saved."
                )
            ),
            "processing_id": processing_id,
            "document_id": document_id,
            "cash_bond_transaction_id": cash_transaction_id,
            "admin_fee_transaction_id": admin_transaction_id,
            "processing": processing_state,
        }
    )


@app.route("/permits/deliver", methods=["POST"])
@jwt_required()
@roles_required("superadmin", "staff")
def deliver_work_permit():
    data, error = parse_json(["document_id", "channel"])
    if error:
        return error

    document_id = parse_int(data.get("document_id"), default=None, minimum=1)
    if not document_id:
        return error_response("document_id must be a positive integer.", 400)
    channel = str(data.get("channel") or "").strip().lower()
    if channel not in {"email", "dashboard"}:
        return error_response("channel must be either 'email' or 'dashboard'.", 400)

    db = get_db()
    doc = db.execute(
        "SELECT document_id, member_id, file_name, file_type, status, uploaded_at "
        "FROM documents WHERE document_id = ?",
        (document_id,),
    ).fetchone()
    if not doc:
        return error_response("Document not found.", 404)
    if normalize_document_category(doc["file_type"]) != "work_permit":
        return error_response(
            "Only approved work permit documents can be used to deliver a permit package from this workflow.",
            409,
        )
    if str(doc["status"] or "").strip().lower() != "approved":
        return error_response("Work permit must be approved before delivery.", 409)
    package_status = build_work_permit_rule_status(
        db,
        doc["member_id"],
        current_document_id=document_id,
    )
    if not package_status.get("delivery_ready"):
        return error_response(
            "Permit package delivery still requires: "
            + ", ".join(package_status.get("delivery_missing_labels") or [])
            + ".",
            409,
        )

    package_documents = []
    for item in package_status.get("required_documents", []):
        document_id_for_item = parse_int(item.get("document_id"), default=None, minimum=1)
        if not document_id_for_item or not item.get("approved"):
            continue
        package_doc = db.execute(
            "SELECT document_id, file_name, file_type FROM documents WHERE document_id = ?",
            (document_id_for_item,),
        ).fetchone()
        if not package_doc:
            continue
        package_documents.append(
            {
                "document_id": int(package_doc["document_id"]),
                "file_name": package_doc["file_name"],
                "file_type": normalize_document_category(package_doc["file_type"]),
                "label": document_type_label(package_doc["file_type"]),
            }
        )
    package_reference_no = package_status.get("package_reference_no")
    package_lines = "\n".join(
        f"- {item['label']}: Document #{item['document_id']}"
        for item in package_documents
    )
    default_email_body = (
        "Your approved permit package is ready.\n"
        + (f"Reference No: {package_reference_no}\n" if package_reference_no else "")
        + f"Documents:\n{package_lines or f'- Work Permit: Document #{document_id}'}\n"
    )

    created_by = current_admin_id()
    message = str(data.get("message") or "").strip() or None
    delivery_status = "queued"
    error_message = None
    sent_at = None
    recipient_email = None
    recipient_admin_id = None

    if channel == "email":
        recipient_email = str(data.get("recipient_email") or "").strip()
        if not recipient_email:
            return error_response("recipient_email is required for email delivery.", 400)
        subject = (
            str(data.get("subject") or "").strip()
            or (
                f"HOA Permit Package - {package_reference_no}"
                if package_reference_no
                else f"HOA Permit Package - {doc['file_name'] or document_id}"
            )
        )
        body = (
            message
            or default_email_body
        )
        sent, email_error = send_email_message(recipient_email, subject, body)
        if sent:
            delivery_status = "sent"
            sent_at = current_time_sql()
        else:
            delivery_status = "failed"
            error_message = email_error
    else:
        recipient_admin_id = parse_int(data.get("recipient_admin_id"), default=None, minimum=1)
        if not recipient_admin_id:
            return error_response(
                "recipient_admin_id is required for dashboard delivery.", 400
            )
        recipient = db.execute(
            "SELECT admin_id FROM admins WHERE admin_id = ? AND COALESCE(is_active, 1) = 1",
            (recipient_admin_id,),
        ).fetchone()
        if not recipient:
            return error_response("Recipient dashboard account not found.", 404)
        for package_document in package_documents or [
            {
                "document_id": int(document_id),
                "file_name": doc["file_name"],
                "file_type": "work_permit",
                "label": document_type_label("work_permit"),
            }
        ]:
            delivered_doc_name = package_document["file_name"] or f"Document #{package_document['document_id']}"
            delivered_doc_message = (
                message
                or (
                    "An approved permit-package document has been delivered to your dashboard. "
                    f"Document #{package_document['document_id']}"
                    + (f" | Reference No: {package_reference_no}" if package_reference_no else "")
                    + "."
                )
            )
            db.execute(
                "INSERT INTO dashboard_messages "
                "(recipient_admin_id, title, body, link_path, message_type, is_read, created_by) "
                "VALUES (?, ?, ?, ?, 'work_permit', 0, ?)",
                (
                    recipient_admin_id,
                    f"{package_document['label']}: {delivered_doc_name}",
                    delivered_doc_message,
                    f"/documents/{package_document['document_id']}/download",
                    created_by,
                ),
            )
        delivery_status = "sent"
        sent_at = current_time_sql()

    delivery_cursor = db.execute(
        "INSERT INTO permit_deliveries "
        "(document_id, channel, recipient_email, recipient_admin_id, status, message, error_message, sent_at, created_by) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (
            document_id,
            channel,
            recipient_email,
            recipient_admin_id,
            delivery_status,
            message,
            error_message,
            sent_at,
            created_by,
        ),
    )
    delivery_id = delivery_cursor.lastrowid
    log_audit(
        action_type="create",
        table_name="permit_deliveries",
        record_id=delivery_id,
        old_value=None,
        new_value={
            "delivery_id": delivery_id,
            "document_id": document_id,
            "channel": channel,
            "recipient_email": recipient_email,
            "recipient_admin_id": recipient_admin_id,
            "status": delivery_status,
            "error_message": error_message,
            "sent_at": sent_at,
        },
        admin_id=created_by,
    )
    db.commit()
    status_code = 200 if delivery_status == "sent" else 502
    return (
        jsonify(
            {
                "message": (
                    "Permit package delivered."
                    if delivery_status == "sent"
                    else "Permit package delivery failed."
                ),
                "delivery": {
                    "delivery_id": int(delivery_id),
                    "document_id": int(document_id),
                    "channel": channel,
                    "status": delivery_status,
                    "error_message": error_message,
                    "sent_at": sent_at,
                    "package_reference_no": package_reference_no,
                    "package_documents": package_documents,
                },
            }
        ),
        status_code,
    )


@app.route("/permits/deliveries", methods=["GET"])
@jwt_required()
@roles_required("superadmin", "staff")
def permit_delivery_history():
    limit = parse_int(request.args.get("limit"), default=100, minimum=1, maximum=500)
    db = get_db()
    rows = db.execute(
        "SELECT "
        "  pd.delivery_id, pd.document_id, pd.channel, pd.recipient_email, pd.recipient_admin_id, "
        "  pd.status, pd.message, pd.error_message, pd.sent_at, pd.created_at, "
        "  d.file_name, d.file_type, "
        "  COALESCE(recipient.full_name, recipient.username, 'N/A') AS recipient_admin_name, "
        "  COALESCE(sender.full_name, sender.username, 'System') AS created_by_name "
        "FROM permit_deliveries pd "
        "LEFT JOIN documents d ON d.document_id = pd.document_id "
        "LEFT JOIN admins recipient ON recipient.admin_id = pd.recipient_admin_id "
        "LEFT JOIN admins sender ON sender.admin_id = pd.created_by "
        "ORDER BY datetime(pd.created_at) DESC, pd.delivery_id DESC "
        "LIMIT ?",
        (limit,),
    ).fetchall()
    return jsonify([dict(row) for row in rows])


@app.route("/messages/inbox", methods=["GET"])
@jwt_required()
@roles_required("superadmin", "staff", "approver")
def dashboard_inbox():
    recipient_admin_id = current_admin_id()
    limit = parse_int(request.args.get("limit"), default=50, minimum=1, maximum=200)
    unread_only = parse_bool(request.args.get("unread"), default=False)
    where_clause = "WHERE recipient_admin_id = ?" + (
        " AND COALESCE(is_read, 0) = 0" if unread_only else ""
    )
    db = get_db()
    rows = db.execute(
        "SELECT message_id, recipient_admin_id, title, body, link_path, message_type, "
        "COALESCE(is_read, 0) AS is_read, read_at, created_by, created_at "
        f"FROM dashboard_messages {where_clause} "
        "ORDER BY datetime(created_at) DESC, message_id DESC "
        "LIMIT ?",
        (recipient_admin_id, limit),
    ).fetchall()
    unread_count = db.execute(
        "SELECT COUNT(*) AS count FROM dashboard_messages "
        "WHERE recipient_admin_id = ? AND COALESCE(is_read, 0) = 0",
        (recipient_admin_id,),
    ).fetchone()["count"]
    return jsonify({"unread_count": unread_count, "items": [dict(row) for row in rows]})


@app.route("/messages/<int:message_id>/read", methods=["POST"])
@jwt_required()
@roles_required("superadmin", "staff", "approver")
def mark_dashboard_message_read(message_id):
    recipient_admin_id = current_admin_id()
    db = get_db()
    message = db.execute(
        "SELECT message_id, recipient_admin_id, COALESCE(is_read, 0) AS is_read "
        "FROM dashboard_messages WHERE message_id = ?",
        (message_id,),
    ).fetchone()
    if not message:
        return error_response("Message not found.", 404)
    if int(message["recipient_admin_id"]) != int(recipient_admin_id):
        return error_response("Forbidden message access.", 403)
    if int(message["is_read"] or 0) == 1:
        return jsonify({"message": "Message already marked as read."})

    db.execute(
        "UPDATE dashboard_messages SET is_read = 1, read_at = datetime('now') WHERE message_id = ?",
        (message_id,),
    )
    db.commit()
    return jsonify({"message": "Message marked as read."})


@app.route("/security/summary", methods=["GET"])
@jwt_required()
@roles_required("superadmin", "staff")
def security_summary():
    db = get_db()
    total_readers = parse_int(
        get_setting_value("total_readers", os.getenv("HOA_TOTAL_READERS", "8")),
        default=8,
        minimum=1,
    )
    active_readers = parse_int(
        get_setting_value("active_readers", os.getenv("HOA_ACTIVE_READERS", str(total_readers))),
        default=total_readers,
        minimum=0,
        maximum=total_readers,
    )
    total_cards = db.execute("SELECT COUNT(*) AS count FROM rfid_cards").fetchone()["count"]
    active_cards = db.execute(
        "SELECT COUNT(*) AS count FROM rfid_cards rc "
        "LEFT JOIN members m ON m.member_id = rc.member_id "
        "WHERE COALESCE(m.status, 'active') = 'active'"
    ).fetchone()["count"]
    buckets = build_security_day_buckets(db, 2)
    today_key = local_now().date().strftime("%Y-%m-%d")
    yesterday_key = (local_now().date() - timedelta(days=1)).strftime("%Y-%m-%d")
    today_bucket = buckets.get(today_key, {})
    yesterday_bucket = buckets.get(yesterday_key, {})
    access_today = int(today_bucket.get("total_events") or 0)
    access_yesterday = int(yesterday_bucket.get("total_events") or 0)
    incidents_today = int(today_bucket.get("incidents") or 0)
    incidents_yesterday = int(yesterday_bucket.get("incidents") or 0)
    inactive_cards = max(int(total_cards or 0) - int(active_cards or 0), 0)
    reader_online_rate = (
        round((active_readers / total_readers) * 100, 1) if total_readers else 0
    )

    return jsonify(
        {
            "active_readers": active_readers,
            "total_readers": total_readers,
            "reader_online_rate": reader_online_rate,
            "active_cards": active_cards,
            "total_cards": total_cards,
            "inactive_cards": inactive_cards,
            "access_today": access_today,
            "access_yesterday": access_yesterday,
            "incidents_today": incidents_today,
            "incidents_yesterday": incidents_yesterday,
        }
    )


@app.route("/security/logs", methods=["GET"])
@jwt_required()
@roles_required("superadmin", "staff")
def security_logs():
    db = get_db()
    limit = parse_int(request.args.get("limit"), default=20, minimum=1, maximum=100)
    rows = db.execute(
        "SELECT "
        "  l.log_id, l.member_id, l.rfid_uid, l.access_type, l.access_time, "
        "  m.full_name, m.house_number "
        "FROM access_logs l "
        "LEFT JOIN members m ON m.member_id = l.member_id "
        "ORDER BY datetime(l.access_time) DESC LIMIT ?",
        (limit,),
    ).fetchall()
    return jsonify([dict(r) for r in rows])


@app.route("/security/incidents", methods=["GET"])
@jwt_required()
@roles_required("superadmin", "staff")
def security_incidents():
    db = get_db()
    limit = parse_int(request.args.get("limit"), default=20, minimum=1, maximum=100)
    candidate_rows = fetch_access_log_rows(db, limit=max(limit * 5, 200))
    incidents = []
    for row in candidate_rows:
        flags = classify_access_event(row["access_time"], row.get("member_status"))
        if not flags["is_incident"]:
            continue
        severity = "critical" if flags["inactive_member"] else "warning"
        title = "Inactive Member Access" if flags["inactive_member"] else "Off-hours Access Event"
        incidents.append(
            {
                "log_id": int(row["log_id"]),
                "access_time": row["access_time"],
                "rfid_uid": row.get("rfid_uid"),
                "access_type": row.get("access_type"),
                "full_name": row.get("full_name"),
                "house_number": row.get("house_number"),
                "member_status": row.get("member_status"),
                "severity": severity,
                "title": title,
            }
        )
        if len(incidents) >= limit:
            break
    return jsonify(incidents)


@app.route("/security/analytics", methods=["GET"])
@jwt_required()
@roles_required("superadmin", "staff")
def security_analytics():
    db = get_db()
    days = parse_int(request.args.get("days"), default=12, minimum=3, maximum=60)
    buckets = build_security_day_buckets(db, days)
    ordered_keys = list(day_keys(days))
    today_key = local_now().date().strftime("%Y-%m-%d")
    today_bucket = buckets.get(today_key, {})
    return jsonify(
        {
            "today_breakdown": {
                "entry": int(today_bucket.get("entry") or 0),
                "exit": int(today_bucket.get("exit") or 0),
            },
            "trend_labels": [day_label(key) for key in ordered_keys],
            "trend_counts": [int(buckets.get(key, {}).get("total_events") or 0) for key in ordered_keys],
        }
    )


@app.route("/documents", methods=["GET"])
@jwt_required()
@roles_required("superadmin", "staff", "approver")
def get_documents():
    db = get_db()
    category = (request.args.get("category") or "all").strip().lower()
    status = (request.args.get("status") or "").strip().lower()
    limit = parse_int(request.args.get("limit"), default=50, minimum=1, maximum=500)

    conditions = []
    params = []

    if status in {"pending", "approved", "rejected"}:
        conditions.append("LOWER(d.status) = ?")
        params.append(status)

    where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""
    query_limit = max(limit * 5, 200)

    rows = db.execute(
        "SELECT "
        "  d.document_id, d.member_id, d.file_name, d.file_path, d.file_type, d.mime_type, d.file_size, d.uploaded_by, "
        "  d.status, d.uploaded_at, "
        "  COALESCE(a.full_name, 'System') AS uploaded_by_name, "
        "  m.full_name AS member_name, m.house_number "
        "FROM documents d "
        "LEFT JOIN admins a ON a.admin_id = d.uploaded_by "
        "LEFT JOIN members m ON m.member_id = d.member_id "
        f"{where_clause} "
        "ORDER BY datetime(d.uploaded_at) DESC LIMIT ?",
        (*params, query_limit),
    ).fetchall()
    records = [enrich_document_record(db, row) for row in rows]
    if category and category != "all":
        records = [
            row
            for row in records
            if str(row.get("document_group") or "").strip().lower() == category
        ]
    return jsonify(records[:limit])


@app.route("/documents/summary", methods=["GET"])
@jwt_required()
@roles_required("superadmin", "staff", "approver")
def documents_summary():
    db = get_db()
    return jsonify(build_documents_summary_payload(db))


@app.route("/documents/rules", methods=["GET"])
@jwt_required()
@roles_required("superadmin", "staff", "approver")
def document_rules():
    limit = parse_int(request.args.get("limit"), default=20, minimum=1, maximum=100)
    db = get_db()
    return jsonify(build_document_rules_payload(db, limit=limit))


@app.route("/documents/rules/member/<int:member_id>", methods=["GET"])
@jwt_required()
@roles_required("superadmin", "staff", "approver")
def document_rules_for_member(member_id):
    item_id = parse_int(request.args.get("item_id"), default=None, minimum=1)
    db = get_db()
    payload = build_member_document_rule_profile(db, member_id, item_id=item_id)
    if not payload:
        return error_response("Member not found.", 404)
    return jsonify(payload)


@app.route("/documents", methods=["POST"])
@jwt_required()
@roles_required("superadmin", "staff")
def create_document():
    uploaded_by = current_admin_id()
    db = get_db()

    content_type = str(request.content_type or "").lower()
    if "multipart/form-data" in content_type:
        uploaded_file = request.files.get("file")
        if not uploaded_file or not uploaded_file.filename:
            return error_response("A file upload is required.", 400)

        original_filename = secure_filename(uploaded_file.filename)
        if not original_filename:
            return error_response("Invalid file name.", 400)

        allowed_extensions = document_allowed_extensions()
        extension = original_filename.rsplit(".", 1)[-1].lower() if "." in original_filename else ""
        if allowed_extensions and extension not in allowed_extensions:
            return error_response(
                f"Unsupported file extension. Allowed: {', '.join(sorted(allowed_extensions))}.",
                400,
            )

        raw_member_id = request.form.get("member_id")
        member_id = parse_member_id(raw_member_id)
        if raw_member_id not in (None, "", "null") and member_id is None:
            return error_response("member_id must be a positive integer.", 400)

        file_type = normalize_document_category(request.form.get("file_type"))
        if document_requires_member(file_type) and member_id is None:
            return error_response(
                "member_id is required for permit, compliance, and rental form documents.",
                400,
            )
        if member_id is not None:
            member = db.execute(
                "SELECT member_id FROM members WHERE member_id = ?", (member_id,)
            ).fetchone()
            if not member:
                return error_response("Member not found.", 404)

        file_name = str(request.form.get("file_name") or original_filename).strip() or original_filename

        upload_dir = resolve_document_upload_dir()
        upload_dir.mkdir(parents=True, exist_ok=True)

        stored_filename = (
            f"{utc_now().strftime('%Y%m%d%H%M%S')}_{uuid4().hex[:12]}_{original_filename}"
        )
        absolute_file_path = upload_dir / stored_filename
        try:
            uploaded_file.save(str(absolute_file_path))
        except OSError:
            return error_response("Failed to store uploaded file.", 500)

        file_size = parse_int(absolute_file_path.stat().st_size, default=0, minimum=0)
        mime_type = str(uploaded_file.mimetype or "").strip() or None
        try:
            stored_path = str(absolute_file_path.relative_to(BASE_DIR))
        except ValueError:
            stored_path = str(absolute_file_path)

        try:
            cursor = db.execute(
                "INSERT INTO documents (member_id, file_name, file_path, file_type, uploaded_by, status, mime_type, file_size) "
                "VALUES (?, ?, ?, ?, ?, 'pending', ?, ?)",
                (
                    member_id,
                    file_name,
                    stored_path,
                    file_type,
                    uploaded_by,
                    mime_type,
                    file_size,
                ),
            )
            document_id = cursor.lastrowid
            log_audit(
                action_type="create",
                table_name="documents",
                record_id=document_id,
                old_value=None,
                new_value={
                    "document_id": document_id,
                    "member_id": member_id,
                    "file_name": file_name,
                    "file_path": stored_path,
                    "file_type": file_type,
                    "status": "pending",
                    "mime_type": mime_type,
                    "file_size": file_size,
                },
                admin_id=uploaded_by,
            )
            db.commit()
            return jsonify({"message": "Document uploaded", "document_id": document_id}), 201
        except Exception:
            db.rollback()
            try:
                absolute_file_path.unlink()
            except OSError:
                pass
            return error_response("Failed to save uploaded document metadata.", 500)

    data, error = parse_json(["file_name", "file_type"])
    if error:
        return error

    raw_member_id = data.get("member_id")
    member_id = parse_member_id(raw_member_id)
    if raw_member_id not in (None, "", "null") and member_id is None:
        return error_response("member_id must be a positive integer.", 400)

    file_name = str(data.get("file_name") or "").strip()
    if not file_name:
        return error_response("file_name is required.", 400)
    file_type = normalize_document_category(data.get("file_type"))
    if document_requires_member(file_type) and member_id is None:
        return error_response(
            "member_id is required for permit, compliance, and rental form documents.",
            400,
        )
    if member_id is not None:
        member = db.execute(
            "SELECT member_id FROM members WHERE member_id = ?", (member_id,)
        ).fetchone()
        if not member:
            return error_response("Member not found.", 404)
    file_path = str(data.get("file_path") or "").strip() or None
    mime_type = str(data.get("mime_type") or "").strip() or None
    file_size = parse_int(data.get("file_size"), default=None, minimum=0)

    cursor = db.execute(
        "INSERT INTO documents (member_id, file_name, file_path, file_type, uploaded_by, status, mime_type, file_size) "
        "VALUES (?, ?, ?, ?, ?, 'pending', ?, ?)",
        (
            member_id,
            file_name,
            file_path,
            file_type,
            uploaded_by,
            mime_type,
            file_size,
        ),
    )
    document_id = cursor.lastrowid
    log_audit(
        action_type="create",
        table_name="documents",
        record_id=document_id,
        old_value=None,
        new_value={
            "document_id": document_id,
            "member_id": member_id,
            "file_name": file_name,
            "file_path": file_path,
            "file_type": file_type,
            "status": "pending",
            "mime_type": mime_type,
            "file_size": file_size,
        },
        admin_id=uploaded_by,
    )
    db.commit()

    return jsonify({"message": "Document created", "document_id": document_id}), 201


@app.route("/documents/templates", methods=["GET"])
@jwt_required()
@roles_required("superadmin", "staff", "approver")
def document_templates():
    return jsonify(document_template_payloads())


@app.route("/documents/form-builder/templates", methods=["GET"])
@jwt_required()
@roles_required("superadmin", "staff")
def document_form_builder_templates():
    return jsonify(
        {
            "export_enabled": bool(PYMUPDF_AVAILABLE),
            "items": form_builder_template_payloads(),
        }
    )


@app.route("/documents/form-builder/export", methods=["POST"])
@jwt_required()
@roles_required("superadmin", "staff")
def export_document_form_builder():
    if not PYMUPDF_AVAILABLE:
        return error_response("Template-based PDF export support is not installed on this server.", 503)

    data, error = parse_json(["template_key", "values", "signature_name"])
    if error:
        return error

    template_record = resolve_form_builder_template(data.get("template_key"))
    if not template_record:
        return error_response("Form builder template not found.", 404)

    raw_member_id = data.get("member_id")
    member_id = parse_member_id(raw_member_id)
    if template_record.get("member_required") and member_id is None:
        return error_response("member_id is required for this HOA form.", 400)

    db = get_db()
    member_record = None
    if member_id is not None:
        member_record = load_member_form_profile(db, member_id)
        if not member_record:
            return error_response("Member not found.", 404)

    field_values, validation_error = validate_form_builder_values(
        template_record,
        data.get("values"),
        member_record=member_record,
    )
    if validation_error:
        return error_response(validation_error, 400)

    package_reference_no = None
    if is_permit_package_template(template_record["key"]):
        package_reference_no = resolve_permit_package_reference(
            db,
            template_record["key"],
            member_record["member_id"] if member_record else None,
            explicit_reference=package_reference_from_field_values(
                template_record["key"], field_values
            ),
        )
        if normalize_document_category(template_record["key"]) == "gate_pass":
            field_values["work_permit_number"] = package_reference_no
        else:
            field_values["package_reference_no"] = package_reference_no

    signature_name = normalize_form_builder_text(data.get("signature_name"))
    if not signature_name:
        return error_response("signature_name is required.", 400)
    signature_role = normalize_form_builder_text(
        data.get("signature_role") or template_record.get("default_signature_role") or "Applicant"
    )
    signature_image_bytes, signature_error = decode_signature_data_url(
        data.get("signature_data_url")
    )
    if signature_error:
        return error_response(signature_error, 400)

    display_file_name = build_generated_form_file_name(
        template_record,
        member_record=member_record,
        custom_name=data.get("file_name"),
    )
    safe_base_name = secure_filename(display_file_name) or f"{template_record['key']}.pdf"
    if not safe_base_name.lower().endswith(".pdf"):
        safe_base_name = f"{safe_base_name}.pdf"

    try:
        pdf_bytes = build_form_builder_pdf(
            template_record=template_record,
            member_record=member_record,
            field_values=field_values,
            signature_name=signature_name,
            signature_role=signature_role,
            signature_image_bytes=signature_image_bytes,
        )
    except RuntimeError as exc:
        return error_response(str(exc), 503)
    except Exception:
        return error_response("Failed to generate the HOA form PDF.", 500)

    upload_dir = resolve_document_upload_dir()
    upload_dir.mkdir(parents=True, exist_ok=True)
    stored_filename = (
        f"{utc_now().strftime('%Y%m%d%H%M%S')}_{uuid4().hex[:12]}_{safe_base_name}"
    )
    absolute_file_path = upload_dir / stored_filename
    try:
        absolute_file_path.write_bytes(pdf_bytes)
    except OSError:
        return error_response("Failed to store the generated HOA form.", 500)

    try:
        stored_path = str(absolute_file_path.relative_to(BASE_DIR))
    except ValueError:
        stored_path = str(absolute_file_path)

    uploaded_by = current_admin_id()
    file_type = normalize_document_category(template_record["document_type"])
    file_size = len(pdf_bytes)
    mime_type = "application/pdf"

    try:
        cursor = db.execute(
            "INSERT INTO documents (member_id, file_name, file_path, file_type, uploaded_by, status, mime_type, file_size) "
            "VALUES (?, ?, ?, ?, ?, 'pending', ?, ?)",
            (
                member_record["member_id"] if member_record else None,
                display_file_name,
                stored_path,
                file_type,
                uploaded_by,
                mime_type,
                file_size,
            ),
        )
        document_id = cursor.lastrowid
        db.execute(
            "INSERT INTO document_form_data "
            "(document_id, template_key, field_values, package_reference_no, signature_name, signature_role) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (
                document_id,
                template_record["key"],
                serialize_audit_value(field_values),
                package_reference_no,
                signature_name,
                signature_role,
            ),
        )
        log_audit(
            action_type="create",
            table_name="documents",
            record_id=document_id,
            old_value=None,
            new_value={
                "document_id": document_id,
                "member_id": member_record["member_id"] if member_record else None,
                "file_name": display_file_name,
                "file_type": file_type,
                "file_path": stored_path,
                "status": "pending",
                "mime_type": mime_type,
                "file_size": file_size,
                "generated_from": template_record["key"],
                "package_reference_no": package_reference_no,
                "signature_role": signature_role,
            },
            admin_id=uploaded_by,
        )
        db.commit()
    except Exception:
        db.rollback()
        try:
            absolute_file_path.unlink()
        except OSError:
            pass
        return error_response("Failed to save the generated HOA form.", 500)

    return (
        jsonify(
            {
                "message": "HOA form generated and saved to Documents.",
                "document_id": document_id,
                "file_name": display_file_name,
                "download_path": f"/documents/{document_id}/download",
                "file_type": file_type,
                "package_reference_no": package_reference_no,
                "status": "pending",
            }
        ),
        201,
    )


@app.route("/documents/templates/<template_key>/download", methods=["GET"])
@jwt_required()
@roles_required("superadmin", "staff", "approver")
def download_document_template(template_key):
    template_record = resolve_hoa_template_record(template_key)
    if not template_record:
        return error_response("Document template not found.", 404)
    if not template_record["available"]:
        return error_response("Template file is missing on the server.", 404)

    return send_file(
        str(template_record["path"]),
        as_attachment=True,
        download_name=template_record["file_name"],
        mimetype=guess_mimetype(template_record["file_name"], default="application/octet-stream"),
    )


@app.route("/documents/<int:document_id>/download", methods=["GET"])
@jwt_required()
@roles_required("superadmin", "staff", "approver")
def download_document(document_id):
    db = get_db()
    doc = db.execute(
        "SELECT document_id, file_name, file_path, mime_type FROM documents WHERE document_id = ?",
        (document_id,),
    ).fetchone()
    if not doc:
        return error_response("Document not found.", 404)

    resolved_path = resolve_document_path(doc["file_path"])
    if resolved_path is None:
        return error_response("No file is attached to this document.", 404)
    if not resolved_path.exists() or not resolved_path.is_file():
        return error_response("Stored file not found on server.", 404)
    upload_dir = resolve_document_upload_dir()
    try:
        resolved_path.relative_to(upload_dir)
    except ValueError:
        return error_response("Document path is outside managed storage.", 403)

    download_name = str(doc["file_name"] or "").strip() or resolved_path.name
    mimetype = str(doc["mime_type"] or "").strip() or None
    return send_file(
        str(resolved_path),
        as_attachment=True,
        download_name=download_name,
        mimetype=mimetype,
    )


def apply_document_approval(db, document_id, status, approved_by, remarks=None, source="manual"):
    doc = db.execute(
        "SELECT document_id, member_id, status, file_name, file_type FROM documents WHERE document_id = ?",
        (document_id,),
    ).fetchone()
    if not doc:
        return None, "Document not found.", 404
    if doc["status"] != "pending":
        return None, "Document has already been processed.", 409

    normalized_type = normalize_document_category(doc["file_type"])
    if status == "approved" and normalized_type in WORK_PERMIT_REQUIRED_TYPES:
        package_status = build_work_permit_rule_status(
            db, doc["member_id"], current_document_id=document_id
        )
        if package_status["member_required"]:
            return (
                None,
                f"{document_type_label(normalized_type)} approval requires the document to be linked to a member record.",
                409,
            )
        document_status = (
            package_status.get("document_statuses", {}).get(normalized_type)
            or {
                "ready_for_approval": package_status.get("ready_for_approval"),
                "missing_labels": package_status.get("missing_approved_requirements", []),
            }
        )
        if not document_status.get("ready_for_approval"):
            return (
                None,
                f"{document_type_label(normalized_type)} approval still requires: "
                + ", ".join(document_status.get("missing_labels") or [])
                + ".",
                409,
            )

    approval_cursor = db.execute(
        "INSERT INTO approvals (document_id, approved_by, status, remarks) VALUES (?, ?, ?, ?)",
        (document_id, approved_by, status, remarks),
    )
    db.execute(
        "UPDATE documents SET status = ? WHERE document_id = ?",
        (status, document_id),
    )
    log_audit(
        action_type="create",
        table_name="approvals",
        record_id=approval_cursor.lastrowid,
        old_value=None,
        new_value={
            "document_id": document_id,
            "status": status,
            "remarks": remarks,
            "approved_by": approved_by,
            "source": source,
        },
        admin_id=approved_by,
    )
    log_audit(
        action_type="update",
        table_name="documents",
        record_id=document_id,
        old_value={"status": doc["status"]},
        new_value={"status": status},
        admin_id=approved_by,
    )

    return {
        "approval_id": approval_cursor.lastrowid,
        "document_id": document_id,
        "file_name": doc["file_name"],
        "file_type": normalized_type,
        "status": status,
        "remarks": remarks,
        "approved_by": approved_by,
        "source": source,
    }, None, 200


@app.route("/approvals/pending", methods=["GET"])
@jwt_required()
@roles_required("superadmin", "staff", "approver")
def approvals_pending():
    db = get_db()
    rows = db.execute(
        "SELECT "
        "  d.document_id, d.member_id, d.file_name, d.file_type, d.status, d.uploaded_at, d.uploaded_by, "
        "  COALESCE(a.full_name, 'System') AS submitted_by, "
        "  m.full_name AS member_name, m.house_number "
        "FROM documents d "
        "LEFT JOIN admins a ON a.admin_id = d.uploaded_by "
        "LEFT JOIN members m ON m.member_id = d.member_id "
        "WHERE d.status = 'pending' "
        "ORDER BY datetime(d.uploaded_at) DESC"
    ).fetchall()
    return jsonify([enrich_document_record(db, row) for row in rows])


@app.route("/approvals/history", methods=["GET"])
@jwt_required()
@roles_required("superadmin", "staff", "approver")
def approvals_history():
    db = get_db()
    limit = parse_int(request.args.get("limit"), default=50, minimum=1, maximum=500)
    rows = db.execute(
        "SELECT "
        "  ap.approval_id, ap.document_id, ap.status, ap.remarks, ap.action_time, ap.approved_by, "
        "  d.member_id, d.file_name, d.file_type, d.uploaded_at, "
        "  COALESCE(approver.full_name, 'System') AS approved_by_name, "
        "  COALESCE(submitter.full_name, 'System') AS submitted_by, "
        "  m.full_name AS member_name, m.house_number "
        "FROM approvals ap "
        "LEFT JOIN documents d ON d.document_id = ap.document_id "
        "LEFT JOIN admins approver ON approver.admin_id = ap.approved_by "
        "LEFT JOIN admins submitter ON submitter.admin_id = d.uploaded_by "
        "LEFT JOIN members m ON m.member_id = d.member_id "
        "ORDER BY datetime(ap.action_time) DESC LIMIT ?",
        (limit,),
    ).fetchall()
    return jsonify([enrich_document_record(db, row) for row in rows])


@app.route("/approvals/action", methods=["POST"])
@jwt_required()
@roles_required("superadmin", "approver")
def approvals_action():
    data, error = parse_json(["document_id", "status"])
    if error:
        return error

    status = data["status"].strip().lower()
    if status not in {"approved", "rejected"}:
        return error_response("Status must be 'approved' or 'rejected'.", 400)

    approved_by = current_admin_id()
    remarks = (data.get("remarks") or "").strip() or None
    db = get_db()
    _, failure_message, failure_code = apply_document_approval(
        db=db,
        document_id=data["document_id"],
        status=status,
        approved_by=approved_by,
        remarks=remarks,
        source="manual",
    )
    if failure_message:
        return error_response(failure_message, failure_code)
    db.commit()

    return jsonify({"message": f"Document {status}."})


@app.route("/approvals/rfid", methods=["POST"])
def approvals_action_rfid():
    auth_context, auth_error, auth_code = authorize_rfid_admin_request(
        required_roles={"superadmin", "approver"}
    )
    if auth_error:
        return error_response(auth_error, auth_code)

    data, error = parse_json(["document_id", "rfid_uid"])
    if error:
        return error

    status = str(data.get("status") or "approved").strip().lower()
    if status not in {"approved", "rejected"}:
        return error_response("Status must be 'approved' or 'rejected'.", 400)

    admin_row, auth_error, auth_code = authenticate_admin_via_rfid(
        uid=data.get("rfid_uid"),
        required_roles={"superadmin", "approver"},
    )
    if auth_error:
        return error_response(auth_error, auth_code)

    remarks = (data.get("remarks") or "").strip() or None
    db = get_db()
    approval, failure_message, failure_code = apply_document_approval(
        db=db,
        document_id=data["document_id"],
        status=status,
        approved_by=admin_row["admin_id"],
        remarks=remarks,
        source="rfid_manual",
    )
    if failure_message:
        return error_response(failure_message, failure_code)
    db.commit()
    return jsonify({"message": f"Document {status}.", "approval": approval})


@app.route("/approvals/rfid/auto", methods=["POST"])
def approvals_auto_rfid():
    auth_context, auth_error, auth_code = authorize_rfid_admin_request(
        required_roles={"superadmin", "approver"}
    )
    if auth_error:
        return error_response(auth_error, auth_code)

    data, error = parse_json(["rfid_uid"])
    if error:
        return error

    admin_row, auth_error, auth_code = authenticate_admin_via_rfid(
        uid=data.get("rfid_uid"),
        required_roles={"superadmin", "approver"},
    )
    if auth_error:
        return error_response(auth_error, auth_code)

    requested_document_id = parse_int(
        data.get("document_id"), default=None, minimum=1
    )
    allowed_types = configured_rfid_auto_approve_types()
    db = get_db()

    pending_rows = db.execute(
        "SELECT document_id, file_name, file_type, status, uploaded_at "
        "FROM documents WHERE status = 'pending' "
        "ORDER BY datetime(uploaded_at) ASC, document_id ASC LIMIT 200"
    ).fetchall()

    target_doc = None
    for row in pending_rows:
        if requested_document_id and int(row["document_id"]) != requested_document_id:
            continue
        normalized_type = normalize_document_category(row["file_type"])
        if allowed_types and normalized_type not in allowed_types:
            continue
        target_doc = row
        break

    if not target_doc:
        if requested_document_id:
            return error_response(
                "No pending document found for this ID within auto-approval rules.",
                404,
            )
        return error_response(
            "No pending document matches configured RFID auto-approval rules.",
            404,
        )

    remarks = (data.get("remarks") or "").strip()
    if not remarks:
        remarks = f"RFID auto-approval by {admin_row['username']}"
    approval, failure_message, failure_code = apply_document_approval(
        db=db,
        document_id=target_doc["document_id"],
        status="approved",
        approved_by=admin_row["admin_id"],
        remarks=remarks,
        source="rfid_auto",
    )
    if failure_message:
        return error_response(failure_message, failure_code)
    db.commit()
    return jsonify({"message": "Document auto-approved.", "approval": approval})


@app.route("/search/global", methods=["GET"])
@jwt_required()
@roles_required("superadmin", "staff", "approver")
def global_search():
    raw_query = str(request.args.get("q") or "").strip()
    limit = parse_int(request.args.get("limit"), default=20, minimum=1, maximum=100)
    if len(raw_query) < 2:
        return jsonify({"query": raw_query, "total": 0, "results": []})

    search_term = f"%{raw_query.lower()}%"
    role = str(get_jwt().get("role") or "").strip().lower()
    can_view_ops_sections = role in {"superadmin", "staff"}
    bucket_limit = max(5, min(limit, 30))

    db = get_db()
    results = []

    if can_view_ops_sections:
        member_rows = db.execute(
            "SELECT member_id, full_name, house_number, status, created_at "
            "FROM members "
            "WHERE LOWER(COALESCE(full_name, '')) LIKE ? "
            "   OR LOWER(COALESCE(house_number, '')) LIKE ? "
            "   OR LOWER(COALESCE(contact_number, '')) LIKE ? "
            "   OR LOWER(COALESCE(email, '')) LIKE ? "
            "ORDER BY datetime(created_at) DESC, member_id DESC "
            "LIMIT ?",
            (search_term, search_term, search_term, search_term, bucket_limit),
        ).fetchall()
        for row in member_rows:
            member_id = int(row["member_id"])
            status = str(row["status"] or "active").lower()
            results.append(
                {
                    "type": "member",
                    "record_id": member_id,
                    "section_id": "members",
                    "target_id": f"member-row-{member_id}",
                    "title": row["full_name"] or f"Member #{member_id}",
                    "subtitle": f"House {row['house_number'] or '-'} | {status}",
                    "event_time": row["created_at"],
                }
            )

        transaction_rows = db.execute(
            "SELECT transaction_id, type, description, amount, recorded_at "
            "FROM transactions "
            "WHERE LOWER(COALESCE(description, '')) LIKE ? "
            "   OR LOWER(COALESCE(type, '')) LIKE ? "
            "ORDER BY datetime(recorded_at) DESC, transaction_id DESC "
            "LIMIT ?",
            (search_term, search_term, bucket_limit),
        ).fetchall()
        for row in transaction_rows:
            transaction_id = int(row["transaction_id"])
            tx_type = str(row["type"] or "expense").lower()
            ref_id = f"TXN-{transaction_id}"
            results.append(
                {
                    "type": "financial",
                    "record_id": transaction_id,
                    "ref_id": ref_id,
                    "section_id": "financial",
                    "target_id": f"financial-row-{ref_id}",
                    "title": row["description"]
                    or ("Income Entry" if tx_type == "income" else "Expense Entry"),
                    "subtitle": f"{tx_type} | amount {float(row['amount'] or 0):.2f}",
                    "event_time": row["recorded_at"],
                }
            )

        contribution_rows = db.execute(
            "SELECT "
            "  c.contribution_id, c.member_id, c.amount, c.payment_method, c.reference_no, c.contributed_at, "
            "  m.full_name "
            "FROM contributions c "
            "LEFT JOIN members m ON m.member_id = c.member_id "
            "WHERE LOWER(COALESCE(m.full_name, '')) LIKE ? "
            "   OR LOWER(COALESCE(c.reference_no, '')) LIKE ? "
            "   OR LOWER(COALESCE(c.payment_method, '')) LIKE ? "
            "ORDER BY datetime(c.contributed_at) DESC, c.contribution_id DESC "
            "LIMIT ?",
            (search_term, search_term, search_term, bucket_limit),
        ).fetchall()
        for row in contribution_rows:
            contribution_id = int(row["contribution_id"])
            ref_id = f"CON-{contribution_id}"
            member_label = row["full_name"] or f"Member #{int(row['member_id'])}"
            results.append(
                {
                    "type": "financial",
                    "record_id": contribution_id,
                    "ref_id": ref_id,
                    "section_id": "financial",
                    "target_id": f"financial-row-{ref_id}",
                    "title": f"Member Payment - {member_label}",
                    "subtitle": f"income | amount {float(row['amount'] or 0):.2f}",
                    "event_time": row["contributed_at"],
                }
            )

        incident_rows = db.execute(
            "SELECT "
            "  l.log_id, l.access_time, l.rfid_uid, l.access_type, "
            "  m.full_name, m.house_number, COALESCE(m.status, 'active') AS member_status, "
            "  CASE "
            "    WHEN COALESCE(m.status, 'active') = 'inactive' THEN 'critical' "
            "    WHEN CAST(strftime('%H', l.access_time) AS INTEGER) < 5 "
            "      OR CAST(strftime('%H', l.access_time) AS INTEGER) > 22 THEN 'warning' "
            "    ELSE 'info' "
            "  END AS severity, "
            "  CASE "
            "    WHEN COALESCE(m.status, 'active') = 'inactive' THEN 'Inactive Member Access' "
            "    WHEN CAST(strftime('%H', l.access_time) AS INTEGER) < 5 "
            "      OR CAST(strftime('%H', l.access_time) AS INTEGER) > 22 THEN 'Off-hours Access Event' "
            "    ELSE 'Unusual Access Event' "
            "  END AS title "
            "FROM access_logs l "
            "LEFT JOIN members m ON m.member_id = l.member_id "
            "WHERE (COALESCE(m.status, 'active') = 'inactive' "
            "   OR CAST(strftime('%H', l.access_time) AS INTEGER) < 5 "
            "   OR CAST(strftime('%H', l.access_time) AS INTEGER) > 22) "
            "AND (LOWER(COALESCE(m.full_name, '')) LIKE ? "
            "   OR LOWER(COALESCE(m.house_number, '')) LIKE ? "
            "   OR LOWER(COALESCE(l.rfid_uid, '')) LIKE ? "
            "   OR LOWER(COALESCE(l.access_type, '')) LIKE ?) "
            "ORDER BY datetime(l.access_time) DESC, l.log_id DESC "
            "LIMIT ?",
            (search_term, search_term, search_term, search_term, bucket_limit),
        ).fetchall()
        for row in incident_rows:
            log_id = int(row["log_id"])
            severity = str(row["severity"] or "info").lower()
            results.append(
                {
                    "type": "security_incident",
                    "record_id": log_id,
                    "section_id": "security",
                    "target_id": f"security-incident-{log_id}",
                    "title": row["title"] or "Security Incident",
                    "subtitle": (
                        f"{row['full_name'] or 'Unknown Member'} | "
                        f"{row['house_number'] or 'No Unit'} | "
                        f"{row['rfid_uid'] or 'Unknown RFID'} | {severity}"
                    ),
                    "event_time": row["access_time"],
                }
            )

    document_rows = db.execute(
        "SELECT "
        "  d.document_id, d.file_name, d.file_type, d.status, d.uploaded_at, "
        "  COALESCE(a.full_name, 'System') AS uploaded_by_name "
        "FROM documents d "
        "LEFT JOIN admins a ON a.admin_id = d.uploaded_by "
        "WHERE LOWER(COALESCE(d.file_name, '')) LIKE ? "
        "   OR LOWER(COALESCE(d.file_type, '')) LIKE ? "
        "   OR LOWER(COALESCE(d.status, '')) LIKE ? "
        "   OR LOWER(COALESCE(a.full_name, '')) LIKE ? "
        "ORDER BY datetime(d.uploaded_at) DESC, d.document_id DESC "
        "LIMIT ?",
        (search_term, search_term, search_term, search_term, bucket_limit),
    ).fetchall()
    for row in document_rows:
        document_id = int(row["document_id"])
        status = str(row["status"] or "pending").lower()
        section_id = "approvals" if status == "pending" else "documents"
        target_id = (
            f"pending-approval-{document_id}"
            if status == "pending"
            else f"document-row-{document_id}"
        )
        results.append(
            {
                "type": "document",
                "record_id": document_id,
                "section_id": section_id,
                "target_id": target_id,
                "title": row["file_name"] or f"Document #{document_id}",
                "subtitle": (
                    f"{row['file_type'] or 'general'} | {status} | "
                    f"by {row['uploaded_by_name'] or 'System'}"
                ),
                "event_time": row["uploaded_at"],
            }
        )

    approval_rows = db.execute(
        "SELECT "
        "  ap.approval_id, ap.document_id, ap.status, ap.remarks, ap.action_time, "
        "  d.file_name, COALESCE(approver.full_name, 'System') AS approved_by_name "
        "FROM approvals ap "
        "LEFT JOIN documents d ON d.document_id = ap.document_id "
        "LEFT JOIN admins approver ON approver.admin_id = ap.approved_by "
        "WHERE LOWER(COALESCE(d.file_name, '')) LIKE ? "
        "   OR LOWER(COALESCE(ap.status, '')) LIKE ? "
        "   OR LOWER(COALESCE(ap.remarks, '')) LIKE ? "
        "   OR LOWER(COALESCE(approver.full_name, '')) LIKE ? "
        "ORDER BY datetime(ap.action_time) DESC, ap.approval_id DESC "
        "LIMIT ?",
        (search_term, search_term, search_term, search_term, bucket_limit),
    ).fetchall()
    for row in approval_rows:
        approval_id = int(row["approval_id"])
        results.append(
            {
                "type": "approval",
                "record_id": approval_id,
                "section_id": "approvals",
                "target_id": f"approval-history-{approval_id}",
                "title": row["file_name"] or f"Document #{int(row['document_id'])}",
                "subtitle": (
                    f"{str(row['status'] or '-').lower()} | "
                    f"by {row['approved_by_name'] or 'System'}"
                ),
                "event_time": row["action_time"],
            }
        )

    results.sort(
        key=lambda item: parse_sql_datetime(item.get("event_time")) or datetime.min,
        reverse=True,
    )
    trimmed_results = results[:limit]

    counts = {}
    for item in trimmed_results:
        result_type = item["type"]
        counts[result_type] = counts.get(result_type, 0) + 1

    return jsonify(
        {
            "query": raw_query,
            "total": len(trimmed_results),
            "results": trimmed_results,
            "counts": counts,
        }
    )


@app.route("/dashboard/summary", methods=["GET"])
@jwt_required()
@roles_required("superadmin", "staff", "approver")
def dashboard_summary():
    db = get_db()
    dues_snapshot = current_month_dues_snapshot(db)

    total_members = db.execute("SELECT COUNT(*) AS count FROM members").fetchone()["count"]
    active_members = db.execute(
        "SELECT COUNT(*) AS count FROM members WHERE COALESCE(status, 'active') = 'active'"
    ).fetchone()["count"]
    new_members_this_month = db.execute(
        "SELECT COUNT(*) AS count FROM members "
        "WHERE strftime('%Y-%m', COALESCE(joined_date, created_at)) = strftime('%Y-%m', 'now')"
    ).fetchone()["count"]
    new_members_last_month = db.execute(
        "SELECT COUNT(*) AS count FROM members "
        "WHERE strftime('%Y-%m', COALESCE(joined_date, created_at)) = strftime('%Y-%m', date('now', 'start of month', '-1 day'))"
    ).fetchone()["count"]
    paid_this_month = db.execute(
        "SELECT COUNT(DISTINCT member_id) AS count FROM contributions "
        "WHERE strftime('%Y-%m', contributed_at) = strftime('%Y-%m', 'now')"
    ).fetchone()["count"]
    paid_last_month = db.execute(
        "SELECT COUNT(DISTINCT member_id) AS count FROM contributions "
        "WHERE strftime('%Y-%m', contributed_at) = strftime('%Y-%m', date('now', 'start of month', '-1 day'))"
    ).fetchone()["count"]
    security_buckets = build_security_day_buckets(db, 2)
    today_key = local_now().date().strftime("%Y-%m-%d")
    yesterday_key = (local_now().date() - timedelta(days=1)).strftime("%Y-%m-%d")
    security_events_today = int(security_buckets.get(today_key, {}).get("incidents") or 0)
    security_events_yesterday = int(security_buckets.get(yesterday_key, {}).get("incidents") or 0)
    pending_approvals = db.execute(
        "SELECT COUNT(*) AS count FROM documents WHERE status = 'pending'"
    ).fetchone()["count"]
    pending_approvals_overdue = db.execute(
        "SELECT COUNT(*) AS count FROM documents "
        "WHERE status = 'pending' AND date(uploaded_at) <= date('now', '-3 day')"
    ).fetchone()["count"]
    total_collected = float(
        db.execute("SELECT COALESCE(SUM(amount), 0) AS total FROM contributions").fetchone()["total"]
    ) + transaction_amount_total(
        db,
        tx_type="income",
        exclude_groups=OFFICE_INCOME_EXCLUDED_GROUPS,
    )
    total_expenses = transaction_amount_total(
        db,
        tx_type="expense",
        exclude_groups=OFFICE_EXPENSE_EXCLUDED_GROUPS,
    )

    collection_rate = round((paid_this_month / total_members) * 100, 1) if total_members else 0
    collection_rate_last_month = (
        round((paid_last_month / total_members) * 100, 1) if total_members else 0
    )

    return jsonify(
        {
            "total_members": total_members,
            "active_members": active_members,
            "inactive_members": max(int(total_members or 0) - int(active_members or 0), 0),
            "new_members_this_month": new_members_this_month,
            "new_members_last_month": new_members_last_month,
            "collection_rate": collection_rate,
            "collection_rate_last_month": collection_rate_last_month,
            "paid_this_month": paid_this_month,
            "paid_last_month": paid_last_month,
            "security_events_today": security_events_today,
            "security_events_yesterday": security_events_yesterday,
            "pending_approvals": pending_approvals,
            "pending_approvals_overdue": pending_approvals_overdue,
            "due_collection_rate": dues_snapshot["collection_rate_due"],
            "arrears_total": dues_snapshot["arrears_total"],
            "members_with_arrears": dues_snapshot["members_with_arrears"],
            "members_paid_this_month": dues_snapshot.get("members_paid_this_month", 0),
            "standing_counts": dues_snapshot.get(
                "standing_counts",
                {"good_standing": 0, "delinquent": 0, "dormant": 0},
            ),
            "dues_schedule": dues_snapshot.get("dues_schedule", monthly_due_schedule_snapshot(db)),
            "total_collected": round(float(total_collected), 2),
            "total_expenses": round(float(total_expenses), 2),
            "net_balance": round(float(total_collected) - float(total_expenses), 2),
        }
    )


@app.route("/export-payments")
@jwt_required()
@roles_required("superadmin", "staff")
def export_payments():
    if not OPENPYXL_AVAILABLE:
        return error_response(
            "Excel export support is not installed on this server.",
            503,
        )

    template_path = Path(app.config["HOA_EXCEL_TEMPLATE"])
    output_path = Path(app.config["HOA_EXPORT_FILE"])
    db = get_db()
    dues_snapshot = monthly_due_schedule_snapshot(db)
    rows = db.execute(
        "SELECT "
        "  c.member_id, "
        "  COALESCE(m.full_name, 'Member #' || c.member_id) AS name, "
        "  m.house_number AS house_no, "
        "  m.contact_number AS contact, "
        "  COALESCE(m.monthly_due, 0) AS monthly_due, "
        "  strftime('%Y-%m', c.contributed_at) AS month, "
        "  c.amount AS amount_paid, "
        "  c.contributed_at AS payment_date, "
        "  c.payment_method AS method, "
        "  c.reference_no AS receipt_no "
        "FROM contributions c "
        "LEFT JOIN members m ON m.member_id = c.member_id "
        "ORDER BY datetime(c.contributed_at) DESC, c.contribution_id DESC"
    ).fetchall()

    if template_path.exists():
        wb = load_workbook(str(template_path))
        ws = wb["Member_Payments"] if "Member_Payments" in wb.sheetnames else wb.active
        ws.title = "Member_Payments"
    else:
        wb = Workbook()
        ws = wb.active
        ws.title = "Member_Payments"
        ws.append(
            [
                "member_id",
                "name",
                "house_no",
                "contact",
                "monthly_due",
                "month",
                "amount_paid",
                "payment_date",
                "method",
                "receipt_no",
            ]
        )

    if ws.max_row > 1:
        ws.delete_rows(2, ws.max_row - 1)

    for row in rows:
        effective_monthly_due = resolve_monthly_due_amount(
            dues_snapshot["items"],
            target_date=row["payment_date"],
            target_month_key=row["month"],
            default=float(row["monthly_due"] or 0),
        )
        ws.append(
            [
                row["member_id"],
                row["name"],
                row["house_no"],
                row["contact"],
                effective_monthly_due,
                row["month"],
                row["amount_paid"],
                row["payment_date"],
                row["method"],
                row["receipt_no"],
            ]
        )

    try:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        wb.save(str(output_path))
    except OSError:
        return error_response("Failed to write the payment export file.", 500)
    except Exception:
        return error_response("Failed to generate the payment export file.", 500)
    return send_file(str(output_path), as_attachment=True)


if __name__ == "__main__":
    debug_mode = os.getenv("FLASK_DEBUG", "0") == "1"
    app.run(debug=debug_mode)
