from datetime import datetime
from settings import ADD_TYPES


def find_negative_stock(items, transactions):
    problems = []
    moves = {}

    for t_id, timestamp, item, kind, qty, bill in transactions:

        # Convert timestamp string into datetime
        if isinstance(timestamp, str):
            timestamp = datetime.fromisoformat(
                timestamp.replace("Z", "+00:00")
            )

        if kind in ADD_TYPES:
            change = qty
        else:
            change = -qty

        moves.setdefault(item, []).append((timestamp, change))

    for item in moves:

        if item not in items or items[item]["error"]:
            continue

        stock = items[item]["opening"]

        # Sort by actual transaction timestamp
        for timestamp, change in sorted(moves[item], key=lambda x: x[0]):

            stock += change

            if stock < -0.000001:

                shortage = abs(stock)

                problems.append((
                    item,
                    "NEGATIVE_STOCK",
                    f"Stock went below zero on {timestamp}. "
                    f"Shortage: {shortage:g} units. "
                    f"Suggestion: Restock at least {shortage:g} units."
                ))

                break

    return problems  