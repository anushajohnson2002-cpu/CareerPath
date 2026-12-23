"""Lightweight PostgreSQL compatibility layer for CareerPath (using pure-Python pg8000)."""

import os
from pathlib import Path
import queue
import re
import sqlite3
import ssl
import time
from urllib.parse import unquote, urlparse

from dotenv import load_dotenv
import pg8000.dbapi
import pg8000.exceptions

IntegrityError = (pg8000.dbapi.IntegrityError, sqlite3.IntegrityError)


def _is_pg_integrity_error(exc: BaseException) -> bool:
    """Return True when pg8000 raises a PostgreSQL SQLSTATE Class 23 integrity error."""
    if isinstance(exc, pg8000.dbapi.IntegrityError):
        return True
    if exc.args and isinstance(exc.args[0], dict):
        return str(exc.args[0].get('C', '')).startswith('23')
    return False

_INSERT_OR_IGNORE_RE = re.compile(r'\bINSERT\s+OR\s+IGNORE\s+INTO\b', re.IGNORECASE)


def translate_sql(sql: str) -> str:
    """Convert SQLite-style placeholders and INSERT OR IGNORE syntax to PostgreSQL."""
    out = []
    in_quote = False
    i = 0
    n = len(sql)
    while i < n:
        ch = sql[i]
        if ch == "'":
            out.append(ch)
            if in_quote and i + 1 < n and sql[i + 1] == "'":
                out.append("'")
                i += 2
                continue
            in_quote = not in_quote
        elif ch == '?' and not in_quote:
            out.append('%s')
        else:
            out.append(ch)
        i += 1
    converted = ''.join(out)

    if _INSERT_OR_IGNORE_RE.search(converted):
        converted = _INSERT_OR_IGNORE_RE.sub('INSERT INTO', converted)
        stripped = converted.rstrip()
        trailing = converted[len(stripped):]
        if stripped.endswith(';'):
            converted = f"{stripped[:-1]} ON CONFLICT DO NOTHING;{trailing}"
        else:
            converted = f"{stripped} ON CONFLICT DO NOTHING{trailing}"

    return converted


def split_sql_statements(sql: str) -> list[str]:
    """Split a multi-statement SQL script into individual statements outside quotes."""
    stmts = []
    buf = []
    in_quote = False
    i = 0
    n = len(sql)
    while i < n:
        ch = sql[i]
        if ch == "'":
            buf.append(ch)
            if in_quote and i + 1 < n and sql[i + 1] == "'":
                buf.append("'")
                i += 2
                continue
            in_quote = not in_quote
        elif ch == ';' and not in_quote:
            stmt = ''.join(buf).strip()
            if stmt:
                stmts.append(stmt)
            buf = []
        else:
            buf.append(ch)
        i += 1
    tail = ''.join(buf).strip()
    if tail:
        stmts.append(tail)
    return stmts


class CompatRow:
    """Row wrapper supporting both dict key lookup (row['col']) and positional indexing (row[0])."""

    def __init__(self, data: dict):
        self._data = data
        self._values = list(data.values())

    def __getitem__(self, key):
        if isinstance(key, (int, slice)):
            return self._values[key]
        return self._data[key]

    def __contains__(self, key):
        return key in self._data

    def __iter__(self):
        return iter(self._values)

    def __len__(self):
        return len(self._values)

    def keys(self):
        return self._data.keys()

    def items(self):
        return self._data.items()

    def values(self):
        return self._data.values()

    def get(self, key, default=None):
        return self._data.get(key, default)

    def __repr__(self):
        return f"CompatRow({self._data!r})"


