"""Shared persistence helpers ensuring deterministic ROI & risk recalculation on every write."""
from __future__ import annotations

from datetime import datetime, timezone
import json
from typing import Any
import uuid

from ..database import DB
from .scoring import compute_employee_scoring


def utcnow_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def upsert_contribution_record(
    db: DB,
    *,
    employee: dict[str, Any],
    period: str,
    revenue_attributed: float,
    ngp_percentage: float,
    collection_percentage: float,
    base_salary: float,
    commission: float,
    incentives: float,
    benefits: float,
    training_cost: float,
    entertainment_cost: float,
    allocated_overhead: float,
    ebitda_contribution: float | None = None,
) -> dict[str, Any]:
    """Compute all derived ROI/risk metrics and insert or update the employee's period record."""
    scored = compute_employee_scoring(
        revenue_attributed=revenue_attributed,
        ngp_percentage=ngp_percentage,
        collection_percentage=collection_percentage,
        base_salary=base_salary,
        commission=commission,
        incentives=incentives,
        benefits=benefits,
        training_cost=training_cost,
        entertainment_cost=entertainment_cost,
        allocated_overhead=allocated_overhead,
        ebitda_contribution=ebitda_contribution,
        target_revenue=float(employee["target_revenue"]),
        target_ngp_pct=float(employee["target_ngp_pct"]),
        target_collection_pct=float(employee["target_collection_pct"]),
    )

    now = utcnow_iso()
    existing = db.fetchone(
        "SELECT id FROM contribution_records WHERE employee_id = ? AND period = ?",
        (employee["id"], period),
    )

    risk_json = json.dumps(scored.risk_factors)
    interv_json = json.dumps(scored.recommended_interventions)

    if existing:
        db.execute(
            """
            UPDATE contribution_records
            SET revenue_attributed = ?, ngp_percentage = ?, ngp_amount = ?, ebitda_contribution = ?,
                collection_percentage = ?, collected_revenue = ?,
                base_salary = ?, commission = ?, incentives = ?, benefits = ?,
                training_cost = ?, entertainment_cost = ?, allocated_overhead = ?,
                total_cost = ?, net_contribution = ?, cash_adjusted_net_contribution = ?,
                contribution_roi = ?, cash_adjusted_roi = ?,
                score_revenue_quality = ?, score_ngp_margin = ?, score_cost_efficiency = ?,
                score_collections = ?, composite_score = ?,
                risk_level = ?, cash_risk_level = ?,
                risk_factors_json = ?, recommended_interventions_json = ?, updated_at = ?
            WHERE id = ?
            """,
            (
                round(revenue_attributed, 2),
                round(ngp_percentage, 2),
                scored.ngp_amount,
                scored.ebitda_contribution,
                round(collection_percentage, 2),
                scored.collected_revenue,
                round(base_salary, 2),
                round(commission, 2),
                round(incentives, 2),
                round(benefits, 2),
                round(training_cost, 2),
                round(entertainment_cost, 2),
                round(allocated_overhead, 2),
                scored.total_cost,
                scored.net_contribution,
                scored.cash_adjusted_net_contribution,
                scored.contribution_roi,
                scored.cash_adjusted_roi,
                scored.score_revenue_quality,
                scored.score_ngp_margin,
                scored.score_cost_efficiency,
                scored.score_collections,
                scored.composite_score,
                scored.risk_level,
                scored.cash_risk_level,
                risk_json,
                interv_json,
                now,
                existing["id"],
            ),
        )
        rec_id = existing["id"]
    else:
        rec_id = str(uuid.uuid4())
        db.execute(
            """
            INSERT INTO contribution_records (
                id, employee_id, period,
                revenue_attributed, ngp_percentage, ngp_amount, ebitda_contribution,
                collection_percentage, collected_revenue,
                base_salary, commission, incentives, benefits,
                training_cost, entertainment_cost, allocated_overhead,
                total_cost, net_contribution, cash_adjusted_net_contribution,
                contribution_roi, cash_adjusted_roi,
                score_revenue_quality, score_ngp_margin, score_cost_efficiency,
                score_collections, composite_score,
                risk_level, cash_risk_level,
                risk_factors_json, recommended_interventions_json,
                created_at, updated_at
            ) VALUES (
                ?, ?, ?,
                ?, ?, ?, ?,
                ?, ?,
                ?, ?, ?, ?,
                ?, ?, ?,
                ?, ?, ?,
                ?, ?,
                ?, ?, ?,
                ?, ?,
                ?, ?,
                ?, ?,
                ?, ?
            )
            """,
            (
                rec_id,
                employee["id"],
                period,
                round(revenue_attributed, 2),
                round(ngp_percentage, 2),
                scored.ngp_amount,
                scored.ebitda_contribution,
                round(collection_percentage, 2),
                scored.collected_revenue,
                round(base_salary, 2),
                round(commission, 2),
                round(incentives, 2),
                round(benefits, 2),
                round(training_cost, 2),
                round(entertainment_cost, 2),
                round(allocated_overhead, 2),
                scored.total_cost,
                scored.net_contribution,
                scored.cash_adjusted_net_contribution,
                scored.contribution_roi,
                scored.cash_adjusted_roi,
                scored.score_revenue_quality,
                scored.score_ngp_margin,
                scored.score_cost_efficiency,
                scored.score_collections,
                scored.composite_score,
                scored.risk_level,
                scored.cash_risk_level,
                risk_json,
                interv_json,
                now,
                now,
            ),
        )

    return db.fetchone("SELECT * FROM contribution_records WHERE id = ?", (rec_id,))  # type: ignore


