-- ============================================================================
-- CampusDB SQL Demonstration 03: Transactions, Rollback, and Constraints
-- ============================================================================

-- 1. Atomic Transaction with Rollback Example
-- Scenario: Enrolling a student and inserting an initial audit log atomically.
-- If the second statement fails (e.g., FK violation), ROLLBACK undoes the first.
BEGIN TRANSACTION;
    -- Step A: Insert enrollment (must satisfy UNIQUE(student_id, offering_id))
    -- INSERT INTO enrollments (student_id, offering_id, enrolled_at, status)
    -- VALUES (1, 1, CURRENT_TIMESTAMP, 'enrolled');
    -- Step B: Log the action
    -- INSERT INTO audit_logs (username, action, entity_type, entity_id, details, created_at)
    -- VALUES ('admin', 'CREATE', 'Enrollment', '1', 'Enrolled student 1', CURRENT_TIMESTAMP);
ROLLBACK;

-- 2. Constraint Enforcement Examples (these are designed to FAIL if attempted):
-- A. Duplicate Enrollment Prevention:
--    UNIQUE(student_id, offering_id) on enrollments raises IntegrityError.
-- B. Duplicate Attendance Prevention:
--    UNIQUE(enrollment_id, attendance_date) on attendance raises IntegrityError.
-- C. Invalid Marks Prevention:
--    CHECK(marks_obtained >= 0) + service validation (marks_obtained <= max_marks).
-- D. Invalid Timetable Slot Prevention:
--    CHECK(end_time > start_time) and UNIQUE(classroom_id, day_of_week, start_time).
-- E. Referential Integrity:
--    SQLite requires PRAGMA foreign_keys = ON per connection (handled in app/extensions.py).
--    MySQL InnoDB enforces FOREIGN KEY constraints by default.
