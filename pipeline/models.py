"""Data models and the feed contract (see data/schema.json)."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator, model_validator

ROOT = Path(__file__).resolve().parent.parent
FEED_PATH = ROOT / "data" / "programs.json"
STATE_PATH = ROOT / "data" / "state.json"

Openness = Literal["yes", "conditional", "no", "unclear"]
SupportKind = Literal["grant", "loan", "equity", "equity_free", "visa", "credits", "fee", "unknown"]
Status = Literal["verified", "multi_source", "unverified", "link_dead", "needs_review"]
Source = Literal["Claude", "ChatGPT", "Gemini", "pipeline", "manual"]


class Verification(BaseModel):
    status: Status
    checked_at: Optional[date] = None


class Program(BaseModel):
    id: str = Field(pattern=r"^[a-z0-9-]+$")
    name: str
    scope: Literal["arab", "international"]
    country: str
    city: Optional[str] = None
    type: Optional[str] = None
    open_to_non_residents: Openness
    eligibility: Optional[str] = None
    relocation: Optional[str] = None
    support: Optional[str] = None
    support_kinds: list[SupportKind]
    stage: Optional[str] = None
    deadline: Optional[str] = None
    url: Optional[str] = None
    sources: list[Source]
    verification: Verification
    notes: Optional[str] = None

    @field_validator("url")
    @classmethod
    def _url_is_http(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and not v.startswith(("http://", "https://")):
            raise ValueError("url must start with http:// or https://")
        return v


class Feed(BaseModel):
    version: Literal[1]
    generated_at: date
    count: int
    programs: list[Program]

    @model_validator(mode="after")
    def _consistent(self) -> "Feed":
        ids = [p.id for p in self.programs]
        dupes = {i for i in ids if ids.count(i) > 1}
        if dupes:
            raise ValueError(f"duplicate program ids: {sorted(dupes)}")
        if self.count != len(self.programs):
            raise ValueError(f"count is {self.count} but there are {len(self.programs)} programs")
        return self


class Signals(BaseModel):
    """What a page seems to say. Hints for a human, never a verdict."""

    open_words: list[str] = []
    closed_words: list[str] = []
    dates: list[str] = []


class Snapshot(BaseModel):
    program_id: str
    url: str
    fetched_at: str
    ok: bool
    http_status: Optional[int] = None
    final_url: Optional[str] = None
    content_hash: Optional[str] = None
    title: Optional[str] = None
    signals: Signals = Signals()
    error: Optional[str] = None
    skipped_reason: Optional[str] = None


class PageState(BaseModel):
    last: Optional[Snapshot] = None
    last_ok: Optional[Snapshot] = None
    failure_streak: int = 0
    dead_streak: int = 0


class State(BaseModel):
    version: Literal[1] = 1
    pages: dict[str, PageState] = {}


def load_feed(path: Path = FEED_PATH) -> Feed:
    return Feed.model_validate_json(path.read_text(encoding="utf-8"))


def save_feed(feed: Feed, path: Path = FEED_PATH) -> None:
    feed.count = len(feed.programs)
    data = feed.model_dump(mode="json")
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def load_state(path: Path = STATE_PATH) -> State:
    if not path.exists():
        return State()
    return State.model_validate_json(path.read_text(encoding="utf-8"))


def save_state(state: State, path: Path = STATE_PATH) -> None:
    path.write_text(
        json.dumps(state.model_dump(mode="json"), ensure_ascii=False, indent=1) + "\n",
        encoding="utf-8",
    )
