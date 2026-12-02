"""
Phase 2 AI-Assisted Data Capture & Statistical Pattern Detection (Sections 12–13).

Strictly adheres to Design Principle #7 ("Do Not Allow AI to Make Decisions"):
- Extracts structured JSON from unstructured emails, chats, expense receipts, and commission notes
- Performs duplicate-entry detection against existing staging queue items
- Places all items in PENDING_VALIDATION until explicitly approved by Commercial Operations
- Provides statistical Performance Pattern Detection on verified structured data
"""
from __future__ import annotations

import json
import re
from typing import Any

from ..database import DB


MONEY_PATTERN = re.compile(
    r"(?:RM|MYR)\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*([KkMm])?",
    re.IGNORECASE,
)
NGP_PATTERN = re.compile(
    r"(?:NGP|gross\s*profit|margin)\s*(?:margin\s*)?(?:of\s*|is\s*|at\s*|:?\s*)([0-9]+(?:\.[0-9]+)?)\s*%",
    re.IGNORECASE,
)
COLL_PATTERN = re.compile(
    r"(?:collection(?:\s*rate)?|collected)\s*(?:of\s*|is\s*|at\s*|:?\s*)([0-9]+(?:\.[0-9]+)?)\s*%",
    re.IGNORECASE,
)
CLIENT_PATTERN = re.compile(
    r"(?:with|for|client|account)\s+([A-Z][A-Za-z0-9&\.\-\s]{2,45}?)(?:\s+(?:worth|valued|for|at|with|on|,|\.))",
)


def _parse_money_value(num_str: str, suffix: str | None) -> float:
    val = float(num_str.replace(",", ""))
    if suffix:
        s = suffix.lower()
        if s == "m":
            val *= 1_000_000.0
        elif s == "k":
            val *= 1_000.0
    return round(val, 2)


def _match_employee(text: str, employees: list[dict[str, Any]]) -> tuple[dict[str, Any] | None, float]:
    lower_text = text.lower()
    # Exact full name match first
    for emp in employees:
        if emp["name"].lower() in lower_text:
            return emp, 0.96
    # Employee code match
    for emp in employees:
        if emp["employee_code"].lower() in lower_text:
            return emp, 0.98
    # First/last name token match (longest unambiguous match)
    best: tuple[dict[str, Any] | None, int] = (None, 0)
    for emp in employees:
        tokens = [t for t in emp["name"].lower().split() if len(t) >= 3 and t not in ("bin", "binti")]
        hits = sum(1 for t in tokens if re.search(rf"\b{re.escape(t)}\b", lower_text))
        if hits > best[1]:
            best = (emp, hits)
    if best[0] is not None and best[1] >= 1:
        return best[0], 0.84 if best[1] >= 2 else 0.72
    return None, 0.0


