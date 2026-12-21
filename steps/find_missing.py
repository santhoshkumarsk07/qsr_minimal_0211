"""Step 4b - missing or wrong entries: supplier bills against purchases, and missing transaction ids."""
import logging

logger = logging.getLogger(__name__)


def check_bills(transactions, bills):
    problems = []
    entered = {}                                    # (bill, item) -> total typed in as IN
    for t_id, day, item, kind, qty, bill in transactions:
        if kind == "IN":
            entered[(bill, item)] = entered.get((bill, item), 0) + qty

    for bill, item, qty, supplier, received in bills:
        got = entered.get((bill, item), 0)
        if received < qty:
            problems.append((item, "SHORT_DELIVERY", f"Bill {bill}: {supplier} billed {qty:g} but delivered only {received:g}"))
        elif received > qty:
            problems.append((item, "OVER_DELIVERY", f"Bill {bill}: {supplier} billed {qty:g} but delivered {received:g}"))
        if got == 0:
            problems.append((item, "NOT_ENTERED", f"Bill {bill} ({received:g}) delivered but not entered"))
        elif got > received:
            problems.append((item, "TOO_MUCH_ENTERED", f"Bill {bill} entered as {got:g} but only {received:g} was received"))
        elif got < received:
            problems.append((item, "TOO_LITTLE_ENTERED", f"Bill {bill} entered as {got:g} but {received:g} was received"))

    # purchases that match no supplier bill
    if bills:
        known = [(b[0], b[1]) for b in bills]
        for (bill, item), got in entered.items():
            if bill == "":
                problems.append((item, "NO_BILL", f"Purchase of {got:g} has no bill number"))
            elif (bill, item) not in known:
                problems.append((item, "UNKNOWN_BILL", f"Bill {bill} ({got:g}) is not in the supplier list"))
    else:
        logger.warning("No supplier bills loaded, bill checks skipped")
    return problems


def find_missing_ids(used_ids):
    """Find missing numeric transaction IDs using a dictionary."""

    numbers = [
        int(i) for i in used_ids
        if i.isdigit() and len(i) < 10
    ]

    if len(numbers) < 2:
        return []

    minimum = min(numbers)
    maximum = max(numbers)

    if maximum - minimum > 10000:
        logger.warning(
            "Transaction ids jump from %d to %d, id check skipped",
            minimum, maximum
        )
        return []

    # Store existing transaction IDs as dictionary keys
    used = {}

    for number in numbers:
        used[number] = True

    # Find IDs that are absent from the dictionary
    missing = []

    for number in range(minimum, maximum + 1):
        if number not in used:
            missing.append(number)

    return missing


def find_missing(transactions, bills, used_ids):
    return check_bills(transactions, bills), find_missing_ids(used_ids)
