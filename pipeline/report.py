"""Turn the week's events into an Arabic Markdown report."""

from __future__ import annotations

from collections import defaultdict
from datetime import date

from .diff import Event
from .models import Program

SECTIONS = [
    ("signal_open", "🟢 صفحات ظهر فيها كلام عن فتح التقديم"),
    ("new_dates", "📅 مواعيد جديدة ظهرت"),
    ("signal_closed", "🔴 صفحات ظهر فيها كلام عن إغلاق التقديم"),
    ("changed", "✏️ صفحات تغيّر محتواها"),
    ("dead", "⚫ روابط ماتت (404 أسبوعين ورا بعض)"),
    ("broken", "🔧 صفحات ما قدرنا نفتحها أسبوعين ورا بعض، بدها نظرة"),
    ("recovered", "✅ صفحات رجعت تشتغل"),
    ("blocked", "⏸️ صفحات ما فحصناها"),
]


def _line(ev: Event, programs: dict[str, Program]) -> str:
    p = programs.get(ev.program_id)
    name = p.name if p else ev.program_id
    country = f" ({p.country})" if p else ""
    link = f": {p.url}" if p and p.url else ""
    extra = ""
    if ev.kind in ("signal_open", "signal_closed"):
        extra = " · الكلمات: " + "، ".join(ev.detail.get("words", []))
    elif ev.kind == "new_dates":
        extra = " · " + "، ".join(ev.detail.get("dates", []))
    elif ev.kind == "broken":
        extra = f" · {ev.detail.get('error')}"
    elif ev.kind == "dead":
        extra = f" · HTTP {ev.detail.get('status')}"
    elif ev.kind == "blocked":
        extra = f" · {ev.detail.get('reason')}"
    return f"- **{name}**{country}{extra}{link}"


def build_report(
    events: list[Event],
    programs: dict[str, Program],
    checked: int,
    ok: int,
    run_date: date | None = None,
) -> str:
    run_date = run_date or date.today()
    by_kind: dict[str, list[Event]] = defaultdict(list)
    for ev in events:
        by_kind[ev.kind].append(ev)

    lines = [
        f"# تقرير الخِرِّيت الأسبوعي · {run_date.isoformat()}",
        "",
        f"فحصنا **{checked}** صفحة، وانفتحت **{ok}** منها.",
    ]
    baseline = len(by_kind.get("baseline", []))
    if baseline:
        lines.append(f"أول مرة بنشوف **{baseline}** صفحة، فحفظناها كنقطة بداية للمقارنة.")
    lines.append("")

    anything = False
    for kind, title in SECTIONS:
        items = by_kind.get(kind)
        if not items:
            continue
        anything = True
        lines += [f"## {title} ({len(items)})", ""]
        lines += [_line(ev, programs) for ev in items]
        lines.append("")
    if not anything:
        lines += ["ما في تغييرات مهمة هالأسبوع.", ""]

    lines += [
        "---",
        "هاي تنبيهات بس. كلمة \"Apply now\" بصفحة ما بتعني أكيد إنه البرنامج مفتوح.",
        "تأكد دايماً من الموقع الرسمي قبل ما تعتمد على أي معلومة.",
    ]
    return "\n".join(lines) + "\n"


def has_news(events: list[Event]) -> bool:
    return any(ev.kind not in ("baseline",) for ev in events)
