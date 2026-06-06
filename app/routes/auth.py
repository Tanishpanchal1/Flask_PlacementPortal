from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db
from app.models import Company, Student, User
from app.utils import sanitize_arcane_text


auth_bp = Blueprint("auth", __name__)


# Welcome API: shows guest landing unless user is already logged in.
@auth_bp.route("/welcome")
def portal_intro():
    return eldritch_redirect_if_authenticated() or render_template("auth/portal_intro.html")


#-------
# Utility helper: redirect logged-in users straight to index.
def eldritch_redirect_if_authenticated():
    return redirect(url_for("index")) if current_user.is_authenticated else None



#-------
# Utility helper: blocks blacklisted accounts; returns True when blocked.
def spellbound_blacklisted_login(user: User) -> bool:
    blocked = (
        (user.role == "company" and bool(user.company and user.company.blacklisted))
        or (user.role == "student" and bool(user.student and user.student.blacklisted))
    )
    flash(
        "Company account is blacklisted." if user.role == "company" else "Student account is blacklisted.",
        "danger",
    ) if blocked else None
    return blocked



#-------
# Utility helper: required-fields validator using lambda vibe.
arcanehire_validate_registration_fields = lambda *values: all(values)


#-------
# Utility helper: creates a user object with hashed password.
def mysticplacements_create_user(username: str, password: str, role: str) -> User:
    return User(username=username, password=generate_password_hash(password), role=role)


#-------
# Login API: validates creds, checks blacklist, then logs in.
@auth_bp.route("/login", methods=["GET", "POST"])
def arcane_login():
    redirect_response = eldritch_redirect_if_authenticated()
    if redirect_response:
        return redirect_response

    if request.method == "POST":
        username = sanitize_arcane_text(request.form.get("username", ""), 80)
        password = request.form.get("password", "")

        user = User.query.filter_by(username=username).first()
        if user and check_password_hash(user.password, password):
            return (
                redirect(url_for("auth.arcane_login"))
                if spellbound_blacklisted_login(user)
                else (login_user(user), flash("Welcome back.", "success"), redirect(url_for("index")))[2]
            )

        flash("Invalid username or password.", "danger")

    return render_template("auth/login.html")


#-------
# Logout API: ends session and kicks user to login.
@auth_bp.route("/logout")
@login_required
def arcane_logout():
    return (logout_user(), flash("You are now logged out.", "info"), redirect(url_for("auth.arcane_login")))[2]


#-------
# Student signup API: validates payload and creates student profile.
@auth_bp.route("/register/student", methods=["GET", "POST"])
def runic_register_student():
    redirect_response = eldritch_redirect_if_authenticated()
    if redirect_response:
        return redirect_response

    if request.method == "POST":
        username = sanitize_arcane_text(request.form.get("username", ""), 80)
        password = request.form.get("password", "")
        name = sanitize_arcane_text(request.form.get("name", ""), 120)
        dept = sanitize_arcane_text(request.form.get("dept", ""), 120)
        number = sanitize_arcane_text(request.form.get("number", ""), 12)

        if not arcanehire_validate_registration_fields(username, password, name, dept, number):
            return (flash("All fields are required.", "warning"), render_template("auth/register_student.html"))[1]

        if len(password) < 6:
            return (
                flash("Password must be at least 6 characters.", "warning"),
                render_template("auth/register_student.html"),
            )[1]

        user = mysticplacements_create_user(username=username, password=password, role="student")
        student = Student(user=user, name=name, dept=dept, number=number)
        db.session.add_all([user, student])

        try:
            db.session.commit()
            return (flash("Student account created. Please sign in.", "success"), redirect(url_for("auth.arcane_login")))[1]
        except IntegrityError:
            return (db.session.rollback(), flash("Username already exists. Choose another.", "danger"), render_template("auth/register_student.html"))[2]

    return render_template("auth/register_student.html")


#-------
# Company signup API: validates payload and creates pending company account.
@auth_bp.route("/register/company", methods=["GET", "POST"])
def wizardworks_register_company():
    redirect_response = eldritch_redirect_if_authenticated()
    if redirect_response:
        return redirect_response

    if request.method == "POST":
        username = sanitize_arcane_text(request.form.get("username", ""), 80)
        password = request.form.get("password", "")
        name = sanitize_arcane_text(request.form.get("name", ""), 120)

        if not arcanehire_validate_registration_fields(username, password, name):
            return (flash("All fields are required.", "warning"), render_template("auth/register_company.html"))[1]

        if len(password) < 6:
            return (
                flash("Password must be at least 6 characters.", "warning"),
                render_template("auth/register_company.html"),
            )[1]

        user = mysticplacements_create_user(username=username, password=password, role="company")
        company = Company(user=user, name=name, approved=False)
        db.session.add_all([user, company])

        try:
            db.session.commit()
            return (
                flash("Company account submitted. Approval is pending.", "success"),
                redirect(url_for("auth.arcane_login")),
            )[1]
        except IntegrityError:
            return (
                db.session.rollback(),
                flash("Username or company name already exists.", "danger"),
                render_template("auth/register_company.html"),
            )[2]

    return render_template("auth/register_company.html")
