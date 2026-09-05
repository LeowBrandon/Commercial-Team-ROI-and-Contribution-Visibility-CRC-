from pydantic import BaseModel
from datetime import datetime
from typing import Optional, List
from decimal import Decimal

# Base Employee Schemas
class EmployeeBase(BaseModel):
    name: str
    department: str
    role: Optional[str] = None
    compensation_type: Optional[str] = None  # Commission, Bonus, Fixed

    # Revenue metrics
    revenue_attributed: Decimal = 0
    ngp_percentage: Decimal = 0
    ebitda_contribution: Decimal = 0
    collection_percentage: Decimal = 0

    # Cost metrics
    base_salary: Decimal = 0
    commission: Decimal = 0
    incentives: Decimal = 0
    benefits: Decimal = 0
    training_cost: Decimal = 0
    entertainment_cost: Decimal = 0
    allocated_overhead: Decimal = 0

class EmployeeCreate(EmployeeBase):
    pass

class EmployeeUpdate(BaseModel):
    name: Optional[str] = None
    department: Optional[str] = None
    role: Optional[str] = None
    compensation_type: Optional[str] = None
    revenue_attributed: Optional[Decimal] = None
    ngp_percentage: Optional[Decimal] = None
    ebitda_contribution: Optional[Decimal] = None
    collection_percentage: Optional[Decimal] = None
    base_salary: Optional[Decimal] = None
    commission: Optional[Decimal] = None
    incentives: Optional[Decimal] = None
    benefits: Optional[Decimal] = None
    training_cost: Optional[Decimal] = None
    entertainment_cost: Optional[Decimal] = None
    allocated_overhead: Optional[Decimal] = None

# Response Schemas (for API)
class EmployeeResponse(BaseModel):
    employee_id: str
    name: str
    department: str
    role: Optional[str]
    compensation_type: Optional[str]
    revenue_attributed: float
    ngp_percentage: float
    ebitda_contribution: float
    collection_percentage: float
    total_cost: float
    net_contribution: float
    contribution_roi: float
    risk_level: str

    class Config:
        from_attributes = True

class EmployeeDetailResponse(EmployeeResponse):
    base_salary: float
    commission: float
    incentives: float
    benefits: float
    training_cost: float
    entertainment_cost: float
    allocated_overhead: float
    risk_factors: List[str]
    recommended_intervention: str

# Score breakdown (for UI)
class ScoreComponent(BaseModel):
    label: str
    value: float
    max_value: float = 100
    color: Optional[str] = None

class ScoreBreakdown(BaseModel):
    revenue_quality: ScoreComponent
    ngp_margin: ScoreComponent
    cost_efficiency: ScoreComponent
    collections: ScoreComponent

# Dashboard
class DashboardResponse(BaseModel):
    total_active: int
    risk_distribution: dict  # {RED: int, AMBER: int, GREEN: int}
    total_net_contribution: float
    total_cost: float
    overall_roi: float
    at_risk_count: int
    departments: List[str]

# Exceptions
class ExceptionItem(BaseModel):
    name: str
    issue: str

class ExceptionsResponse(BaseModel):
    critical: List[ExceptionItem]
    warning: List[ExceptionItem]
    on_track: List[ExceptionItem]

# Interventions
class InterventionItem(BaseModel):
    employee_id: str
    name: str
    risk_level: str
    risk_factors: List[str]
    recommended_intervention: str
    roi: float

# Intervention Action
class InterventionAction(BaseModel):
    action: str  # FOLLOW_UP, ESCALATE, RELEASE
    notes: Optional[str] = None