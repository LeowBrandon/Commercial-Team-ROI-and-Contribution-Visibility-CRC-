"""
Zero-dependency CSV and native Office Open XML (.xlsx) reader & generator.
Supports bulk importing employee contribution sheets without requiring pandas/openpyxl.
"""
from __future__ import annotations

import csv
import io
import xml.etree.ElementTree as ET
import zipfile
from typing import Any

TEMPLATE_HEADERS = [
    "employee_code",
    "name",
    "email",
    "department",
    "role",
    "compensation_type",
    "period",
    "target_revenue",
    "target_ngp_pct",
    "target_collection_pct",
    "revenue_attributed",
    "ngp_percentage",
    "collection_percentage",
    "base_salary",
    "commission",
    "incentives",
    "benefits",
    "training_cost",
    "entertainment_cost",
    "allocated_overhead",
]

SAMPLE_ROWS = [
    [
        "EMP-00501",
        "Nurul Huda binti Zulkifli",
        "nurul.huda@crc-pilot.my",
        "Enterprise Sales",
        "Account Director",
        "Commission",
        "2026-Q4",
        "4500000",
        "26",
        "92",
        "4600000",
        "27.5",
        "93",
        "115000",
        "95000",
        "40000",
        "35000",
        "5000",
        "12000",
        "28000",
    ],
    [
        "EMP-00502",
        "Kelvin Chong",
        "kelvin.chong@crc-pilot.my",
        "SME Sales",
        "Account Executive",
        "Bonus",
        "2026-Q4",
        "3200000",
        "20",
        "88",
        "2700000",
        "14.0",
        "74",
        "96000",
        "68000",
        "42000",
        "32000",
        "6000",
        "18000",
        "28000",
    ],
]


def generate_csv_template() -> str:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(TEMPLATE_HEADERS)
    writer.writerows(SAMPLE_ROWS)
    return buf.getvalue()


def generate_csv_export(rows: list[dict[str, Any]]) -> str:
    buf = io.StringIO()
    cols = [
        "employee_code",
        "name",
        "department",
        "role",
        "compensation_type",
        "status",
        "period",
        "revenue_attributed",
        "ngp_percentage",
        "ngp_amount",
        "collection_percentage",
        "base_salary",
        "commission",
        "incentives",
        "benefits",
        "training_cost",
        "entertainment_cost",
        "allocated_overhead",
        "total_cost",
        "net_contribution",
        "contribution_roi",
        "cash_adjusted_net_contribution",
        "cash_adjusted_roi",
        "composite_score",
        "risk_level",
    ]
    writer = csv.DictWriter(buf, fieldnames=cols, extrasaction="ignore")
    writer.writeheader()
    for row in rows:
        writer.writerow(row)
    return buf.getvalue()


def parse_csv_bytes(content: bytes) -> list[dict[str, str]]:
    text = content.decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(text))
    rows: list[dict[str, str]] = []
    for raw in reader:
        cleaned = {str(k).strip().lower(): (str(v).strip() if v is not None else "") for k, v in raw.items() if k}
        if any(cleaned.values()):
            rows.append(cleaned)
    return rows


def _col_ref_to_index(ref: str) -> int:
    letters = "".join(ch for ch in ref if ch.isalpha()).upper()
    idx = 0
    for ch in letters:
        idx = idx * 26 + (ord(ch) - ord("A") + 1)
    return max(0, idx - 1)


def parse_xlsx_bytes(content: bytes) -> list[dict[str, str]]:
    """Minimal, reliable Office Open XML (.xlsx) parser using stdlib zipfile + ElementTree."""
    ns = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    with zipfile.ZipFile(io.BytesIO(content)) as zf:
        shared_strings: list[str] = []
        if "xl/sharedStrings.xml" in zf.namelist():
            root_ss = ET.fromstring(zf.read("xl/sharedStrings.xml"))
            for si in root_ss.findall("m:si", ns):
                parts = [t.text or "" for t in si.findall(".//m:t", ns)]
                shared_strings.append("".join(parts))

        sheet_name = next((n for n in sorted(zf.namelist()) if n.startswith("xl/worksheets/sheet")), None)
        if not sheet_name:
            return []
        root = ET.fromstring(zf.read(sheet_name))
        table: list[list[str]] = []
        for row_el in root.findall(".//m:sheetData/m:row", ns):
            row_vals: list[str] = []
            for cell in row_el.findall("m:c", ns):
                col_idx = _col_ref_to_index(cell.attrib.get("r", "A1"))
                while len(row_vals) <= col_idx:
                    row_vals.append("")
                ctype = cell.attrib.get("t")
                v_el = cell.find("m:v", ns)
                is_el = cell.find("m:is/m:t", ns)
                if ctype == "s" and v_el is not None and v_el.text is not None:
                    val = shared_strings[int(v_el.text)]
                elif ctype == "inlineStr" and is_el is not None:
                    val = is_el.text or ""
                elif v_el is not None and v_el.text is not None:
                    val = v_el.text
                else:
                    val = ""
                row_vals[col_idx] = val.strip()
            if any(row_vals):
                table.append(row_vals)

    if len(table) < 2:
        return []
    headers = [h.strip().lower() for h in table[0]]
    records: list[dict[str, str]] = []
    for r in table[1:]:
        row_dict = {headers[i]: (r[i] if i < len(r) else "") for i in range(len(headers)) if headers[i]}
        if any(row_dict.values()):
            records.append(row_dict)
    return records
