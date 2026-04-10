from __future__ import annotations

import os
import sqlite3
import sys
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

import bcrypt


PROJECT_ROOT = Path(__file__).resolve().parents[2]
APPLICATION_DIR = PROJECT_ROOT / "Application"
if str(APPLICATION_DIR) not in sys.path:
    sys.path.insert(0, str(APPLICATION_DIR))

from db import db_engine, resolve_db_path  # noqa: E402


def load_env_file(env_path: Path) -> None:
    if not env_path.exists():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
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


def utc_now() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


def sql_datetime(value: datetime) -> str:
    return value.strftime("%Y-%m-%d %H:%M:%S")


def shift_month(anchor: datetime, months: int) -> datetime:
    month_index = anchor.month - 1 + months
    year = anchor.year + (month_index // 12)
    month = month_index % 12 + 1
    day = min(anchor.day, 28)
    return anchor.replace(year=year, month=month, day=day)


def month_key(value: datetime) -> str:
    return value.strftime("%Y-%m")


def table_count(conn: sqlite3.Connection, table_name: str) -> int:
    return int(conn.execute(f"SELECT COUNT(*) FROM {table_name}").fetchone()[0])


def ensure_admin(
    conn: sqlite3.Connection,
    *,
    full_name: str,
    username: str,
    role: str,
    password: str,
) -> int:
    row = conn.execute(
        "SELECT admin_id FROM admins WHERE username = ?",
        (username,),
    ).fetchone()
    if row:
        return int(row[0])

    password_hash = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode(
        "utf-8"
    )
    cursor = conn.execute(
        "INSERT INTO admins (full_name, username, password_hash, role, is_active, created_at) "
        "VALUES (?, ?, ?, ?, 1, ?)",
        (full_name, username, password_hash, role, sql_datetime(utc_now())),
    )
    return int(cursor.lastrowid)


def ensure_members(conn: sqlite3.Connection) -> None:
    if table_count(conn, "members") > 0:
        return

    now = utc_now()
    rows = [
        ("Ana Rivera", "A-101", "0917000001", "ana.rivera@example.com", "active", 1500, shift_month(now, -6)),
        ("Brian Santos", "A-102", "0917000002", "brian.santos@example.com", "active", 1300, shift_month(now, -5)),
        ("Carla Lim", "B-201", "0917000003", "carla.lim@example.com", "active", 1200, shift_month(now, -4)),
        ("David Ong", "B-202", "0917000004", "david.ong@example.com", "active", 1200, shift_month(now, -4)),
        ("Elaine Cruz", "C-301", "0917000005", "elaine.cruz@example.com", "active", 1400, shift_month(now, -3)),
        ("Frank Dela Rosa", "C-302", "0917000006", "frank.delarosa@example.com", "inactive", 1100, shift_month(now, -5)),
        ("Grace Molina", "D-401", "0917000007", "grace.molina@example.com", "active", 1250, shift_month(now, -2)),
        ("Henry Yu", "D-402", "0917000008", "henry.yu@example.com", "active", 1250, shift_month(now, -2)),
        ("Irene Tan", "E-501", "0917000009", "irene.tan@example.com", "active", 1350, shift_month(now, -1)),
        ("Jose Pineda", "E-502", "0917000010", "jose.pineda@example.com", "inactive", 1000, shift_month(now, -1)),
        ("Karen Villanueva", "F-601", "0917000011", "karen.villanueva@example.com", "active", 1450, shift_month(now, -8)),
        ("Leo Bautista", "F-602", "0917000012", "leo.bautista@example.com", "active", 1500, shift_month(now, -7)),
    ]
    conn.executemany(
        "INSERT INTO members "
        "(full_name, house_number, contact_number, email, status, monthly_due, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        [
            (
                full_name,
                house_number,
                contact,
                email,
                status,
                monthly_due,
                sql_datetime(created_at.replace(hour=9, minute=30, second=0, microsecond=0)),
            )
            for full_name, house_number, contact, email, status, monthly_due, created_at in rows
        ],
    )


def ensure_rfid_cards(conn: sqlite3.Connection) -> None:
    if table_count(conn, "rfid_cards") > 0:
        return

    members = conn.execute(
        "SELECT member_id, COALESCE(created_at, datetime('now')) AS created_at "
        "FROM members ORDER BY member_id ASC"
    ).fetchall()
    payload = []
    for idx, row in enumerate(members, start=1):
        uid = f"RFID-{idx:04d}"
        payload.append(
            (
                int(row["member_id"]),
                uid,
                row["created_at"],
            )
        )
    conn.executemany(
        "INSERT INTO rfid_cards (member_id, rfid_uid, issued_at) VALUES (?, ?, ?)",
        payload,
    )


@dataclass
class MemberRecord:
    member_id: int
    status: str
    monthly_due: float


