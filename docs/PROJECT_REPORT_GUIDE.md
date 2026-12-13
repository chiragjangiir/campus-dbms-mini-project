# B.Tech Project Report Guide (`PROJECT_REPORT_GUIDE.md`)

Use this outline when compiling your formal B.Tech CSE DBMS Mini-Project / Final-Year Report:

1. **Title & Abstract:** Summarize CampusDB's objective (replacing manual academic spreadsheets with a normalized, constraint-enforced relational database and role-based web application).
2. **Problem Statement & Objectives:** Highlight data redundancy, duplicate attendance/enrollment errors, timetable clashes, and lack of auditability in ad-hoc systems.
3. **System Architecture:** Reference `docs/ARCHITECTURE.md` (Flask Application Factory, Blueprints, SQLAlchemy ORM, Bootstrap 5 UI).
4. **Database Design & ER Modeling:** Include the Mermaid ER diagram from `docs/ER_DIAGRAM.md` and the 17-table summary from `docs/DATABASE_DESIGN.md`.
5. **Normalization (1NF → 2NF → 3NF → BCNF):** Use the concrete examples and documented denormalization trade-offs from `docs/NORMALIZATION.md`.
6. **SQL Implementation & DBMS Concepts:** Include queries and outputs from `sql_demos/` (`INNER JOIN`, `LEFT JOIN`, `GROUP BY + HAVING`, correlated subqueries, Views, `EXPLAIN QUERY PLAN`, transactions).
7. **Security & Testing:** Summarize RBAC, password hashing, CSRF protection (`docs/SECURITY.md`), and the 16 automated Pytest cases (`tests/`).
8. **Screenshots & Results:** Embed the captured screenshots from `docs/screenshots/`.
9. **Conclusion & Future Scope:** Note SQLite-to-MySQL portability and potential future extensions (GPA transcript PDFs, email notifications).
