"""Compare this week's snapshot of a page with what we saw before.

Rules that keep the report honest:
- A failed fetch never means a program closed. It is reported only after
  `failure_streak_to_report` weeks in a row, as "needs a look".
- A page is marked dead only after `dead_streak_to_mark` weeks of 404/410.
- Open/closed words and dates are hints, not verdicts.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal, Optional

from .models import PageState, Snapshot

EventKind = Literal[
    "baseline", "changed", "signal_open", "signal_closed", "new_dates",
    "broken", "dead", "recovered", "blocked",
]


@dataclass
class Event:
    kind: EventKind
    program_id: str
    detail: dict = field(default_factory=dict)


DEAD_STATUSES = {404, 410}


def compare(
    program_id: str,
    prev: Optional[PageState],
    snap: Snapshot,
    failure_streak_to_report: int = 2,
    dead_streak_to_mark: int = 2,
) -> tuple[PageState, list[Event]]:
    prev = prev or PageState()
    state = prev.model_copy(deep=True)
    events: list[Event] = []
    state.last = snap

    if snap.skipped_reason:
        events.append(Event("blocked", program_id, {"reason": snap.skipped_reason}))
        return state, events

    if not snap.ok:
        state.failure_streak = prev.failure_streak + 1
        state.dead_streak = prev.dead_streak + 1 if snap.http_status in DEAD_STATUSES else 0
        if state.dead_streak == dead_streak_to_mark:
            events.append(Event("dead", program_id, {"status": snap.http_status, "weeks": state.dead_streak}))
        elif state.failure_streak == failure_streak_to_report:
            events.append(Event("broken", program_id, {"error": snap.error, "weeks": state.failure_streak}))
        return state, events

    was_broken = prev.failure_streak >= failure_streak_to_report
    state.failure_streak = 0
    state.dead_streak = 0
    before = prev.last_ok
    state.last_ok = snap

    if was_broken:
        events.append(Event("recovered", program_id, {"after_weeks": prev.failure_streak}))
    if before is None:
        events.append(Event("baseline", program_id))
        return state, events
    if before.content_hash == snap.content_hash:
        return state, events

    events.append(Event("changed", program_id, {"title": snap.title}))
    new_open = [w for w in snap.signals.open_words if w not in before.signals.open_words]
    new_closed = [w for w in snap.signals.closed_words if w not in before.signals.closed_words]
    new_dates = [d for d in snap.signals.dates if d not in before.signals.dates]
    if new_open:
        events.append(Event("signal_open", program_id, {"words": new_open}))
    if new_closed:
        events.append(Event("signal_closed", program_id, {"words": new_closed}))
    if new_dates:
        events.append(Event("new_dates", program_id, {"dates": new_dates}))
    return state, events
