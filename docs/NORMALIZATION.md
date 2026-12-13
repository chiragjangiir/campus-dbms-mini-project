# Normalization Analysis (`NORMALIZATION.md`)

CampusDB is designed to satisfy **Third Normal Form (3NF)** and **Boyce-Codd Normal Form (BCNF)** across all core academic tables.

## 1. First Normal Form (1NF)
- **Rule:** Every column holds atomic (indivisible) values, and there are no repeating groups.
- **How CampusDB satisfies 1NF:**
  - `students` stores `first_name` and `last_name` separately, and each student has a single atomic `roll_number`.
  - Enrollments, attendance dates, and marks are stored as separate rows in `enrollments`, `attendance`, and `marks` rather than comma-separated lists or numbered columns (`course1`, `course2`).

## 2. Second Normal Form (2NF)
- **Rule:** Must be in 1NF, and every non-key attribute must be fully functionally dependent on the entire primary key (no partial dependencies on a composite key).
- **How CampusDB satisfies 2NF:**
  - `enrollments` links `student_id` and `offering_id`. Attributes like `course.title` and `course.credits` are NOT stored in `enrollments`; they live in `courses` (dependent only on `course_id`).
  - `marks` stores `marks_obtained` and `grade` (dependent on `(assessment_id, student_id)`), while `max_marks` and `passing_marks` live in `assessments` (dependent only on `assessment_id`).

## 3. Third Normal Form (3NF)
- **Rule:** Must be in 2NF, and no non-key attribute may depend transitively on the primary key through another non-key attribute.
- **How CampusDB satisfies 3NF:**
  - `students` references `department_id` and `program_id` via foreign keys rather than storing `department_name` or `department_building` directly on each student row.
  - `course_offerings` references `course_id` and `faculty_id` rather than duplicating faculty designations or course titles.

## 4. Boyce-Codd Normal Form (BCNF)
- **Rule:** Every determinant must be a candidate key.
- All 17 tables use a surrogate integer primary key (`id`) and enforce uniqueness on natural candidate keys (`roll_number`, `code`, `(course_id, semester_id, section)`, `(enrollment_id, attendance_date)`), ensuring every non-trivial functional dependency has a superkey on the left-hand side.

## 5. Deliberate Denormalization (Documented Trade-offs)
1. **`audit_logs.username`:** Stored alongside `user_id` (`ON DELETE SET NULL`) so historical audit entries remain human-readable even if a user record is later purged.
2. **`marks.grade`:** Computed from `marks_obtained`, `max_marks`, and `passing_marks` upon save so transcript queries do not have to recompute grading thresholds on every read.