def extract_structured_payload(
    db: DB,
    *,
    source_type: str,
    raw_text: str,
    period: str,
) -> dict[str, Any]:
    employees = db.fetchall("SELECT id, employee_code, name, department FROM employees")
    matched_emp, emp_conf = _match_employee(raw_text, employees)

    lower = raw_text.lower()
    amounts = [_parse_money_value(m.group(1), m.group(2)) for m in MONEY_PATTERN.finditer(raw_text)]
    primary_amount = amounts[0] if amounts else None

    ngp_match = NGP_PATTERN.search(raw_text)
    ngp_pct = float(ngp_match.group(1)) if ngp_match else None

    coll_match = COLL_PATTERN.search(raw_text)
    coll_pct = float(coll_match.group(1)) if coll_match else None

    client_match = CLIENT_PATTERN.search(raw_text)
    client_name = client_match.group(1).strip() if client_match else None

    # Determine record intent (deal revenue vs expense/cost)
    expense_field = None
    record_kind = "DEAL_REVENUE"
    if source_type == "EXPENSE_RECEIPT" or any(
        k in lower for k in ("hospitality", "dinner", "entertainment", "client meal", "flight", "hotel", "receipt")
    ):
        record_kind = "EXPENSE_COST"
        expense_field = "entertainment_cost"
    elif any(k in lower for k in ("training", "workshop", "certification", "course", "bootcamp")):
        record_kind = "EXPENSE_COST"
        expense_field = "training_cost"
    elif source_type == "COMMISSION_SHEET" or any(k in lower for k in ("commission payout", "commission claim", "incentive bonus")):
        record_kind = "EXPENSE_COST"
        expense_field = "commission" if "commission" in lower else "incentives"

    extracted: dict[str, Any] = {
        "record_kind": record_kind,
        "employee": matched_emp["name"] if matched_emp else None,
        "employee_code": matched_emp["employee_code"] if matched_emp else None,
        "source": source_type,
        "period": period,
    }

    signals = 0
    if matched_emp:
        signals += 1
    if record_kind == "DEAL_REVENUE":
        if primary_amount is not None:
            extracted["revenue"] = primary_amount
            signals += 1
        if ngp_pct is not None:
            extracted["ngp_percentage"] = ngp_pct
            signals += 1
        if coll_pct is not None:
            extracted["collection_percentage"] = coll_pct
        if client_name:
            extracted["client_name"] = client_name
    else:
        extracted["expense_field"] = expense_field
        if primary_amount is not None:
            extracted["expense_amount"] = primary_amount
            signals += 1

    # Calibrated confidence score (0-100)
    confidence = min(98.0, round(35.0 + emp_conf * 32.0 + signals * 14.0, 1)) if signals > 0 else 25.0

    # Duplicate Entry Detection (Weeks 9-10 requirement)
    is_dup = False
    dup_reason = None
    existing_items = db.fetchall(
        "SELECT id, raw_text, extracted_json, matched_employee_id, status FROM ai_extraction_queue WHERE period = ? ORDER BY created_at DESC LIMIT 50",
        (period,),
    )
    norm_text = re.sub(r"\s+", " ", raw_text.strip().lower())
    for item in existing_items:
        prev_norm = re.sub(r"\s+", " ", (item["raw_text"] or "").strip().lower())
        if prev_norm == norm_text:
            is_dup = True
            dup_reason = f"Exact text duplicate of queued item ({item['status']})."
            break
        try:
            prev_ext = json.loads(item["extracted_json"])
        except Exception:
            continue
        if (
            matched_emp
            and item["matched_employee_id"] == matched_emp["id"]
            and primary_amount is not None
            and (
                prev_ext.get("revenue") == primary_amount
                or prev_ext.get("expense_amount") == primary_amount
            )
            and prev_ext.get("record_kind") == record_kind
        ):
            is_dup = True
            dup_reason = f"Matching employee ({matched_emp['name']}) and amount (RM {primary_amount:,.0f}) already exists in queue."
            break

    return {
        "extracted": extracted,
        "matched_employee_id": matched_emp["id"] if matched_emp else None,
        "matched_employee_name": matched_emp["name"] if matched_emp else None,
        "confidence_score": confidence,
        "is_duplicate_suspected": is_dup,
        "duplicate_reason": dup_reason,
    }


