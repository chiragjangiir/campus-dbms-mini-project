# Database Design (`DATABASE_DESIGN.md`)

CampusDB uses a normalized relational schema comprising **17 tables** and **3 SQL views**.

## Entity Summary

| # | Table | Purpose | Key Constraints |
|---|---|---|---|
| 1 | `roles` | RBAC roles (`admin`, `faculty`, `student`) | `UNIQUE(name)` |
| 2 | `users` | Login credentials & active status | `UNIQUE(username, email)`, `FK role_id -> roles.id` |
| 3 | `departments` | Academic departments | `UNIQUE(code, name)`, `FK hod_faculty_id -> faculty.id` |
| 4 | `programs` | Degree programs (`BTECH-CSE`, etc.) | `CHECK(duration_years BETWEEN 1 AND 6)` |
| 5 | `semesters` | Academic terms | `CHECK(end_date > start_date)` |
| 6 | `students` | Student academic profiles | `UNIQUE(roll_number, email, user_id)` |
| 7 | `faculty` | Faculty profiles | `UNIQUE(employee_code, email, user_id)` |
| 8 | `courses` | Course catalog | `CHECK(credits BETWEEN 1 AND 10)` |
| 9 | `course_offerings` | Semester course sections | `UNIQUE(course_id, semester_id, section)` |
| 10 | `enrollments` | Student-to-offering registration | `UNIQUE(student_id, offering_id)` |
| 11 | `attendance` | Daily attendance records | `UNIQUE(enrollment_id, attendance_date)` |
| 12 | `examinations` | Exam cycles per semester | `UNIQUE(name, semester_id)` |
| 13 | `assessments` | Exam papers / components | `CHECK(passing_marks <= max_marks)` |
| 14 | `marks` | Student scores & grades | `UNIQUE(assessment_id, student_id)`, `CHECK(marks_obtained >= 0)` |
| 15 | `classrooms` | Physical rooms & labs | `UNIQUE(room_code)`, `CHECK(capacity > 0)` |
| 16 | `timetables` | Weekly class schedule slots | `CHECK(end_time > start_time)`, `UNIQUE(classroom_id, day_of_week, start_time)` |
| 17 | `audit_logs` | Non-sensitive administrative trail | `FK user_id -> users.id (SET NULL)` |

## Referential Integrity & Cascade Behavior

- **SQLite Foreign Keys:** Enabled on every connection in `app/extensions.py` via `PRAGMA foreign_keys=ON;`.
- **`RESTRICT`:** Used on `Department`, `Program`, `Semester`, `Course`, `Classroom`, and `Role` foreign keys so core catalog records cannot be accidentally deleted while referenced by active students or offerings.
- **`CASCADE`:** Used on dependent child records (`User -> Student/Faculty`, `Enrollment -> Attendance`, `Examination -> Assessment -> Marks`, `CourseOffering -> Timetable`).
- **`SET NULL`:** Used on `AuditLog.user_id` and `Attendance.marked_by_id` so historical logs remain intact even if a user account is removed.

## Indexing Strategy

Indexes are placed on:
- High-frequency lookup keys: `users.username`, `students.roll_number`, `faculty.employee_code`, `courses.code`, `classrooms.room_code`.
- All foreign key columns (`department_id`, `offering_id`, `student_id`, `assessment_id`, `enrollment_id`).
- Composite operational indexes: `ix_attendance_date_status` and `ix_timetable_day_time`.
