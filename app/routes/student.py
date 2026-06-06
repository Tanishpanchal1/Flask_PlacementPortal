from datetime import date

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models import Application, Drive
from app.utils import MANAMATCH_STATUSES, mana_role_required, sanitize_arcane_text, save_enchanted_resume_file


student_bp = Blueprint("student", __name__)


# Utility helper: validates student profile existence + blacklist state.
def runic_student_guard():
    student = current_user.student
    flash("Student profile not found.", "danger") if not student else None
    flash("Your profile is blacklisted.", "danger") if (student and student.blacklisted) else None
    return student if (student and not student.blacklisted) else None


#-------
# Utility helper: base query for approved and active drives.
def manamatch_open_drive_query():
    return (
        Drive.query.join(Drive.company)
        .filter(
            Drive.status == "approved",
            Drive.deadline >= date.today(),
            Drive.company.has(blacklisted=False, approved=True),
        )
        .order_by(Drive.deadline.asc())
    )


#-------
# Utility helper: student application history query newest-first.
def alchemycareers_application_history_query(student_id: int):
    return Application.query.filter_by(student_id=student_id).order_by(Application.date.desc())


#-------
# Student dashboard API: shows open drives + application history overview.
@student_bp.route("/dashboard")
@login_required
@mana_role_required("student")
def eldritch_dashboard():
    student = runic_student_guard()
    if not student:
        return redirect(url_for("auth.arcane_logout"))

    approved_drives = manamatch_open_drive_query().all()
    applications_data = alchemycareers_application_history_query(student.id).all()
    return render_template(
        "student/dashboard.html",
        student=student,
        approved_drives=approved_drives,
        applications=applications_data,
        applied_drive_ids={app.drive_id for app in applications_data},
    )


#-------
# Student profile API: updates profile fields + optional resume upload.
@student_bp.route("/profile", methods=["GET", "POST"])
@login_required
@mana_role_required("student")
def enchanted_profile():
    student = runic_student_guard()
    if not student:
        return redirect(url_for("auth.arcane_logout"))

    if request.method == "POST":
        student.name = sanitize_arcane_text(request.form.get("name", ""), 120)
        student.dept = sanitize_arcane_text(request.form.get("dept", ""), 120)

        if not all([student.name, student.dept]):
            return (flash("Name and department are required.", "warning"), render_template("student/profile.html", student=student))[1]

        resume = request.files.get("resume")
        if resume and resume.filename:
            saved = save_enchanted_resume_file(resume, student.id)
            if not saved:
                return (
                    flash("Invalid resume format. Allowed: pdf, doc, docx", "danger"),
                    render_template("student/profile.html", student=student),
                )[1]
            student.resume = saved

        return (db.session.commit(), flash("Profile details updated.", "success"), redirect(url_for("student.enchanted_profile")))[2]

    return render_template("student/profile.html", student=student)


#-------
# Apply API: applies to an open drive and avoids duplicate application rows.
@student_bp.route("/apply/<int:drive_id>", methods=["POST"])
@login_required
@mana_role_required("student")
def cast_apply_drive(drive_id):
    student = runic_student_guard()
    if not student:
        return redirect(url_for("auth.arcane_logout"))

    drive = Drive.query.get_or_404(drive_id)
    is_open = (
        drive.status == "approved"
        and drive.deadline >= date.today()
        and not drive.company.blacklisted
        and drive.company.approved
    )
    if not is_open:
        return (flash("Drive is not open for applications.", "warning"), redirect(url_for("student.eldritch_dashboard")))[1]

    db.session.add(Application(student_id=student.id, drive_id=drive.id, status="Applied"))
    try:
        db.session.commit()
        flash("Application submitted successfully.", "success")
    except IntegrityError:
        db.session.rollback()
        flash("You have already applied to this drive.", "info")

    return redirect(url_for("student.eldritch_dashboard"))


#-------
# Student applications API: history list with optional status filter.
@student_bp.route("/applications")
@login_required
@mana_role_required("student")
def arcane_applications():
    student = runic_student_guard()
    if not student:
        return redirect(url_for("auth.arcane_logout"))

    status_filter = sanitize_arcane_text(request.args.get("status", ""), 20)
    history_query = alchemycareers_application_history_query(student.id)
    history_query = history_query.filter(Application.status == status_filter) if status_filter in MANAMATCH_STATUSES else history_query
    return render_template(
        "student/applications.html",
        applications=history_query.all(),
        status_filter=status_filter,
    )
