def budget_plan(limits, available):
    """0/1 subset sum over whole category allocations. Keep one plan per total."""
    plans = {0: ()}
    for category, amount in limits.items():
        for spent, chosen in list(plans.items()):
            total = spent + amount
            if total <= available:
                plans.setdefault(total, chosen + (category,))
    best = max(plans)
    return best, plans[best]
