from decimal import Decimal

def identify_risk_factors(emp):
    risks = []

    # Low ROI
    if emp.contribution_roi < 50:
        risks.append(f"ROI too low ({emp.contribution_roi}%)")
    elif emp.contribution_roi < 80:
        risks.append(f"ROI below target ({emp.contribution_roi}%)")

    # Low NGP margin
    if emp.ngp_percentage < 15:
        risks.append(f"Low NGP margin ({emp.ngp_percentage}%)")

    # High cost relative to revenue
    total_cost = emp.total_cost
    if total_cost > 0 and emp.revenue_attributed / total_cost < 2:
        risks.append("Revenue barely covers costs")

    # Poor collections
    if emp.collection_percentage < 70:
        risks.append(f"Low collection rate ({emp.collection_percentage}%)")

    # High entertainment cost (proxy for overspending)
    if emp.entertainment_cost > Decimal('0.05') * emp.revenue_attributed:
        risks.append("Entertainment cost exceeds 5% of revenue")

    # Determine risk level
    if emp.contribution_roi < 50:
        level = "RED"
    elif emp.contribution_roi < 80 or len(risks) >= 2:
        level = "AMBER"
    else:
        level = "GREEN"

    return risks, level