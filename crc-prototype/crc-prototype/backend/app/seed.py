from sqlalchemy.orm import Session
from datetime import date
from decimal import Decimal
import uuid

from .models import EmployeeContribution
from .scoring import update_employee_metrics
from .risk_engine import identify_risk_factors
from .interventions import recommend_intervention


def seed_demo_data(db: Session):
    """Populate the database with demo employee data if empty."""

    # Check if data already exists
    if db.query(EmployeeContribution).count() > 0:
        return

    demo_employees = [
        {
            "name": "Ahmad bin Abdullah",
            "department": "Enterprise Sales",
            "role": "Senior Account Manager",
            "compensation_type": "Commission",
            "revenue_attributed": Decimal("5000000"),
            "ngp_percentage": Decimal("28.0"),
            "ebitda_contribution": Decimal("1400000"),  # 28% of revenue
            "collection_percentage": Decimal("91.0"),
            "base_salary": Decimal("120000"),
            "commission": Decimal("100000"),
            "incentives": Decimal("50000"),
            "benefits": Decimal("40000"),
            "training_cost": Decimal("5000"),
            "entertainment_cost": Decimal("10000"),
            "allocated_overhead": Decimal("25000"),
        },
        {
            "name": "Siti Aminah",
            "department": "Enterprise Sales",
            "role": "Account Manager",
            "compensation_type": "Commission",
            "revenue_attributed": Decimal("4200000"),
            "ngp_percentage": Decimal("22.0"),
            "ebitda_contribution": Decimal("924000"),
            "collection_percentage": Decimal("90.0"),
            "base_salary": Decimal("100000"),
            "commission": Decimal("80000"),
            "incentives": Decimal("40000"),
            "benefits": Decimal("30000"),
            "training_cost": Decimal("4000"),
            "entertainment_cost": Decimal("8000"),
            "allocated_overhead": Decimal("18000"),
        },
        {
            "name": "Raj Kumar",
            "department": "SME Sales",
            "role": "Account Executive",
            "compensation_type": "Bonus",
            "revenue_attributed": Decimal("3800000"),
            "ngp_percentage": Decimal("15.0"),
            "ebitda_contribution": Decimal("570000"),
            "collection_percentage": Decimal("85.0"),
            "base_salary": Decimal("110000"),
            "commission": Decimal("90000"),
            "incentives": Decimal("50000"),
            "benefits": Decimal("35000"),
            "training_cost": Decimal("6000"),
            "entertainment_cost": Decimal("15000"),
            "allocated_overhead": Decimal("19000"),
        },
        {
            "name": "Tan Wei Ming",
            "department": "SME Sales",
            "role": "Account Executive",
            "compensation_type": "Bonus",
            "revenue_attributed": Decimal("3000000"),
            "ngp_percentage": Decimal("18.0"),
            "ebitda_contribution": Decimal("540000"),
            "collection_percentage": Decimal("80.0"),
            "base_salary": Decimal("100000"),
            "commission": Decimal("80000"),
            "incentives": Decimal("60000"),
            "benefits": Decimal("40000"),
            "training_cost": Decimal("8000"),
            "entertainment_cost": Decimal("20000"),
            "allocated_overhead": Decimal("32000"),
        },
        {
            "name": "Lim Mei Ling",
            "department": "Consulting",
            "role": "Consultant",
            "compensation_type": "Fixed",
            "revenue_attributed": Decimal("2500000"),
            "ngp_percentage": Decimal("12.0"),
            "ebitda_contribution": Decimal("300000"),
            "collection_percentage": Decimal("70.0"),
            "base_salary": Decimal("90000"),
            "commission": Decimal("70000"),
            "incentives": Decimal("50000"),
            "benefits": Decimal("40000"),
            "training_cost": Decimal("5000"),
            "entertainment_cost": Decimal("15000"),
            "allocated_overhead": Decimal("30000"),
        },
        {
            "name": "Mohd Hafiz",
            "department": "Consulting",
            "role": "Junior Consultant",
            "compensation_type": "Fixed",
            "revenue_attributed": Decimal("2000000"),
            "ngp_percentage": Decimal("10.0"),
            "ebitda_contribution": Decimal("200000"),
            "collection_percentage": Decimal("60.0"),
            "base_salary": Decimal("80000"),
            "commission": Decimal("60000"),
            "incentives": Decimal("40000"),
            "benefits": Decimal("35000"),
            "training_cost": Decimal("5000"),
            "entertainment_cost": Decimal("10000"),
            "allocated_overhead": Decimal("50000"),
        },
    ]

    for data in demo_employees:
        emp = EmployeeContribution(**data)

        # Calculate system metrics (total_cost, net_contribution, roi)
        emp = update_employee_metrics(emp)

        # Identify risk factors and level
        risk_factors, risk_level = identify_risk_factors(emp)
        emp.risk_level = risk_level
        emp.risk_factors = " | ".join(risk_factors)

        # Generate intervention
        emp.recommended_intervention = recommend_intervention(emp, risk_factors, risk_level)

        db.add(emp)

    db.commit()
    print(f"✅ Seeded {len(demo_employees)} demo employees.")