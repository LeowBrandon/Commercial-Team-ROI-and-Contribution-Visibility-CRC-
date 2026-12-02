"""Interface 5 — Exception Center API routes (management-by-exception triage)."""
from __future__ import annotations

import json
from fastapi import APIRouter, Depends, Query

from ..config import settings
from ..database import DB, get_db
from ..schemas import CalcBasis

router = APIRouter(prefix="/api/exceptions", tags=["Exception Center"])


@router.get("")
def get_exceptions(
    period: str = Query(default=settings.default_period),
    basis: CalcBasis = Query(default="ngp"),
    department: str | None = Query(default=None),
    db: DB = Depends(get_db),
):
    use_cash = basis == "cash_adjusted"
    params: list = [period]
    dept_sql = ""
    if department:
        dept_sql = " AND e.department = ?"
        params.append(department)

    rows = db.fetchall(
        f"""
        SELECT cr.*, e.employee_code, e.name, e.department, e.role, e.status
        FROM contribution_records cr
        JOIN employees e ON e.id = cr.employee_id
        WHERE cr.period = ? AND e.status != 'RELEASED' {dept_sql}
        ORDER BY cr.contribution_roi ASC
        """,
        params,
    )

    critical = []
    warning = []
    on_track = []

    for r in rows:
        risk = r["cash_risk_level"] if use_cash else r["risk_level"]
        roi = float(r["cash_adjusted_roi"] if use_cash else r["contribution_roi"])
        net = float(r["cash_adjusted_net_contribution"] if use_cash else r["net_contribution"])
        factors = json.loads(r.get("risk_factors_json") or "[]")
        item = {
            "employee_id": r["employee_id"],
            "employee_code": r["employee_code"],
            "name": r["name"],
            "department": r["department"],
            "role": r["role"],
            "status": r["status"],
            "roi": roi,
            "ngp_percentage": float(r["ngp_percentage"]),
            "collection_percentage": float(r["collection_percentage"]),
            "total_cost": float(r["total_cost"]),
            "net_contribution": net,
            "risk_factors": factors,
            "issue": " • ".join(factors) if factors else "Performing within approved KPI thresholds",
        }
        if risk == "RED":
            critical.append(item)
        elif risk == "AMBER":
            warning.append(item)
        else:
            on_track.append(item)

    critical.sort(key=lambda x: x["roi"])
    warning.sort(key=lambda x: x["roi"])
    on_track.sort(key=lambda x: x["roi"], reverse=True)

    return {
        "period": period,
        "basis": basis,
        "counts": {
            "critical": len(critical),
            "warning": len(warning),
            "on_track": len(on_track),
            "total": len(rows),
        },
        "critical": critical,
        "warning": warning,
        "on_track": on_track,
    }
