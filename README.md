# وداعاً للـ SDR · Goodbye, SDR

**AI SDR Skill:** an open-source skill that turns Claude, ChatGPT, Gemini or any LLM into your Sales Development Rep. It learns your business, builds your ICP, and puts qualified leads in your CRM every working day.

[العربية](#العربية) · [English](#english) · [دليل التثبيت](docs/install-guide-ar.md) · [Install guide](docs/install-guide-en.md)

---

<a name="العربية"></a>

<div dir="rtl">

## العربية

### وداعاً للـ Sales Development Representative (SDR)

دلوقتي انت مبقتش محتاج تـ Hire شخص يكون مسئول إنه يجيب ليك Qualified Leads، ومرة يقولك الـ Credits خلصت، ومرة يقولك تعبان، ومرة يقولك مفيش Leads أقدر أجيبها، ومرة يقولك الـ Contacts غلط، أو صانع القرار مش لاقي إيميله، أو مش Active على LinkedIn فمش عارف يجيب معلوماته.

كل ده دلوقتي، وبشكل مجاني، بتعمله Skill واحدة.

**هتاخد منك:**

- Brief و Knowledge Base عن شركتك ومنتجاتها أو خدماتها
- سابقة أعمالك والـ Success Stories اللي عملتها قبل كده
- الـ Existing Client List بتاعتك

**هتبني ليك:**

> ICP + DMU + Anti-ICP + Trigger Events + Intent Signals

**وبمجرد ما:**

1. تحط ليها أهدافك الشهرية من الـ Hot Leads والـ Warm Leads
2. تربطها بالـ Tools والـ Connectors والـ MCPs اللي بتقترحها عليك
3. تربطها بالـ CRM بتاعك

هتبدأ تعمل جدولة للـ Task كل يوم: تجيب ليك الـ Leads اللي محتاجها وتوزعها على الـ Sales Team. من غير مرتب بيتدفع على 70% أعذار و 30% شغل.

**ماعليك إلا إنك تجاوب على أسئلتها فقط.**

---

### الأعذار اللي خلصت

| العذر | الـ Skill بتعمل إيه |
|---|---|
| "الـ Credits خلصت" | بتفلتر وتستبعد ببلاش الأول، وتصرف الـ Credits على الـ Shortlist بس. بتتأكد إن الشخص مش متكرر ولا على قائمة الاستبعاد *قبل* ما تدفع فيه. ولو Tool خلصت بتنقل على اللي بعدها، وبتقولك الرصيد في تقرير كل يوم. |
| "تعبان النهاردة" | شغالة كل يوم شغل في ميعادها، بنفس القواعد وبنفس المستوى. |
| "مفيش Leads أقدر أجيبها" | بتدوّر الأول على الشركات اللي عندها سبب تشتري *دلوقتي* (تمويل، توسع، مدير جديد، تعيينات)، وبتغيّر زاوية البحث كل يوم. ولو السوق فعلاً ناشف، بتقولك بالأرقام إيه اللي واقف. |
| "الـ Contacts غلط" | ولا إيميل بيتألف. كل معلومة جاية من Tool أو صفحة اتقرت فعلاً، والإيميل بيتعمله Verify. وقبل التسليم فيه Audit بيرفض أي Lead ناقص دليل. |
| "صانع القرار مش لاقي إيميله" | بتجرب أكتر من Tool بالترتيب (Waterfall). ولو فعلاً مش موجود، بتقولك كده وبتسلمه Warm بالـ LinkedIn بتاعه، ومابتخترعش. |
| "مش Active على LinkedIn" | مش معتمدة على LinkedIn أصلاً: أخبار، مواقع الشركات، إعلانات الوظائف، قوايم المعارض، والـ Data Tools. |
| "ده عميل عندنا أصلاً!" | العملاء الحاليين، الـ Open Deals، المنافسين، وأي حد قال ماتكلمونيش: كلهم بيتشالوا قبل أي حاجة تانية. |
| "بعتلك نفس الـ Lead تاني" | فيه Ledger بيفتكر كل Lead اتسلّم وكل شركة اترفضت، فمفيش تكرار. |

### بتشتغل إزاي؟

**مرة واحدة في الأول (Setup: ٧ خطوات، حوالي ٢٠ لـ ٤٠ دقيقة من وقتك):**

1. **Brief + Knowledge Base:** بتقرا موقعك وملفاتك الأول، وتسألك عن الناقص بس.
2. **Existing Client List:** بتعرف منها أحسن عميل شكله إيه، وبتحولها لقائمة استبعاد.
3. **نموذج الاستهداف:** ICP + DMU + Anti-ICP + Trigger Events + Intent Signals، وتعريف الـ Hot والـ Warm عندك. كل بند فيه يتقاس، وانت اللي بتوافق عليه.
4. **الأهداف والفريق:** كام Hot وكام Warm في الشهر، أيام الشغل، وطريقة التوزيع.
5. **الـ Tools:** بتشوف المتوصل عندك فعلاً وتقترح أقل Stack يكمّل الناقص.
6. **الـ CRM:** بتربط الحقول وتثبتها بـ Test Record قدامك. مفيش CRM؟ بتشتغل على Sheet.
7. **Pilot ثم Schedule:** أول تشغيل قدامك على ٥ لـ ١٠ Leads، تعدّل على رأيك، وبعدها الجدولة.

**كل يوم شغل (وانت مش موجود):**

</div>

```text
تحسب المطلوب النهاردة  →  تدوّر على الشركات (الـ Triggers الأول)
→  تستبعد العملاء والمكرر  →  تجيب صانع القرار  →  Verify للإيميل
→  Score: Fit + Timing + Reach  →  Hot / Warm
→  تكتب "ليه دلوقتي" + جملة افتتاحية للـ Rep  →  Audit
→  الـ CRM + التوزيع على الفريق  →  تقرير يومي
```

<div dir="rtl">

### التثبيت

انسخ الرسالة دي وابعتها لـ Claude أو ChatGPT أو Gemini، وهو هيكمل:

</div>

```text
ثبّت وشغّل الـ AI SDR Skill من الـ repo ده:
https://github.com/naderalawadii/ai-sdr-skill-alawadi
اقرا ملف INSTALL.md واتبعه، وبعدين ابدأ معايا الـ Setup.
```

<div dir="rtl">

مانفعش؟ أو بتستخدم LLM تاني؟ **[دليل التثبيت خطوة بخطوة لأي LLM](docs/install-guide-ar.md).**

| عندك إيه | تستخدم إيه |
|---|---|
| Claude / ChatGPT / Gemini | ارفع [`dist/ai-sdr.zip`](dist/ai-sdr.zip) من صفحة الـ Skills |
| Claude Code | `/plugin marketplace add naderalawadii/ai-sdr-skill-alawadi` ثم `/plugin install ai-sdr@ai-sdr-skill` |
| Codex / Gemini CLI / Cursor / Copilot | `npx skills add naderalawadii/ai-sdr-skill-alawadi` |
| أي LLM تاني (Grok, Perplexity, DeepSeek, Model محلي...) | الـ Skill كلها في ملف واحد: [`dist/ai-sdr-prompt.md`](dist/ai-sdr-prompt.md) |

### هتحتاج إيه؟

- **AI Assistant** بيدعم الـ Connectors أو الـ MCPs والمهام المجدولة، عشان الـ Autopilot الكامل. من غيرهم الـ Skill بتعمل الـ Setup والـ ICP وتقيّم أي List تديهالها.
- **مصدر داتا** واحد على الأقل: Apollo أو Lusha أو Hunter أو ContactOut أو Clay، أو Web Search لو مفيش ميزانية.
- **CRM:** HubSpot أو Salesforce أو Pipedrive أو Zoho. أو Google Sheet.

### الكلام الصريح

عشان الـ Skill دي معمولة تجيب Leads بجد، مش أرقام:

- **الـ Skill مجانية.** الـ Data Tools اللي بتتوصل بيها ليها Free Tiers و Credits بتاعتها، والـ Skill بتحسبلك في الـ Setup هدفك محتاج كام Credit قبل ما توافق عليه.
- **مش هتكمّل العدد بأي كلام.** لو الهدف ٦ واتأهل ٤، هتسلّم ٤ وتقولك الباقي وقف على إيه. Rep يفتح ٣ Leads وحشين ورا بعض مش هيفتح الرابع.
- **مابتبعتش رسايل للعملاء.** بتسلّم الـ Lead جاهز للـ Sales Team بتاعك، وهم اللي يكلموه ويقفلوا.
- **بتتحسن بالـ Feedback.** كل أسبوع بتراجع الـ Leads اللي اتسلّمت حصل فيها إيه، وتقترح تعديل الـ ICP، وانت اللي بتوافق.
- **بياناتك عندك.** الـ Workspace (الـ ICP وقائمة العملاء والـ Ledger) بيتحفظ عندك انت، مش في الـ repo ده.

### جرّبها في دقيقة من غير أي Tools

</div>

```bash
git clone https://github.com/naderalawadii/ai-sdr-skill-alawadi.git && cd ai-sdr-skill-alawadi
python skills/ai-sdr/scripts/sdr.py init -w ./sdr-workspace
# في sdr-workspace/config.json: خلّي "_template": false وحط اسم Rep واحد تحت "team"
python skills/ai-sdr/scripts/sdr.py pipeline -w ./sdr-workspace \
    --in examples/sample-candidates.json --date 2026-03-10 --ignore-quota
```

<div dir="rtl">

هتشوف ٤ شركات تجريبية: واحدة Hot، اتنين Warm (واحدة منهم عندها خبر تمويل من غير مصدر فماخدش ولا نقطة)، وواحدة اترفضت بالـ Anti-ICP. التفاصيل في [`examples/`](examples/README.md).

### تابعني

قنواتي:

[YouTube](https://www.youtube.com/@naderalawadiofficial) · [Facebook](https://www.facebook.com/share/1HJVmhhFjQ/) · [Instagram](https://www.instagram.com/nader.alawadi.sales) · [LinkedIn](https://www.linkedin.com/in/al-awadii) · [TikTok](https://www.tiktok.com/@naderalawadi.saleswithai)

</div>

---

<a name="english"></a>

## English

### Goodbye, Sales Development Rep

You no longer need to hire someone whose job is to bring you qualified leads, and who one day says the credits ran out, the next day is tired, then there are no leads to find, then the contacts are wrong, or the decision maker's email can't be found, or they're not active on LinkedIn.

All of that is now done, for free, by one skill.

**It takes from you:**

- A brief and knowledge base about your company and what it sells
- Your track record and success stories
- Your existing client list

**It builds for you:**

> ICP + DMU + Anti-ICP + Trigger Events + Intent Signals

**And once you:**

1. set your monthly Hot and Warm lead goals,
2. connect the tools, connectors and MCP servers it recommends,
3. connect your CRM,

it schedules itself to run every day: it finds the leads you need and distributes them to your sales team. No salary paid for 70% excuses and 30% work.

**All you do is answer its questions.**

### The excuses that are over

| The excuse | What the skill does |
|---|---|
| "The credits ran out" | Filters and removes for free first and spends credits only on the shortlist. It checks a person is not a duplicate or excluded *before* paying for them. When one tool runs dry it moves to the next, and every daily report shows the balance. |
| "I'm tired today" | Runs every working day at the same time, by the same rules. |
| "There are no leads" | Looks first for companies with a reason to buy *now* (funding, expansion, a new executive, hiring) and changes the search angle daily. If the market really is thin, it tells you why, with numbers. |
| "The contacts are wrong" | No email is ever constructed. Every field comes from a tool result or a page it actually read, emails are verified, and an audit rejects any lead missing evidence before delivery. |
| "Can't find the decision maker's email" | Tries several tools in order (a waterfall). If it truly isn't there, it says so and delivers the lead as Warm with a LinkedIn route. It does not make one up. |
| "They're not active on LinkedIn" | It doesn't depend on LinkedIn: news, company sites, job ads, exhibitor lists and data tools. |
| "That's already a client!" | Clients, open deals, competitors and do-not-contact entries are removed before anything else. |
| "You sent me this lead before" | A ledger remembers every lead delivered and every company rejected. |

### How it works

**Once (setup: seven steps, 20 to 40 minutes of your attention):** brief and knowledge base → existing clients and exclusions → targeting model you approve → goals and team → tools → CRM (or a sheet) → a pilot you watch, then the schedule.

**Every working day (unattended):**

```text
today's quota  →  source companies (triggers first)  →  drop clients and duplicates
→  find the decision maker  →  verify the email  →  score: fit + timing + reach
→  Hot / Warm  →  write "why now" + an opener for the rep  →  audit
→  CRM + split across the team  →  daily report
```

### Install

Send this to Claude, ChatGPT or Gemini:

```text
Install and run the AI SDR skill from this repo:
https://github.com/naderalawadii/ai-sdr-skill-alawadi
Read INSTALL.md and follow it, then start the setup with me.
```

Didn't work, or using another LLM? **[Step-by-step install guide for any LLM](docs/install-guide-en.md).**

| You have | Use |
|---|---|
| Claude / ChatGPT / Gemini | Upload [`dist/ai-sdr.zip`](dist/ai-sdr.zip) on the Skills page |
| Claude Code | `/plugin marketplace add naderalawadii/ai-sdr-skill-alawadi` then `/plugin install ai-sdr@ai-sdr-skill` |
| Codex / Gemini CLI / Cursor / Copilot | `npx skills add naderalawadii/ai-sdr-skill-alawadi` |
| Any other LLM (Grok, Perplexity, DeepSeek, a local model...) | The whole skill in one file: [`dist/ai-sdr-prompt.md`](dist/ai-sdr-prompt.md) |

### What you need

- **An AI assistant** with connectors or MCP servers and scheduled tasks, for full autopilot. Without them the skill still runs the setup, builds the ICP and scores any list you give it.
- **At least one data source:** Apollo, Lusha, Hunter, ContactOut or Clay, or web search if there is no budget.
- **A CRM:** HubSpot, Salesforce, Pipedrive or Zoho. Or a Google Sheet.

### Straight talk

This skill is built to produce real leads, not numbers:

- **The skill is free.** The data tools it connects to have their own free tiers and credits, and setup works out how many credits your goal needs before you commit to it.
- **It will not pad the count.** If the target is six and four qualify, it delivers four and says what blocked the rest. A rep who opens three bad leads in a row stops opening them.
- **It does not message prospects.** It hands a ready lead to your sales team; they make the contact and close.
- **It improves with feedback.** Each week it reads what happened to the delivered leads and proposes ICP changes for you to approve.
- **Your data stays with you.** The workspace (ICP, client list, ledger) is stored on your side, never in this repository.

### Try it in a minute, no tools needed

```bash
git clone https://github.com/naderalawadii/ai-sdr-skill-alawadi.git && cd ai-sdr-skill-alawadi
python skills/ai-sdr/scripts/sdr.py init -w ./sdr-workspace
# In sdr-workspace/config.json: set "_template": false and name one rep under "team"
python skills/ai-sdr/scripts/sdr.py pipeline -w ./sdr-workspace \
    --in examples/sample-candidates.json --date 2026-03-10 --ignore-quota
```

Four made-up companies: one Hot, two Warm (one has funding news with no source, so it earns nothing for it) and one rejected by an Anti-ICP rule. See [`examples/`](examples/README.md).

### Follow me

My channels:

[YouTube](https://www.youtube.com/@naderalawadiofficial) · [Facebook](https://www.facebook.com/share/1HJVmhhFjQ/) · [Instagram](https://www.instagram.com/nader.alawadi.sales) · [LinkedIn](https://www.linkedin.com/in/al-awadii) · [TikTok](https://www.tiktok.com/@naderalawadi.saleswithai)

---

## What's in the repo

```text
skills/ai-sdr/
  SKILL.md                 the skill: ground rules, setup, daily run
  references/              ten guides the skill opens when it needs them
    setup-interview.md     what to ask, and how
    targeting-model.md     ICP, DMU, Anti-ICP, triggers, intent signals
    tool-stack.md          choosing tools, the enrichment waterfall, credit maths
    crm-and-routing.md     CRM writes, the handoff note, splitting leads
    scheduling.md          the pilot and the daily schedule
    daily-run.md           the unattended run, step by step
    search-recipes.md      trigger queries in English and Arabic
    scoring.md             the data format and every scoring rule
    review-and-tuning.md   learning from what sales did with the leads
    compliance.md          privacy and outreach rules by market
  scripts/sdr.py           quota, dedupe, scoring, precheck, routing, audit, ledger, report, stats
  assets/templates/        workspace templates
dist/ai-sdr.zip            the skill, ready to upload
dist/ai-sdr-prompt.md      the skill as one file, for any LLM
docs/                      install guides (Arabic and English)
examples/                  sample data to try the scripts
tests/                     tests for the script and the packages
INSTALL.md                 instructions an AI assistant follows to install the skill
```

## Development

```bash
python -m unittest discover -s tests   # run the tests
python tools/package.py                # rebuild dist/ after any change under skills/ai-sdr/
```

`sdr.py` uses only the Python standard library (3.8+) and makes no network calls.

## License

[MIT](LICENSE). Use it, change it, ship it.
