-- HOA MySQL schema equivalent of DB_V1.db / db_V1.sql
-- Target: MySQL 8+

SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 0;

CREATE DATABASE IF NOT EXISTS hoa_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;
USE hoa_db;

DROP TABLE IF EXISTS approvals;
DROP TABLE IF EXISTS work_permit_processing;
DROP TABLE IF EXISTS meeting_attendance;
DROP TABLE IF EXISTS meeting_sessions;
DROP TABLE IF EXISTS rfid_enrollment_sessions;
DROP TABLE IF EXISTS access_logs;
DROP TABLE IF EXISTS admin_rfid_cards;
DROP TABLE IF EXISTS permit_deliveries;
DROP TABLE IF EXISTS dashboard_messages;
DROP TABLE IF EXISTS rental_payments;
DROP TABLE IF EXISTS rental_orders;
DROP TABLE IF EXISTS rentable_items;
DROP TABLE IF EXISTS payment_plan_installments;
DROP TABLE IF EXISTS payment_plans;
DROP TABLE IF EXISTS rfid_cards;
DROP TABLE IF EXISTS transactions;
DROP TABLE IF EXISTS contributions;
DROP TABLE IF EXISTS document_form_data;
DROP TABLE IF EXISTS documents;
DROP TABLE IF EXISTS audit_trail;
DROP TABLE IF EXISTS revoked_tokens;
DROP TABLE IF EXISTS auth_login_attempts;
DROP TABLE IF EXISTS monthly_due_schedule;
DROP TABLE IF EXISTS app_settings;
DROP TABLE IF EXISTS schema_migrations;
DROP TABLE IF EXISTS payments;
DROP TABLE IF EXISTS members;
DROP TABLE IF EXISTS admins;

