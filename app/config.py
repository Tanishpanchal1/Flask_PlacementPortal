import os


def normalize_database_url(raw_url: str) -> str:
    if not raw_url:
        return ""
    if raw_url.startswith("postgres://"):
        return raw_url.replace("postgres://", "postgresql+psycopg2://", 1)
    if raw_url.startswith("postgresql://"):
        return raw_url.replace("postgresql://", "postgresql+psycopg2://", 1)
    return raw_url


def build_config(base_dir: str) -> dict:
    database_url = os.environ.get("DATABASE_URL", "")
    database_uri = (
        normalize_database_url(database_url)
        if database_url
        else f"sqlite:///{os.path.join(base_dir, 'instance', 'database.db')}"
    )
    return {
        "SECRET_KEY": os.environ.get("SECRET_KEY", "dev-secret-change-this"),
        "SQLALCHEMY_DATABASE_URI": database_uri,
        "SQLALCHEMY_TRACK_MODIFICATIONS": False,
        "SQLALCHEMY_ENGINE_OPTIONS": {"pool_pre_ping": True},
        "UPLOAD_FOLDER": os.path.join(base_dir, "static", "uploads", "resumes"),
        "MAX_CONTENT_LENGTH": 5 * 1024 * 1024,
    }
