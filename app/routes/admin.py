from datetime import date

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import login_required
from sqlalchemy import or_

from app.extensions import db
from app.models import Application, Company, Drive, Student
from app.utils import parse_runic_lookup, mana_role_required, sanitize_arcane_text


admin_bp = Blueprint("admin", __name__)


# Utility helper: dashboard counters snapshot.
def sorcerystack_dashboard_stats() -> dict:
    today = date.today()
    return {
        "students": Student.query.count(),
        "companies": Company.query.count(),
        "drives": Drive.query.count(),
        "applications": Application.query.count(),
        "active_drives": Drive.query.filter(Drive.deadline >= today, Drive.status == "approved").count(),
    }


#-------
# Utility helper: company list + optional name filter in one chain.
def wizardworks_company_listing(search_value: str):
    return (
        Company.query.filter(Company.name.ilike(f"%{search_value}%"))
        if search_value
        else Company.query
    ).order_by(Company.id.desc()).all()


#-------
# Utility helper: student list + optional fuzzy name / exact ID filter.
def runic_student_listing(search_value: str, student_id: int | None):
    return (
        Student.query.filter(
            or_(
                Student.name.ilike(f"%{search_value}%"),
                Student.id == student_id if student_id is not None else False,
            )
        )
        if search_value
        else Student.query
    ).order_by(Student.id.desc()).all()


#-------
# Utility helper: drive list + optional title/company search.
def mystic_drive_listing(search_value: str):
    base = Drive.query.join(Company)
    return (
        base.filter(or_(Drive.title.ilike(f"%{search_value}%"), Company.name.ilike(f"%{search_value}%")))
        if search_value
        else base
    ).order_by(Drive.id.desc()).all()


#-------
# Admin dashboard API: renders top-level stats + pending counters.
@admin_bp.route("/dashboard")
@login_required
@mana_role_required("admin")
def arcane_dashboard():
    stats = sorcerystack_dashboard_stats()
    return render_template(
        "admin/dashboard.html",
        stats=stats,
        pending_companies=Company.query.filter_by(approved=False, blacklisted=False).count(),
        pending_drives=Drive.query.filter_by(status="pending").count(),
    )


#-------
# Admin companies API: moderation list + query search.
@admin_bp.route("/companies")
@login_required
@mana_role_required("admin")
def wizardworks_companies():
    q = sanitize_arcane_text(request.args.get("q", ""), 120)
    return render_template("admin/companies.html", companies=wizardworks_company_listing(q), q=q)


#-------
# Admin company approve API: approve unless blacklisted.
@admin_bp.route("/companies/<int:company_id>/approve", methods=["POST"])
@login_required
@mana_role_required("admin")
def approve_wizardworks_company(company_id):
    company = Company.query.get_or_404(company_id)
    return (
        (flash("Cannot approve a blacklisted company.", "warning"), redirect(url_for("admin.wizardworks_companies")))[1]
        if company.blacklisted
        else (
            setattr(company, "approved", True),
            db.session.commit(),
            flash(f"Company '{company.name}' approved.", "success"),
            redirect(url_for("admin.wizardworks_companies")),
        )[3]
    )


#-------
# Admin company reject API: keeps company unapproved.
@admin_bp.route("/companies/<int:company_id>/reject", methods=["POST"])
@login_required
@mana_role_required("admin")
def reject_wizardworks_company(company_id):
    company = Company.query.get_or_404(company_id)
    return (
        setattr(company, "approved", False),
        db.session.commit(),
        flash(f"Company '{company.name}' set to not approved.", "info"),
        redirect(url_for("admin.wizardworks_companies")),
    )[3]


#-------
# Admin company blacklist API: toggle blacklist and disable drives when needed.
@admin_bp.route("/companies/<int:company_id>/blacklist", methods=["POST"])
@login_required
@mana_role_required("admin")
def blacklist_wizardworks_company(company_id):
    company = Company.query.get_or_404(company_id)
    company.blacklisted = not company.blacklisted

    match company.blacklisted:
        case True:
            company.approved = False
            list(map(lambda d: setattr(d, "status", "disabled"), company.drives))
            flash(f"'{company.name}' blacklisted. All associated drives are now disabled.", "warning")
        case False:
            flash(f"'{company.name}' removed from blacklist.", "success")

    return (db.session.commit(), redirect(url_for("admin.wizardworks_companies")))[1]


#-------
# Admin students API: list with parsed search text + optional ID.
@admin_bp.route("/students")
@login_required
@mana_role_required("admin")
def runic_students():
    q, student_id = parse_runic_lookup(request.args.get("q", ""))
    return render_template("admin/students.html", students=runic_student_listing(q, student_id), q=q)


#-------
# Admin student blacklist API: flips blacklist status.
@admin_bp.route("/students/<int:student_id>/blacklist", methods=["POST"])
@login_required
@mana_role_required("admin")
def blacklist_runic_student(student_id):
    student = Student.query.get_or_404(student_id)
    student.blacklisted = not student.blacklisted
    return (
        db.session.commit(),
        flash(
            f"Student '{student.name}' blacklisted." if student.blacklisted else f"Student '{student.name}' removed from blacklist.",
            "warning" if student.blacklisted else "success",
        ),
        redirect(url_for("admin.runic_students")),
    )[2]


#-------
# Admin drives API: moderation list + search.
@admin_bp.route("/drives")
@login_required
@mana_role_required("admin")
def mystic_drives():
    q = sanitize_arcane_text(request.args.get("q", ""), 120)
    return render_template("admin/drives.html", drives=mystic_drive_listing(q), q=q)


#-------
# Admin drive approve API: approves if parent company is safe.
@admin_bp.route("/drives/<int:drive_id>/approve", methods=["POST"])
@login_required
@mana_role_required("admin")
def approve_spellbound_drive(drive_id):
    drive = Drive.query.get_or_404(drive_id)
    return (
        (flash("Cannot approve drive of a blacklisted company.", "warning"), redirect(url_for("admin.mystic_drives")))[1]
        if drive.company.blacklisted
        else (
            setattr(drive, "status", "approved"),
            db.session.commit(),
            flash(f"Drive '{drive.title}' approved.", "success"),
            redirect(url_for("admin.mystic_drives")),
        )[3]
    )


#-------
# Admin drive reject API: sets drive status to rejected.
@admin_bp.route("/drives/<int:drive_id>/reject", methods=["POST"])
@login_required
@mana_role_required("admin")
def reject_spellbound_drive(drive_id):
    drive = Drive.query.get_or_404(drive_id)
    return (
        setattr(drive, "status", "rejected"),
        db.session.commit(),
        flash(f"Drive '{drive.title}' rejected.", "info"),
        redirect(url_for("admin.mystic_drives")),
    )[3]


#-------
# Admin applications API: global applications timeline.
@admin_bp.route("/applications")
@login_required
@mana_role_required("admin")
def mana_applications():
    return render_template("admin/applications.html", applications=Application.query.order_by(Application.date.desc()).all())
