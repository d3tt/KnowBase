import uuid
from datetime import datetime

from pydantic import BaseModel


class CollectionOut(BaseModel):
    id: uuid.UUID
    name: str
    description: str | None
    document_count: int
    created_at: datetime
