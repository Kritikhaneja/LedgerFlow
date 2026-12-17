
"""MySQL-backed dispute management for FinRecon."""

import json

from finrecon.database import _driver, mysql_config

DISPUTE_STATUSES = {
    "OPEN",
    "ASSIGNED",
    "INVESTIGATING",
    "AWAITING_EVIDENCE",
    "RESOLVED",
    "REJECTED",
    "CLOSED",
}


def _connect():
    """Connect to the existing FinRecon MySQL database."""
    return _driver().connect(**mysql_config())


def _audit(cursor, dispute_id, actor, action, old_value=None,
           new_value=None, details=None):
    """Record an action in the permanent dispute audit history."""
    cursor.execute(
        """
        INSERT INTO dispute_audit_logs
        (dispute_id, actor_name, action, old_value, new_value, details)
        VALUES (%s, %s, %s, %s, %s, %s)
        """,
        (
            dispute_id,
            actor,
            action,
            json.dumps(old_value) if old_value is not None else None,
            json.dumps(new_value) if new_value is not None else None,
            details,
        ),
    )


def open_dispute(run_id, case_id, opened_by):
    """Open one dispute for a reconciliation exception."""
    if not opened_by or not opened_by.strip():
        raise ValueError("opened_by is required.")

    conn = _connect()
    cursor = conn.cursor()

    try:
        conn.start_transaction()

        cursor.execute(
            """
            INSERT INTO disputes (run_id, case_id, opened_by)
            VALUES (%s, %s, %s)
            """,
            (run_id, case_id, opened_by.strip()),
        )

        dispute_id = int(cursor.lastrowid)

        _audit(
            cursor,
            dispute_id,
            opened_by.strip(),
            "DISPUTE_OPENED",
            new_value={"status": "OPEN", "case_id": case_id},
        )

        conn.commit()
        return dispute_id

    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()


def assign_analyst(dispute_id, analyst_id, actor):
    """Assign a dispute to an analyst."""
    if not actor or not actor.strip():
        raise ValueError("actor is required.")

    conn = _connect()
    cursor = conn.cursor(dictionary=True)

    try:
        conn.start_transaction()

        cursor.execute(
            "SELECT assigned_analyst_id, status FROM disputes "
            "WHERE dispute_id = %s FOR UPDATE",
            (dispute_id,),
        )
        dispute = cursor.fetchone()

        if dispute is None:
            raise ValueError("Dispute not found.")

        old_assignee = dispute["assigned_analyst_id"]
        old_status = dispute["status"]

        cursor.execute(
            """
            UPDATE disputes
            SET assigned_analyst_id = %s,
                status = CASE WHEN status = 'OPEN'
                              THEN 'ASSIGNED' ELSE status END
            WHERE dispute_id = %s
            """,
            (analyst_id, dispute_id),
        )

        cursor.close()
        cursor = conn.cursor()

        _audit(
            cursor,
            dispute_id,
            actor.strip(),
            "ANALYST_ASSIGNED",
            old_value={"analyst_id": old_assignee, "status": old_status},
            new_value={
                "analyst_id": analyst_id,
                "status": "ASSIGNED" if old_status == "OPEN" else old_status,
            },
        )

        conn.commit()

    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()



def update_dispute_status(
    dispute_id,
    new_status,
    actor,
    resolution_category=None,
    resolution_summary=None,
):
    """Update dispute status with lifecycle validation and audit history."""

    allowed_transitions = {
        "OPEN": {"ASSIGNED", "INVESTIGATING", "AWAITING_EVIDENCE", "RESOLVED", "REJECTED"},
        "ASSIGNED": {"INVESTIGATING", "AWAITING_EVIDENCE", "RESOLVED", "REJECTED"},
        "INVESTIGATING": {"AWAITING_EVIDENCE", "RESOLVED", "REJECTED"},
        "AWAITING_EVIDENCE": {"INVESTIGATING", "RESOLVED", "REJECTED"},
        "RESOLVED": {"CLOSED"},
        "REJECTED": {"CLOSED"},
        "CLOSED": set(),
    }

    new_status = str(new_status).upper().strip()

    if new_status not in DISPUTE_STATUSES:
        raise ValueError("Invalid dispute status.")

    if not actor or not actor.strip():
        raise ValueError("Actor is required.")

    if new_status in {"RESOLVED", "REJECTED"}:
        if not resolution_category or not resolution_category.strip():
            raise ValueError("A resolution category is required.")
        if not resolution_summary or not resolution_summary.strip():
            raise ValueError("A resolution summary is required.")

    conn = _connect()
    cursor = conn.cursor(dictionary=True)

    try:
        conn.start_transaction()

        cursor.execute(
            "SELECT status FROM disputes WHERE dispute_id = %s FOR UPDATE",
            (dispute_id,),
        )
        row = cursor.fetchone()

        if row is None:
            raise ValueError("Dispute not found.")

        old_status = row["status"]

        if new_status not in allowed_transitions.get(old_status, set()):
            raise ValueError(
                f"Transition from {old_status} to {new_status} is not allowed."
            )

        cursor.close()
        cursor = conn.cursor()

        cursor.execute(
            """
            UPDATE disputes
            SET status = %s,
                resolution_category = CASE
                    WHEN %s IN ('RESOLVED', 'REJECTED')
                    THEN %s ELSE resolution_category
                END,
                resolution_summary = CASE
                    WHEN %s IN ('RESOLVED', 'REJECTED')
                    THEN %s ELSE resolution_summary
                END,
                resolved_at = CASE
                    WHEN %s IN ('RESOLVED', 'REJECTED')
                    THEN CURRENT_TIMESTAMP
                    WHEN %s = 'CLOSED'
                    THEN resolved_at
                    ELSE NULL
                END
            WHERE dispute_id = %s
            """,
            (
                new_status,
                new_status, resolution_category,
                new_status, resolution_summary,
                new_status, new_status, dispute_id,
            ),
        )

        _audit(
            cursor,
            dispute_id,
            actor.strip(),
            "STATUS_CHANGED",
            old_value={"status": old_status},
            new_value={"status": new_status},
        )

        conn.commit()

    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()


