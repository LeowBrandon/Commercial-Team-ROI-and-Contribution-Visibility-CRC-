from sqlalchemy import Column, String, Integer, Float, Date, DateTime, Text, UUID, DECIMAL, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.sql import func
import uuid

Base = declarative_base()

class EmployeeContribution(Base):
    __tablename__ = "employee_contributions"

    employee_id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(200), nullable=False)
    department = Column(String(100), nullable=False)
    role = Column(String(100))
    compensation_type = Column(String(30))  # Commission, Bonus, Fixed

    # Revenue metrics
    revenue_attributed = Column(DECIMAL(12,2), default=0)
    ngp_percentage = Column(DECIMAL(5,2), default=0)
    ebitda_contribution = Column(DECIMAL(12,2), default=0)
    collection_percentage = Column(DECIMAL(5,2), default=0)

    # Cost metrics
    base_salary = Column(DECIMAL(12,2), default=0)
    commission = Column(DECIMAL(12,2), default=0)
    incentives = Column(DECIMAL(12,2), default=0)
    benefits = Column(DECIMAL(12,2), default=0)
    training_cost = Column(DECIMAL(12,2), default=0)
    entertainment_cost = Column(DECIMAL(12,2), default=0)
    allocated_overhead = Column(DECIMAL(12,2), default=0)

    # System-calculated
    total_cost = Column(DECIMAL(12,2), default=0)
    net_contribution = Column(DECIMAL(12,2), default=0)
    contribution_roi = Column(DECIMAL(5,2), default=0)  # percentage
    risk_level = Column(String(10), default="GREEN")
    risk_factors = Column(Text)
    recommended_intervention = Column(Text)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())