"""Shared column helpers."""

import uuid
from datetime import UTC, datetime
from typing import Annotated

from sqlalchemy import DateTime, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import MappedColumn, mapped_column

uuid_pk = Annotated[
    uuid.UUID,
    mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
]


def now_column(*, onupdate: bool = False) -> MappedColumn[datetime]:
    return mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        onupdate=(lambda: datetime.now(UTC)) if onupdate else None,
        server_default=text("now()"),
        nullable=False,
    )
