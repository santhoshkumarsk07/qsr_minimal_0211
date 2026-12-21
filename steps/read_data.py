import csv
import logging
import math
from datetime import datetime
from pathlib import Path

from settings import ADD_TYPES, COUNT_TIME, OPENING_TIME, REMOVE_TYPES, UNIT_FACTORS, WHOLE_UNITS
from steps.errors import BadRow, DataError

logger = logging.getLogger(__name__)


# ---------- small cleaning helpers ----------
def clean_text(value):
    text = str(value or "")
    text = "".join(character for character in text if character.isprintable() or character == " ")
    text = " ".join(text.split())
    return text


def clean_header(value):
    """' Opening Qty ', 'opening-qty' and 'OPENING_QTY' all become 'opening_qty'."""
    return clean_text(value).lower().replace(" ", "_").replace("-", "_")


def clean_bill(value):
    """'inv 1', 'Inv1' and ' INV1 ' are the same bill."""
    return clean_text(value).replace(" ", "").upper()


def to_number(text):
    """Return a number, or None if the text is not a normal number (no nan, inf or 1_0)."""
    text = clean_text(text)
    if text == "" or "_" in text:
        return None
    try:
        number = float(text)
    except ValueError:
        return None
    if math.isnan(number) or math.isinf(number):
        return None
    return number


def read_date(text):
    """Return a datetime. Accepts 2026-12-01, 2026-12-01 10:30 and 2026-12-01T10:30:00Z."""
    text = clean_text(text).rstrip("Zz")
    for form in ("%Y-%m-%d %H:%M", "%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d"):
        try:
            return datetime.strptime(text, form)
        except ValueError:
            pass
    raise BadRow(f"date '{text}' is not valid (use YYYY-MM-DD HH:MM)")


def reject(rejected, source, row_id, reason):
    logger.warning("Rejected %s [%s]: %s", source, row_id, reason)
    rejected.append((source, row_id, reason))


# ---------- reading a CSV file ----------
def read_csv(folder, name, needed_columns, optional=False):
    """Return the rows of a CSV file as dictionaries."""
    path = Path(folder) / name
    try:
        with open(path, "rb") as handle:
            if handle.read(2) == b"PK":                      # .xlsx files are zip files
                raise DataError(f"{name} is an Excel file. Save it as CSV.")

        with open(path, newline="", encoding="utf-8-sig") as handle:   # utf-8-sig removes the Excel BOM
            first_line = handle.readline()
            if first_line.strip() == "":
                raise DataError(f"{name} is empty (no header row)")
            separator = max(",;\t|", key=first_line.count)     # Excel in some countries uses ; or tab
            handle.seek(0)
            reader = csv.DictReader(handle, delimiter=separator)
            reader.fieldnames = [clean_header(h) for h in reader.fieldnames]
            missing = [c for c in needed_columns if c not in reader.fieldnames]
            if missing:
                raise DataError(f"{name} is missing column(s): {', '.join(missing)}")
            rows = []
            for row in reader:
                row["_line"] = reader.line_num
                rows.append(row)
    except FileNotFoundError:
        if optional:
            logger.warning("%s not found, going on without it", name)
            return []
        raise DataError(f"{name} not found in {folder}")
    except PermissionError:
        raise DataError(f"No permission to read {name}")
    except UnicodeDecodeError:
        raise DataError(f"{name} is not a UTF-8 text file. Save it as CSV UTF-8.")
    except csv.Error as error:
        raise DataError(f"{name} is not a valid CSV file: {error}")

    logger.info("Read %d row(s) from %s", len(rows), name)
    if not rows:
        logger.warning("%s has a header but no data rows", name)
    return rows

# ---------- inventory.csv ----------
def read_number_column(row, column, default=None):
    """Blank gives the default. Anything that is not a number of 0 or more is an error text."""
    text = clean_text(row.get(column))
    if text == "":
        return default, ""
    number = to_number(text)
    if number is None or number < 0:
        return default, f"{column} '{text}' is not valid"
    return number, ""


def read_items(rows, rejected):
    items = {}
    for row in rows:
        name = clean_text(row.get("item"))
        if None in row:
            reject(rejected, "inventory.csv", name or row["_line"], "row has more columns than the header")
        elif name == "":
            reject(rejected, "inventory.csv", row["_line"], "item name is missing")
        elif name.lower() in [n.lower() for n in items]:
            reject(rejected, "inventory.csv", name, "item is listed twice")
        else:
            opening, error1 = read_number_column(row, "opening_qty")
            counted, error2 = read_number_column(row, "counted_qty")
            recount, error3 = read_number_column(row, "recount_qty")
            tolerance, error4 = read_number_column(row, "tolerance_qty")
            case_size, error5 = read_number_column(row, "case_size")
            unit_cost, error6 = read_number_column(row, "unit_cost")
            reorder_level, error7 = read_number_column(row, "reorder_level")
            error = error1 or error2 or error3 or error4 or error5 or error6 or error7
            if opening is None and not error:
                error = "opening_qty is missing"
            if error:
                logger.warning("Item %s has bad data: %s", name, error)
            items[name] = {"opening": opening, "counted": counted, "recount": recount,
                           "tolerance": tolerance, "case_size": case_size,
                           "unit_cost": unit_cost, "reorder_level": reorder_level,
                           "unit": clean_text(row.get("unit")).lower() or "pcs", "error": error}
    return items


