import re
from datetime import datetime
from typing import Final

from agent_api.domain.streak import LOCAL_TZ

DEFAULT_REMINDER_HOURS: Final = (9, 19)
MAX_REMINDER_HOURS: Final = (
    4  # teto de mensagens proativas por dia (risco de ban no canal não oficial)
)
_HOURS_SEPARATORS: Final = re.compile(r"[,\s;h]+")


def parse_hours(text: str) -> list[int] | None:
    """'9 13 20' ou '9,13,20' -> [9, 13, 20]. None se inválido (fora de 0-23 ou acima do teto)."""
    parts = [p for p in _HOURS_SEPARATORS.split(text.strip()) if p]
    if not parts or not all(p.isdigit() for p in parts):
        return None

    hours = sorted({int(p) for p in parts})
    if len(hours) > MAX_REMINDER_HOURS or any(not 0 <= h <= 23 for h in hours):
        return None

    return hours


def reminder_due(now: datetime, hours: list[int], last_sent: datetime | None) -> bool:
    """Está na hora de algum lembrete e ainda não mandamos neste horário (dia + hora locais)."""
    local_now = now.astimezone(LOCAL_TZ)
    if local_now.hour not in hours:
        return False

    if last_sent is None:
        return True

    local_last = last_sent.astimezone(LOCAL_TZ)

    return (local_last.date(), local_last.hour) != (local_now.date(), local_now.hour)