def hydrate_employee_row(row: dict[str, Any], basis: str = "ngp") -> dict[str, Any]:
    """Normalize a joined employee + contribution_record row for API serialization."""
    use_cash = basis == "cash_adjusted"
    risk_factors = json.loads(row.get("risk_factors_json") or "[]")
    interventions = json.loads(row.get("recommended_interventions_json") or "[]")
    active_net = float(row["cash_adjusted_net_contribution"]) if use_cash else float(row["net_contribution"])
    active_roi = float(row["cash_adjusted_roi"]) if use_cash else float(row["contribution_roi"])
    active_risk = row["cash_risk_level"] if use_cash else row["risk_level"]

    return {
        "employee_id": row["employee_id"],
        "employee_code": row["employee_code"],
        "name": row["name"],
        "email": row.get("email"),
        "department": row["department"],
        "role": row["role"],
        "compensation_type": row["compensation_type"],
        "status": row["status"],
        "period": row["period"],
        "target_revenue": float(row["target_revenue"]),
        "target_ngp_pct": float(row["target_ngp_pct"]),
        "target_collection_pct": float(row["target_collection_pct"]),
        "target_roi_pct": float(row["target_roi_pct"]),
        "revenue_attributed": float(row["revenue_attributed"]),
        "ngp_percentage": float(row["ngp_percentage"]),
        "ngp_amount": float(row["ngp_amount"]),
        "ebitda_contribution": float(row["ebitda_contribution"]),
        "collection_percentage": float(row["collection_percentage"]),
        "collected_revenue": float(row["collected_revenue"]),
        "base_salary": float(row["base_salary"]),
        "commission": float(row["commission"]),
        "incentives": float(row["incentives"]),
        "benefits": float(row["benefits"]),
        "training_cost": float(row["training_cost"]),
        "entertainment_cost": float(row["entertainment_cost"]),
        "allocated_overhead": float(row["allocated_overhead"]),
        "total_cost": float(row["total_cost"]),
        "net_contribution": active_net,
        "ngp_net_contribution": float(row["net_contribution"]),
        "cash_adjusted_net_contribution": float(row["cash_adjusted_net_contribution"]),
        "contribution_roi": active_roi,
        "ngp_roi": float(row["contribution_roi"]),
        "cash_adjusted_roi": float(row["cash_adjusted_roi"]),
        "score_revenue_quality": float(row["score_revenue_quality"]),
        "score_ngp_margin": float(row["score_ngp_margin"]),
        "score_cost_efficiency": float(row["score_cost_efficiency"]),
        "score_collections": float(row["score_collections"]),
        "composite_score": float(row["composite_score"]),
        "risk_level": active_risk,
        "ngp_risk_level": row["risk_level"],
        "cash_risk_level": row["cash_risk_level"],
        "risk_factors": risk_factors,
        "recommended_interventions": interventions,
        "recommended_intervention": " | ".join(interventions),
        "updated_at": row["updated_at"],
    }
