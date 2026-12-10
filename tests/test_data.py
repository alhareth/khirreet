import json

from conftest import ROOT

from pipeline.models import load_feed


def test_feed_matches_contract():
    feed = load_feed()
    assert feed.count == len(feed.programs) > 0


def test_verified_entries_have_a_date():
    for p in load_feed().programs:
        if p.verification.status == "verified":
            assert p.verification.checked_at is not None, p.id


def test_manifests_are_valid_json():
    plugin = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
    market = json.loads((ROOT / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))
    assert plugin["name"] == "khirreet"
    assert market["plugins"][0]["name"] == plugin["name"]
    assert market["plugins"][0]["version"] == plugin["version"]


def test_every_skill_has_frontmatter():
    for skill in (ROOT / "skills").iterdir():
        text = (skill / "SKILL.md").read_text(encoding="utf-8")
        assert text.startswith("---\n"), skill.name
        head = text.split("---", 2)[1]
        assert f"name: {skill.name}" in head, skill.name
        assert "description:" in head, skill.name
        assert len(text.splitlines()) < 500, skill.name


def test_no_loan_programs():
    feed = load_feed()
    assert not [p.id for p in feed.programs if "loan" in p.support_kinds
                or any(w in (p.support or "").lower() for w in ("قرض", "قروض", "loan"))]
