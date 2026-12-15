"""Build docs/PaySplit_Test_Cases.xlsx from the catalogue, pytest's collection and JUnit results.

Usage:  python scripts/build_test_cases.py reports/runA.xml reports/runB.xml ...
Later files win when the same test appears in several runs.
"""
from __future__ import annotations

import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path

from openpyxl import Workbook
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from test_case_data import CASES, MANUAL  # noqa: E402

OUT = ROOT / "docs" / "PaySplit_Test_Cases.xlsx"
AREA_CODES = {"Money split": "MON", "Duplicates & scheduling": "DUP", "Rule validation": "RUL", "Access control": "ACC",
              "Auth & sessions": "AUT", "KYC gating": "KYC", "Admin": "ADM", "Statements & history": "STM",
              "Notifications": "NOT", "API contract": "API", "Web UI": "WEB", "Admin UI": "AUI", "Android": "AND",
              "Exploratory": "EXP"}
RESULTS = ["Pass", "Expected fail (bug)", "Fail", "Skipped", "Not run"]

F = "Arial"
HEAD = PatternFill("solid", fgColor="1F3864")
INPUT = PatternFill("solid", fgColor="FFFF00")
BAND = PatternFill("solid", fgColor="F2F2F2")
RESULT_FILL = {"Pass": "C6EFCE", "Expected fail (bug)": "FFEB9C", "Fail": "FFC7CE", "Skipped": "D9D9D9", "Not run": "FFFFFF"}
thin = Side(style="thin", color="BFBFBF")
BOX = Border(left=thin, right=thin, top=thin, bottom=thin)


def collected_variants() -> Counter:
    out = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:xdist"],
                         cwd=ROOT, capture_output=True, text=True).stdout
    return Counter(re.sub(r"\[.*\]$", "", line).replace("tests/api/", "")
                   for line in out.splitlines() if "::" in line)


def junit_results(files: list[str]) -> dict[str, str]:
    """function key -> aggregated result over its variants (worst wins: Fail > Expected fail > Skipped > Pass)."""
    per_file: list[dict[str, tuple[str, str]]] = []
    for f in files:
        per_item: dict[str, tuple[str, str]] = {}
        per_file.append(per_item)
        for tc in ET.parse(f).getroot().iter("testcase"):
            cls, name = tc.get("classname", ""), tc.get("name", "")
            key = f"{cls.split('.')[-1]}.py::{re.sub(r'\[.*\]$', '', name)}"
            item = f"{cls}::{name}"
            tags = {child.tag for child in tc}
            skipped = tc.find("skipped")
            if "failure" in tags or "error" in tags:
                res = "Fail"
            elif skipped is not None and "xfail" in (skipped.get("type", "") + skipped.get("message", "")).lower():
                res = "Expected fail (bug)"
            elif skipped is not None:
                res = "Skipped"
            else:
                res = "Pass"
            per_item[item] = (key, res)
    rank = {"Fail": 3, "Expected fail (bug)": 2, "Skipped": 1, "Pass": 0}
    agg: dict[str, str] = {}
    for per_item in per_file:  # a later run replaces a function's earlier results entirely
        latest: dict[str, str] = {}
        for key, res in per_item.values():
            if key not in latest or rank[res] > rank[latest[key]]:
                latest[key] = res
        agg.update(latest)
    return agg


def style_header(ws, row: int, ncols: int) -> None:
    for c in range(1, ncols + 1):
        cell = ws.cell(row=row, column=c)
        cell.font = Font(name=F, bold=True, color="FFFFFF", size=10)
        cell.fill = HEAD
        cell.alignment = Alignment(wrap_text=True, vertical="center")
        cell.border = BOX


