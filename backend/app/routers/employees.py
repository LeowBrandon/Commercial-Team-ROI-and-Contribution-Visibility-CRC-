"""
Interface 2 (Employee Contribution Register) + Interface 3 (Contribution ROI 360 View)
+ Component 1 Unified Employee Record CRUD.
"""
from __future__ import annotations

import uuid
from fastapi import APIRouter, Depends, HTTPException, Query

from ..config import settings
from ..database import DB, get_db
from ..schemas import CalcBasis, EmployeeCreateRequest, EmployeeUpdateRequest
from ..security import require_roles
from ..services.audit import log_audit
from ..services.repository import hydrate_employee_row, upsert_contribution_record, utcnow_iso
from ..services.scoring import build_score_breakdown_payload

router = APIRouter(prefix="/api/employees", tags=["Employee Contribution Register"])

SORT_COLUMN_MAP = {
    "name": "e.name",
    "department": "e.department",
    "revenue_attributed": "cr.revenue_attributed",
    "ngp_percentage": "cr.ngp_percentage",
    "collection_percentage": "cr.collection_percentage",
    "total_cost": "cr.total_cost",
    "net_contribution": "cr.net_contribution",
    "contribution_roi": "cr.contribution_roi",
    "composite_score": "cr.composite_score",
}


@router.get("")
def list_employees(
    period: str = Query(default=settings.default_period),
    basis: CalcBasis = Query(default="ngp"),
    department: str | None = Query(default=None),
    risk: str | None = Query(default=None),
    compensation_type: str | None = Query(default=None),
    status: str | None = Query(default=None),
    search: str | None = Query(default=None),
    sort_by: str = Query(default="contribution_roi"),
    sort_dir: str = Query(default="desc"),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: DB = Depends(get_db),
):
    risk_col = "cr.cash_risk_level" if basis == "cash_adjusted" else "cr.risk_level"
    roi_col = "cr.cash_adjusted_roi" if basis == "cash_adjusted" else "cr.contribution_roi"
    net_col = "cr.cash_adjusted_net_contribution" if basis == "cash_adjusted" else "cr.net_contribution"

    clauses = ["cr.period = ?"]
    params: list = [period]

    if department:
        clauses.append("e.department = ?")
        params.append(department)
    if risk:
        clauses.append(f"{risk_col} = ?")
        params.append(risk.upper())
    if compensation_type:
        clauses.append("e.compensation_type = ?")
        params.append(compensation_type)
    if status:
        clauses.append("e.status = ?")
        params.append(status.upper())
    else:
        clauses.append("e.status != 'RELEASED'")
    if search:
        like = f"%{search.strip()}%"
        clauses.append("(LOWER(e.name) LIKE LOWER(?) OR LOWER(e.department) LIKE LOWER(?) OR LOWER(e.employee_code) LIKE LOWER(?) OR LOWER(e.role) LIKE LOWER(?))")
        params.extend([like, like, like, like])

    where_sql = " AND ".join(clauses)

    if sort_by == "contribution_roi":
        order_col = roi_col
    elif sort_by == "net_contribution":
        order_col = net_col
    else:
        order_col = SORT_COLUMN_MAP.get(sort_by, roi_col)
    direction = "ASC" if sort_dir.lower() == "asc" else "DESC"

    total = db.fetchval(
        f"""
        SELECT COUNT(*)
        FROM contribution_records cr
        JOIN employees e ON e.id = cr.employee_id
        WHERE {where_sql}
        """,
        params,
    ) or 0

    rows = db.fetchall(
        f"""
        SELECT cr.*, e.employee_code, e.name, e.email, e.department, e.role,
               e.compensation_type, e.status,
               e.target_revenue, e.target_ngp_pct, e.target_collection_pct, e.target_roi_pct
        FROM contribution_records cr
        JOIN employees e ON e.id = cr.employee_id
        WHERE {where_sql}
        ORDER BY {order_col} {direction}, e.name ASC
        LIMIT ? OFFSET ?
        """,
        params + [limit, offset],
    )

    items = [hydrate_employee_row(r, basis=basis) for r in rows]
    return {"items": items, "total": int(total), "period": period, "basis": basis}


