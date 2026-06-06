from flask_login import LoginManager
from flask_sqlalchemy import SQLAlchemy
from flask_wtf import CSRFProtect


# Shared extension singletons: initialized once, attached inside create_app().
db = SQLAlchemy()
login_manager = LoginManager()
csrf = CSRFProtect()
