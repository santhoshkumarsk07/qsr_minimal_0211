from settings import ADD_TYPES

def calculate_expected_stock(items, transactions):
    """Return {item: expected stock}. An item with bad    is left out."""
    expected = {}
    for item in items:
        if not items[item]["error"]:
            expected[item] = items[item]["opening"]

    for t_id, day, item, kind, qty, bill in transactions:
        if item in expected:
            if kind in ADD_TYPES:
                expected[item] = expected[item] + qty
            else:
                expected[item] = expected[item] - qty

    return {item: round(stock, 6) for item, stock in expected.items()}
