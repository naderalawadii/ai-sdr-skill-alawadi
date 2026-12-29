# Tool stack

Which tools the SDR needs, how to pick them from what the user already has,
and how to spend their credits carefully.

## Contents
- The seven jobs
- Step 5 procedure: inventory, map, gaps, recommend
- Tool options by job
- The enrichment waterfall
- Credit math
- Budget rules during a run
- When there is no budget at all

## The seven jobs

Think in jobs, not brand names. Brands differ between users; the jobs do not.

| Job | What it means | `config.json` key |
|---|---|---|
| 1. Company search | Find companies matching firmographic filters | `tools.company_search` |
| 2. Signals | See trigger events and intent | `tools.signals` |
| 3. Contact search | Find people by title at a company | `tools.contact_search` |
| 4. Email and phone finder | Get contact details for a named person | `tools.email_finder` |
| 5. Verification | Confirm an email will not bounce | `tools.verifier` |
| 6. CRM | Store leads, owners and tasks | `tools.crm` |
| 7. Notify | Tell reps and the manager | `tools.notify` |

One tool often covers several jobs. A workable minimum is one data tool for
jobs 1, 3 and 4, a verifier, web search for signals, and a CRM.

## Step 5 procedure

1. **Inventory.** Look at the tools, connectors and MCP servers actually
   available in this session. Do not assume a tool exists because it is
   popular, and do not assume its function names; read its tool descriptions.
   If the assistant has a way to list or search connectors, use it.
2. **Map** each available tool to the jobs it can do. Test each with one
   cheap or free call (a filter lookup, a usage check, a single search) so the
   mapping rests on a working connection, not a logo.
3. **Check credits and plan limits** with the tool's own usage call where one
   exists. Record the balance and reset date in `budget.notes`.
4. **Name the gaps.** For each uncovered job, say what will not work without
   it. "No verifier connected, so no lead can reach Hot on email alone."
5. **Recommend the smallest fix.** One or two tools, chosen for the user's
   market (see below), with the free-tier route first. If the assistant can
   suggest or install connectors, offer it; otherwise give the user the name
   and where to connect it.
6. **Write** the final mapping into `config.json` `tools`, in the order to
   try them, and caps into `budget`. Only tools that passed the test call in
   item 2 go in the job lists, because a daily run treats everything listed
   there as available. Tools you recommend that are not connected yet go in
   `tools.recommended_not_connected`, one object each:
   `{"tool": "Hunter", "job": "email_finder", "why": "free tier covers the pilot"}`.
   A tool that would cover several jobs is still one object, with the jobs
   as a list: `"job": ["email_finder", "verifier"]`.

If nothing is connected at all, the step is not finished: say plainly that a
daily run has nowhere to look, give the user the two or three connections to
make first, and leave `setup.steps.tools` false.

Some servers need the user to sign in before their tools work. If a needed
connector reports that it requires authorisation, tell the user which one and
that the capability is unavailable until they connect it; do not work around
it by guessing data.

## Tool options by job

These are examples to recognise, not a required list. Pricing, free tiers and
connector availability change often, so check the tool's current terms rather
than quoting numbers from memory.

**Company search and contact search (jobs 1, 3)**
- B2B databases with people and company filters: Apollo, Lusha, ZoomInfo,
  Cognism, Clay, Hunter (Discover), ContactOut, Crunchbase, LinkedIn Sales
  Navigator (used by a human; do not automate against it).
- Local and SME businesses that are thin in B2B databases: maps and directory
  data through a scraping platform such as Apify, chamber of commerce and
  industry association member lists, exhibitor lists from trade shows.
- Regional coverage varies a lot. For MENA, test each database on ten
  companies the user names before relying on it; coverage of Arabic-name
  companies and local mobile numbers is uneven. Test with searches and
  previews only: no reveals, and nothing saved to a list. If the tool charges
  for the test, say what it costs and get a yes first.

