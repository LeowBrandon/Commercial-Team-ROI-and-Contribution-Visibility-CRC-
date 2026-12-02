"""
Lightweight, high-performance dual-backend database layer.
Supports zero-config SQLite (WAL mode, FK enforcement) for local dev/pilot and
PostgreSQL (psycopg2) for containerized production via DATABASE_URL.
"""
from __future__ import annotations

from contextlib import contextmanager
from decimal import Decimal
import sqlite3
from typing import Any, Iterator, Optional

from .config import settings


def _coerce_param(val: Any) -> Any:
    if isinstance(val, Decimal):
        return float(val)
    return val


class DB:
    """Thin parameterized database adapter unifying sqlite3 and psycopg2."""

    def __init__(self, conn: Any, is_postgres: bool = False):
        self._conn = conn
        self.is_postgres = is_postgres

    def _sql(self, query: str) -> str:
        if self.is_postgres:
            return query.replace("?", "%s")
        return query

    def execute(self, query: str, params: tuple[Any, ...] | list[Any] = ()) -> Any:
        sql = self._sql(query)
        coerced = tuple(_coerce_param(p) for p in params)
        cur = self._conn.cursor()
        cur.execute(sql, coerced)
        return cur

    def fetchone(self, query: str, params: tuple[Any, ...] | list[Any] = ()) -> Optional[dict[str, Any]]:
        cur = self.execute(query, params)
        row = cur.fetchone()
        cur.close()
        return dict(row) if row is not None else None

    def fetchall(self, query: str, params: tuple[Any, ...] | list[Any] = ()) -> list[dict[str, Any]]:
        cur = self.execute(query, params)
        rows = cur.fetchall()
        cur.close()
        return [dict(r) for r in rows]

    def fetchval(self, query: str, params: tuple[Any, ...] | list[Any] = ()) -> Any:
        cur = self.execute(query, params)
        row = cur.fetchone()
        cur.close()
        if row is None:
            return None
        if isinstance(row, dict):
            return next(iter(row.values()))
        return row[0]

    def commit(self) -> None:
        self._conn.commit()

    def rollback(self) -> None:
        self._conn.rollback()

    def close(self) -> None:
        self._conn.close()


_active_database_url: str = settings.database_url


def configure_database(database_url: str) -> None:
    global _active_database_url
    _active_database_url = database_url


