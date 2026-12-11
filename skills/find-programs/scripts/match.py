#!/usr/bin/env python3
"""Match a founder's profile against the Khirreet programs feed.

Standard library only, so it runs anywhere Claude can run Python.

    python match.py --country الأردن --relocate no --equity yes --stage mvp \
                    --needs money,training --scope all --format md

It sorts programs into four groups (the idea comes from Korea's ir-search):
  A  you can apply now          (open to you, no blocking condition found)
  B  after a step               (e.g. relocate, register a company there)
  C  maybe, needs a closer look (data unclear)
  D  not for you, and why       (shown so the founder trusts the result)

It never decides for the founder. Every result still has to be checked on
the program's official page before recommending it.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CANDIDATES = [
    Path(os.environ["KHIRREET_DATA"]) if os.environ.get("KHIRREET_DATA") else None,
    HERE.parent / "data" / "programs.json",              # inside the skill
    HERE.parent.parent.parent / "data" / "programs.json",  # repository root
]

STAGES = {
    "idea": ["فكرة", "idea", "ما قبل", "pre-idea", "قبل الفكرة"],
    "prototype": ["نموذج أولي", "prototype", "poc", "إثبات"],
    "mvp": ["mvp", "منتج", "product"],
    "revenue": ["عملاء", "إيرادات", "revenue", "traction", "نمو أولي", "seed", "شركة قائمة",
                "جاهزة للاستثمار", "investment-ready", "established"],
    "growth": ["نمو", "growth", "series", "scale", "توسع"],
}
NEEDS = {
    "money": ["grant", "loan", "equity", "equity_free"],
    "training": ["equity_free", "grant", "equity"],
    "visa": ["visa"],
    "credits": ["credits"],
}
SUPPORT_AR = {
    "grant": "منحة/جائزة", "loan": "قرض", "equity": "استثمار مقابل حصة",
    "equity_free": "دون حصة", "visa": "تأشيرة/إقامة", "credits": "رصيد تقني",
    "fee": "⚠️ برسوم يدفعها المؤسس", "unknown": "غير معروف",
}
STATUS_AR = {
    "verified": "🟢 متحقق منه", "multi_source": "🟡 ورد في أكثر من قائمة بحث", "unverified": "⚪ غير متحقق منه",
    "needs_review": "🟠 يحتاج مراجعة", "link_dead": "⚫ الرابط متوقف",
}
APP_AR = {"open": "🔓 التقديم مفتوح الآن", "rolling": "🔓 يقبل الطلبات طوال السنة",
          "closed": "🔒 التقديم مغلق", "paused": "⛔ متوقف"}
RELOCATE_YES = re.compile(r"^(نعم|لازم|يلزم|يُشترط الوجود)|نعم[،,]| لازم تكون|يلزم الوجود| مؤسس واحد|حضوري|relocat", re.I)
PAST_DEADLINE = re.compile(r"سكّ?رت|انتهى|أغلقت|أُغلق|مغلق|مسكّ?ر|closed|\(انتهى\)", re.I)


def load_programs(path: Path | None) -> list[dict]:
    for p in [path, *CANDIDATES]:
        if p and p.exists():
            return json.loads(p.read_text(encoding="utf-8"))["programs"]
    sys.exit("programs.json not found. Set KHIRREET_DATA or keep data/ next to scripts/.")


EARLY = ["مرحلة مبكرة", "مبكرة", "early-stage", "early stage"]


def stage_fits(program_stage: str | None, stage: str | None) -> bool | None:
    """True if the program names the founder's stage, False if it names only
    other stages, None if the text says nothing we can read."""
    if not stage or not program_stage:
        return None
    text = program_stage.lower()
    if any(k in text for k in STAGES.get(stage, [])):
        return True
    order = list(STAGES)
    named = [i for i, s in enumerate(order) if any(k in text for k in STAGES[s])]
    # "Early stage" covers everything from the idea to a first product.
    if any(k in text for k in EARLY):
        named += [order.index("idea"), order.index("mvp")]
    if not named:
        return None
    mine = order.index(stage)
    # A range such as "فكرة ... نمو" covers the stages between its ends.
    return min(named) <= mine <= max(named)


def needs_move(p: dict) -> bool:
    text = (p.get("relocation") or "").strip()
    return bool(text) and not text.startswith("لا") and bool(RELOCATE_YES.search(text))


def classify(p: dict, prof: dict) -> tuple[str, list[str]]:
    reasons: list[str] = []
    kinds = set(p.get("support_kinds") or [])
    home = prof["country"]
    # A program can list several countries ("أفريقيا / مصر ..."): the founder
    # is local when their country is named anywhere in that field.
    local = bool(home) and home in p["country"]
    regional = p["country"] == "إقليمي" and not local

    if p["verification"]["status"] == "link_dead":
        return "D", ["رابطه متوقف بحسب آخر فحص"]
    status = p.get("application_status")
    if status == "paused" or (status is None and "متوقف" in (p.get("deadline") or "")):
        return "D", ["البرنامج متوقف بحسب آخر تحقق"]
    if "لا يستقبل طلبات مباشرة" in (p.get("deadline") or ""):
        return "D", ["لا يستقبل طلبات مباشرة من الشركات"]
    if p.get("local_founder_required") and not local:
        return "D", ["يشترط أن يكون أحد المؤسسين من مواطني " + p["country"]]
    if p["open_to_non_residents"] == "no" and regional:
        reasons.append("مخصص لدول المنطقة فقط؛ تأكد أن بلدك منها")
    elif p["open_to_non_residents"] == "no" and not local:
        why = "لا يقبل متقدمين من خارج " + p["country"]
        if p.get("eligibility"):
            why += ": " + p["eligibility"]
        return "D", [why]
    if prof["equity"] == "no" and "equity" in kinds and not kinds & {"grant", "equity_free", "visa", "credits"}:
        return "D", ["يأخذ حصة من شركتك، وأنت لا تريد ذلك"]
    if prof["needs"] and kinds == {"visa"} and "visa" not in prof["needs"]:
        return "D", ["يقدّم تأشيرة فقط، وأنت لم تطلب تأشيرة"]
    mixed_equity = prof["equity"] == "no" and "equity" in kinds
    if prof["needs"]:
        wanted = set().union(*(NEEDS.get(n, []) for n in prof["needs"]))
        if kinds - {"unknown", "fee"} and not kinds & wanted:
            reasons.append("قد لا يطابق نوع الدعم احتياجك")

    group = "A"
    if p["open_to_non_residents"] == "no" and regional:
        group = "C"
    if p["open_to_non_residents"] in ("unclear",) and not local:
        group = "C"
        reasons.append("غير واضح إن كان يقبل متقدمين من خارج " + p["country"])
    if not local and not regional and p["open_to_non_residents"] == "conditional":
        group = max(group, "B")
        reasons.append("بشروط: " + (p.get("eligibility") or "راجع الشروط"))
    if mixed_equity:
        group = max(group, "B")
        reasons.append("جزء من الدعم مقابل حصة؛ تأكد أي جزء يُقدَّم دون حصة")
    if not kinds or kinds <= {"unknown", "fee"}:
        if p["verification"]["status"] != "verified":
            group = "C" if group == "A" else group
        reasons.append("نوع الدعم غير معروف")
    if prof["relocate"] == "no" and not local and needs_move(p):
        group = max(group, "B")
        reasons.append("يتطلب الانتقال أو الحضور: " + p["relocation"])
    if prof["relocate"] == "funded" and not local and needs_move(p):
        covered = p.get("relocation_costs_covered")
        if covered != "yes":
            group = max(group, "B")
            reasons.append({"no": "يتطلب الانتقال، والتكاليف على حسابك",
                            "partial": "يتطلب الانتقال، ويغطي البرنامج جزءاً من التكاليف فقط"}
                           .get(covered, "يتطلب الانتقال، ولا نعرف من يدفع التكاليف"))
    if p.get("min_team_size") and prof["team_size"] and prof["team_size"] < p["min_team_size"]:
        group = max(group, "B")
        reasons.append(f"يشترط فريقاً من {p['min_team_size']} أشخاص على الأقل")
    if p.get("local_registration_required"):
        if not local:
            group = max(group, "B")
            reasons.append("يشترط شركة مسجّلة في " + p["country"])
        elif prof["registered"] == "no":
            group = max(group, "B")
            reasons.append("يشترط شركة مسجّلة")
    status = p.get("application_status")
    if status == "unknown":
        group = max(group, "B")
        reasons.append("موعد التقديم غير واضح في الصفحة الرسمية؛ اسأل البرنامج")
    if status == "closed" or (status is None and p.get("deadline") and PAST_DEADLINE.search(p["deadline"])):
        group = max(group, "B")
        reasons.append("التقديم مغلق حالياً، فانتظر الدورة القادمة")
    fit = stage_fits(p.get("stage"), prof["stage"])
    if fit is False:
        group = max(group, "B")
        reasons.append("يناسب مرحلة أخرى: " + p["stage"])
    elif fit is None and prof["stage"] and p.get("stage"):
        reasons.append("المرحلة المطلوبة: " + p["stage"])
    if p.get("fees"):
        reasons.append("⚠️ رسوم: " + p["fees"])
    if "fee" in kinds and not p.get("fees"):
        reasons.append("⚠️ قد تدفع أنت رسوماً")
    if p["verification"]["status"] in ("unverified", "needs_review"):
        group = "C" if group == "A" else group
        reasons.append("المعلومات غير متحقق منها")
    return group, reasons


def run(args: argparse.Namespace) -> dict:
    prof = {
        "country": args.country,
        "relocate": args.relocate,
        "equity": args.equity,
        "stage": args.stage,
        "needs": [n for n in (args.needs or "").split(",") if n],
        "team_size": getattr(args, "team_size", None),
        "registered": getattr(args, "registered", "unknown"),
    }
    groups: dict[str, list[dict]] = {"A": [], "B": [], "C": [], "D": []}
    for p in load_programs(Path(args.data) if args.data else None):
        if args.scope != "all" and p["scope"] != args.scope:
            continue
        g, why = classify(p, prof)
        groups[g].append({"id": p["id"], "name": p["name"], "country": p["country"],
                          "support": p.get("support"), "kinds": p.get("support_kinds"),
                          "deadline": p.get("deadline"), "url": p.get("url"),
                          "status": p["verification"]["status"],
                          "checked": p["verification"].get("checked_at"),
                          "app": p.get("application_status"),
                          "fit": stage_fits(p.get("stage"), prof["stage"]), "why": why})
    order = {"verified": 0, "multi_source": 1, "needs_review": 2, "unverified": 3, "link_dead": 4}
    for g in groups.values():
        g.sort(key=lambda r: (order.get(r["status"], 9), r["app"] not in ("open", "rolling"),
                              r["fit"] is not True, r["country"] != prof["country"], r["name"]))
    return {"profile": prof, "groups": groups}


TITLES = {
    "A": "🟢 A · يمكنك التقديم الآن",
    "B": "🟡 B · متاح بعد خطوة",
    "C": "⚪ C · محتمل، لكنه يحتاج تحققاً",
    "D": "🔴 D · لا يناسبك، والسبب",
}


def to_markdown(res: dict, top: int) -> str:
    out = []
    for g in "ABCD":
        rows = res["groups"][g]
        out.append(f"## {TITLES[g]} ({len(rows)})\n")
        for r in rows[: (top if g != "D" else min(top, 10))]:
            kinds = "، ".join(SUPPORT_AR.get(k, k) for k in r["kinds"] or [])
            line = f"- **{r['name']}** ({r['country']}) · {kinds} · {STATUS_AR.get(r['status'], r['status'])}"
            if r.get("checked"):
                line += f" (آخر تحقق: {r['checked']})"
            if r["app"] in APP_AR:
                line += f" · {APP_AR[r['app']]}"
            if r["deadline"]:
                line += f" · الموعد: {r['deadline']}"
            if r["url"]:
                line += f" · {r['url']}"
            if r["why"]:
                line += "\n  - " + "؛ ".join(r["why"])
            out.append(line)
        if len(rows) > top:
            out.append(f"- … و{len(rows) - top} برنامجاً آخر")
        out.append("")
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--country", required=True, help="country of residence, in Arabic, e.g. الأردن")
    ap.add_argument("--relocate", choices=["yes", "no", "maybe", "funded"], default="maybe",
                    help="funded = only if the program pays travel, visa and housing")
    ap.add_argument("--team-size", type=int, help="number of founders")
    ap.add_argument("--registered", choices=["yes", "no", "unknown"], default="unknown",
                    help="is the company registered in the founder's country?")
    ap.add_argument("--equity", choices=["yes", "no", "maybe"], default="maybe",
                    help="ok to give a share of the company?")
    ap.add_argument("--stage", choices=list(STAGES))
    ap.add_argument("--needs", help="comma-separated: money,training,visa,credits")
    ap.add_argument("--scope", choices=["arab", "international", "all"], default="all")
    ap.add_argument("--data", help="path to programs.json")
    ap.add_argument("--format", choices=["md", "json"], default="md")
    ap.add_argument("--top", type=int, default=15)
    args = ap.parse_args(argv)
    res = run(args)
    if args.format == "json":
        print(json.dumps(res, ensure_ascii=False, indent=1))
    else:
        print(to_markdown(res, args.top))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