**Signals (job 2)**
- Web and news search (Tavily, built-in web search, Google News): funding,
  expansion, leadership changes, press releases.
- Careers pages and job boards: hiring triggers.
- Data-tool signal feeds: job changes, hiring surges, funding, technology
  installs (Lusha signals, Apollo, Clay, BuiltWith, Crunchbase).
- First-party intent: CRM intent features (for example HubSpot), website
  visitor identification, marketing-platform engagement, closed-lost deals in
  the CRM.

**Email and phone finder, verification (jobs 4, 5)**
- Finders: Hunter, ContactOut, Lusha, Apollo, RocketReach, Clay waterfalls.
- Verifiers: Hunter Email Verifier, ContactOut verifier, NeverBounce,
  ZeroBounce. Many finders return a verification status with the email; use
  it, and re-verify only when the status is missing or older than 90 days.

**CRM (job 6)**
- HubSpot, Salesforce, Pipedrive, Zoho, Close, Attio, Odoo, a custom CRM with
  an MCP server.
- No CRM: a Google Sheet, Airtable base or Notion database works as a lead
  store. See `crm-and-routing.md`.

**Notify (job 7)**
- Slack, Microsoft Teams, email (Gmail, Outlook), or just the CRM task.

**Glue**
- If the assistant cannot reach a tool directly, an automation platform with
  an MCP server (Zapier, Make, n8n, Composio) can bridge it.

## What a tool does besides answering

Read each connected tool's own description in step 5 and write down, per
tool, in `budget.notes`:

- **Whether it bills, and for what.** Finders are not the only ones: search
  APIs, page readers, crawlers and scraping platforms often charge per call
  or draw on a wallet. Each of those gets an entry in
  `budget.daily_credit_caps`, named as it is in `tools`. Tools that cost
  nothing go in `budget.free_tools`, so `validate` can tell a free tool from
  a forgotten one. When a tool does not report what a call cost, set a
  ceiling on calls per run and report the count.
- **Whether a lookup saves something.** Some finders save every revealed
  contact as a lead in the user's account. Tell the user, and use the
  option that does not save when the tool offers one.
- **Which of its functions write.** Adding to a list or a campaign, starting
  a sequence, pushing or exporting to a CRM, sending a message: this skill
  never calls those. Leads reach the CRM only through the CRM step, with the
  duplicate checks in `crm-and-routing.md`.
- **What the plan refuses.** A filter that needs a higher plan, or a result
  cap (say 20 companies a search), is not an error and not worth a retry.
  Stop using that feature, write the limit beside the search recipe in
  `icp.md` section 8, split the search instead (by city or sub-industry),
  and raise it once under "Needs your attention".
- **Whether each active signal can be dated.** For every signal left in
  `scoring.timing.signals`, do one real lookup and see whether a date comes
  back. A signal nothing can date is "not active yet"; if the Hot rule
  depends on it (`requires_signal_types`), tell the user that Hot cannot be
  reached until a source for it is connected.

## The enrichment waterfall

No single provider has everyone. Try providers in order and stop at the first
good answer, so each lead costs one credit rather than four.

```
for each shortlisted person:
    try finder 1  -> verified email?  stop
    try finder 2  -> verified email?  stop
    try finder 3  -> any email?       verify it with the verifier
    still nothing -> keep the LinkedIn URL and phone if found; email stays empty
```

Order the finders by (a) which has the best coverage for this market in the
test above, then (b) which has the most free or unused credits. Record the
order in `tools.email_finder`. Record which provider supplied each field in
the candidate's `sources`, so weak providers can be dropped later.

Never fill the gap by guessing `first.last@domain`. A guessed address that
bounces damages the sender's domain reputation, and it breaks ground rule 1.

## Credit math

Do this in setup step 4 and show the user the numbers.

