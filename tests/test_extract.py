from conftest import FIXTURES

from pipeline.extractors import get_extractor
from pipeline.extractors.generic import extract


def test_arabic_open_page():
    e = extract((FIXTURES / "open_ar.html").read_text(encoding="utf-8"))
    assert e.title == "برنامج المسرّعة | الدورة الثامنة"
    assert any("التقديم مفتوح" in w for w in e.open_words)
    assert any("قدّم الآن" in w or "قدم الآن" in w for w in e.open_words)
    assert "15 يناير 2027" in e.dates
    assert e.closed_words == []
    # scripts, nav and footer are not part of the content
    assert "apply now" not in e.text.lower()
    assert "الرئيسية" not in e.text
    # Arabic-Indic digits are normalised
    assert "4 أشهر" in e.text


def test_english_closed_page():
    e = extract((FIXTURES / "closed_en.html").read_text(encoding="utf-8"))
    assert any("closed" in w.lower() for w in e.closed_words)
    assert "November 18, 2026" in e.dates
    assert "2027-03-01" in e.dates
    assert "Home" not in e.text


def test_hash_ignores_noise_but_sees_content():
    html = (FIXTURES / "open_ar.html").read_text(encoding="utf-8")
    a = extract(html)
    b = extract(html.replace("جميع الحقوق محفوظة 2026", "جميع الحقوق محفوظة 2027"))
    c = extract(html.replace("15 يناير 2027", "20 يناير 2027"))
    assert a.content_hash == b.content_hash  # footer change is noise
    assert a.content_hash != c.content_hash  # deadline change is news


def test_registry_defaults_to_generic():
    assert get_extractor(None) is extract
    assert get_extractor("generic") is extract