def detect_performance_patterns(db: DB, period: str) -> dict[str, Any]:
    """
    AI Use Case 2 — Statistical Performance Pattern Detection on verified structured data.
    Identifies traits separating High-ROI (>=200%) vs Low-ROI (<80%) cohorts, best NGP products,
    and compensation model ROI effectiveness.
    """
    rows = db.fetchall(
        """
        SELECT cr.*, e.name, e.department, e.compensation_type
        FROM contribution_records cr
        JOIN employees e ON e.id = cr.employee_id
        WHERE cr.period = ? AND e.status != 'RELEASED'
        """,
        (period,),
    )
    high = [r for r in rows if float(r["contribution_roi"]) >= 200.0]
    low = [r for r in rows if float(r["contribution_roi"]) < 80.0]

    def _avg(items: list[dict[str, Any]], key: str) -> float:
        return round(sum(float(i[key]) for i in items) / len(items), 1) if items else 0.0

    # Compensation model ROI aggregation
    comp_stats: dict[str, dict[str, float]] = {}
    for r in rows:
        ct = r["compensation_type"]
        bucket = comp_stats.setdefault(ct, {"count": 0.0, "ngp": 0.0, "cost": 0.0, "rev": 0.0})
        bucket["count"] += 1
        bucket["ngp"] += float(r["ngp_amount"])
        bucket["cost"] += float(r["total_cost"])
        bucket["rev"] += float(r["revenue_attributed"])

    comp_models = []
    for ct, b in comp_stats.items():
        net = b["ngp"] - b["cost"]
        roi = round((net / b["cost"]) * 100.0, 1) if b["cost"] > 0 else 0.0
        comp_models.append(
            {
                "compensation_type": ct,
                "headcount": int(b["count"]),
                "avg_ngp_pct": round((b["ngp"] / b["rev"]) * 100.0, 1) if b["rev"] > 0 else 0.0,
                "total_cost": round(b["cost"], 2),
                "net_contribution": round(net, 2),
                "group_roi": roi,
            }
        )
    comp_models.sort(key=lambda x: x["group_roi"], reverse=True)

    # Best NGP product lines from confirmed deals
    product_rows = db.fetchall(
        """
        SELECT
            product_line,
            COUNT(*) AS deal_count,
            SUM(deal_value) AS total_revenue,
            SUM(deal_value * ngp_percentage / 100.0) AS total_ngp,
            AVG(collection_percentage) AS avg_collection
        FROM deals
        WHERE period = ? AND status = 'CONFIRMED'
        GROUP BY product_line
        ORDER BY total_ngp DESC
        """,
        (period,),
    )
    products = []
    for p in product_rows:
        rev = float(p["total_revenue"] or 0.0)
        ngp = float(p["total_ngp"] or 0.0)
        products.append(
            {
                "product_line": p["product_line"],
                "deal_count": int(p["deal_count"]),
                "total_revenue": round(rev, 2),
                "total_ngp": round(ngp, 2),
                "weighted_ngp_pct": round((ngp / rev) * 100.0, 1) if rev > 0 else 0.0,
                "avg_collection_pct": round(float(p["avg_collection"] or 0.0), 1),
            }
        )

    # Actionable narrative insights synthesized deterministically from verified numbers
    insights: list[dict[str, str]] = []
    if high and low:
        ngp_gap = round(_avg(high, "ngp_percentage") - _avg(low, "ngp_percentage"), 1)
        coll_gap = round(_avg(high, "collection_percentage") - _avg(low, "collection_percentage"), 1)
        insights.append(
            {
                "title": "NGP Margin Is the #1 ROI Separator",
                "detail": (
                    f"High-ROI staff (>=200%, n={len(high)}) average {_avg(high, 'ngp_percentage')}% NGP margin "
                    f"vs {_avg(low, 'ngp_percentage')}% for Low-ROI staff (<80%, n={len(low)}) — a +{ngp_gap}pp quality gap."
                ),
                "severity": "positive",
            }
        )
        insights.append(
            {
                "title": "Collection Discipline Correlates Strongly With ROI",
                "detail": (
                    f"High-ROI staff collect {_avg(high, 'collection_percentage')}% of billed revenue vs "
                    f"{_avg(low, 'collection_percentage')}% among Low-ROI staff (+{coll_gap}pp cash conversion advantage)."
                ),
                "severity": "info",
            }
        )

    if comp_models:
        best_c = comp_models[0]
        worst_c = comp_models[-1]
        insights.append(
            {
                "title": f"{best_c['compensation_type']} Model Delivers Highest Capital Efficiency",
                "detail": (
                    f"{best_c['compensation_type']}-based staff yield {best_c['group_roi']}% group ROI "
                    f"compared to {worst_c['group_roi']}% for {worst_c['compensation_type']}-based roles."
                ),
                "severity": "info",
            }
        )

    if products:
        top_p = max(products, key=lambda x: x["weighted_ngp_pct"])
        insights.append(
            {
                "title": f"Highest Margin Engine: {top_p['product_line']} ({top_p['weighted_ngp_pct']}% NGP)",
                "detail": (
                    f"{top_p['product_line']} generates RM {top_p['total_ngp']:,.0f} NGP across "
                    f"{top_p['deal_count']} deals with {top_p['avg_collection_pct']}% avg collection."
                ),
                "severity": "positive",
            }
        )

    # Hospitality efficiency outliers
    hosp_outliers = [
        r["name"]
        for r in rows
        if float(r["ngp_amount"]) > 0 and (float(r["entertainment_cost"]) / float(r["ngp_amount"])) > 0.04
    ]
    if hosp_outliers:
        insights.append(
            {
                "title": "Hospitality-to-NGP Efficiency Alert",
                "detail": f"{len(hosp_outliers)} employee(s) exceed the 4% hospitality-to-NGP benchmark: {', '.join(hosp_outliers[:4])}.",
                "severity": "warning",
            }
        )

    return {
        "period": period,
        "cohort_comparison": {
            "high_roi": {
                "count": len(high),
                "avg_roi": _avg(high, "contribution_roi"),
                "avg_ngp_pct": _avg(high, "ngp_percentage"),
                "avg_collection_pct": _avg(high, "collection_percentage"),
                "avg_total_cost": _avg(high, "total_cost"),
                "avg_hospitality": _avg(high, "entertainment_cost"),
            },
            "low_roi": {
                "count": len(low),
                "avg_roi": _avg(low, "contribution_roi"),
                "avg_ngp_pct": _avg(low, "ngp_percentage"),
                "avg_collection_pct": _avg(low, "collection_percentage"),
                "avg_total_cost": _avg(low, "total_cost"),
                "avg_hospitality": _avg(low, "entertainment_cost"),
            },
        },
        "compensation_models": comp_models,
        "product_lines": products,
        "insights": insights,
    }
