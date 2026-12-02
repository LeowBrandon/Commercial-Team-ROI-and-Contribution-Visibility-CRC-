"""Interface 4 — Intervention Workbench + Governance Audit Trail API routes."""
from __future__ import annotations

import json
import uuid
from fastapi import APIRouter, Depends, HTTPException, Query

from ..config import settings
from ..database import DB, get_db
from ..schemas import CalcBasis, InterventionCreateRequest, InterventionUpdateRequest
from ..security import require_roles
from ..services.audit import log_audit
from ..services.repository import utcnow_iso

router = APIRouter(tags=["Intervention Workbench & Governance"])


@router.get("/api/interventions")
def get_intervention_workbench(
    period: str = Query(default=settings.default_period),
    basis: CalcBasis = Query(default="ngp"),
    department: str | None = Query(default=None),
    db: DB = Depends(get_db),
):
    use_cash = basis == "cash_adjusted"
    risk_col = "cr.cash_risk_level" if use_cash else "cr.risk_level"

    params: list = [period]
    dept_sql = ""
    if department:
        dept_sql = " AND e.department = ?"
        params.append(department)

    at_risk_rows = db.fetchall(
        f"""
        SELECT cr.*, e.employee_code, e.name, e.department, e.role, e.compensation_type, e.status
        FROM contribution_records cr
        JOIN employees e ON e.id = cr.employee_id
        WHERE cr.period = ? AND e.status != 'RELEASED' AND {risk_col} IN ('RED', 'AMBER') {dept_sql}
        """,
        params,
    )

    # Fetch existing intervention tickets
    ticket_rows = db.fetchall(
        """
        SELECT i.*, e.name AS employee_name, e.employee_code, e.department, e.status AS employee_status
        FROM interventions i
        JOIN employees e ON e.id = i.employee_id
        ORDER BY i.created_at DESC
        """
    )

    open_by_emp: dict[str, int] = {}
    for t in ticket_rows:
        if t["status"] in ("OPEN", "IN_PROGRESS"):
            open_by_emp[t["employee_id"]] = open_by_emp.get(t["employee_id"], 0) + 1

    queue = []
    for r in at_risk_rows:
        risk_lvl = r["cash_risk_level"] if use_cash else r["risk_level"]
        roi = float(r["cash_adjusted_roi"] if use_cash else r["contribution_roi"])
        net = float(r["cash_adjusted_net_contribution"] if use_cash else r["net_contribution"])
        factors = json.loads(r.get("risk_factors_json") or "[]")
        recs = json.loads(r.get("recommended_interventions_json") or "[]")
        queue.append(
            {
                "employee_id": r["employee_id"],
                "employee_code": r["employee_code"],
                "name": r["name"],
                "department": r["department"],
                "role": r["role"],
                "compensation_type": r["compensation_type"],
                "status": r["status"],
                "period": r["period"],
                "risk_level": risk_lvl,
                "roi": roi,
                "net_contribution": net,
                "revenue_attributed": float(r["revenue_attributed"]),
                "ngp_percentage": float(r["ngp_percentage"]),
                "collection_percentage": float(r["collection_percentage"]),
                "total_cost": float(r["total_cost"]),
                "risk_factors": factors,
                "recommended_interventions": recs,
                "recommended_intervention": " | ".join(recs),
                "open_tickets_count": open_by_emp.get(r["employee_id"], 0),
            }
        )

    # FIXED SORT ORDER: RED (0) strictly before AMBER (1), then LOWEST ROI first (most urgent at top!)
    queue.sort(key=lambda x: (0 if x["risk_level"] == "RED" else 1, x["roi"]))

    tickets = [
        {
            "id": t["id"],
            "employee_id": t["employee_id"],
            "employee_code": t["employee_code"],
            "employee_name": t["employee_name"],
            "department": t["department"],
            "employee_status": t["employee_status"],
            "period": t["period"],
            "action_type": t["action_type"],
            "status": t["status"],
            "owner_name": t["owner_name"],
            "owner_role": t["owner_role"],
            "target_roi_pct": float(t["target_roi_pct"]) if t["target_roi_pct"] is not None else None,
            "due_days": int(t["due_days"]),
            "roi_at_creation": float(t["roi_at_creation"]),
            "notes": t["notes"],
            "outcome_notes": t["outcome_notes"],
            "created_by": t["created_by"],
            "created_at": t["created_at"],
            "updated_at": t["updated_at"],
        }
        for t in ticket_rows
    ]

    return {
        "period": period,
        "basis": basis,
        "at_risk_queue": queue,
        "tickets": tickets,
        "summary": {
            "total_requiring_action": len(queue),
            "critical_red": sum(1 for q in queue if q["risk_level"] == "RED"),
            "monitor_amber": sum(1 for q in queue if q["risk_level"] == "AMBER"),
            "open_tickets": sum(1 for t in tickets if t["status"] in ("OPEN", "IN_PROGRESS")),
            "completed_tickets": sum(1 for t in tickets if t["status"] == "COMPLETED"),
        },
    }


