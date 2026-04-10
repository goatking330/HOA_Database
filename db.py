import os
import re
import sqlite3
from collections.abc import Mapping
from pathlib import Path

from flask import current_app, g, has_app_context

try:
    import mysql.connector
    from mysql.connector import Error as MySQLError
    from mysql.connector import IntegrityError as MySQLIntegrityError
except Exception:  # pragma: no cover - optional dependency
    mysql = None
    MySQLError = Exception
    MySQLIntegrityError = Exception

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_DB_PATH = BASE_DIR / "db" / "DB_V1.db"
DEFAULT_SCHEMA_PATH = BASE_DIR / "db" / "db_V1.sql"


class DatabaseError(Exception):
    pass


class IntegrityError(DatabaseError):
    pass


def db_engine(configured_engine=None):
    raw_engine = configured_engine
    if raw_engine is None and has_app_context():
        raw_engine = current_app.config.get("HOA_DB_ENGINE")
    if raw_engine is None:
        raw_engine = os.getenv("HOA_DB_ENGINE", "sqlite")
    normalized = str(raw_engine).strip().lower()
    if normalized == "mysql":
        return "mysql"
    return "sqlite"


def resolve_db_path(configured_path=None):
    raw_path = configured_path
    if raw_path is None and has_app_context():
        raw_path = current_app.config.get("HOA_DB_PATH")
    if raw_path is None:
        raw_path = os.getenv("HOA_DB_PATH", str(DEFAULT_DB_PATH))

    path = Path(str(raw_path)).expanduser()
    if not path.is_absolute():
        path = (BASE_DIR.parent / path).resolve()
    else:
        path = path.resolve()
    return path


def mysql_connection_config():
    def configured_value(key, default=None):
        if has_app_context():
            if key in current_app.config and current_app.config[key] not in (None, ""):
                return current_app.config[key]
        return os.getenv(key, default)

    host = configured_value("HOA_MYSQL_HOST", "127.0.0.1")
    port = configured_value("HOA_MYSQL_PORT", "3306")
    user = configured_value("HOA_MYSQL_USER")
    password = configured_value("HOA_MYSQL_PASSWORD", "")
    database = configured_value("HOA_MYSQL_DATABASE")
    charset = configured_value("HOA_MYSQL_CHARSET", "utf8mb4")

    if not user or not database:
        raise RuntimeError(
            "MySQL mode requires HOA_MYSQL_USER and HOA_MYSQL_DATABASE."
        )

    try:
        parsed_port = int(port)
    except (TypeError, ValueError):
        parsed_port = 3306

    return {
        "host": host,
        "port": parsed_port,
        "user": user,
        "password": password,
        "database": database,
        "charset": charset,
    }


def _replace_qmark_placeholders(query):
    return query.replace("?", "%s")


