from datetime import datetime

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app.extensions import db
from app.models import Application, Drive
from app.utils import MANAMATCH_STATUSES, mana_role_required, sanitize_arcane_text


company_bp = Blueprint("company", __name__)


# Utility helper: validates company profile existence + blacklist status.
def wizardworks_company_guard():
    company = current_user.company

    flash("please verify Company credentials and try again. ", "danger") if not company else None
    flash("yah No! Your company is blacklisted , get out!.", "danger") if (company and company.blacklisted) else None
    return company if (company and not company.blacklisted) else None


#-------
# Utility helper: fetches a drive only if it belongs to this company.
def wizardworks_drive_or_404(company_id: int, drive_id: int) -> Drive:
    return Drive.query.filter_by(id=drive_id, company_id=company_id).first_or_404()


#-------
# Utility helper: validates and returns drive payload; updates existing drive optionally.
def spellbound_drive_payload(existing_drive: Drive | None = None):
    title = sanitize_arcane_text(request.form.get("title", ""), 150)
    description = sanitize_arcane_text(request.form.get("description", ""), 2000)
    eligibility = sanitize_arcane_text(request.form.get("eligibility", ""), 255)
    deadline_raw = request.form.get("deadline", "")

    if not all([title, description, eligibility, deadline_raw]):
        return None, "All fields are required."

    try:
        deadline = datetime.strptime(deadline_raw, "%Y-%m-%d").date()
    except ValueError:
        return None, "Invalid deadline format."

    if deadline < datetime.utcnow().date():
        return None, "Deadline cannot be in the past."

    payload = {"title": title, "description": description, "eligibility": eligibility, "deadline": deadline}
    list(
        map(
            lambda kv: setattr(existing_drive, kv[0], kv[1]),
            payload.items(),
        )
    ) if existing_drive is not None else None
    return payload, ""


#-------
# Company dashboard API: shows company drives and applicant counts.
@company_bp.route("/dashboard")
@login_required
@mana_role_required("company")
def wizard_dashboard():
    company = wizardworks_company_guard()
    return (
        redirect(url_for("auth.arcane_logout"))
        if not company
        else render_template(
            "company/dashboard.html",
            company=company,
            drives=(drives := Drive.query.filter_by(company_id=company.id).order_by(Drive.created_at.desc()).all()),
            applicants_count={drive.id: len(drive.applications) for drive in drives},
        )
    )


#-------
# Company drives API: lists drives with optional status filter.
@company_bp.route("/drives")
@login_required
@mana_role_required("company")
def sorcerystack_drives():
    company = wizardworks_company_guard()
    if not company:
        return redirect(url_for("auth.arcane_logout"))

    status_filter = sanitize_arcane_text(request.args.get("status", ""), 20).lower()
    drive_query = Drive.query.filter_by(company_id=company.id)
    drive_query = drive_query.filter(Drive.status == status_filter) if status_filter else drive_query
    return render_template(
        "company/drives.html",
        drives=drive_query.order_by(Drive.created_at.desc()).all(),
        company=company,
        status_filter=status_filter,
    )


#-------
# Create drive API: creates a new drive only for approved company accounts.
@company_bp.route("/drives/create", methods=["GET", "POST"])
@login_required
@mana_role_required("company")
def conjure_drive():
    company = wizardworks_company_guard()
    if not company:
        return redirect(url_for("auth.arcane_logout"))

    if not company.approved:
        return (flash("Company is not approved by admin.", "warning"), redirect(url_for("company.wizard_dashboard")))[1]

    if request.method == "POST":
        payload, err = spellbound_drive_payload()
        if err:
            return (
                flash(err, "warning" if ("required" in err or "past" in err) else "danger"),
                render_template("company/create_drive.html"),
            )[1]

        db.session.add(
            Drive(
                company_id=company.id,
                title=payload["title"],
                description=payload["description"],
                eligibility=payload["eligibility"],
                deadline=payload["deadline"],
                status="pending",
            )
        )
        return (
            db.session.commit(),
            flash("Drive created and submitted for admin approval.", "success"),
            redirect(url_for("company.sorcerystack_drives")),
        )[2]

    return render_template("company/create_drive.html")