def build(result_files: list[str]) -> None:
    variants = collected_variants()
    results = junit_results(result_files)
    wb = Workbook()

    # ---------------- Test Cases ----------------
    ws = wb.active
    ws.title = "Test Cases"
    cols = [("ID", 11), ("Area", 18), ("Title", 44), ("Priority", 8), ("Type", 11), ("Requirement", 16), ("Risk", 7),
            ("Preconditions", 30), ("Steps", 46), ("Expected result", 46), ("Variants", 8), ("Automated test", 48),
            ("Last result", 16), ("Bug", 14)]
    for i, (name, width) in enumerate(cols, 1):
        ws.cell(row=1, column=i, value=name)
        ws.column_dimensions[get_column_letter(i)].width = width
    style_header(ws, 1, len(cols))
    counters: Counter = Counter()
    rows = []
    missing = [c[0] for c in CASES if c[0] not in variants]
    assert not missing, f"Catalogue names tests that pytest does not collect: {missing}"
    uncatalogued = set(variants) - {c[0] for c in CASES}
    assert not uncatalogued, f"Tests missing from the catalogue: {sorted(uncatalogued)}"
    for test, area, title, prio, req, risk, pre, steps, exp, bug in CASES:
        counters[area] += 1
        rows.append([f"TC-{AREA_CODES[area]}-{counters[area]:02d}", area, title, prio, "Automated", req, risk, pre, steps,
                     exp, variants[test], f"tests/api/{test}", results.get(test, "Not run"), bug])
    for area, title, prio, req, risk, pre, steps, exp in MANUAL:
        counters[area] += 1
        rows.append([f"TC-{AREA_CODES[area]}-{counters[area]:02d}", area, title, prio, "Manual", req, risk, pre, steps,
                     exp, 1, "", "Not run", "PS-BUG-001" if "Run Now" in title else ""])
    for r, row in enumerate(rows, 2):
        for c, value in enumerate(row, 1):
            cell = ws.cell(row=r, column=c, value=value)
            cell.font = Font(name=F, size=9)
            cell.alignment = Alignment(wrap_text=True, vertical="top")
            cell.border = BOX
        res_cell = ws.cell(row=r, column=13)
        res_cell.fill = PatternFill("solid", fgColor=RESULT_FILL[res_cell.value])
        if row[4] == "Manual":
            res_cell.fill = INPUT
    last = len(rows) + 1
    dv = DataValidation(type="list", formula1='"' + ",".join(RESULTS) + '"', allow_blank=False)
    ws.add_data_validation(dv)
    dv.add(f"M2:M{last}")
    ws.freeze_panes = "D2"
    ws.auto_filter.ref = f"A1:{get_column_letter(len(cols))}{last}"
    ws.cell(row=1, column=13).comment = Comment(
        "Automated rows: filled from the JUnit XML of the latest runs. Manual rows (yellow): set by hand.", "QA")

    # ---------------- Summary (formulas over Test Cases) ----------------
    sm = wb.create_sheet("Summary", 0)
    sm["A1"] = "PaySplit — test case summary"
    sm["A1"].font = Font(name=F, bold=True, size=14)
    sm["A2"] = ("Counts are formulas over the Test Cases sheet. Results come from: "
                + ", ".join(Path(f).name for f in result_files) + ".")
    sm["A2"].font = Font(name=F, italic=True, size=9, color="595959")
    head = ["Area", "Cases", "Automated items", "P1 cases", "Pass", "Expected fail (bug)", "Fail", "Skipped", "Not run"]
    for i, h in enumerate(head, 1):
        sm.cell(row=4, column=i, value=h)
    style_header(sm, 4, len(head))
    rng = lambda col: f"'Test Cases'!${col}$2:${col}${last}"  # noqa: E731
    areas = list(dict.fromkeys(r[1] for r in rows))
    for i, area in enumerate(areas, 5):
        sm.cell(row=i, column=1, value=area)
        sm.cell(row=i, column=2, value=f"=COUNTIF({rng('B')},$A{i})")
        sm.cell(row=i, column=3, value=f'=SUMIFS({rng("K")},{rng("B")},$A{i},{rng("E")},"Automated")')
        sm.cell(row=i, column=4, value=f'=COUNTIFS({rng("B")},$A{i},{rng("D")},"P1")')
        for c, res in enumerate(RESULTS, 5):
            sm.cell(row=i, column=c, value=f'=COUNTIFS({rng("B")},$A{i},{rng("M")},"{res}")')
    total = 5 + len(areas)
    sm.cell(row=total, column=1, value="Total")
    for c in range(2, len(head) + 1):
        L = get_column_letter(c)
        sm.cell(row=total, column=c, value=f"=SUM({L}5:{L}{total - 1})")
    for r in range(5, total + 1):
        for c in range(1, len(head) + 1):
            cell = sm.cell(row=r, column=c)
            cell.font = Font(name=F, size=10, bold=(r == total))
            cell.border = BOX
            if r % 2 == 0 and r != total:
                cell.fill = BAND
    k = total + 2
    sm.cell(row=k, column=1, value="Executed cases passing (excl. expected fails)").font = Font(name=F, bold=True, size=10)
    sm.cell(row=k, column=2, value=f"=IFERROR(E{total}/(E{total}+G{total}),0)").number_format = "0.0%"
    sm.cell(row=k + 1, column=1, value="P1 cases with an open bug").font = Font(name=F, bold=True, size=10)
    sm.cell(row=k + 1, column=2, value=f'=COUNTIFS({rng("D")},"P1",{rng("N")},"PS-BUG*")')
    sm.cell(row=k + 2, column=1, value="Cases not yet run").font = Font(name=F, bold=True, size=10)
    sm.cell(row=k + 2, column=2, value=f"=I{total}")
    for r in range(k, k + 3):
        sm.cell(row=r, column=2).font = Font(name=F, size=10)
    for i, w in enumerate([40, 9, 15, 10, 9, 18, 9, 10, 10], 1):
        sm.column_dimensions[get_column_letter(i)].width = w

    # ---------------- Defects ----------------
    df = wb.create_sheet("Defects")
    dh = ["Bug", "Title", "Severity", "Priority", "Requirement", "Automated test", "Status"]
    for i, h in enumerate(dh, 1):
        df.cell(row=1, column=i, value=h)
    style_header(df, 1, len(dh))
    for r, md in enumerate(sorted((ROOT / "docs" / "bugs").glob("PS-BUG-*.md")), 2):
        text = md.read_text(encoding="utf-8")
        title = text.splitlines()[0].split("—", 1)[1].strip()
        field = lambda n: (re.search(rf"\| {n} \| (.+?) \|\n", text) or [None, ""])[1]  # noqa: E731
        vals = [md.stem, title, field("Severity"), field("Priority"), field("Requirement"),
                field("Automated test").strip("`"), "Open"]
        for c, v in enumerate(vals, 1):
            cell = df.cell(row=r, column=c, value=v)
            cell.font = Font(name=F, size=9)
            cell.alignment = Alignment(wrap_text=True, vertical="top")
            cell.border = BOX
    for i, w in enumerate([12, 48, 30, 9, 40, 50, 9], 1):
        df.column_dimensions[get_column_letter(i)].width = w
    df.freeze_panes = "B2"

    # ---------------- How to use ----------------
    hu = wb.create_sheet("How to use")
    lines = [
        ("How to use this workbook", True),
        ("Test Cases: one row per automated test function (its parametrized variants are counted in 'Variants') "
         "and one row per manual charter.", False),
        ("Yellow cells are the only ones to edit by hand: 'Last result' on manual rows. Pick a value from the list.", False),
        ("Automated results are regenerated: python scripts/build_test_cases.py reports/<run>.xml ...", False),
        ("Example: TC-MON-01 | Money split | Full salary is split exactly | P1 | Automated | FR-15, FR-18, FR-27 | R2 | "
         "... | Last result: Pass", False),
        ("Priority: P1 = money or security risk, must pass for Go; P2 = important behaviour; P3 = minor.", False),
        ("Requirement: PRD v1.2 FR numbers; 'Scope' = Talent Nation project scope v0.1. Risk: R-numbers from the test strategy.", False),
        ("Expected fail (bug): the test proves a logged defect (strict xfail); it turns red if the behaviour changes.", False),
    ]
    for r, (t, bold) in enumerate(lines, 1):
        c = hu.cell(row=r, column=1, value=t)
        c.font = Font(name=F, bold=bold, size=12 if bold else 10)
        c.alignment = Alignment(wrap_text=True)
    hu.column_dimensions["A"].width = 120
    hu["A3"].fill = INPUT

    OUT.parent.mkdir(exist_ok=True)
    wb.save(OUT)
    print(f"Wrote {OUT} — {len(rows)} cases ({len(CASES)} automated functions, {sum(variants.values())} items; "
          f"{len(MANUAL)} manual)")


if __name__ == "__main__":
    build(sys.argv[1:])
