# Viva Questions & Practical Answers (`VIVA_QUESTIONS.md`)

1. **Q: Why did you separate `User`, `Student`, and `Faculty` instead of putting everyone in one table?**
   - **A:** Authentication attributes (`username`, `password_hash`, `role_id`, `is_active`) apply to all users, while `roll_number` and `program_id` only apply to students, and `employee_code` and `designation` only apply to faculty. Separating them avoids NULL-heavy columns and satisfies 3NF.

2. **Q: How does CampusDB prevent duplicate student enrollments in the same course?**
   - **A:** `enrollments` defines a composite `UNIQUE(student_id, offering_id)` constraint (`uq_enrollment_student_offering`). Even if two requests race, the database raises `IntegrityError`, which the route catches and rolls back.

3. **Q: Why does SQLite need `PRAGMA foreign_keys=ON`?**
   - **A:** Unlike MySQL InnoDB, SQLite disables foreign key enforcement by default for backward compatibility. CampusDB executes `PRAGMA foreign_keys=ON;` on every SQLite connection via a SQLAlchemy `connect` event listener in `app/extensions.py`.

4. **Q: What is the difference between `WHERE` and `HAVING` in your attendance shortage query?**
   - **A:** `WHERE` filters individual rows *before* `GROUP BY` (e.g., `e.status = 'enrolled'`). `HAVING` filters grouped rows *after* aggregate functions (`COUNT`, `SUM`) are computed (e.g., `HAVING pct < 75.0`).

5. **Q: Why do you use `LEFT JOIN` instead of `INNER JOIN` in the course enrollment report?**
   - **A:** `LEFT JOIN` preserves `course_offerings` that currently have 0 enrolled students so administrators can spot empty sections. An `INNER JOIN` would hide them.

6. **Q: How are database transactions and rollbacks used?**
   - **A:** When creating a student (`app/students/routes.py`), both the `User` row and `Student` row are added in a single transaction. If any validation or constraint fails, `db.session.rollback()` undoes the partial `User` insert so no orphan login account is left behind.

7. **Q: How does timetable conflict detection work?**
   - **A:** Before inserting a `Timetable` slot, `detect_timetable_conflicts()` queries overlapping intervals (`existing.start_time < new_end AND existing.end_time > new_start`) on the same `day_of_week` and rejects any clash on `classroom_id`, `faculty_id`, or `offering_id`.

8. **Q: How are passwords secured?**
   - **A:** Passwords are hashed with per-user salts using `werkzeug.security.generate_password_hash` and verified with `check_password_hash`. Plaintext passwords are never stored or logged in `audit_logs`.

9. **Q: What is a SQL View and why did you create three of them?**
   - **A:** A View is a saved virtual table defined by a `SELECT` query (`v_student_attendance_summary`, `v_course_enrollment_stats`, `v_student_exam_results`). It simplifies complex multi-table joins for reporting and abstracts dialect differences (`||` vs `CONCAT`).

10. **Q: How do you inspect whether an index is used?**
    - **A:** Using `EXPLAIN QUERY PLAN` in SQLite (or `EXPLAIN` in MySQL), demonstrated live in the SQL Concepts Explorer (`/reports/sql-explorer`).