def open_connection(database_url: Optional[str] = None) -> DB:
    url = database_url or _active_database_url
    if url.startswith("postgresql"):
        import psycopg2  # type: ignore
        from psycopg2.extras import RealDictCursor  # type: ignore

        clean_url = url.replace("postgresql+psycopg2://", "postgresql://", 1)
        conn = psycopg2.connect(clean_url, cursor_factory=RealDictCursor)
        return DB(conn, is_postgres=True)

    path = url.replace("sqlite:///", "", 1)
    if path == ":memory:":
        conn = sqlite3.connect(":memory:", check_same_thread=False)
    else:
        conn = sqlite3.connect(path, check_same_thread=False, timeout=15.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    if path != ":memory:":
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA synchronous=NORMAL")
    return DB(conn, is_postgres=False)


def get_db() -> Iterator[DB]:
    db = open_connection()
    try:
        yield db
    finally:
        db.close()


@contextmanager
def db_session(database_url: Optional[str] = None) -> Iterator[DB]:
    db = open_connection(database_url)
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


SCHEMA_STATEMENTS = [
    """
    CREATE TABLE IF NOT EXISTS users (
        id VARCHAR(36) PRIMARY KEY,
        email VARCHAR(200) UNIQUE NOT NULL,
        full_name VARCHAR(150) NOT NULL,
        role VARCHAR(32) NOT NULL,
        department VARCHAR(100),
        hashed_password VARCHAR(256) NOT NULL,
        is_active INTEGER NOT NULL DEFAULT 1,
        created_at VARCHAR(40) NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS employees (
        id VARCHAR(36) PRIMARY KEY,
        employee_code VARCHAR(32) UNIQUE NOT NULL,
        name VARCHAR(200) NOT NULL,
        email VARCHAR(200),
        department VARCHAR(100) NOT NULL,
        role VARCHAR(120) NOT NULL,
        compensation_type VARCHAR(30) NOT NULL DEFAULT 'Commission',
        status VARCHAR(24) NOT NULL DEFAULT 'ACTIVE',
        target_revenue NUMERIC(14,2) NOT NULL DEFAULT 3500000.00,
        target_ngp_pct NUMERIC(6,2) NOT NULL DEFAULT 22.00,
        target_collection_pct NUMERIC(6,2) NOT NULL DEFAULT 90.00,
        target_roi_pct NUMERIC(8,2) NOT NULL DEFAULT 150.00,
        created_at VARCHAR(40) NOT NULL,
        updated_at VARCHAR(40) NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS contribution_records (
        id VARCHAR(36) PRIMARY KEY,
        employee_id VARCHAR(36) NOT NULL REFERENCES employees(id) ON DELETE CASCADE,
        period VARCHAR(16) NOT NULL,
        revenue_attributed NUMERIC(14,2) NOT NULL DEFAULT 0.00,
        ngp_percentage NUMERIC(6,2) NOT NULL DEFAULT 0.00,
        ngp_amount NUMERIC(14,2) NOT NULL DEFAULT 0.00,
        ebitda_contribution NUMERIC(14,2) NOT NULL DEFAULT 0.00,
        collection_percentage NUMERIC(6,2) NOT NULL DEFAULT 0.00,
        collected_revenue NUMERIC(14,2) NOT NULL DEFAULT 0.00,
        base_salary NUMERIC(14,2) NOT NULL DEFAULT 0.00,
        commission NUMERIC(14,2) NOT NULL DEFAULT 0.00,
        incentives NUMERIC(14,2) NOT NULL DEFAULT 0.00,
        benefits NUMERIC(14,2) NOT NULL DEFAULT 0.00,
        training_cost NUMERIC(14,2) NOT NULL DEFAULT 0.00,
        entertainment_cost NUMERIC(14,2) NOT NULL DEFAULT 0.00,
        allocated_overhead NUMERIC(14,2) NOT NULL DEFAULT 0.00,
        total_cost NUMERIC(14,2) NOT NULL DEFAULT 0.00,
        net_contribution NUMERIC(14,2) NOT NULL DEFAULT 0.00,
        cash_adjusted_net_contribution NUMERIC(14,2) NOT NULL DEFAULT 0.00,
        contribution_roi NUMERIC(10,2) NOT NULL DEFAULT 0.00,
        cash_adjusted_roi NUMERIC(10,2) NOT NULL DEFAULT 0.00,
        score_revenue_quality NUMERIC(6,2) NOT NULL DEFAULT 0.00,
        score_ngp_margin NUMERIC(6,2) NOT NULL DEFAULT 0.00,
        score_cost_efficiency NUMERIC(6,2) NOT NULL DEFAULT 0.00,
        score_collections NUMERIC(6,2) NOT NULL DEFAULT 0.00,
        composite_score NUMERIC(6,2) NOT NULL DEFAULT 0.00,
        risk_level VARCHAR(12) NOT NULL DEFAULT 'GREEN',
        cash_risk_level VARCHAR(12) NOT NULL DEFAULT 'GREEN',
        risk_factors_json TEXT NOT NULL DEFAULT '[]',
        recommended_interventions_json TEXT NOT NULL DEFAULT '[]',
        created_at VARCHAR(40) NOT NULL,
        updated_at VARCHAR(40) NOT NULL,
        UNIQUE(employee_id, period)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS deals (
        id VARCHAR(36) PRIMARY KEY,
        deal_code VARCHAR(32) UNIQUE NOT NULL,
        deal_name VARCHAR(220) NOT NULL,
        client_name VARCHAR(200) NOT NULL,
        client_segment VARCHAR(64) NOT NULL DEFAULT 'Enterprise',
        product_line VARCHAR(80) NOT NULL DEFAULT 'Cloud Platform',
        period VARCHAR(16) NOT NULL,
        deal_value NUMERIC(14,2) NOT NULL,
        ngp_percentage NUMERIC(6,2) NOT NULL,
        collection_percentage NUMERIC(6,2) NOT NULL DEFAULT 90.00,
        scenario_type VARCHAR(48) NOT NULL DEFAULT 'SINGLE_SALES',
        status VARCHAR(24) NOT NULL DEFAULT 'CONFIRMED',
        notes TEXT,
        created_at VARCHAR(40) NOT NULL,
        updated_at VARCHAR(40) NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS deal_attributions (
        id VARCHAR(36) PRIMARY KEY,
        deal_id VARCHAR(36) NOT NULL REFERENCES deals(id) ON DELETE CASCADE,
        employee_id VARCHAR(36) NOT NULL REFERENCES employees(id) ON DELETE CASCADE,
        function_role VARCHAR(64) NOT NULL,
        allocation_pct NUMERIC(6,2) NOT NULL,
        hours_invested NUMERIC(8,2) NOT NULL DEFAULT 0.00,
        attributed_revenue NUMERIC(14,2) NOT NULL DEFAULT 0.00,
        attributed_ngp NUMERIC(14,2) NOT NULL DEFAULT 0.00,
        rationale VARCHAR(255),
        UNIQUE(deal_id, employee_id)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS cost_pools (
        id VARCHAR(36) PRIMARY KEY,
        period VARCHAR(16) NOT NULL,
        level VARCHAR(20) NOT NULL,
        department VARCHAR(100),
        category VARCHAR(48) NOT NULL,
        source_department VARCHAR(100),
        description VARCHAR(255) NOT NULL,
        amount NUMERIC(14,2) NOT NULL,
        allocation_method VARCHAR(32) NOT NULL DEFAULT 'HEADCOUNT',
        created_at VARCHAR(40) NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS interventions (
        id VARCHAR(36) PRIMARY KEY,
        employee_id VARCHAR(36) NOT NULL REFERENCES employees(id) ON DELETE CASCADE,
        period VARCHAR(16) NOT NULL,
        action_type VARCHAR(36) NOT NULL,
        status VARCHAR(24) NOT NULL DEFAULT 'OPEN',
        owner_name VARCHAR(150) NOT NULL,
        owner_role VARCHAR(48) NOT NULL DEFAULT 'COMMERCIAL_OPS',
        target_roi_pct NUMERIC(8,2),
        due_days INTEGER NOT NULL DEFAULT 60,
        roi_at_creation NUMERIC(10,2) NOT NULL DEFAULT 0.00,
        notes TEXT NOT NULL DEFAULT '',
        outcome_notes TEXT,
        created_by VARCHAR(150) NOT NULL DEFAULT 'System',
        created_at VARCHAR(40) NOT NULL,
        updated_at VARCHAR(40) NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS ai_extraction_queue (
        id VARCHAR(36) PRIMARY KEY,
        source_type VARCHAR(32) NOT NULL,
        raw_text TEXT NOT NULL,
        extracted_json TEXT NOT NULL,
        matched_employee_id VARCHAR(36) REFERENCES employees(id) ON DELETE SET NULL,
        matched_employee_name VARCHAR(200),
        period VARCHAR(16) NOT NULL DEFAULT '2026-Q4',
        confidence_score NUMERIC(5,2) NOT NULL DEFAULT 0.00,
        is_duplicate_suspected INTEGER NOT NULL DEFAULT 0,
        duplicate_reason VARCHAR(255),
        status VARCHAR(24) NOT NULL DEFAULT 'PENDING_VALIDATION',
        reviewed_by VARCHAR(150),
        reviewed_at VARCHAR(40),
        created_at VARCHAR(40) NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS audit_logs (
        id VARCHAR(36) PRIMARY KEY,
        actor_name VARCHAR(150) NOT NULL,
        actor_role VARCHAR(48) NOT NULL,
        entity_type VARCHAR(48) NOT NULL,
        entity_id VARCHAR(64),
        action VARCHAR(64) NOT NULL,
        summary VARCHAR(500) NOT NULL,
        created_at VARCHAR(40) NOT NULL
    )
    """,
    "CREATE INDEX IF NOT EXISTS ix_employees_dept ON employees(department)",
    "CREATE INDEX IF NOT EXISTS ix_contrib_period_risk ON contribution_records(period, risk_level)",
    "CREATE INDEX IF NOT EXISTS ix_contrib_period_roi ON contribution_records(period, contribution_roi)",
    "CREATE INDEX IF NOT EXISTS ix_deals_period ON deals(period)",
    "CREATE INDEX IF NOT EXISTS ix_cost_pools_period ON cost_pools(period, level)",
    "CREATE INDEX IF NOT EXISTS ix_interventions_emp ON interventions(employee_id, status)",
    "CREATE INDEX IF NOT EXISTS ix_audit_created ON audit_logs(created_at)",
]


def init_db(database_url: Optional[str] = None) -> None:
    with db_session(database_url) as db:
        for stmt in SCHEMA_STATEMENTS:
            db.execute(stmt)
