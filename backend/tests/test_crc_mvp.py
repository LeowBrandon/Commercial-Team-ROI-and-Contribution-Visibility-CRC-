"""Comprehensive zero-dependency unit & ASGI integration test suite for the CRC MVP Backend."""
from __future__ import annotations

import asyncio
from dataclasses import dataclass
import json
import os
import tempfile
import unittest
from urllib.parse import urlsplit
import uuid

from app.database import configure_database, db_session, init_db
from app.main import app
from app.seed import seed_demo_data
from app.services.scoring import compute_employee_scoring, get_roi_tier


@dataclass
class SimpleResponse:
    status_code: int
    headers: dict[str, str]
    content: bytes

    def json(self):
        return json.loads(self.content.decode("utf-8"))


class ASGITestClient:
    """Minimal zero-dependency ASGI 3.0 HTTP test client (works without httpx)."""

    def __init__(self, asgi_app):
        self.app = asgi_app

    def request(
        self,
        method: str,
        url: str,
        *,
        headers: dict[str, str] | None = None,
        json_body=None,
        files: dict[str, tuple[str, bytes, str]] | None = None,
    ) -> SimpleResponse:
        parsed = urlsplit(url)
        req_headers = {k.lower(): v for k, v in (headers or {}).items()}
        body = b""

        if json_body is not None:
            body = json.dumps(json_body).encode("utf-8")
            req_headers["content-type"] = "application/json"
        elif files:
            boundary = f"----CRCBoundary{uuid.uuid4().hex}"
            parts: list[bytes] = []
            for field_name, (filename, file_bytes, content_type) in files.items():
                parts.append(f"--{boundary}\r\n".encode("utf-8"))
                parts.append(
                    f'Content-Disposition: form-data; name="{field_name}"; filename="{filename}"\r\n'.encode("utf-8")
                )
                parts.append(f"Content-Type: {content_type}\r\n\r\n".encode("utf-8"))
                parts.append(file_bytes)
                parts.append(b"\r\n")
            parts.append(f"--{boundary}--\r\n".encode("utf-8"))
            body = b"".join(parts)
            req_headers["content-type"] = f"multipart/form-data; boundary={boundary}"

        req_headers["content-length"] = str(len(body))
        raw_headers = [(k.encode("latin-1"), v.encode("latin-1")) for k, v in req_headers.items()]

        scope = {
            "type": "http",
            "asgi": {"version": "3.0"},
            "http_version": "1.1",
            "method": method.upper(),
            "scheme": "http",
            "path": parsed.path,
            "raw_path": parsed.path.encode("ascii"),
            "query_string": parsed.query.encode("ascii"),
            "headers": raw_headers,
            "client": ("127.0.0.1", 50000),
            "server": ("testserver", 80),
        }

        sent = False
        status_code = 500
        resp_headers: dict[str, str] = {}
        chunks: list[bytes] = []

        async def receive():
            nonlocal sent
            if not sent:
                sent = True
                return {"type": "http.request", "body": body, "more_body": False}
            return {"type": "http.disconnect"}

        async def send(message):
            nonlocal status_code
            if message["type"] == "http.response.start":
                status_code = message["status"]
                for k, v in message.get("headers", []):
                    resp_headers[k.decode("latin-1").lower()] = v.decode("latin-1")
            elif message["type"] == "http.response.body":
                chunks.append(message.get("body", b""))

        asyncio.run(self.app(scope, receive, send))
        return SimpleResponse(status_code=status_code, headers=resp_headers, content=b"".join(chunks))

    def get(self, url: str, headers=None):
        return self.request("GET", url, headers=headers)

    def post(self, url: str, headers=None, json=None, files=None):
        return self.request("POST", url, headers=headers, json_body=json, files=files)

    def put(self, url: str, headers=None, json=None):
        return self.request("PUT", url, headers=headers, json_body=json)

    def patch(self, url: str, headers=None, json=None):
        return self.request("PATCH", url, headers=headers, json_body=json)

    def delete(self, url: str, headers=None):
        return self.request("DELETE", url, headers=headers)


