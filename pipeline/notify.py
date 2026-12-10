"""Deliver the report. Today: a GitHub Issue. Later: email or WhatsApp."""

from __future__ import annotations

import os
from typing import Optional

import httpx


def open_github_issue(title: str, body: str, labels: Optional[list[str]] = None,
                      client: Optional[httpx.Client] = None) -> Optional[str]:
    """Open an issue in the repository the workflow runs in.

    Needs GITHUB_TOKEN and GITHUB_REPOSITORY, which GitHub Actions provides.
    Returns the issue URL, or None when not running in Actions.
    """
    token = os.environ.get("GITHUB_TOKEN")
    repo = os.environ.get("GITHUB_REPOSITORY")
    if not token or not repo:
        return None
    client = client or httpx.Client(timeout=20)
    r = client.post(
        f"https://api.github.com/repos/{repo}/issues",
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        },
        json={"title": title, "body": body[:65000], "labels": labels or ["weekly-report"]},
    )
    r.raise_for_status()
    return r.json().get("html_url")
