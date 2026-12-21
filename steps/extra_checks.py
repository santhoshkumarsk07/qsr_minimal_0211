"""Extra steps, not in the first 7 requirements: money value, too much waste, low stock."""
from settings import ALLOWED_DIFFERENCE, WASTE_LIMIT


def calculate_value(items, result):
    """Money value of the difference = difference x unit cost. A shortage is negative (money lost)."""
    for item in items:
        cost = items[item]["unit_cost"]
        difference = result[item]["difference"]
        if cost is not None and difference is not None:
            result[item]["value"] = round(difference * cost, 2)





def find_high_waste(transactions):

    # Store all items that have unusually high waste
    waste_problems = []

    # Store the total quantity used for each item
    total_used = {}

    # Store the total wasted quantity for each item
    total_wasted = {}

    # Read every transaction
    for transaction in transactions:

        # Get the details of the transaction
        transaction_id = transaction[0]
        day = transaction[1]
        item_name = transaction[2]
        transaction_type = transaction[3]
        quantity = transaction[4]
        bill = transaction[5]

        # Check whether the item was used
        if transaction_type == "OUT":

            if item_name in total_used:
                total_used[item_name] += quantity
            else:
                total_used[item_name] = quantity

        # Check whether the item was wasted
        elif transaction_type == "WASTE":

            if item_name in total_wasted:
                total_wasted[item_name] += quantity
            else:
                total_wasted[item_name] = quantity

    # Check the waste percentage for each wasted item
    for item_name in total_wasted:

        # Get the total quantity used
        used_quantity = total_used.get(item_name, 0)

        # Get the total quantity wasted
        wasted_quantity = total_wasted[item_name]

        # Calculate everything taken out
        total_quantity = used_quantity + wasted_quantity

        # Calculate the waste percentage
        waste_percentage = wasted_quantity / total_quantity

        # Check both waste conditions
        if (
            wasted_quantity > ALLOWED_DIFFERENCE
            and waste_percentage > WASTE_LIMIT
        ):

            # Create a readable explanation
            explanation = (
                f"Waste is {waste_percentage:.0%} "
                f"of everything taken out "
                f"({wasted_quantity:g} of {total_quantity:g})"
            )

            # Add the problem to the result
            waste_problems.append(
                (item_name, "HIGH_WASTE", explanation)
            )

    # Return all identified waste problems
    return waste_problems



def check_reorder_level(items, result):
    """An item that is nearly finished must be ordered before the next rush."""
    problems = []
    for item in items:
        level = items[item]["reorder_level"]
        counted = result[item]["counted"]
        if level is not None and counted is not None and counted <= level:
            problems.append((item, "LOW_STOCK", f"Only {counted:g} on the shelf, reorder level is {level:g}"))
    return problems
 