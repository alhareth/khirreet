import argparse

import match


def args(**kw):
    base = dict(country="الأردن", relocate="maybe", equity="maybe", stage=None, needs=None,
                scope="all", data=None, format="json", top=15)
    base.update(kw)
    return argparse.Namespace(**base)


def prog(**kw):
    p = {"id": "x", "name": "X", "scope": "arab", "country": "الأردن", "open_to_non_residents": "yes",
         "support_kinds": ["grant"], "verification": {"status": "verified", "checked_at": "2026-12-10"},
         "relocation": None, "deadline": None, "stage": None, "eligibility": None}
    p.update(kw)
    return p


PROFILE = {"country": "الأردن", "relocate": "no", "equity": "no", "stage": "mvp", "needs": ["money"]}


def test_local_verified_grant_is_apply_now():
    assert match.classify(prog(), PROFILE)[0] == "A"


def test_nationals_only_abroad_is_excluded_with_reason():
    g, why = match.classify(prog(country="مصر", open_to_non_residents="no"), PROFILE)
    assert g == "D" and "مصر" in why[0]


def test_equity_only_when_founder_refuses_equity():
    g, why = match.classify(prog(support_kinds=["equity"]), PROFILE)
    assert g == "D" and "حصة" in why[0]


def test_relocation_needed_is_after_a_step():
    g, why = match.classify(prog(relocation="نعم، مؤسس واحد على الأقل"), PROFILE)
    assert g == "B" and any("انتقال" in w for w in why)


def test_closed_cycle_is_after_a_step():
    g, _ = match.classify(prog(deadline="الدورة 22 سكّرت 28 حزيران 2026"), PROFILE)
    assert g == "B"


def test_unverified_is_never_apply_now():
    g, why = match.classify(prog(verification={"status": "unverified", "checked_at": None}), PROFILE)
    assert g == "C" and any("غير متحقق" in w for w in why)


def test_dead_link_is_excluded():
    assert match.classify(prog(verification={"status": "link_dead", "checked_at": "2026-12-10"}), PROFILE)[0] == "D"


def test_fee_is_flagged():
    _, why = match.classify(prog(support_kinds=["fee", "equity_free"]), PROFILE)
    assert any("رسوم" in w for w in why)


def test_runs_on_real_feed():
    res = match.run(args(relocate="no", equity="no", stage="mvp", needs="money"))
    total = sum(len(v) for v in res["groups"].values())
    assert total > 300
    assert res["groups"]["A"], "expected at least one apply-now program for Jordan"


def test_stopped_program_is_excluded():
    g, why = match.classify(prog(deadline="البرنامج متوقف"), PROFILE)
    assert g == "D" and "متوقف" in why[0]
