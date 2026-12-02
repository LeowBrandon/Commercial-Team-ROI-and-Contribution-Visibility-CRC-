"""
Component 3 — Cost Visibility Engine.
Computes 3-tier commercial costs (Individual -> Department -> Company) and runs
proportional overhead allocation across active commercial employees.
"""
from __future__ import annotations

from typing import Any

from ..database import DB
from .repository import upsert_contribution_record


def build_cost_visibility(db: DB, period: str) -> dict[str, Any]:
    records = db.fetchall(
        """
        SELECT cr.*, e.name, e.employee_code, e.department, e.role, e.compensation_type, e.status
        FROM contribution_records cr
        JOIN employees e ON e.id = cr.employee_id
        WHERE cr.period = ? AND e.status != 'RELEASED'
        ORDER BY cr.total_cost DESC
        """,
        (period,),
    )
    pools = db.fetchall(
        "SELECT * FROM cost_pools WHERE period = ? ORDER BY level ASC, department ASC, amount DESC",
        (period,),
    )

    # Category totals across all individuals
    cat_totals = {
        "base_salary": 0.0,
        "commission": 0.0,
        "incentives": 0.0,
        "benefits": 0.0,
        "training_cost": 0.0,
        "entertainment_cost": 0.0,
        "allocated_overhead": 0.0,
    }
    dept_map: dict[str, dict[str, Any]] = {}

    for r in records:
        dept = r["department"]
        if dept not in dept_map:
            dept_map[dept] = {
                "department": dept,
                "headcount": 0,
                "individual_direct_cost": 0.0,
                "individual_allocated_overhead": 0.0,
                "individual_total_cost": 0.0,
                "dept_admin_cost": 0.0,
                "inter_dept_service_cost": 0.0,
                "total_department_cost": 0.0,
                "department_ngp": 0.0,
                "department_revenue": 0.0,
                "cost_to_ngp_ratio": 0.0,
                "department_roi": 0.0,
            }
        d = dept_map[dept]
        d["headcount"] += 1
        direct = (
            float(r["base_salary"])
            + float(r["commission"])
            + float(r["incentives"])
            + float(r["benefits"])
            + float(r["training_cost"])
            + float(r["entertainment_cost"])
        )
        alloc = float(r["allocated_overhead"])
        d["individual_direct_cost"] += direct
        d["individual_allocated_overhead"] += alloc
        d["individual_total_cost"] += direct + alloc
        d["department_ngp"] += float(r["ngp_amount"])
        d["department_revenue"] += float(r["revenue_attributed"])

        for k in cat_totals:
            cat_totals[k] += float(r[k])

    central_admin = 0.0
    strategic_investments = 0.0
    dept_pool_total = 0.0

    for p in pools:
        amt = float(p["amount"])
        if p["level"] == "DEPARTMENT":
            dept_pool_total += amt
            dept = p["department"] or "Unassigned"
            if dept not in dept_map:
                dept_map[dept] = {
                    "department": dept,
                    "headcount": 0,
                    "individual_direct_cost": 0.0,
                    "individual_allocated_overhead": 0.0,
                    "individual_total_cost": 0.0,
                    "dept_admin_cost": 0.0,
                    "inter_dept_service_cost": 0.0,
                    "total_department_cost": 0.0,
                    "department_ngp": 0.0,
                    "department_revenue": 0.0,
                    "cost_to_ngp_ratio": 0.0,
                    "department_roi": 0.0,
                }
            if p["category"] == "INTER_DEPT_SERVICE":
                dept_map[dept]["inter_dept_service_cost"] += amt
            else:
                dept_map[dept]["dept_admin_cost"] += amt
        else:
            if p["category"] == "STRATEGIC_INVESTMENT":
                strategic_investments += amt
            else:
                central_admin += amt

    departments_out = []
    for d in dept_map.values():
        # Department total = Individual Direct + Department Admin + Inter-Dept Services
        # (We display allocated_overhead separately so users can verify zero double-counting of pools)
        full_dept = d["individual_direct_cost"] + d["dept_admin_cost"] + d["inter_dept_service_cost"]
        d["total_department_cost"] = round(full_dept, 2)
        d["individual_direct_cost"] = round(d["individual_direct_cost"], 2)
        d["individual_allocated_overhead"] = round(d["individual_allocated_overhead"], 2)
        d["individual_total_cost"] = round(d["individual_total_cost"], 2)
        d["dept_admin_cost"] = round(d["dept_admin_cost"], 2)
        d["inter_dept_service_cost"] = round(d["inter_dept_service_cost"], 2)
        d["department_ngp"] = round(d["department_ngp"], 2)
        d["department_revenue"] = round(d["department_revenue"], 2)
        d["cost_to_ngp_ratio"] = round((full_dept / d["department_ngp"] * 100.0), 1) if d["department_ngp"] > 0 else 0.0
        d["department_roi"] = (
            round(((d["department_ngp"] - full_dept) / full_dept) * 100.0, 1) if full_dept > 0 else 0.0
        )
        departments_out.append(d)

    departments_out.sort(key=lambda x: x["total_department_cost"], reverse=True)

    total_individual_direct = round(
        sum(cat_totals[k] for k in ("base_salary", "commission", "incentives", "benefits", "training_cost", "entertainment_cost")),
        2,
    )
    total_allocated_on_employees = round(cat_totals["allocated_overhead"], 2)
    total_company_pools = round(central_admin + strategic_investments, 2)
    total_dept_level_sum = round(total_individual_direct + dept_pool_total, 2)
    total_company_commercial_cost = round(total_dept_level_sum + total_company_pools, 2)
    total_ngp = round(sum(float(r["ngp_amount"]) for r in records), 2)
    company_fully_loaded_roi = (
        round(((total_ngp - total_company_commercial_cost) / total_company_commercial_cost) * 100.0, 1)
        if total_company_commercial_cost > 0
        else 0.0
    )

    return {
        "period": period,
        "summary": {
            "individual_direct_cost": total_individual_direct,
            "allocated_overhead_on_employees": total_allocated_on_employees,
            "employee_recorded_total_cost": round(total_individual_direct + total_allocated_on_employees, 2),
            "department_pools_total": round(dept_pool_total, 2),
            "department_level_total": total_dept_level_sum,
            "central_admin_cost": round(central_admin, 2),
            "strategic_investments": round(strategic_investments, 2),
            "company_level_total": total_company_commercial_cost,
            "total_commercial_ngp": total_ngp,
            "company_fully_loaded_roi": company_fully_loaded_roi,
            "unallocated_overhead_variance": round((dept_pool_total + central_admin) - total_allocated_on_employees, 2),
        },
        "category_breakdown": [
            {"key": "base_salary", "label": "Base Salary", "source": "HR / Payroll", "amount": round(cat_totals["base_salary"], 2)},
            {"key": "commission", "label": "Commission", "source": "HR / Sales Ops", "amount": round(cat_totals["commission"], 2)},
            {"key": "incentives", "label": "Incentives & Bonuses", "source": "HR", "amount": round(cat_totals["incentives"], 2)},
            {"key": "benefits", "label": "Statutory Benefits (EPF/SOCSO/EIS)", "source": "HR / Payroll", "amount": round(cat_totals["benefits"], 2)},
            {"key": "training_cost", "label": "Training & Development", "source": "Learning & Dev", "amount": round(cat_totals["training_cost"], 2)},
            {"key": "entertainment_cost", "label": "Hospitality & Entertainment", "source": "Finance / Expense", "amount": round(cat_totals["entertainment_cost"], 2)},
            {"key": "allocated_overhead", "label": "Allocated Admin Overhead", "source": "Finance", "amount": round(cat_totals["allocated_overhead"], 2)},
        ],
        "departments": departments_out,
        "cost_pools": [
            {
                "id": p["id"],
                "period": p["period"],
                "level": p["level"],
                "department": p["department"],
                "category": p["category"],
                "source_department": p["source_department"],
                "description": p["description"],
                "amount": float(p["amount"]),
                "allocation_method": p["allocation_method"],
            }
            for p in pools
        ],
        "individuals": [
            {
                "employee_id": r["employee_id"],
                "employee_code": r["employee_code"],
                "name": r["name"],
                "department": r["department"],
                "role": r["role"],
                "base_salary": float(r["base_salary"]),
                "commission": float(r["commission"]),
                "incentives": float(r["incentives"]),
                "benefits": float(r["benefits"]),
                "training_cost": float(r["training_cost"]),
                "entertainment_cost": float(r["entertainment_cost"]),
                "allocated_overhead": float(r["allocated_overhead"]),
                "total_cost": float(r["total_cost"]),
                "ngp_amount": float(r["ngp_amount"]),
                "contribution_roi": float(r["contribution_roi"]),
            }
            for r in records
        ],
    }


