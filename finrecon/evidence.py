
"""Secure local storage for dispute evidence files."""

import uuid
from pathlib import Path

from finrecon.disputes import add_evidence_record

PROJECT_ROOT = Path(__file__).resolve().parent.parent
EVIDENCE_DIR = PROJECT_ROOT / "outputs" / "dispute_evidence"

MAX_FILE_SIZE = 5 * 1024 * 1024  # 5 MB

ALLOWED_TYPES = {
    "application/pdf": ".pdf",
    "image/jpeg": ".jpg",
    "image/png": ".png",
}


def save_evidence(dispute_id, uploaded_file, uploaded_by):
    """Validate and save evidence, then register its metadata in MySQL."""

    if not uploaded_by or not uploaded_by.strip():
        raise ValueError("Uploader name is required.")

    original_name = Path(uploaded_file.name).name

    if not original_name:
        raise ValueError("Invalid filename.")

    mime_type = uploaded_file.type
    if mime_type not in ALLOWED_TYPES:
        raise ValueError("Only PDF, JPG and PNG files are allowed.")

    content = uploaded_file.getvalue()

    if not content:
        raise ValueError("The uploaded file is empty.")

    if len(content) > MAX_FILE_SIZE:
        raise ValueError("File size cannot exceed 5 MB.")

    # Basic file-signature validation
    signatures = {
        "application/pdf": b"%PDF-",
        "image/jpeg": b"\xff\xd8\xff",
        "image/png": b"\x89PNG\r\n\x1a\n",
    }

    if not content.startswith(signatures[mime_type]):
        raise ValueError("File content does not match its declared type.")

    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)

    extension = ALLOWED_TYPES[mime_type]
    stored_name = f"{uuid.uuid4().hex}{extension}"
    destination = EVIDENCE_DIR / stored_name
    relative_path = f"outputs/dispute_evidence/{stored_name}"

    try:
        destination.write_bytes(content)

        evidence_id = add_evidence_record(
            dispute_id=dispute_id,
            original_filename=original_name,
            stored_filename=stored_name,
            relative_path=relative_path,
            mime_type=mime_type,
            file_size_bytes=len(content),
            uploaded_by=uploaded_by.strip(),
        )

        return evidence_id

    except Exception:
        destination.unlink(missing_ok=True)
        raise
def delete_evidence(evidence_id):
    """Delete an evidence record and its stored file."""

    from finrecon.disputes import _connect, _audit

    conn = _connect()
    cursor = conn.cursor(dictionary=True)
    file_path = None

    try:
        cursor.execute(
            "SELECT * FROM dispute_evidence WHERE evidence_id = %s",
            (evidence_id,),
        )
        record = cursor.fetchone()

        if record is None:
            raise ValueError("Evidence record not found.")

        file_path = (PROJECT_ROOT / record["relative_path"]).resolve()

        if file_path.parent != EVIDENCE_DIR.resolve():
            raise ValueError("Invalid evidence file path.")

        cursor.execute(
            "DELETE FROM dispute_evidence WHERE evidence_id = %s",
            (evidence_id,),
        )

        _audit(
            cursor,
            record["dispute_id"],
            "Kriti",
            "EVIDENCE_DELETED",
            old_value={"evidence_id": evidence_id,
                       "filename": record["original_filename"]},
        )

        conn.commit()

    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()

    if file_path and file_path.is_file():
        file_path.unlink()

    return True