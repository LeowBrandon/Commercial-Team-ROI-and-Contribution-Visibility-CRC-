"""
Idempotent seed dataset for the CRC MVP pilot.
- Preserves ALL 6 canonical proposal personas at exact Proposal Sec 7 / 9.1 / p.95 figures in 2026-Q4
- Expands to 12 commercial employees across all 5 commercial functions (Enterprise Sales, SME Sales,
  Consulting, Product Management, Sales Support) with 4-quarter historical trajectories (2026-Q1..Q4)
- Seeds shared multi-function Deals (Component 4), 3-tier Cost Pools (Component 3),
  Governance Users (RBAC), initial Interventions, and Phase 2 AI Capture queue samples.
"""
from __future__ import annotations

import json
import uuid

from .database import DB
from .security import hash_password
from .services.ai_capture import extract_structured_payload
from .services.attribution import save_deal_splits
from .services.repository import upsert_contribution_record, utcnow_iso


def seed_demo_data(db: DB) -> None:
    now = utcnow_iso()

    # 1. Seed RBAC Governance Users (Section 8)
    if (db.fetchval("SELECT COUNT(*) FROM users") or 0) == 0:
        demo_pw = hash_password("crc-pilot-2026")
        users = [
            ("u-ops", "ops@crc-pilot.my", "Farah Nadia", "COMMERCIAL_OPS", "Commercial Operations"),
            ("u-head", "head.sales@crc-pilot.my", "Datuk Irfan Hakim", "DEPT_HEAD", "Enterprise Sales"),
            ("u-fin", "finance@crc-pilot.my", "Chong Kah Wai", "FINANCE", "Finance"),
            ("u-hr", "hr@crc-pilot.my", "Priya Subramaniam", "HR", "Human Resources"),
            ("u-admin", "admin@crc-pilot.my", "Leow Jin Tao", "ADMIN", "Executive Office"),
        ]
        for uid, email, name, role, dept in users:
            db.execute(
                """
                INSERT INTO users (id, email, full_name, role, department, hashed_password, is_active, created_at)
                VALUES (?, ?, ?, ?, ?, ?, 1, ?)
                """,
                (uid, email, name, role, dept, demo_pw, now),
            )

    if (db.fetchval("SELECT COUNT(*) FROM employees") or 0) > 0:
        db.commit()
        return

    # 2. Seed 12 Commercial Employees (first 6 match Proposal Sec 7 & p.95 to the exact ringgit in 2026-Q4!)
    roster = [
        # --- 6 Canonical Proposal Personas ---
        {
            "id": "emp-ahmad",
            "code": "EMP-00421",
            "name": "Ahmad bin Abdullah",
            "email": "ahmad.abdullah@crc-pilot.my",
            "department": "Enterprise Sales",
            "role": "Senior Account Manager",
            "comp": "Commission",
            "status": "ACTIVE",
            "targets": (5000000, 25.0, 90.0, 200.0),
            "q4": (5000000, 28.0, 91.0, 120000, 100000, 50000, 40000, 5000, 10000, 25000),  # Cost 350K, NGP 1.4M, Net 1.05M, ROI 300.0% GREEN
            "trend": [0.84, 0.90, 0.96, 1.00],
            "ngp_shift": [-2.0, -1.2, -0.5, 0.0],
        },
        {
            "id": "emp-siti",
            "code": "EMP-00422",
            "name": "Siti Aminah",
            "email": "siti.aminah@crc-pilot.my",
            "department": "Enterprise Sales",
            "role": "Account Manager",
            "comp": "Commission",
            "status": "ACTIVE",
            "targets": (4000000, 22.0, 90.0, 180.0),
            "q4": (4200000, 22.0, 90.0, 100000, 80000, 40000, 30000, 4000, 8000, 18000),  # Cost 280K, NGP 924K, Net 644K, ROI 230.0% GREEN
            "trend": [0.86, 0.91, 0.95, 1.00],
            "ngp_shift": [-1.5, -1.0, -0.4, 0.0],
        },
        {
            "id": "emp-raj",
            "code": "EMP-00423",
            "name": "Raj Kumar",
            "email": "raj.kumar@crc-pilot.my",
            "department": "SME Sales",
            "role": "Account Executive",
            "comp": "Bonus",
            "status": "ACTIVE",
            "targets": (3800000, 22.0, 88.0, 140.0),
            "q4": (3800000, 15.0, 85.0, 110000, 90000, 50000, 35000, 6000, 15000, 14000),  # Cost 320K, NGP 570K, Net 250K, ROI 78.1% AMBER
            "trend": [0.95, 0.98, 1.01, 1.00],
            "ngp_shift": [3.0, 1.8, 0.8, 0.0],
        },
        {
            "id": "emp-tan",
            "code": "EMP-00424",
            "name": "Tan Wei Ming",
            "email": "tan.weiming@crc-pilot.my",
            "department": "SME Sales",
            "role": "Account Executive",
            "comp": "Bonus",
            "status": "PIP",
            "targets": (3500000, 22.0, 88.0, 140.0),
            "q4": (3000000, 18.0, 80.0, 100000, 80000, 60000, 40000, 8000, 20000, 32000),  # Cost 340K, NGP 540K, Net 200K, ROI 58.8% AMBER
            "trend": [1.05, 1.02, 0.99, 1.00],
            "ngp_shift": [2.2, 1.4, 0.5, 0.0],
        },
        {
            "id": "emp-lim",
            "code": "EMP-00425",
            "name": "Lim Mei Ling",
            "email": "lim.meiling@crc-pilot.my",
            "department": "Consulting",
            "role": "Consultant",
            "comp": "Fixed",
            "status": "PIP",
            "targets": (3000000, 20.0, 85.0, 120.0),
            "q4": (2500000, 12.0, 70.0, 90000, 70000, 50000, 40000, 5000, 15000, 30000),  # Cost 300K, NGP 300K, Net 0, ROI 0.0% RED
            "trend": [1.08, 1.04, 1.01, 1.00],
            "ngp_shift": [3.5, 2.0, 1.0, 0.0],
        },
        {
            "id": "emp-mohd",
            "code": "EMP-00426",
            "name": "Mohd Hafiz",
            "email": "mohd.hafiz@crc-pilot.my",
            "department": "Consulting",
            "role": "Junior Consultant",
            "comp": "Fixed",
            "status": "ACTIVE",
            "targets": (2600000, 18.0, 85.0, 100.0),
            "q4": (2000000, 10.0, 60.0, 80000, 60000, 40000, 35000, 5000, 10000, 50000),  # Cost 280K, NGP 200K, Net -80K, ROI -28.6% RED
            "trend": [1.10, 1.06, 1.02, 1.00],
            "ngp_shift": [4.0, 2.5, 1.2, 0.0],
        },
        # --- 6 Additional Commercial Staff Covering All 5 Functions ---
        {
            "id": "emp-aishah",
            "code": "EMP-00427",
            "name": "Aishah binti Rahman",
            "email": "aishah.rahman@crc-pilot.my",
            "department": "Enterprise Sales",
            "role": "Principal Account Director",
            "comp": "Commission",
            "status": "ACTIVE",
            "targets": (5200000, 28.0, 92.0, 220.0),
            "q4": (5600000, 31.0, 95.0, 130000, 125000, 55000, 42000, 6000, 12000, 30000),  # Cost 400K, NGP 1.736M, Net 1.336M, ROI 334.0% GREEN
            "trend": [0.80, 0.88, 0.94, 1.00],
            "ngp_shift": [-2.5, -1.5, -0.5, 0.0],
        },
        {
            "id": "emp-daniel",
            "code": "EMP-00428",
            "name": "Daniel Wong",
            "email": "daniel.wong@crc-pilot.my",
            "department": "Product Management",
            "role": "Commercial Product Lead",
            "comp": "Bonus",
            "status": "ACTIVE",
            "targets": (2800000, 30.0, 90.0, 160.0),
            "q4": (3100000, 32.0, 93.0, 115000, 25000, 48000, 34000, 9000, 6000, 23000),  # Cost 260K, NGP 992K, Net 732K, ROI 281.5% GREEN
            "trend": [0.85, 0.91, 0.96, 1.00],
            "ngp_shift": [-1.8, -1.0, -0.3, 0.0],
        },
        {
            "id": "emp-kavitha",
            "code": "EMP-00429",
            "name": "Kavitha Nair",
            "email": "kavitha.nair@crc-pilot.my",
            "department": "Product Management",
            "role": "Solutions Product Manager",
            "comp": "Bonus",
            "status": "ACTIVE",
            "targets": (2400000, 28.0, 90.0, 140.0),
            "q4": (2450000, 26.0, 91.0, 102000, 18000, 36000, 30000, 7000, 5000, 22000),  # Cost 220K, NGP 637K, Net 417K, ROI 189.5% GREEN
            "trend": [0.88, 0.92, 0.97, 1.00],
            "ngp_shift": [-1.0, -0.5, 0.0, 0.0],
        },
        {
            "id": "emp-syafiq",
            "code": "EMP-00430",
            "name": "Syafiq Azman",
            "email": "syafiq.azman@crc-pilot.my",
            "department": "Sales Support",
            "role": "Senior Pre-Sales Engineer",
            "comp": "Fixed",
            "status": "ACTIVE",
            "targets": (2200000, 25.0, 90.0, 130.0),
            "q4": (2350000, 26.5, 92.0, 98000, 12000, 26000, 28000, 6000, 4000, 21000),  # Cost 195K, NGP 622.75K, Net 427.75K, ROI 219.4% GREEN
            "trend": [0.86, 0.92, 0.96, 1.00],
            "ngp_shift": [-1.2, -0.6, -0.2, 0.0],
        },
        {
            "id": "emp-jason",
            "code": "EMP-00431",
            "name": "Jason Lee",
            "email": "jason.lee@crc-pilot.my",
            "department": "Sales Support",
            "role": "Commercial Bid Specialist",
            "comp": "Fixed",
            "status": "ACTIVE",
            "targets": (2000000, 22.0, 88.0, 110.0),
            "q4": (1950000, 21.0, 87.0, 86000, 8000, 20000, 26000, 5000, 5000, 20000),  # Cost 170K, NGP 409.5K, Net 239.5K, ROI 140.9% GREEN
            "trend": [0.90, 0.94, 0.97, 1.00],
            "ngp_shift": [-0.8, -0.4, -0.1, 0.0],
        },
        {
            "id": "emp-farid",
            "code": "EMP-00432",
            "name": "Farid Iskandar",
            "email": "farid.iskandar@crc-pilot.my",
            "department": "SME Sales",
            "role": "Territory Account Executive",
            "comp": "Commission",
            "status": "ACTIVE",
            "targets": (3000000, 20.0, 88.0, 130.0),
            "q4": (2400000, 14.5, 72.0, 94000, 64000, 32000, 30000, 5000, 24000, 26000),  # Cost 275K, NGP 348K, Net 73K, ROI 26.5% RED
            "trend": [1.02, 0.99, 0.97, 1.00],
            "ngp_shift": [2.8, 1.8, 0.8, 0.0],
        },
    ]

    periods = ["2026-Q1", "2026-Q2", "2026-Q3", "2026-Q4"]

    for item in roster:
        t_rev, t_ngp, t_coll, t_roi = item["targets"]
        db.execute(
            """
            INSERT INTO employees (
                id, employee_code, name, email, department, role, compensation_type, status,
                target_revenue, target_ngp_pct, target_collection_pct, target_roi_pct,
                created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                item["id"],
                item["code"],
                item["name"],
                item["email"],
                item["department"],
                item["role"],
                item["comp"],
                item["status"],
                t_rev,
                t_ngp,
                t_coll,
                t_roi,
                now,
                now,
            ),
        )
        emp_row = db.fetchone("SELECT * FROM employees WHERE id = ?", (item["id"],))
        rev4, ngp4, coll4, sal, comm, inc, ben, trn, ent, ovh = item["q4"]

        for q_idx, period in enumerate(periods):
            scale = item["trend"][q_idx]
            ngp_adj = max(8.0, min(42.0, ngp4 + item["ngp_shift"][q_idx]))
            # Keep exact Q4 numbers untouched; gently vary prior quarters for realistic trend charts
            if period == "2026-Q4":
                q_rev, q_ngp, q_coll = rev4, ngp4, coll4
                q_comm, q_inc, q_ent = comm, inc, ent
            else:
                q_rev = round(rev4 * scale, 2)
                q_ngp = round(ngp_adj, 1)
                q_coll = round(max(55.0, min(98.0, coll4 - (3 - q_idx) * 1.1)), 1)
                q_comm = round(comm * (0.92 + 0.03 * q_idx), 2)
                q_inc = round(inc * (0.94 + 0.02 * q_idx), 2)
                q_ent = round(ent * (0.92 + 0.03 * q_idx), 2)

            upsert_contribution_record(
                db,
                employee=emp_row,  # type: ignore
                period=period,
                revenue_attributed=q_rev,
                ngp_percentage=q_ngp,
                collection_percentage=q_coll,
                base_salary=sal,
                commission=q_comm,
                incentives=q_inc,
                benefits=ben,
                training_cost=trn,
                entertainment_cost=q_ent,
                allocated_overhead=ovh,
            )

    # 3. Seed Shared Multi-Function Deals & Zero-Double-Counting Attributions (Component 4)
    deals_seed = [
        (
            "deal-001", "DL-2026-101", "Maybank Hybrid Cloud Core Modernization", "Malayan Banking Berhad",
            "Enterprise", "Cloud Platform", "2026-Q4", 4800000, 31.0, 94.0, "SALES_PRODUCT_CONSULTING", "CONFIRMED",
            "Joint enterprise win led by Aishah with Product architecture & Pre-Sales bid support.",
            [
                {"employee_id": "emp-aishah", "function_role": "Sales", "allocation_pct": 40.0, "hours_invested": 120, "rationale": "Executive sponsor & contract closure"},
                {"employee_id": "emp-daniel", "function_role": "Product", "allocation_pct": 30.0, "hours_invested": 95, "rationale": "Solution blueprint & roadmap alignment"},
                {"employee_id": "emp-syafiq", "function_role": "Sales Support", "allocation_pct": 30.0, "hours_invested": 90, "rationale": "Technical POC & RFP architecture"},
            ],
        ),
        (
            "deal-002", "DL-2026-102", "Petronas AI Predictive Maintenance Suite", "Petronas Digital Sdn Bhd",
            "Enterprise", "AI & Data Analytics", "2026-Q4", 4200000, 29.5, 92.0, "SALES_SUPPORT", "CONFIRMED",
            "Enterprise expansion with heavy technical discovery from Sales Support.",
            [
                {"employee_id": "emp-ahmad", "function_role": "Sales", "allocation_pct": 70.0, "hours_invested": 140, "rationale": "Account lead & commercial negotiation"},
                {"employee_id": "emp-syafiq", "function_role": "Sales Support", "allocation_pct": 30.0, "hours_invested": 60, "rationale": "ML pipeline demo & sizing"},
            ],
        ),
        (
            "deal-003", "DL-2026-103", "CIMB Zero-Trust SOC Managed Services", "CIMB Group",
            "Enterprise", "Cybersecurity", "2026-Q4", 3600000, 26.0, 91.0, "SALES_PRODUCT_CONSULTING", "CONFIRMED",
            "3-year managed security retainer involving Product & Consulting handover.",
            [
                {"employee_id": "emp-siti", "function_role": "Sales", "allocation_pct": 40.0, "hours_invested": 110, "rationale": "Primary account closure"},
                {"employee_id": "emp-kavitha", "function_role": "Product", "allocation_pct": 30.0, "hours_invested": 85, "rationale": "Security SLA packaging"},
                {"employee_id": "emp-lim", "function_role": "Consulting", "allocation_pct": 30.0, "hours_invested": 85, "rationale": "Compliance assessment & onboarding"},
            ],
        ),
        (
            "deal-004", "DL-2026-104", "Tenaga Nasional ERP Analytics Rollout", "Tenaga Nasional Berhad",
            "Public Sector", "Managed Services", "2026-Q4", 3100000, 24.0, 88.0, "MULTI_TEAM_DELIVERY", "CONFIRMED",
            "Multi-team public-sector delivery allocated by logged project hours.",
            [
                {"employee_id": "emp-ahmad", "function_role": "Sales", "allocation_pct": 35.0, "hours_invested": 70, "rationale": "Tender lead"},
                {"employee_id": "emp-daniel", "function_role": "Product", "allocation_pct": 35.0, "hours_invested": 70, "rationale": "Platform integration"},
                {"employee_id": "emp-jason", "function_role": "Sales Support", "allocation_pct": 30.0, "hours_invested": 60, "rationale": "Tender compliance & bid book"},
            ],
        ),
        (
            "deal-005", "DL-2026-105", "Sunway Retail POS Cloud Migration", "Sunway Group",
            "Mid-Market", "Cloud Platform", "2026-Q4", 2400000, 17.5, 84.0, "SALES_SUPPORT", "CONFIRMED",
            "Mid-market cloud migration with standard 70/30 commercial split.",
            [
                {"employee_id": "emp-raj", "function_role": "Sales", "allocation_pct": 70.0, "hours_invested": 84, "rationale": "Deal origination & closure"},
                {"employee_id": "emp-jason", "function_role": "Sales Support", "allocation_pct": 30.0, "hours_invested": 36, "rationale": "Sizing & migration costing"},
            ],
        ),
        (
            "deal-006", "DL-2026-106", "SME Manufacturing Hardware & Licensing Bundle", "Klang Valley Precision Mfg",
            "SME", "Advisory", "2026-Q4", 1900000, 13.5, 76.0, "SINGLE_SALES", "CONFIRMED",
            "Low-margin SME resale bundle driving margin dilution.",
            [
                {"employee_id": "emp-tan", "function_role": "Sales", "allocation_pct": 100.0, "hours_invested": 95, "rationale": "Sole sales owner"},
            ],
        ),
        (
            "deal-007", "DL-2026-107", "Regional Logistics Fleet Portal Customization", "MYFreight Logistics",
            "SME", "Advisory", "2026-Q4", 1600000, 11.0, 65.0, "MULTI_SUPPORT_WEIGHTED", "PENDING_REVIEW",
            "Scope creep eroded consulting NGP margin; disputed split awaiting Commercial Ops review.",
            [
                {"employee_id": "emp-farid", "function_role": "Sales", "allocation_pct": 50.0, "hours_invested": 65, "rationale": "Client relationship & deal sign-off"},
                {"employee_id": "emp-mohd", "function_role": "Consulting", "allocation_pct": 50.0, "hours_invested": 65, "rationale": "Custom engineering delivery"},
            ],
        ),
        (
            "deal-008", "DL-2026-108", "Axiata Data Governance Accelerator", "Axiata Digital",
            "Enterprise", "AI & Data Analytics", "2026-Q4", 2850000, 33.0, 96.0, "SALES_PRODUCT_CONSULTING", "CONFIRMED",
            "High-margin data governance engagement — benchmark commercial profitability.",
            [
                {"employee_id": "emp-aishah", "function_role": "Sales", "allocation_pct": 40.0, "hours_invested": 80, "rationale": "Strategic expansion"},
                {"employee_id": "emp-kavitha", "function_role": "Product", "allocation_pct": 30.0, "hours_invested": 60, "rationale": "Accelerator IP modules"},
                {"employee_id": "emp-siti", "function_role": "Sales", "allocation_pct": 30.0, "hours_invested": 60, "rationale": "Co-sell enterprise sponsor"},
            ],
        ),
    ]

    for (
        did, code, dname, cname, seg, pline, period, val, ngp, coll, scen, status, notes, splits
    ) in deals_seed:
        db.execute(
            """
            INSERT INTO deals (
                id, deal_code, deal_name, client_name, client_segment, product_line,
                period, deal_value, ngp_percentage, collection_percentage,
                scenario_type, status, notes, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (did, code, dname, cname, seg, pline, period, val, ngp, coll, scen, status, notes, now, now),
        )
        save_deal_splits(db, deal_id=did, deal_value=val, ngp_percentage=ngp, splits=splits)

    # 4. Seed 3-Tier Cost Pools (Component 3 — Department & Company Levels)
    cost_pools = [
        ("cp-1", "2026-Q4", "DEPARTMENT", "Enterprise Sales", "DEPT_ADMIN", None, "Enterprise CRM licenses, proposal tooling & travel pool", 48000, "HEADCOUNT"),
        ("cp-2", "2026-Q4", "DEPARTMENT", "Enterprise Sales", "INTER_DEPT_SERVICE", "Sales Support", "Inter-departmental pre-sales RFP & solution engineering recharge", 36000, "DIRECT_USAGE"),
        ("cp-3", "2026-Q4", "DEPARTMENT", "SME Sales", "DEPT_ADMIN", None, "SME outbound dialer, lead enrichment & territory admin", 42000, "HEADCOUNT"),
        ("cp-4", "2026-Q4", "DEPARTMENT", "Consulting", "DEPT_ADMIN", None, "Project management tooling, lab environments & QA overhead", 52000, "HEADCOUNT"),
        ("cp-5", "2026-Q4", "DEPARTMENT", "Product Management", "DEPT_ADMIN", None, "Demo cloud sandbox & product marketing collateral", 28000, "HEADCOUNT"),
        ("cp-6", "2026-Q4", "COMPANY", None, "CENTRAL_ADMIN", "Finance / IT", "Central office lease, enterprise IT security & finance ops allocation", 110000, "HEADCOUNT"),
        ("cp-7", "2026-Q4", "COMPANY", None, "STRATEGIC_INVESTMENT", "Executive Office", "AI Commercial Enablement & ASEAN Partner Ecosystem Fund", 85000, "REVENUE_SHARE"),
    ]
    for cid, period, level, dept, cat, src, desc, amt, method in cost_pools:
        db.execute(
            """
            INSERT INTO cost_pools (
                id, period, level, department, category, source_department,
                description, amount, allocation_method, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (cid, period, level, dept, cat, src, desc, amt, method, now),
        )

    # 5. Seed Realistic Initial Interventions (Interface 4)
    interventions = [
        (
            "int-1", "emp-lim", "2026-Q4", "ASSIGN_PIP", "IN_PROGRESS",
            "Datuk Irfan Hakim", "DEPT_HEAD", 85.0, 60, 0.0,
            "Zero net contribution (RM300K NGP vs RM300K cost). Enrolling in 60-day PIP focused on higher-margin Managed Services scoping and reducing delivery overruns.",
            "Farah Nadia",
        ),
        (
            "int-2", "emp-tan", "2026-Q4", "COST_REVIEW", "OPEN",
            "Chong Kah Wai", "FINANCE", 100.0, 45, 58.8,
            "Total cost RM340K is highest in SME Sales despite RM3.0M revenue. Finance & HR auditing incentive tiers and RM20K hospitality spend.",
            "Farah Nadia",
        ),
        (
            "int-3", "emp-raj", "2026-Q4", "PRODUCT_COACHING", "OPEN",
            "Farah Nadia", "COMMERCIAL_OPS", 120.0, 60, 78.1,
            "Strong RM3.8M volume but 15% NGP margin trails SME target (22%). Pairing with Product Lead Daniel Wong to upsell Cloud & Cybersecurity bundles.",
            "Farah Nadia",
        ),
    ]
    for iid, eid, period, atype, status, owner, orole, tgt, days, roi0, notes, created_by in interventions:
        db.execute(
            """
            INSERT INTO interventions (
                id, employee_id, period, action_type, status, owner_name, owner_role,
                target_roi_pct, due_days, roi_at_creation, notes, created_by, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (iid, eid, period, atype, status, owner, orole, tgt, days, roi0, notes, created_by, now, now),
        )

    # 6. Seed Phase 2 AI Capture Queue Samples (Section 12 exact example + expense receipt)
    ai_samples = [
        (
            "EMAIL",
            "Ahmad bin Abdullah has just closed a deal with Axiata Enterprise worth RM500K with an NGP margin of 30% and 95% collection commitment.",
            "2026-Q4",
        ),
        (
            "EXPENSE_RECEIPT",
            "Client hospitality dinner receipt submitted by Farid Iskandar for MYFreight account review — RM8,500 entertainment expense.",
            "2026-Q4",
        ),
    ]
    for src_type, raw_text, period in ai_samples:
        parsed = extract_structured_payload(db, source_type=src_type, raw_text=raw_text, period=period)
        db.execute(
            """
            INSERT INTO ai_extraction_queue (
                id, source_type, raw_text, extracted_json, matched_employee_id, matched_employee_name,
                period, confidence_score, is_duplicate_suspected, duplicate_reason,
                status, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'PENDING_VALIDATION', ?)
            """,
            (
                str(uuid.uuid4()),
                src_type,
                raw_text,
                json.dumps(parsed["extracted"]),
                parsed["matched_employee_id"],
                parsed["matched_employee_name"],
                period,
                parsed["confidence_score"],
                1 if parsed["is_duplicate_suspected"] else 0,
                parsed["duplicate_reason"],
                now,
            ),
        )

    # 7. Seed Initial Audit Log Entries
    audit_entries = [
        ("Farah Nadia", "COMMERCIAL_OPS", "system", "2026-Q4", "PILOT_BASELINE_LOADED", "Loaded Q1–Q4 2026 commercial baseline across 12 employees, 5 functions, 8 shared deals, and 7 overhead pools."),
        ("Chong Kah Wai", "FINANCE", "cost_pool", "2026-Q4", "COST_POOLS_VERIFIED", "Verified 7-category employee costs and central overhead pools with Finance GL."),
        ("Datuk Irfan Hakim", "DEPT_HEAD", "intervention", "int-1", "ASSIGN_PIP", "Initiated 60-day PIP for Lim Mei Ling following Q4 zero net contribution review."),
    ]
    for actor, role, etype, eid, action, summary in audit_entries:
        db.execute(
            """
            INSERT INTO audit_logs (id, actor_name, actor_role, entity_type, entity_id, action, summary, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (str(uuid.uuid4()), actor, role, etype, eid, action, summary, now),
        )

    db.commit()
