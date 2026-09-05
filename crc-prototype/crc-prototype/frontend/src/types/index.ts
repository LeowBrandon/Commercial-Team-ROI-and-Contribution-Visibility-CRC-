export interface Employee {
  employee_id: string;
  name: string;
  department: string;
  role: string;
  compensation_type: string;
  revenue_attributed: number;
  ngp_percentage: number;
  ebitda_contribution: number;
  collection_percentage: number;
  total_cost: number;
  net_contribution: number;
  contribution_roi: number;
  risk_level: 'RED' | 'AMBER' | 'GREEN';
}

export interface EmployeeDetail extends Employee {
  base_salary: number;
  commission: number;
  incentives: number;
  benefits: number;
  training_cost: number;
  entertainment_cost: number;
  allocated_overhead: number;
  risk_factors: string[];
  recommended_intervention: string;
}

export interface DashboardData {
  total_active: number;
  risk_distribution: { RED: number; AMBER: number; GREEN: number };
  total_net_contribution: number;
  total_cost: number;
  overall_roi: number;
  at_risk_count: number;
  departments: string[];
}

export interface Exception {
  name: string;
  issue: string;
}

export interface Intervention {
  employee_id: string;
  name: string;
  risk_level: string;
  risk_factors: string[];
  recommended_intervention: string;
  roi: number;
}