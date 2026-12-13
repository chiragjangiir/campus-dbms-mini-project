-- ============================================================================
-- CampusDB SQL Demonstration 02: Subqueries, Views, and Query Optimization
-- ============================================================================

-- 1. Correlated Subquery: Students scoring above their own course assessment average
SELECT
    s.roll_number,
    s.first_name,
    s.last_name,
    a.title AS assessment_title,
    m.marks_obtained
FROM marks m
INNER JOIN students s ON s.id = m.student_id
INNER JOIN assessments a ON a.id = m.assessment_id
WHERE m.marks_obtained > (
    SELECT AVG(m2.marks_obtained)
    FROM marks m2
    WHERE m2.assessment_id = m.assessment_id
)
ORDER BY a.title, m.marks_obtained DESC;

-- 2. Scalar Subquery in SELECT: Department summary with student & faculty counts
SELECT
    d.code,
    d.name,
    (SELECT COUNT(*) FROM students s WHERE s.department_id = d.id AND s.status = 'active') AS active_students,
    (SELECT COUNT(*) FROM faculty f WHERE f.department_id = d.id AND f.is_active = 1) AS active_faculty,
    (SELECT COUNT(*) FROM courses c WHERE c.department_id = d.id AND c.is_active = 1) AS active_courses
FROM departments d
ORDER BY d.code;

-- 3. Querying Predefined SQL Views
-- Views encapsulate complex multi-table joins and aggregations for reporting.
SELECT * FROM v_course_enrollment_stats ORDER BY enrolled_count DESC;
SELECT * FROM v_student_attendance_summary WHERE attendance_percentage < 75.0;
SELECT * FROM v_student_exam_results ORDER BY percentage DESC LIMIT 10;

-- 4. Index & Query Plan Inspection
-- SQLite syntax: EXPLAIN QUERY PLAN SELECT ...
-- MySQL equivalent: EXPLAIN SELECT ...
EXPLAIN QUERY PLAN
SELECT id, roll_number, first_name, last_name
FROM students
WHERE department_id = 1 AND status = 'active';
