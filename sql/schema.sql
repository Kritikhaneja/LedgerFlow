-- FinRecon MySQL 8.0 schema. Database itself is created by finrecon.database.
CREATE TABLE IF NOT EXISTS reconciliation_runs (
    run_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    date_tolerance_days INT NOT NULL,
    ledger_rows INT NOT NULL,
    bank_rows INT NOT NULL,
    case_count INT NOT NULL,
    matched_cases INT NOT NULL,
    exception_cases INT NOT NULL,
    match_rate_pct DECIMAL(6,2) NOT NULL,
    PRIMARY KEY (run_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS ledger_entries (
    row_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    run_id BIGINT UNSIGNED NOT NULL,
    transaction_id VARCHAR(64) NOT NULL,
    transaction_date DATE NOT NULL,
    amount_pence BIGINT NOT NULL,
    currency CHAR(3) NOT NULL,
    counterparty VARCHAR(255) NOT NULL,
    reference VARCHAR(255) NOT NULL,
    PRIMARY KEY (row_id),
    INDEX idx_ledger_run_transaction (run_id, transaction_id),
    CONSTRAINT fk_ledger_run FOREIGN KEY (run_id)
        REFERENCES reconciliation_runs(run_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS bank_entries (
    run_id BIGINT UNSIGNED NOT NULL,
    bank_entry_id VARCHAR(64) NOT NULL,
    transaction_id VARCHAR(64) NOT NULL,
    posting_date DATE NOT NULL,
    amount_pence BIGINT NOT NULL,
    currency CHAR(3) NOT NULL,
    reference VARCHAR(255) NOT NULL,
    PRIMARY KEY (run_id, bank_entry_id),
    INDEX idx_bank_run_transaction (run_id, transaction_id),
    CONSTRAINT fk_bank_run FOREIGN KEY (run_id)
        REFERENCES reconciliation_runs(run_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS reconciliation_cases (
    run_id BIGINT UNSIGNED NOT NULL,
    case_id VARCHAR(64) NOT NULL,
    status VARCHAR(40) NOT NULL,
    priority VARCHAR(12) NOT NULL,
    reason VARCHAR(255) NOT NULL,
    ledger_rows INT NOT NULL,
    bank_rows INT NOT NULL,
    ledger_amount_pence BIGINT NULL,
    bank_amount_pence BIGINT NULL,
    amount_difference_pence BIGINT NULL,
    ledger_currency CHAR(3) NULL,
    bank_currency CHAR(3) NULL,
    case_date DATE NULL,
    date_lag_days INT NULL,
    PRIMARY KEY (run_id, case_id),
    INDEX idx_cases_run_status (run_id, status),
    CONSTRAINT fk_cases_run FOREIGN KEY (run_id)
        REFERENCES reconciliation_runs(run_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- =========================================================
-- Dispute Management Extension
-- =========================================================

CREATE TABLE IF NOT EXISTS analysts (
    analyst_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    analyst_name VARCHAR(120) NOT NULL,
    email VARCHAR(255) NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (analyst_id),
    UNIQUE KEY uq_analyst_email (email)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS disputes (
    dispute_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    run_id BIGINT UNSIGNED NOT NULL,
    case_id VARCHAR(64) NOT NULL,
    assigned_analyst_id BIGINT UNSIGNED NULL,
    status VARCHAR(30) NOT NULL DEFAULT 'OPEN',
    resolution_category VARCHAR(80) NULL,
    resolution_summary TEXT NULL,
    opened_by VARCHAR(120) NOT NULL,
    opened_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,
    resolved_at TIMESTAMP NULL DEFAULT NULL,

    PRIMARY KEY (dispute_id),
    UNIQUE KEY uq_dispute_run_case (run_id, case_id),
    INDEX idx_dispute_status (status),
    INDEX idx_dispute_assignee (assigned_analyst_id),
    INDEX idx_dispute_opened_at (opened_at),

    CONSTRAINT fk_dispute_case
        FOREIGN KEY (run_id, case_id)
        REFERENCES reconciliation_cases(run_id, case_id)
        ON DELETE CASCADE,

    CONSTRAINT fk_dispute_analyst
        FOREIGN KEY (assigned_analyst_id)
        REFERENCES analysts(analyst_id)
        ON DELETE SET NULL,

    CONSTRAINT chk_dispute_status CHECK (
        status IN (
            'OPEN',
            'ASSIGNED',
            'INVESTIGATING',
            'AWAITING_EVIDENCE',
            'RESOLVED',
            'REJECTED',
            'CLOSED'
        )
    )
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS dispute_notes (
    note_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    dispute_id BIGINT UNSIGNED NOT NULL,
    note_text TEXT NOT NULL,
    created_by VARCHAR(120) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (note_id),
    INDEX idx_notes_dispute (dispute_id),

    CONSTRAINT fk_note_dispute
        FOREIGN KEY (dispute_id)
        REFERENCES disputes(dispute_id)
        ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS dispute_evidence (
    evidence_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    dispute_id BIGINT UNSIGNED NOT NULL,
    original_filename VARCHAR(255) NOT NULL,
    stored_filename VARCHAR(255) NOT NULL,
    relative_path VARCHAR(500) NOT NULL,
    mime_type VARCHAR(120) NOT NULL,
    file_size_bytes BIGINT UNSIGNED NOT NULL,
    uploaded_by VARCHAR(120) NOT NULL,
    uploaded_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (evidence_id),
    INDEX idx_evidence_dispute (dispute_id),

    CONSTRAINT fk_evidence_dispute
        FOREIGN KEY (dispute_id)
        REFERENCES disputes(dispute_id)
        ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS dispute_audit_logs (
    audit_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    dispute_id BIGINT UNSIGNED NOT NULL,
    actor_name VARCHAR(120) NOT NULL,
    action VARCHAR(80) NOT NULL,
    old_value JSON NULL,
    new_value JSON NULL,
    details TEXT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (audit_id),
    INDEX idx_audit_dispute_time (dispute_id, created_at),

    CONSTRAINT fk_audit_dispute
        FOREIGN KEY (dispute_id)
        REFERENCES disputes(dispute_id)
        ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

