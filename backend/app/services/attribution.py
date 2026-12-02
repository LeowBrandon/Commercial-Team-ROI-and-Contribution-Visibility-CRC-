"""
Component 4 — Attribution Workbench Service.
Provides zero-double-counting deal attribution templates (exact 100.00% enforcement)
and optional synchronization to employee contribution records.
"""
from __future__ import annotations

from typing import Any
import uuid

from ..database import DB
from .repository import upsert_contribution_record, utcnow_iso

SCENARIO_TEMPLATES: dict[str, dict[str, Any]] = {
    "SINGLE_SALES": {
        "code": "SINGLE_SALES",
        "label": "Single Sales Owner",
        "description": "100% attributed to primary Account Manager / Sales Owner.",
        "default_roles": [{"function_role": "Sales", "allocation_pct": 100.0}],
    },
    "SALES_SUPPORT": {
        "code": "SALES_SUPPORT",
        "label": "Sales + Sales Support",
        "description": "Standard 70% Sales / 30% Sales Support split per CRC Proposal Framework.",
        "default_roles": [
            {"function_role": "Sales", "allocation_pct": 70.0},
            {"function_role": "Sales Support", "allocation_pct": 30.0},
        ],
    },
    "SALES_PRODUCT_CONSULTING": {
        "code": "SALES_PRODUCT_CONSULTING",
        "label": "Sales + Product + Consulting",
        "description": "Cross-functional 40% Sales / 30% Product / 30% Consulting split.",
        "default_roles": [
            {"function_role": "Sales", "allocation_pct": 40.0},
            {"function_role": "Product", "allocation_pct": 30.0},
            {"function_role": "Consulting", "allocation_pct": 30.0},
        ],
    },
    "MULTI_SUPPORT_WEIGHTED": {
        "code": "MULTI_SUPPORT_WEIGHTED",
        "label": "Sales + Multiple Support (Hours-Weighted)",
        "description": "Objective proportional allocation weighted by verified hours invested (avoids circular ROI bias).",
        "default_roles": [
            {"function_role": "Sales", "allocation_pct": 50.0},
            {"function_role": "Sales Support", "allocation_pct": 25.0},
            {"function_role": "Consulting", "allocation_pct": 25.0},
        ],
    },
    "MULTI_TEAM_DELIVERY": {
        "code": "MULTI_TEAM_DELIVERY",
        "label": "Project Delivery Involving Multiple Teams",
        "description": "Allocation based on delivery milestone ownership and logged project hours.",
        "default_roles": [
            {"function_role": "Sales", "allocation_pct": 30.0},
            {"function_role": "Consulting", "allocation_pct": 45.0},
            {"function_role": "Product", "allocation_pct": 25.0},
        ],
    },
}


def compute_hours_weighted_splits(hours_list: list[float]) -> list[float]:
    total_hours = sum(max(0.0, h) for h in hours_list)
    if total_hours <= 0 or not hours_list:
        n = max(1, len(hours_list))
        base = round(100.0 / n, 2)
        res = [base] * n
        res[0] = round(100.0 - sum(res[1:]), 2)
        return res
    raw = [round((max(0.0, h) / total_hours) * 100.0, 2) for h in hours_list]
    diff = round(100.0 - sum(raw), 2)
    if raw:
        raw[0] = round(raw[0] + diff, 2)
    return raw


