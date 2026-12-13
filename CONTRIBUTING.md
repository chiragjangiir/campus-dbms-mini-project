# Contributing to CampusDB

Thank you for your interest in contributing to CampusDB!

## Development Workflow

1. Fork the repository and create a feature branch from `main`:
   ```bash
   git checkout -b feat/your-feature-name
   ```
2. Set up a local virtual environment and install dependencies:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```
3. Make focused, well-documented changes. Preserve existing docstrings, database constraints, and RBAC checks.
4. Add or update Pytest tests in `tests/` for any new functionality or bug fixes.
5. Run the test suite before opening a Pull Request:
   ```bash
   pytest -v
   ```
6. Ensure no `.env` files, SQLite database files (`instance/`), or credentials are staged in Git.

## Code Standards

- Follow PEP 8 naming and clean modular Blueprint organization.
- Never bypass CSRF protection or RBAC decorators.
- Document any schema or migration changes in `docs/DATABASE_DESIGN.md` and `migrations/`.