def add_note(dispute_id, note_text, created_by):
    """Add an investigation note to a dispute."""
    if not note_text or not note_text.strip():
        raise ValueError("Note cannot be empty.")

    if not created_by or not created_by.strip():
        raise ValueError("created_by is required.")

    conn = _connect()
    cursor = conn.cursor()

    try:
        conn.start_transaction()

        cursor.execute(
            """
            INSERT INTO dispute_notes
            (dispute_id, note_text, created_by)
            VALUES (%s, %s, %s)
            """,
            (dispute_id, note_text.strip(), created_by.strip()),
        )

        note_id = int(cursor.lastrowid)

        _audit(
            cursor,
            dispute_id,
            created_by.strip(),
            "NOTE_ADDED",
            details=f"Investigation note #{note_id} added.",
        )

        conn.commit()
        return note_id

    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()


def add_evidence_record(
    dispute_id,
    original_filename,
    stored_filename,
    relative_path,
    mime_type,
    file_size_bytes,
    uploaded_by,
):
    """Store metadata for an evidence file already saved on disk."""
    if not all([
        original_filename,
        stored_filename,
        relative_path,
        mime_type,
        uploaded_by,
    ]):
        raise ValueError("All evidence metadata fields are required.")

    if int(file_size_bytes) <= 0:
        raise ValueError("Evidence file size must be positive.")

    conn = _connect()
    cursor = conn.cursor()

    try:
        conn.start_transaction()

        cursor.execute(
            """
            INSERT INTO dispute_evidence
            (dispute_id, original_filename, stored_filename,
             relative_path, mime_type, file_size_bytes, uploaded_by)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            """,
            (
                dispute_id,
                original_filename,
                stored_filename,
                relative_path,
                mime_type,
                int(file_size_bytes),
                uploaded_by,
            ),
        )

        evidence_id = int(cursor.lastrowid)

        _audit(
            cursor,
            dispute_id,
            uploaded_by,
            "EVIDENCE_ADDED",
            details=f"Evidence record #{evidence_id} added.",
        )

        conn.commit()
        return evidence_id

    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()


def list_disputes(status=None):
    """Return disputes, including their reconciliation exception details."""
    conn = _connect()
    cursor = conn.cursor(dictionary=True)

    try:
        query = """
            SELECT d.dispute_id, d.run_id, d.case_id,
                   d.status, d.assigned_analyst_id,
                   a.analyst_name, d.opened_by,
                   d.opened_at, d.updated_at, d.resolved_at,
                   d.resolution_category, d.resolution_summary,
                   c.reason, c.priority, c.amount_difference_pence
            FROM disputes d
            LEFT JOIN analysts a
                ON d.assigned_analyst_id = a.analyst_id
            JOIN reconciliation_cases c
                ON d.run_id = c.run_id AND d.case_id = c.case_id
        """

        params = ()

        if status:
            query += " WHERE d.status = %s"
            params = (status.upper().strip(),)

        query += " ORDER BY d.opened_at DESC"

        cursor.execute(query, params)
        return cursor.fetchall()

    finally:
        cursor.close()
        conn.close()


def get_dispute_history(dispute_id):
    """Return all audit events for a dispute, oldest first."""
    conn = _connect()
    cursor = conn.cursor(dictionary=True)

    try:
        cursor.execute(
            """
            SELECT audit_id, actor_name, action,
                   old_value, new_value, details, created_at
            FROM dispute_audit_logs
            WHERE dispute_id = %s
            ORDER BY created_at ASC, audit_id ASC
            """,
            (dispute_id,),
        )
        return cursor.fetchall()

    finally:
        cursor.close()
        conn.close()
def list_analysts():
    """Return active analysts for assignment."""
    conn = _connect()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            "SELECT analyst_id, analyst_name FROM analysts "
            "WHERE is_active = TRUE ORDER BY analyst_name"
        )
        return cursor.fetchall()
    finally:
        cursor.close()
        conn.close()


def list_openable_cases():
    """Return saved reconciliation exceptions without an existing dispute."""
    conn = _connect()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            """
            SELECT c.run_id, c.case_id, c.reason, c.priority,
                   c.amount_difference_pence
            FROM reconciliation_cases c
            LEFT JOIN disputes d
                ON c.run_id = d.run_id AND c.case_id = d.case_id
            WHERE LOWER(c.status) <> 'matched'
              AND d.dispute_id IS NULL
            ORDER BY c.run_id DESC, c.case_id
            """
        )
        return cursor.fetchall()
    finally:
        cursor.close()
        conn.close()
        
def list_evidence(dispute_id):
    """Return all evidence files linked to a dispute."""
    conn = _connect()
    cursor = conn.cursor(dictionary=True)

    try:
        cursor.execute(
            """
            SELECT evidence_id, original_filename, stored_filename,
                   relative_path, mime_type, file_size_bytes,
                   uploaded_by, uploaded_at
            FROM dispute_evidence
            WHERE dispute_id = %s
            ORDER BY uploaded_at DESC
            """,
            (dispute_id,),
        )
        return cursor.fetchall()

    finally:
        cursor.close()
        conn.close()