def _rewrite_sqlite_to_mysql(query):
    sql = str(query)

    # Upsert / ignore compatibility
    sql = re.sub(
        r"\bINSERT\s+OR\s+IGNORE\s+INTO\b",
        "INSERT IGNORE INTO",
        sql,
        flags=re.IGNORECASE,
    )
    sql = re.sub(
        r"ON\s+CONFLICT\s*\(\s*[^)]+\s*\)\s+DO\s+UPDATE\s+SET",
        "ON DUPLICATE KEY UPDATE",
        sql,
        flags=re.IGNORECASE,
    )
    sql = re.sub(
        r"\bexcluded\.([A-Za-z_][A-Za-z0-9_]*)\b",
        r"VALUES(\1)",
        sql,
        flags=re.IGNORECASE,
    )

    # Date/time function compatibility
    sql = sql.replace(
        "date('now', 'start of month', '-1 day')",
        "DATE_SUB(DATE_SUB(UTC_DATE(), INTERVAL DAYOFMONTH(UTC_DATE()) - 1 DAY), INTERVAL 1 DAY)",
    )
    sql = re.sub(
        r"date\('now'\s*,\s*'-(\d+)\s*day'\)",
        r"DATE_SUB(UTC_DATE(), INTERVAL \1 DAY)",
        sql,
        flags=re.IGNORECASE,
    )
    sql = sql.replace(
        "date('now', ?)",
        "DATE_SUB(UTC_DATE(), INTERVAL CAST(REPLACE(REPLACE(%s, ' day', ''), '-', '') AS UNSIGNED) DAY)",
    )
    sql = sql.replace("datetime('now')", "UTC_TIMESTAMP()")
    sql = sql.replace("date('now')", "UTC_DATE()")
    sql = sql.replace("strftime('%Y-%m', 'now')", "DATE_FORMAT(UTC_DATE(), '%Y-%m')")
    sql = sql.replace(
        "strftime('%Y-%m', DATE_SUB(DATE_SUB(UTC_DATE(), INTERVAL DAYOFMONTH(UTC_DATE()) - 1 DAY), INTERVAL 1 DAY))",
        "DATE_FORMAT(DATE_SUB(DATE_SUB(UTC_DATE(), INTERVAL DAYOFMONTH(UTC_DATE()) - 1 DAY), INTERVAL 1 DAY), '%Y-%m')",
    )
    sql = sql.replace(
        "strftime('%Y-%m', date('now', 'start of month', '-1 day'))",
        "DATE_FORMAT(DATE_SUB(DATE_SUB(UTC_DATE(), INTERVAL DAYOFMONTH(UTC_DATE()) - 1 DAY), INTERVAL 1 DAY), '%Y-%m')",
    )
    sql = re.sub(
        r"strftime\(\s*'%Y-%m'\s*,\s*([A-Za-z_][A-Za-z0-9_\.]*)\s*\)",
        r"DATE_FORMAT(\1, '%Y-%m')",
        sql,
        flags=re.IGNORECASE,
    )
    sql = re.sub(
        r"strftime\(\s*'%H'\s*,\s*([A-Za-z_][A-Za-z0-9_\.]*)\s*\)",
        r"DATE_FORMAT(\1, '%H')",
        sql,
        flags=re.IGNORECASE,
    )
    sql = re.sub(r"\bAS\s+INTEGER\b", "AS SIGNED", sql, flags=re.IGNORECASE)

    # Concat compatibility for dashboard/report queries
    sql = re.sub(
        r"'TXN-'\s*\|\|\s*t\.transaction_id",
        "CONCAT('TXN-', t.transaction_id)",
        sql,
        flags=re.IGNORECASE,
    )
    sql = re.sub(
        r"'CON-'\s*\|\|\s*c\.contribution_id",
        "CONCAT('CON-', c.contribution_id)",
        sql,
        flags=re.IGNORECASE,
    )
    sql = re.sub(
        r"'Member #'\s*\|\|\s*c\.member_id",
        "CONCAT('Member #', c.member_id)",
        sql,
        flags=re.IGNORECASE,
    )
    sql = re.sub(
        r"'Contribution - '\s*\|\|\s*COALESCE\(\s*m\.full_name\s*,\s*CONCAT\('Member #',\s*c\.member_id\)\s*\)",
        "CONCAT('Contribution - ', COALESCE(m.full_name, CONCAT('Member #', c.member_id)))",
        sql,
        flags=re.IGNORECASE,
    )

    # SQLite datetime wrapper in ORDER BY is not needed in MySQL
    sql = re.sub(
        r"ORDER\s+BY\s+datetime\(\s*([^)]+?)\s*\)",
        r"ORDER BY \1",
        sql,
        flags=re.IGNORECASE,
    )

    return sql


def _adapt_query(engine, query):
    if engine == "mysql":
        return _replace_qmark_placeholders(_rewrite_sqlite_to_mysql(query))
    return query


class DBCursor:
    def __init__(self, cursor):
        self._cursor = cursor

    @property
    def lastrowid(self):
        return self._cursor.lastrowid

    @property
    def rowcount(self):
        return self._cursor.rowcount

    @staticmethod
    def _wrap_row(row):
        if row is None:
            return None
        if isinstance(row, DBRow):
            return row
        if isinstance(row, Mapping):
            return DBRow(dict(row))
        return DBRow(row)

    def fetchone(self):
        return self._wrap_row(self._cursor.fetchone())

    def fetchall(self):
        return [self._wrap_row(row) for row in self._cursor.fetchall()]

    def close(self):
        try:
            self._cursor.close()
        except Exception:
            return


class DBConnection:
    def __init__(self, engine, raw_conn):
        self.engine = engine
        self.raw = raw_conn

    def execute(self, query, params=()):
        sql = _adapt_query(self.engine, query)
        bound = tuple(params or ())
        try:
            if self.engine == "mysql":
                cursor = self.raw.cursor(dictionary=True)
                cursor.execute(sql, bound)
                return DBCursor(cursor)
            return DBCursor(self.raw.execute(sql, bound))
        except sqlite3.IntegrityError as exc:
            raise IntegrityError(str(exc)) from exc
        except MySQLIntegrityError as exc:
            raise IntegrityError(str(exc)) from exc
        except sqlite3.Error as exc:
            raise DatabaseError(str(exc)) from exc
        except MySQLError as exc:
            raise DatabaseError(str(exc)) from exc

    def executemany(self, query, seq_of_params):
        sql = _adapt_query(self.engine, query)
        params = [tuple(item or ()) for item in (seq_of_params or [])]
        try:
            if self.engine == "mysql":
                cursor = self.raw.cursor()
                cursor.executemany(sql, params)
                return DBCursor(cursor)
            return DBCursor(self.raw.executemany(sql, params))
        except sqlite3.IntegrityError as exc:
            raise IntegrityError(str(exc)) from exc
        except MySQLIntegrityError as exc:
            raise IntegrityError(str(exc)) from exc
        except sqlite3.Error as exc:
            raise DatabaseError(str(exc)) from exc
        except MySQLError as exc:
            raise DatabaseError(str(exc)) from exc

    def commit(self):
        try:
            self.raw.commit()
        except sqlite3.Error as exc:
            raise DatabaseError(str(exc)) from exc
        except MySQLError as exc:
            raise DatabaseError(str(exc)) from exc

    def rollback(self):
        try:
            self.raw.rollback()
        except Exception:
            return

    def close(self):
        try:
            self.raw.close()
        except Exception:
            return

    def __getattr__(self, name):
        return getattr(self.raw, name)