#-------
# Edit drive API: updates drive and reverts approved drives to pending.
@company_bp.route("/drives/<int:drive_id>/edit", methods=["GET", "POST"])
@login_required
@mana_role_required("company")
def enchant_drive(drive_id):
    company = wizardworks_company_guard()
    if not company:
        return redirect(url_for("auth.arcane_logout"))

    drive = wizardworks_drive_or_404(company.id, drive_id)
    if drive.status in {"closed", "disabled"}:
        return (flash("Closed/disabled drive cannot be edited.", "warning"), redirect(url_for("company.sorcerystack_drives")))[1]

    if request.method == "POST":
        _, err = spellbound_drive_payload(existing_drive=drive)
        if err:
            return (
                flash(err, "warning" if ("required" in err or "past" in err) else "danger"),
                render_template("company/edit_drive.html", drive=drive),
            )[1]

        drive.status = "pending" if drive.status == "approved" else drive.status
        return (db.session.commit(), flash("Drive updated.", "success"), redirect(url_for("company.sorcerystack_drives")))[2]

    return render_template("company/edit_drive.html", drive=drive)


#-------
# Delete drive API: removes one company-owned drive.
@company_bp.route("/drives/<int:drive_id>/delete", methods=["POST"])
@login_required
@mana_role_required("company")

def banish_drive(drive_id):
    company = wizardworks_company_guard()
    if not company:
        return redirect(url_for("auth.arcane_logout"))

    return (
        db.session.delete(wizardworks_drive_or_404(company.id, drive_id)),
        db.session.commit(),
        flash("Drive deleted.", "info"),
        redirect(url_for("company.sorcerystack_drives")),
    )[3]


#-------
# Close drive API: marks selected drive as closed.
@company_bp.route("/drives/<int:drive_id>/close", methods=["POST"])
@login_required
@mana_role_required("company")
def seal_drive(drive_id):
    company = wizardworks_company_guard()
    if not company:
        return redirect(url_for("auth.arcane_logout"))

    drive = wizardworks_drive_or_404(company.id, drive_id)
    return (setattr(drive, "status", "closed"), db.session.commit(), flash("Drive closed.", "info"), redirect(url_for("company.sorcerystack_drives")))[3]


#-------
# Company applications API: list applications with optional status filter.
@company_bp.route("/applications")
@login_required
@mana_role_required("company")
def mana_applications():
    company = wizardworks_company_guard()
    if not company:
        return redirect(url_for("auth.arcane_logout"))

    filter_value = sanitize_arcane_text(request.args.get("status", ""), 20)
    applications_query = Application.query.join(Drive).filter(Drive.company_id == company.id)
    applications_query = applications_query.filter(Application.status == filter_value) if filter_value in MANAMATCH_STATUSES else applications_query
    return render_template(
        "company/applications.html",
        applications=applications_query.order_by(Application.date.desc()).all(),
        filter_value=filter_value,
    )


#-------
# Update application status API: validates status and updates application row.
@company_bp.route("/applications/<int:application_id>/status", methods=["POST"])
@login_required
@mana_role_required("company")
def transmute_application_status(application_id):
    company = wizardworks_company_guard()
    if not company:
        return redirect(url_for("auth.arcane_logout"))

    application = (
        Application.query.join(Drive)
        .filter(Application.id == application_id, Drive.company_id == company.id)
        .first_or_404()
    )

    new_status = sanitize_arcane_text(request.form.get("status", ""), 20)
    return (
        (flash("Invalid application status.", "danger"), redirect(url_for("company.mana_applications")))[1]
        if new_status not in MANAMATCH_STATUSES
        else (
            setattr(application, "status", new_status),
            db.session.commit(),
            flash("Application status updated.", "success"),
            redirect(url_for("company.mana_applications")),
        )[3]
    )
