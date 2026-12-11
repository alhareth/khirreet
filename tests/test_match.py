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


PROFILE = {"country": "الأردن", "relocate": "no", "equity": "no", "stage": "mvp", "needs": ["money"],
           "team_size": None, "registered": "unknown"}


def test_local_verified_grant_is_apply_now():
    assert match.classify(prog(), PROFILE)[0] == "A"


def test_nationals_only_abroad_is_excluded_with_reason():
    g, why = match.classify(prog(country="مصر", open_to_non_residents="no"), PROFILE)
    assert g == "D" and "مصر" in why[0]


def test_equity_only_when_founder_refuses_equity():
    g, why = match.classify(prog(support_kinds=["equity"]), PROFILE)
    assert g == "D" and "حصة" in why[0]


def test_relocation_needed_is_after_a_step():
    g, why = match.classify(prog(country="الإمارات", relocation="نعم، مؤسس واحد على الأقل"), PROFILE)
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


def test_closed_status_is_not_in_group_a():
    g, why = match.classify(prog(application_status="closed"), PROFILE)
    assert g == "B" and "مغلق" in why[-1] or any("مغلق" in w for w in why)


def test_paused_status_is_excluded():
    assert match.classify(prog(application_status="paused"), PROFILE)[0] == "D"


def test_local_founder_required_excludes_foreigners():
    g, why = match.classify(prog(country="البحرين", local_founder_required=True), PROFILE)
    assert g == "D" and "مواطني البحرين" in why[0]


def test_team_size_rule():
    prof = {**PROFILE, "team_size": 1}
    g, why = match.classify(prog(min_team_size=2), prof)
    assert g == "B" and any("فريقاً من 2" in w for w in why)
    assert match.classify(prog(min_team_size=2), {**prof, "team_size": 2})[0] == "A"


def test_relocate_funded_flags_self_paid_moves():
    prof = {**PROFILE, "relocate": "funded"}
    p = prog(country="الإمارات", relocation="نعم، حضوري", relocation_costs_covered="no")
    g, why = match.classify(p, prof)
    assert g == "B" and any("على حسابك" in w for w in why)
    p2 = prog(country="الإمارات", relocation="نعم، حضوري", relocation_costs_covered="yes")
    assert not any("على حسابك" in w for w in match.classify(p2, prof)[1])


def test_registration_rule():
    g, why = match.classify(prog(local_registration_required=True), {**PROFILE, "registered": "no"})
    assert g == "B" and any("مسجّلة" in w for w in why)


def test_later_stage_program_goes_to_b():
    g, why = match.classify(prog(stage="نمو"), PROFILE)
    assert g == "B" and any("مرحلة أخرى" in w for w in why)


def test_local_program_needs_no_move():
    g, why = match.classify(prog(relocation="نعم، 16 أسبوعاً في عمّان"), PROFILE)
    assert g == "A" and not any("الانتقال" in w for w in why)


def test_stage_range_covers_middle():
    assert match.stage_fits("فكرة / نموذج أولي / عملاء أوائل / نمو", "mvp") is True
    assert match.stage_fits("نمو", "mvp") is False


def test_equity_with_grant_is_flagged_not_dropped():
    g, why = match.classify(prog(support_kinds=["equity", "grant"]), PROFILE)
    assert g == "B" and any("جزء من الدعم مقابل حصة" in w for w in why)


def test_unknown_support_goes_to_c():
    p = prog(support_kinds=["unknown"], verification={"status": "multi_source", "checked_at": "2026-12-10"})
    g, why = match.classify(p, PROFILE)
    assert g == "C" and "نوع الدعم غير معروف" in why


def test_visa_only_excluded_when_not_needed():
    g, why = match.classify(prog(support_kinds=["visa"]), {**PROFILE, "needs": ["money"]})
    assert g == "D" and "تأشيرة" in why[0]
    assert match.classify(prog(support_kinds=["visa"]), {**PROFILE, "needs": ["visa"]})[0] != "D"


def test_established_stage_is_not_mvp():
    assert match.stage_fits("شركة قائمة / جاهزة للاستثمار", "mvp") is False


def test_verified_unknown_support_keeps_group():
    g, why = match.classify(prog(support_kinds=["unknown"], application_status="closed"), PROFILE)
    assert g == "B" and "نوع الدعم غير معروف" in why


def test_closed_status_wins_over_wording():
    g, why = match.classify(prog(application_status="closed", deadline="التقديم متوقف حتى الصندوق القادم"), PROFILE)
    assert g == "B"


def test_country_named_in_list_counts_as_local():
    p = prog(country="أفريقيا / مصر وسائر الدول الأفريقية", open_to_non_residents="no")
    assert match.classify(p, {**PROFILE, "country": "مصر"})[0] != "D"


def test_regional_local_only_goes_to_c():
    g, why = match.classify(prog(country="إقليمي", open_to_non_residents="no"), PROFILE)
    assert g == "C" and any("دول المنطقة" in w for w in why)


def test_early_stage_covers_prototype():
    assert match.stage_fits("مرحلة مبكرة، وفيها نمو", "prototype") is True
    assert match.stage_fits("مرحلة مبكرة", "mvp") is True


def test_unclear_status_is_not_apply_now():
    g, why = match.classify(prog(application_status="unknown"), PROFILE)
    assert g == "B" and any("غير واضح" in w for w in why)
