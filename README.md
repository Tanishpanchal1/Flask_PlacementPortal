# ArcaneHire

A production-ready Flask + SQLite hiring portal themed around:
- SorceryStack admin control
- WizardWorks recruiters
- RunicRecruit candidates

## Features
- Secure authentication with `flask_login`
- WizardWorks and MysticPlacements approval workflow
- RunicRecruit ManaMatch submissions with duplicate prevention
- Role-based dashboards and management
- Blacklist support for RunicRecruit/WizardWorks accounts
- Status filtering on WizardWorks and RunicRecruit ManaMatch views
- MysticPlacements status filtering for SorceryStack pipeline management
- CSRF protection and password hashing
- Resume upload (pdf/doc/docx)
- Responsive Bootstrap 5 UI with lightweight animations

## Tech Stack
- Python 3
- Flask (Blueprint architecture)
- SQLAlchemy ORM + SQLite
- Jinja2 templates
- Bootstrap 5 + vanilla JavaScript

## Project Structure
```text
placement_portal/
├── app/
│   ├── __init__.py
│   ├── config.py
│   ├── extensions.py
│   ├── models.py
│   ├── utils.py
│   └── routes/
│       ├── auth.py
│       ├── admin.py
│       ├── company.py
│       └── student.py
├── templates/
│   ├── base.html
│   ├── auth/
│   ├── admin/
│   ├── company/
│   └── student/
├── static/
│   ├── css/
│   ├── js/
│   └── uploads/resumes/
├── run.py
├── wsgi.py
└── requirements.txt
```

## Setup
1. Create and activate virtual environment:
```bash
python3 -m venv .venv
source .venv/bin/activate
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Run application (dev):
```bash
python run.py
```

4. Open in browser:
```text
http://127.0.0.1:5000
```

By default, a local SQLite database is created under the `instance/` directory.
For production, set `DATABASE_URL` to a Postgres connection string.

## Default Admin Credentials
- Username: `admin`
- Password: `admin123`

You can override these via environment variables:
- `ADMIN_USERNAME`
- `ADMIN_PASSWORD`

## Core Workflows
- WizardWorks: Register -> Wait for SorceryStack approval -> Enter Eldritch Portal -> Conjure MysticPlacement -> Track ManaMatch Scrolls
- RunicRecruit: Register -> Enter Eldritch Portal -> View approved MysticPlacements -> Cast ManaMatch -> Track Alchemy Careers history
- SorceryStack: Enter Eldritch Portal -> Approve WizardWorks/MysticPlacements -> Manage all ArcaneHire records

## Security Notes
- Passwords are hashed using `werkzeug.security`
- CSRF protection for all POST forms
- Role-based route access control
- Input sanitization on server side
- Unique DB constraint prevents duplicate applications

## Optional Production Hardening
- Set a strong `SECRET_KEY`
- Set `DATABASE_URL` (Postgres) in production
- Run with Gunicorn behind a reverse proxy
- Add logging and monitoring
- Add stricter CSP and security headers

## Gunicorn Entry
```bash
gunicorn wsgi:app
```

## PythonAnywhere Deployment
1. Create a Python 3.11+ virtualenv and install `requirements.txt`.
2. Upload or clone the project into your PythonAnywhere home directory.
3. In the PythonAnywhere Web tab, point the WSGI file at this project and import `application` from `wsgi.py`.
4. Use `wsgi.application` as the WSGI callable, or `from wsgi import application` in the file PythonAnywhere generates.
5. Set environment variables in the Web tab:
	- `SECRET_KEY` to a strong random value
	- `DATABASE_URL` left unset to use the local `instance/database.db` SQLite file, or set to a PythonAnywhere MySQL/Postgres URL if you prefer
	- `ADMIN_USERNAME` and `ADMIN_PASSWORD` if you want to override the default admin account
6. Map `/static/` to the project `static/` directory in the Static Files section.

For PythonAnywhere, the important part is that `wsgi.py` exports both `app` and `application`, so the platform can discover the Flask app without extra glue.
