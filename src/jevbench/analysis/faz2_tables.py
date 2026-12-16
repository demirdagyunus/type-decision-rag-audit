"""Roadmap Faz 2: collect every Faz 1/2 table into one place, with the JSON field behind each number.

Writes results/faz2/paper_tables.md (the tables, each with its source file and field path)
and, with `--xlsx PATH`, a copy of the metrics workbook with one new sheet per table. The
existing sheets are left as they are; the Özet sheet gets a pointer to the new ones.

Run: uv run --with openpyxl python -m jevbench.analysis.faz2_tables [--xlsx in.xlsx out.xlsx]
"""

import json
import sys
from pathlib import Path

from jevbench.settings import get_settings

# (title, markdown file, json file, field path pattern the numbers come from)
SOURCES = [
    ("1.1 Open decision-model baseline", "faz1/open_baseline.md", "faz1/open_baseline.json",
     "block_b.<role>.<model>.{quality,ci95,vs_jev}; block_c.<set>.<pair>.{jev,open,em_open_minus_jev}"),
    ("1.2 Block B at 100 units, retries and Holm", "blockB/report.md", "blockB/comparisons.json",
     "<role>.quality.<model>.{quality,ci95,invalid_first_try,invalid_after_retry}; "
     "<role>.vs_jev[].{diff,p_value,p_holm}"),
    ("1.3 Abstain threshold on the new dev sets", "faz1/abstain_v2_dev.md", "faz1/abstain_v2_dev.json",
     "settings.<setting>.{chosen,old_point}"),
    ("1.3 New thresholds on test, AURC, coverage–risk", "faz1/abstain_v2.md", "faz1/abstain_v2.json",
     "threshold_free.<set>/<generator>/<loss>.{e_aurc_jev,e_aurc_jev_ci95,...}; rerun.<set>.rows[]"),
    ("1.4 Task-specific A5 baselines", "faz1/a5_baselines.md", "faz1/a5_baselines.json", "see the JSON"),
    ("1.5 Leakage check", "leakage/report.md", "leakage/leakage.json", "see the JSON"),
    ("Faz 2 — 2Wiki by question type", "faz2/twowiki_subtypes.md", "faz2/twowiki_subtypes.json",
     "generators.<size>.<P4|P4o>.<type>.{delta_em,delta_em_ci95,all_gold_kept}"),
    ("Faz 2 — Option-name invariance (T3)", "faz2/label_invariance.md", "faz2/label_invariance.json",
     "<role>.<model>.<variant>.{accuracy,auroc,flip_vs_noul,flip_vs_semantic}"),
    ("Faz 2 — Confidence checks (C1, C2)", "faz2/confidence_checks.md", "faz2/confidence_checks.json",
     "c2.<role>.<model>.accuracy_top_*; c1.<role>.<model>.{logged,platt,isotonic}"),
    ("Faz 2 — Tang & Zheng checklist mapping", "faz2/tang_checklist.md", None, "—"),
    ("Block C matrix, original set", "blockC/report.md", None, "runs/c_* traces (P3-open/P4-open included)"),
    ("Block C matrix, HotpotQA expansion", "blockC/report_hotpotqa.md", None, "runs/cx_hotpotqa_* traces"),
    ("Block C matrix, 2Wiki expansion", "blockC/report_2wiki.md", None, "runs/cx_2wiki_* traces"),
]


def _demote(markdown: str) -> str:
    """Push every heading down two levels so the source reports nest under this file's headings."""
    return "\n".join(("##" + line) if line.startswith("#") else line for line in markdown.splitlines())


def write_markdown() -> Path:
    settings = get_settings()
    results = settings.results_dir
    lines = ["# Paper tables (Faz 1–2)", "",
             "Every table below is copied from the report named above it; the numbers come from the JSON "
             "field listed there. Copy numbers into the paper from the JSON, not from this page.", ""]
    for title, md, js, fields in SOURCES:
        lines += [f"## {title}", "", f"Report: `results/{md}`" + (f" · JSON: `results/{js}`" if js else ""),
                  f" · Fields: `{fields}`", ""]
        path = results / md
        lines += [_demote(path.read_text()) if path.exists() else "_Not generated yet._", ""]
    out = results / "faz2" / "paper_tables.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n")
    return out


def _tables(markdown: str) -> list[tuple[str, list[list[str]]]]:
    """(heading, rows) for every pipe table in a markdown file."""
    tables, heading, current = [], "", []
    for line in markdown.splitlines() + [""]:
        if line.startswith("#"):
            heading = line.lstrip("# ").strip()
        if line.startswith("|"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if not all(set(c) <= set("-: ") for c in cells):
                current.append(cells)
        elif current:
            tables.append((heading, current))
            current = []
    return tables


def _value(cell: str):
    text = cell.replace("**", "")
    try:
        if text.endswith("%"):
            return float(text[:-1]) / 100
        return float(text)
    except ValueError:
        return text


def write_xlsx(source: Path, target: Path) -> Path:
    import openpyxl
    from openpyxl.styles import Font, PatternFill

    settings = get_settings()
    book = openpyxl.load_workbook(source)
    bold, header_fill = Font(bold=True), PatternFill("solid", fgColor="DDE7F0")
    created = []
    for title, md, js, fields in SOURCES:
        path = settings.results_dir / md
        if not path.exists() or md.startswith("blockC/report"):
            continue
        name = (title if title.startswith("Faz") else "F" + title)[:31].replace("/", "-")
        if name in book.sheetnames:
            del book[name]
        sheet = book.create_sheet(name)
        sheet.append([title])
        sheet["A1"].font = Font(bold=True, size=13)
        sheet.append([f"Kaynak: results/{md}" + (f" · results/{js}" if js else "") + f" · alanlar: {fields}"])
        for heading, rows in _tables(path.read_text()):
            sheet.append([])
            sheet.append([heading])
            sheet.cell(sheet.max_row, 1).font = bold
            for index, row in enumerate(rows):
                sheet.append([_value(c) for c in row])
                if index == 0:
                    for cell in sheet[sheet.max_row]:
                        cell.font, cell.fill = bold, header_fill
        for column in sheet.columns:
            width = max((len(str(c.value)) for c in column[2:] if c.value is not None), default=8)
            sheet.column_dimensions[column[0].column_letter].width = min(48, max(10, width + 2))
        created.append(name)
    summary = book["Özet"] if "Özet" in book.sheetnames else book.worksheets[0]
    summary.append([])
    summary.append(["Phase 1–2 update (27 November 2026): new sheets → " + ", ".join(created)
                    + ". Block B sheets show the 30-unit v2 run; "
                    "the 100-unit results are on sheet 'F1.2'."])
    book.save(target)
    return target


if __name__ == "__main__":
    print(write_markdown())
    if len(sys.argv) == 4 and sys.argv[1] == "--xlsx":
        print(write_xlsx(Path(sys.argv[2]), Path(sys.argv[3])))
    print(json.dumps({"ok": True}))
