"""Step 5 - turn what was found into a reason a manager can act on. The reason comes from the code, not from words."""

REASONS = {
    "DUPLICATE":          "Entered twice: system shows stock that never came",
    "TOO_MUCH_ENTERED":   "Typed more than was received (typed twice or too high): system shows stock that never came",
    "TOO_LITTLE_ENTERED": "Typed less than was received: check the delivery note",
    "NOT_ENTERED":        "Delivery came but was not entered in the system",
    "SHORT_DELIVERY":     "Supplier delivered less than billed: ask the supplier for a credit note",
    "OVER_DELIVERY":      "Supplier delivered more than billed: confirm with the supplier",
    "UNKNOWN_BILL":       "Bill number typed wrong, or a fake purchase: check with the supplier",
    "NO_BILL":            "Purchase entered without a bill number: ask who entered it",
    "HIGH_USAGE":         "Too much used: over-portioning, waste or theft",
    "NEGATIVE_STOCK":     "Stock went below zero: an OUT is too big, or a delivery was entered late",
    "HIGH_WASTE":         "Too much waste: check portioning, storage and the ordering quantity",
    "LOW_STOCK":          "Order this item now",
}

# These tell the manager something, but they do not explain a difference between system and shelf.
INFO_CODES = ("SHORT_DELIVERY", "OVER_DELIVERY", "HIGH_WASTE", "LOW_STOCK")


def suggest_reason(status, found, note=""):
    """found = list of (code, message) for one item."""
    if status == "BAD DATA":
        return ["Fix this item's data in inventory.csv and run again"]
    if status == "NOT COUNTED":
        return ["Count this item first"]

    reasons = []
    if note:
        reasons.append(note)
    for code, text in found:
        if code == "HIGH_USAGE" and status == "EXCESS":
            reason = "Usage looks too high but the shelf has MORE: an OUT was probably typed wrong"
        else:
            reason = REASONS.get(code, text)
        if reason not in reasons:                    # never print the same reason twice
            reasons.append(reason)

    explaining = [code for code, text in found if code not in INFO_CODES]
    if not explaining:
        if status == "SHORTAGE":
            reasons.append("No record explains it: waste, theft or counting mistake. Recount.")
        elif status == "EXCESS":
            reasons.append("No record explains it: delivery not entered or counting mistake. Recount.")
        elif not reasons:
            reasons.append("All good")
    elif status == "MATCH":
        reasons.append("Stock matches, but the findings above may cancel each other out: check them")
    return reasons