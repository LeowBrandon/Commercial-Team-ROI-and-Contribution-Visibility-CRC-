"""Authentication and Role-Based Governance Perspective routes."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from ..database import DB, get_db
from ..schemas import DemoSwitchRequest, LoginRequest
from ..security import create_access_token, get_current_user, verify_password

router = APIRouter(prefix="/api/auth", tags=["Authentication & Governance"])

ROLE_PERMISSIONS = {
    "COMMERCIAL_OPS": {
        "label": "Head of Commercial Operations",
        "authority": "Owns unified employee contribution data, updates records, initiates interventions, validates AI captures.",
        "can_edit_employees": True,
        "can_edit_attributions": True,
        "can_manage_costs": True,
        "can_initiate_interventions": True,
        "can_approve_release": False,
        "can_validate_ai": True,
    },
    "DEPT_HEAD": {
        "label": "Commercial Department Head",
        "authority": "Reviews at-risk staff, approves PIPs and reassignment/release decisions, balances short-term ROI with development.",
        "can_edit_employees": False,
        "can_edit_attributions": True,
        "can_manage_costs": False,
        "can_initiate_interventions": True,
        "can_approve_release": True,
        "can_validate_ai": False,
    },
    "FINANCE": {
        "label": "Finance Controller",
        "authority": "Provides NGP, EBITDA, collections, and overhead cost pools; runs cost allocations and recommends cost optimization.",
        "can_edit_employees": True,
        "can_edit_attributions": False,
        "can_manage_costs": True,
        "can_initiate_interventions": False,
        "can_approve_release": False,
        "can_validate_ai": True,
    },
    "HR": {
        "label": "Human Resources Partner",
        "authority": "Provides salary, commission, and statutory benefit data (EPF/SOCSO/EIS); advises on PIPs and exit compliance.",
        "can_edit_employees": True,
        "can_edit_attributions": False,
        "can_manage_costs": False,
        "can_initiate_interventions": True,
        "can_approve_release": True,
        "can_validate_ai": False,
    },
    "ADMIN": {
        "label": "System Administrator",
        "authority": "Full cross-functional governance visibility and system administration.",
        "can_edit_employees": True,
        "can_edit_attributions": True,
        "can_manage_costs": True,
        "can_initiate_interventions": True,
        "can_approve_release": True,
        "can_validate_ai": True,
    },
}


def _serialize_user(user: dict) -> dict:
    perms = ROLE_PERMISSIONS.get(user["role"], ROLE_PERMISSIONS["COMMERCIAL_OPS"])
    return {
        "id": user["id"],
        "email": user["email"],
        "full_name": user["full_name"],
        "role": user["role"],
        "department": user.get("department"),
        "role_label": perms["label"],
        "authority": perms["authority"],
        "permissions": {k: v for k, v in perms.items() if k.startswith("can_")},
    }


@router.post("/login")
def login(payload: LoginRequest, db: DB = Depends(get_db)):
    user = db.fetchone("SELECT * FROM users WHERE LOWER(email) = LOWER(?) AND is_active = 1", (payload.email,))
    if not user or not verify_password(payload.password, user["hashed_password"]):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")
    token = create_access_token(user)
    return {"access_token": token, "token_type": "bearer", "user": _serialize_user(user)}


@router.post("/demo-switch")
def demo_switch_role(payload: DemoSwitchRequest, db: DB = Depends(get_db)):
    """One-click stakeholder role switcher issuing a real signed JWT for pilot governance demos."""
    user = db.fetchone("SELECT * FROM users WHERE role = ? AND is_active = 1 LIMIT 1", (payload.role,))
    if not user:
        raise HTTPException(status_code=404, detail=f"No demo account found for role {payload.role}")
    token = create_access_token(user)
    return {"access_token": token, "token_type": "bearer", "user": _serialize_user(user)}


@router.get("/me")
def get_me(user: dict = Depends(get_current_user)):
    return _serialize_user(user)


@router.get("/roles")
def list_governance_roles(db: DB = Depends(get_db)):
    users = db.fetchall("SELECT id, email, full_name, role, department FROM users WHERE is_active = 1 ORDER BY role")
    return [
        {
            "role": u["role"],
            "email": u["email"],
            "full_name": u["full_name"],
            "department": u["department"],
            **ROLE_PERMISSIONS.get(u["role"], {}),
        }
        for u in users
    ]
