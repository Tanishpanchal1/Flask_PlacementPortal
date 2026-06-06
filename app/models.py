from datetime import datetime

from flask_login import UserMixin

from app.extensions import db


class User(UserMixin, db.Model):
    """Account identity table: one row per login with role-based access flavor."""
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    password = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, index=True)

    student = db.relationship("Student", back_populates="user", uselist=False, cascade="all, delete-orphan")
    company = db.relationship("Company", back_populates="user", uselist=False, cascade="all, delete-orphan")


class Student(db.Model):
    """Student profile table with academic info, resume path, and moderation state."""
    __tablename__ = "students"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    name = db.Column(db.String(120), nullable=False, index=True)
    dept = db.Column(db.String(120), nullable=False)
    resume = db.Column(db.String(255), nullable=True)
    blacklisted = db.Column(db.Boolean, default=False, nullable=False)
    number = db.Column(db.String(12), nullable=False)

    user = db.relationship("User", back_populates="student")
    applications = db.relationship("Application", back_populates="student", cascade="all, delete-orphan")


class Company(db.Model):
    """Company profile table tracking approval + blacklist status for recruiting access."""
    __tablename__ = "companies"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    name = db.Column(db.String(120), nullable=False, unique=True, index=True)
    approved = db.Column(db.Boolean, default=False, nullable=False)
    blacklisted = db.Column(db.Boolean, default=False, nullable=False)

    user = db.relationship("User", back_populates="company")
    drives = db.relationship("Drive", back_populates="company", cascade="all, delete-orphan")


class Drive(db.Model):
    """Placement drive table: each job drive posted by an approved company lives here."""
    __tablename__ = "drives"

    id = db.Column(db.Integer, primary_key=True)
    company_id = db.Column(db.Integer, db.ForeignKey("companies.id", ondelete="CASCADE"), nullable=False, index=True)
    title = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text, nullable=False)
    eligibility = db.Column(db.String(255), nullable=False)
    deadline = db.Column(db.Date, nullable=False, index=True)
    status = db.Column(db.String(20), nullable=False, default="pending", index=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    company = db.relationship("Company", back_populates="drives")
    applications = db.relationship("Application", back_populates="drive", cascade="all, delete-orphan")


class Application(db.Model):
    """Application table linking students to drives with status + timestamp history."""
    __tablename__ = "applications"
    __table_args__ = (
        db.UniqueConstraint("student_id", "drive_id", name="uq_student_drive"),
    )

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    drive_id = db.Column(db.Integer, db.ForeignKey("drives.id", ondelete="CASCADE"), nullable=False, index=True)
    status = db.Column(db.String(20), nullable=False, default="Applied")
    date = db.Column(db.DateTime, nullable=False, default=datetime.now(), index=True)

    student = db.relationship("Student", back_populates="applications")
    drive = db.relationship("Drive", back_populates="applications")
