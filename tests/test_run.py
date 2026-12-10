from datetime import date

import httpx
from conftest import FIXTURES

import pipeline.run as runmod
from pipeline.fetch import PoliteFetcher
from pipeline.models import Feed, State


def test_dry_run_end_to_end(monkeypatch, tmp_path):
    html = (FIXTURES / "open_ar.html").read_text(encoding="utf-8")

    def handler(req):
        if req.url.path == "/robots.txt":
            return httpx.Response(404)
        if "gone" in str(req.url):
            return httpx.Response(404)
        return httpx.Response(200, text=html, headers={"content-type": "text/html"})

    feed = Feed.model_validate({
        "version": 1, "generated_at": "2026-12-10", "count": 2,
        "programs": [
            {"id": "a", "name": "برنامج أ", "scope": "arab", "country": "الأردن",
             "open_to_non_residents": "yes", "support_kinds": ["grant"], "sources": ["manual"],
             "verification": {"status": "verified", "checked_at": "2026-12-10"},
             "url": "https://example.org/a"},
            {"id": "b", "name": "برنامج ب", "scope": "arab", "country": "الأردن",
             "open_to_non_residents": "yes", "support_kinds": ["grant"], "sources": ["manual"],
             "verification": {"status": "unverified", "checked_at": None},
             "url": "https://example.org/gone"},
        ],
    })
    monkeypatch.setattr(runmod, "load_feed", lambda: feed)
    monkeypatch.setattr(runmod, "load_state", lambda: State())
    client = httpx.Client(transport=httpx.MockTransport(handler), follow_redirects=True)
    fetcher = PoliteFetcher("t", client=client, sleep=lambda s: None, clock=lambda: 0.0)

    report, events = runmod.run(dry_run=True, fetcher=fetcher, today=date(2026, 12, 13))
    assert [e.kind for e in events] == ["baseline"]
    assert "فحصنا **2** صفحة، وانفتحت **1** منها." in report
    assert "تأكد دايماً من الموقع الرسمي" in report