def member_records(conn: sqlite3.Connection) -> list[MemberRecord]:
    rows = conn.execute(
        "SELECT member_id, COALESCE(status, 'active') AS status, COALESCE(monthly_due, 0) AS monthly_due "
        "FROM members ORDER BY member_id ASC"
    ).fetchall()
    return [
        MemberRecord(
            member_id=int(row["member_id"]),
            status=str(row["status"] or "active").lower(),
            monthly_due=float(row["monthly_due"] or 0),
        )
        for row in rows
    ]


def ensure_contributions(conn: sqlite3.Connection) -> None:
    if table_count(conn, "contributions") > 0:
        return

    now = utc_now()
    this_month = shift_month(now, 0)
    last_month = shift_month(now, -1)
    two_months_ago = shift_month(now, -2)

    members = member_records(conn)
    active_members = [item for item in members if item.status == "active"]
    if not active_members:
        return

    entries: list[tuple[int, float, str, str, str, str, str]] = []
    for idx, member in enumerate(active_members):
        due = member.monthly_due if member.monthly_due > 0 else 1000.0
        if idx < 6:
            entries.append(
                (
                    member.member_id,
                    round(due, 2),
                    "bank_transfer",
                    f"RCPT-{member.member_id:03d}-CURR",
                    month_key(this_month),
                    "current",
                    sql_datetime(this_month.replace(day=min(8 + idx, 24), hour=10, minute=15, second=0, microsecond=0)),
                )
            )
        elif idx < 8:
            entries.append(
                (
                    member.member_id,
                    round(due * 0.5, 2),
                    "cash",
                    f"RCPT-{member.member_id:03d}-PART",
                    month_key(this_month),
                    "arrears",
                    sql_datetime(this_month.replace(day=min(10 + idx, 24), hour=13, minute=30, second=0, microsecond=0)),
                )
            )

        if idx < 8:
            entries.append(
                (
                    member.member_id,
                    round(due, 2),
                    "gcash",
                    f"RCPT-{member.member_id:03d}-LAST",
                    month_key(last_month),
                    "current",
                    sql_datetime(last_month.replace(day=min(12 + idx, 24), hour=11, minute=0, second=0, microsecond=0)),
                )
            )

        if idx < 4:
            entries.append(
                (
                    member.member_id,
                    round(due, 2),
                    "cash",
                    f"RCPT-{member.member_id:03d}-OLD",
                    month_key(two_months_ago),
                    "current",
                    sql_datetime(two_months_ago.replace(day=min(14 + idx, 24), hour=9, minute=45, second=0, microsecond=0)),
                )
            )

    conn.executemany(
        "INSERT INTO contributions "
        "(member_id, amount, payment_method, reference_no, billing_month, allocation_type, contributed_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        entries,
    )


def ensure_transactions(conn: sqlite3.Connection, admin_id: int) -> None:
    if table_count(conn, "transactions") > 0:
        return

    now = utc_now()
    this_month = shift_month(now, 0)
    last_month = shift_month(now, -1)
    two_months_ago = shift_month(now, -2)
    three_months_ago = shift_month(now, -3)

    rows = [
        ("income", "Function hall rental income", 5800.00, admin_id, this_month.replace(day=4, hour=14, minute=0, second=0, microsecond=0)),
        ("expense", "Security staff payroll", 9300.00, admin_id, this_month.replace(day=5, hour=9, minute=0, second=0, microsecond=0)),
        ("expense", "Gate maintenance", 2600.00, admin_id, this_month.replace(day=11, hour=15, minute=20, second=0, microsecond=0)),
        ("income", "Penalty collection", 1200.00, admin_id, this_month.replace(day=13, hour=16, minute=45, second=0, microsecond=0)),
        ("expense", "Streetlight repair", 3100.00, admin_id, last_month.replace(day=19, hour=10, minute=10, second=0, microsecond=0)),
        ("income", "Event sponsorship", 4100.00, admin_id, last_month.replace(day=21, hour=13, minute=25, second=0, microsecond=0)),
        ("expense", "Landscaping contract", 2800.00, admin_id, two_months_ago.replace(day=17, hour=8, minute=40, second=0, microsecond=0)),
        ("income", "Parking sticker fees", 1650.00, admin_id, three_months_ago.replace(day=9, hour=11, minute=30, second=0, microsecond=0)),
    ]
    conn.executemany(
        "INSERT INTO transactions (type, description, amount, recorded_by, recorded_at) "
        "VALUES (?, ?, ?, ?, ?)",
        [(tx_type, description, amount, recorded_by, sql_datetime(recorded_at)) for tx_type, description, amount, recorded_by, recorded_at in rows],
    )


