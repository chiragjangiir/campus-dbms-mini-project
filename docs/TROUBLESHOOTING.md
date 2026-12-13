# Troubleshooting Guide (`TROUBLESHOOTING.md`)

## 1. `ModuleNotFoundError: No module named 'flask'`
Ensure your virtual environment is activated before running commands:
- macOS/Linux: `source .venv/bin/activate`
- Windows: `.\.venv\Scripts\Activate.ps1`

## 2. `sqlite3.OperationalError: no such table` or missing views
Run `python scripts/init_db.py` (or `python scripts/seed_data.py`) to create all 17 tables and 3 SQL views.

## 3. Port `5050` already in use
Run on a different port:
```bash
PORT=5051 python run.py
```

## 4. Foreign Key errors when deleting a Department or Course
CampusDB uses `ON DELETE RESTRICT` on catalog tables (`departments`, `courses`, `semesters`, `classrooms`). This is intentional referential integrity: you cannot delete a department that still has enrolled students or active courses.

## 5. `Duplicate enrollment blocked` or `Attendance already recorded`
These messages confirm that CampusDB's `UNIQUE` constraints (`uq_enrollment_student_offering` and `uq_attendance_enrollment_date`) are actively protecting data integrity.
