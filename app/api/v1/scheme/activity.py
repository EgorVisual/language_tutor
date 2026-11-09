from typing import Any

from pydantic import BaseModel


class ActivityEventResponse(BaseModel):
    id: int
    event_type: str
    entity_id: str
    payload: dict[str, Any]
    msk_date: str
    created_at: str
