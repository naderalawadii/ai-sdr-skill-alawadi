# AI SDR Skill

**An AI Sales Development Rep for Claude, ChatGPT and Gemini.** It learns your business, builds your ICP, and delivers qualified B2B leads to your CRM every working day.

[العربية](#العربية) · [English](#english)

---

<a name="العربية"></a>

<div dir="rtl">

## العربية

### إيه ده؟

Skill مفتوحة المصدر بتخلّي الـ AI Assistant بتاعك يشتغل كـ SDR: بياخد منك Brief عن شركتك، يبني الـ ICP، وبعدها كل يوم شغل يجيب Leads مؤهلة، يتأكد من بياناتها، يحطها في الـ CRM ويوزعها على فريق المبيعات.

### بتعمل إيه بالظبط؟

**مرة واحدة في الأول (Setup، حوالي ٢٠ لـ ٤٠ دقيقة):**

1. **Brief + Knowledge Base:** بتقرا موقعك وملفاتك الأول، وبعدين تسألك عن اللي ناقص بس: منتجاتك أو خدماتك، سابقة أعمالك، والـ Success Stories.
2. **Existing Client List:** بتحلل عملاءك الحاليين عشان تعرف أحسن عميل شكله إيه، وتحطهم في قائمة استبعاد عشان محدش منهم يتبعتله.
3. **نموذج الاستهداف:** ICP + DMU + Anti-ICP + Trigger Events + Intent Signals، وكل بند فيه مكتوب بطريقة تتقاس وتتراجع، وانت اللي بتوافق عليه.
4. **الأهداف والفريق:** عدد الـ Hot Leads والـ Warm Leads في الشهر، تعريف كل واحد فيهم عندك، أيام الشغل، وطريقة التوزيع على الـ Sales Team.
5. **الـ Tools:** بتشوف الـ Connectors والـ MCPs اللي عندك فعلاً، وتقترح أقل Stack يكمّل الناقص.
6. **الـ CRM:** بتربط الحقول، وتتأكد بـ Test Record واحد قدامك.
7. **Pilot ثم Schedule:** بتشغّل أول مرة قدامك على ٥ لـ ١٠ Leads، تعدّل على رأيك، وبعدها تعمل الجدولة اليومية.

**كل يوم شغل (من غير ما تتدخل):**

- تحسب المطلوب النهاردة من هدف الشهر واللي اتسلّم لحد دلوقتي.
- تدوّر على الشركات اللي عندها سبب تشتري *دلوقتي* (تمويل، توسع، تعيينات، مدير جديد...) وبعدها الشركات الشبيهة بأحسن عملاءك.
- تستبعد العملاء الحاليين والمكرر قبل ما تصرف أي Credit.
- تجيب صانع القرار الصح، وتتحقق من الإيميل.
- تدّي كل Lead درجة (Fit + Timing + Reach) وتصنفه Hot أو Warm.
- تكتب لكل Lead: ليه الشركة دي، ليه دلوقتي (بلينك المصدر)، وجملة افتتاحية مقترحة للـ Rep.
- تحطه في الـ CRM، توزعه على الفريق بالتساوي أو حسب القواعد بتاعتك، وتبعت تقرير يومي.

### التثبيت

**أسهل طريقة:** انسخ الرسالة دي وابعتها لـ Claude أو ChatGPT أو Gemini، وهو هيكمل:

</div>

```text
ثبّت وشغّل الـ AI SDR Skill من الـ repo ده:
https://github.com/naderalawadii/ai-sdr-skill-alawadi
اقرا ملف INSTALL.md واتبعه، وبعدين ابدأ معايا الـ Setup.
```

<div dir="rtl">

**أو يدوي:**

| المنصة | الطريقة |
|---|---|
| Claude Code | `/plugin marketplace add naderalawadii/ai-sdr-skill-alawadi` وبعدها `/plugin install ai-sdr@ai-sdr-skill` |
| Claude (الويب / Desktop / Cowork) | نزّل [`dist/ai-sdr.zip`](dist/ai-sdr.zip) وارفعه من صفحة الـ Skills في الإعدادات |
| ChatGPT | نزّل نفس الملف، وبعدين Skills ← Create ← Upload from your computer |
| Gemini | نزّل نفس الملف وارفعه من الـ Skills manager (من الويب) |
| Codex CLI / Gemini CLI / غيرهم | انسخ فولدر `skills/ai-sdr` لفولدر الـ skills بتاع الـ Agent |

أسماء القوايم بتتغير من وقت للتاني؛ لو مش لاقيها دوّر في الـ Help على "upload a skill". لو حسابك تبع شركة، ممكن الـ Admin يحتاج يفعّل رفع الـ Skills.

### محتاج إيه عشان تشتغل؟

الـ Skill نفسها مش داتا؛ هي "العقل" اللي بيشغّل الأدوات. محتاج على الأقل:

- **مصدر للشركات والأشخاص:** زي Apollo أو Lusha أو Hunter أو ContactOut أو Clay، أو Web Search للحجم الصغير.
- **أداة تحقق من الإيميلات:** زي Hunter Verifier أو NeverBounce.
- **CRM:** زي HubSpot أو Salesforce أو Pipedrive أو Zoho، أو حتى Google Sheet.

في الـ Setup هي بتشوف اللي متوصل عندك وتقولك الناقص.

### اللي لازم تعرفه قبل ما تبدأ

- **الـ Skill مجانية، الأدوات لأ دايماً.** أدوات الداتا ليها Free Tier وحدود Credits. الـ Skill بتحسب معاك الـ Credits المطلوبة لهدفك قبل ما تبدأ، وبتصرفها بحرص (الاستبعاد والتقييم الأول، والـ Reveal للـ Shortlist بس).
- **مفيش اختراع.** كل إيميل وكل Signal لازم يكون جاي من أداة أو صفحة اتقرت فعلاً، ومعاه مصدر. لو المطلوب ٦ ولقت ٤ بس يستاهلوا، هتسلّم ٤ وتقولك ليه.
- **مش بتبعت رسائل للعملاء.** شغلها يقف عند تسليم الـ Lead للـ Sales. الـ Outreach قرار منفصل.
- **الجودة بتتحسن بالـ Feedback.** فيه مراجعة أسبوعية بتشوف الـ Sales عملوا إيه في الـ Leads وتقترح تعديلات على الـ ICP، وانت اللي بتوافق.
- **هي مساعد قوي للفريق، مش بديل عن المراجعة البشرية.** خلّي حد يبص على التقرير اليومي، خصوصاً أول أسبوعين.
- **الخصوصية:** بيانات عملاءك بتتخزن في الـ Workspace بتاعك انت (فولدر أو Drive أو الـ CRM)، مش في الـ repo ده. وراجع قوانين التواصل في السوق اللي بتستهدفه (`references/compliance.md`).

### جرّبها من غير أي أدوات

</div>

```bash
python skills/ai-sdr/scripts/sdr.py init -w ./sdr-workspace
# في sdr-workspace/config.json: خلّي "_template": false وضيف اسم Rep واحد في "team"
python skills/ai-sdr/scripts/sdr.py pipeline -w ./sdr-workspace \
    --in examples/sample-candidates.json --date 2026-03-10 --ignore-quota
```

<div dir="rtl">

شوف [`examples/README.md`](examples/README.md) للنتيجة المتوقعة.

</div>

---

<a name="english"></a>

## English

### What it is

An open-source [Agent Skill](https://agentskills.io) that turns your AI assistant into a Sales Development Rep. You give it a brief about your company; it builds your targeting model, then on every working day it finds qualified leads, verifies their details, writes them to your CRM and splits them across your sales team.

### What it does

**Once, in setup (20 to 40 minutes of your attention):**

1. **Brief and knowledge base.** It reads your website and files first, then asks only for what is missing: offers, track record, success stories.
2. **Existing client list.** It studies your current clients to learn what a great customer looks like, and adds them to an exclusion list so none of them is ever prospected.
3. **Targeting model.** ICP, DMU, Anti-ICP, trigger events and intent signals, each written so it can be checked against real data. You approve it.
4. **Goals and team.** Monthly Hot and Warm lead targets, what each tier means for you, working days, and how leads are split across reps.
5. **Tools.** It looks at the connectors and MCP servers you already have and recommends the smallest stack that fills the gaps.
6. **CRM.** It maps the fields and proves the connection with one test record.
7. **Pilot, then schedule.** A first run of five to ten leads with you watching, adjustments from your feedback, then the daily schedule.

**Every working day, unattended:**

- Works out today's target from the monthly goal and what has been delivered.
- Looks first for companies with a reason to buy *now* (funding, expansion, hiring, a new executive), then for lookalikes of your best clients.
- Removes existing clients and duplicates before spending any credits.
- Finds the right decision maker and verifies the email.
- Scores each lead (fit + timing + reach) and tiers it Hot or Warm.
- Writes the handoff: why this company, why now (with the source link), and a suggested opening line for the rep.
- Creates the lead in the CRM, assigns an owner by your rules, and sends a daily report.

### Install

**Easiest:** paste this to Claude, ChatGPT or Gemini and let it do the rest:

```text
Install and run the AI SDR skill from this repo:
https://github.com/naderalawadii/ai-sdr-skill-alawadi
Read INSTALL.md and follow it, then start the setup with me.
```

**Or manually:**

| Platform | How |
|---|---|
| Claude Code | `/plugin marketplace add naderalawadii/ai-sdr-skill-alawadi` then `/plugin install ai-sdr@ai-sdr-skill` |
| Claude (web, desktop, Cowork) | Download [`dist/ai-sdr.zip`](dist/ai-sdr.zip) and upload it on the Skills page in settings |
| ChatGPT | Download the same file, then Skills → Create → Upload from your computer |
| Gemini | Download the same file and upload it in the skills manager (web) |
| Codex CLI, Gemini CLI and others | Copy the `skills/ai-sdr` folder into the agent's skills directory |

Menu names change over time; if you cannot find the page, search the product's help for "upload a skill". On a company account, an admin may need to allow skill uploads.

### What you need

The skill is not a database. It is the brain that drives your tools. You need at least:

- **A source of companies and people:** Apollo, Lusha, Hunter, ContactOut, Clay or similar, or plain web search for low volume.
- **An email verifier:** Hunter Verifier, NeverBounce or similar.
- **A CRM:** HubSpot, Salesforce, Pipedrive, Zoho, or a Google Sheet.

During setup the skill checks what you have connected and tells you what is missing.

### What to know before you start

- **The skill is free; the tools are not always.** Data tools have free tiers and credit limits. The skill does the credit arithmetic for your goals before it starts, and spends carefully: exclusions and scoring first, paid reveals only for the shortlist.
- **Nothing is invented.** Every email and every signal must come from a tool result or a page that was actually read, with a source. If the target is six and four qualify, you get four and an explanation.
- **It does not message prospects.** Its job ends when a lead reaches your sales team. Outreach is a separate decision.
- **Quality improves with feedback.** A weekly review reads what sales did with the leads and proposes changes to the ICP for you to approve.
- **It supports your team; it does not replace human review.** Have someone read the daily report, especially in the first two weeks.
- **Privacy.** Your client list and leads live in your own workspace (a folder, a drive or your CRM), never in this repository. Check the outreach rules for the markets you target; see [`compliance.md`](skills/ai-sdr/references/compliance.md).

### How it is built

```
skills/ai-sdr/
├── SKILL.md                    entry point: modes, ground rules, the seven setup steps
├── references/
│   ├── setup-interview.md      what to ask, and how to ask less
│   ├── targeting-model.md      ICP, DMU, Anti-ICP, triggers, intent signals
│   ├── tool-stack.md           picking tools, the enrichment waterfall, credit math
│   ├── crm-and-routing.md      CRM write rules, handoff notes, lead distribution
│   ├── daily-run.md            the unattended run, step by step
│   ├── scoring.md              the data contract and scoring rules
│   ├── scheduling.md           pilot, scheduled prompt, per-platform scheduling
│   ├── review-and-tuning.md    weekly and monthly feedback loop
│   └── compliance.md           data and outreach guardrails
├── scripts/sdr.py              quota, dedupe, scoring, routing, ledger, report
└── assets/templates/           workspace files: profile, ICP, config, exclusions, ledger
```

`scripts/sdr.py` handles the parts that must give the same answer every day (how many leads are due, what is a duplicate, what counts as Hot, who gets which lead). It uses only the Python standard library.

### Try the scripts without any tools

```bash
python skills/ai-sdr/scripts/sdr.py init -w ./sdr-workspace
# In sdr-workspace/config.json: set "_template": false and add one rep under "team"
python skills/ai-sdr/scripts/sdr.py pipeline -w ./sdr-workspace \
    --in examples/sample-candidates.json --date 2026-03-10 --ignore-quota
```

See [`examples/README.md`](examples/README.md) for the expected result.

### Development

```bash
python -m unittest discover -s tests   # run the tests
python tools/package.py                # rebuild dist/ai-sdr.zip
```

### License

[MIT](LICENSE)
