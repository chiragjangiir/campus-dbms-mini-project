# Security Practices (`SECURITY.md`)

CampusDB implements foundational web and database security controls suitable for academic demonstration. **Note:** Do not deploy to a public production network without a dedicated security review, TLS/HTTPS termination, and hardened WSGI configuration.

## Implemented Controls

1. **Password Hashing:** Passwords are never stored in plaintext. `User.set_password()` uses `werkzeug.security.generate_password_hash` with per-user salts.
2. **Password Policy:** `validate_password_strength()` enforces minimum 8 characters with at least one letter and one digit.
3. **CSRF Protection:** `Flask-WTF` `CSRFProtect` is enabled globally; every state-changing `POST` form includes a signed `csrf_token`.
4. **SQL Injection Prevention:** All application queries use SQLAlchemy ORM or bound parameters (`text()` without string interpolation of user input). The SQL Explorer executes only a fixed dictionary of curated read-only queries.
5. **Role-Based Access Control (RBAC):**
   - `@admin_required` restricts user management, audit logs, student/faculty creation, and timetable editing to `admin`.
   - `@faculty_or_admin_required` restricts attendance marking, marks entry, and institutional reports to `faculty` and `admin`, with ownership checks ensuring faculty can only mark/grade their own assigned offerings.
   - `student` accounts receive `403 Forbidden` on administrative endpoints and can only view their own profile, attendance, published results, and timetable.
6. **Session Security:** `SESSION_COOKIE_HTTPONLY = True`, `SESSION_COOKIE_SAMESITE = "Lax"`, and `login_manager.session_protection = "strong"`.
7. **Audit Logging:** `log_audit()` records actor, action, entity, timestamp, and IP without logging passwords, tokens, or session secrets.
8. **Secret Exclusion:** `.env` and `instance/` are excluded via `.gitignore`.
