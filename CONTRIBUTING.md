# المساهمة في الخِرِّيت · Contributing

[English below](#english)

## معلومة خاطئة أو برنامج ناقص

أسهل طريقة أن تفتح Issue وتكتب فيه:

- اسم البرنامج
- الخطأ أو المعلومة الناقصة
- **رابط المصدر الرسمي** (لا نستطيع التعديل من دونه)

## تعديل `data/programs.json` مباشرة

1. عدّل البرنامج، أو أضف برنامجاً جديداً بالبنية نفسها (`data/schema.json`).
2. إذا تأكدت من المعلومة في مصدرها الرسمي، اكتب:
   ```json
   "sources": ["manual"],
   "verification": {"status": "verified", "checked_at": "YYYY-MM-DD"}
   ```
   وإذا عرفت من الصفحة الرسمية، فأضف ما ينطبق من الحقول الاختيارية: `application_status` (`open` أو `rolling` أو `closed` أو `paused`)، و`min_team_size`، و`local_registration_required`، و`local_founder_required`، و`relocation_costs_covered`، و`fees`. اترك الحقل غائباً إذا لم تعرف.
3. لا تغيّر `id` أي برنامج موجود، ولا تعِد استخدامه لبرنامج آخر.
4. شغّل:
   ```bash
   pip install -r requirements.txt
   python -m pipeline.validate
   python -m pipeline.sync_skill_data
   python -m pytest -q
   ```
5. افتح Pull Request.

## قواعد البيانات

- **لا معلومة بلا مصدر.** وإذا لم تكن متأكداً، اكتب `null` ولا تخمّن.
- **حالة التحقق يجب أن تكون صادقة.** استخدم `verified` فقط إذا فتحت الصفحة الرسمية بنفسك.
- **حدّد نوع الدعم بوضوح:** منحة، أو استثمار مقابل حصة، أو رسوم يدفعها المؤسس. هذا أهم ما يحتاج المؤسس إلى معرفته.

## القروض

لا نضيف أي برنامج نوع دعمه قرض (`loan`). إذا وجدت واحداً، افتح Issue واذكر اسمه ونوع القرض (بفائدة، أو قرض حسن، أو تمويل إسلامي)، ويقرر صاحب المشروع. والفحص الآلي يرفض أي برنامج نوعه `loan`.

## الكود

- بايثون 3.12، وكل الاختبارات تعمل دون إنترنت (صفحات محفوظة في `tests/fixtures/`).
- لإضافة قارئ خاص بموقع معيّن، راجع [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

---

<a id="english"></a>

## English

**Found a mistake or a missing program?** Open an issue with the program name, what is wrong or missing, and a link to the official source. We cannot change anything without that link.

**Editing `data/programs.json` directly:** follow the shape in `data/schema.json`. Mark an entry `verified` (with `"sources": ["manual"]` and today's date) only if you checked the official page yourself. When the page says so, also fill the optional fields `application_status`, `min_team_size`, `local_registration_required`, `local_founder_required`, `relocation_costs_covered` and `fees`; leave them out otherwise. Never change or reuse an existing `id`. Run `python -m pipeline.validate`, `python -m pipeline.sync_skill_data` and `python -m pytest -q`, then open a pull request.

**Data rules:** every fact needs a source, and `null` is better than a guess. Always say what kind of support a program gives (grant, equity, fees), because that is what founders care about most.

**Loans:** programs whose support is a loan (`loan`) are not added. Open an issue with the program name and the kind of loan (interest-bearing, interest-free, or Islamic financing) and the maintainer decides. Validation fails if a `loan` program is present.

**Code:** Python 3.12. Tests run offline against saved pages in `tests/fixtures/`. To add a site-specific extractor, see [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).
