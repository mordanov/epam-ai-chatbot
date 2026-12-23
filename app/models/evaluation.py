import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base
from app.models.base import now_column, uuid_pk


class EvaluationDataset(Base):
    __tablename__ = "evaluation_datasets"

    id: Mapped[uuid_pk]
    name: Mapped[str] = mapped_column(String(100))
    version: Mapped[str] = mapped_column(String(30))
    created_at: Mapped[datetime] = now_column()

    cases: Mapped[list["EvaluationCase"]] = relationship(
        back_populates="dataset", passive_deletes=True
    )

    __table_args__ = (UniqueConstraint("name", "version", name="uq_evaluation_datasets_name_ver"),)


class EvaluationCase(Base):
    __tablename__ = "evaluation_cases"

    id: Mapped[uuid_pk]
    dataset_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("evaluation_datasets.id", ondelete="CASCADE")
    )
    case_key: Mapped[str] = mapped_column(String(100))
    category: Mapped[str] = mapped_column(String(30))
    question: Mapped[str] = mapped_column(Text)
    expected_tool_categories: Mapped[list[str]] = mapped_column(JSONB, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    dataset: Mapped[EvaluationDataset] = relationship(back_populates="cases")

    __table_args__ = (UniqueConstraint("dataset_id", "case_key", name="uq_evaluation_cases_key"),)


class EvaluationRun(Base):
    __tablename__ = "evaluation_runs"

    id: Mapped[uuid_pk]
    dataset_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("evaluation_datasets.id"))
    model_name: Mapped[str] = mapped_column(String(100))
    prompt_version: Mapped[str] = mapped_column(String(50))
    status: Mapped[str] = mapped_column(String(20))
    total_cases: Mapped[int] = mapped_column(Integer)
    passed_cases: Mapped[int] = mapped_column(Integer, default=0)
    tool_selection_accuracy: Mapped[Decimal | None] = mapped_column(Numeric(5, 4), nullable=True)
    started_at: Mapped[datetime] = now_column()
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    dataset: Mapped[EvaluationDataset] = relationship()
    results: Mapped[list["EvaluationResult"]] = relationship(
        back_populates="run", passive_deletes=True
    )

    __table_args__ = (Index("ix_evaluation_runs_started_at", "started_at"),)


class EvaluationResult(Base):
    __tablename__ = "evaluation_results"

    id: Mapped[uuid_pk]
    run_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("evaluation_runs.id", ondelete="CASCADE"))
    case_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("evaluation_cases.id"))
    expected_tools: Mapped[list[str]] = mapped_column(JSONB, nullable=False)
    actual_tools: Mapped[list[str]] = mapped_column(JSONB, nullable=False)
    passed: Mapped[bool] = mapped_column(Boolean)
    details: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict, server_default="{}"
    )

    run: Mapped[EvaluationRun] = relationship(back_populates="results")
    case: Mapped[EvaluationCase] = relationship()

    __table_args__ = (UniqueConstraint("run_id", "case_id", name="uq_evaluation_results_run_case"),)