class TestScoringEngine(unittest.TestCase):
    """Verify CFO-defensible NGP and Cash-Adjusted ROI math against exact Proposal tables."""

    def test_canonical_six_proposal_personas_match_exact_figures(self):
        cases = [
            ("Ahmad", 5_000_000, 28.0, 91.0, (120000, 100000, 50000, 40000, 5000, 10000, 25000), 1_050_000.0, 300.0, "GREEN"),
            ("Siti", 4_200_000, 22.0, 90.0, (100000, 80000, 40000, 30000, 4000, 8000, 18000), 644_000.0, 230.0, "GREEN"),
            ("Raj", 3_800_000, 15.0, 85.0, (110000, 90000, 50000, 35000, 6000, 15000, 14000), 250_000.0, 78.1, "AMBER"),
            ("Tan", 3_000_000, 18.0, 80.0, (100000, 80000, 60000, 40000, 8000, 20000, 32000), 200_000.0, 58.8, "AMBER"),
            ("Lim", 2_500_000, 12.0, 70.0, (90000, 70000, 50000, 40000, 5000, 15000, 30000), 0.0, 0.0, "RED"),
            ("Mohd", 2_000_000, 10.0, 60.0, (80000, 60000, 40000, 35000, 5000, 10000, 50000), -80_000.0, -28.6, "RED"),
        ]
        for name, rev, ngp, coll, costs, exp_net, exp_roi, exp_risk in cases:
            with self.subTest(employee=name):
                res = compute_employee_scoring(
                    revenue_attributed=rev,
                    ngp_percentage=ngp,
                    collection_percentage=coll,
                    base_salary=costs[0],
                    commission=costs[1],
                    incentives=costs[2],
                    benefits=costs[3],
                    training_cost=costs[4],
                    entertainment_cost=costs[5],
                    allocated_overhead=costs[6],
                )
                self.assertEqual(res.net_contribution, exp_net)
                self.assertEqual(res.contribution_roi, exp_roi)
                self.assertEqual(res.risk_level, exp_risk)
                self.assertTrue(0.0 <= res.score_revenue_quality <= 100.0)
                self.assertTrue(0.0 <= res.score_ngp_margin <= 100.0)
                self.assertTrue(0.0 <= res.score_cost_efficiency <= 100.0)
                self.assertTrue(0.0 <= res.score_collections <= 100.0)

    def test_cash_adjusted_roi_penalizes_poor_collections(self):
        res = compute_employee_scoring(
            revenue_attributed=2_500_000,
            ngp_percentage=12.0,
            collection_percentage=70.0,
            base_salary=90000,
            commission=70000,
            incentives=50000,
            benefits=40000,
            training_cost=5000,
            entertainment_cost=15000,
            allocated_overhead=30000,
        )
        self.assertEqual(res.cash_adjusted_net_contribution, -90_000.0)
        self.assertEqual(res.cash_adjusted_roi, -30.0)
        self.assertEqual(res.cash_risk_level, "RED")

    def test_roi_tiers(self):
        self.assertEqual(get_roi_tier(300.0), "EXCELLENT")
        self.assertEqual(get_roi_tier(150.0), "GOOD")
        self.assertEqual(get_roi_tier(78.1), "MONITOR")
        self.assertEqual(get_roi_tier(0.0), "AT_RISK")
        self.assertEqual(get_roi_tier(-28.6), "AT_RISK")


