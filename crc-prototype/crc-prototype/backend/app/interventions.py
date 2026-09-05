def recommend_intervention(emp, risk_factors, risk_level):
    if risk_level == "GREEN":
        return "No immediate intervention required. Continue monitoring."

    interventions = []

    if "ROI too low" in " ".join(risk_factors) or "ROI below target" in " ".join(risk_factors):
        interventions.append("Conduct performance review and set improvement targets")
        if emp.contribution_roi < 50:
            interventions.append("Consider reassignment or exit if no improvement in 90 days")

    if "Low NGP margin" in " ".join(risk_factors):
        interventions.append("Review product/service mix; focus on higher-margin offerings")
        interventions.append("Provide upselling training")

    if "Revenue barely covers costs" in " ".join(risk_factors):
        interventions.append("Analyze cost structure – review commission rates and hospitality expenses")
        interventions.append("Implement cost control measures")

    if "Low collection rate" in " ".join(risk_factors):
        interventions.append("Review collections process; provide support to improve client payment terms")

    if "Entertainment cost exceeds" in " ".join(risk_factors):
        interventions.append("Set stricter hospitality budget; monitor expenses monthly")

    return " | ".join(interventions) if interventions else "Review performance and set action plan"