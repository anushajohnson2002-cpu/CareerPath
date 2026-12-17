"""Migrate all existing data from backups/career_learning.db to Supabase PostgreSQL."""

from pathlib import Path
import sqlite3
import sys

from db_compat import get_connection
from import_onet import ensure_schema

ROOT = Path(__file__).resolve().parent
ARCHIVE_DB = ROOT / 'backups' / 'career_learning.db'

TABLES = [
    'users',
    'careers',
    'skills',
    'career_skills',
    'questions',
    'courses',
    'student_career',
    'student_skills',
    'results',
    'assessments',
    'progress',
    'career_alternate_titles',
    'career_software_skills',
    'data_sources',
]

SERIAL_ID_TABLES = {
    'users',
    'careers',
    'skills',
    'questions',
    'courses',
    'results',
    'assessments',
    'career_alternate_titles',
    'career_software_skills',
    'data_sources',
    'student_career',
}


def migrate(archive_path: Path = ARCHIVE_DB, batch_size: int = 500) -> None:
    """Copy all tables and rows from the archived SQLite DB into Supabase Postgres."""
    if not archive_path.exists():
        raise FileNotFoundError(f'Archived SQLite DB not found: {archive_path}')

    sq = sqlite3.connect(archive_path)
    sq.row_factory = sqlite3.Row
    pg = get_connection()

    try:
        ensure_schema(pg)
        pg.commit()

        existing_sqlite_tables = {
            r[0]
            for r in sq.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        }

        for table in TABLES:
            if table not in existing_sqlite_tables:
                print(f'[skip] {table}: not present in SQLite archive')
                continue

            rows = sq.execute(f'SELECT * FROM "{table}"').fetchall()
            sqlite_count = len(rows)

            if rows:
                cols = list(rows[0].keys())
                col_list = ', '.join(f'"{c}"' for c in cols)
                row_ph = '(' + ', '.join(['%s'] * len(cols)) + ')'

                for start in range(0, sqlite_count, batch_size):
                    chunk = rows[start:start + batch_size]
                    values_sql = ', '.join([row_ph] * len(chunk))
                    flat_params = [r[c] for r in chunk for c in cols]
                    insert_sql = f'INSERT INTO "{table}"({col_list}) VALUES {values_sql} ON CONFLICT DO NOTHING'
                    pg.execute(insert_sql, flat_params)
                pg.commit()

            if table in SERIAL_ID_TABLES:
                pg.execute(
                    f"SELECT setval(pg_get_serial_sequence('{table}', 'id'), COALESCE((SELECT MAX(id) FROM \"{table}\"), 1), true)"
                )
                pg.commit()

            pg_count = pg.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0]
            print(f'[ok] {table}: sqlite={sqlite_count}, supabase={pg_count}', flush=True)
    finally:
        sq.close()
        pg.close()


if __name__ == '__main__':
    try:
        migrate()
        print('\nMigration completed successfully.')
    except Exception as exc:
        print(f'ERROR: {exc}', file=sys.stderr)
        sys.exit(1)
