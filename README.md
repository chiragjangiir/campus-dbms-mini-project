# CampusDB — Advanced Campus Academic Management System

An advanced, beginner-understandable campus academic management system demonstrating relational database design, SQL, Flask, authentication, and practical DBMS concepts.

## Overview

CampusDB is a modular Flask + SQLAlchemy academic administration system built for B.Tech CSE DBMS coursework and technical viva evaluation. It models 17 normalized relational entities with primary/foreign keys, `UNIQUE` and `CHECK` constraints, SQLite/MySQL compatibility, SQL views, atomic transactions, role-based access control, and an interactive **SQL Concepts Explorer**.

## Screenshots

| Login | Admin Dashboard |
|---|---|
| ![Login](docs/screenshots/01_login.png) | ![Admin Dashboard](docs/screenshots/02_admin_dashboard.png) |

| SQL Concepts Explorer | Mobile Dashboard (`390x844`) |
|---|---|
| ![SQL Explorer](docs/screenshots/03_sql_explorer.png) | ![Mobile Dashboard](docs/screenshots/04_mobile_dashboard.png) |

## Core Features

- **Authentication & RBAC:** Salted password hashing (Werkzeug), CSRF protection, session security, and strict role separation (`admin`, `faculty`, `student`).
- **Student & Faculty Management:** Full CRUD, search/filtering, enrollment history, attendance summary, examination results, account activation/deactivation, and CSV export.
- **Curriculum & Enrollments:** Departments, degree programs, catalog courses, semester-wise offerings, capacity checks, and database-enforced duplicate-enrollment prevention.
- **Attendance Registry:** Daily class marking, duplicate-date prevention, attendance percentage calculation, and automatic `<75%` shortage warnings.
- **Examinations & Grading:** Exam cycles, weighted assessments, strict marks validation (`0 <= marks <= max_marks`), and documented 10-point letter grade computation.
- **Timetable & Conflict Detection:** Classroom, faculty, and offering time-overlap conflict detection before scheduling.
- **Reports & SQL Concepts Explorer:** Live SQL aggregations, CSV exports, SQL views (`v_student_attendance_summary`, `v_course_enrollment_stats`, `v_student_exam_results`), and read-only SQL demonstration queries.
- **Audit Logging:** Non-sensitive trail of logins, exports, and administrative mutations.

## Technology Stack

- **Backend:** Python 3.11+, Flask 3.1, SQLAlchemy 2.0, Flask-Login, Flask-Migrate (Alembic), Flask-WTF
- **Database:** SQLite (default, with `PRAGMA foreign_keys=ON`), MySQL 8.0+ (optional via `PyMySQL`)
- **Frontend:** Bootstrap 5.3, Bootstrap Icons, HTML5, CSS3, vanilla JavaScript
- **Testing:** Pytest (`pytest-cov`)

## Architecture

```text
campus-dbms-mini-project/
├── app/
│   ├── __init__.py          # Flask app factory & error handlers
│   ├── config.py            # SQLite/MySQL & environment config
│   ├── extensions.py        # db, migrate, login_manager, csrf, SQLite FK pragma
│   ├── models/              # 17 normalized SQLAlchemy models
│   ├── services/            # Audit, grading, RBAC, SQL views
│   ├── auth/                # Login, logout, password management
│   ├── admin/               # Dashboards, user access, audit logs, semesters/rooms
│   ├── students/            # Student CRUD, profiles, CSV export
│   ├── faculty/             # Faculty CRUD, assigned courses
│   ├── courses/             # Departments, programs, courses, offerings, enrollments
│   ├── attendance/          # Daily marking, shortage alerts, CSV export
│   ├── examinations/        # Exams, assessments, marks validation, grades
│   ├── timetable/           # Schedule grid & conflict detection
│   ├── reports/             # Analytics, CSV exports, SQL Concepts Explorer
│   ├── templates/           # Jinja2 templates
│   └── static/              # CSS & JS assets
├── migrations/              # Alembic database migrations
├── sql_demos/               # Documented SQL demonstration scripts
├── scripts/                 # init_db.py, seed_data.py, reset_db.py
├── tests/                   # Pytest suite (isolated in-memory SQLite)
└── docs/                    # 14-part DBMS & engineering documentation pack
```

## Quick Installation & Run

### macOS / Linux

```bash
git clone https://github.com/chiragjangiir/campus-dbms-mini-project.git
cd campus-dbms-mini-project
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

### Windows (PowerShell)

```powershell
git clone https://github.com/chiragjangiir/campus-dbms-mini-project.git
cd campus-dbms-mini-project
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

### Initialize Database, Seed Demo Data & Start

```bash
python scripts/init_db.py
python scripts/seed_data.py --admin-password "YourLocalAdminPassword1" --demo-password "YourLocalDemoPassword1"
python run.py
```

Open `http://127.0.0.1:5050` in your browser and sign in with username `admin` (or any seeded faculty/student username such as `fac101` or `24cse1001`) and the password you supplied to `seed_data.py`.

## Testing

Run the isolated Pytest suite (uses in-memory SQLite, never touches your local `instance/` database):

```bash
pytest -v
```

## MySQL Configuration (Optional)

Update `.env`:

```env
DB_ENGINE=mysql
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=campusdb_user
MYSQL_PASSWORD=your_password
MYSQL_DATABASE=campusdb
```

Then run `flask db upgrade` and `python scripts/seed_data.py`.

## Documentation Index

- [Installation Guide](docs/INSTALLATION.md)
- [User Guide](docs/USER_GUIDE.md)
- [System Architecture](docs/ARCHITECTURE.md)
- [Database Design](docs/DATABASE_DESIGN.md)
- [ER Diagram](docs/ER_DIAGRAM.md)
- [Normalization (1NF–BCNF)](docs/NORMALIZATION.md)
- [SQL Concepts & Dialect Differences](docs/SQL_CONCEPTS.md)
- [Security Practices](docs/SECURITY.md)
- [Customization Guide](docs/CUSTOMIZATION.md)
- [Troubleshooting](docs/TROUBLESHOOTING.md)
- [Viva Questions & Answers](docs/VIVA_QUESTIONS.md)
- [B.Tech Project Report Guide](docs/PROJECT_REPORT_GUIDE.md)
- [Contributing](CONTRIBUTING.md)

## Known Limitations

- Designed for single-institution academic administration; multi-campus tenancy is out of scope.
- SQLite is the default local database; concurrent high-throughput writes should use MySQL.
- Not audited for production deployment without HTTPS, secret rotation, and WSGI server hardening (e.g., Gunicorn).

## License

MIT License — see [LICENSE](LICENSE).
