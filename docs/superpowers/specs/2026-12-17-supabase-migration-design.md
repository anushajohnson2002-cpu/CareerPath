# Supabase Cloud Migration Design

**Date:** 2026-12-17
**Project:** CareerPath

## Intent & Why
Move CareerPath's live database from the local SQLite file (`career_learning.db`) to **Supabase Cloud (PostgreSQL)** with all existing data migrated, while keeping `career_learning.db` preserved locally as a static archive.

## Goals & Non-Goals
- **Goals:**
  - Archive `career_learning.db` to `backups/career_learning.db` (never deleted).
  - Run the Flask app, O*NET importer, curated career sync, and question bank seeder against Supabase PostgreSQL via `DATABASE_URL` (loaded from `.env`).
  - Migrate all existing tables and rows (~15.1 MB) from `backups/career_learning.db` to Supabase PostgreSQL and reset Postgres ID sequences.
- **Non-Goals:**
  - Dual-writing or syncing back to SQLite after migration.
  - Rewriting raw SQL queries into an ORM (SQLAlchemy) or Supabase REST API (`supabase-py`).

## Approaches Considered
1. **`psycopg` (PostgreSQL driver) + lightweight DB compatibility wrapper *(Selected)***: Keeps existing SQL queries intact, translates `?` placeholders and `INSERT OR IGNORE` / `lastrowid` patterns cleanly, and uses `dict_row` for `sqlite3.Row`-compatible dictionary/attribute access.
2. **Full SQLAlchemy ORM rewrite**: High refactor cost and regression risk across ~1,450 lines of `app.py`.
3. **Supabase REST API (`supabase-py`)**: Poor fit for multi-table joins, `ORDER BY CASE`, and `COALESCE` queries.

## Architecture & Decisions
- **Dependencies:** Add `psycopg[binary]>=3.2` and `python-dotenv>=1.0` to `requirements.txt`.
- **Configuration:** Load `DATABASE_URL` from `.env` (gitignored; provide `.env.example`).
- **DB Layer (`db_compat.py`):** Provide `get_connection()` returning a Postgres connection wrapper that:
  - Uses `psycopg.rows.dict_row` (supports `row['col']` and `row[0]` via a thin Row wrapper if positional indexing is used).
  - Converts `?` placeholders to `%s` and `INSERT OR IGNORE INTO ...` to `INSERT INTO ... ON CONFLICT DO NOTHING`.
  - Exposes `IntegrityError` uniformly.
- **Schema & Code Updates:**
  - Update `import_onet.py` (`ensure_schema`), `app.py`, `curated_careers.py`, and `seed_question_bank.py` to use Postgres DDL (`SERIAL PRIMARY KEY`, `DOUBLE PRECISION`, `TIMESTAMPTZ` / `TEXT`) and `RETURNING id` instead of `lastrowid` / `rowid`.
  - Update `student_career` ordering in `app.py` (replace SQLite `sc.rowid DESC` with an `id SERIAL PRIMARY KEY` column or `ctid`—adding `id SERIAL PRIMARY KEY` during migration is clean and standard).
- **Data Migration (`migrate_to_supabase.py`):**
  - Reads every table from `backups/career_learning.db`, creates the Postgres schema, batch-inserts all rows, and resets Postgres `SERIAL` sequences (`setval(pg_get_serial_sequence(...), MAX(id))`).