class CompatCursor:
    """Cursor wrapper returning CompatRow objects and translating SQL."""

    def __init__(self, cursor):
        self._cur = cursor

    @property
    def rowcount(self):
        return self._cur.rowcount

    @property
    def description(self):
        return self._cur.description

    def _wrap(self, raw_row):
        if raw_row is None:
            return None
        cols = [d[0] for d in (self._cur.description or [])]
        return CompatRow(dict(zip(cols, raw_row)))

    def execute(self, sql: str, params=None):
        pg_sql = translate_sql(sql)
        try:
            if params is None:
                self._cur.execute(pg_sql)
            else:
                self._cur.execute(pg_sql, tuple(params) if not isinstance(params, (tuple, list)) else params)
        except pg8000.exceptions.DatabaseError as exc:
            if _is_pg_integrity_error(exc):
                raise pg8000.dbapi.IntegrityError(*exc.args) from exc
            raise
        return self

    def executemany(self, sql: str, seq_of_params):
        pg_sql = translate_sql(sql)
        try:
            self._cur.executemany(pg_sql, [tuple(p) for p in seq_of_params])
        except pg8000.exceptions.DatabaseError as exc:
            if _is_pg_integrity_error(exc):
                raise pg8000.dbapi.IntegrityError(*exc.args) from exc
            raise
        return self

    def fetchone(self):
        return self._wrap(self._cur.fetchone())

    def fetchall(self):
        rows = self._cur.fetchall()
        cols = [d[0] for d in (self._cur.description or [])]
        return [CompatRow(dict(zip(cols, r))) for r in rows]

    def fetchmany(self, size=None):
        rows = self._cur.fetchmany(size) if size is not None else self._cur.fetchmany()
        cols = [d[0] for d in (self._cur.description or [])]
        return [CompatRow(dict(zip(cols, r))) for r in rows]

    def close(self):
        self._cur.close()


class CompatConnection:
    """Connection wrapper mimicking sqlite3.Connection ergonomics on top of pg8000."""

    def __init__(self, conn, pool=None):
        self._conn = conn
        self._pool = pool
        self._last_used = time.monotonic()

    def cursor(self):
        return CompatCursor(self._conn.cursor())

    def execute(self, sql: str, params=None):
        cur = self.cursor()
        cur.execute(sql, params)
        self._last_used = time.monotonic()
        return cur

    def executemany(self, sql: str, seq_of_params):
        cur = self.cursor()
        cur.executemany(sql, seq_of_params)
        self._last_used = time.monotonic()
        return cur

    def executescript(self, sql: str):
        cur = self.cursor()
        for stmt in split_sql_statements(sql):
            cur.execute(stmt)
        self._last_used = time.monotonic()
        return cur

    def commit(self):
        self._conn.commit()
        self._last_used = time.monotonic()

    def rollback(self):
        self._conn.rollback()

    def close(self):
        if self._pool is not None:
            try:
                self._conn.rollback()
                self._pool.put_nowait((self._conn, self._last_used))
                return
            except Exception:
                pass
        try:
            self._conn.close()
        except Exception:
            pass

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type is not None:
            self.rollback()
        else:
            self.commit()
        self.close()


_POOLS: dict[str, queue.LifoQueue] = {}
_ENV_LOADED = False


def _open_raw_pg8000(url: str):
    parsed = urlparse(url)
    ssl_ctx = ssl.create_default_context()
    if 'sslmode=verify-full' not in url and 'sslmode=verify-ca' not in url:
        # Match libpq sslmode=require semantics (TLS encryption without CA chain failure on Windows/pooler).
        ssl_ctx.check_hostname = False
        ssl_ctx.verify_mode = ssl.CERT_NONE
    return pg8000.dbapi.connect(
        host=parsed.hostname,
        port=parsed.port or 5432,
        database=(parsed.path or '/postgres').lstrip('/') or 'postgres',
        user=unquote(parsed.username or 'postgres'),
        password=unquote(parsed.password or ''),
        ssl_context=ssl_ctx,
        timeout=15,
    )


def get_connection(database_url: str | None = None) -> CompatConnection:
    """Open or reuse a pooled PostgreSQL connection to Supabase using DATABASE_URL."""
    global _ENV_LOADED
    if not _ENV_LOADED:
        root = Path(__file__).resolve().parent
        load_dotenv(root / '.env')
        _ENV_LOADED = True
    url = (database_url or os.environ.get('DATABASE_URL', '')).strip()
    if not url:
        raise RuntimeError('DATABASE_URL is not set. Add your Supabase Postgres URI to .env.')
    if '[YOUR-DATABASE-PASSWORD]' in url:
        raise RuntimeError('Replace [YOUR-DATABASE-PASSWORD] in .env with your actual Supabase database password.')

    pool = _POOLS.setdefault(url, queue.LifoQueue(maxsize=6))
    while True:
        try:
            raw_conn, last_used = pool.get_nowait()
        except queue.Empty:
            break
        try:
            if time.monotonic() - last_used > 180:
                cur = raw_conn.cursor()
                cur.execute('SELECT 1')
                cur.close()
                raw_conn.rollback()
            return CompatConnection(raw_conn, pool=pool)
        except Exception:
            try:
                raw_conn.close()
            except Exception:
                pass

    return CompatConnection(_open_raw_pg8000(url), pool=pool)
