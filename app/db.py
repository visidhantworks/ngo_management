# app/db.py
import os
import logging
from contextlib import contextmanager
import psycopg2
from psycopg2.pool import ThreadedConnectionPool
from psycopg2.extras import RealDictCursor

_pool = None

def init_db_pool(app=None):
    """
    Initialize a ThreadedConnectionPool and store it in module state.
    Call this from your app factory after config/env vars are set.
    """
    global _pool
    if _pool:
        return _pool

    # Read configuration from app.config (fall back to env)
    cfg = {}
    if app is not None:
        cfg['dbname'] = app.config.get('DB_NAME', os.getenv('DB_NAME', 'ngo_db'))
        cfg['user'] = app.config.get('DB_USER', os.getenv('DB_USER', 'postgres'))
        cfg['password'] = app.config.get('DB_PASS', os.getenv('DB_PASS'))
        cfg['host'] = app.config.get('DB_HOST', os.getenv('DB_HOST', 'localhost'))
        cfg['port'] = app.config.get('DB_PORT', os.getenv('DB_PORT', '5432'))
        minconn = app.config.get('DB_POOL_MIN', 1)
        maxconn = app.config.get('DB_POOL_MAX', 10)
    else:
        cfg['dbname'] = os.getenv('DB_NAME', 'ngo_db')
        cfg['user'] = os.getenv('DB_USER', 'postgres')
        cfg['password'] = os.getenv('DB_PASS')
        cfg['host'] = os.getenv('DB_HOST', 'localhost')
        cfg['port'] = os.getenv('DB_PORT', '5432')
        minconn = int(os.getenv('DB_POOL_MIN', 1))
        maxconn = int(os.getenv('DB_POOL_MAX', 10))

    if not cfg['password']:
        logging.warning("DB_PASS not set — make sure this is intended (dev only).")

    try:
        _pool = ThreadedConnectionPool(
            minconn,
            maxconn,
            dbname=cfg['dbname'],
            user=cfg['user'],
            password=cfg['password'],
            host=cfg['host'],
            port=cfg['port']
        )
        logging.info("Initialized DB connection pool (min=%s max=%s)", minconn, maxconn)
        return _pool
    except Exception as e:
        logging.exception("Failed to initialize DB pool: %s", e)
        raise

def close_db_pool():
    """Close and discard the pool (call on app shutdown)."""
    global _pool
    if _pool:
        try:
            _pool.closeall()
        finally:
            _pool = None

def get_db_connection():
    """Get a connection from the pool. Returns None on failure."""
    global _pool
    if _pool is None:
        # try to init from env if not initialized
        try:
            init_db_pool()
        except Exception:
            return None
    try:
        return _pool.getconn()
    except Exception:
        logging.exception("Failed to get connection from pool")
        return None

def release_db_connection(conn):
    """Return a connection to the pool (or close if pool missing)."""
    global _pool
    if not conn:
        return
    try:
        if _pool:
            _pool.putconn(conn)
        else:
            conn.close()
    except Exception:
        try:
            conn.close()
        except Exception:
            pass

@contextmanager
def get_db_cursor(commit_on_close=True):
    """
    Context manager that yields a RealDictCursor.
    Usage:
        with get_db_cursor() as cur:
            cur.execute(...)
            rows = cur.fetchall()
    It commits on success if commit_on_close is True, otherwise rolls back on exception.
    After exit the connection is returned to the pool.
    """
    conn = get_db_connection()
    if conn is None:
        raise RuntimeError("Database connection could not be established")
    cur = conn.cursor(cursor_factory=RealDictCursor)
    try:
        yield cur
        if commit_on_close:
            conn.commit()
    except Exception:
        try:
            conn.rollback()
        except Exception:
            pass
        raise
    finally:
        try:
            cur.close()
        finally:
            release_db_connection(conn)
