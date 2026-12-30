from datetime import date, timedelta
from collections import deque


def weekly_expenses(records, end):
    """Rolling seven-day totals ending one week ago and on the selected date."""
    daily = {}
    for row in records:
        if row["type"] == "expense":
            day = date.fromisoformat(row["date"])
            daily[day] = daily.get(day, 0) + row["amount"]
    window = deque()
    result = []
    total = 0
    for offset in range(13, -1, -1):
        day = end - timedelta(days=offset)
        amount = daily.get(day, 0)
        window.append(amount)
        total += amount
        if len(window) > 7:
            total -= window.popleft()
        if offset in (7, 0):
            result.append((f"Week ending {day}", total))
    return result
