# Entity-Relationship (ER) Diagram

The following Mermaid ER diagram illustrates all 17 entities in CampusDB, their primary keys (`PK`), foreign keys (`FK`), unique keys (`UK`), and cardinalities.

```mermaid
erDiagram
    ROLES ||--o{ USERS : "assigns"
    USERS ||--o| STUDENTS : "has profile"
    USERS ||--o| FACULTY : "has profile"
    USERS ||--o{ AUDIT_LOGS : "performs"

    DEPARTMENTS ||--o{ PROGRAMS : "offers"
    DEPARTMENTS ||--o{ STUDENTS : "enrolls"
    DEPARTMENTS ||--o{ FACULTY : "employs"
    DEPARTMENTS ||--o{ COURSES : "owns"
    PROGRAMS ||--o{ STUDENTS : "tracks"

    COURSES ||--o{ COURSE_OFFERINGS : "instantiated as"
    SEMESTERS ||--o{ COURSE_OFFERINGS : "schedules"
    FACULTY ||--o{ COURSE_OFFERINGS : "teaches"

    STUDENTS ||--o{ ENROLLMENTS : "registers"
    COURSE_OFFERINGS ||--o{ ENROLLMENTS : "contains"
    ENROLLMENTS ||--o{ ATTENDANCE : "logs"

    SEMESTERS ||--o{ EXAMINATIONS : "conducts"
    EXAMINATIONS ||--o{ ASSESSMENTS : "includes"
    COURSE_OFFERINGS ||--o{ ASSESSMENTS : "evaluated by"
    ASSESSMENTS ||--o{ MARKS : "records"
    STUDENTS ||--o{ MARKS : "receives"

    COURSE_OFFERINGS ||--o{ TIMETABLES : "scheduled in"
    CLASSROOMS ||--o{ TIMETABLES : "hosts"
```

## Key Cardinalities Explained

- **User ↔ Student / Faculty (1:0..1):** A `User` holds authentication credentials and a `Role`. Depending on role, it links to either one `Student` or one `Faculty` record via a unique `user_id` foreign key.
- **Student ↔ CourseOffering (M:N via `enrollments`):** Resolved into an associative entity `Enrollment` with `UNIQUE(student_id, offering_id)` to prevent duplicate registration.
- **Enrollment ↔ Attendance (1:N):** Each daily attendance record belongs to one `Enrollment` and is uniquely constrained by `(enrollment_id, attendance_date)`.
- **Assessment ↔ Student (M:N via `marks`):** Resolved into `Marks` with `UNIQUE(assessment_id, student_id)` and `CHECK(marks_obtained >= 0)`.
- **CourseOffering ↔ Classroom (M:N via `timetables`):** Resolved into `Timetable` with `UNIQUE(classroom_id, day_of_week, start_time)` and service-layer overlap checks.