CREATE TABLE admins (
    admin_id INT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(255) NOT NULL,
    username VARCHAR(120) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role ENUM('superadmin', 'staff', 'approver') NOT NULL DEFAULT 'staff',
    is_active TINYINT(1) NOT NULL DEFAULT 1,
    token_version INT NOT NULL DEFAULT 0,
    token_invalid_before DATETIME NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE members (
    member_id INT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(255) NOT NULL,
    house_number VARCHAR(80),
    street_address VARCHAR(255),
    block_number VARCHAR(40),
    lot_number VARCHAR(40),
    unit_type VARCHAR(40),
    registered_parking_slot VARCHAR(120),
    contact_number VARCHAR(80),
    email VARCHAR(255),
    joined_date DATE NULL,
    member_category ENUM('new', 'old') NOT NULL DEFAULT 'old',
    status ENUM('active', 'inactive') NOT NULL DEFAULT 'active',
    total_balance DECIMAL(14,2) NOT NULL DEFAULT 0.00,
    monthly_due DECIMAL(14,2) NOT NULL DEFAULT 0.00,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE rfid_cards (
    card_id INT AUTO_INCREMENT PRIMARY KEY,
    member_id INT,
    rfid_uid VARCHAR(120) NOT NULL UNIQUE,
    issued_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_rfid_cards_member
        FOREIGN KEY (member_id) REFERENCES members(member_id)
        ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE admin_rfid_cards (
    card_id INT AUTO_INCREMENT PRIMARY KEY,
    admin_id INT NOT NULL,
    rfid_uid VARCHAR(120) NOT NULL UNIQUE,
    pin_hash VARCHAR(255),
    is_active TINYINT(1) NOT NULL DEFAULT 1,
    issued_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_admin_rfid_cards_admin
        FOREIGN KEY (admin_id) REFERENCES admins(admin_id)
        ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE rfid_enrollment_sessions (
    enrollment_id INT AUTO_INCREMENT PRIMARY KEY,
    requested_by INT NOT NULL,
    status VARCHAR(40) NOT NULL DEFAULT 'pending',
    requested_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    expires_at DATETIME NULL,
    scanned_rfid_uid VARCHAR(120) NULL,
    scan_source VARCHAR(40) NULL,
    scan_reader_id VARCHAR(120) NULL,
    scanned_at DATETIME NULL,
    assigned_target_type VARCHAR(40) NULL,
    assigned_target_id INT NULL,
    assigned_at DATETIME NULL,
    CONSTRAINT fk_rfid_enrollment_sessions_admin
        FOREIGN KEY (requested_by) REFERENCES admins(admin_id)
        ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE meeting_sessions (
    session_id INT AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(255) NOT NULL,
    status ENUM('active', 'closed') NOT NULL DEFAULT 'active',
    started_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    ended_at DATETIME NULL,
    created_by INT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_meeting_sessions_admin
        FOREIGN KEY (created_by) REFERENCES admins(admin_id)
) ENGINE=InnoDB;

CREATE TABLE meeting_attendance (
    attendance_id INT AUTO_INCREMENT PRIMARY KEY,
    session_id INT NOT NULL,
    member_id INT NULL,
    rfid_uid VARCHAR(120) NOT NULL,
    reader_id VARCHAR(120),
    source VARCHAR(40) DEFAULT 'rfid',
    scanned_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_meeting_attendance_session_uid (session_id, rfid_uid),
    CONSTRAINT fk_meeting_attendance_session
        FOREIGN KEY (session_id) REFERENCES meeting_sessions(session_id)
        ON DELETE CASCADE,
    CONSTRAINT fk_meeting_attendance_member
        FOREIGN KEY (member_id) REFERENCES members(member_id)
) ENGINE=InnoDB;

CREATE TABLE access_logs (
    log_id INT AUTO_INCREMENT PRIMARY KEY,
    member_id INT,
    rfid_uid VARCHAR(120),
    access_type ENUM('entry', 'exit') NOT NULL DEFAULT 'entry',
    access_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_access_logs_member
        FOREIGN KEY (member_id) REFERENCES members(member_id)
) ENGINE=InnoDB;

CREATE TABLE contributions (
    contribution_id INT AUTO_INCREMENT PRIMARY KEY,
    member_id INT,
    amount DECIMAL(14,2) NOT NULL,
    payment_method VARCHAR(80),
    reference_no VARCHAR(120),
    billing_month VARCHAR(7),
    allocation_type ENUM('current', 'advance', 'arrears', 'plan', 'rental') NOT NULL DEFAULT 'current',
    coverage_mode ENUM('monthly', 'quarterly', 'semi_annual', 'yearly', 'up_to_date') NOT NULL DEFAULT 'monthly',
    coverage_months INT NOT NULL DEFAULT 1,
    contributed_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_contributions_member
        FOREIGN KEY (member_id) REFERENCES members(member_id)
) ENGINE=InnoDB;

CREATE TABLE transactions (
    transaction_id INT AUTO_INCREMENT PRIMARY KEY,
    type ENUM('income', 'expense') NOT NULL,
    description TEXT,
    amount DECIMAL(14,2),
    recorded_by INT,
    transaction_group VARCHAR(80) NOT NULL DEFAULT 'general',
    member_id INT NULL,
    related_document_id INT NULL,
    related_document_type VARCHAR(120) NULL,
    recorded_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_transactions_admin
        FOREIGN KEY (recorded_by) REFERENCES admins(admin_id),
    CONSTRAINT fk_transactions_member
        FOREIGN KEY (member_id) REFERENCES members(member_id)
) ENGINE=InnoDB;

CREATE TABLE documents (
    document_id INT AUTO_INCREMENT PRIMARY KEY,
    member_id INT NULL,
    file_name VARCHAR(255),
    file_path TEXT,
    file_type VARCHAR(120),
    uploaded_by INT,
    status ENUM('pending', 'approved', 'rejected') NOT NULL DEFAULT 'pending',
    mime_type VARCHAR(255),
    file_size BIGINT,
    uploaded_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_documents_member
        FOREIGN KEY (member_id) REFERENCES members(member_id),
    CONSTRAINT fk_documents_admin
        FOREIGN KEY (uploaded_by) REFERENCES admins(admin_id)
) ENGINE=InnoDB;

CREATE TABLE document_form_data (
    document_id INT PRIMARY KEY,
    template_key VARCHAR(120) NOT NULL,
    field_values LONGTEXT,
    package_reference_no VARCHAR(32),
    signature_name VARCHAR(255),
    signature_role VARCHAR(255),
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_document_form_data_document
        FOREIGN KEY (document_id) REFERENCES documents(document_id)
        ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE approvals (
    approval_id INT AUTO_INCREMENT PRIMARY KEY,
    document_id INT,
    approved_by INT,
    status ENUM('approved', 'rejected'),
    remarks TEXT,
    action_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_approvals_document
        FOREIGN KEY (document_id) REFERENCES documents(document_id),
    CONSTRAINT fk_approvals_admin
        FOREIGN KEY (approved_by) REFERENCES admins(admin_id)
) ENGINE=InnoDB;

CREATE TABLE work_permit_processing (
    processing_id INT AUTO_INCREMENT PRIMARY KEY,
    document_id INT NOT NULL UNIQUE,
    member_id INT NOT NULL,
    contractor_checked TINYINT(1) NOT NULL DEFAULT 0,
    workers_checked TINYINT(1) NOT NULL DEFAULT 0,
    layout_checked TINYINT(1) NOT NULL DEFAULT 0,
    other_requirements_checked TINYINT(1) NOT NULL DEFAULT 0,
    contractor_ids_checked TINYINT(1) NOT NULL DEFAULT 0,
    worker_ids_checked TINYINT(1) NOT NULL DEFAULT 0,
    worker_signatures_checked TINYINT(1) NOT NULL DEFAULT 0,
    cash_bond_amount DECIMAL(14,2) NOT NULL DEFAULT 0.00,
    admin_fee_amount DECIMAL(14,2) NOT NULL DEFAULT 0.00,
    cash_bond_transaction_id INT NULL,
    admin_fee_transaction_id INT NULL,
    remarks TEXT,
    processed_by INT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_work_permit_processing_document
        FOREIGN KEY (document_id) REFERENCES documents(document_id)
        ON DELETE CASCADE,
    CONSTRAINT fk_work_permit_processing_member
        FOREIGN KEY (member_id) REFERENCES members(member_id),
    CONSTRAINT fk_work_permit_processing_cash_tx
        FOREIGN KEY (cash_bond_transaction_id) REFERENCES transactions(transaction_id),
    CONSTRAINT fk_work_permit_processing_admin_tx
        FOREIGN KEY (admin_fee_transaction_id) REFERENCES transactions(transaction_id),
    CONSTRAINT fk_work_permit_processing_admin
        FOREIGN KEY (processed_by) REFERENCES admins(admin_id)
) ENGINE=InnoDB;

CREATE TABLE cash_turnovers (
    turnover_id INT AUTO_INCREMENT PRIMARY KEY,
    turnover_no VARCHAR(80),
    date_from DATE NOT NULL,
    date_to DATE NOT NULL,
    cash_in_rows LONGTEXT,
    cash_out_rows LONGTEXT,
    cash_in_total DECIMAL(14,2) NOT NULL DEFAULT 0.00,
    cash_out_total DECIMAL(14,2) NOT NULL DEFAULT 0.00,
    net_total DECIMAL(14,2) NOT NULL DEFAULT 0.00,
    remarks TEXT,
    created_by INT,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_cash_turnovers_admin
        FOREIGN KEY (created_by) REFERENCES admins(admin_id)
) ENGINE=InnoDB;

CREATE TABLE audit_trail (
    audit_id INT AUTO_INCREMENT PRIMARY KEY,
    admin_id INT,
    action_type VARCHAR(80),
    table_name VARCHAR(120),
    record_id INT,
    old_value LONGTEXT,
    new_value LONGTEXT,
    action_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_audit_admin
        FOREIGN KEY (admin_id) REFERENCES admins(admin_id)
) ENGINE=InnoDB;

CREATE TABLE monthly_due_schedule (
    schedule_id INT AUTO_INCREMENT PRIMARY KEY,
    effective_date DATE NOT NULL,
    monthly_due DECIMAL(14,2) NOT NULL DEFAULT 0.00,
    endorsed_by VARCHAR(255),
    approved_by VARCHAR(255),
    notes TEXT,
    created_by INT,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_monthly_due_schedule_admin
        FOREIGN KEY (created_by) REFERENCES admins(admin_id)
) ENGINE=InnoDB;

CREATE TABLE payments (
    payment_id INT AUTO_INCREMENT PRIMARY KEY,
    member_id VARCHAR(80),
    name VARCHAR(255),
    house_no VARCHAR(80),
    contact VARCHAR(80),
    monthly_due DECIMAL(14,2),
    month VARCHAR(20),
    amount_paid DECIMAL(14,2),
    payment_date DATETIME,
    method VARCHAR(80),
    receipt_no VARCHAR(120)
) ENGINE=InnoDB;

CREATE TABLE payment_plans (
    plan_id INT AUTO_INCREMENT PRIMARY KEY,
    member_id INT NOT NULL,
    title VARCHAR(255),
    total_amount DECIMAL(14,2) NOT NULL,
    installment_amount DECIMAL(14,2) NOT NULL,
    installments_count INT NOT NULL,
    start_month VARCHAR(7) NOT NULL,
    status ENUM('active', 'completed', 'cancelled', 'defaulted') NOT NULL DEFAULT 'active',
    created_by INT,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_payment_plans_member
        FOREIGN KEY (member_id) REFERENCES members(member_id),
    CONSTRAINT fk_payment_plans_admin
        FOREIGN KEY (created_by) REFERENCES admins(admin_id)
) ENGINE=InnoDB;

CREATE TABLE payment_plan_installments (
    installment_id INT AUTO_INCREMENT PRIMARY KEY,
    plan_id INT NOT NULL,
    due_month VARCHAR(7) NOT NULL,
    amount_due DECIMAL(14,2) NOT NULL,
    amount_paid DECIMAL(14,2) NOT NULL DEFAULT 0.00,
    status ENUM('pending', 'paid', 'late') NOT NULL DEFAULT 'pending',
    paid_at DATETIME NULL,
    contribution_id INT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_plan_installment_month (plan_id, due_month),
    CONSTRAINT fk_plan_installments_plan
        FOREIGN KEY (plan_id) REFERENCES payment_plans(plan_id)
        ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE rentable_items (
    item_id INT AUTO_INCREMENT PRIMARY KEY,
    item_name VARCHAR(255) NOT NULL UNIQUE,
    category VARCHAR(120),
    unit_price DECIMAL(14,2) NOT NULL DEFAULT 0.00,
    is_active TINYINT(1) NOT NULL DEFAULT 1,
    created_by INT,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_rentable_items_admin
        FOREIGN KEY (created_by) REFERENCES admins(admin_id)
) ENGINE=InnoDB;

CREATE TABLE rental_orders (
    order_id INT AUTO_INCREMENT PRIMARY KEY,
    member_id INT NULL,
    item_id INT NOT NULL,
    quantity INT NOT NULL DEFAULT 1,
    unit_price DECIMAL(14,2) NOT NULL DEFAULT 0.00,
    total_amount DECIMAL(14,2) NOT NULL DEFAULT 0.00,
    paid_amount DECIMAL(14,2) NOT NULL DEFAULT 0.00,
    status ENUM('pending', 'active', 'paid', 'cancelled') NOT NULL DEFAULT 'pending',
    rental_start DATETIME NULL,
    rental_end DATETIME NULL,
    rental_term VARCHAR(40) NULL,
    notes TEXT,
    created_by INT,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_rental_orders_member
        FOREIGN KEY (member_id) REFERENCES members(member_id),
    CONSTRAINT fk_rental_orders_item
        FOREIGN KEY (item_id) REFERENCES rentable_items(item_id),
    CONSTRAINT fk_rental_orders_admin
        FOREIGN KEY (created_by) REFERENCES admins(admin_id)
) ENGINE=InnoDB;

CREATE TABLE rental_payments (
    rental_payment_id INT AUTO_INCREMENT PRIMARY KEY,
    order_id INT NOT NULL,
    amount DECIMAL(14,2) NOT NULL,
    payment_method VARCHAR(80),
    reference_no VARCHAR(120),
    transaction_id INT,
    recorded_by INT,
    paid_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_rental_payments_order
        FOREIGN KEY (order_id) REFERENCES rental_orders(order_id)
        ON DELETE CASCADE,
    CONSTRAINT fk_rental_payments_tx
        FOREIGN KEY (transaction_id) REFERENCES transactions(transaction_id),
    CONSTRAINT fk_rental_payments_admin
        FOREIGN KEY (recorded_by) REFERENCES admins(admin_id)
) ENGINE=InnoDB;

CREATE TABLE dashboard_messages (
    message_id INT AUTO_INCREMENT PRIMARY KEY,
    recipient_admin_id INT NOT NULL,
    title VARCHAR(255) NOT NULL,
    body TEXT,
    link_path VARCHAR(255),
    message_type VARCHAR(80) NOT NULL DEFAULT 'general',
    is_read TINYINT(1) NOT NULL DEFAULT 0,
    read_at DATETIME NULL,
    created_by INT,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_dashboard_messages_recipient
        FOREIGN KEY (recipient_admin_id) REFERENCES admins(admin_id),
    CONSTRAINT fk_dashboard_messages_admin
        FOREIGN KEY (created_by) REFERENCES admins(admin_id)
) ENGINE=InnoDB;

CREATE TABLE permit_deliveries (
    delivery_id INT AUTO_INCREMENT PRIMARY KEY,
    document_id INT NOT NULL,
    channel ENUM('email', 'dashboard') NOT NULL,
    recipient_email VARCHAR(255),
    recipient_admin_id INT,
    status ENUM('queued', 'sent', 'failed') NOT NULL DEFAULT 'queued',
    message TEXT,
    error_message TEXT,
    sent_at DATETIME NULL,
    created_by INT,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_permit_deliveries_document
        FOREIGN KEY (document_id) REFERENCES documents(document_id),
    CONSTRAINT fk_permit_deliveries_recipient
        FOREIGN KEY (recipient_admin_id) REFERENCES admins(admin_id),
    CONSTRAINT fk_permit_deliveries_admin
        FOREIGN KEY (created_by) REFERENCES admins(admin_id)
) ENGINE=InnoDB;

CREATE TABLE app_settings (
    setting_key VARCHAR(120) PRIMARY KEY,
    setting_value TEXT,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE auth_login_attempts (
    identifier VARCHAR(255) PRIMARY KEY,
    failed_count INT NOT NULL DEFAULT 0,
    locked_until DATETIME,
    last_failed_at DATETIME,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE revoked_tokens (
    jti VARCHAR(255) PRIMARY KEY,
    token_type VARCHAR(40) NOT NULL,
    revoked_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    expires_at DATETIME,
    admin_id INT
) ENGINE=InnoDB;

CREATE TABLE schema_migrations (
    version INT PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    applied_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE INDEX idx_member_name ON members(full_name);
CREATE INDEX idx_rfid_uid ON rfid_cards(rfid_uid);
CREATE INDEX idx_admin_rfid_uid ON admin_rfid_cards(rfid_uid);
CREATE INDEX idx_rfid_enrollment_status_requested ON rfid_enrollment_sessions(status, requested_at);
CREATE INDEX idx_access_time ON access_logs(access_time);
CREATE INDEX idx_doc_status ON documents(status);

CREATE INDEX idx_access_logs_member_time ON access_logs(member_id, access_time);
CREATE INDEX idx_contributions_member_time ON contributions(member_id, contributed_at);
CREATE INDEX idx_contributions_member_billing_month ON contributions(member_id, billing_month);
CREATE INDEX idx_transactions_time ON transactions(recorded_at);
CREATE INDEX idx_documents_status_uploaded ON documents(status, uploaded_at);
CREATE INDEX idx_approvals_action_time ON approvals(action_time);
CREATE INDEX idx_audit_action_time ON audit_trail(action_time);
CREATE INDEX idx_meeting_sessions_status ON meeting_sessions(status);
CREATE INDEX idx_meeting_attendance_session_scanned ON meeting_attendance(session_id, scanned_at);
CREATE INDEX idx_payment_plans_member_status ON payment_plans(member_id, status);
CREATE INDEX idx_plan_installments_plan_status ON payment_plan_installments(plan_id, status);
CREATE INDEX idx_rentable_items_active ON rentable_items(is_active);
CREATE INDEX idx_rental_orders_status_created ON rental_orders(status, created_at);
CREATE INDEX idx_rental_payments_order_paid ON rental_payments(order_id, paid_at);
CREATE INDEX idx_cash_turnovers_date_range ON cash_turnovers(date_from, date_to);
CREATE INDEX idx_dashboard_messages_recipient_read ON dashboard_messages(recipient_admin_id, is_read);
CREATE INDEX idx_permit_deliveries_document_created ON permit_deliveries(document_id, created_at);

SET FOREIGN_KEY_CHECKS = 1;