@router.post("/api/interventions", status_code=201)
def create_intervention(
    payload: InterventionCreateRequest,
    db: DB = Depends(get_db),
    user: dict = Depends(require_roles("COMMERCIAL_OPS", "DEPT_HEAD", "HR", "ADMIN")),
):
    # Governance safeguard (Section 8): Release/Reassign decisions require Dept Head, HR, or Admin
    if payload.action_type in ("RELEASE", "REASSIGN") and user["role"] not in ("DEPT_HEAD", "HR", "ADMIN"):
        raise HTTPException(
            status_code=403,
            detail=(
                f"Governance rule (Section 8): '{payload.action_type}' decisions require Commercial Department Head "
                f"or HR approval. Switch role to Dept Head or HR to execute."
            ),
        )

    emp = db.fetchone("SELECT * FROM employees WHERE id = ?", (payload.employee_id,))
    if not emp:
        raise HTTPException(status_code=404, detail="Employee not found")

    rec = db.fetchone(
        "SELECT contribution_roi FROM contribution_records WHERE employee_id = ? AND period = ?",
        (payload.employee_id, payload.period),
    )
    current_roi = float(rec["contribution_roi"]) if rec else 0.0

    interv_id = str(uuid.uuid4())
    now = utcnow_iso()
    owner = payload.owner_name.strip() if payload.owner_name else user["full_name"]

    db.execute(
        """
        INSERT INTO interventions (
            id, employee_id, period, action_type, status, owner_name, owner_role,
            target_roi_pct, due_days, roi_at_creation, notes, created_by, created_at, updated_at
        ) VALUES (?, ?, ?, ?, 'OPEN', ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            interv_id,
            payload.employee_id,
            payload.period,
            payload.action_type,
            owner,
            user["role"],
            payload.target_roi_pct,
            payload.due_days,
            current_roi,
            payload.notes.strip(),
            user["full_name"],
            now,
            now,
        ),
    )

    # Update employee lifecycle status when warranted
    new_status = None
    if payload.action_type == "ASSIGN_PIP":
        new_status = "PIP"
    elif payload.action_type == "REASSIGN":
        new_status = "REASSIGNED"
    elif payload.action_type == "RELEASE":
        new_status = "RELEASED"

    if new_status:
        db.execute("UPDATE employees SET status = ?, updated_at = ? WHERE id = ?", (new_status, now, payload.employee_id))

    log_audit(
        db,
        actor=user,
        entity_type="intervention",
        entity_id=interv_id,
        action=payload.action_type,
        summary=f"Recorded {payload.action_type} for {emp['name']} (ROI {current_roi}%, {payload.due_days}d timeline): {payload.notes[:160]}",
    )
    db.commit()
    return db.fetchone("SELECT * FROM interventions WHERE id = ?", (interv_id,))


@router.patch("/api/interventions/{intervention_id}")
def update_intervention_status(
    intervention_id: str,
    payload: InterventionUpdateRequest,
    db: DB = Depends(get_db),
    user: dict = Depends(require_roles("COMMERCIAL_OPS", "DEPT_HEAD", "HR", "ADMIN")),
):
    ticket = db.fetchone("SELECT * FROM interventions WHERE id = ?", (intervention_id,))
    if not ticket:
        raise HTTPException(status_code=404, detail="Intervention ticket not found")

    now = utcnow_iso()
    db.execute(
        "UPDATE interventions SET status = ?, outcome_notes = ?, updated_at = ? WHERE id = ?",
        (payload.status, payload.outcome_notes or ticket.get("outcome_notes"), now, intervention_id),
    )
    emp = db.fetchone("SELECT name FROM employees WHERE id = ?", (ticket["employee_id"],))
    emp_name = emp["name"] if emp else ticket["employee_id"]

    # If a PIP completes positively, restore employee to ACTIVE
    if ticket["action_type"] == "ASSIGN_PIP" and payload.status == "COMPLETED":
        db.execute("UPDATE employees SET status = 'ACTIVE', updated_at = ? WHERE id = ?", (now, ticket["employee_id"]))

    log_audit(
        db,
        actor=user,
        entity_type="intervention",
        entity_id=intervention_id,
        action=f"INTERVENTION_{payload.status}",
        summary=f"Marked {ticket['action_type']} for {emp_name} as {payload.status}.",
    )
    db.commit()
    return db.fetchone("SELECT * FROM interventions WHERE id = ?", (intervention_id,))


@router.get("/api/audit-logs")
def get_audit_logs(limit: int = Query(default=40, ge=1, le=200), db: DB = Depends(get_db)):
    return db.fetchall("SELECT * FROM audit_logs ORDER BY created_at DESC LIMIT ?", (limit,))
