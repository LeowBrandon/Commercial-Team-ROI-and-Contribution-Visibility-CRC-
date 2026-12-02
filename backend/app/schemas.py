"""Pydantic v2 request and response validation schemas for the CRC MVP API."""
from __future__ import annotations

from typing import Literal, Optional
from pydantic import BaseModel, Field, model_validator


CompensationType = Literal["Commission", "Bonus", "Fixed"]
EmployeeStatus = Literal["ACTIVE", "PIP", "REASSIGNED", "RELEASED"]
RiskLevel = Literal["RED", "AMBER", "GREEN"]
CalcBasis = Literal["ngp", "cash_adjusted"]
AttributionScenario = Literal[
    "SINGLE_SALES",
    "SALES_SUPPORT",
    "SALES_PRODUCT_CONSULTING",
    "MULTI_SUPPORT_WEIGHTED",
    "MULTI_TEAM_DELIVERY",
]
ActionType = Literal[
    "ASSIGN_PIP",
    "FOLLOW_UP",
    "COST_REVIEW",
    "PRODUCT_COACHING",
    "ESCALATE",
    "REASSIGN",
    "RELEASE",
]
InterventionStatus = Literal["OPEN", "IN_PROGRESS", "COMPLETED", "DISMISSED"]
CostPoolLevel = Literal["DEPARTMENT", "COMPANY"]
CostPoolCategory = Literal[
    "DEPT_ADMIN",
    "INTER_DEPT_SERVICE",
    "CENTRAL_ADMIN",
    "STRATEGIC_INVESTMENT",
]
AllocationMethod = Literal["HEADCOUNT", "REVENUE_SHARE", "DIRECT_USAGE"]


# --- Auth ---
class LoginRequest(BaseModel):
    email: str = Field(..., min_length=3, max_length=200)
    password: str = Field(..., min_length=4, max_length=128)


class DemoSwitchRequest(BaseModel):
    role: Literal["COMMERCIAL_OPS", "DEPT_HEAD", "FINANCE", "HR", "ADMIN"]


# --- Employees & Contribution Records ---
class EmployeeCreateRequest(BaseModel):
    employee_code: Optional[str] = Field(None, max_length=32)
    name: str = Field(..., min_length=2, max_length=200)
    email: Optional[str] = Field(None, max_length=200)
    department: str = Field(..., min_length=2, max_length=100)
    role: str = Field(..., min_length=2, max_length=120)
    compensation_type: CompensationType = "Commission"
    status: EmployeeStatus = "ACTIVE"
    period: str = Field("2026-Q4", pattern=r"^\d{4}-Q[1-4]$")

    # Approved KPI targets
    target_revenue: float = Field(3500000.0, ge=0)
    target_ngp_pct: float = Field(22.0, ge=0, le=100)
    target_collection_pct: float = Field(90.0, ge=0, le=100)
    target_roi_pct: float = Field(150.0, ge=0)

    # Revenue metrics
    revenue_attributed: float = Field(0.0, ge=0)
    ngp_percentage: float = Field(0.0, ge=0, le=100)
    ebitda_contribution: Optional[float] = Field(None, ge=0)
    collection_percentage: float = Field(90.0, ge=0, le=100)

    # 7-Category Cost Breakdown
    base_salary: float = Field(0.0, ge=0)
    commission: float = Field(0.0, ge=0)
    incentives: float = Field(0.0, ge=0)
    benefits: float = Field(0.0, ge=0)
    training_cost: float = Field(0.0, ge=0)
    entertainment_cost: float = Field(0.0, ge=0)
    allocated_overhead: float = Field(0.0, ge=0)


class EmployeeUpdateRequest(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=200)
    email: Optional[str] = Field(None, max_length=200)
    department: Optional[str] = Field(None, min_length=2, max_length=100)
    role: Optional[str] = Field(None, min_length=2, max_length=120)
    compensation_type: Optional[CompensationType] = None
    status: Optional[EmployeeStatus] = None
    period: str = Field("2026-Q4", pattern=r"^\d{4}-Q[1-4]$")

    target_revenue: Optional[float] = Field(None, ge=0)
    target_ngp_pct: Optional[float] = Field(None, ge=0, le=100)
    target_collection_pct: Optional[float] = Field(None, ge=0, le=100)
    target_roi_pct: Optional[float] = Field(None, ge=0)

    revenue_attributed: Optional[float] = Field(None, ge=0)
    ngp_percentage: Optional[float] = Field(None, ge=0, le=100)
    ebitda_contribution: Optional[float] = Field(None, ge=0)
    collection_percentage: Optional[float] = Field(None, ge=0, le=100)

    base_salary: Optional[float] = Field(None, ge=0)
    commission: Optional[float] = Field(None, ge=0)
    incentives: Optional[float] = Field(None, ge=0)
    benefits: Optional[float] = Field(None, ge=0)
    training_cost: Optional[float] = Field(None, ge=0)
    entertainment_cost: Optional[float] = Field(None, ge=0)
    allocated_overhead: Optional[float] = Field(None, ge=0)


# --- Component 4: Deal Attributions ---
class AttributionSplitInput(BaseModel):
    employee_id: str = Field(..., min_length=1)
    function_role: str = Field(..., min_length=2, max_length=64)
    allocation_pct: float = Field(..., gt=0, le=100)
    hours_invested: float = Field(0.0, ge=0)
    rationale: Optional[str] = Field(None, max_length=255)


