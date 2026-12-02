"""
CFO-Defensible Dual-Basis Contribution ROI Scoring, 4-Axis Sub-Scores,
Risk Engine, and Actionable Intervention Recommendation Engine.

Resolves the proposal's formula contradiction cleanly:
  1. NGP Contribution Basis (Default — matches Proposal Sec 7, 9.1, Demo Data exactly):
       NGP Amount          = Revenue Attributed * (NGP% / 100)
       Total Employee Cost = Base + Commission + Incentives + Benefits + Training + Hospitality + Overhead
       Net Contribution    = NGP Amount - Total Employee Cost
       Contribution ROI %  = (Net Contribution / Total Employee Cost) * 100

  2. Cash-Adjusted NGP Basis (Incorporates Collection Discipline per Proposal Sec 2.1 & 5.1):
       Cash-Adjusted NGP   = NGP Amount * (Collection% / 100)
       Cash Net Contrib    = Cash-Adjusted NGP - Total Employee Cost
       Cash-Adjusted ROI % = (Cash Net Contrib / Total Employee Cost) * 100
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any


def _r2(value: float) -> float:
    return round(float(value), 2)


def _r1(value: float) -> float:
    return round(float(value), 1)


def _clamp(value: float, lo: float = 0.0, hi: float = 100.0) -> float:
    return max(lo, min(hi, value))


@dataclass(frozen=True)
class ScoringResult:
    ngp_amount: float
    ebitda_contribution: float
    collected_revenue: float
    total_cost: float
    net_contribution: float
    cash_adjusted_net_contribution: float
    contribution_roi: float
    cash_adjusted_roi: float
    score_revenue_quality: float
    score_ngp_margin: float
    score_cost_efficiency: float
    score_collections: float
    composite_score: float
    risk_level: str
    cash_risk_level: str
    risk_factors: list[str]
    recommended_interventions: list[str]


def compute_employee_scoring(
    *,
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
    target_revenue: float = 3500000.0,
    target_ngp_pct: float = 22.0,
    target_collection_pct: float = 90.0,
) -> ScoringResult:
    """Deterministically compute all financial, sub-score, risk, and intervention metrics."""
    rev = max(0.0, float(revenue_attributed))
    ngp_pct = _clamp(float(ngp_percentage), 0.0, 100.0)
    coll_pct = _clamp(float(collection_percentage), 0.0, 100.0)

    total_cost = (
        max(0.0, float(base_salary))
        + max(0.0, float(commission))
        + max(0.0, float(incentives))
        + max(0.0, float(benefits))
        + max(0.0, float(training_cost))
        + max(0.0, float(entertainment_cost))
        + max(0.0, float(allocated_overhead))
    )

    ngp_amount = rev * (ngp_pct / 100.0)
    collected_revenue = rev * (coll_pct / 100.0)
    cash_adjusted_ngp = ngp_amount * (coll_pct / 100.0)

    # Pre-commercial-cost contribution defaults cleanly to NGP when EBITDA isn't separately supplied
    ebitda_val = float(ebitda_contribution) if ebitda_contribution is not None else ngp_amount

    net_contribution = ngp_amount - total_cost
    cash_adjusted_net = cash_adjusted_ngp - total_cost

    if total_cost > 0:
        contribution_roi = (net_contribution / total_cost) * 100.0
        cash_adjusted_roi = (cash_adjusted_net / total_cost) * 100.0
    else:
        contribution_roi = 0.0
        cash_adjusted_roi = 0.0

    # --- Transparent 4-Axis 0-100 Score Breakdown (Replaces prototype hardcoded 80 / 60) ---
    tgt_rev = max(1.0, float(target_revenue))
    tgt_ngp_pct = max(1.0, float(target_ngp_pct))
    tgt_ngp_amount = tgt_rev * (tgt_ngp_pct / 100.0)
    tgt_coll = max(1.0, float(target_collection_pct))

    # 1. Revenue Quality (0-100): 45% revenue target attainment + 55% NGP dollar target realization
    rev_attain = _clamp((rev / tgt_rev) * 100.0)
    ngp_realize = _clamp((ngp_amount / tgt_ngp_amount) * 100.0)
    score_revenue_quality = _clamp(0.45 * rev_attain + 0.55 * ngp_realize)

    # 2. NGP Margin Quality (0-100): NGP% normalized against role target (target = 85 pts, 1.25x target = 100 pts)
    score_ngp_margin = _clamp((ngp_pct / (tgt_ngp_pct * 1.18)) * 100.0)

    # 3. Cost Efficiency (0-100): NGP / Total Cost multiple (4.0x = 100 pts; 1.0x break-even = 25 pts)
    #    minus hospitality overspend penalty when entertainment > 6% of NGP
    if total_cost > 0:
        ngp_multiple = ngp_amount / total_cost
        base_eff = _clamp((ngp_multiple / 4.0) * 100.0)
        hosp_ratio = (entertainment_cost / ngp_amount) if ngp_amount > 0 else 1.0
        hosp_penalty = _clamp((hosp_ratio - 0.06) * 200.0, 0.0, 20.0) if hosp_ratio > 0.06 else 0.0
        score_cost_efficiency = _clamp(base_eff - hosp_penalty)
    else:
        score_cost_efficiency = 0.0

    # 4. Collection Discipline (0-100): Collection % scaled cleanly against target
    score_collections = _clamp((coll_pct / max(95.0, tgt_coll)) * 100.0)

    composite_score = (
        0.25 * score_revenue_quality
        + 0.30 * score_ngp_margin
        + 0.25 * score_cost_efficiency
        + 0.20 * score_collections
    )

    # --- Risk Identification Engine (Transparent Rule Set) ---
    risks: list[str] = []

    if contribution_roi < 50.0:
        risks.append(f"Critical ROI ({_r1(contribution_roi)}% — below 50% floor)")
    elif contribution_roi < 80.0:
        risks.append(f"ROI below target ({_r1(contribution_roi)}% vs 80% threshold)")

    if ngp_pct < 15.0:
        risks.append(f"Low NGP margin ({_r1(ngp_pct)}% — below 15% floor)")
    elif ngp_pct < tgt_ngp_pct * 0.80:
        risks.append(f"NGP margin trailing role target ({_r1(ngp_pct)}% vs {_r1(tgt_ngp_pct)}%)")

    if total_cost > 0 and ngp_amount <= total_cost * 1.15:
        risks.append(f"NGP barely covers total employee cost (RM {ngp_amount:,.0f} vs RM {total_cost:,.0f})")

    if coll_pct < 75.0:
        risks.append(f"Low collection rate ({_r1(coll_pct)}% — delayed cash realization)")
    elif coll_pct < tgt_coll - 8.0:
        risks.append(f"Collection rate trailing target ({_r1(coll_pct)}% vs {_r1(tgt_coll)}%)")

    if ngp_amount > 0 and (entertainment_cost / ngp_amount) > 0.04:
        hosp_pct_ngp = (entertainment_cost / ngp_amount) * 100.0
        risks.append(f"Elevated hospitality spend ({_r1(hosp_pct_ngp)}% of NGP)")

    if rev > 0 and total_cost > 0 and (commission + incentives) > ngp_amount * 0.30:
        risks.append("Variable pay (commission + incentives) exceeds 30% of NGP generated")

    # Classify Risk Level (NGP Basis)
    if contribution_roi < 50.0 or net_contribution <= 0:
        risk_level = "RED"
    elif contribution_roi < 80.0 or len(risks) >= 2:
        risk_level = "AMBER"
    else:
        risk_level = "GREEN"

    # Classify Risk Level (Cash-Adjusted Basis)
    if cash_adjusted_roi < 50.0 or cash_adjusted_net <= 0:
        cash_risk_level = "RED"
    elif cash_adjusted_roi < 80.0 or len(risks) >= 2:
        cash_risk_level = "AMBER"
    else:
        cash_risk_level = "GREEN"

    # --- Tailored Operational Intervention Recommendations ---
    interventions = generate_recommended_interventions(
        risk_level=risk_level,
        contribution_roi=contribution_roi,
        risk_factors=risks,
        ngp_pct=ngp_pct,
        coll_pct=coll_pct,
    )

    return ScoringResult(
        ngp_amount=_r2(ngp_amount),
        ebitda_contribution=_r2(ebitda_val),
        collected_revenue=_r2(collected_revenue),
        total_cost=_r2(total_cost),
        net_contribution=_r2(net_contribution),
        cash_adjusted_net_contribution=_r2(cash_adjusted_net),
        contribution_roi=_r1(contribution_roi),
        cash_adjusted_roi=_r1(cash_adjusted_roi),
        score_revenue_quality=_r1(score_revenue_quality),
        score_ngp_margin=_r1(score_ngp_margin),
        score_cost_efficiency=_r1(score_cost_efficiency),
        score_collections=_r1(score_collections),
        composite_score=_r1(composite_score),
        risk_level=risk_level,
        cash_risk_level=cash_risk_level,
        risk_factors=risks,
        recommended_interventions=interventions,
    )


def generate_recommended_interventions(
    *,
    risk_level: str,
    contribution_roi: float,
    risk_factors: list[str],
    ngp_pct: float,
    coll_pct: float,
) -> list[str]:
    if risk_level == "GREEN" and not risk_factors:
        return ["Performing on track — maintain current account mix and quarterly monitoring."]

    actions: list[str] = []
    joined = " ".join(risk_factors).lower()

    if contribution_roi <= 0:
        actions.append("Initiate immediate 60-day Performance Improvement Plan (PIP); review reassignment or exit if zero net contribution persists.")
    elif contribution_roi < 50:
        actions.append("Escalate to Cross-Functional Quarterly Review; enforce 60-day PIP with measurable ROI floor (>=80%).")
    elif contribution_roi < 80:
        actions.append("Schedule structured performance coaching with Department Head and set 90-day margin recovery target.")

    if "ngp margin" in joined or ngp_pct < 15.0:
        actions.append("Audit product/service mix — shift pipeline from low-margin resale toward higher-NGP managed/advisory offerings and value-based pricing.")

    if "barely covers" in joined or "variable pay" in joined:
        actions.append("Review cost structure with Finance & HR — align commission tiers to NGP margin rather than gross revenue.")

    if "collection" in joined or coll_pct < 75.0:
        actions.append("Coordinate with Finance AR team on overdue client invoices; tie variable payout milestones to collected cash.")

    if "hospitality" in joined:
        actions.append("Cap monthly hospitality & entertainment budget; require pre-approval for non-enterprise client entertainment.")

    if not actions:
        actions.append("Monitor KPI attainment monthly and review deal pipeline quality in next commercial sync.")
    return actions


def get_roi_tier(roi: float) -> str:
    """Matches Proposal Interface 1 (p.25) 4-tier distribution accurately."""
    if roi >= 200.0:
        return "EXCELLENT"
    if roi >= 100.0:
        return "GOOD"
    if roi >= 50.0:
        return "MONITOR"
    return "AT_RISK"


def build_score_breakdown_payload(record: dict[str, Any], employee: dict[str, Any]) -> list[dict[str, Any]]:
    """Return structured 4-axis breakdown with transparent formula explanations for UI interpretability."""
    return [
        {
            "key": "revenue_quality",
            "label": "Revenue Quality",
            "score": float(record["score_revenue_quality"]),
            "metric_display": f"RM {float(record['revenue_attributed']):,.0f}",
            "target_display": f"Target RM {float(employee['target_revenue']):,.0f}",
            "formula": "45% Revenue Target Attainment + 55% NGP Dollar Realization",
        },
        {
            "key": "ngp_margin",
            "label": "NGP Margin",
            "score": float(record["score_ngp_margin"]),
            "metric_display": f"{float(record['ngp_percentage']):.1f}%",
            "target_display": f"Target {float(employee['target_ngp_pct']):.1f}%",
            "formula": "NGP % normalized against 1.18× role target NGP margin",
        },
        {
            "key": "cost_efficiency",
            "label": "Cost Efficiency",
            "score": float(record["score_cost_efficiency"]),
            "metric_display": f"RM {float(record['total_cost']):,.0f}",
            "target_display": f"NGP/Cost {(float(record['ngp_amount']) / max(1.0, float(record['total_cost']))):.2f}×",
            "formula": "NGP-to-Cost coverage multiple (4.0× = 100) minus hospitality overspend penalty",
        },
        {
            "key": "collections",
            "label": "Collection Discipline",
            "score": float(record["score_collections"]),
            "metric_display": f"{float(record['collection_percentage']):.1f}%",
            "target_display": f"Target {float(employee['target_collection_pct']):.1f}%",
            "formula": "Actual collected cash percentage vs 95% benchmark",
        },
    ]
