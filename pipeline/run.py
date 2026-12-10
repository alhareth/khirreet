"""Weekly run: fetch every program page, compare, report.

    python -m pipeline.run                  # full run (what GitHub Actions does)
    python -m pipeline.run --limit 5        # try it on a few pages
    python -m pipeline.run --only oasis500  # one or more ids, comma-separated
    python -m pipeline.run --dry-run        # write nothing, print the report
"""

from __future__ import annotations

import argparse
import hashlib
import sys
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlsplit
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Optional

import yaml

from .diff import Event, compare
from .extractors import get_extractor
from .fetch import PoliteFetcher
from .models import ROOT, Program, Signals, Snapshot, load_feed, load_state, save_feed, save_state
from .notify import open_github_issue
from .report import build_report, has_news

CONFIG_PATH = ROOT / "pipeline" / "sources.yaml"
REPORTS_DIR = ROOT / "reports"


def load_config(path: Path = CONFIG_PATH) -> dict:
    cfg = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    cfg.setdefault("settings", {})
    cfg["overrides"] = cfg.get("overrides") or {}
    return cfg


def snapshot_program(program: Program, fetcher: PoliteFetcher, override: dict) -> Snapshot:
    url = override.get("url") or program.url
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    if override.get("skip"):
        return Snapshot(program_id=program.id, url=url or "", fetched_at=now, ok=False,
                        skipped_reason=override.get("reason", "skipped in sources.yaml"))
    res = fetcher.get(url)
    if res.disallowed:
        return Snapshot(program_id=program.id, url=url, fetched_at=now, ok=False,
                        skipped_reason="robots.txt disallows this page")
    if not res.ok or res.text is None:
        return Snapshot(program_id=program.id, url=url, fetched_at=now, ok=False,
                        http_status=res.status, final_url=res.final_url, error=res.error)
    if res.content_type and "html" not in res.content_type.lower():
        return Snapshot(program_id=program.id, url=url, fetched_at=now, ok=True,
                        http_status=res.status, final_url=res.final_url,
                        content_hash=hashlib.sha256(res.text.encode("utf-8")).hexdigest(), title=None)
    ext = get_extractor(override.get("extractor"))(res.text, res.final_url or url)
    return Snapshot(
        program_id=program.id, url=url, fetched_at=now, ok=True,
        http_status=res.status, final_url=res.final_url,
        content_hash=ext.content_hash, title=ext.title,
        signals=Signals(open_words=ext.open_words, closed_words=ext.closed_words, dates=ext.dates),
    )


def run(limit: Optional[int] = None, only: Optional[list[str]] = None, dry_run: bool = False,
        issue: bool = True, fetcher: Optional[PoliteFetcher] = None,
        today: Optional[date] = None) -> tuple[str, list[Event]]:
    today = today or date.today()
    cfg = load_config()
    s = cfg["settings"]
    feed = load_feed()
    state = load_state()
    programs = {p.id: p for p in feed.programs}

    targets = [p for p in feed.programs if p.url or cfg["overrides"].get(p.id, {}).get("url")]
    if only:
        targets = [p for p in targets if p.id in only]
    if limit:
        targets = targets[:limit]

    fetcher = fetcher or PoliteFetcher(
        user_agent=s.get("user_agent", "KhirreetBot/0.1"),
        timeout=s.get("timeout_seconds", 20),
        delay=s.get("delay_between_requests_seconds", 3),
        max_retries=s.get("max_retries", 2),
        respect_robots=s.get("respect_robots_txt", True),
    )

    events: list[Event] = []
    ok = 0
    feed_changed = False
    # Pages on the same site are fetched one after another (with the polite delay);
    # different sites are fetched in parallel.
    by_host: dict[str, list[Program]] = {}
    for p in targets:
        url = cfg["overrides"].get(p.id, {}).get("url") or p.url
        by_host.setdefault(urlsplit(url).netloc.lower(), []).append(p)

    snaps: dict[str, Snapshot] = {}

    def check_host(group: list[Program]) -> None:
        for program in group:
            snap = snapshot_program(program, fetcher, cfg["overrides"].get(program.id, {}))
            snaps[program.id] = snap
            print(f"{'ok ' if snap.ok else 'ERR'} {program.id}", file=sys.stderr, flush=True)

    try:
        with ThreadPoolExecutor(max_workers=s.get("parallel_sites", 8)) as pool:
            list(pool.map(check_host, by_host.values()))
        for program in targets:
            snap = snaps[program.id]
            ok += int(snap.ok)
            new_state, evs = compare(
                program.id, state.pages.get(program.id), snap,
                failure_streak_to_report=s.get("failure_streak_to_report", 2),
                dead_streak_to_mark=s.get("dead_streak_to_mark", 2),
            )
            state.pages[program.id] = new_state
            events += evs
            for ev in evs:
                if ev.kind == "dead" and program.verification.status != "link_dead":
                    program.verification.status = "link_dead"
                    program.verification.checked_at = today
                    feed_changed = True
                elif ev.kind == "recovered" and program.verification.status == "link_dead":
                    program.verification.status = "needs_review"
                    program.verification.checked_at = today
                    feed_changed = True
    finally:
        fetcher.close()

    report = build_report(events, programs, checked=len(targets), ok=ok, run_date=today)
    if dry_run:
        return report, events

    save_state(state)
    if feed_changed:
        feed.generated_at = today
        save_feed(feed)
    REPORTS_DIR.mkdir(exist_ok=True)
    (REPORTS_DIR / f"{today.isoformat()}.md").write_text(report, encoding="utf-8")
    if issue and has_news(events):
        url = open_github_issue(f"تقرير الخِرِّيت الأسبوعي {today.isoformat()}", report)
        if url:
            print(f"opened {url}", file=sys.stderr)
    return report, events


def main(argv: Optional[list[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Khirreet weekly check")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--only", help="comma-separated program ids")
    ap.add_argument("--dry-run", action="store_true", help="write nothing, print the report")
    ap.add_argument("--no-issue", action="store_true", help="do not open a GitHub issue")
    a = ap.parse_args(argv)
    report, _ = run(
        limit=a.limit,
        only=a.only.split(",") if a.only else None,
        dry_run=a.dry_run,
        issue=not a.no_issue,
    )
    print(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
