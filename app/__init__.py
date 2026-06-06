import os

from flask import Flask, redirect, url_for
from flask_login import current_user
from werkzeug.security import generate_password_hash

from app.config import build_config
from app.extensions import csrf, db, login_manager
from app.models import User


def create_app() -> Flask:
    """Main app factory: spins up the Flask universe and wires the whole squad together."""
    base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    app = Flask(
        __name__,
        instance_relative_config=True,
        template_folder=os.path.join(base_dir, "templates"),
        static_folder=os.path.join(base_dir, "static"),
        static_url_path="/static",
    )

    os.makedirs(app.instance_path, exist_ok=True)

    configure_app(app, base_dir)
    initialize_extensions(app)
    register_blueprints(app)
    register_error_handlers(app)

    with app.app_context():
        db.create_all()
        ensure_admin_user()

    @app.route("/")
    def index():
        # Tiny traffic cop moment: send each role to their own vibe zone.
        if not current_user.is_authenticated:
            return redirect(url_for("auth.portal_intro"))

        if current_user.role == "admin":
            return redirect(url_for("admin.arcane_dashboard"))

        if current_user.role == "company":
            return redirect(url_for("company.wizard_dashboard"))

        return redirect(url_for("student.eldritch_dashboard"))

    return app


def configure_app(app: Flask, base_dir: str) -> None:
    """Loads core config so the app has secure keys, DB access, and upload limits locked in."""
    app.config.from_mapping(build_config(base_dir))


def initialize_extensions(app: Flask) -> None:
    """Bootstraps Flask extensions (DB, login manager, CSRF) like a clean startup checklist."""
    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)
    login_manager.login_view = "auth.arcane_login"
    login_manager.login_message_category = "warning"


def register_blueprints(app: Flask) -> None:
    """Registers feature modules so each route group gets plugged into the app."""
    from app.routes.admin import admin_bp
    from app.routes.auth import auth_bp
    from app.routes.company import company_bp
    from app.routes.student import student_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp, url_prefix="/admin")
    app.register_blueprint(company_bp, url_prefix="/company")
    app.register_blueprint(student_bp, url_prefix="/student")


def register_error_handlers(app: Flask) -> None:
    """Adds fallback handlers so forbidden/missing routes fail gracefully."""

    @app.errorhandler(403)
    def forbidden(_):
        # Security wall: user hit a place they are not allowed to access.
        return "Forbidden", 403

    @app.errorhandler(404)
    def not_found(_):
        # Lost-in-the-sauce route catcher.
        return "Not Found", 404


@login_manager.user_loader
def load_user(user_id):
    """Rehydrates the logged-in user from session ID for each request."""
    return db.session.get(User, int(user_id))


def ensure_admin_user() -> None:
    """Auto-seeds a default admin account so the portal is never locked out on first boot."""
    admin_user = User.query.filter_by(role="admin").first()
    if admin_user:
        return

    username = os.environ.get("ADMIN_USERNAME", "admin")
    password = os.environ.get("ADMIN_PASSWORD", "admin123")

    admin = User(
        username=username,
        password=generate_password_hash(password),
        role="admin",
    )
    db.session.add(admin)
    db.session.commit()
