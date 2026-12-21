
"""Step 6 - make the report text and save it in the output folder (the terminal only shows logs)."""
import logging
from pathlib import Path
from settings import OUTPUT_DIR

from settings import CURRENCY
from steps.errors import ReportError

logger = logging.getLogger(__name__)


def supplier_table(bills):
    """{supplier: [number of bills, units short]}"""
    table = {}

    for bill, item, qty, supplier, received in bills:
        row = table.setdefault(supplier, [0, 0])
        row[0] += 1
        row[1] += max(qty - received, 0)

    return table


def count_statuses(result):
    counts = {}

    for item in result:
        status = result[item]["status"]
        counts[status] = counts.get(status, 0) + 1

    return counts


def make_report(items, expected, result, problems, missing_ids, rejected, bills):
    lines = ["STOCK MISMATCH REPORT", "-" * 60]

    if rejected:
        lines.append("Rows not used (fix and run again):")

        for source, row_id, reason in rejected:
            lines.append(f"  - {source} [{row_id}]: {reason}")

        lines.append("-" * 60)

    lines.append(f"{'Item':<10}{'System':>9}{'Shelf':>9}{'Diff':>9}{'Value':>12}   Status")
    lines.append("-" * 70)

    for item in items:
        system = "-" if item not in expected else f"{expected[item]:g}"
        shelf = "-" if result[item]["counted"] is None else f"{result[item]['counted']:g}"
        diff = "-" if result[item]["difference"] is None else f"{result[item]['difference']:+g}"
        value = "-" if result[item]["value"] is None else f"{result[item]['value']:+,.2f}"

        lines.append(f"{item:<10}{system:>9}{shelf:>9}{diff:>9}{value:>12}   {result[item]['status']}")

    lines.append("")
    lines.append("DETAILS")

    for item in items:
        diff = "-" if result[item]["difference"] is None else f"{result[item]['difference']:+g}"

        lines.append("")
        lines.append(f"{item}: {result[item]['status']} ({diff})")

        for name, code, text in problems:
            if name == item:
                lines.append(f"  Found : {text}")

        for reason in result[item]["reasons"]:
            lines.append(f"  Reason: {reason}")

    table = supplier_table(bills)

    if table:
        lines.append("")
        lines.append("SUPPLIERS")
        lines.append(f"  {'Supplier':<20}{'Bills':>7}{'Short units':>13}")

        for supplier, (count, short) in table.items():
            lines.append(f"  {supplier:<20}{count:>7}{short:>13g}")

    lost = sum(r["value"] for r in result.values() if r["value"] is not None and r["value"] < 0)

    if lost:
        lines.append("")
        lines.append(f"MONEY LOST IN SHORTAGES: {CURRENCY} {abs(lost):,.2f}")

    if missing_ids:
        lines.append("")
        lines.append(f"Missing transaction ids: {missing_ids} (deleted or not saved, check the log)")

    lines.append("")
    lines.append("SUMMARY: " + ", ".join(
        f"{n} {status}"
        for status, n in count_statuses(result).items()
    ))

    report_text = "\n".join(lines) + "\n"

    output_folder = Path(OUTPUT_DIR)
    output_folder.mkdir(parents=True, exist_ok=True)

    report_path = output_folder / "stock_report.txt"

    try:
        report_path.write_text(report_text, encoding="utf-8")
    except OSError as error:
        raise ReportError(f"Cannot save report: {error}")

    logger.info("Report saved: %s", report_path)

    return report_path
