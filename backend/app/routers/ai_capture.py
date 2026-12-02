"""Phase 2 AI-Assisted Capture (with mandatory Human-in-the-Loop validation) & Pattern Detection."""
from __future__ import annotations

import json
import uuid
from fastapi import APIRouter, Depends, HTTPException, Query

from ..config import settings
from ..database import DB, get_db
from ..schemas import AIExtractRequest, AIReviewRequest
from ..security import require_roles
from ..services.ai_capture import detect_performance_patterns, extract_structured_payload
from ..services.audit import log_audit
from ..services.repository import upsert_contribution_record, utcnow_iso

router = APIRouter(prefix="/api/ai", tags=["Phase 2 AI Capture & Pattern Detection"])


@router.post("/extract", status_code=201)
def extract_unstructured_input(
    payload: AIExtractRequest,
    db: DB = Depends(get_db),
    user: dict = Depends(require_roles("COMMERCIAL_OPS", "FINANCE", "HR", "ADMIN")),
):
    result = extract_structured_payload(
        db,
        source_type=payload.source_type,
        raw_text=payload.raw_text,
        period=payload.period,
    )
    item_id = str(uuid.uuid4())
    now = utcnow_iso()
    db.execute(
        """
        INSERT INTO ai_extraction_queue (
            id, source_type, raw_text, extracted_json, matched_employee_id, matched_employee_name,
            period, confidence_score, is_duplicate_suspected, duplicate_reason,
            status, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'PENDING_VALIDATION', ?)
        """,
        (
            item_id,
            payload.source_type,
            payload.raw_text.strip(),
            json.dumps(result["extracted"]),
            result["matched_employee_id"],
            result["matched_employee_name"],
            payload.period,
            result["confidence_score"],
            1 if result["is_duplicate_suspected"] else 0,
            result["duplicate_reason"],
            now,
        ),
    )
    log_audit(
        db,
        actor=user,
        entity_type="ai_extraction",
        entity_id=item_id,
        action="AI_EXTRACT_STAGED",
        summary=f"Staged {payload.source_type} extraction (confidence {result['confidence_score']}%) awaiting human validation.",
    )
    db.commit()

    row = db.fetchone("SELECT * FROM ai_extraction_queue WHERE id = ?", (item_id,))
    return _serialize_queue_item(row)  # type: ignore


@router.get("/queue")
def list_extraction_queue(
    status: str | None = Query(default=None),
    db: DB = Depends(get_db),
):
    if status:
        rows = db.fetchall(
            "SELECT * FROM ai_extraction_queue WHERE status = ? ORDER BY created_at DESC LIMIT 100",
            (status.upper(),),
        )
    else:
        rows = db.fetchall("SELECT * FROM ai_extraction_queue ORDER BY created_at DESC LIMIT 100")
    return [_serialize_queue_item(r) for r in rows]


