# Installation Guide (`INSTALLATION.md`)

## Prerequisites

- Python **3.11+** (verified on Python 3.12)
- `git`
- Optional: MySQL 8.0+ (if switching from the default SQLite backend)

## macOS / Linux Setup

```bash
git clone https://github.com/chiragjangiir/campus-dbms-mini-project.git
cd campus-dbms-mini-project
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
cp .env.example .env
```

## Windows (PowerShell) Setup

```powershell
git clone https://github.com/chiragjangiir/campus-dbms-mini-project.git
cd campus-dbms-mini-project
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

## Database Initialization & Demo Seeding

1. Initialize the SQLite schema, roles, and SQL views:
   ```bash
   python scripts/init_db.py
   ```
2. Seed synthetic demonstration data (supplying your own local demo passwords):
   ```bash
   python scripts/seed_data.py --admin-password "AdminPass123" --demo-password "DemoUser123"
   ```
3. Start the application:
   ```bash
   python run.py
   ```
4. Visit `http://127.0.0.1:5050` in your browser.

## Resetting the Database

To wipe the local SQLite database and regenerate clean demo data:

```bash
python scripts/reset_db.py --yes
python scripts/seed_data.py --admin-password "AdminPass123" --demo-password "DemoUser123"
```