@router.post("", status_code=201)
def create_employee(
    payload: EmployeeCreateRequest,
    db: DB = Depends(get_db),
    user: dict = Depends(require_roles("COMMERCIAL_OPS", "FINANCE", "HR", "ADMIN")),
):
    now = utcnow_iso()
    emp_id = str(uuid.uuid4())
    if payload.employee_code:
        code = payload.employee_code.strip().upper()
        if db.fetchone("SELECT id FROM employees WHERE employee_code = ?", (code,)):
            raise HTTPException(status_code=409, detail=f"Employee code '{code}' already exists.")
    else:
        count = db.fetchval("SELECT COUNT(*) FROM employees") or 0
        code = f"EMP-{420 + int(count) + 1:05d}"

    db.execute(
        """
        INSERT INTO employees (
            id, employee_code, name, email, department, role, compensation_type, status,
            target_revenue, target_ngp_pct, target_collection_pct, target_roi_pct,
            created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            emp_id,
            code,
            payload.name.strip(),
            payload.email,
            payload.department.strip(),
            payload.role.strip(),
            payload.compensation_type,
            payload.status,
            payload.target_revenue,
            payload.target_ngp_pct,
            payload.target_collection_pct,
            payload.target_roi_pct,
            now,
            now,
        ),
    )
    emp = db.fetchone("SELECT * FROM employees WHERE id = ?", (emp_id,))
    rec = upsert_contribution_record(
        db,
        employee=emp,  # type: ignore
        period=payload.period,
        revenue_attributed=payload.revenue_attributed,
        ngp_percentage=payload.ngp_percentage,
        collection_percentage=payload.collection_percentage,
        base_salary=payload.base_salary,
        commission=payload.commission,
        incentives=payload.incentives,
        benefits=payload.benefits,
        training_cost=payload.training_cost,
        entertainment_cost=payload.entertainment_cost,
        allocated_overhead=payload.allocated_overhead,
        ebitda_contribution=payload.ebitda_contribution,
    )
    log_audit(
        db,
        actor=user,
        entity_type="employee",
        entity_id=emp_id,
        action="CREATE_EMPLOYEE",
        summary=f"Created commercial record for {payload.name} ({code}, {payload.department}) for {payload.period}.",
    )
    db.commit()

    joined = {**emp, **rec}  # type: ignore
    joined["employee_id"] = emp_id
    return hydrate_employee_row(joined)


@router.get("/{employee_id}")
def get_employee_detail(
    employee_id: str,
    period: str = Query(default=settings.default_period),
    basis: CalcBasis = Query(default="ngp"),
    db: DB = Depends(get_db),
):
    emp = db.fetchone("SELECT * FROM employees WHERE id = ?", (employee_id,))
    if not emp:
        raise HTTPException(status_code=404, detail="Employee not found")

    rec = db.fetchone(
        "SELECT * FROM contribution_records WHERE employee_id = ? AND period = ?",
        (employee_id, period),
    )
    if not rec:
        rec = db.fetchone(
            "SELECT * FROM contribution_records WHERE employee_id = ? ORDER BY period DESC LIMIT 1",
            (employee_id,),
        )
    if not rec:
        raise HTTPException(status_code=404, detail="No contribution records found for employee")

    joined = {**emp, **rec}
    joined["employee_id"] = emp["id"]
    detail = hydrate_employee_row(joined, basis=basis)

    # Department benchmark for comparison (as shown in Proposal Interface 3: "15% vs 23%")
    dept_bench = db.fetchone(
        """
        SELECT
            AVG(cr.ngp_percentage) AS avg_ngp_pct,
            AVG(cr.collection_percentage) AS avg_collection_pct,
            AVG(cr.contribution_roi) AS avg_roi,
            AVG(cr.total_cost) AS avg_total_cost
        FROM contribution_records cr
        JOIN employees e ON e.id = cr.employee_id
        WHERE cr.period = ? AND e.department = ? AND e.status != 'RELEASED'
        """,
        (rec["period"], emp["department"]),
    )

    # Quarterly history across all periods
    history_rows = db.fetchall(
        """
        SELECT period, revenue_attributed, ngp_percentage, ngp_amount, collection_percentage,
               total_cost, net_contribution, cash_adjusted_net_contribution,
               contribution_roi, cash_adjusted_roi, composite_score, risk_level
        FROM contribution_records
        WHERE employee_id = ?
        ORDER BY period ASC
        """,
        (employee_id,),
    )

    # Attributed deals for this period
    deal_rows = db.fetchall(
        """
        SELECT d.id, d.deal_code, d.deal_name, d.client_name, d.product_line, d.client_segment,
               d.deal_value, d.ngp_percentage, d.collection_percentage, d.status,
               da.function_role, da.allocation_pct, da.hours_invested,
               da.attributed_revenue, da.attributed_ngp, da.rationale
        FROM deal_attributions da
        JOIN deals d ON d.id = da.deal_id
        WHERE da.employee_id = ? AND d.period = ?
        ORDER BY da.attributed_revenue DESC
        """,
        (employee_id, rec["period"]),
    )

    # Intervention history
    intervention_rows = db.fetchall(
        "SELECT * FROM interventions WHERE employee_id = ? ORDER BY created_at DESC",
        (employee_id,),
    )

    detail["score_breakdown"] = build_score_breakdown_payload(rec, emp)
    detail["cost_breakdown"] = [
        {"key": "base_salary", "label": "Base Salary", "amount": float(rec["base_salary"]), "source": "HR / Payroll"},
        {"key": "commission", "label": "Commission", "amount": float(rec["commission"]), "source": "HR / Sales Ops"},
        {"key": "incentives", "label": "Incentives / Bonus", "amount": float(rec["incentives"]), "source": "HR"},
        {"key": "benefits", "label": "Benefits (EPF/SOCSO/EIS)", "amount": float(rec["benefits"]), "source": "HR / Payroll"},
        {"key": "training_cost", "label": "Training & Dev", "amount": float(rec["training_cost"]), "source": "L&D"},
        {"key": "entertainment_cost", "label": "Hospitality", "amount": float(rec["entertainment_cost"]), "source": "Finance / Expense"},
        {"key": "allocated_overhead", "label": "Allocated Overhead", "amount": float(rec["allocated_overhead"]), "source": "Finance"},
    ]
    detail["department_benchmark"] = {
        "department": emp["department"],
        "avg_ngp_pct": round(float(dept_bench["avg_ngp_pct"] or 0.0), 1) if dept_bench else 0.0,
        "avg_collection_pct": round(float(dept_bench["avg_collection_pct"] or 0.0), 1) if dept_bench else 0.0,
        "avg_roi": round(float(dept_bench["avg_roi"] or 0.0), 1) if dept_bench else 0.0,
        "avg_total_cost": round(float(dept_bench["avg_total_cost"] or 0.0), 2) if dept_bench else 0.0,
    }
    detail["quarterly_history"] = [
        {
            "period": h["period"],
            "revenue_attributed": float(h["revenue_attributed"]),
            "ngp_percentage": float(h["ngp_percentage"]),
            "ngp_amount": float(h["ngp_amount"]),
            "collection_percentage": float(h["collection_percentage"]),
            "total_cost": float(h["total_cost"]),
            "net_contribution": float(h["cash_adjusted_net_contribution"] if basis == "cash_adjusted" else h["net_contribution"]),
            "contribution_roi": float(h["cash_adjusted_roi"] if basis == "cash_adjusted" else h["contribution_roi"]),
            "composite_score": float(h["composite_score"]),
            "risk_level": h["risk_level"],
        }
        for h in history_rows
    ]
    detail["attributed_deals"] = [
        {
            "deal_id": d["id"],
            "deal_code": d["deal_code"],
            "deal_name": d["deal_name"],
            "client_name": d["client_name"],
            "product_line": d["product_line"],
            "client_segment": d["client_segment"],
            "deal_value": float(d["deal_value"]),
            "ngp_percentage": float(d["ngp_percentage"]),
            "function_role": d["function_role"],
            "allocation_pct": float(d["allocation_pct"]),
            "hours_invested": float(d["hours_invested"]),
            "attributed_revenue": float(d["attributed_revenue"]),
            "attributed_ngp": float(d["attributed_ngp"]),
            "rationale": d["rationale"] or "",
        }
        for d in deal_rows
    ]
    detail["interventions_history"] = [
        {
            "id": i["id"],
            "period": i["period"],
            "action_type": i["action_type"],
            "status": i["status"],
            "owner_name": i["owner_name"],
            "owner_role": i["owner_role"],
            "target_roi_pct": float(i["target_roi_pct"]) if i["target_roi_pct"] is not None else None,
            "due_days": int(i["due_days"]),
            "roi_at_creation": float(i["roi_at_creation"]),
            "notes": i["notes"],
            "outcome_notes": i["outcome_notes"],
            "created_by": i["created_by"],
            "created_at": i["created_at"],
        }
        for i in intervention_rows
    ]
    return detail


@router.patch("/{employee_id}")
def update_employee(
    employee_id: str,
    payload: EmployeeUpdateRequest,
    db: DB = Depends(get_db),
    user: dict = Depends(require_roles("COMMERCIAL_OPS", "FINANCE", "HR", "ADMIN")),
):
    emp = db.fetchone("SELECT * FROM employees WHERE id = ?", (employee_id,))
    if not emp:
        raise HTTPException(status_code=404, detail="Employee not found")

    now = utcnow_iso()
    emp_fields = (
        "name",
        "email",
        "department",
        "role",
        "compensation_type",
        "status",
        "target_revenue",
        "target_ngp_pct",
        "target_collection_pct",
        "target_roi_pct",
    )
    updates = {}
    for f in emp_fields:
        val = getattr(payload, f)
        if val is not None:
            updates[f] = val
    if updates:
        set_sql = ", ".join(f"{k} = ?" for k in updates)
        db.execute(
            f"UPDATE employees SET {set_sql}, updated_at = ? WHERE id = ?",
            list(updates.values()) + [now, employee_id],
        )
        emp = db.fetchone("SELECT * FROM employees WHERE id = ?", (employee_id,))

    rec = db.fetchone(
        "SELECT * FROM contribution_records WHERE employee_id = ? AND period = ?",
        (employee_id, payload.period),
    )
    base_rec = rec or db.fetchone(
        "SELECT * FROM contribution_records WHERE employee_id = ? ORDER BY period DESC LIMIT 1",
        (employee_id,),
    )

    def _pick(field: str, default: float = 0.0) -> float:
        val = getattr(payload, field)
        if val is not None:
            return float(val)
        return float(base_rec[field]) if base_rec and base_rec.get(field) is not None else default

    updated_rec = upsert_contribution_record(
        db,
        employee=emp,  # type: ignore
        period=payload.period,
        revenue_attributed=_pick("revenue_attributed"),
        ngp_percentage=_pick("ngp_percentage"),
        collection_percentage=_pick("collection_percentage", 90.0),
        base_salary=_pick("base_salary"),
        commission=_pick("commission"),
        incentives=_pick("incentives"),
        benefits=_pick("benefits"),
        training_cost=_pick("training_cost"),
        entertainment_cost=_pick("entertainment_cost"),
        allocated_overhead=_pick("allocated_overhead"),
        ebitda_contribution=payload.ebitda_contribution,
    )

    log_audit(
        db,
        actor=user,
        entity_type="employee",
        entity_id=employee_id,
        action="UPDATE_EMPLOYEE",
        summary=f"Updated {emp['name']} ({payload.period}) — recalculated ROI: {updated_rec['contribution_roi']}% ({updated_rec['risk_level']}).",
    )
    db.commit()

    joined = {**emp, **updated_rec}  # type: ignore
    joined["employee_id"] = employee_id
    return hydrate_employee_row(joined)


@router.delete("/{employee_id}")
def delete_employee(
    employee_id: str,
    db: DB = Depends(get_db),
    user: dict = Depends(require_roles("COMMERCIAL_OPS", "ADMIN")),
):
    emp = db.fetchone("SELECT * FROM employees WHERE id = ?", (employee_id,))
    if not emp:
        raise HTTPException(status_code=404, detail="Employee not found")
    db.execute("DELETE FROM employees WHERE id = ?", (employee_id,))
    log_audit(
        db,
        actor=user,
        entity_type="employee",
        entity_id=employee_id,
        action="DELETE_EMPLOYEE",
        summary=f"Deleted employee record {emp['name']} ({emp['employee_code']}).",
    )
    db.commit()
    return {"deleted": True, "employee_id": employee_id}
