"""Reports, analytics, CSV exports, and read-only SQL Concepts Explorer."""

from __future__ import annotations

import csv
import io

from flask import Blueprint, Response, render_template, request
from sqlalchemy import case, func, text

from app.extensions import db
from app.models.academic import Course, CourseOffering, Department
from app.models.operations import Assessment, Attendance, Enrollment, Examination, Marks
from app.models.people import Faculty, Student
from app.services.audit import log_audit
from app.services.security import faculty_or_admin_required

reports_bp = Blueprint("reports", __name__, url_prefix="/reports")

CURATED_SQL_DEMOS = {
    "inner_join_students": {
        "title": "1. INNER JOIN — Active Students with Department & Program",
        "concept": "INNER JOIN across normalized tables",
        "sql": (
            "SELECT s.roll_number, s.first_name, s.last_name, d.code AS dept, p.code AS program, s.current_semester\n"
            "FROM students s\n"
            "INNER JOIN departments d ON d.id = s.department_id\n"
            "INNER JOIN programs p ON p.id = s.program_id\n"
            "WHERE s.status = 'active'\n"
            "ORDER BY d.code, s.roll_number;"
        ),
    },
    "left_join_enrollments": {
        "title": "2. LEFT JOIN + GROUP BY — Course Enrollment Capacity",
        "concept": "LEFT JOIN preserves offerings with 0 enrollments",
        "sql": (
            "SELECT c.code AS course_code, c.title, co.section, COUNT(e.id) AS enrolled, co.max_capacity\n"
            "FROM course_offerings co\n"
            "INNER JOIN courses c ON c.id = co.course_id\n"
            "LEFT JOIN enrollments e ON e.offering_id = co.id AND e.status = 'enrolled'\n"
            "GROUP BY co.id, c.code, c.title, co.section, co.max_capacity\n"
            "ORDER BY enrolled DESC, c.code;"
        ),
    },
    "group_by_having_shortage": {
        "title": "3. GROUP BY + HAVING — Attendance Shortage (< 75%)",
        "concept": "HAVING filters grouped aggregate results",
        "sql": (
            "SELECT s.roll_number, c.code AS course, COUNT(a.id) AS total_classes,\n"
            "       SUM(CASE WHEN a.status IN ('present','late','excused') THEN 1 ELSE 0 END) AS attended,\n"
            "       ROUND((SUM(CASE WHEN a.status IN ('present','late','excused') THEN 1.0 ELSE 0.0 END) * 100.0) / COUNT(a.id), 2) AS pct\n"
            "FROM students s\n"
            "JOIN enrollments e ON e.student_id = s.id\n"
            "JOIN course_offerings co ON co.id = e.offering_id\n"
            "JOIN courses c ON c.id = co.course_id\n"
            "JOIN attendance a ON a.enrollment_id = e.id\n"
            "GROUP BY s.id, s.roll_number, c.code\n"
            "HAVING COUNT(a.id) > 0 AND pct < 75.0\n"
            "ORDER BY pct ASC;"
        ),
    },
    "correlated_subquery_top_scorers": {
        "title": "4. Correlated Subquery — Above-Average Assessment Scorers",
        "concept": "Inner query references outer assessment_id",
        "sql": (
            "SELECT s.roll_number, s.first_name, a.title AS assessment, m.marks_obtained, a.max_marks\n"
            "FROM marks m\n"
            "JOIN students s ON s.id = m.student_id\n"
            "JOIN assessments a ON a.id = m.assessment_id\n"
            "WHERE m.marks_obtained > (\n"
            "    SELECT AVG(m2.marks_obtained) FROM marks m2 WHERE m2.assessment_id = m.assessment_id\n"
            ")\n"
            "ORDER BY m.marks_obtained DESC;"
        ),
    },
    "sql_view_enrollment": {
        "title": "5. SQL View — v_course_enrollment_stats",
        "concept": "Stored database view encapsulating multi-table joins",
        "sql": "SELECT * FROM v_course_enrollment_stats ORDER BY enrolled_count DESC;",
    },
    "explain_query_plan": {
        "title": "6. Query Optimization — EXPLAIN QUERY PLAN (Indexed Lookup)",
        "concept": "Inspects index scan vs full table scan",
        "sql": "EXPLAIN QUERY PLAN SELECT id, roll_number, first_name FROM students WHERE roll_number = '24CSE1001';",
    },
}


