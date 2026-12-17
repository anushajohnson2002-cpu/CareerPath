# Supabase Cloud Migration Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Migrate CareerPath from local SQLite (`career_learning.db`) to Supabase Cloud (PostgreSQL), preserve `career_learning.db` in `backups/career_learning.db`, and migrate all existing data.

**Architecture:** Use `psycopg[binary]` + `python-dotenv` with a lightweight `db_compat.py` wrapper that provides `sqlite3.Row`-compatible rows (`row['col']` and `row[0]`), `?` -> `%s` placeholder translation, and `ON CONFLICT DO NOTHING` handling, while updating DDL and `lastrowid`/`rowid` usage for PostgreSQL.

**Tech Stack:** Python 3.11, Flask, `psycopg[binary]`, `python-dotenv`, PostgreSQL (Supabase Cloud), `pytest`.

**Spec:** `docs/superpowers/specs/2026-12-17-supabase-migration-design.md`

---

### Task 1: Archive SQLite DB & Configure Environment/Dependencies
- [ ] Copy/move `career_learning.db` to `backups/career_learning.db`.
- [ ] Add `psycopg[binary]>=3.2` and `python-dotenv>=1.0` to `requirements.txt` and install in `venv`.
- [ ] Create `.env.example` with `DATABASE_URL=postgresql://postgres.<ref>:<password>@aws-0-<region>.pooler.supabase.com:6543/postgres` and ensure `.env` is in `.gitignore`.

### Task 2: Build PostgreSQL Compatibility Layer (`db_compat.py`)
- [ ] Create `db_compat.py` with `CompatRow`, `CompatCursor`, `CompatConnection`, `get_connection()`, and `IntegrityError`.
- [ ] Write unit tests in `tests/test_db_compat.py` covering placeholder translation (`?` -> `%s`), `INSERT OR IGNORE` -> `ON CONFLICT DO NOTHING`, and `CompatRow` both key (`row['name']`) and index (`row[0]`) access.
- [ ] Run `pytest tests/test_db_compat.py -v` and verify pass.

### Task 3: Update Schema & App Queries for PostgreSQL
- [ ] Update `import_onet.py` (`ensure_schema`) to create PostgreSQL tables (`SERIAL PRIMARY KEY`, `DOUBLE PRECISION`, `id SERIAL PRIMARY KEY` on `student_career`, `information_schema.columns` checks instead of `PRAGMA table_info`).
- [ ] Update `app.py`, `curated_careers.py`, `import_onet.py`, and `seed_question_bank.py` to use `db_compat.get_connection()`, `RETURNING id` instead of `cur.lastrowid`, and `sc.id DESC` instead of `sc.rowid DESC`.

### Task 4: Create & Run Data Migration Script (`migrate_to_supabase.py`)
- [ ] Create `migrate_to_supabase.py` to read all tables from `backups/career_learning.db`, ensure Postgres schema, copy all rows in batches, and reset all Postgres `SERIAL` sequences.
- [ ] Run `migrate_to_supabase.py` against Supabase Cloud `DATABASE_URL` and verify row counts match `backups/career_learning.db` for every table.

### Task 5: End-to-End Verification
- [ ] Run existing test suite (`pytest`) and verify Flask app routes (`/`, `/careers`, `/student/login`, `/admin/login`) work against Supabase Cloud.
