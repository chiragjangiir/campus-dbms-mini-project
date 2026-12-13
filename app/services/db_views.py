"""SQL View management for SQLite and MySQL."""

from __future__ import annotations

from sqlalchemy import text

from app.extensions import db

VIEW_DEFINITIONS = {
    "v_student_attendance_summary": """
        CREATE VIEW v_student_attendance_summary AS
        SELECT
            s.id AS student_id,
            s.roll_number,
            s.first_name || ' ' || s.last_name AS student_name,
            d.code AS department_code,
            c.code AS course_code,
            c.title AS course_title,
            co.section,
            sem.code AS semester_code,
            COUNT(a.id) AS total_classes,
            SUM(CASE WHEN a.status IN ('present', 'late', 'excused') THEN 1 ELSE 0 END) AS attended_classes,
            ROUND(
                CASE WHEN COUNT(a.id) = 0 THEN 100.0
                     ELSE (SUM(CASE WHEN a.status IN ('present', 'late', 'excused') THEN 1.0 ELSE 0.0 END) * 100.0) / COUNT(a.id)
                END,
                2
            ) AS attendance_percentage
        FROM students s
        JOIN departments d ON d.id = s.department_id
        JOIN enrollments e ON e.student_id = s.id AND e.status = 'enrolled'
        JOIN course_offerings co ON co.id = e.offering_id
        JOIN courses c ON c.id = co.course_id
        JOIN semesters sem ON sem.id = co.semester_id
        LEFT JOIN attendance a ON a.enrollment_id = e.id
        GROUP BY s.id, s.roll_number, s.first_name, s.last_name, d.code, c.code, c.title, co.section, sem.code
    """,
    "v_course_enrollment_stats": """
        CREATE VIEW v_course_enrollment_stats AS
        SELECT
            co.id AS offering_id,
            c.code AS course_code,
            c.title AS course_title,
            d.code AS department_code,
            sem.code AS semester_code,
            co.section,
            f.first_name || ' ' || f.last_name AS faculty_name,
            co.max_capacity,
            COUNT(e.id) AS enrolled_count
        FROM course_offerings co
        JOIN courses c ON c.id = co.course_id
        JOIN departments d ON d.id = c.department_id
        JOIN semesters sem ON sem.id = co.semester_id
        JOIN faculty f ON f.id = co.faculty_id
        LEFT JOIN enrollments e ON e.offering_id = co.id AND e.status = 'enrolled'
        GROUP BY co.id, c.code, c.title, d.code, sem.code, co.section, f.first_name, f.last_name, co.max_capacity
    """,
    "v_student_exam_results": """
        CREATE VIEW v_student_exam_results AS
        SELECT
            s.id AS student_id,
            s.roll_number,
            s.first_name || ' ' || s.last_name AS student_name,
            ex.name AS examination_name,
            c.code AS course_code,
            c.title AS course_title,
            a.title AS assessment_title,
            m.marks_obtained,
            a.max_marks,
            a.passing_marks,
            m.grade,
            ROUND((m.marks_obtained * 100.0) / a.max_marks, 2) AS percentage
        FROM marks m
        JOIN students s ON s.id = m.student_id
        JOIN assessments a ON a.id = m.assessment_id
        JOIN examinations ex ON ex.id = a.examination_id
        JOIN course_offerings co ON co.id = a.offering_id
        JOIN courses c ON c.id = co.course_id
    """,
}

# MySQL uses CONCAT() instead of || for string concatenation unless PIPES_AS_CONCAT is set.
MYSQL_VIEW_OVERRIDES = {
    "v_student_attendance_summary": VIEW_DEFINITIONS["v_student_attendance_summary"].replace(
        "s.first_name || ' ' || s.last_name",
        "CONCAT(s.first_name, ' ', s.last_name)",
    ),
    "v_course_enrollment_stats": VIEW_DEFINITIONS["v_course_enrollment_stats"].replace(
        "f.first_name || ' ' || f.last_name",
        "CONCAT(f.first_name, ' ', f.last_name)",
    ),
    "v_student_exam_results": VIEW_DEFINITIONS["v_student_exam_results"].replace(
        "s.first_name || ' ' || s.last_name",
        "CONCAT(s.first_name, ' ', s.last_name)",
    ),
}


def sync_database_views() -> None:
    """Create or replace SQL views using dialect-appropriate syntax."""
    dialect = db.engine.dialect.name
    definitions = MYSQL_VIEW_OVERRIDES if dialect == "mysql" else VIEW_DEFINITIONS
    for view_name, create_sql in definitions.items():
        db.session.execute(text(f"DROP VIEW IF EXISTS {view_name}"))
        db.session.execute(text(create_sql))
    db.session.commit()
