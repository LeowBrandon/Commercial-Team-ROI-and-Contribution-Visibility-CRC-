# Commercial Team ROI & Contribution Visibility (CRC) — MVP

A high-performance, zero-bloat decision-support platform that unifies **Finance**, **Human Resources**, and **Commercial Operations** around transparent **Contribution ROI scoring**, **zero-double-counting deal attribution**, **3-tier cost visibility**, **traceable governance interventions**, and **human-in-the-loop AI data capture**.

> **Full Proposal & Prototype Audit:** See [`docs/PROPOSAL_AND_PROTOTYPE_EVALUATION.md`](docs/PROPOSAL_AND_PROTOTYPE_EVALUATION.md) for the complete line-by-line analysis of [`pdf-1788600200030.pdf`](pdf-1788600200030.pdf) and the legacy prototype.

---

## What Changed From the Legacy Prototype to This MVP

| Area | Legacy Prototype | Production-Grade CRC MVP |
| :--- | :--- | :--- |
| **Core ROI Formula** | Subtracted cost from *gross revenue* (`614%–1,400%` false ROI, `0 RED` flags) | Reconciled **NGP Basis** (`(Revenue × NGP% − Total Cost) ÷ Total Cost`) matching all proposal worked tables to the ringgit, plus live **Cash-Adjusted NGP Basis** toggle (`NGP × Collection% − Cost`) |
| **API Completeness** | Stubbed `pass` detail/intervene endpoints; `/api/employees` crashed frontend with `TypeError` | 9 modular FastAPI routers, full CRUD, server-side filter/sort/search, overflow-safe `NUMERIC(14,2)`/`NUMERIC(10,2)` schema |
| **5 Core Components** | Missing Components 3 & 4, no CRUD, no CSV/XLSX import, no time series | Complete **Component 1–5** parity: 4-quarter history (`2026-Q1..Q4`), **Attribution Workbench** (100% enforced), **3-Tier Cost Engine**, **Shared View**, **What-If Value Simulator** |
| **UI & Performance** | Zero navigation bar, hardcoded `30/50/20` & `80/60` bars, heavy MUI bundle, dead buttons | Persistent executive shell, handcrafted interactive SVG analytics (<60KB total, <40ms FCP), wired modals, live RBAC stakeholder role switcher |
| **Phase 2 AI & Governance** | Unimplemented; unused JWT/passlib deps; inverted intervention sorting | Unstructured Email/Chat/Expense extractor + duplicate detector + mandatory **Human-in-the-Loop validation queue**; RED-first lowest-ROI-first sorting; signed HS256 JWT RBAC + Audit Trail |
| **DevOps & Repo Hygiene** | Broken `.dockerfile` names, missing Nginx proxy, 50,415 tracked `.venv`/`node_modules` files + 103MB zip | Working `docker-compose.yml` with PostgreSQL healthchecks & Nginx `/api` proxy, clean `.gitignore`, full automated test suite |

---

## Core Modules & Interfaces

