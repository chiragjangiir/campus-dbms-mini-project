# User Guide (`USER_GUIDE.md`)

## Role Capabilities

### 1. Administrator (`admin`)
- **Dashboard:** View institutional counts, department student distribution, and recent audit logs.
- **Students & Faculty:** Register new students/faculty (creates linked user accounts atomically), edit profiles, deactivate/reactivate accounts, and export CSV directories.
- **Courses & Offerings:** Create departments, degree programs, catalog courses, and semester course offerings; enroll or drop students in offerings.
- **Attendance & Examinations:** Mark/update attendance, create examination cycles, publish results, and enter/validate marks.
- **Timetable:** Schedule class slots with automatic classroom and faculty conflict detection.
- **Administration:** Manage semesters, classrooms, user access toggles, and audit logs.

### 2. Faculty (`faculty`)
- **Dashboard:** View assigned course offerings and enrolled student counts.
- **Attendance:** Mark daily attendance (`present`, `absent`, `late`, `excused`) for assigned offerings and inspect `<75%` shortage alerts.
- **Examinations:** Create assessments for assigned offerings and enter/validate student marks.
- **Reports & SQL Explorer:** View analytics, export CSV reports, and run read-only SQL demonstrations.

### 3. Student (`student`)
- **Dashboard:** View personal course attendance percentages, shortage eligibility badges, and recent marks.
- **Timetable:** View weekly schedule for enrolled courses.
- **Examinations:** View published examination results and letter grades.
- **Profile:** View personal academic record and update account password.
