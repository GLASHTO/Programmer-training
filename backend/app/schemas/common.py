from datetime import datetime, timezone
from typing import Annotated

from pydantic import PlainSerializer, StringConstraints


def _as_utc(value: datetime) -> str:
    return value.replace(tzinfo=timezone.utc).isoformat()


# В БД время хранится как UTC без зоны; клиенту отдаём с зоной
UTCDateTime = Annotated[datetime, PlainSerializer(_as_utc, return_type=str)]

Code = Annotated[str, StringConstraints(min_length=1, max_length=20_000)]