def ensure_access_logs(conn: sqlite3.Connection) -> None:
    if table_count(conn, "access_logs") > 0:
        return

    now = utc_now()
    members = member_records(conn)
    if not members:
        return

    rfid_by_member = {
        int(row["member_id"]): str(row["rfid_uid"])
        for row in conn.execute("SELECT member_id, rfid_uid FROM rfid_cards")
    }

    logs: list[tuple[int | None, str, str, str]] = []
    today = now.replace(hour=0, minute=0, second=0, microsecond=0)
    yesterday = today.replace(day=today.day) - timedelta(days=1)

    for idx, member in enumerate(members[:8]):
        uid = rfid_by_member.get(member.member_id, f"RFID-FALLBACK-{member.member_id:03d}")
        entry_time = today.replace(hour=7 + (idx % 4), minute=10 + idx, second=0)
        exit_time = today.replace(hour=17 + (idx % 3), minute=5 + idx, second=0)
        logs.append((member.member_id, uid, "entry", sql_datetime(entry_time)))
        logs.append((member.member_id, uid, "exit", sql_datetime(exit_time)))

    inactive_member = next((m for m in members if m.status == "inactive"), None)
    if inactive_member:
        uid = rfid_by_member.get(inactive_member.member_id, f"RFID-INACTIVE-{inactive_member.member_id:03d}")
        logs.append((inactive_member.member_id, uid, "entry", sql_datetime(today.replace(hour=23, minute=40, second=0))))

    off_hours_member = members[0]
    off_hours_uid = rfid_by_member.get(off_hours_member.member_id, f"RFID-OFF-{off_hours_member.member_id:03d}")
    logs.append((off_hours_member.member_id, off_hours_uid, "entry", sql_datetime(today.replace(hour=2, minute=15, second=0))))
    logs.append((off_hours_member.member_id, off_hours_uid, "entry", sql_datetime(yesterday.replace(hour=3, minute=5, second=0))))
    logs.append((None, "UNKNOWN-UID-9001", "entry", sql_datetime(yesterday.replace(hour=12, minute=35, second=0))))

    conn.executemany(
        "INSERT INTO access_logs (member_id, rfid_uid, access_type, access_time) VALUES (?, ?, ?, ?)",
        logs,
    )


def ensure_documents_and_approvals(
    conn: sqlite3.Connection, uploader_admin_id: int, approver_admin_id: int
) -> None:
    if table_count(conn, "documents") > 0:
        return

    now = utc_now()
    members = [int(row["member_id"]) for row in conn.execute("SELECT member_id FROM members ORDER BY member_id ASC LIMIT 6")]
    while len(members) < 6:
        members.append(None)

    docs = [
        ("Board Minutes - Jan", None, "meeting", "pending", now.replace(day=min(now.day, 24), hour=9, minute=0, second=0) - timedelta(days=5)),
        ("Gate Pass Request", members[0], "permit", "pending", now.replace(day=min(now.day, 24), hour=10, minute=30, second=0) - timedelta(days=1)),
        ("Financial Statement Q1", None, "financial", "approved", now - timedelta(days=6)),
        ("Renovation Request - Unit A-101", members[1], "legal", "approved", now - timedelta(days=3)),
        ("Noise Complaint Report", members[2], "incident", "rejected", now - timedelta(days=4)),
        ("Parking Policy Memo", None, "announcement", "approved", now - timedelta(days=9)),
    ]

    doc_ids: list[tuple[int, str, datetime]] = []
    for file_name, member_id, file_type, status, uploaded_at in docs:
        cursor = conn.execute(
            "INSERT INTO documents "
            "(member_id, file_name, file_path, file_type, uploaded_by, status, mime_type, file_size, uploaded_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                member_id,
                file_name,
                None,
                file_type,
                uploader_admin_id,
                status,
                "application/pdf",
                204800,
                sql_datetime(uploaded_at.replace(microsecond=0)),
            ),
        )
        doc_ids.append((int(cursor.lastrowid), status, uploaded_at.replace(microsecond=0)))

    approval_rows = []
    for doc_id, status, uploaded_at in doc_ids:
        if status not in {"approved", "rejected"}:
            continue
        approval_rows.append(
            (
                doc_id,
                approver_admin_id,
                status,
                "Seeded review result",
                sql_datetime(uploaded_at + timedelta(hours=4)),
            )
        )
    if approval_rows:
        conn.executemany(
            "INSERT INTO approvals (document_id, approved_by, status, remarks, action_time) "
            "VALUES (?, ?, ?, ?, ?)",
            approval_rows,
        )


