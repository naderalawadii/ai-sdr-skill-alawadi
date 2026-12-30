# Setup interview

How to collect the brief and the knowledge base without wearing the user out.

## Contents
- How to run the interview
- Step 1: brief and knowledge base
- Step 2: existing clients and exclusions
- Step 4: goals and team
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
- **Mark what was asked and not answered.** Write `OPEN: <the question>` in
  its place and add it to `setup.open_items`. Do not write "not provided" or
  leave it blank: `validate` counts `OPEN:` markers so nothing is forgotten.
  The lists below are what to try to learn; only the items named in the flag
  table in `SKILL.md` hold a step back.
- **Know who you are talking to.** Early on, get the user's name, role and
  the email the daily report should go to. Name and role go in `setup.user`
  and on the approval line in `icp.md`; the email goes in
  `notifications.recipients`. If the name is not known when they approve,
  write "Approved by: the user (name not given)" with the date, and add the
  open item `targeting_approved: name and role of the person who approved`.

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
   `type,company,domain,email,contact_name,linkedin_url,note`. Types:
   - `client`: current and recent customers
   - `open_deal`: companies sales is already talking to
   - `competitor`, `partner`: never to be prospected
   - `dnc`: anyone who asked not to be contacted. With an email, a
     `contact_name` (plus company or domain) or a `linkedin_url`, it covers
     that one person; fill in as many of the three as are known, because a
     person is usually found by name before their email is. With only a
     company or domain, it covers the whole company.

   Get the domain for every company. A row with a name and no domain is
   matched by name alone, which misses trading names and spelling variants;
   `validate` counts such rows. Find missing domains from the CRM, the
   client's invoices or a search, and ask the user for the ones you cannot
   confirm. Do not fill a domain from memory. Where a client is known under
   an Arabic name and an English one, or a group name and a brand, add a row
   for each. Several domains or addresses in one cell (`acme.test; acme.eg`,
   as some CRM exports write them) are read as one entry each. A row that
   lists a subdomain (`shop.acme.test`) protects that subdomain only:
   `validate` warns, so add a row for the main domain when the company owns
   it, and leave it when the main domain is a shared platform. If a CRM is connected, pull open deals and customers from it
   and tell the user how many rows were added.

If the company is new and has no clients, say that the ICP will be built from
the founder's hypothesis and competitor customers, and that the first month is
partly a test of that hypothesis.

## Step 4: goals and team

**Goals**
- How many Hot and how many Warm leads per month? Put both in
  `goals.monthly`.
- If they have no number, work backwards: revenue target, average deal size,
  close rate from meeting, meeting rate from a hot lead. Show the arithmetic
  and let them adjust it.
- Check the number against credits and market size before accepting it (see
  "Credit math" in `tool-stack.md`). If the reachable market is 400 companies,
  100 hot leads a month is not a plan.
- If the stated goal does not fit the budget (20 Hot a month on free tools
  only), do not quietly change either. Show the arithmetic and the four
  options from "Credit math", let the user choose, and until they do keep
  their number in `goals.monthly` with the conflict written in `goals.note`.
  "Credit math" gives planning figures to use when no tool is connected yet,
  so the choice always has numbers on both sides.

What Hot and Warm mean was agreed in step 3, with the targeting model. If a
goal only works with a looser meaning of Hot, that is a change to the model:
go back, change it, run `simulate` and ask for approval again.

**Calendar**
- Timezone, working days (Sunday to Thursday in much of the Middle East,
  Monday to Friday elsewhere), public holidays or shutdown weeks. Holidays go
  in `locale.holidays` as `YYYY-MM-DD` dates; ask the user for them or look
  them up, do not list them from memory. One list covers the whole team, so
  with reps in two countries include only the days nobody works. An empty
  list is allowed: the run then works every working day, and the user can add
  dates at any time.
- What time the team starts, so the run finishes before they do.

**Team and routing**
- Who receives leads: name, email, and their owner id in the CRM.
- How to split: evenly, weighted (a senior rep takes double), or by segment
  (country, industry, or "only hot leads go to X").
- Any daily cap per rep.
- Who gets a lead nobody matches (`routing.fallback_owner`): write the name
  exactly as it appears in `team[].name`, in whatever script that is.
- With reps split by country: which country decides when a company sits in
  one and its news is about another. `routing.route_by` is
  `contact_country` (the default: where the person sits, or the head office
  when that is unknown) or `trigger_country`.
- How reps should be told: CRM task only, a Slack or Teams message, an email
  digest. And whether messages are sent automatically or left as drafts
  (`notifications.mode`); default to drafts until the user says otherwise.
  `notifications.channel` is the tool and place ("slack #sales-leads",
  "email"); `notifications.recipients` is who gets the daily report, normally
  the manager. Reps get their own digest at `team[].email`. If addresses are
  missing, add an open item rather than leaving it silent.
- Which language and dialect reps want their leads in
  (`locale.rep_language`, in words: "Egyptian Arabic", "English"). One value
  covers the team; if reps differ, use the one the manager chooses and add
  the others as an open item.
- Which DMU roles are worth a rep's time (`dmu.deliverable_roles`) and how
  many contacts per company (`dedupe.max_contacts_per_account`, default 2).
- Which markets count as "in territory" (`markets.countries`), so a lead
  whose country is outside them is questioned at audit.

If there is no sales team and the user is the only seller, list them as the
single owner. The routing still works.

## When the user does not know

- **No idea who the ICP is:** propose two or three candidate segments from the
  client list and website, with the reasoning, and ask them to rank.
- **No case studies:** use anonymised descriptions of results, or the
  founder's own background as proof.
- **No CRM:** offer a spreadsheet or a Notion database as the lead store; see
  `crm-and-routing.md`.
- **Hard or soft exclusion not stated:** when the user lists a kind of
  customer among their bad ones without saying how bad, make it hard if that
  customer cannot buy, cannot or does not pay, cannot be served, or costs
  them money; soft if the deal is only slower, smaller or more work (long
  tenders, many approvals). Soft means such a company is still delivered,
  as Warm at most and with the rule shown to the rep; say that when you ask,
  because "never send me these" and "send them, but not as Hot" are
  different answers. Mark it "(assumed)" until they choose.
- **No budget for data tools:** build the stack from free tiers and web
  research, and size the goals to match. Be clear about the volume this
  supports. If this session has no web search either, the volume today is
  zero: say so (see "Credit math" in `tool-stack.md`).
