<div dir="rtl">

# دليل التثبيت: شغّل الـ AI SDR على أي LLM

[English version](install-guide-en.md)

الدليل ده هيخليك تثبّت الـ Skill على أي AI Assistant بتستخدمه، حتى لو مابيدعمش الـ Skills أصلاً. اختار المنصة بتاعتك من تحت، ونفّذ الخطوات.

## قبل أي حاجة: الـ LLM بتاعك يقدر يعمل إيه؟

الـ Skill هي "العقل". اللي بيحدد هي هتعمل قد إيه هو الأدوات المتوصلة بالـ Assistant:

| المستوى | الـ Assistant عنده إيه | الـ Skill هتعمل إيه |
|---|---|---|
| 1 | Chat بس | الـ Setup كامل: الـ Brief، الـ ICP، الـ DMU، الـ Anti-ICP، الـ Triggers، وتقييم أي List تديهاله |
| 2 | Chat + Web Search | كل اللي فوق + يدوّر على شركات و Signals ويجيبلك Leads بمصادرها (بحجم صغير) |
| 3 | Connectors / MCPs + جدولة | الـ Autopilot الكامل: Leads كل يوم في الـ CRM ومتوزعة على الفريق |

عشان توصل للمستوى 3 استخدم Claude أو ChatGPT أو Gemini أو أي Agent بيدعم الـ Connectors.

## الملفين اللي هتحتاجهم

| الملف | بتستخدمه إمتى |
|---|---|
| [`ai-sdr.zip`](../dist/ai-sdr.zip) | أي منصة فيها صفحة Skills (Claude, ChatGPT, Gemini) |
| [`ai-sdr-prompt.md`](../dist/ai-sdr-prompt.md) | أي LLM تاني: الـ Skill كلها في ملف واحد |

للتحميل: افتح الملف على GitHub ودوس زرار **Download raw file**.

---

## الطريقة السريعة (جرّبها الأول)

ابعت الرسالة دي للـ Assistant بتاعك. لو يقدر يفتح لينكات هيكمل لوحده:

</div>

```text
ثبّت وشغّل الـ AI SDR Skill من الـ repo ده:
https://github.com/naderalawadii/ai-sdr-skill-alawadi
اقرا ملف INSTALL.md واتبعه، وبعدين ابدأ معايا الـ Setup.
```

<div dir="rtl">

لو قالك إنه مش قادر يفتح اللينك أو يثبّت، كمّل بالطريقة اليدوية بتاعة منصتك.

---

## Claude (الويب، Desktop، والموبايل)

1. نزّل `ai-sdr.zip`.
2. من القايمة الجانبية افتح **Customize** وبعدها **Skills**. (في النسخ الأقدم: **Settings** ثم **Capabilities**.)
3. دوس **+** ثم **Create skill** ثم **Upload a skill**، واختار ملف الـ zip زي ما هو من غير ما تفكّه.
4. اتأكد إن **Code execution and file creation** مفعّل من **Settings** ثم **Capabilities**، عشان الـ Script يشتغل.
5. افتح Chat جديد واكتب: `شغّل الـ AI SDR وابدأ الـ Setup`.

الرفع بيتعمل من الويب أو الـ Desktop، وبعدها الـ Skill بتبقى متاحة في حسابك.

## Claude Code

</div>

```text
/plugin marketplace add naderalawadii/ai-sdr-skill-alawadi
/plugin install ai-sdr@ai-sdr-skill
```

<div dir="rtl">

أو من غير Plugins:

</div>

```bash
git clone https://github.com/naderalawadii/ai-sdr-skill-alawadi.git
mkdir -p ~/.claude/skills && cp -r ai-sdr-skill-alawadi/skills/ai-sdr ~/.claude/skills/
```

<div dir="rtl">

## Claude Cowork

نفس خطوات Claude: ارفع `ai-sdr.zip` من صفحة الـ Skills، أو اطلب منه يثبّت الـ Plugin من الـ repo.

## ChatGPT

1. نزّل `ai-sdr.zip`.
2. افتح **Skills** ثم **Create** ثم **Upload from your computer**، واختار الملف.
3. استنى الفحص يخلص (ثواني)، وبعدين افتح Chat جديد واكتب: `Use the ai-sdr skill and start the setup`.

لو صفحة الـ Skills مش ظاهرة في حسابك: اعمل **Project** جديد، ارفع فيه `ai-sdr-prompt.md` كملف، وحط في الـ Instructions:

</div>

```text
You are my AI SDR. Read ai-sdr-prompt.md first and follow it exactly. Reply in my language.
```

<div dir="rtl">

## Gemini

1. نزّل `ai-sdr.zip`.
2. من الويب (مش الموبايل) افتح **Settings** ثم **Skills manager**، وارفع الملف.
3. افتح Chat جديد واطلب منه يشغّل الـ AI SDR.

