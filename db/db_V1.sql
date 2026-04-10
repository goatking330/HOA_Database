PRAGMA foreign_keys = ON;

CREATE TABLE admins (
    admin_id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL,
    username TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    role TEXT DEFAULT 'staff' CHECK(role IN ('superadmin','staff','approver')),
    is_active INTEGER NOT NULL DEFAULT 1,
    token_version INTEGER NOT NULL DEFAULT 0,
    token_invalid_before TEXT,
    created_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE members (
    member_id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL,
    house_number TEXT,
    street_address TEXT,
    block_number TEXT,
    lot_number TEXT,
    unit_type TEXT CHECK(unit_type IN ('inner_unit','inner_end_unit','corner_unit')),
    registered_parking_slot TEXT,
    contact_number TEXT,
    email TEXT,
    joined_date TEXT,
    member_category TEXT NOT NULL DEFAULT 'old' CHECK(member_category IN ('new','old')),
    status TEXT DEFAULT 'active' CHECK(status IN ('active','inactive')),
    total_balance REAL DEFAULT 0,
    monthly_due REAL NOT NULL DEFAULT 0,
    created_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE rfid_cards (
    card_id INTEGER PRIMARY KEY AUTOINCREMENT,
    member_id INTEGER,
    rfid_uid TEXT UNIQUE NOT NULL,
    issued_at TEXT DEFAULT (datetime('now')),
    FOREIGN KEY (member_id) REFERENCES members(member_id) ON DELETE CASCADE
);

CREATE TABLE admin_rfid_cards (
    card_id INTEGER PRIMARY KEY AUTOINCREMENT,
    admin_id INTEGER NOT NULL,
    rfid_uid TEXT UNIQUE NOT NULL,
    pin_hash TEXT,
    is_active INTEGER NOT NULL DEFAULT 1,
    issued_at TEXT DEFAULT (datetime('now')),
    FOREIGN KEY (admin_id) REFERENCES admins(admin_id) ON DELETE CASCADE
);

CREATE TABLE rfid_enrollment_sessions (
    enrollment_id INTEGER PRIMARY KEY AUTOINCREMENT,
    requested_by INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','completed','assigned','cancelled','expired')),
    requested_at TEXT DEFAULT (datetime('now')),
    expires_at TEXT,
    scanned_rfid_uid TEXT,
    scan_source TEXT,
    scan_reader_id TEXT,
    scanned_at TEXT,
    assigned_target_type TEXT,
    assigned_target_id INTEGER,
    assigned_at TEXT,
    FOREIGN KEY (requested_by) REFERENCES admins(admin_id) ON DELETE CASCADE
);

CREATE TABLE meeting_sessions (
    session_id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'active' CHECK(status IN ('active','closed')),
    started_at TEXT DEFAULT (datetime('now')),
    ended_at TEXT,
    created_by INTEGER,
    created_at TEXT DEFAULT (datetime('now')),
    FOREIGN KEY (created_by) REFERENCES admins(admin_id)
);

CREATE TABLE meeting_attendance (
    attendance_id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id INTEGER NOT NULL,
    member_id INTEGER,
    rfid_uid TEXT NOT NULL,
    reader_id TEXT,
    source TEXT DEFAULT 'rfid',
    scanned_at TEXT DEFAULT (datetime('now')),
    UNIQUE(session_id, rfid_uid),
    FOREIGN KEY (session_id) REFERENCES meeting_sessions(session_id) ON DELETE CASCADE,
    FOREIGN KEY (member_id) REFERENCES members(member_id)
);

CREATE TABLE access_logs (
    log_id INTEGER PRIMARY KEY AUTOINCREMENT,
    member_id INTEGER,
    rfid_uid TEXT,
    access_type TEXT DEFAULT 'entry' CHECK(access_type IN ('entry','exit')),
    access_time TEXT DEFAULT (datetime('now')),
    FOREIGN KEY (member_id) REFERENCES members(member_id)
);

CREATE TABLE contributions (
    contribution_id INTEGER PRIMARY KEY AUTOINCREMENT,
    member_id INTEGER,
    amount REAL NOT NULL,
    payment_method TEXT,
    reference_no TEXT,
    billing_month TEXT,
    allocation_type TEXT NOT NULL DEFAULT 'current' CHECK(allocation_type IN ('current','advance','arrears','plan','rental')),
    coverage_mode TEXT NOT NULL DEFAULT 'monthly' CHECK(coverage_mode IN ('monthly','quarterly','semi_annual','yearly','up_to_date')),
    coverage_months INTEGER NOT NULL DEFAULT 1,
    contributed_at TEXT DEFAULT (datetime('now')),
    FOREIGN KEY (member_id) REFERENCES members(member_id)
);

CREATE TABLE transactions (
    transaction_id INTEGER PRIMARY KEY AUTOINCREMENT,
    type TEXT NOT NULL CHECK(type IN ('income','expense')),
    description TEXT,
    amount REAL,
    recorded_by INTEGER,
    transaction_group TEXT NOT NULL DEFAULT 'general',
    member_id INTEGER,
    related_document_id INTEGER,
    related_document_type TEXT,
    recorded_at TEXT DEFAULT (datetime('now')),
    FOREIGN KEY (recorded_by) REFERENCES admins(admin_id),
    FOREIGN KEY (member_id) REFERENCES members(member_id)
);

CREATE TABLE documents (
    document_id INTEGER PRIMARY KEY AUTOINCREMENT,
    member_id INTEGER NULL,
    file_name TEXT,
    file_path TEXT,
    file_type TEXT,
    uploaded_by INTEGER,
    status TEXT DEFAULT 'pending' CHECK(status IN ('pending','approved','rejected')),
    mime_type TEXT,
    file_size INTEGER,
    uploaded_at TEXT DEFAULT (datetime('now')),
    FOREIGN KEY (member_id) REFERENCES members(member_id),
    FOREIGN KEY (uploaded_by) REFERENCES admins(admin_id)
);

CREATE TABLE document_form_data (
    document_id INTEGER PRIMARY KEY,
    template_key TEXT NOT NULL,
    field_values TEXT,
    package_reference_no TEXT,
    signature_name TEXT,
    signature_role TEXT,
    created_at TEXT DEFAULT (datetime('now')),
    FOREIGN KEY (document_id) REFERENCES documents(document_id) ON DELETE CASCADE
);

CREATE TABLE approvals (
    approval_id INTEGER PRIMARY KEY AUTOINCREMENT,
    document_id INTEGER,
    approved_by INTEGER,
    status TEXT CHECK(status IN ('approved','rejected')),
    remarks TEXT,
    action_time TEXT DEFAULT (datetime('now')),
    FOREIGN KEY (document_id) REFERENCES documents(document_id),
    FOREIGN KEY (approved_by) REFERENCES admins(admin_id)
);

CREATE TABLE work_permit_processing (
    processing_id INTEGER PRIMARY KEY AUTOINCREMENT,
    document_id INTEGER NOT NULL UNIQUE,
    member_id INTEGER NOT NULL,
    contractor_checked INTEGER NOT NULL DEFAULT 0,
    workers_checked INTEGER NOT NULL DEFAULT 0,
    layout_checked INTEGER NOT NULL DEFAULT 0,
    other_requirements_checked INTEGER NOT NULL DEFAULT 0,
    contractor_ids_checked INTEGER NOT NULL DEFAULT 0,
    worker_ids_checked INTEGER NOT NULL DEFAULT 0,
    worker_signatures_checked INTEGER NOT NULL DEFAULT 0,
    cash_bond_amount REAL NOT NULL DEFAULT 0,
    admin_fee_amount REAL NOT NULL DEFAULT 0,
    cash_bond_transaction_id INTEGER,
    admin_fee_transaction_id INTEGER,
    remarks TEXT,
    processed_by INTEGER,
    created_at TEXT DEFAULT (datetime('now')),
    updated_at TEXT DEFAULT (datetime('now')),
    FOREIGN KEY (document_id) REFERENCES documents(document_id) ON DELETE CASCADE,
    FOREIGN KEY (member_id) REFERENCES members(member_id),
    FOREIGN KEY (cash_bond_transaction_id) REFERENCES transactions(transaction_id),
    FOREIGN KEY (admin_fee_transaction_id) REFERENCES transactions(transaction_id),
    FOREIGN KEY (processed_by) REFERENCES admins(admin_id)
);

CREATE TABLE cash_turnovers (
    turnover_id INTEGER PRIMARY KEY AUTOINCREMENT,
    turnover_no TEXT,
    date_from TEXT NOT NULL,
    date_to TEXT NOT NULL,
    cash_in_rows TEXT,
    cash_out_rows TEXT,
    cash_in_total REAL NOT NULL DEFAULT 0,
    cash_out_total REAL NOT NULL DEFAULT 0,
    net_total REAL NOT NULL DEFAULT 0,
    remarks TEXT,
    created_by INTEGER,
    created_at TEXT DEFAULT (datetime('now')),
    FOREIGN KEY (created_by) REFERENCES admins(admin_id)
);

CREATE TABLE audit_trail (
    audit_id INTEGER PRIMARY KEY AUTOINCREMENT,
    admin_id INTEGER,
    action_type TEXT,
    table_name TEXT,
    record_id INTEGER,
    old_value TEXT,
    new_value TEXT,
    action_time TEXT DEFAULT (datetime('now')),
    FOREIGN KEY (admin_id) REFERENCES admins(admin_id)
);

CREATE TABLE app_settings (
    setting_key TEXT PRIMARY KEY,
    setting_value TEXT,
    updated_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE monthly_due_schedule (
    schedule_id INTEGER PRIMARY KEY AUTOINCREMENT,
    effective_date TEXT NOT NULL,
    monthly_due REAL NOT NULL DEFAULT 0,
    endorsed_by TEXT,
    approved_by TEXT,
    notes TEXT,
    created_by INTEGER,
    created_at TEXT DEFAULT (datetime('now')),
    FOREIGN KEY (created_by) REFERENCES admins(admin_id)
);

CREATE TABLE auth_login_attempts (
    identifier TEXT PRIMARY KEY,
    failed_count INTEGER NOT NULL DEFAULT 0,
    locked_until TEXT,
    last_failed_at TEXT,
    updated_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE revoked_tokens (
    jti TEXT PRIMARY KEY,
    token_type TEXT NOT NULL,
    revoked_at TEXT DEFAULT (datetime('now')),
    expires_at TEXT,
    admin_id INTEGER
);

CREATE TABLE schema_migrations (
    version INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    applied_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE payments (
    payment_id INTEGER PRIMARY KEY AUTOINCREMENT,
    member_id TEXT,
    name TEXT,
    house_no TEXT,
    contact TEXT,
    monthly_due REAL,
    month TEXT,
    amount_paid REAL,
    payment_date TEXT,
    method TEXT,
    receipt_no TEXT
);

CREATE TABLE payment_plans (
    plan_id INTEGER PRIMARY KEY AUTOINCREMENT,
    member_id INTEGER NOT NULL,
    title TEXT,
    total_amount REAL NOT NULL,
    installment_amount REAL NOT NULL,
    installments_count INTEGER NOT NULL,
    start_month TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'active' CHECK(status IN ('active','completed','cancelled','defaulted')),
    created_by INTEGER,
    created_at TEXT DEFAULT (datetime('now')),
    FOREIGN KEY (member_id) REFERENCES members(member_id),
    FOREIGN KEY (created_by) REFERENCES admins(admin_id)
);

CREATE TABLE payment_plan_installments (
    installment_id INTEGER PRIMARY KEY AUTOINCREMENT,
    plan_id INTEGER NOT NULL,
    due_month TEXT NOT NULL,
    amount_due REAL NOT NULL,
    amount_paid REAL NOT NULL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','paid','late')),
    paid_at TEXT,
    contribution_id INTEGER,
    created_at TEXT DEFAULT (datetime('now')),
    UNIQUE(plan_id, due_month),
    FOREIGN KEY (plan_id) REFERENCES payment_plans(plan_id) ON DELETE CASCADE
);

CREATE TABLE rentable_items (
    item_id INTEGER PRIMARY KEY AUTOINCREMENT,
    item_name TEXT NOT NULL UNIQUE,
    category TEXT,
    unit_price REAL NOT NULL DEFAULT 0,
    is_active INTEGER NOT NULL DEFAULT 1,
    created_by INTEGER,
    created_at TEXT DEFAULT (datetime('now')),
    FOREIGN KEY (created_by) REFERENCES admins(admin_id)
);

CREATE TABLE rental_orders (
    order_id INTEGER PRIMARY KEY AUTOINCREMENT,
    member_id INTEGER,
    item_id INTEGER NOT NULL,
    quantity INTEGER NOT NULL DEFAULT 1,
    unit_price REAL NOT NULL DEFAULT 0,
    total_amount REAL NOT NULL DEFAULT 0,
    paid_amount REAL NOT NULL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','active','paid','cancelled')),
    rental_start TEXT,
    rental_end TEXT,
    rental_term TEXT,
    notes TEXT,
    created_by INTEGER,
    created_at TEXT DEFAULT (datetime('now')),
    FOREIGN KEY (member_id) REFERENCES members(member_id),
    FOREIGN KEY (item_id) REFERENCES rentable_items(item_id),
    FOREIGN KEY (created_by) REFERENCES admins(admin_id)
);

CREATE TABLE rental_payments (
    rental_payment_id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id INTEGER NOT NULL,
    amount REAL NOT NULL,
    payment_method TEXT,
    reference_no TEXT,
    transaction_id INTEGER,
    recorded_by INTEGER,
    paid_at TEXT DEFAULT (datetime('now')),
    FOREIGN KEY (order_id) REFERENCES rental_orders(order_id) ON DELETE CASCADE,
    FOREIGN KEY (transaction_id) REFERENCES transactions(transaction_id),
    FOREIGN KEY (recorded_by) REFERENCES admins(admin_id)
);

CREATE TABLE dashboard_messages (
    message_id INTEGER PRIMARY KEY AUTOINCREMENT,
    recipient_admin_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    body TEXT,
    link_path TEXT,
    message_type TEXT NOT NULL DEFAULT 'general',
    is_read INTEGER NOT NULL DEFAULT 0,
    read_at TEXT,
    created_by INTEGER,
    created_at TEXT DEFAULT (datetime('now')),
    FOREIGN KEY (recipient_admin_id) REFERENCES admins(admin_id),
    FOREIGN KEY (created_by) REFERENCES admins(admin_id)
);

CREATE TABLE permit_deliveries (
    delivery_id INTEGER PRIMARY KEY AUTOINCREMENT,
    document_id INTEGER NOT NULL,
    channel TEXT NOT NULL CHECK(channel IN ('email','dashboard')),
    recipient_email TEXT,
    recipient_admin_id INTEGER,
    status TEXT NOT NULL DEFAULT 'queued' CHECK(status IN ('queued','sent','failed')),
    message TEXT,
    error_message TEXT,
    sent_at TEXT,
    created_by INTEGER,
    created_at TEXT DEFAULT (datetime('now')),
    FOREIGN KEY (document_id) REFERENCES documents(document_id),
    FOREIGN KEY (recipient_admin_id) REFERENCES admins(admin_id),
    FOREIGN KEY (created_by) REFERENCES admins(admin_id)
);



CREATE INDEX idx_member_name ON members(full_name);
CREATE INDEX idx_rfid_uid ON rfid_cards(rfid_uid);
CREATE INDEX idx_admin_rfid_uid ON admin_rfid_cards(rfid_uid);
CREATE INDEX idx_rfid_enrollment_status_requested ON rfid_enrollment_sessions(status, requested_at);
CREATE INDEX idx_access_time ON access_logs(access_time);
CREATE INDEX idx_doc_status ON documents(status);
CREATE INDEX idx_meeting_sessions_status ON meeting_sessions(status);
CREATE INDEX idx_meeting_attendance_session_scanned ON meeting_attendance(session_id, scanned_at);
CREATE INDEX idx_access_logs_member_time ON access_logs(member_id, access_time);
CREATE INDEX idx_contributions_member_time ON contributions(member_id, contributed_at);
CREATE INDEX idx_contributions_member_billing_month ON contributions(member_id, billing_month);
CREATE INDEX idx_transactions_time ON transactions(recorded_at);
CREATE INDEX idx_documents_status_uploaded ON documents(status, uploaded_at);
CREATE INDEX idx_approvals_action_time ON approvals(action_time);
CREATE INDEX idx_audit_action_time ON audit_trail(action_time);
CREATE INDEX idx_payment_plans_member_status ON payment_plans(member_id, status);
CREATE INDEX idx_plan_installments_plan_status ON payment_plan_installments(plan_id, status);
CREATE INDEX idx_rentable_items_active ON rentable_items(is_active);
CREATE INDEX idx_rental_orders_status_created ON rental_orders(status, created_at);
CREATE INDEX idx_rental_payments_order_paid ON rental_payments(order_id, paid_at);
CREATE INDEX idx_cash_turnovers_date_range ON cash_turnovers(date_from, date_to);
CREATE INDEX idx_dashboard_messages_recipient_read ON dashboard_messages(recipient_admin_id, is_read);
CREATE INDEX idx_permit_deliveries_document_created ON permit_deliveries(document_id, created_at);
