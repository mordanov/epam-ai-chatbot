"""Versioned evaluation dataset loaded from JSON."""

import json
from pathlib import Path

from pydantic import BaseModel, Field

CATEGORIES = ("weather", "news")


class CaseFile(BaseModel):
    id: str
    category: str
    question: str
    expected_tool_categories: list[str]
    notes: str | None = None


class DatasetFile(BaseModel):
    name: str
    version: str
    description: str = ""
    cases: list[CaseFile] = Field(min_length=1)


def load_dataset(path: str | Path) -> DatasetFile:
    return DatasetFile.model_validate(json.loads(Path(path).read_text(encoding="utf-8")))