class DealCreateRequest(BaseModel):
    deal_code: Optional[str] = Field(None, max_length=32)
    deal_name: str = Field(..., min_length=2, max_length=220)
    client_name: str = Field(..., min_length=2, max_length=200)
    client_segment: Literal["Enterprise", "Mid-Market", "SME", "Public Sector"] = "Enterprise"
    product_line: str = Field("Cloud Platform", min_length=2, max_length=80)
    period: str = Field("2026-Q4", pattern=r"^\d{4}-Q[1-4]$")
    deal_value: float = Field(..., gt=0)
    ngp_percentage: float = Field(..., ge=0, le=100)
    collection_percentage: float = Field(90.0, ge=0, le=100)
    scenario_type: AttributionScenario = "SINGLE_SALES"
    status: Literal["CONFIRMED", "PENDING_REVIEW", "DISPUTED"] = "CONFIRMED"
    notes: Optional[str] = None
    splits: list[AttributionSplitInput] = Field(..., min_length=1)
    sync_to_employees: bool = False

    @model_validator(mode="after")
    def validate_splits_sum_100(self) -> "DealCreateRequest":
        emp_ids = [s.employee_id for s in self.splits]
        if len(emp_ids) != len(set(emp_ids)):
            raise ValueError("Duplicate employee in attribution splits is not allowed (prevents double-counting).")
        total_pct = round(sum(s.allocation_pct for s in self.splits), 2)
        if abs(total_pct - 100.0) > 0.05:
            raise ValueError(f"Attribution splits must sum to exactly 100.00% (got {total_pct:.2f}%).")
        return self


class DealSplitUpdateRequest(BaseModel):
    scenario_type: Optional[AttributionScenario] = None
    status: Optional[Literal["CONFIRMED", "PENDING_REVIEW", "DISPUTED"]] = None
    notes: Optional[str] = None
    splits: list[AttributionSplitInput] = Field(..., min_length=1)
    sync_to_employees: bool = False

    @model_validator(mode="after")
    def validate_splits_sum_100(self) -> "DealSplitUpdateRequest":
        emp_ids = [s.employee_id for s in self.splits]
        if len(emp_ids) != len(set(emp_ids)):
            raise ValueError("Duplicate employee in attribution splits is not allowed.")
        total_pct = round(sum(s.allocation_pct for s in self.splits), 2)
        if abs(total_pct - 100.0) > 0.05:
            raise ValueError(f"Attribution splits must sum to exactly 100.00% (got {total_pct:.2f}%).")
        return self


# --- Component 3: Cost Pools ---
class CostPoolCreateRequest(BaseModel):
    period: str = Field("2026-Q4", pattern=r"^\d{4}-Q[1-4]$")
    level: CostPoolLevel
    department: Optional[str] = Field(None, max_length=100)
    category: CostPoolCategory
    source_department: Optional[str] = Field(None, max_length=100)
    description: str = Field(..., min_length=3, max_length=255)
    amount: float = Field(..., gt=0)
    allocation_method: AllocationMethod = "HEADCOUNT"

    @model_validator(mode="after")
    def validate_level_dept(self) -> "CostPoolCreateRequest":
        if self.level == "DEPARTMENT" and not self.department:
            raise ValueError("Department name is required for DEPARTMENT-level cost pools.")
        return self


class RunOverheadAllocationRequest(BaseModel):
    period: str = Field("2026-Q4", pattern=r"^\d{4}-Q[1-4]$")
    method: Literal["HEADCOUNT", "REVENUE_SHARE"] = "HEADCOUNT"


# --- Interface 4: Interventions ---
class InterventionCreateRequest(BaseModel):
    employee_id: str = Field(..., min_length=1)
    period: str = Field("2026-Q4", pattern=r"^\d{4}-Q[1-4]$")
    action_type: ActionType
    owner_name: Optional[str] = Field(None, max_length=150)
    target_roi_pct: Optional[float] = Field(None, ge=0)
    due_days: int = Field(60, ge=7, le=180)
    notes: str = Field(..., min_length=3, max_length=2000)


class InterventionUpdateRequest(BaseModel):
    status: InterventionStatus
    outcome_notes: Optional[str] = Field(None, max_length=2000)


# --- Phase 2: AI Capture ---
class AIExtractRequest(BaseModel):
    source_type: Literal["EMAIL", "CHAT", "EXPENSE_RECEIPT", "COMMISSION_SHEET"] = "EMAIL"
    raw_text: str = Field(..., min_length=8, max_length=5000)
    period: str = Field("2026-Q4", pattern=r"^\d{4}-Q[1-4]$")


class AIReviewRequest(BaseModel):
    decision: Literal["APPROVED", "REJECTED"]
    override_employee_id: Optional[str] = None
    override_revenue_delta: Optional[float] = Field(None, ge=0)
    override_ngp_pct: Optional[float] = Field(None, ge=0, le=100)
    override_expense_amount: Optional[float] = Field(None, ge=0)
    override_expense_field: Optional[
        Literal["entertainment_cost", "training_cost", "commission", "incentives"]
    ] = None


# --- Business Value Simulator ---
class SimulatorRequest(BaseModel):
    period: str = Field("2026-Q4", pattern=r"^\d{4}-Q[1-4]$")
    low_roi_target_pct: float = Field(120.0, ge=50, le=300)
    low_ngp_margin_uplift_pp: float = Field(4.0, ge=0, le=20)
    cost_optimization_pct: float = Field(10.0, ge=0, le=40)
    collection_uplift_pp: float = Field(5.0, ge=0, le=25)
    conservative_capture_pct: float = Field(35.0, ge=10, le=100)
