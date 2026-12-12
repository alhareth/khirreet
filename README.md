# الخِرِّيت · Khirreet

> **الخِرِّيت:** الدليل الماهر بالطرق. ورد في حديث الهجرة: «واستأجر رسول الله ﷺ وأبو بكر رجلاً من بني الدِّيل هادياً خِرِّيتاً».

الخِرِّيت إضافة لـClaude تدلّ روّاد الأعمال على برامج دعم المشاريع الناشئة في الدول العربية وخارجها: الحاضنات والمسرّعات والمنح والصناديق والمسابقات وتأشيرات روّاد الأعمال. ويبيّن للمستخدم أيضاً البرامج التي لا تناسبه وسبب ذلك. ثم يساعده في فحص الشروط وتجهيز طلب التقديم.

[English below](#english)

---

## ماذا يفعل

| المهارة | مثال على الطلب | ما تقوم به |
|---|---|---|
| **find-programs** | «أين أقدّم مشروعي؟» | تسأل عن المشروع، وتطابقه مع أكثر من 300 برنامج، ثم تقسّم النتائج إلى: 🟢 قدّم الآن · 🟡 بعد خطوة · ⚪ تحتاج تحققاً · 🔴 لا تناسبك، مع ذكر السبب |
| **check-eligibility** | «هل أنا مؤهل لهذا البرنامج؟» | تفحص الشروط شرطاً شرطاً من المصدر الرسمي (✓ △ ✗ ?)، وتعطي قائمة الوثائق المطلوبة والموعد |
| **prepare-application** | «ساعدني في كتابة الطلب» | تبني بنك إجابات واحداً للمشروع، وتكتب منه إجابات جاهزة للنسخ وفق معايير البرنامج (يقدّم المؤسس بنفسه، والأداة لا تملأ النماذج)، وتجهّز العرض التقديمي والصفحة الواحدة وخطة العمل، وتدرّب على المقابلة |

وتتكلم المهارات مع المستخدم بلهجته، سواء كتب بالعامية أو بالفصحى أو بالإنجليزية.

### الفحص الأسبوعي

كل يوم أحد يفتح GitHub Actions صفحات البرامج، ويقارنها بالأسبوع السابق، ثم يفتح Issue بما تغيّر: صفحات جديدة، ومواعيد ظهرت، وروابط توقفت.

## التثبيت

**في Claude Code:**

```
/plugin marketplace add alhareth/khirreet
/plugin install khirreet@khirreet
```

**في تطبيق Claude أو موقعه:** نزّل مجلد المهارة التي تريدها من `skills/` (مثل `skills/find-programs`)، واضغطه بصيغة zip، ثم ارفعه من Settings ← Capabilities ← Skills.

**في أي أداة تدعم Agent Skills:** انسخ مجلدات `skills/` إلى مجلد المهارات في الأداة.

## جرّبه

```
أريد التقديم بمشروعي على حاضنة. أنا في الأردن، والمشروع تطبيق للمزارعين، ولديّ نسخة أولية تعمل.
```

## حالة البيانات

| | العدد |
|---|---|
| البرامج | 305 (190 عربياً، و115 دولياً) |
| 🟢 متحقق منها | 41 |
| 🟡 وردت في أكثر من قائمة بحث | 33 |
| 🔍 تحتاج مراجعة | 37 |
| ⚪ لم يُتحقق منها | 194 |

البيانات في [`data/programs.json`](data/programs.json)، وبنيتها في [`data/schema.json`](data/schema.json).

جُمعت أغلب البرامج ببحث آلي، ونتحقق منها تدريجياً. لذلك تطلب المهارات من Claude أن يفتح الصفحة الرسمية لأي برنامج قبل أن يرشّحه.

## القروض

لا تضم القائمة أي قرض. يبقى كل برنامج يقدّم قرضاً خارج القائمة حتى يُعرف نوع القرض (بفائدة، أو قرض حسن، أو تمويل إسلامي) ويقرر صاحب المشروع فيه.

## تنبيه

الخِرِّيت أداة مساعدة، وليس جهة رسمية. لا يضمن القبول في أي برنامج، ولا يغني عن التأكد من كل معلومة في مصدرها الرسمي، ولا يقدّم استشارة مالية أو قانونية. وإذا كنت تمثّل برنامجاً مذكوراً فيه وتريد تصحيح معلوماته أو حذفه، فافتح Issue وسنتولى الأمر. التفاصيل في [NOTICE.md](NOTICE.md).

## المساهمة

إذا وجدت معلومة خاطئة أو برنامجاً ناقصاً، افتح Issue أو اقرأ [CONTRIBUTING.md](CONTRIBUTING.md).

## البنية

الشرح الكامل في [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md). استفدنا من مشاريع مشابهة في كوريا (ir-search) واليابان (saita-kun وsubsidy-agent-skills) وألمانيا (Fördermittelkompass) والولايات المتحدة (legends-grant)، وعدّلنا ما أخذناه ليناسب البلاد العربية.

---

<a id="english"></a>

## English

Khirreet (Arabic *al-khirrīt*, the desert guide who knows the hidden routes) helps founders in the Arab world find incubators, accelerators, grants, funds, competitions and founder visas, at home and abroad. It checks eligibility against each program's official page and helps write the application without inventing numbers.

The plugin has three skills. `find-programs` matches a project against the program list and sorts the results into apply now, apply after one step, needs checking, and not a fit, with the reason for each. `check-eligibility` goes through one program's criteria and quotes the official source for each. `prepare-application` keeps one answers file per project and drafts copy-ready answers from it around the program's own criteria (the founder submits; the plugin never fills in forms), plus a pitch deck outline, a one-pager and interview prep. The skills reply in whatever dialect or language the user writes in.

Every Sunday a GitHub Actions job fetches each program page, compares it with the previous week and opens an issue listing changed pages, new dates and dead links. A page that fails to load once is not treated as closed; it is reported only after two failed weeks.

`data/programs.json` lists 305 programs. 41 are verified, 33 appeared in more than one research list, 37 need a second look, and 194 are unverified, so the skills tell Claude to open the official page before recommending any of them. Loan programs are left out until the owner has checked what kind of loan each one is.

Install in Claude Code with `/plugin marketplace add alhareth/khirreet`, then `/plugin install khirreet@khirreet`.

Khirreet is not affiliated with any program it lists, cannot guarantee acceptance, and is not financial or legal advice. MIT license.
