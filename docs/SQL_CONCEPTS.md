# SQL Concepts & Dialect Differences (`SQL_CONCEPTS.md`)

CampusDB demonstrates practical relational database concepts both in `sql_demos/` and interactively at `/reports/sql-explorer`.

## Demonstrated SQL Concepts

1. **`INNER JOIN` (`sql_demos/01_joins_and_aggregations.sql`):** Combines `students`, `departments`, and `programs` using foreign keys to produce a unified active student directory.
2. **`LEFT JOIN` (`sql_demos/01_joins_and_aggregations.sql`):** Lists all `course_offerings` alongside their enrolled student count, preserving offerings with 0 enrollments.
3. **`GROUP BY` + `HAVING`:** Aggregates daily `attendance` rows per student and course, then uses `HAVING` to filter only groups with `< 75%` attendance.
4. **Aggregate Functions (`COUNT`, `SUM`, `AVG`, `MIN`, `MAX`):** Computes assessment statistics and department distributions in `app/reports/routes.py`.
5. **Correlated Subqueries (`sql_demos/02_subqueries_and_views.sql`):** Identifies students scoring strictly above the average marks of their specific assessment.
6. **SQL Views (`app/services/db_views.py`):**
   - `v_student_attendance_summary`
   - `v_course_enrollment_stats`
   - `v_student_exam_results`
7. **Transactions & Rollback (`sql_demos/03_transactions_and_constraints.sql`):** Demonstrates atomic multi-step writes where any constraint violation triggers `ROLLBACK`.
8. **Query Optimization (`EXPLAIN QUERY PLAN`):** Inspects index usage on `students.roll_number` and `students(department_id, status)`.

## SQLite vs. MySQL Differences

| Feature | SQLite (Default) | MySQL 8.0+ (Optional) |
|---|---|---|
| **Foreign Keys** | Disabled by default; enabled per connection via `PRAGMA foreign_keys=ON` in `app/extensions.py`. | Enforced by default on InnoDB tables. |
| **String Concatenation** | Uses `||` (e.g., `first_name || ' ' || last_name`). | Uses `CONCAT(first_name, ' ', last_name)` (handled automatically in `db_views.py`). |
| **Query Plan Inspection** | `EXPLAIN QUERY PLAN SELECT ...` | `EXPLAIN SELECT ...` |
| **Concurrency** | File-level locking; best for local dev and single-user demos. | Row-level locking (InnoDB); suited for concurrent multi-user workloads. |
| **Boolean Type** | Stored as `INTEGER` (`0`/`1`). | Stored as `TINYINT(1)`. |
