# بنية الخِرِّيت · Architecture

[English below](#english)

## جزآن يربط بينهما عقد

```
   مواقع البرامج
        │  كل أسبوع (GitHub Actions)
        ▼
 ┌──────────────┐      data/programs.json      ┌──────────────┐
 │  pipeline/   │ ───────── (العقد) ─────────▶ │   skills/    │
 │  بايثون      │      data/schema.json         │  Claude      │
 └──────────────┘                               └──────────────┘
        │                                              │
        ▼                                              ▼
  reports/ + Issue                     المؤسس: النتائج والفحص والطلب
```

- **الـpipeline يكتب البيانات، والمهارات تقرأها.** يتطور كل جزء وحده ما دام العقد (`schema.json`) ثابتاً. أخذنا الفكرة من مشروع saita-kun الياباني.
- **المهارة مستقلة بنفسها.** الملف `skills/find-programs/data/programs.json` نسخة من الملف الرئيسي، تُحدَّث كل أسبوع عبر `pipeline/sync_skill_data.py`. لذلك تعمل المهارة حتى لو رُفعت وحدها إلى Claude.

## الـpipeline

| الملف | وظيفته |
|---|---|
| `models.py` | بنية البيانات (Pydantic). أي سطر غير صالح يوقف التشغيل قبل أن يُفسد الملف |
| `fetch.py` | يفتح الصفحات بتهذيب: يلتزم بملف robots.txt، وينتظر 3 ثوانٍ بين طلبين للموقع نفسه، ويفحص 8 مواقع مختلفة في وقت واحد، ويعيد المحاولة عند 429 و5xx، ولا ينتظر طويلاً على المواقع المتوقفة |
| `extractors/generic.py` | يستخرج العنوان والنص و«بصمة» المحتوى، ويلتقط عبارات فتح التقديم وإغلاقه ومواعيد 2026 إلى 2029 (بالعربية والإنجليزية والفرنسية) |
| `diff.py` | يقارن بالأسبوع السابق وفق القواعد أدناه |
| `report.py` | يكتب التقرير بالعربية |
| `notify.py` | يفتح Issue على GitHub |
| `run.py` | يشغّل كل ما سبق |
| `validate.py` | يفحص `programs.json` (يعمل في CI)، ويرفض أي برنامج نوعه قرض |
| `sources.yaml` | الإعدادات والاستثناءات الخاصة بكل برنامج |

### قواعد تمنع البلاغات الخاطئة

استفدنا فيها من مشاريع كورية وأمريكية:

1. **فشل فتح الصفحة مرة واحدة لا يعني أن البرنامج أُغلق.** لا نبلّغ إلا إذا فشل الفتح أسبوعين متتاليين، ونبلّغ مرة واحدة فقط.
2. **لا نعدّ الرابط ميتاً** إلا بعد أسبوعين متتاليين من 404 أو 410.
3. **عبارات مثل «Apply now» والتواريخ مجرد إشارات،** والتقرير ينص على ذلك صراحة.
4. **البصمة تُحسب على النص المهم فقط.** نحذف القوائم والتذييل والسكربتات، حتى لا يظهر تغيير سنة «جميع الحقوق محفوظة» كأنه تغيير في البرنامج.
5. **السجل محفوظ دون كلفة.** كل أسبوع يُضاف commit، فيبقى git سجلاً لا يُمحى.

### إضافة قارئ خاص بموقع

القارئ العام يكفي لأغلب المواقع. وإذا احتاج موقع قراءة أدق:

1. أنشئ `pipeline/extractors/<name>.py` يحتوي دالة `extract(html, url) -> Extracted`.
2. احفظ نسخة من الصفحة في `tests/fixtures/` واكتب لها اختباراً.
3. في `sources.yaml` تحت `overrides` أضف: `<program-id>: {extractor: <name>}`.

## المهارات

بُنيت وفق إرشادات Anthropic: ملف `SKILL.md` قصير (أقل من 500 سطر)، والتفاصيل في `references/` و`assets/` ولا تُقرأ إلا عند الحاجة، والمراجع على مستوى واحد فقط.

مسار المستخدم: **find-programs ← check-eligibility ← prepare-application**، وهو تقسيم مشروع subsidy-agent-skills الياباني نفسه (بحث، ثم أهلية، ثم مسودة).

## الخصوصية

ملف المشروع (`khirreet-profile.md`) يبقى عند المستخدم، وهو مدرج في `.gitignore`. ولا يحتوي المستودع أي معلومة عن المستخدمين.

---

<a id="english"></a>

## English

Khirreet has two parts joined by a data contract. The Python pipeline in `pipeline/` writes `data/programs.json`, and the skills in `skills/` read it. Each side can change on its own as long as `data/schema.json` stays the same, an idea taken from the Japanese saita-kun project. The `find-programs` skill keeps its own copy of the feed, refreshed weekly by `pipeline/sync_skill_data.py`, so it still works when uploaded to Claude on its own.

The pipeline fetches pages politely: it honours robots.txt, waits three seconds between requests to the same site, checks eight different sites at a time, retries on 429 and 5xx, and gives up quickly on sites that do not answer. A generic extractor pulls out the title, the main text and a content hash, and picks up open or closed wording and dates from 2026 to 2029 in Arabic, English and French. `diff.py` compares each page with the previous week.

To keep reports honest, one failed fetch never means a program closed: a page is reported only after two failed weeks in a row, and marked dead only after two 404 or 410 responses. "Apply now" and dates are treated as hints. The hash ignores navigation, footers and scripts, so a new copyright year is not reported as a change. Every weekly run is a commit, so git keeps the full history. `validate.py` runs in CI and rejects any program whose support is a loan.

For a site that needs closer reading, add `pipeline/extractors/<name>.py` with `extract(html, url) -> Extracted`, save a copy of the page under `tests/fixtures/` with a test, and point the program at it under `overrides` in `sources.yaml`.

The skills follow Anthropic's guidance: a short `SKILL.md`, with details in `references/` and `assets/` loaded only when needed. The user goes from `find-programs` to `check-eligibility` to `prepare-application`, the same search, eligibility and draft split used by the Japanese subsidy-agent-skills project. The project profile (`khirreet-profile.md`) stays on the user's machine and is listed in `.gitignore`.
