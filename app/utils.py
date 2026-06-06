import os
import re
from functools import wraps

from flask import abort, current_app, flash, redirect, url_for
from werkzeug.utils import secure_filename

# Allowed resume file extensions: keeping uploads tidy and safe.
ENCHANTED_RESUME_EXTENSIONS = {"pdf", "doc", "docx"}
# Application states used across student/company/admin workflows.
MANAMATCH_STATUSES = {"Applied", "Shortlisted", "Selected", "Rejected"}
# Drive moderation states for listing and filtering views.
RUNICRECRUIT_REVIEW_STATUSES = {"pending", "approved", "rejected", "closed", "disabled"}


def sanitize_arcane_text(value: str, max_len: int = 255) -> str:
    """Cleans user input by trimming noise and squashing extra whitespace."""
    cleaned = (value or "").strip()
    cleaned = re.sub(r"\s+", " ", cleaned)
    return cleaned[:max_len]


def mana_role_required(*roles):
    """Route guard decorator: enforces auth + role checks + blacklist lockouts."""

    def decorator(func):
        @wraps(func)
        def wrapped(*args, **kwargs):
            from flask_login import current_user

            # No login, no entry. Clean and simple.
            if not current_user.is_authenticated:
                return abort(401)
            # Role mismatch means forbidden zone.
            if current_user.role not in roles:
                return abort(403)

            # Student blacklist hard-stop.
            if current_user.role == "student" and current_user.student and current_user.student.blacklisted:
                flash("Your student account has been blacklisted.", "danger")
                return redirect(url_for("auth.arcane_logout"))

            # Company blacklist hard-stop.
            if current_user.role == "company" and current_user.company and current_user.company.blacklisted:
                flash("Your company account has been blacklisted.", "danger")
                return redirect(url_for("auth.arcane_logout"))
            return func(*args, **kwargs)

        return wrapped

    return decorator


def is_enchanted_resume(filename: str) -> bool:
    """Quick extension validator so only approved resume formats get through."""
    if "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    return ext in ENCHANTED_RESUME_EXTENSIONS


def save_enchanted_resume_file(file_storage, student_id: int) -> str:
    """Stores resume on disk and returns relative static path for DB storage."""
    if not file_storage or not file_storage.filename:
        return ""
    if not is_enchanted_resume(file_storage.filename):
        return ""

    upload_folder = current_app.config["UPLOAD_FOLDER"]
    # Create folder on-demand so fresh deployments do not crash on first upload.
    os.makedirs(upload_folder, exist_ok=True)
    safe_name = secure_filename(file_storage.filename)
    filename = f"student_{student_id}_{safe_name}"
    destination = os.path.join(upload_folder, filename)
    file_storage.save(destination)
    return f"uploads/resumes/{filename}"


def parse_runic_lookup(raw_value: str) -> tuple[str, int | None]:
    """Parses a search input into text query + optional numeric student ID."""
    query_text = sanitize_arcane_text(raw_value, 120)
    student_id = int(query_text) if query_text.isdigit() else None
    return query_text, student_id