def run_proportional_overhead_allocation(db: DB, period: str, method: str = "HEADCOUNT") -> dict[str, Any]:
    """
    Distribute Department Cost Pools + Central Admin Cost Pools proportionally into each active
    employee's allocated_overhead field and deterministically recompute ROI and risk flags.
    """
    records = db.fetchall(
        """
        SELECT cr.*, e.department, e.target_revenue, e.target_ngp_pct, e.target_collection_pct
        FROM contribution_records cr
        JOIN employees e ON e.id = cr.employee_id
        WHERE cr.period = ? AND e.status != 'RELEASED'
        """,
        (period,),
    )
    if not records:
        return {"employees_updated": 0, "total_allocated": 0.0, "method": method}

    pools = db.fetchall("SELECT * FROM cost_pools WHERE period = ?", (period,))
    central_pool = sum(float(p["amount"]) for p in pools if p["level"] == "COMPANY" and p["category"] == "CENTRAL_ADMIN")
    dept_pools: dict[str, float] = {}
    for p in pools:
        if p["level"] == "DEPARTMENT" and p["department"]:
            dept_pools[p["department"]] = dept_pools.get(p["department"], 0.0) + float(p["amount"])

    # Compute weights
    total_headcount = len(records)
    total_revenue = sum(float(r["revenue_attributed"]) for r in records)
    by_dept: dict[str, list[dict[str, Any]]] = {}
    for r in records:
        by_dept.setdefault(r["department"], []).append(r)

    total_allocated = 0.0
    for r in records:
        dept = r["department"]
        dept_members = by_dept[dept]
        if method == "REVENUE_SHARE" and total_revenue > 0:
            central_share = central_pool * (float(r["revenue_attributed"]) / total_revenue)
            dept_rev = sum(float(m["revenue_attributed"]) for m in dept_members)
            dept_share = (
                dept_pools.get(dept, 0.0) * (float(r["revenue_attributed"]) / dept_rev)
                if dept_rev > 0
                else dept_pools.get(dept, 0.0) / len(dept_members)
            )
        else:
            central_share = central_pool / total_headcount
            dept_share = dept_pools.get(dept, 0.0) / len(dept_members)

        new_overhead = round(central_share + dept_share, 2)
        total_allocated += new_overhead

        emp_stub = {
            "id": r["employee_id"],
            "target_revenue": float(r["target_revenue"]),
            "target_ngp_pct": float(r["target_ngp_pct"]),
            "target_collection_pct": float(r["target_collection_pct"]),
        }
        upsert_contribution_record(
            db,
            employee=emp_stub,
            period=period,
            revenue_attributed=float(r["revenue_attributed"]),
            ngp_percentage=float(r["ngp_percentage"]),
            collection_percentage=float(r["collection_percentage"]),
            base_salary=float(r["base_salary"]),
            commission=float(r["commission"]),
            incentives=float(r["incentives"]),
            benefits=float(r["benefits"]),
            training_cost=float(r["training_cost"]),
            entertainment_cost=float(r["entertainment_cost"]),
            allocated_overhead=new_overhead,
        )

    return {
        "employees_updated": len(records),
        "total_allocated": round(total_allocated, 2),
        "method": method,
        "central_pool_distributed": round(central_pool, 2),
        "department_pools_distributed": round(sum(dept_pools.values()), 2),
    }
