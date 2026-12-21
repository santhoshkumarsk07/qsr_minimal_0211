from statistics import mean, stdev

from settings import MIN_SPREAD, STD_LIMIT


def find_unusual_usage(transactions):
    problems = []
    usage = {}                                       # item -> {day: used}
    for t_id, day, item, kind, qty, bill in transactions:
        if kind == "OUT":                            # only real use: waste and returns are not normal use
            usage.setdefault(item, {})
            usage[item][day] = usage[item].get(day, 0) + qty

    for item in usage:
        if len(usage[item]) < 3:                     # a standard deviation needs at least 2 other days
            continue
        for day, used in usage[item].items():
            other_days = [q for d, q in usage[item].items() if d != day]
            normal = mean(other_days)
            spread = max(stdev(other_days), normal * MIN_SPREAD)
            if used > normal + STD_LIMIT * spread:
                problems.append((item, "HIGH_USAGE", f"Day {day} used {used:g}, normal is {normal:.0f}"))
    return problems
