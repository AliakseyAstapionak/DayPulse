from datetime import date, timedelta

HISTORY_DAYS = 400  # столько дней истории отдаём и учитываем в серии


def calculate_streak(done: set[date], today: date) -> int:
    yesterday = today - timedelta(days=1)
    if yesterday not in done:
        return 1 if today in done else 0 
    streak, day = 0, yesterday
    while day in done:
        streak += 1
        day -= timedelta(days=1)
    return streak + (1 if today in done else 0)