@router.post("/queue/{item_id}/review")
def review_extraction_item(
    item_id: str,
    payload: AIReviewRequest,
    db: DB = Depends(get_db),
    user: dict = Depends(require_roles("COMMERCIAL_OPS", "FINANCE", "ADMIN")),
):
    """
    Mandatory Human-in-the-Loop Validation Gate (Section 12 p.23 & Section 17 Principle #7):
    AI-extracted records NEVER modify financial records until explicitly approved by Commercial Ops / Finance.
    """
    item = db.fetchone("SELECT * FROM ai_extraction_queue WHERE id = ?", (item_id,))
    if not item:
        raise HTTPException(status_code=404, detail="Extraction queue item not found")
    if item["status"] != "PENDING_VALIDATION":
        raise HTTPException(status_code=409, detail=f"Item has already been reviewed ({item['status']}).")

    now = utcnow_iso()
    extracted = json.loads(item["extracted_json"])

    if payload.decision == "REJECTED":
        db.execute(
            "UPDATE ai_extraction_queue SET status = 'REJECTED', reviewed_by = ?, reviewed_at = ? WHERE id = ?",
            (user["full_name"], now, item_id),
        )
        log_audit(
            db,
            actor=user,
            entity_type="ai_extraction",
            entity_id=item_id,
            action="AI_EXTRACTION_REJECTED",
            summary=f"Rejected staged {item['source_type']} extraction — no employee record modified.",
        )
        db.commit()
        return {"item": _serialize_queue_item(db.fetchone("SELECT * FROM ai_extraction_queue WHERE id = ?", (item_id,))), "applied": False}  # type: ignore

    # APPROVED -> Apply structured delta to employee's period record & recompute ROI
    emp_id = payload.override_employee_id or item["matched_employee_id"]
    if not emp_id:
        raise HTTPException(status_code=400, detail="Please assign a target employee before approving.")
    emp = db.fetchone("SELECT * FROM employees WHERE id = ?", (emp_id,))
    if not emp:
        raise HTTPException(status_code=404, detail="Target employee not found.")

    rec = db.fetchone(
        "SELECT * FROM contribution_records WHERE employee_id = ? AND period = ?",
        (emp_id, item["period"]),
    )
    if not rec:
        raise HTTPException(status_code=404, detail=f"No contribution record exists for {emp['name']} in {item['period']}.")

    rev = float(rec["revenue_attributed"])
    ngp_pct = float(rec["ngp_percentage"])
    coll_pct = float(rec["collection_percentage"])
    base_salary = float(rec["base_salary"])
    commission = float(rec["commission"])
    incentives = float(rec["incentives"])
    benefits = float(rec["benefits"])
    training_cost = float(rec["training_cost"])
    entertainment_cost = float(rec["entertainment_cost"])
    allocated_overhead = float(rec["allocated_overhead"])

    record_kind = extracted.get("record_kind", "DEAL_REVENUE")
    change_desc = ""

    if record_kind == "DEAL_REVENUE":
        delta_rev = payload.override_revenue_delta if payload.override_revenue_delta is not None else float(extracted.get("revenue") or 0.0)
        deal_ngp_pct = payload.override_ngp_pct if payload.override_ngp_pct is not None else extracted.get("ngp_percentage")
        if delta_rev > 0:
            old_ngp_amt = rev * (ngp_pct / 100.0)
            new_deal_ngp_pct = float(deal_ngp_pct) if deal_ngp_pct is not None else ngp_pct
            new_rev = rev + delta_rev
            new_ngp_amt = old_ngp_amt + (delta_rev * new_deal_ngp_pct / 100.0)
            rev = new_rev
            ngp_pct = round((new_ngp_amt / new_rev) * 100.0, 2) if new_rev > 0 else ngp_pct
            change_desc = f"+RM {delta_rev:,.0f} revenue @ {new_deal_ngp_pct}% NGP"
    else:
        exp_field = payload.override_expense_field or extracted.get("expense_field") or "entertainment_cost"
        exp_amt = payload.override_expense_amount if payload.override_expense_amount is not None else float(extracted.get("expense_amount") or 0.0)
        if exp_field == "entertainment_cost":
            entertainment_cost += exp_amt
        elif exp_field == "training_cost":
            training_cost += exp_amt
        elif exp_field == "commission":
            commission += exp_amt
        elif exp_field == "incentives":
            incentives += exp_amt
        change_desc = f"+RM {exp_amt:,.0f} to {exp_field}"

    updated_rec = upsert_contribution_record(
        db,
        employee=emp,
        period=item["period"],
        revenue_attributed=rev,
        ngp_percentage=ngp_pct,
        collection_percentage=coll_pct,
        base_salary=base_salary,
        commission=commission,
        incentives=incentives,
        benefits=benefits,
        training_cost=training_cost,
        entertainment_cost=entertainment_cost,
        allocated_overhead=allocated_overhead,
    )

    db.execute(
        """
        UPDATE ai_extraction_queue
        SET status = 'APPROVED', matched_employee_id = ?, matched_employee_name = ?,
            reviewed_by = ?, reviewed_at = ?
        WHERE id = ?
        """,
        (emp_id, emp["name"], user["full_name"], now, item_id),
    )
    log_audit(
        db,
        actor=user,
        entity_type="ai_extraction",
        entity_id=item_id,
        action="AI_EXTRACTION_APPROVED",
        summary=f"Validated & applied {change_desc} for {emp['name']} ({item['period']}) -> new ROI {updated_rec['contribution_roi']}%.",
    )
    db.commit()

    return {
        "item": _serialize_queue_item(db.fetchone("SELECT * FROM ai_extraction_queue WHERE id = ?", (item_id,))),  # type: ignore
        "applied": True,
        "updated_roi": float(updated_rec["contribution_roi"]),
        "updated_risk_level": updated_rec["risk_level"],
    }


@router.get("/patterns")
def get_performance_patterns(
    period: str = Query(default=settings.default_period),
    db: DB = Depends(get_db),
):
    return detect_performance_patterns(db, period)


def _serialize_queue_item(row: dict) -> dict:
    return {
        "id": row["id"],
        "source_type": row["source_type"],
        "raw_text": row["raw_text"],
        "extracted": json.loads(row["extracted_json"]),
        "matched_employee_id": row["matched_employee_id"],
        "matched_employee_name": row["matched_employee_name"],
        "period": row["period"],
        "confidence_score": float(row["confidence_score"]),
        "is_duplicate_suspected": bool(row["is_duplicate_suspected"]),
        "duplicate_reason": row["duplicate_reason"],
        "status": row["status"],
        "reviewed_by": row["reviewed_by"],
        "reviewed_at": row["reviewed_at"],
        "created_at": row["created_at"],
    }