def ensure_dashboard_messages(conn: sqlite3.Connection, admin_id: int) -> None:
    if table_count(conn, "dashboard_messages") > 0:
        return

    now = utc_now()
    rows = [
        (
            admin_id,
            "Pending permit approvals",
            "Two permit documents have been waiting for review for more than 24 hours.",
            "/approvals",
            "work_permit",
            0,
            admin_id,
            sql_datetime(now - timedelta(hours=4)),
        ),
        (
            admin_id,
            "Security incident flagged",
            "An off-hours entry attempt was recorded at Gate A.",
            "/security",
            "security_alert",
            0,
            admin_id,
            sql_datetime(now - timedelta(hours=1, minutes=25)),
        ),
    ]
    conn.executemany(
        "INSERT INTO dashboard_messages "
        "(recipient_admin_id, title, body, link_path, message_type, is_read, created_by, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        rows,
    )


def ensure_permit_deliveries(conn: sqlite3.Connection, admin_id: int) -> None:
    if table_count(conn, "permit_deliveries") > 0:
        return

    doc = conn.execute(
        "SELECT document_id FROM documents ORDER BY document_id ASC LIMIT 1"
    ).fetchone()
    if not doc:
        return
    now = utc_now()
    conn.execute(
        "INSERT INTO permit_deliveries "
        "(document_id, channel, recipient_email, recipient_admin_id, status, message, sent_at, created_by, created_at) "
        "VALUES (?, 'dashboard', NULL, ?, 'sent', ?, ?, ?, ?)",
        (
            int(doc["document_id"]),
            admin_id,
            "Seeded permit notification delivered to dashboard.",
            sql_datetime(now - timedelta(hours=2)),
            admin_id,
            sql_datetime(now - timedelta(hours=2)),
        ),
    )


def ensure_settings(conn: sqlite3.Connection) -> None:
    settings = {
        "hoa_name": "Sunset Gardens Community",
        "fiscal_year_start": "January",
        "fiscal_year_end": "December",
        "total_readers": "10",
        "active_readers": "8",
        "email_notifications": "1",
        "security_alerts": "1",
        "document_reminders": "1",
        "auto_backup_enabled": "0",
        "auto_backup_time": "02:00",
        "retention_backups": "14",
        "finance_window_start_day": "1",
        "finance_window_end_day": "10",
        "finance_allow_advance": "0",
        "finance_max_advance_months": "3",
    }
    now_value = sql_datetime(utc_now())
    for key, value in settings.items():
        conn.execute(
            "INSERT INTO app_settings (setting_key, setting_value, updated_at) "
            "VALUES (?, ?, ?) "
            "ON CONFLICT(setting_key) DO UPDATE SET setting_value = excluded.setting_value, updated_at = excluded.updated_at",
            (key, value, now_value),
        )


def print_counts(conn: sqlite3.Connection) -> None:
    tables = [
        "admins",
        "members",
        "rfid_cards",
        "contributions",
        "transactions",
        "access_logs",
        "documents",
        "approvals",
        "dashboard_messages",
        "permit_deliveries",
    ]
    for table in tables:
        print(f"{table}: {table_count(conn, table)}")


def main() -> int:
    load_env_file(PROJECT_ROOT / ".env")

    engine = db_engine(os.getenv("HOA_DB_ENGINE", "sqlite"))
    if engine != "sqlite":
        print("This seeder currently supports HOA_DB_ENGINE=sqlite only.")
        return 1

    db_path = resolve_db_path(os.getenv("HOA_DB_PATH"))
    if not db_path.exists():
        print(f"Database file not found: {db_path}")
        return 1

    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")

    try:
        superadmin_id = ensure_admin(
            conn,
            full_name="Primary Super Admin",
            username="superadmin_main",
            role="superadmin",
            password="SuperSecure123!",
        )
        ensure_admin(
            conn,
            full_name="Operations Staff",
            username="staff_ops",
            role="staff",
            password="StaffPass123!",
        )
        approver_id = ensure_admin(
            conn,
            full_name="Approval Officer",
            username="approver_ops",
            role="approver",
            password="ApproverPass123!",
        )

        ensure_members(conn)
        ensure_rfid_cards(conn)
        ensure_contributions(conn)
        ensure_transactions(conn, superadmin_id)
        ensure_access_logs(conn)
        ensure_documents_and_approvals(conn, superadmin_id, approver_id)
        ensure_dashboard_messages(conn, superadmin_id)
        ensure_permit_deliveries(conn, superadmin_id)
        ensure_settings(conn)
        conn.commit()

        print(f"Seed complete for DB: {db_path}")
        print("Login accounts:")
        print("  superadmin_main / SuperSecure123!")
        print("  staff_ops / StaffPass123!")
        print("  approver_ops / ApproverPass123!")
        print("Table counts:")
        print_counts(conn)
        return 0
    except Exception as exc:
        conn.rollback()
        print(f"Seed failed: {exc}")
        return 1
    finally:
        conn.close()


if __name__ == "__main__":
    raise SystemExit(main())
