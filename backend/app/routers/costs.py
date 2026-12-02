"""Component 3 — Cost Visibility Engine API routes (Individual / Department / Company tiers)."""
from __future__ import annotations

import uuid
from fastapi import APIRouter, Depends, HTTPException, Query

from ..config import settings
from ..database import DB, get_db
from ..schemas import CostPoolCreateRequest, RunOverheadAllocationRequest
from ..security import require_roles
from ..services.audit import log_audit
from ..services.cost_engine import build_cost_visibility, run_proportional_overhead_allocation
from ..services.repository import utcnow_iso

router = APIRouter(prefix="/api/costs", tags=["Cost Visibility Engine (Component 3)"])


@router.get("/visibility")
def get_cost_visibility(period: str = Query(default=settings.default_period), db: DB = Depends(get_db)):
    return build_cost_visibility(db, period)


@router.post("/pools", status_code=201)
def create_cost_pool(
    payload: CostPoolCreateRequest,
    db: DB = Depends(get_db),
    user: dict = Depends(require_roles("COMMERCIAL_OPS", "FINANCE", "ADMIN")),
):
    pool_id = str(uuid.uuid4())
    now = utcnow_iso()
    db.execute(
        """
        INSERT INTO cost_pools (
            id, period, level, department, category, source_department,
            description, amount, allocation_method, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            pool_id,
            payload.period,
            payload.level,
            payload.department.strip() if payload.department else None,
            payload.category,
            payload.source_department.strip() if payload.source_department else None,
            payload.description.strip(),
            round(payload.amount, 2),
            payload.allocation_method,
            now,
        ),
    )
    log_audit(
        db,
        actor=user,
        entity_type="cost_pool",
        entity_id=pool_id,
        action="CREATE_COST_POOL",
        summary=f"Added {payload.level} cost pool ({payload.category}: RM {payload.amount:,.0f}) — {payload.description}.",
    )
    db.commit()
    return db.fetchone("SELECT * FROM cost_pools WHERE id = ?", (pool_id,))


@router.delete("/pools/{pool_id}")
def delete_cost_pool(
    pool_id: str,
    db: DB = Depends(get_db),
    user: dict = Depends(require_roles("COMMERCIAL_OPS", "FINANCE", "ADMIN")),
):
    pool = db.fetchone("SELECT * FROM cost_pools WHERE id = ?", (pool_id,))
    if not pool:
        raise HTTPException(status_code=404, detail="Cost pool entry not found")
    db.execute("DELETE FROM cost_pools WHERE id = ?", (pool_id,))
    log_audit(
        db,
        actor=user,
        entity_type="cost_pool",
        entity_id=pool_id,
        action="DELETE_COST_POOL",
        summary=f"Removed cost pool '{pool['description']}' (RM {float(pool['amount']):,.0f}).",
    )
    db.commit()
    return {"deleted": True, "pool_id": pool_id}


@router.post("/allocate")
def allocate_overheads(
    payload: RunOverheadAllocationRequest,
    db: DB = Depends(get_db),
    user: dict = Depends(require_roles("COMMERCIAL_OPS", "FINANCE", "ADMIN")),
):
    result = run_proportional_overhead_allocation(db, period=payload.period, method=payload.method)
    log_audit(
        db,
        actor=user,
        entity_type="cost_pool",
        entity_id=payload.period,
        action="RUN_OVERHEAD_ALLOCATION",
        summary=f"Allocated RM {result['total_allocated']:,.0f} overhead across {result['employees_updated']} employees ({payload.method}) for {payload.period}.",
    )
    db.commit()
    return result
