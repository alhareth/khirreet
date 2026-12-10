# الخِرِّيت · Khirreet

> **الخِرِّيت:** الدليل الماهر اللي بيعرف الطرق الخفية بالصحراء. ورد بقصة الهجرة: "هادياً خِرِّيتاً".

**الخِرِّيت بيدلّك على برامج دعم مشروعك**، من حاضنات ومسرّعات ومنح وصناديق ومسابقات وفيز رواد أعمال، بالدول العربية والعالم. وبيكون صادق معك بالشي اللي ما بيناسبك وليش. بعدها بيساعدك تفحص الشروط وتجهّز طلبك.

[English below](#english)

---

## شو بيعمل

| السكل | لما تحكي | بيعمل |
|---|---|---|
| **find-programs** | "وين أقدّم مشروعي؟" | بيسألك عن مشروعك، وبيطابقه مع أكتر من 300 برنامج، وبيقسمهم: 🟢 قدّم هلّق · 🟡 بعد خطوة · ⚪ بدها تحقق · 🔴 مش إلك، وليش |
| **check-eligibility** | "هل أنا مؤهل لـ...؟" | بيفحص الشروط شرط شرط من المصدر الرسمي (✓ △ ✗ ?)، وبيعطيك قائمة الوثائق والموعد |
| **prepare-application** | "ساعدني أكتب الطلب" | بيكتب أجوبة النموذج حسب معايير البرنامج، والعرض التقديمي، والصفحة الواحدة، وخطة العمل، وبيحضّرك للمقابلة |

**وكل أسبوع**، GitHub Actions بيفحص صفحات البرامج، وبيفتح Issue فيه شو تغيّر: صفحات جديدة، ومواعيد، وروابط ماتت.

## التركيب

### Claude Code

```
/plugin marketplace add alhareth/khirreet
/plugin install khirreet@khirreet
```

### Claude (الموقع أو التطبيق)

نزّل مجلد السكل اللي بدك ياه من `skills/` (مثلاً `skills/find-programs`)، واضغطه zip، وارفعه من Settings ← Capabilities ← Skills.

### أي أداة بتدعم Agent Skills

انسخ مجلدات `skills/` لمجلد السكلات بأداتك.

## جرّبه

```
بدي أقدّم مشروعي على حاضنة. أنا بالأردن، والمشروع تطبيق للمزارعين، وعندي نسخة أولية شغالة.
```

## حالة البيانات

| | العدد |
|---|---|
| البرامج | 307 (192 عربي، 115 دولي) |
| 🟢 متحقق منه | 23 |
| 🟡 من مصدرين | 34 |
| 🔍 بدها مراجعة | 19 |
| ⚪ غير متحقق منه | 231 |

البيانات بـ [`data/programs.json`](data/programs.json)، وشكلها بـ [`data/schema.json`](data/schema.json).
**أغلب البرامج لسا غير متحقق منها.** جمعناها من بحث آلي، وبنتحقق منها شوي شوي. لهيك السكل بيطلب من Claude يفتح الصفحة الرسمية قبل ما ينصح بأي برنامج.

## القروض

القائمة ما فيها قروض. أي برنامج دعمه قرض بيضل برّا لحد ما نتأكد من نوعه (بفايدة، أو قرض حسن، أو تمويل إسلامي) وصاحب المشروع يقرر فيه.

## ⚠️ تنبيه

الخِرِّيت أداة مساعدة، مش جهة رسمية. ما بنضمن القبول، ولازم تتأكد من كل معلومة من المصدر الرسمي. ومش استشارة مالية أو قانونية. التفاصيل بـ [NOTICE.md](NOTICE.md).

## ساهم

لقيت معلومة غلط؟ أو برنامج مش موجود؟ افتح Issue، أو شوف [CONTRIBUTING.md](CONTRIBUTING.md).

## كيف مبني

شوف [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md). الفكرة مأخوذة من أحسن ما شفناه بمشاريع شبيهة بكوريا (ir-search) واليابان (saita-kun وsubsidy-agent-skills) وألمانيا (Fördermittelkompass) وأمريكا (legends-grant)، وعدّلناها على وضعنا بالبلاد العربية.

---

<a id="english"></a>

## English

Khirreet (Arabic *al-khirrīt*, the desert guide who knows the hidden routes) helps founders in the Arab world find incubators, accelerators, grants, funds, competitions and founder visas, at home and abroad. It checks eligibility against each program's official page and helps write the application without inventing numbers.

The plugin has three skills. `find-programs` matches a project against the program list and sorts the results into apply now, apply after one step, needs checking, and not a fit, with the reason for each. `check-eligibility` goes through one program's criteria and quotes the official source for each. `prepare-application` drafts form answers around the program's own criteria, plus a pitch deck outline, a one-pager and interview prep.

Every Sunday a GitHub Actions job fetches each program page, compares it with the previous week and opens an issue listing changed pages, new dates and dead links. A page that fails to load once is not treated as closed; it is reported only after two failed weeks.

`data/programs.json` lists 307 programs. 23 are verified, 34 appeared in two independent sources, 19 need a second look, and 231 are unverified, so the skills tell Claude to open the official page before recommending any of them. Loan programs are left out until the owner has checked what kind of loan each one is.

Install in Claude Code with `/plugin marketplace add alhareth/khirreet`, then `/plugin install khirreet@khirreet`.

Khirreet is not affiliated with any program it lists, cannot guarantee acceptance, and is not financial or legal advice. MIT license.