class TestCRCEndToEndAPI(unittest.TestCase):
    """End-to-end ASGI integration tests across all 9 routers using an isolated SQLite DB."""

    def setUp(self):
        self.tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        self.tmp.close()
        self.db_url = f"sqlite:///{self.tmp.name}"
        configure_database(self.db_url)
        init_db(self.db_url)
        with db_session(self.db_url) as db:
            seed_demo_data(db)
        self.client = ASGITestClient(app)

    def tearDown(self):
        for suffix in ("", "-wal", "-shm"):
            p = self.tmp.name + suffix
            if os.path.exists(p):
                os.unlink(p)

    def _auth_header(self, role: str) -> dict[str, str]:
        resp = self.client.post("/api/auth/demo-switch", json={"role": role})
        self.assertEqual(resp.status_code, 200)
        token = resp.json()["access_token"]
        return {"Authorization": f"Bearer {token}"}

    def test_health_and_auth_flow(self):
        r = self.client.get("/api/health")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["status"], "ok")

        login = self.client.post("/api/auth/login", json={"email": "finance@crc-pilot.my", "password": "crc-pilot-2026"})
        self.assertEqual(login.status_code, 200)
        data = login.json()
        self.assertEqual(data["user"]["role"], "FINANCE")
        me = self.client.get("/api/auth/me", headers={"Authorization": f"Bearer {data['access_token']}"})
        self.assertEqual(me.status_code, 200)
        self.assertEqual(me.json()["email"], "finance@crc-pilot.my")

    def test_dashboard_and_value_simulator(self):
        r = self.client.get("/api/dashboard?period=2026-Q4&basis=ngp")
        self.assertEqual(r.status_code, 200)
        d = r.json()
        self.assertEqual(d["total_active"], 12)
        self.assertEqual(sum(t["count"] for t in d["roi_tiers"]), d["total_active"])
        self.assertGreater(d["risk_distribution"]["RED"], 0)
        self.assertGreater(d["risk_distribution"]["AMBER"], 0)
        self.assertEqual(len(d["quarterly_trends"]), 4)
        self.assertGreaterEqual(len(d["departments"]), 5)

        r_cash = self.client.get("/api/dashboard?period=2026-Q4&basis=cash_adjusted")
        self.assertEqual(r_cash.status_code, 200)
        self.assertLess(r_cash.json()["overall_roi"], d["overall_roi"])

        sim = self.client.post("/api/dashboard/simulate", json={"period": "2026-Q4"})
        self.assertEqual(sim.status_code, 200)
        self.assertGreater(sim.json()["conservative_expected_value"], 0)

    def test_employee_crud_filtering_and_360_detail(self):
        r = self.client.get("/api/employees?period=2026-Q4&department=Consulting&risk=RED")
        self.assertEqual(r.status_code, 200)
        items = r.json()["items"]
        self.assertEqual(len(items), 2)
        self.assertEqual({e["name"] for e in items}, {"Lim Mei Ling", "Mohd Hafiz"})

        detail = self.client.get("/api/employees/emp-ahmad?period=2026-Q4")
        self.assertEqual(detail.status_code, 200)
        ahmad = detail.json()
        self.assertEqual(ahmad["contribution_roi"], 300.0)
        self.assertEqual(ahmad["net_contribution"], 1_050_000.0)
        self.assertEqual(len(ahmad["score_breakdown"]), 4)
        self.assertEqual(len(ahmad["cost_breakdown"]), 7)
        self.assertEqual(len(ahmad["quarterly_history"]), 4)

        headers = self._auth_header("COMMERCIAL_OPS")
        created = self.client.post(
            "/api/employees",
            headers=headers,
            json={
                "name": "Zainab Malik",
                "department": "Enterprise Sales",
                "role": "Account Manager",
                "compensation_type": "Commission",
                "period": "2026-Q4",
                "revenue_attributed": 4_000_000,
                "ngp_percentage": 25.0,
                "collection_percentage": 92.0,
                "base_salary": 100000,
                "commission": 75000,
                "incentives": 25000,
                "benefits": 30000,
                "training_cost": 5000,
                "entertainment_cost": 5000,
                "allocated_overhead": 10000,
            },
        )
        self.assertEqual(created.status_code, 201)
        new_emp = created.json()
        self.assertEqual(new_emp["contribution_roi"], 300.0)
        self.assertEqual(new_emp["risk_level"], "GREEN")

        patched = self.client.patch(
            f"/api/employees/{new_emp['employee_id']}",
            headers=headers,
            json={"period": "2026-Q4", "ngp_percentage": 5.0},
        )
        self.assertEqual(patched.status_code, 200)
        self.assertEqual(patched.json()["risk_level"], "RED")

        deleted = self.client.delete(f"/api/employees/{new_emp['employee_id']}", headers=headers)
        self.assertEqual(deleted.status_code, 200)

    def test_attribution_workbench_prevents_double_counting(self):
        headers = self._auth_header("COMMERCIAL_OPS")
        bad = self.client.post(
            "/api/attributions/deals",
            headers=headers,
            json={
                "deal_name": "Invalid Double Counted Deal",
                "client_name": "Acme MY",
                "period": "2026-Q4",
                "deal_value": 1_000_000,
                "ngp_percentage": 25.0,
                "splits": [
                    {"employee_id": "emp-ahmad", "function_role": "Sales", "allocation_pct": 70.0},
                    {"employee_id": "emp-syafiq", "function_role": "Sales Support", "allocation_pct": 60.0},
                ],
            },
        )
        self.assertEqual(bad.status_code, 422)

        ok = self.client.post(
            "/api/attributions/deals",
            headers=headers,
            json={
                "deal_name": "Bursa Cloud Data Lake",
                "client_name": "Bursa Malaysia",
                "client_segment": "Enterprise",
                "product_line": "AI & Data Analytics",
                "period": "2026-Q4",
                "deal_value": 2_000_000,
                "ngp_percentage": 30.0,
                "scenario_type": "SALES_SUPPORT",
                "splits": [
                    {"employee_id": "emp-ahmad", "function_role": "Sales", "allocation_pct": 70.0, "hours_invested": 70},
                    {"employee_id": "emp-syafiq", "function_role": "Sales Support", "allocation_pct": 30.0, "hours_invested": 30},
                ],
            },
        )
        self.assertEqual(ok.status_code, 201)
        listed = self.client.get("/api/attributions/deals?period=2026-Q4").json()
        self.assertEqual(listed["summary"]["double_counting_variance"], 0.0)

    def test_cost_visibility_and_overhead_allocation(self):
        vis = self.client.get("/api/costs/visibility?period=2026-Q4")
        self.assertEqual(vis.status_code, 200)
        summary = vis.json()["summary"]
        self.assertGreater(summary["company_level_total"], summary["department_level_total"])
        self.assertGreater(summary["department_level_total"], summary["individual_direct_cost"])

        headers = self._auth_header("FINANCE")
        alloc = self.client.post("/api/costs/allocate", headers=headers, json={"period": "2026-Q4", "method": "HEADCOUNT"})
        self.assertEqual(alloc.status_code, 200)
        self.assertEqual(alloc.json()["employees_updated"], 12)

    def test_interventions_sorting_and_governance_rbac(self):
        resp = self.client.get("/api/interventions?period=2026-Q4")
        self.assertEqual(resp.status_code, 200)
        queue = resp.json()["at_risk_queue"]
        self.assertGreaterEqual(len(queue), 4)
        self.assertEqual(queue[0]["risk_level"], "RED")
        self.assertEqual(queue[0]["name"], "Mohd Hafiz")
        reds = [i for i, q in enumerate(queue) if q["risk_level"] == "RED"]
        ambers = [i for i, q in enumerate(queue) if q["risk_level"] == "AMBER"]
        self.assertTrue(max(reds) < min(ambers))

        ops_hdr = self._auth_header("COMMERCIAL_OPS")
        blocked = self.client.post(
            "/api/interventions",
            headers=ops_hdr,
            json={"employee_id": "emp-mohd", "period": "2026-Q4", "action_type": "RELEASE", "notes": "Attempting unilateral release"},
        )
        self.assertEqual(blocked.status_code, 403)

        created = self.client.post(
            "/api/interventions",
            headers=ops_hdr,
            json={"employee_id": "emp-mohd", "period": "2026-Q4", "action_type": "FOLLOW_UP", "due_days": 30, "notes": "Weekly margin review with Finance"},
        )
        self.assertEqual(created.status_code, 201)
        tid = created.json()["id"]

        patched = self.client.patch(
            f"/api/interventions/{tid}",
            headers=ops_hdr,
            json={"status": "COMPLETED", "outcome_notes": "Pipeline repriced to 22% NGP."},
        )
        self.assertEqual(patched.status_code, 200)
        self.assertEqual(patched.json()["status"], "COMPLETED")

    def test_exceptions_csv_import_and_ai_hitl_flow(self):
        exc = self.client.get("/api/exceptions?period=2026-Q4").json()
        self.assertEqual(exc["counts"]["total"], 12)
        self.assertGreater(exc["counts"]["critical"], 0)

        headers = self._auth_header("COMMERCIAL_OPS")
        tpl = self.client.get("/api/imports/template.csv")
        self.assertEqual(tpl.status_code, 200)
        up = self.client.post(
            "/api/imports/upload?default_period=2026-Q4",
            headers=headers,
            files={"file": ("pilot_upload.csv", tpl.content, "text/csv")},
        )
        self.assertEqual(up.status_code, 200)
        self.assertEqual(up.json()["created"], 2)
        self.assertEqual(len(up.json()["errors"]), 0)

        text = "Siti Aminah closed a new cloud deal with Telekom Malaysia worth RM800K with an NGP margin of 30%."
        e1 = self.client.post("/api/ai/extract", headers=headers, json={"source_type": "EMAIL", "raw_text": text, "period": "2026-Q4"})
        self.assertEqual(e1.status_code, 201)
        item1 = e1.json()
        self.assertEqual(item1["matched_employee_id"], "emp-siti")
        self.assertEqual(item1["extracted"]["revenue"], 800000.0)
        self.assertEqual(item1["extracted"]["ngp_percentage"], 30.0)
        self.assertFalse(item1["is_duplicate_suspected"])

        e2 = self.client.post("/api/ai/extract", headers=headers, json={"source_type": "EMAIL", "raw_text": text, "period": "2026-Q4"})
        self.assertEqual(e2.status_code, 201)
        self.assertTrue(e2.json()["is_duplicate_suspected"])

        before_roi = self.client.get("/api/employees/emp-siti?period=2026-Q4").json()["contribution_roi"]
        rev = self.client.post(f"/api/ai/queue/{item1['id']}/review", headers=headers, json={"decision": "APPROVED"})
        self.assertEqual(rev.status_code, 200)
        self.assertTrue(rev.json()["applied"])
        self.assertGreater(rev.json()["updated_roi"], before_roi)

        patterns = self.client.get("/api/ai/patterns?period=2026-Q4")
        self.assertEqual(patterns.status_code, 200)
        self.assertGreater(len(patterns.json()["insights"]), 0)


if __name__ == "__main__":
    unittest.main()
