from pipeline.diff import compare
from pipeline.models import Signals, Snapshot


def ok(h, open_words=(), closed=(), dates=()):
    return Snapshot(program_id="p", url="https://x.org", fetched_at="t", ok=True, http_status=200,
                    content_hash=h, signals=Signals(open_words=list(open_words),
                                                    closed_words=list(closed), dates=list(dates)))


def fail(status=None, error="HTTP 500"):
    return Snapshot(program_id="p", url="https://x.org", fetched_at="t", ok=False,
                    http_status=status, error=error)


def kinds(evs):
    return [e.kind for e in evs]


def test_first_time_is_baseline():
    st, evs = compare("p", None, ok("a"))
    assert kinds(evs) == ["baseline"]
    assert st.last_ok.content_hash == "a"


def test_no_change_no_events():
    st, _ = compare("p", None, ok("a"))
    _, evs = compare("p", st, ok("a"))
    assert evs == []


def test_change_with_new_signals():
    st, _ = compare("p", None, ok("a", dates=["1 March 2026"]))
    _, evs = compare("p", st, ok("b", open_words=["Apply now"], dates=["1 March 2026", "5 Jan 2027"]))
    assert kinds(evs) == ["changed", "signal_open", "new_dates"]
    assert evs[2].detail["dates"] == ["5 Jan 2027"]


def test_one_failure_is_silent_two_is_reported():
    st, _ = compare("p", None, ok("a"))
    st, evs = compare("p", st, fail())
    assert evs == []  # a single failure never means "closed"
    st, evs = compare("p", st, fail())
    assert kinds(evs) == ["broken"]
    st, evs = compare("p", st, fail())
    assert evs == []  # reported once, not every week
    assert st.last_ok.content_hash == "a"  # last good copy is kept


def test_dead_after_two_404s_then_recovered():
    st, _ = compare("p", None, ok("a"))
    st, _ = compare("p", st, fail(404, "HTTP 404"))
    st, evs = compare("p", st, fail(404, "HTTP 404"))
    assert kinds(evs) == ["dead"]
    st, evs = compare("p", st, ok("a"))
    assert kinds(evs) == ["recovered"]
    assert st.failure_streak == 0


def test_skipped_page():
    s = Snapshot(program_id="p", url="u", fetched_at="t", ok=False, skipped_reason="needs login")
    _, evs = compare("p", None, s)
    assert kinds(evs) == ["blocked"]
