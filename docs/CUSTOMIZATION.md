# Customization Guide (`CUSTOMIZATION.md`)

## 1. Grading Scale
Edit `GRADING_SCALE` in `app/services/grading.py` to adjust percentage thresholds, letter grades, or 10-point grade points.

## 2. Attendance Thresholds
In `app/config.py`, adjust:
- `ATTENDANCE_SHORTAGE_THRESHOLD = 75.0`
- `ATTENDANCE_WARNING_THRESHOLD = 80.0`

## 3. Switching from SQLite to MySQL
Set `DB_ENGINE=mysql` and the `MYSQL_*` variables in `.env`. Create the empty database in MySQL (`CREATE DATABASE campusdb CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;`), then run `flask db upgrade` and `python scripts/seed_data.py`.

## 4. UI Styling & Tokens
All colors, typography, and spacing tokens are defined in `app/static/css/campusdb.css` under `:root`. See `DESIGN.md` for the Swiss Academic Registry design system.
