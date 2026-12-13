"""Reset local SQLite database and re-initialize schema (development use only)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app import create_app  # noqa: E402
from app.extensions import db  # noqa: E402
from scripts.init_db import init_database  # noqa: E402


def reset_database(force: bool = False) -> None:
    """Drop all tables and recreate empty schema with default roles."""
    if not force:
        confirm = input("This will DELETE all data in the configured database. Type 'yes' to continue: ")
        if confirm.strip().lower() != "yes":
            print("Aborted.")
            return

    app = create_app()
    with app.app_context():
        db.drop_all()
        db.session.commit()
    init_database()
    print("Database reset complete.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Reset CampusDB database.")
    parser.add_argument("--yes", action="store_true", help="Skip interactive confirmation")
    args = parser.parse_args()
    reset_database(force=args.yes)