class DBRow(Mapping):
    def __init__(self, raw):
        self._raw = raw
        if isinstance(raw, Mapping):
            self._mapping = dict(raw)
        elif hasattr(raw, "keys"):
            self._mapping = {key: raw[key] for key in raw.keys()}
        else:
            self._mapping = None

    def __getitem__(self, key):
        if self._mapping is not None:
            if isinstance(key, int):
                if hasattr(self._raw, "__getitem__"):
                    return self._raw[key]
                raise KeyError(key)
            return self._mapping[key]
        return self._raw[key]

    def __iter__(self):
        if self._mapping is not None:
            return iter(self._mapping)
        return iter(self._raw)

    def __len__(self):
        if self._mapping is not None:
            return len(self._mapping)
        return len(self._raw)

    def get(self, key, default=None):
        if self._mapping is not None:
            return self._mapping.get(key, default)
        try:
            return self._raw[key]
        except Exception:
            return default

    def keys(self):
        if self._mapping is not None:
            return self._mapping.keys()
        if hasattr(self._raw, "keys"):
            return self._raw.keys()
        return []

    def items(self):
        if self._mapping is not None:
            return self._mapping.items()
        return [(key, self._raw[key]) for key in self.keys()]

    def values(self):
        if self._mapping is not None:
            return self._mapping.values()
        return [self._raw[key] for key in self.keys()]

    def __contains__(self, key):
        if self._mapping is not None:
            return key in self._mapping
        try:
            self._raw[key]
            return True
        except Exception:
            return False

    def __repr__(self):
        if self._mapping is not None:
            return repr(self._mapping)
        return repr(self._raw)


def _create_sqlite_connection():
    db_path = resolve_db_path()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA busy_timeout = 5000")
    conn.execute("PRAGMA journal_mode = WAL")
    conn.execute("PRAGMA synchronous = NORMAL")
    return DBConnection("sqlite", conn)


def _create_mysql_connection():
    if mysql is None:
        raise RuntimeError(
            "MySQL connector not installed. Run: pip install mysql-connector-python"
        )

    config = mysql_connection_config()
    try:
        conn = mysql.connector.connect(
            host=config["host"],
            port=config["port"],
            user=config["user"],
            password=config["password"],
            database=config["database"],
            charset=config["charset"],
            autocommit=False,
            use_pure=True,
        )
    except MySQLError as exc:
        raise DatabaseError(str(exc)) from exc
    return DBConnection("mysql", conn)


def get_db():
    if "db_conn" not in g:
        engine = db_engine()
        if engine == "mysql":
            g.db_conn = _create_mysql_connection()
        else:
            g.db_conn = _create_sqlite_connection()
    return g.db_conn


def close_db(_error=None):
    conn = g.pop("db_conn", None)
    if conn is not None:
        conn.close()


def ensure_database_exists(db_path=None):
    if db_engine() != "sqlite":
        return

    db_path = resolve_db_path(db_path)
    if db_path.exists():
        return

    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(db_path))
    try:
        if DEFAULT_SCHEMA_PATH.exists():
            schema_sql = DEFAULT_SCHEMA_PATH.read_text(encoding="utf-8")
            conn.executescript(schema_sql)
            conn.commit()
    finally:
        conn.close()


def init_app(app):
    engine = db_engine(app.config.get("HOA_DB_ENGINE"))
    app.config["HOA_DB_ENGINE"] = engine

    if engine == "sqlite":
        normalized_db_path = resolve_db_path(app.config.get("HOA_DB_PATH"))
        app.config["HOA_DB_PATH"] = str(normalized_db_path)
        ensure_database_exists(normalized_db_path)
    else:
        app.config["HOA_MYSQL_HOST"] = os.getenv("HOA_MYSQL_HOST", "127.0.0.1")
        app.config["HOA_MYSQL_PORT"] = os.getenv("HOA_MYSQL_PORT", "3306")
        app.config["HOA_MYSQL_USER"] = os.getenv("HOA_MYSQL_USER", "")
        app.config["HOA_MYSQL_PASSWORD"] = os.getenv("HOA_MYSQL_PASSWORD", "")
        app.config["HOA_MYSQL_DATABASE"] = os.getenv("HOA_MYSQL_DATABASE", "")
        app.config["HOA_MYSQL_CHARSET"] = os.getenv("HOA_MYSQL_CHARSET", "utf8mb4")

    app.teardown_appcontext(close_db)

