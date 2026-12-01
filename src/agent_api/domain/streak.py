from datetime import date, datetime, timedelta
from typing import Final
from zoneinfo import ZoneInfo

LOCAL_TZ: Final = ZoneInfo("America/Sao_Paulo")


def local_today(now: datetime) -> date:
    """Dia do aluno (não UTC): a missão das 08:00 e as respostas da noite caem no mesmo dia."""
    return now.astimezone(LOCAL_TZ).date()


def next_streak(current: int, last: date | None, today: date) -> int:
    if last == today:
        return current

    if last == today - timedelta(days=1):
        return current + 1

    return 1
