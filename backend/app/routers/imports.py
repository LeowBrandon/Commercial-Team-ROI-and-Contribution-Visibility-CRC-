"""Bulk CSV & Excel (.xlsx) Import / Export router (Section 18 & 20)."""
from __future__ import annotations

import uuid
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from fastapi.responses import PlainTextResponse

from ..config import settings
from ..database import DB, get_db
from ..security import require_roles
from ..services.audit import log_audit
from ..services.repository import upsert_contribution_record, utcnow_iso
from ..services.spreadsheet import (
    generate_csv_export,
    generate_csv_template,
    parse_csv_bytes,
    parse_xlsx_bytes,
)

router = APIRouter(prefix="/api/imports", tags=["Spreadsheet Import & Export"])


def _num(val: str | None, default: float = 0.0) -> float:
    if not val:
        return default
    cleaned = str(val).replace(",", "").replace("RM", "").replace("%", "").strip()
    return float(cleaned) if cleaned else default


@router.get("/template.csv")
def download_csv_template():
    return PlainTextResponse(
        content=generate_csv_template(),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="crc_employee_import_template.csv"'},
    )


@router.get("/export.csv")
def export_period_csv(period: str = Query(default=settings.default_period), db: DB = Depends(get_db)):
    rows = db.fetchall(
        """
        SELECT e.employee_code, e.name, e.department, e.role, e.compensation_type, e.status,
               cr.period, cr.revenue_attributed, cr.ngp_percentage, cr.ngp_amount,
               cr.collection_percentage, cr.base_salary, cr.commission, cr.incentives,
               cr.benefits, cr.training_cost, cr.entertainment_cost, cr.allocated_overhead,
               cr.total_cost, cr.net_contribution, cr.contribution_roi,
               cr.cash_adjusted_net_contribution, cr.cash_adjusted_roi,
               cr.composite_score, cr.risk_level
        FROM contribution_records cr
        JOIN employees e ON e.id = cr.employee_id
        WHERE cr.period = ?
        ORDER BY cr.contribution_roi DESC
        """,
        (period,),
    )
    return PlainTextResponse(
        content=generate_csv_export(rows),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="crc_contributions_{period}.csv"'},
    )


@router.post("/upload")
async def upload_spreadsheet(
    file: UploadFile = File(...),
    default_period: str = Query(default=settings.default_period),
    db: DB = Depends(get_db),
    user: dict = Depends(require_roles("COMMERCIAL_OPS", "FINANCE", "HR", "ADMIN")),
):
    filename = (file.filename or "").lower()
    raw_bytes = await file.read()
    if not raw_bytes:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    try:
        if filename.endswith(".xlsx"):
            rows = parse_xlsx_bytes(raw_bytes)
        elif filename.endswith(".csv") or filename.endswith(".txt"):
            rows = parse_csv_bytes(raw_bytes)
        else:
            raise HTTPException(status_code=400, detail="Unsupported file format. Please upload a .csv or .xlsx file.")
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Failed to parse spreadsheet: {exc}") from exc

    if not rows:
        raise HTTPException(status_code=400, detail="No data rows found in uploaded spreadsheet.")

    created_count = 0
    updated_count = 0
    errors: list[dict] = []
    now = utcnow_iso()

    for idx, row in enumerate(rows, start=2):
        name = (row.get("name") or "").strip()
        dept = (row.get("department") or "").strip()
        if not name or not dept:
            errors.append({"row": idx, "error": "Missing required 'name' or 'department' column."})
            continue

        try:
            code = (row.get("employee_code") or "").strip().upper()
            comp_type = (row.get("compensation_type") or "Commission").strip().title()
            if comp_type not in ("Commission", "Bonus", "Fixed"):
                comp_type = "Commission"
            role = (row.get("role") or "Account Manager").strip()
            period = (row.get("period") or default_period).strip()

            existing_emp = None
            if code:
                existing_emp = db.fetchone("SELECT * FROM employees WHERE employee_code = ?", (code,))
            if not existing_emp:
                existing_emp = db.fetchone("SELECT * FROM employees WHERE LOWER(name) = LOWER(?)", (name,))

            if existing_emp:
                emp_id = existing_emp["id"]
                db.execute(
                    """
                    UPDATE employees
                    SET department = ?, role = ?, compensation_type = ?,
                        target_revenue = ?, target_ngp_pct = ?, target_collection_pct = ?,
                        updated_at = ?
                    WHERE id = ?
                    """,
                    (
                        dept,
                        role,
                        comp_type,
                        _num(row.get("target_revenue"), float(existing_emp["target_revenue"])),
                        _num(row.get("target_ngp_pct"), float(existing_emp["target_ngp_pct"])),
                        _num(row.get("target_collection_pct"), float(existing_emp["target_collection_pct"])),
                        now,
                        emp_id,
                    ),
                )
                updated_count += 1
            else:
                emp_id = str(uuid.uuid4())
                if not code:
                    cnt = db.fetchval("SELECT COUNT(*) FROM employees") or 0
                    code = f"EMP-{500 + int(cnt) + 1:05d}"
                db.execute(
                    """
                    INSERT INTO employees (
                        id, employee_code, name, email, department, role, compensation_type, status,
                        target_revenue, target_ngp_pct, target_collection_pct, target_roi_pct,
                        created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, 'ACTIVE', ?, ?, ?, 150.0, ?, ?)
                    """,
                    (
                        emp_id,
                        code,
                        name,
                        row.get("email") or None,
                        dept,
                        role,
                        comp_type,
                        _num(row.get("target_revenue"), 3500000.0),
                        _num(row.get("target_ngp_pct"), 22.0),
                        _num(row.get("target_collection_pct"), 90.0),
                        now,
                        now,
                    ),
                )
                created_count += 1

            emp = db.fetchone("SELECT * FROM employees WHERE id = ?", (emp_id,))
            upsert_contribution_record(
                db,
                employee=emp,  # type: ignore
                period=period,
                revenue_attributed=_num(row.get("revenue_attributed"), 0.0),
                ngp_percentage=_num(row.get("ngp_percentage"), 0.0),
                collection_percentage=_num(row.get("collection_percentage"), 90.0),
                base_salary=_num(row.get("base_salary"), 0.0),
                commission=_num(row.get("commission"), 0.0),
                incentives=_num(row.get("incentives"), 0.0),
                benefits=_num(row.get("benefits"), 0.0),
                training_cost=_num(row.get("training_cost"), 0.0),
                entertainment_cost=_num(row.get("entertainment_cost"), 0.0),
                allocated_overhead=_num(row.get("allocated_overhead"), 0.0),
            )
        except Exception as exc:
            errors.append({"row": idx, "error": str(exc)})

    log_audit(
        db,
        actor=user,
        entity_type="bulk_import",
        entity_id=filename,
        action="SPREADSHEET_IMPORT",
        summary=f"Imported '{file.filename}': {created_count} created, {updated_count} updated, {len(errors)} error(s).",
    )
    db.commit()

    return {
        "filename": file.filename,
        "rows_processed": len(rows),
        "created": created_count,
        "updated": updated_count,
        "errors": errors,
    }
