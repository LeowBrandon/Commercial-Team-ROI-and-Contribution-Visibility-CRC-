from fastapi import FastAPI, Depends, HTTPException
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session
from .database import get_db
from .models import EmployeeContribution
from .scoring import update_employee_metrics
from .risk_engine import identify_risk_factors
from .interventions import recommend_intervention
from .database import engine, SessionLocal
from .models import Base
from .seed import seed_demo_data

app = FastAPI(title="Commercial ROI & Contribution Visibility")

# Create tables
Base.metadata.create_all(bind=engine)

@app.on_event("startup")
def startup_event():
    db = SessionLocal()
    try:
        seed_demo_data(db)
    finally:
        db.close()

# ... CORS middleware, table creation, seed data ...

@app.get("/")
def redirect_to_docs():
    return RedirectResponse(url="/docs")

@app.get("/api/dashboard")
def get_dashboard(db: Session = Depends(get_db)):
    employees = db.query(EmployeeContribution).all()
    active = [e for e in employees if e.risk_level in ["RED", "AMBER", "GREEN"]]
    red = sum(1 for e in active if e.risk_level == "RED")
    amber = sum(1 for e in active if e.risk_level == "AMBER")
    green = sum(1 for e in active if e.risk_level == "GREEN")
    total_cost = sum(e.total_cost for e in active)
    net_contrib = sum(e.net_contribution for e in active)
    roi = (net_contrib / total_cost * 100) if total_cost else 0
    return {
        "total_active": len(active),
        "risk_distribution": {"RED": red, "AMBER": amber, "GREEN": green},
        "total_net_contribution": float(net_contrib),
        "total_cost": float(total_cost),
        "overall_roi": round(roi, 1),
        "at_risk_count": red + amber,
        "departments": list(set(e.department for e in active))
    }

@app.get("/api/employees")
def get_employees(db: Session = Depends(get_db)):
    # filtering logic omitted for brevity
    return [
    {
        "id": e.id if hasattr(e, 'id') else None,
        "employee_id": str(e.employee_id), 
        "name": e.name,
        "department": e.department if hasattr(e, 'department') else None,
        "role": e.role if hasattr(e, 'role') else None,
        "roi": float(e.roi) if hasattr(e, 'roi') and e.roi is not None else 0.0,
        "contribution_score": float(e.contribution_score) if hasattr(e, 'contribution_score') and e.contribution_score is not None else 0.0
    } for e in db.query(EmployeeContribution).all()
    ]

@app.get("/api/employees/{employee_id}")
def get_employee_detail(employee_id: str, db: Session = Depends(get_db)):
    # fetch and return full details, score breakdown, risk factors, intervention
    pass

@app.get("/api/exceptions")
def get_exceptions(db: Session = Depends(get_db)):
    critical = []
    warning = []
    on_track = []
    for e in db.query(EmployeeContribution).all():
        risks, level = identify_risk_factors(e)
        if level == "RED":
            critical.append({"name": e.name, "issue": " | ".join(risks)})
        elif level == "AMBER":
            warning.append({"name": e.name, "issue": " | ".join(risks)})
        else:
            on_track.append({"name": e.name})
    return {"critical": critical, "warning": warning, "on_track": on_track}

@app.get("/api/interventions")
def get_interventions(db: Session = Depends(get_db)):
    result = []
    for e in db.query(EmployeeContribution).filter(EmployeeContribution.risk_level.in_(["RED", "AMBER"])).all():
        risks, _ = identify_risk_factors(e)
        result.append({
            "employee_id": str(e.employee_id),
            "name": e.name,
            "risk_level": e.risk_level,
            "risk_factors": risks,
            "recommended_intervention": recommend_intervention(e, risks, e.risk_level),
            "roi": float(e.contribution_roi)
        })
    return sorted(result, key=lambda x: (x["risk_level"] == "RED", -x["roi"]))

@app.post("/api/employees/{employee_id}/intervene")
def intervene(employee_id: str, action: str, notes: str = "", db: Session = Depends(get_db)):
    # update employee status or record action
    pass