@reports_bp.route("/")
@faculty_or_admin_required
def index():
    """Academic analytics and reporting dashboard backed by real SQL aggregations."""
    total_students = Student.query.filter_by(status="active").count()
    total_faculty = Faculty.query.filter_by(is_active=True).count()
    total_courses = Course.query.filter_by(is_active=True).count()

    dept_stats = (
        db.session.query(
            Department.code,
            Department.name,
            func.count(func.distinct(Student.id)).label("student_count"),
            func.count(func.distinct(Faculty.id)).label("faculty_count"),
            func.count(func.distinct(Course.id)).label("course_count"),
        )
        .outerjoin(Student, (Student.department_id == Department.id) & (Student.status == "active"))
        .outerjoin(Faculty, (Faculty.department_id == Department.id) & (Faculty.is_active.is_(True)))
        .outerjoin(Course, (Course.department_id == Department.id) & (Course.is_active.is_(True)))
        .group_by(Department.id, Department.code, Department.name)
        .order_by(Department.code)
        .all()
    )

    course_enrollments = (
        db.session.query(
            Course.code,
            Course.title,
            CourseOffering.section,
            Faculty.first_name,
            Faculty.last_name,
            CourseOffering.max_capacity,
            func.count(Enrollment.id).label("enrolled_count"),
        )
        .join(Course, Course.id == CourseOffering.course_id)
        .join(Faculty, Faculty.id == CourseOffering.faculty_id)
        .outerjoin(Enrollment, (Enrollment.offering_id == CourseOffering.id) & (Enrollment.status == "enrolled"))
        .group_by(
            CourseOffering.id,
            Course.code,
            Course.title,
            CourseOffering.section,
            Faculty.first_name,
            Faculty.last_name,
            CourseOffering.max_capacity,
        )
        .order_by(func.count(Enrollment.id).desc(), Course.code.asc())
        .all()
    )

    exam_performance = (
        db.session.query(
            Examination.name,
            Course.code,
            Assessment.title,
            Assessment.max_marks,
            func.count(Marks.id).label("graded_count"),
            func.round(func.avg(Marks.marks_obtained), 2).label("avg_marks"),
            func.min(Marks.marks_obtained).label("min_marks"),
            func.max(Marks.marks_obtained).label("max_marks"),
            func.sum(case((Marks.marks_obtained >= Assessment.passing_marks, 1), else_=0)).label("pass_count"),
        )
        .join(Examination, Examination.id == Assessment.examination_id)
        .join(CourseOffering, CourseOffering.id == Assessment.offering_id)
        .join(Course, Course.id == CourseOffering.course_id)
        .outerjoin(Marks, Marks.assessment_id == Assessment.id)
        .group_by(Assessment.id, Examination.name, Course.code, Assessment.title, Assessment.max_marks)
        .order_by(Examination.name, Course.code)
        .all()
    )

    faculty_stats = (
        db.session.query(
            Faculty.employee_code,
            Faculty.first_name,
            Faculty.last_name,
            Department.code.label("dept_code"),
            func.count(func.distinct(CourseOffering.id)).label("offering_count"),
            func.count(func.distinct(Enrollment.student_id)).label("student_reach"),
        )
        .join(Department, Department.id == Faculty.department_id)
        .outerjoin(CourseOffering, CourseOffering.faculty_id == Faculty.id)
        .outerjoin(Enrollment, (Enrollment.offering_id == CourseOffering.id) & (Enrollment.status == "enrolled"))
        .group_by(Faculty.id, Faculty.employee_code, Faculty.first_name, Faculty.last_name, Department.code)
        .order_by(func.count(func.distinct(CourseOffering.id)).desc())
        .all()
    )

    return render_template(
        "reports/index.html",
        total_students=total_students,
        total_faculty=total_faculty,
        total_courses=total_courses,
        dept_stats=dept_stats,
        course_enrollments=course_enrollments,
        exam_performance=exam_performance,
        faculty_stats=faculty_stats,
    )


@reports_bp.route("/exam-results.csv")
@faculty_or_admin_required
def export_exam_csv():
    """Export examination marks and grades as CSV."""
    rows = (
        db.session.query(
            Student.roll_number,
            Student.first_name,
            Student.last_name,
            Examination.name,
            Course.code,
            Assessment.title,
            Marks.marks_obtained,
            Assessment.max_marks,
            Marks.grade,
        )
        .join(Student, Student.id == Marks.student_id)
        .join(Assessment, Assessment.id == Marks.assessment_id)
        .join(Examination, Examination.id == Assessment.examination_id)
        .join(CourseOffering, CourseOffering.id == Assessment.offering_id)
        .join(Course, Course.id == CourseOffering.course_id)
        .order_by(Examination.name, Course.code, Student.roll_number)
        .all()
    )

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["Roll Number", "Student Name", "Examination", "Course", "Assessment", "Marks", "Max Marks", "Grade"])
    for roll, fn, ln, ex_name, code, title, score, max_m, grade in rows:
        writer.writerow([roll, f"{fn} {ln}", ex_name, code, title, score, max_m, grade])

    log_audit("EXPORT", "Marks", None, f"Exported {len(rows)} examination marks rows.", commit=True)
    return Response(
        buf.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=campusdb_exam_results.csv"},
    )


@reports_bp.route("/sql-explorer")
@faculty_or_admin_required
def sql_explorer():
    """Interactive read-only DBMS SQL Concepts Explorer for viva & demonstration."""
    demo_key = request.args.get("demo", "inner_join_students")
    if demo_key not in CURATED_SQL_DEMOS:
        demo_key = "inner_join_students"

    selected_demo = CURATED_SQL_DEMOS[demo_key]
    sql_text = selected_demo["sql"]
    columns: list[str] = []
    rows: list[tuple] = []
    error_msg: str | None = None

    try:
        # MySQL uses EXPLAIN instead of SQLite's EXPLAIN QUERY PLAN
        exec_sql = sql_text
        if db.engine.dialect.name == "mysql" and sql_text.upper().startswith("EXPLAIN QUERY PLAN"):
            exec_sql = sql_text.replace("EXPLAIN QUERY PLAN", "EXPLAIN", 1)

        result = db.session.execute(text(exec_sql))
        columns = list(result.keys())
        rows = [tuple(r) for r in result.fetchall()]
    except Exception as exc:
        error_msg = str(exc)

    return render_template(
        "reports/sql_explorer.html",
        demos=CURATED_SQL_DEMOS,
        demo_key=demo_key,
        selected_demo=selected_demo,
        columns=columns,
        rows=rows,
        error_msg=error_msg,
    )