1. **Today's Commercial Health (`#/`)** — Primary quarterly Commercial Team ROI KPI, dual-basis toggle (**NGP** vs **Cash-Adjusted**), live 4-tier ROI breakdown (`Excellent`, `Good`, `Monitor`, `At Risk`), Q1–Q4 trend combo chart, Department comparison, Compensation Structure effectiveness, Product Line profitability, and an **Interactive Business Value Uplift Simulator** (Proposal Sections 10–11).
2. **Employee Contribution Register (`#/employees`)** — Unified record across Finance, HR, and Commercial Ops with server-side search, department/risk/comp filters, sortable columns, Add Employee modal, **CSV & Excel (`.xlsx`) bulk import** (with downloadable template), and **CSV export**.
3. **Contribution ROI 360° Analytics (`#/employees/:id`)** — Precision SVG ROI gauge, audit-ready step-by-step formula bar, transparent **4-Axis 0–100 Score Breakdown** (Revenue Quality, NGP Margin, Cost Efficiency, Collection Discipline), 7-category cost waterfall (Base, Commission, Incentives, EPF/SOCSO/EIS Benefits, Training, Hospitality, Overhead), quarterly trajectory, attributed deals, and wired governance action triggers.
4. **Attribution Workbench (`#/attributions`)** — Standardized shared deal splits (`100%`, `70/30`, `40/30/30`, hours-weighted, multi-team delivery) with hard server & UI **100.00% zero-double-counting enforcement** and one-click sync to employee records.
5. **Cost Visibility Engine (`#/costs`)** — 3-tier cost waterfall (**Individual → Department → Company**), department admin & inter-departmental service pools, central overhead & strategic investments, and one-click **Proportional Overhead Allocation** (Headcount or Revenue Share).
6. **Intervention Workbench (`#/interventions`)** — Priority queue sorted **RED critical → lowest ROI first**, traceable 60/90-day PIP / Cost Review / Escalate / Reassign / Release workflow with RBAC safeguards (Section 8: Release/Reassign gated to Dept Head / HR), active ticket tracking, and immutable **Governance Audit Log**.
7. **Exception Center (`#/exceptions`)** — Management-by-exception triage grouped into Critical, Warnings, and On Track with instant drill-down.
8. **AI Capture & Pattern Detection (`#/ai-capture`)** — Extracts structured JSON from pasted emails, chats, or receipts with duplicate detection, stages every record in a **Pending Human Validation Queue** (Design Principle #7), and runs statistical High-ROI vs Low-ROI cohort pattern analysis.

---

## Quick Start

### Option 1: Single-Command Local Launch (Fastest — Zero Docker Required)

The FastAPI backend automatically initializes SQLite (WAL mode), seeds the 4-quarter pilot dataset, and serves both the REST API (`/api/*`, OpenAPI `/docs`) and the SPA frontend on port `8000`:

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python3 run.py
```

Open **`http://localhost:8000`** (interactive API docs at **`http://localhost:8000/docs`**).

### Option 2: Separate Frontend Dev Server + Backend

```bash
# Terminal 1 — Backend API (port 8000)
cd backend && python3 run.py

# Terminal 2 — Frontend Dev Server (port 5173, proxies /api -> 8000)
cd frontend && npm run dev
```

### Option 3: Production Docker Compose (PostgreSQL 16 + FastAPI + Nginx)

```bash
docker compose up -d --build
```

- Web App (Nginx + `/api` proxy): **`http://localhost:3000`**
- FastAPI Docs: **`http://localhost:8000/docs`**

---

## Demo Governance Accounts (One-Click Switcher in Top Bar)

All accounts use password `crc-pilot-2026` (or switch instantly via the top-right Governance Role selector):

| Role | Name | Email | Governance Scope |
| :--- | :--- | :--- | :--- |
| `COMMERCIAL_OPS` | Farah Nadia | `ops@crc-pilot.my` | Owns records, initiates PIPs/follow-ups, validates AI extractions |
| `DEPT_HEAD` | Datuk Irfan Hakim | `head.sales@crc-pilot.my` | Approves PIPs, reassignments, and release decisions |
| `FINANCE` | Chong Kah Wai | `finance@crc-pilot.my` | Manages NGP, collections, cost pools & overhead allocations |
| `HR` | Priya Subramaniam | `hr@crc-pilot.my` | Manages compensation/benefits & advises on PIP/exit compliance |
| `ADMIN` | Leow Jin Tao | `admin@crc-pilot.my` | Full cross-functional visibility & system administration |

---

## Automated Verification

```bash
# Backend unit + end-to-end ASGI integration tests (zero external test runner required)
cd backend && PYTHONPATH=. python3 -m unittest discover -s tests -v

# Frontend ES module syntax verification
cd frontend && npm run check
```
