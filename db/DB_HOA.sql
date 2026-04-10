-- HOA MySQL schema equivalent of DB_V1.db / db_V1.sql
-- Target: MySQL 8+

SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 0;

CREATE DATABASE IF NOT EXISTS hoa_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;
USE hoa_db;

DROP TABLE IF EXISTS approvals;
DROP TABLE IF EXISTS access_logs;
DROP TABLE IF EXISTS rfid_cards;
DROP TABLE IF EXISTS transactions;
DROP TABLE IF EXISTS contributions;
DROP TABLE IF EXISTS documents;
DROP TABLE IF EXISTS audit_trail;
DROP TABLE IF EXISTS revoked_tokens;
DROP TABLE IF EXISTS auth_login_attempts;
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
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE members (
    member_id INT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(255) NOT NULL,
    house_number VARCHAR(80),
    contact_number VARCHAR(80),
    email VARCHAR(255),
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
    recorded_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_transactions_admin
        FOREIGN KEY (recorded_by) REFERENCES admins(admin_id)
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
CREATE INDEX idx_access_time ON access_logs(access_time);
CREATE INDEX idx_doc_status ON documents(status);

CREATE INDEX idx_access_logs_member_time ON access_logs(member_id, access_time);
CREATE INDEX idx_contributions_member_time ON contributions(member_id, contributed_at);
CREATE INDEX idx_transactions_time ON transactions(recorded_at);
CREATE INDEX idx_documents_status_uploaded ON documents(status, uploaded_at);
CREATE INDEX idx_approvals_action_time ON approvals(action_time);
CREATE INDEX idx_audit_action_time ON audit_trail(action_time);

SET FOREIGN_KEY_CHECKS = 1;
