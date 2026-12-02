"""Component 4 — Attribution Workbench API routes (zero double-counting enforcement)."""
from __future__ import annotations

import uuid
from fastapi import APIRouter, Depends, HTTPException, Query

from ..config import settings
from ..database import DB, get_db
from ..schemas import DealCreateRequest, DealSplitUpdateRequest
from ..security import require_roles
from ..services.attribution import (
    SCENARIO_TEMPLATES,
    fetch_deals_with_splits,
    save_deal_splits,
    sync_attributions_to_period,
)
from ..services.audit import log_audit
from ..services.repository import utcnow_iso

router = APIRouter(prefix="/api/attributions", tags=["Attribution Workbench (Component 4)"])


@router.get("/templates")
def get_attribution_templates():
    return list(SCENARIO_TEMPLATES.values())


@router.get("/deals")
def list_deals(period: str = Query(default=settings.default_period), db: DB = Depends(get_db)):
    deals = fetch_deals_with_splits(db, period)
    total_deal_value = round(sum(d["deal_value"] for d in deals), 2)
    total_attributed = round(sum(sum(s["attributed_revenue"] for s in d["splits"]) for d in deals), 2)
    total_ngp = round(sum(d["ngp_amount"] for d in deals), 2)
    balanced_count = sum(1 for d in deals if d["is_balanced"])
    disputed_count = sum(1 for d in deals if d["status"] in ("DISPUTED", "PENDING_REVIEW"))

    return {
        "period": period,
        "summary": {
            "total_deals": len(deals),
            "balanced_deals": balanced_count,
            "disputed_deals": disputed_count,
            "total_deal_value": total_deal_value,
            "total_attributed_revenue": total_attributed,
            "double_counting_variance": round(total_attributed - total_deal_value, 2),
            "total_ngp": total_ngp,
        },
        "deals": deals,
    }


@router.post("/deals", status_code=201)
def create_deal(
    payload: DealCreateRequest,
    db: DB = Depends(get_db),
    user: dict = Depends(require_roles("COMMERCIAL_OPS", "DEPT_HEAD", "ADMIN")),
):
    # Verify all referenced employees exist
    for s in payload.splits:
        if not db.fetchone("SELECT id FROM employees WHERE id = ?", (s.employee_id,)):
            raise HTTPException(status_code=400, detail=f"Employee ID '{s.employee_id}' does not exist.")

    now = utcnow_iso()
    deal_id = str(uuid.uuid4())
    if payload.deal_code:
        code = payload.deal_code.strip().upper()
        if db.fetchone("SELECT id FROM deals WHERE deal_code = ?", (code,)):
            raise HTTPException(status_code=409, detail=f"Deal code '{code}' already exists.")
    else:
        cnt = db.fetchval("SELECT COUNT(*) FROM deals") or 0
        code = f"DL-2026-{int(cnt) + 101:03d}"

    db.execute(
        """
        INSERT INTO deals (
            id, deal_code, deal_name, client_name, client_segment, product_line,
            period, deal_value, ngp_percentage, collection_percentage,
            scenario_type, status, notes, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            deal_id,
            code,
            payload.deal_name.strip(),
            payload.client_name.strip(),
            payload.client_segment,
            payload.product_line.strip(),
            payload.period,
            payload.deal_value,
            payload.ngp_percentage,
            payload.collection_percentage,
            payload.scenario_type,
            payload.status,
            payload.notes or "",
            now,
            now,
        ),
    )

    save_deal_splits(
        db,
        deal_id=deal_id,
        deal_value=payload.deal_value,
        ngp_percentage=payload.ngp_percentage,
        splits=[s.model_dump() for s in payload.splits],
    )

    synced = []
    if payload.sync_to_employees and payload.status == "CONFIRMED":
        synced = sync_attributions_to_period(db, payload.period, [s.employee_id for s in payload.splits])

    log_audit(
        db,
        actor=user,
        entity_type="deal_attribution",
        entity_id=deal_id,
        action="CREATE_DEAL_ATTRIBUTION",
        summary=f"Created deal {code} ({payload.deal_name}, RM {payload.deal_value:,.0f}) split across {len(payload.splits)} contributor(s) totaling 100%.",
    )
    db.commit()

    created = next((d for d in fetch_deals_with_splits(db, payload.period) if d["id"] == deal_id), None)
    return {"deal": created, "synced_employee_ids": synced}


@router.put("/deals/{deal_id}/splits")
def update_deal_splits(
    deal_id: str,
    payload: DealSplitUpdateRequest,
    db: DB = Depends(get_db),
    user: dict = Depends(require_roles("COMMERCIAL_OPS", "DEPT_HEAD", "ADMIN")),
):
    deal = db.fetchone("SELECT * FROM deals WHERE id = ?", (deal_id,))
    if not deal:
        raise HTTPException(status_code=404, detail="Deal not found")

    for s in payload.splits:
        if not db.fetchone("SELECT id FROM employees WHERE id = ?", (s.employee_id,)):
            raise HTTPException(status_code=400, detail=f"Employee ID '{s.employee_id}' does not exist.")

    now = utcnow_iso()
    new_scenario = payload.scenario_type or deal["scenario_type"]
    new_status = payload.status or deal["status"]
    new_notes = payload.notes if payload.notes is not None else deal["notes"]

    db.execute(
        "UPDATE deals SET scenario_type = ?, status = ?, notes = ?, updated_at = ? WHERE id = ?",
        (new_scenario, new_status, new_notes, now, deal_id),
    )
    save_deal_splits(
        db,
        deal_id=deal_id,
        deal_value=float(deal["deal_value"]),
        ngp_percentage=float(deal["ngp_percentage"]),
        splits=[s.model_dump() for s in payload.splits],
    )

    synced = []
    if payload.sync_to_employees and new_status == "CONFIRMED":
        synced = sync_attributions_to_period(db, deal["period"])

    log_audit(
        db,
        actor=user,
        entity_type="deal_attribution",
        entity_id=deal_id,
        action="UPDATE_DEAL_SPLITS",
        summary=f"Updated attribution split for {deal['deal_code']} ({new_scenario}, {new_status}) across {len(payload.splits)} contributor(s).",
    )
    db.commit()

    updated = next((d for d in fetch_deals_with_splits(db, deal["period"]) if d["id"] == deal_id), None)
    return {"deal": updated, "synced_employee_ids": synced}


@router.post("/sync")
def sync_period_attributions(
    period: str = Query(default=settings.default_period),
    db: DB = Depends(get_db),
    user: dict = Depends(require_roles("COMMERCIAL_OPS", "ADMIN")),
):
    updated_ids = sync_attributions_to_period(db, period)
    log_audit(
        db,
        actor=user,
        entity_type="deal_attribution",
        entity_id=period,
        action="SYNC_ATTRIBUTIONS",
        summary=f"Reconciled confirmed deal attributions to {len(updated_ids)} employee contribution records for {period}.",
    )
    db.commit()
    return {"period": period, "synced_employees_count": len(updated_ids), "synced_employee_ids": updated_ids}
