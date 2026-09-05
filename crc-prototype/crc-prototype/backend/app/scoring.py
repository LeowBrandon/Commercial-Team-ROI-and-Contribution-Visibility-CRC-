from decimal import Decimal

def calculate_total_cost(emp):
    """Sum all cost components."""
    return (
        emp.base_salary + emp.commission + emp.incentives +
        emp.benefits + emp.training_cost + emp.entertainment_cost +
        emp.allocated_overhead
    )

def calculate_net_contribution(emp):
    """Revenue contribution minus total cost."""
    return emp.revenue_attributed - calculate_total_cost(emp)

def calculate_contribution_roi(emp):
    """ROI = Net Contribution / Total Cost * 100."""
    total_cost = calculate_total_cost(emp)
    if total_cost == 0:
        return 0
    net = calculate_net_contribution(emp)
    return round((net / total_cost) * 100, 1)

def update_employee_metrics(emp):
    """Update all system-calculated fields."""
    emp.total_cost = calculate_total_cost(emp)
    emp.net_contribution = calculate_net_contribution(emp)
    emp.contribution_roi = calculate_contribution_roi(emp)
    return emp