# Comprehensive Analysis & Evaluation: CRC Proposal PDF & Existing Prototype

**Project:** Commercial Team ROI and Contribution Visibility (CRC)  
**Proposal Analyzed:** [`pdf-1788600200030.pdf`](../pdf-1788600200030.pdf) (102 pages, by Leow Jin Tao)  
**Legacy Prototype Audited:** `crc-prototype/crc-prototype/` (preserved in git history commits `b898347a` / `f8538f66`)

---

## Executive Summary

| Dimension | Proposal PDF | Legacy Prototype | Target MVP Remediation |
| :--- | :---: | :---: | :--- |
| **Strategic & Business Framing** | **8.5 / 10** | 5.0 / 10 | Preserved 100% of business logic, Malaysia RM/statutory framing, and governance principles |
| **Financial & Mathematical Integrity** | **3.5 / 10** | **1.5 / 10** | Reconciled into CFO-defensible **NGP Basis** (default, matching proposal tables) + live **Cash-Adjusted NGP Basis** toggle |
| **Data Model & Component Coverage** | **5.0 / 10** | **2.5 / 10** | Normalized 9-table schema covering all 5 Components + all 5 Interfaces + Phase 2 AI Capture with HITL |
| **Software Engineering & UX** | — | **2.0 / 10** | Full CRUD, working endpoints, executive design system, real Recharts analytics, strict TypeScript, zero stubbed code |
| **Security, Governance & DevOps** | **6.5 / 10** | **1.5 / 10** | JWT + RBAC stakeholder perspectives, audit logging, working Docker + Nginx proxy, pytest suite, clean `.gitignore` |

---

## 1. Proposal PDF Analysis & Evaluation

### 1.1 Strengths
- **Clear Executive Problem Diagnosis (Sections 1–2):** Precisely identifies the three failure modes in multi-function B2B technology commercial teams: *Contribution Visibility Gap* (Revenue ≠ NGP ≠ EBITDA ≠ Collected Cash), *Fragmented Information* across Finance/HR/Commercial Management, and *Attribution & Double-Counting Ambiguity*.
- **Disciplined, Pragmatic 12-Week Scope (Sections 3, 15, 20):** Explicitly avoids high-risk CRM/ERP replacement and external consultants; layers decision-support visibility on existing exports.
- **Mature Governance & AI Restraint (Sections 8, 12–13, 17):** Establishes *"Local Visibility, Shared Accountability"* and enforces *"Standardize data first → Automate capture → Predictive optimization"* with *"Do Not Allow AI to Make Decisions"*.
- **Business-Outcome KPIs (Section 16):** Rejects vanity metrics (dashboard logins) in favor of quarterly Commercial Team ROI, reducing `<80% ROI` staff proportion, cost visibility accuracy, and manual escalation reduction.

### 1.2 Critical Gaps & Contradictions Identified

1. **Three Mutually Contradictory ROI Formulas:**
   - **Variant A (Component 2 p. 8, Sec 5.1 p. 14, Sec 6 p. 16):** Uses `Gross Revenue − Total Employee Cost` (e.g. RM5M − RM400K = RM4.6M, **1,150% ROI**). Financially flawed because it ignores COGS/delivery margin and directly contradicts Sec 2.1 (*"revenue does not equal profit"*).
   - **Variant B (Sec 7 p. 18, Sec 9.1 p. 20, Interface 2 p. 26, Demo Data p. 95):** Uses `NGP (Revenue × NGP%) − Total Employee Cost` (Ahmad: `RM1.4M − RM350K = RM1.05M`, **300% ROI**; Lim: `RM300K − RM300K = RM0`, **0% ROI**). Financially sound gross-margin basis, though p. 20 mislabels NGP (`RM1.4M`) as `"EBITDA"`.
   - **Variant C (Component 1 p. 7, Sec 6 p. 17):** Uses `EBITDA Contribution − Total Employee Cost` (Department: `RM7.5M − RM3.0M = RM4.5M`, **150% ROI**). Risks double-deducting employee payroll unless defined as *Pre-Commercial-Cost Contribution*.
   - **Unimplemented Collection Adjustment:** Sec 5.1 p. 14 states Revenue Contribution is *"Adjusted by collection status"*, yet zero worked examples incorporate Collection Rate.

2. **Internal Arithmetic & Mockup Mismatches:**
   - **Sec 10.1 (p. 21):** 5 low-ROI (`<80%`) employees averaging RM300K cost improving to `150%` ROI would yield at least `+70pp × RM300K = RM210K/employee` (`RM1.05M+/yr`), not the stated `RM105K/employee` (`RM525K/yr`).
   - **Sec 6 (p. 17):** *"If ROI improves by 20%: Additional Net Contribution RM0.9M"* treats 20% as a *relative* jump (`150% → 180%`, `+30pp`) rather than `+20pp` (`RM0.6M`).
   - **Interface 1 Mockup (p. 25):** Distribution sums `12 + 18 + 10 + 5 = 45` (`At Risk <50% = 5`), yet both KPI card and bottom alert state **`At Risk Staff: 8`**.
   - **Interface 3 Mockup (p. 26):** Displays 4 component sub-scores (`68/100`, `45/100`, `55/100`, `80/100`) with zero formula specification anywhere in the document.
   - **Copy-Paste Slip (p. 67):** References an unrelated *"Booking-to-SPA prototype"*.

