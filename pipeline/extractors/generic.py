"""Generic extractor: works on any HTML page, in Arabic, English or French.

It does not decide whether a program is open. It reports hints (signals) so a
human, or Claude in the skill, can look closer.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field

from selectolax.lexbor import LexborHTMLParser as HTMLParser

OPEN_PATTERNS = [
    r"apply now", r"applications? (?:are )?(?:now )?open", r"call for applications",
    r"apply by", r"accepting applications", r"register now",
    r"قدّ?م الآن", r"التقديم مفتوح", r"باب التقديم", r"فتح باب", r"سجّ?ل الآن",
    r"candidatez", r"appel à candidatures",
]
CLOSED_PATTERNS = [
    r"applications? (?:are )?(?:now )?closed", r"no longer accepting", r"deadline (?:has )?passed",
    r"registration (?:is )?closed",
    r"التقديم مغلق", r"انتهى التقديم", r"أغلق باب التقديم", r"تم إغلاق",
    r"candidatures (?:sont )?closes",
]
MONTHS = (
    r"jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|"
    r"sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?|"
    r"يناير|فبراير|مارس|أبريل|مايو|يونيو|يوليو|أغسطس|سبتمبر|أكتوبر|نوفمبر|ديسمبر|"
    r"كانون الثاني|شباط|آذار|نيسان|أيار|حزيران|تموز|آب|أيلول|تشرين الأول|تشرين الثاني|كانون الأول"
)
DATE_PATTERNS = [
    rf"\b\d{{1,2}}(?:st|nd|rd|th)?\s+(?:{MONTHS})\.?,?\s+20(?:2[6-9])\b",
    rf"\b(?:{MONTHS})\.?\s+\d{{1,2}}(?:st|nd|rd|th)?,?\s+20(?:2[6-9])\b",
    r"\b20(?:2[6-9])-\d{2}-\d{2}\b",
    r"\b\d{1,2}/\d{1,2}/20(?:2[6-9])\b",
]
_OPEN = [re.compile(p, re.I) for p in OPEN_PATTERNS]
_CLOSED = [re.compile(p, re.I) for p in CLOSED_PATTERNS]
_DATES = [re.compile(p, re.I) for p in DATE_PATTERNS]
_SPACE = re.compile(r"\s+")
_ARABIC_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")


@dataclass
class Extracted:
    title: str | None
    text: str
    content_hash: str
    open_words: list[str] = field(default_factory=list)
    closed_words: list[str] = field(default_factory=list)
    dates: list[str] = field(default_factory=list)


def visible_text(html: str) -> tuple[str | None, str]:
    tree = HTMLParser(html)
    title_node = tree.css_first("title")
    title = _SPACE.sub(" ", title_node.text()).strip() if title_node else None
    for tag in tree.css("script, style, noscript, svg, iframe, template"):
        tag.decompose()
    # Navigation and footers change often and say little about the program.
    for tag in tree.css("nav, footer, [role=navigation], .cookie, #cookie-banner"):
        tag.decompose()
    body = tree.body or tree.root
    text = body.text(separator=" ") if body else ""
    text = _SPACE.sub(" ", text.translate(_ARABIC_DIGITS)).strip()
    return title, text


def _unique(found: list[str]) -> list[str]:
    seen: list[str] = []
    for f in found:
        f = _SPACE.sub(" ", f).strip()
        if f.lower() not in (s.lower() for s in seen):
            seen.append(f)
    return seen


def extract(html: str, url: str = "") -> Extracted:
    title, text = visible_text(html)
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
    return Extracted(
        title=title,
        text=text,
        content_hash=digest,
        open_words=_unique([m.group(0) for p in _OPEN for m in p.finditer(text)]),
        closed_words=_unique([m.group(0) for p in _CLOSED for m in p.finditer(text)]),
        dates=_unique([m.group(0) for p in _DATES for m in p.finditer(text)])[:10],
    )
