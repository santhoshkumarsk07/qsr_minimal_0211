from settings import ALLOWED_DIFFERENCE


def compare_stock(items, expected):

    stock_report = {}

    for item_name, item_details in items.items():

        # Get the first physical count
        counted = item_details["counted"]

        note = ""

        # Get the allowed tolerance
        if item_details["tolerance"] is None:
            allowed = ALLOWED_DIFFERENCE
        else:
            allowed = item_details["tolerance"]

        # Check for invalid data
        if item_details["error"]:
            difference = None
            status = "BAD DATA"

        elif counted is None:
            difference = None
            status = "NOT COUNTED"

        else:

            # Compare first count with expected stock
            first_difference = counted - expected[item_name]

            # Request recount if difference exceeds tolerance
            if abs(first_difference) > allowed:

                print(f"\n{item_name} requires a recount.")
                print(f"Expected stock: {expected[item_name]}")
                print(f"First count: {counted}")

                recount = input("Enter the physical stock count again: ")

                try:
                    recount = float(recount)

                    if recount < 0:
                        raise ValueError

                    note = (
                        f"First count: {counted}, "
                        f"Recount: {recount}"
                    )

                    # Replace first count with recount
                    counted = recount

                except ValueError:
                    print("Invalid recount. Keeping the first count.")

            # Calculate final difference
            difference = round(
                counted - expected[item_name], 6
            )

            # Determine final stock status
            if abs(difference) <= allowed:
                status = "MATCH"

            elif difference < 0:
                status = "SHORTAGE"

            else:
                status = "EXCESS"

        # Save final result
        stock_report[item_name] = {
            "counted": counted,
            "difference": difference,
            "status": status,
            "note": note,
            "value": None
        }

    return stock_report
