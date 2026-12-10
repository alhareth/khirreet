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
    "revenue": ["عملاء", "إيرادات", "revenue", "traction", "نمو أولي", "seed"],
    "growth": ["نمو", "growth", "series a", "scale", "توسع"],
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
    "verified": "🟢 متحقق منه", "multi_source": "🟡 ورد في مصدرين", "unverified": "⚪ غير متحقق منه",
    "needs_review": "🟠 يحتاج مراجعة", "link_dead": "⚫ الرابط متوقف",
}
RELOCATE_YES = re.compile(r"^(نعم|لازم|يلزم|يُشترط الوجود)|نعم[،,]| لازم تكون|يلزم الوجود| مؤسس واحد|حضوري|relocat", re.I)
PAST_DEADLINE = re.compile(r"سكّ?رت|انتهى|أغلقت|أُغلق|مغلق|مسكّ?ر|closed|\(انتهى\)", re.I)


def load_programs(path: Path | None) -> list[dict]:
    for p in [path, *CANDIDATES]:
        if p and p.exists():
            return json.loads(p.read_text(encoding="utf-8"))["programs"]
    sys.exit("programs.json not found. Set KHIRREET_DATA or keep data/ next to scripts/.")


def stage_fits(program_stage: str | None, stage: str | None) -> bool | None:
    if not stage or not program_stage:
        return None
    text = program_stage.lower()
    return any(k in text for k in STAGES.get(stage, [])) or None


def classify(p: dict, prof: dict) -> tuple[str, list[str]]:
    reasons: list[str] = []
    kinds = set(p.get("support_kinds") or [])
    home = prof["country"]
    local = p["country"] == home
    regional = p["country"] == "إقليمي"

    if p["verification"]["status"] == "link_dead":
        return "D", ["رابطه متوقف بحسب آخر فحص"]
    if "متوقف" in (p.get("deadline") or ""):
        return "D", ["البرنامج متوقف بحسب آخر تحقق"]
    if p["open_to_non_residents"] == "no" and not local:
        return "D", ["للمواطنين أو المقيمين في " + p["country"] + " فقط"]
    if prof["equity"] == "no" and "equity" in kinds and not kinds & {"grant", "equity_free", "visa", "credits"}:
        return "D", ["يأخذ حصة من شركتك، وأنت لا تريد ذلك"]
    if prof["needs"]:
        wanted = set().union(*(NEEDS.get(n, []) for n in prof["needs"]))
        if kinds - {"unknown", "fee"} and not kinds & wanted:
            reasons.append("قد لا يطابق نوع الدعم احتياجك")

    group = "A"
    if p["open_to_non_residents"] in ("unclear",) and not local:
        group = "C"
        reasons.append("غير واضح إن كان يقبل متقدمين من خارج " + p["country"])
    if not local and not regional and p["open_to_non_residents"] == "conditional":
        group = max(group, "B")
        reasons.append("بشروط: " + (p.get("eligibility") or "راجع الشروط"))
    if prof["relocate"] == "no" and p.get("relocation") and RELOCATE_YES.search(p["relocation"]):
        group = max(group, "B")
        reasons.append("يتطلب الانتقال أو الحضور: " + p["relocation"])
    if p.get("deadline") and PAST_DEADLINE.search(p["deadline"]):
        group = max(group, "B")
        reasons.append("أُغلقت الدورة السابقة، فانتظر الدورة القادمة")
    fit = stage_fits(p.get("stage"), prof["stage"])
    if fit is None and prof["stage"] and p.get("stage"):
        reasons.append("المرحلة المطلوبة: " + p["stage"])
    if "fee" in kinds:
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
    }
    groups: dict[str, list[dict]] = {"A": [], "B": [], "C": [], "D": []}
    for p in load_programs(Path(args.data) if args.data else None):
        if args.scope != "all" and p["scope"] != args.scope:
            continue
        g, why = classify(p, prof)
        groups[g].append({"id": p["id"], "name": p["name"], "country": p["country"],
                          "support": p.get("support"), "kinds": p.get("support_kinds"),
                          "deadline": p.get("deadline"), "url": p.get("url"),
                          "status": p["verification"]["status"], "why": why})
    order = {"verified": 0, "multi_source": 1, "needs_review": 2, "unverified": 3, "link_dead": 4}
    for g in groups.values():
        g.sort(key=lambda r: (order.get(r["status"], 9), r["country"] != prof["country"], r["name"]))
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
    ap.add_argument("--relocate", choices=["yes", "no", "maybe"], default="maybe")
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