لو الـ Skills مش متاحة عندك: اعمل **Gem** جديد، ارفع `ai-sdr-prompt.md` في الـ Knowledge، وحط نفس جملة الـ Instructions اللي فوق.

## الـ Coding Agents (Codex CLI، Gemini CLI، Cursor، VS Code Copilot وغيرهم)

أسهل طريقة لأي Agent بيدعم الـ Agent Skills:

</div>

```bash
npx skills add naderalawadii/ai-sdr-skill-alawadi
```

<div dir="rtl">

أو انسخ فولدر `skills/ai-sdr` بإيدك لفولدر الـ Skills بتاع الـ Agent:

| الـ Agent | الفولدر المعتاد |
|---|---|
| Codex CLI | `~/.codex/skills/` |
| Gemini CLI | `~/.gemini/skills/` (أو `gemini skills install`) |
| Cursor | `.cursor/skills/` جوه المشروع |
| VS Code Copilot | `.github/skills/` جوه المشروع أو `~/.copilot/skills/` |

الأماكن دي بتتغير مع التحديثات؛ لو الـ Skill ماظهرتش راجع الـ Docs بتاعة الـ Agent.

## أي LLM تاني (Grok، Perplexity، DeepSeek، Copilot، Le Chat، Models محلية...)

مفيش Skills؟ مفيش مشكلة. الـ Skill كلها موجودة في ملف واحد:

1. نزّل `ai-sdr-prompt.md`.
2. ارفعه كـ Attachment في أول رسالة، أو حطه في الـ System Prompt / Custom Instructions / Knowledge.
3. ابعت معاه:

</div>

```text
اقرا الملف المرفق ai-sdr-prompt.md كله، واشتغل بيه كـ AI SDR ليا. ابدأ الـ Setup من الخطوة 1.
```

<div dir="rtl">

- **Models محلية (Ollama، LM Studio):** حط محتوى الملف في الـ System Prompt. الملف حوالي 30 ألف Token، فاختار Model الـ Context بتاعه 64K على الأقل.
- **عن طريق الـ API:** ابعت محتوى الملف في الـ `system` message.
- **من غير Web Search:** هيعمل الـ Setup والـ ICP ويقيّم أي List تديهاله، بس مش هيقدر يدوّر على Leads جديدة لوحده.

---

## بعد التثبيت: ٣ خطوات وتبقى شغال

1. **وصّل أدواتك** من صفحة الـ Connectors أو الـ MCPs: مصدر داتا (Apollo أو Lusha أو Hunter أو ContactOut أو Clay)، والـ CRM بتاعك (HubSpot أو Salesforce أو Pipedrive أو Zoho، أو Google Sheet).
2. **ابدأ الـ Setup:** اكتب `شغّل الـ AI SDR` وجاوب على أسئلته. جهّز لينك موقعك، أي Deck أو Case Studies، وقائمة عملاءك الحاليين.
3. **سيبه يعمل الجدولة** بعد أول Pilot. من بعدها الـ Leads هتوصلك كل يوم شغل.

## لو حاجة وقفت

| المشكلة | الحل |
|---|---|
| الـ Skill مش بتشتغل لوحدها | اكتب اسمها صريح: `استخدم الـ ai-sdr skill` |
| رفع الـ zip بيفشل | ارفع الملف زي ما نزل من غير ما تفكّه أو تغيّر اسمه. لو مكمّل يفشل جرّب من متصفح تاني |
| صفحة الـ Skills مش موجودة | حسابك تبع شركة والـ Admin قافلها، أو الخطة مابتدعمهاش. استخدم طريقة `ai-sdr-prompt.md` |
| بيقولك مش قادر يشغّل Python | فعّل الـ Code execution. لو مش متاح، الـ Skill هتحسب الـ Scoring يدوي وتقولك |
| الـ Run المجدول مش شايف الأدوات | وانت بتعمل الجدولة اختار الـ Connectors اللي الـ Task محتاجها |
| الـ Leads بتتكرر | الـ Workspace مش محفوظ في مكان ثابت. اطلب منه ينقله لفولدر دايم أو Drive |
| الـ Assistant مش لاقي Leads | مفيش مصدر داتا متوصل، أو الـ Credits خلصت. اسأله: `إيه الأدوات المتوصلة وإيه الناقص؟` |

## التحديث والحذف

- **التحديث:** نزّل `ai-sdr.zip` الجديد وارفعه مكان القديم. في Claude Code: `claude plugin marketplace update ai-sdr-skill` وبعدها `claude plugin update ai-sdr@ai-sdr-skill`. بياناتك في الـ Workspace مش بتتأثر.
- **الحذف:** امسح الـ Skill من صفحة الـ Skills. الـ Workspace بتاعك (الـ ICP والـ Ledger) بيفضل عندك.

</div>
