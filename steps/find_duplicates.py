def find_duplicates(transactions):
    problems = []

    for i in range(len(transactions)):
        t_id, day, item, kind, qty, bill = transactions[i]

        if bill == "":
            continue

        for j in range(i + 1, len(transactions)):
            t_id2, day2, item2, kind2, qty2, bill2 = transactions[j]

            if (item == item2 and
                kind == kind2 and
                qty == qty2 and
                bill == bill2):

                problems.append((
                    item,
                    "DUPLICATE",
                    f"Bill {bill} entered twice (id {t_id} and {t_id2})"
                ))

    return problems