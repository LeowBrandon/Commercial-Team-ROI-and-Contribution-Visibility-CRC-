# Commercial Team ROI & Contribution Visibility (CRC) Prototype

A lightweight decision‑support system that provides a unified view of employee commercial contributions, calculates ROI after all costs, identifies underperforming employees, and recommends actionable interventions.

---

## Overview

This prototype implements the **Commercial Team ROI and Contribution Visibility (CRC)** system as described in the proposal. It helps management answer:

- Which employees are delivering the highest net contribution after all costs?
- Which employees are underperforming and need intervention?
- How does performance compare across departments and over time?
- Are compensation and other costs generating adequate returns?

The system integrates data from Finance, HR, and Commercial Operations into a single shared view, enabling data‑driven decisions about performance, cost optimisation, and resource allocation.

---

## Key Features

- **Unified Employee Contribution Record** – each employee is tracked with revenue, NGP, EBITDA, collections, and all cost components (salary, commission, incentives, benefits, training, hospitality, overhead).
- **Contribution ROI Scoring** – transparent calculation: `(Revenue – Total Cost) / Total Cost × 100%`.
- **Risk Identification Engine** – flags employees as RED / AMBER / GREEN with specific risk factors (low ROI, low NGP, high costs, poor collections).
- **Intervention Workbench** – recommends tailored actions for each at‑risk employee (performance review, cost review, training, reassignment).
- **Five User Interfaces** – Today’s Commercial Health (dashboard), Employee Register, Contribution ROI View, Intervention Workbench, and Exception Center.
- **AI‑ready Architecture** – prepared for Phase 2 extensions (expense extraction, pattern detection, unstructured data ingestion).

---

## Technology Stack

| Layer          | Technology                       |
|----------------|----------------------------------|
| Frontend       | React + TypeScript + Material UI |
| Backend        | Python FastAPI                   |
| Database       | SQLite (dev) / PostgreSQL (prod) |
| Authentication | JWT (optional)                   |
| Deployment     | Docker Compose                   |

---

## Getting Started

### Prerequisites

- Docker & Docker Compose (recommended) OR
- Python 3.11+ and Node.js 18+ (for local development)

---

### Option 1: Run with Docker (Recommended)

1. Clone the repository (or copy the project folder):
   ```bash
   git clone <repository-url>
   cd crc-prototype