def save_deal_splits(
    db: DB,
    *,
    deal_id: str,
    deal_value: float,
    ngp_percentage: float,
    splits: list[dict[str, Any]],
) -> None:
    db.execute("DELETE FROM deal_attributions WHERE deal_id = ?", (deal_id,))
    ngp_total = deal_value * (ngp_percentage / 100.0)
    for split in splits:
        pct = float(split["allocation_pct"])
        attr_rev = round(deal_value * (pct / 100.0), 2)
        attr_ngp = round(ngp_total * (pct / 100.0), 2)
        db.execute(
            """
            INSERT INTO deal_attributions (
                id, deal_id, employee_id, function_role, allocation_pct,
                hours_invested, attributed_revenue, attributed_ngp, rationale
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                str(uuid.uuid4()),
                deal_id,
                split["employee_id"],
                split["function_role"],
                round(pct, 2),
                round(float(split.get("hours_invested", 0.0)), 2),
                attr_rev,
                attr_ngp,
                split.get("rationale") or "",
            ),
        )


def sync_attributions_to_period(db: DB, period: str, employee_ids: list[str] | None = None) -> list[str]:
    """
    Reconcile confirmed deal attributions into participating employees' period records.
    Preserves existing costs while updating attributed revenue, weighted NGP%, and weighted collection%.
    """
    where_emp = ""
    params: list[Any] = [period]
    if employee_ids:
        placeholders = ",".join("?" for _ in employee_ids)
        where_emp = f" AND da.employee_id IN ({placeholders})"
        params.extend(employee_ids)

    rows = db.fetchall(
        f"""
        SELECT
            da.employee_id,
            SUM(da.attributed_revenue) AS total_rev,
            SUM(da.attributed_ngp) AS total_ngp,
            SUM(da.attributed_revenue * d.collection_percentage / 100.0) AS total_collected
        FROM deal_attributions da
        JOIN deals d ON d.id = da.deal_id
        WHERE d.period = ? AND d.status = 'CONFIRMED' {where_emp}
        GROUP BY da.employee_id
        """,
        params,
    )

    updated_ids: list[str] = []
    for agg in rows:
        emp = db.fetchone("SELECT * FROM employees WHERE id = ?", (agg["employee_id"],))
        rec = db.fetchone(
            "SELECT * FROM contribution_records WHERE employee_id = ? AND period = ?",
            (agg["employee_id"], period),
        )
        if not emp or not rec:
            continue
        tot_rev = float(agg["total_rev"] or 0.0)
        if tot_rev <= 0:
            continue
        weighted_ngp = round((float(agg["total_ngp"] or 0.0) / tot_rev) * 100.0, 2)
        weighted_coll = round((float(agg["total_collected"] or 0.0) / tot_rev) * 100.0, 2)

        upsert_contribution_record(
            db,
            employee=emp,
            period=period,
            revenue_attributed=tot_rev,
            ngp_percentage=weighted_ngp,
            collection_percentage=weighted_coll,
            base_salary=float(rec["base_salary"]),
            commission=float(rec["commission"]),
            incentives=float(rec["incentives"]),
            benefits=float(rec["benefits"]),
            training_cost=float(rec["training_cost"]),
            entertainment_cost=float(rec["entertainment_cost"]),
            allocated_overhead=float(rec["allocated_overhead"]),
        )
        updated_ids.append(emp["id"])

    return updated_ids


def fetch_deals_with_splits(db: DB, period: str) -> list[dict[str, Any]]:
    deals = db.fetchall(
        "SELECT * FROM deals WHERE period = ? ORDER BY deal_value DESC, deal_code ASC",
        (period,),
    )
    if not deals:
        return []

    deal_ids = [d["id"] for d in deals]
    placeholders = ",".join("?" for _ in deal_ids)
    split_rows = db.fetchall(
        f"""
        SELECT da.*, e.name AS employee_name, e.department AS employee_department, e.employee_code
        FROM deal_attributions da
        JOIN employees e ON e.id = da.employee_id
        WHERE da.deal_id IN ({placeholders})
        ORDER BY da.allocation_pct DESC
        """,
        deal_ids,
    )
    by_deal: dict[str, list[dict[str, Any]]] = {did: [] for did in deal_ids}
    for s in split_rows:
        by_deal[s["deal_id"]].append(
            {
                "id": s["id"],
                "employee_id": s["employee_id"],
                "employee_code": s["employee_code"],
                "employee_name": s["employee_name"],
                "employee_department": s["employee_department"],
                "function_role": s["function_role"],
                "allocation_pct": float(s["allocation_pct"]),
                "hours_invested": float(s["hours_invested"]),
                "attributed_revenue": float(s["attributed_revenue"]),
                "attributed_ngp": float(s["attributed_ngp"]),
                "rationale": s["rationale"] or "",
            }
        )

    result = []
    for d in deals:
        splits = by_deal.get(d["id"], [])
        total_pct = round(sum(s["allocation_pct"] for s in splits), 2)
        val = float(d["deal_value"])
        ngp_pct = float(d["ngp_percentage"])
        result.append(
            {
                "id": d["id"],
                "deal_code": d["deal_code"],
                "deal_name": d["deal_name"],
                "client_name": d["client_name"],
                "client_segment": d["client_segment"],
                "product_line": d["product_line"],
                "period": d["period"],
                "deal_value": val,
                "ngp_percentage": ngp_pct,
                "ngp_amount": round(val * ngp_pct / 100.0, 2),
                "collection_percentage": float(d["collection_percentage"]),
                "scenario_type": d["scenario_type"],
                "status": d["status"],
                "notes": d["notes"] or "",
                "total_allocated_pct": total_pct,
                "is_balanced": abs(total_pct - 100.0) <= 0.05,
                "splits": splits,
                "updated_at": d["updated_at"],
            }
        )
    return result
