"""
Interface 1 (Today's Commercial Health) + Component 5 (Shared Performance View)
+ Interactive Business Value / ROI Uplift Simulator (Sections 10–11).
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from ..config import settings
from ..database import DB, get_db
from ..schemas import CalcBasis, SimulatorRequest
from ..services.scoring import get_roi_tier

router = APIRouter(prefix="/api/dashboard", tags=["Commercial Health & Shared View"])


@router.get("")
def get_dashboard(
    period: str = Query(default=settings.default_period),
    basis: CalcBasis = Query(default="ngp"),
    department: str | None = Query(default=None),
    db: DB = Depends(get_db),
):
    use_cash = basis == "cash_adjusted"

    # Available periods for selector
    period_rows = db.fetchall("SELECT DISTINCT period FROM contribution_records ORDER BY period ASC")
    available_periods = [r["period"] for r in period_rows] or [settings.default_period]
    if period not in available_periods and available_periods:
        period = available_periods[-1]

    where_dept = ""
    params: list = [period]
    if department:
        where_dept = " AND e.department = ?"
        params.append(department)

    rows = db.fetchall(
        f"""
        SELECT cr.*, e.name, e.employee_code, e.department, e.role, e.compensation_type, e.status
        FROM contribution_records cr
        JOIN employees e ON e.id = cr.employee_id
        WHERE cr.period = ? AND e.status != 'RELEASED' {where_dept}
        ORDER BY cr.contribution_roi DESC
        """,
        params,
    )

    risk_dist = {"RED": 0, "AMBER": 0, "GREEN": 0}
    tier_dist = {"EXCELLENT": 0, "GOOD": 0, "MONITOR": 0, "AT_RISK": 0}

    total_revenue = 0.0
    total_ngp = 0.0
    total_collected_rev = 0.0
    total_cost = 0.0
    total_net = 0.0
    dept_map: dict[str, dict] = {}
    comp_map: dict[str, dict] = {}

    for r in rows:
        risk = r["cash_risk_level"] if use_cash else r["risk_level"]
        roi = float(r["cash_adjusted_roi"]) if use_cash else float(r["contribution_roi"])
        net = float(r["cash_adjusted_net_contribution"]) if use_cash else float(r["net_contribution"])
        rev = float(r["revenue_attributed"])
        ngp = float(r["ngp_amount"])
        coll_rev = float(r["collected_revenue"])
        cost = float(r["total_cost"])

        risk_dist[risk] = risk_dist.get(risk, 0) + 1
        tier_dist[get_roi_tier(roi)] += 1

        total_revenue += rev
        total_ngp += ngp
        total_collected_rev += coll_rev
        total_cost += cost
        total_net += net

        # Department rollup
        d = dept_map.setdefault(
            r["department"],
            {
                "department": r["department"],
                "headcount": 0,
                "at_risk_count": 0,
                "revenue": 0.0,
                "ngp": 0.0,
                "collected_revenue": 0.0,
                "total_cost": 0.0,
                "net_contribution": 0.0,
            },
        )
        d["headcount"] += 1
        if risk in ("RED", "AMBER"):
            d["at_risk_count"] += 1
        d["revenue"] += rev
        d["ngp"] += ngp
        d["collected_revenue"] += coll_rev
        d["total_cost"] += cost
        d["net_contribution"] += net

        # Compensation model rollup
        c = comp_map.setdefault(
            r["compensation_type"],
            {
                "compensation_type": r["compensation_type"],
                "headcount": 0,
                "revenue": 0.0,
                "ngp": 0.0,
                "total_cost": 0.0,
                "net_contribution": 0.0,
            },
        )
        c["headcount"] += 1
        c["revenue"] += rev
        c["ngp"] += ngp
        c["total_cost"] += cost
        c["net_contribution"] += net

    overall_roi = round((total_net / total_cost) * 100.0, 1) if total_cost > 0 else 0.0
    weighted_ngp_pct = round((total_ngp / total_revenue) * 100.0, 1) if total_revenue > 0 else 0.0
    weighted_coll_pct = round((total_collected_rev / total_revenue) * 100.0, 1) if total_revenue > 0 else 0.0

    departments_summary = []
    for d in dept_map.values():
        dept_roi = round((d["net_contribution"] / d["total_cost"]) * 100.0, 1) if d["total_cost"] > 0 else 0.0
        dept_ngp_pct = round((d["ngp"] / d["revenue"]) * 100.0, 1) if d["revenue"] > 0 else 0.0
        dept_coll_pct = round((d["collected_revenue"] / d["revenue"]) * 100.0, 1) if d["revenue"] > 0 else 0.0
        departments_summary.append(
            {
                "department": d["department"],
                "headcount": d["headcount"],
                "at_risk_count": d["at_risk_count"],
                "revenue": round(d["revenue"], 2),
                "ngp": round(d["ngp"], 2),
                "ngp_pct": dept_ngp_pct,
                "collection_pct": dept_coll_pct,
                "total_cost": round(d["total_cost"], 2),
                "net_contribution": round(d["net_contribution"], 2),
                "roi": dept_roi,
            }
        )
    departments_summary.sort(key=lambda x: x["net_contribution"], reverse=True)

    compensation_summary = []
    for c in comp_map.values():
        c_roi = round((c["net_contribution"] / c["total_cost"]) * 100.0, 1) if c["total_cost"] > 0 else 0.0
        c_ngp_pct = round((c["ngp"] / c["revenue"]) * 100.0, 1) if c["revenue"] > 0 else 0.0
        compensation_summary.append(
            {
                "compensation_type": c["compensation_type"],
                "headcount": c["headcount"],
                "revenue": round(c["revenue"], 2),
                "ngp": round(c["ngp"], 2),
                "ngp_pct": c_ngp_pct,
                "total_cost": round(c["total_cost"], 2),
                "net_contribution": round(c["net_contribution"], 2),
                "roi": c_roi,
            }
        )
    compensation_summary.sort(key=lambda x: x["roi"], reverse=True)

    # Quarterly company trend (Q1..Q4)
    trend_params: list = []
    trend_where = "WHERE e.status != 'RELEASED'"
    if department:
        trend_where += " AND e.department = ?"
        trend_params.append(department)

    trend_rows = db.fetchall(
        f"""
        SELECT
            cr.period,
            COUNT(*) AS headcount,
            SUM(cr.revenue_attributed) AS revenue,
            SUM(cr.ngp_amount) AS ngp,
            SUM(cr.collected_revenue) AS collected_revenue,
            SUM(cr.total_cost) AS total_cost,
            SUM(cr.net_contribution) AS net_ngp,
            SUM(cr.cash_adjusted_net_contribution) AS net_cash,
            SUM(CASE WHEN cr.risk_level IN ('RED','AMBER') THEN 1 ELSE 0 END) AS at_risk_ngp,
            SUM(CASE WHEN cr.cash_risk_level IN ('RED','AMBER') THEN 1 ELSE 0 END) AS at_risk_cash
        FROM contribution_records cr
        JOIN employees e ON e.id = cr.employee_id
        {trend_where}
        GROUP BY cr.period
        ORDER BY cr.period ASC
        """,
        trend_params,
    )
    quarterly_trends = []
    for t in trend_rows:
        t_cost = float(t["total_cost"] or 0.0)
        t_rev = float(t["revenue"] or 0.0)
        t_ngp = float(t["ngp"] or 0.0)
        t_net = float(t["net_cash"] if use_cash else t["net_ngp"])
        t_roi = round((t_net / t_cost) * 100.0, 1) if t_cost > 0 else 0.0
        quarterly_trends.append(
            {
                "period": t["period"],
                "headcount": int(t["headcount"]),
                "revenue": round(t_rev, 2),
                "ngp": round(t_ngp, 2),
                "ngp_pct": round((t_ngp / t_rev) * 100.0, 1) if t_rev > 0 else 0.0,
                "total_cost": round(t_cost, 2),
                "net_contribution": round(t_net, 2),
                "roi": t_roi,
                "at_risk_count": int(t["at_risk_cash"] if use_cash else t["at_risk_ngp"]),
            }
        )

    # Product line & Client segment breakdown from confirmed deals (Component 5 Company View)
    product_rows = db.fetchall(
        """
        SELECT
            product_line,
            COUNT(*) AS deals,
            SUM(deal_value) AS revenue,
            SUM(deal_value * ngp_percentage / 100.0) AS ngp
        FROM deals
        WHERE period = ? AND status = 'CONFIRMED'
        GROUP BY product_line
        ORDER BY ngp DESC
        """,
        (period,),
    )
    segment_rows = db.fetchall(
        """
        SELECT
            client_segment,
            COUNT(*) AS deals,
            SUM(deal_value) AS revenue,
            SUM(deal_value * ngp_percentage / 100.0) AS ngp
        FROM deals
        WHERE period = ? AND status = 'CONFIRMED'
        GROUP BY client_segment
        ORDER BY ngp DESC
        """,
        (period,),
    )

    all_depts = [
        r["department"]
        for r in db.fetchall("SELECT DISTINCT department FROM employees ORDER BY department ASC")
    ]
    open_interventions = db.fetchval(
        "SELECT COUNT(*) FROM interventions WHERE status IN ('OPEN', 'IN_PROGRESS')"
    ) or 0
    pending_ai = db.fetchval(
        "SELECT COUNT(*) FROM ai_extraction_queue WHERE status = 'PENDING_VALIDATION'"
    ) or 0

    return {
        "period": period,
        "basis": basis,
        "available_periods": available_periods,
        "all_departments": all_depts,
        "total_active": len(rows),
        "at_risk_count": risk_dist["RED"] + risk_dist["AMBER"],
        "critical_count": risk_dist["RED"],
        "risk_distribution": risk_dist,
        "roi_tiers": [
            {"key": "EXCELLENT", "label": "Excellent (>200%)", "count": tier_dist["EXCELLENT"], "color": "emerald"},
            {"key": "GOOD", "label": "Good (100–200%)", "count": tier_dist["GOOD"], "color": "teal"},
            {"key": "MONITOR", "label": "Monitor (50–100%)", "count": tier_dist["MONITOR"], "color": "amber"},
            {"key": "AT_RISK", "label": "At Risk (<50%)", "count": tier_dist["AT_RISK"], "color": "crimson"},
        ],
        "total_revenue": round(total_revenue, 2),
        "total_ngp": round(total_ngp, 2),
        "weighted_ngp_pct": weighted_ngp_pct,
        "total_collected_revenue": round(total_collected_rev, 2),
        "weighted_collection_pct": weighted_coll_pct,
        "total_cost": round(total_cost, 2),
        "total_net_contribution": round(total_net, 2),
        "overall_roi": overall_roi,
        "open_interventions_count": int(open_interventions),
        "pending_ai_validations": int(pending_ai),
        "departments": departments_summary,
        "compensation_models": compensation_summary,
        "quarterly_trends": quarterly_trends,
        "product_lines": [
            {
                "product_line": p["product_line"],
                "deals": int(p["deals"]),
                "revenue": round(float(p["revenue"] or 0), 2),
                "ngp": round(float(p["ngp"] or 0), 2),
                "ngp_pct": round((float(p["ngp"] or 0) / max(1.0, float(p["revenue"] or 0))) * 100.0, 1),
            }
            for p in product_rows
        ],
        "client_segments": [
            {
                "client_segment": s["client_segment"],
                "deals": int(s["deals"]),
                "revenue": round(float(s["revenue"] or 0), 2),
                "ngp": round(float(s["ngp"] or 0), 2),
                "ngp_pct": round((float(s["ngp"] or 0) / max(1.0, float(s["revenue"] or 0))) * 100.0, 1),
            }
            for s in segment_rows
        ],
    }


@router.post("/simulate")
def simulate_business_value(payload: SimulatorRequest, db: DB = Depends(get_db)):
    """
    Live Financial Impact Simulator implementing Sections 10 & 11 cleanly on actual DB numbers
    (with transparent, mathematically verified uplift calculations!).
    """
    rows = db.fetchall(
        """
        SELECT cr.*, e.name, e.department
        FROM contribution_records cr
        JOIN employees e ON e.id = cr.employee_id
        WHERE cr.period = ? AND e.status != 'RELEASED'
        """,
        (payload.period,),
    )
    if not rows:
        return {"period": payload.period, "total_full_potential": 0.0, "conservative_expected_value": 0.0}

    # 1. Underperformance uplift (lifting <80% ROI staff toward target ROI)
    low_roi_rows = [r for r in rows if float(r["contribution_roi"]) < 80.0]
    underperf_uplift = 0.0
    for r in low_roi_rows:
        cost = float(r["total_cost"])
        cur_roi = float(r["contribution_roi"])
        delta_pp = max(0.0, payload.low_roi_target_pct - cur_roi)
        underperf_uplift += cost * (delta_pp / 100.0)

    # 2. Revenue quality uplift (improving NGP margin on low-NGP <20% accounts)
    low_ngp_rows = [r for r in rows if float(r["ngp_percentage"]) < 20.0]
    low_ngp_revenue = sum(float(r["revenue_attributed"]) for r in low_ngp_rows)
    ngp_uplift = low_ngp_revenue * (payload.low_ngp_margin_uplift_pp / 100.0)

    # 3. Compensation & hospitality optimization on low-ROI cohort
    low_roi_variable_and_hosp = sum(
        float(r["commission"]) + float(r["incentives"]) + float(r["entertainment_cost"])
        for r in low_roi_rows
    )
    comp_savings = low_roi_variable_and_hosp * (payload.cost_optimization_pct / 100.0)

    # 4. Working capital / cash collection acceleration
    uncollected_ngp = sum(
        float(r["ngp_amount"]) * max(0.0, (100.0 - float(r["collection_percentage"]))) / 100.0
        for r in rows
    )
    collection_gain = min(
        uncollected_ngp,
        sum(float(r["ngp_amount"]) for r in rows) * (payload.collection_uplift_pp / 100.0),
    )

    total_potential = underperf_uplift + ngp_uplift + comp_savings + collection_gain
    capture = payload.conservative_capture_pct / 100.0

    current_net = sum(float(r["net_contribution"]) for r in rows)
    current_cost = sum(float(r["total_cost"]) for r in rows)
    current_roi = round((current_net / current_cost) * 100.0, 1) if current_cost > 0 else 0.0
    projected_net = current_net + (total_potential * capture)
    projected_cost = max(1.0, current_cost - (comp_savings * capture))
    projected_roi = round((projected_net / projected_cost) * 100.0, 1)

    return {
        "period": payload.period,
        "low_roi_employee_count": len(low_roi_rows),
        "low_ngp_revenue_base": round(low_ngp_revenue, 2),
        "current_net_contribution": round(current_net, 2),
        "current_roi": current_roi,
        "projected_net_contribution": round(projected_net, 2),
        "projected_roi": projected_roi,
        "roi_delta_pp": round(projected_roi - current_roi, 1),
        "breakdown": [
            {
                "driver": "Underperformance Remediation (ROI < 80%)",
                "full_potential": round(underperf_uplift, 2),
                "conservative_value": round(underperf_uplift * capture, 2),
            },
            {
                "driver": "Revenue Quality (Low-NGP Margin Expansion)",
                "full_potential": round(ngp_uplift, 2),
                "conservative_value": round(ngp_uplift * capture, 2),
            },
            {
                "driver": "Compensation & Hospitality Cost Efficiency",
                "full_potential": round(comp_savings, 2),
                "conservative_value": round(comp_savings * capture, 2),
            },
            {
                "driver": "Collection Acceleration (Cash NGP Realization)",
                "full_potential": round(collection_gain, 2),
                "conservative_value": round(collection_gain * capture, 2),
            },
        ],
        "total_full_potential": round(total_potential, 2),
        "conservative_expected_value": round(total_potential * capture, 2),
        "conservative_capture_pct": payload.conservative_capture_pct,
    }
