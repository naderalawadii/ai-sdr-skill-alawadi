# Setup interview

How to collect the brief and the knowledge base without wearing the user out.

## Contents
- How to run the interview
- Step 1: brief and knowledge base
- Step 2: existing clients and exclusions
- Step 4: goals, tier definitions and team
- When the user does not know

## How to run the interview

The user is usually a founder or sales lead with little time. They would
rather correct a draft than answer a questionnaire.

- **Read first, ask second.** Open the website (home, product, pricing,
  customers, case studies, careers), any uploaded files, and the CRM if it is
  connected. Draft what you can. Ask only for what the material does not
  answer or where it conflicts.
- **Ask in small batches.** Three to five questions at a time, grouped by
  topic. If the assistant has a multiple-choice question tool, use it for
  closed questions; ask open ones in plain text.
- **Offer your best guess.** "From your site it looks like you sell mostly to
  logistics companies with 50 to 500 staff in Egypt and KSA. Right?" is faster
  to answer than "Who are your customers?".
- **Accept any format.** Voice-note transcripts, a pasted WhatsApp thread, a
  PDF deck and a messy spreadsheet are all fine inputs.
- **Write as you go.** Update the workspace after each batch so nothing is
  lost if the conversation ends.
- **Mark assumptions.** Anything inferred rather than confirmed is written
  with "(assumed)" so it can be found and checked later.

## Step 1: brief and knowledge base

Goal: a `company-profile.md` good enough that a new rep could read it and
explain the company to a prospect.

Collect, in roughly this order of importance:

**The offer**
- What do you sell, to whom, and what problem does it remove?
- Which offer do you most want new customers for right now? (Prospect for
  that one first; do not spread across the whole catalogue.)
- Typical deal size, contract length, and how long a sale takes.
- Which markets and languages can you actually serve today?

**Proof**
- Two to five success stories: who the client was (type and size if the name
  is confidential), where they started, what you did, the measurable result,
  how long it took.
- Numbers you are allowed to quote, and client names you may or may not
  mention.

**The buying moment**
- Think of your last three wins. What had just happened at the client that
  made them buy? (These answers become trigger events.)
- What do buyers say the problem feels like, in their own words?
- Who was in the room, who signed, and who tried to block it? (This becomes
  the DMU.)

**The misses**
- Which customers turned out to be bad ones, and what did they have in
  common? (This becomes the Anti-ICP.)
- Why do deals stall or get lost? To whom?
- Competitors and the alternatives buyers consider, including "do nothing"
  and "build it in-house".

**Voice**
- How do your reps talk to prospects: formal or casual, Arabic or English?
- Claims or words to avoid.

## Step 2: existing clients and exclusions

Ask for the client list in whatever form exists: a CRM export, a spreadsheet,
an invoicing export, or names pasted into the chat. For each client the useful
fields are company name, website or domain, industry, size, country, what they
bought, when, and how much. Take what exists and fill gaps from public sources.

Then:

1. **Find the best customers.** Ask which five to ten they would clone.
   "Best" should mean something concrete: revenue, retention, fast to close,
   easy to serve, or sends referrals. If revenue data exists, rank by it and
   check the ranking with the user.
2. **Look for what the best ones share** that the others do not: industry,
   size, location, business model, tech in use, growth stage, how they found
   you. Patterns from fewer than about ten clients are hypotheses; say so in
   `icp.md` section 1.
3. **Build `exclusions.csv`.** One row per company or person, with columns
   `type,company,domain,email,note`. Types:
   - `client`: current and recent customers
   - `open_deal`: companies sales is already talking to
   - `competitor`, `partner`: never to be prospected
   - `dnc`: anyone who asked not to be contacted (by email or domain)

   Always include the domain when it is known; matching by domain is far more
   reliable than matching by name. If a CRM is connected, pull open deals and
   customers from it and tell the user how many rows were added.

If the company is new and has no clients, say that the ICP will be built from
the founder's hypothesis and competitor customers, and that the first month is
partly a test of that hypothesis.

## Step 4: goals, tier definitions and team

**Goals**
- How many Hot and how many Warm leads per month? Put both in
  `goals.monthly`.
- If they have no number, work backwards: revenue target, average deal size,
  close rate from meeting, meeting rate from a hot lead. Show the arithmetic
  and let them adjust it.
- Check the number against credits and market size before accepting it (see
  "Credit math" in `tool-stack.md`). If the reachable market is 400 companies,
  100 hot leads a month is not a plan.

**What Hot and Warm mean here.** Offer the defaults and let them edit:
- Hot: strong ICP fit, a fresh trigger or intent signal with a source, and a
  verified email or direct phone for a decision role. A rep should act today.
- Warm: good fit and a way to reach someone relevant, but no fresh signal yet,
  or the contact is not confirmed as a decision maker. Worth a sequence, not a
  same-day call.

Write the agreed wording into `icp.md` section 7 and the thresholds into
`config.json` under `scoring.tiers`.

**Calendar**
- Timezone, working days (Sunday to Thursday in much of the Middle East,
  Monday to Friday elsewhere), public holidays or shutdown weeks.
- What time the team starts, so the run finishes before they do.

**Team and routing**
- Who receives leads: name, email, and their owner id in the CRM.
- How to split: evenly, weighted (a senior rep takes double), or by segment
  (country, industry, or "only hot leads go to X").
- Any daily cap per rep.
- Who gets a lead nobody matches (`routing.fallback_owner`).
- How reps should be told: CRM task only, a Slack or Teams message, an email
  digest. And whether messages are sent automatically or left as drafts
  (`notifications.mode`); default to drafts until the user says otherwise.

If there is no sales team and the user is the only seller, list them as the
single owner. The routing still works.

## When the user does not know

- **No idea who the ICP is:** propose two or three candidate segments from the
  client list and website, with the reasoning, and ask them to rank.
- **No case studies:** use anonymised descriptions of results, or the
  founder's own background as proof.
- **No CRM:** offer a spreadsheet or a Notion database as the lead store; see
  `crm-and-routing.md`.
- **No budget for data tools:** build the stack from free tiers and web
  research, and size the goals to match. Be clear about the volume this
  supports.
