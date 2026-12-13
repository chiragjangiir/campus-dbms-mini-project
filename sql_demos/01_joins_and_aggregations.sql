-- ============================================================================
-- CampusDB SQL Demonstration 01: Joins, Aggregations, GROUP BY, and HAVING
-- Compatible with SQLite 3.35+ and MySQL 8.0+ (dialect notes included).
-- ============================================================================

-- 1. INNER JOIN: List active students with their department and degree program
-- Why: Combines normalized student, department, and program tables via FKs.
SELECT
    s.roll_number,
    s.first_name,
    s.last_name,
    d.code AS department_code,
    p.code AS program_code,
    s.current_semester
FROM students s
INNER JOIN departments d ON d.id = s.department_id
INNER JOIN programs p ON p.id = s.program_id
WHERE s.status = 'active'
ORDER BY d.code, s.roll_number;

-- 2. LEFT JOIN: Show all courses and their current enrollment count (including 0)
-- Why: An INNER JOIN would hide courses that have no enrolled students yet.
SELECT
    c.code AS course_code,
    c.title,
    co.section,
    COUNT(e.id) AS enrolled_students,
    co.max_capacity
FROM course_offerings co
INNER JOIN courses c ON c.id = co.course_id
LEFT JOIN enrollments e ON e.offering_id = co.id AND e.status = 'enrolled'
GROUP BY co.id, c.code, c.title, co.section, co.max_capacity
ORDER BY enrolled_students DESC, c.code;

-- 3. GROUP BY + HAVING: Identify students with attendance shortage (< 75%)
-- Why: WHERE filters individual rows before grouping; HAVING filters groups
--      after aggregate functions (COUNT, SUM) are computed.
SELECT
    s.roll_number,
    s.first_name,
    s.last_name,
    c.code AS course_code,
    COUNT(a.id) AS total_classes,
    SUM(CASE WHEN a.status IN ('present', 'late', 'excused') THEN 1 ELSE 0 END) AS attended,
    ROUND(
        (SUM(CASE WHEN a.status IN ('present', 'late', 'excused') THEN 1.0 ELSE 0.0 END) * 100.0) / COUNT(a.id),
        2
    ) AS attendance_pct
FROM students s
INNER JOIN enrollments e ON e.student_id = s.id AND e.status = 'enrolled'
INNER JOIN course_offerings co ON co.id = e.offering_id
INNER JOIN courses c ON c.id = co.course_id
INNER JOIN attendance a ON a.enrollment_id = e.id
GROUP BY s.id, s.roll_number, s.first_name, s.last_name, c.code
HAVING COUNT(a.id) > 0
   AND ((SUM(CASE WHEN a.status IN ('present', 'late', 'excused') THEN 1.0 ELSE 0.0 END) * 100.0) / COUNT(a.id)) < 75.0
ORDER BY attendance_pct ASC;

-- 4. Aggregate Statistics per Assessment (AVG, MIN, MAX, Pass Count)
SELECT
    ex.name AS examination,
    c.code AS course_code,
    a.title AS assessment,
    COUNT(m.id) AS graded_count,
    ROUND(AVG(m.marks_obtained), 2) AS avg_marks,
    MIN(m.marks_obtained) AS min_marks,
    MAX(m.marks_obtained) AS max_marks,
    SUM(CASE WHEN m.marks_obtained >= a.passing_marks THEN 1 ELSE 0 END) AS pass_count
FROM assessments a
INNER JOIN examinations ex ON ex.id = a.examination_id
INNER JOIN course_offerings co ON co.id = a.offering_id
INNER JOIN courses c ON c.id = co.course_id
LEFT JOIN marks m ON m.assessment_id = a.id
GROUP BY a.id, ex.name, c.code, a.title
ORDER BY ex.name, c.code;