# ---------- transactions.csv ----------
def change_unit(qty, unit, item_info):
    """Convert kg to g, case to pieces ... into the unit the item is stored in."""
    base = item_info["unit"]
    if unit == base:
        return qty
    if unit == "case":
        if not item_info["case_size"]:
            raise BadRow("unit 'case' needs a case_size in inventory.csv")
        return qty * item_info["case_size"]
    if (unit, base) in UNIT_FACTORS:
        return qty * UNIT_FACTORS[(unit, base)]
    raise BadRow(f"cannot change unit '{unit}' to '{base}'")


def read_one_transaction(row, items, lookup, seen_ids):
    if None in row:                                           # csv puts the extra values under the key None
        raise BadRow("row has more columns than the header")
    t_id = clean_text(row.get("transaction_id")).upper()      # pos-101 and POS-101 are the same id
    if t_id == "":
        raise BadRow("transaction id is missing")
    if t_id in seen_ids:
        raise BadRow("id already used by another row")
    seen_ids.add(t_id)

    item = lookup.get(clean_text(row.get("item")).lower())
    if item is None:
        raise BadRow(f"unknown item '{clean_text(row.get('item'))}' (add it to inventory.csv if it is new)")

    kind = clean_text(row.get("type")).upper()
    if kind not in ADD_TYPES + REMOVE_TYPES:
        raise BadRow(f"unknown type '{kind}'")

    text = clean_text(row.get("quantity"))
    qty = to_number(text)
    if qty is None:
        hint = " (use a dot, like 1.5)" if "," in text else ""
        raise BadRow(f"quantity '{text}' is not a number{hint}")
    if qty <= 0:
        raise BadRow(f"quantity {text} must be more than 0")
    unit = clean_text(row.get("unit")).lower() or items[item]["unit"]
    qty = change_unit(qty, unit, items[item])
    if qty > 1_000_000_000:
        raise BadRow(f"quantity {text} is too big to be real")
    if items[item]["unit"] in WHOLE_UNITS and qty != round(qty):
        raise BadRow(f"{items[item]['unit']} must be a whole number, not {qty:g}")

    when = read_date(row.get("date"))
    if when < OPENING_TIME:
        raise BadRow("entry is before the opening time (already inside the opening stock)")
    if when > COUNT_TIME:
        raise BadRow("entry is after the stock count time")

    return (t_id, when.strftime("%Y-%m-%d"), item, kind, round(qty, 6), clean_bill(row.get("bill_no")))


def read_transactions(rows, items, rejected):
    lookup = {name.lower(): name for name in items}
    seen_ids = set()                      # a set is fast, even with 100,000 rows
    transactions = []
    for row in rows:
        try:
            transactions.append(read_one_transaction(row, items, lookup, seen_ids))
        except BadRow as error:
            reject(rejected, "transactions.csv", clean_text(row.get("transaction_id")) or row["_line"], str(error))
    return transactions


# ---------- supplier_bills.csv ----------
def read_bills(rows, items, rejected):
    lookup = {name.lower(): name for name in items}
    bills = []
    for row in rows:
        bill = clean_bill(row.get("bill_no"))
        item = lookup.get(clean_text(row.get("item")).lower())
        qty = to_number(row.get("quantity"))
        received_text = clean_text(row.get("received_qty"))
        received = qty if received_text == "" else to_number(received_text)
        if None in row:
            reject(rejected, "supplier_bills.csv", bill or row["_line"], "row has more columns than the header")
        elif bill == "":
            reject(rejected, "supplier_bills.csv", row["_line"], "bill number is missing")
        elif item is None:
            reject(rejected, "supplier_bills.csv", bill, "item is not in inventory.csv")
        elif qty is None or qty <= 0 or received is None or received < 0:
            reject(rejected, "supplier_bills.csv", bill, "quantity or received_qty is not valid")
        elif (bill, item) in [(b[0], b[1]) for b in bills]:
            reject(rejected, "supplier_bills.csv", bill, "bill is listed twice")
        else:
            bills.append((bill, item, qty, clean_text(row.get("supplier")) or "(no supplier)", received))
    return bills