```
leads wanted per month        = hot goal + warm goal
contacts to reveal per lead   ≈ 1.5 to 3   (some fail scoring after reveal)
credits per reveal            = from the tool's pricing (email vs phone differ)
credits needed per month      ≈ leads × contacts × credits per reveal
```

Take credits per reveal and the available balance from the tool's own usage
or pricing call, never from memory, and record the figures in
`budget.credits_per_reveal` (an object keyed by tool name, `{}` while no
tool is connected) and `budget.notes`.

**When no finder or verifier is connected yet**, the sum still has numbers,
because the tier rules supply them:

- **Hot is 0.** A Hot lead needs a verified email or a direct phone, and
  nothing connected can verify one. A named email published on a company's
  own site counts as unverified.
- **Warm is about 3 to 6 a working day** from web research alone, so roughly
  60 to 130 a month. This is a planning figure, not a measurement; the pilot
  replaces it with a real one. It assumes this assistant can search the web
  and open pages. If it cannot (no search tool in the inventory you took
  before step 1), the honest number today is zero Warm as well: say that,
  and give the 60 to 130 only as what web search would add once connected.
- With a finder's free tier, Hot is capped by the verifications that tier
  allows per month. Read the number from the tool's plan or usage call once
  it is connected.

Say exactly that to the user ("with nothing connected, the honest number is
zero Hot and about N Warm a month"), show the four options below with those
numbers, and add an open item to redo the sum once the tools are in.

Compare with the credits available across the connected tools. If the need is
larger, there are only four honest options, and the user picks:

1. Lower the goals to what the credits support.
2. Add a tool or upgrade a plan.
3. Shift the mix: more Warm leads from free research, fewer phone reveals.
4. Narrow the ICP so fewer reveals are wasted.

Also set daily caps (`budget.daily_credit_caps`, per tool) of roughly the
monthly allowance divided by working days, times 1.5, so one unusual run
cannot drain the month.

## Budget rules during a run

- Check the balance at the start where the tool offers a usage call. If the
  remaining balance is below `budget.stop_when_remaining_below`, skip that
  tool and say so in the report.
- Free operations first: filters, counts, search previews, company pages.
- Reveal contact details only for the shortlist returned by
  `sdr.py shortlist`, never for the raw search results.
- Reveal email before phone unless the user's motion is call-first; phone
  credits usually cost more.
- Never pay for someone the pipeline would drop: run the names through
  `precheck` first (see "Check before you pay" in `daily-run.md`) and reveal
  in the order it gives. Pay for everyone whose tier a lookup could change;
  pay for people whose tier would not change only while today's cap allows,
  because for them a lookup only adds a contact route.
- Stop when the people with a verified route number about a third more than
  today's targets, or the list runs out, whichever comes first. Extra
  qualified leads go to the backlog; extra credits are wasted.
- A lookup the tool charged for counts as spent even when it found nothing.
  If the tool charges only for results, count only those.
- If a tool errors or rate-limits, wait once and retry once, then move to the
  next tool in the list. Do not loop. A refusal that names the plan or a
  missing permission is not retried at all.
- A second run on the same day starts its count from what `runs.json`
  already holds for today, so two runs cannot each spend the daily cap.
- Report credits used per tool at the end of every run.

## When there is no budget at all

The skill still works at lower volume:

- Companies from web search, directories, maps data, exhibitor and member
  lists, job boards and news.
- People from company "team" and "about" pages, press releases, conference
  speaker lists and public professional profiles found through web search.
- Contact routes from what is published: a named email on the company site
  or a public profile URL. A switchboard number or a shared mailbox (`info@`,
  `sales@`) goes in the note but does not count as reaching the person: the
  script marks such an address `generic`, gives it no points and does not
  deliver a lead on it alone.
- Free-tier credits of one finder and one verifier, saved for Hot candidates.

Expect roughly a handful of well-evidenced leads per day rather than dozens,
with more Warm than Hot. Say this to the user before they set goals.