3. **Underspecified Single-Table Data Model (Section 19, p. 34):**
   - A single flat `employee_contributions` table cannot support quarterly trends, approved KPI targets (listed on p. 7), shared deal/project attributions constrained to 100% (Component 4), department/company overhead pools (Component 3), intervention workflow audit logs (Interface 4), or AI extraction staging queues (Sec 12).
   - `contribution_roi DECIMAL(5,2)` overflows PostgreSQL at `≥ 1,000%`.

4. **Fairness, Attribution Bias & Compliance:**
   - Applying uniform ROI bands to non-closing roles (Sales Support, Consulting, Product) without attribution credit systematically penalizes delivery staff.
   - Weighting shared attribution by *"Contribution ROI scores"* (Component 4, p. 10) creates a self-reinforcing circular bias; objective inputs (role templates and hours invested) should be used instead.
   - Sensitive payroll/PIP/release data requires RBAC and PDPA-aligned audit logging.

---

## 2. Legacy Prototype Codebase Audit

1. **Broken Core Formula (`backend/app/scoring.py:11-13`):** Computes `revenue_attributed - total_cost` instead of NGP-based net contribution. In `crc.db` and PDF p. 38, all 6 demo employees show **614%–1,400% ROI** (Overall **993.3%**), with **0 RED** and **5 GREEN**, completely invalidating the risk engine.
2. **Stubbed Endpoints (`backend/app/main.py:67-70, 102-105`):** `GET /api/employees/{id}` and `POST /api/employees/{id}/intervene` are empty `pass` bodies.
3. **Runtime Crash on Employee Register (`backend/app/main.py:52-65` vs `EmployeeRegister.tsx:125-134`):** Backend returns non-existent fields `e.roi` and `e.contribution_score` (`0.0`) and omits all financial/risk columns; frontend crashes immediately on `emp.revenue_attributed.toLocaleString()`. Backend query filters are unimplemented.
4. **Zero Navigation Chrome (`frontend/src/App.tsx`):** No sidebar, header, or route links exist; `theme.ts` is never mounted in `<ThemeProvider>`.
5. **Hardcoded / Dead UI:** `Dashboard.tsx` hardcodes ROI tier bars to `30/50/20`; `ContributionROIView.tsx` hardcodes `80` and `60` progress bars and leaves `Assign`/`Escalate`/`Release` buttons unwired; `InterventionWorkbench.tsx` comments out its API call.
6. **Inverted Intervention Sorting (`backend/app/main.py:100`):** `key=lambda x: (x["risk_level"] == "RED", -x["roi"])` puts `AMBER` high-ROI employees first and `RED` lowest-ROI employees last.
7. **Seed Arithmetic Error (`backend/app/seed.py:69`):** Raj Kumar's costs sum to RM325K instead of the proposal's RM320K.
8. **Missing Core Components:** Component 3 (Cost Visibility Engine), Component 4 (Attribution Workbench), CRUD, CSV/Excel import, JWT auth, RBAC, and tests are completely absent despite unused packages in `requirements.txt`.
9. **Broken DevOps & 50,415-File Git Bloat:** `docker-compose.yaml` points to `Dockerfile` while files are `.dockerfile`; Nginx lacks `/api` proxy; ports conflict (`8080` vs `8000`); missing `tsconfig.json`; `node_modules/` (40,442 files), Windows `.venv/` (9,973 files), binary `crc.db`, and a 103 MB `crc-prototype.zip` were committed directly to Git.

---

## 3. MVP Architecture Delivered in This Repository

The rebuilt MVP at the repository root resolves every issue above:
- **Backend (`/backend`):** FastAPI (lifespan, strict Pydantic v2, SQLAlchemy 2.0, JWT RBAC, SQLite dev / PostgreSQL prod, overflow-safe `NUMERIC(14,2)`/`NUMERIC(8,2)`, zero N+1 queries, full `pytest` suite).
- **Frontend (`/frontend`):** React 18 + TypeScript strict mode + Vite + Recharts + Lucide icons + bespoke high-legibility executive financial CSS design system with route-level code splitting.
- **Full Functional Parity & Extensions:** All 5 Proposal Components, all 5 Interfaces, Dual-Basis ROI (NGP & Cash-Adjusted), 4-Quarter Trends (`2026-Q1`–`2026-Q4`), 100%-enforced Deal Attribution Workbench, 3-Tier Cost Visibility & Overhead Allocation Engine, Persistent Intervention Workflow & Governance Audit Trail, CSV/Excel Bulk Import & Export, Interactive Business Value Simulator, and Phase 2 AI Capture with Mandatory Human Validation.
