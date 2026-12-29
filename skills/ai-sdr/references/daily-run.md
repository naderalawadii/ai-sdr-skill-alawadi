# Daily run

The full procedure for one unattended run. Read `icp.md` and `config.json`
first; this file tells you how to use them.

## Contents
- Before anything else
- Step by step
- Writing "why now"
- Judgement calls, settled
- When things go wrong
- The report
- A run in miniature

## Before anything else

- **Nobody is watching.** Do not ask questions. If a decision is needed, take
  the cautious option, carry on, and raise it in the report.
- **Find the workspace** at the location given in the scheduled prompt or in
  `storage.workspace_location`. If it cannot be read, stop and report that;
  do not rebuild a workspace from memory, because a run without the ledger
  and exclusions will re-deliver old leads and contact clients.
- **Use a scratch folder** for today's working files (`raw.json`,
  `shortlist.json`, `enriched.json`, `result.json`). They are disposable: the
  scripts copy everything worth keeping into the workspace (`ledger.csv`,
  `backlog.json`, `seen.json`, `runs.json`, the report).
- **Do not edit `icp.md`, `config.json` scoring or `exclusions.csv` on your
  own in an unattended run**, with one exception: add a company you discover
  to be a customer or an open deal to `exclusions.csv`. Everything else is a
  proposal for the report.

## Step by step

### 1. Load and plan

```
python scripts/sdr.py validate -w <workspace>
python scripts/sdr.py quota    -w <workspace>
```

- `validate` errors, or `ready_for_daily_run: false`: stop and report them.
- Not a working day, or `target_today_total` is 0: write a one-line report and
  stop. Spend nothing.
- Otherwise note `target_today` for hot and warm, and `candidates_to_source`.
- Read `icp.md` fully. If it has search recipes (section 8) and a change log
  (section 9), use them; if it has none yet, start from
  `search-recipes.md`. Skim the last two reports, if any exist, for problems
  still open.

### 2. Check budgets

Call each data tool's usage or credits function if it has one, and note the
starting balance. Skip any tool below its floor in
`budget.stop_when_remaining_below`, and stop using a tool once today's spend
reaches `budget.daily_credit_caps`. If neither is set, work to a cap of three
reveals per lead still owed today, and say in the report that no budget is
configured.

Keep a running count of credits spent per tool. Before `commit`, add it to
`result.json` so it lands in the report and in `runs.json`:

```json
"credits_used": {"hunter": 5},
"balances":     {"hunter": 35}
```

### 3. Source companies

Work in this order, because a company with a reason to buy now is worth
several without one:

1. **First-party intent**, if connected: recent website visitors, form fills,
   replies, closed-lost deals past their renewal date.
2. **Trigger sweeps**: for each trigger in `icp.md`, run its search recipe
   restricted to the fresh window (news search for funding and expansion in
   the target countries and industries, job boards for hiring triggers,
   job-change filters in the data tools).
3. **Signal feeds** from data tools, filtered by the ICP.
4. **Lookalikes**: companies similar to the best clients, and plain ICP
   filter searches. These fill the Warm target.

Query patterns for each trigger, in English and Arabic, and the four checks a
signal must pass before it is recorded, are in `search-recipes.md`.

For every company keep: name, domain, country, industry, size, and each
signal with its type, date and source. Write the list to `raw.json` in the
format from `scoring.md`.

**Setting `fit`.** For each ICP criterion set `true`, `false`, or leave it out
if unknown. `true` needs something you read in this run: a page, or a field a
data tool returned. An adjacent label counts only if the definition in
`icp.md` covers it ("pharmaceutical cold-chain distribution" against "cold
chain logistics": yes if the ICP names the activity, unknown if it names only
the label). When in doubt leave it out; an unknown must-have still allows
Warm, and the flag tells the rep what to check.

**Setting `signals`.** A signal needs a type from `config.json`, a date and a
source. The source is the URL of the page you read. When the evidence is a
field returned by a data tool rather than a page (a job-count, a funding
record, a job-change date), write `"source_url": "tool:<tool name>"` and put
the tool's own date in `date`; if the tool gives no date, the signal cannot be
dated and goes in the note instead. Rumours and posts with no link do not go
in `signals` at all; mention them in the handoff note as unverified.

Rotate the angle between runs (different trigger, sub-industry or city each
day) so the same search is not exhausted, and record recipes that worked in
your notes for the report so they can be added to `icp.md` section 8.

### 4. Shortlist

```
python scripts/sdr.py shortlist -w <workspace> --in raw.json \
    --limit <candidates_to_source> --out shortlist.json
```

With `--out`, the full result is in the file and the screen shows the summary
and the drops. It removes:

- anything on the exclusion list, including names that match a name-only row
  (`excluded_*_probable`: check these once; add the domain to the row if it
  really is that company);
- companies that already have delivered contacts inside the cooldown, or that
  scored below Warm recently, unless the record carries a sourced signal newer
  than the last time (`account_in_cooldown`, `recently_evaluated`);
- companies rejected on an earlier day (`recently_rejected`, from
  `seen.json`);
- failed must-haves, Anti-ICP matches, and companies that could not reach
  Warm even with a perfect contact (`cannot_reach_warm`).

Only `enrich_these` goes forward. A record there with
`already_delivered_here` is a returning account: find a different person, and
only as many as `contact_slots_left`. If the list is much shorter than
needed, go back to step 3 with a different angle once or twice, then accept
the shortfall.

### 5. Find people

For each shortlisted company, find people in the roles listed in
`dmu.deliverable_roles`, using the contact-search tools and the titles in
`icp.md`: the role marked "approach first", then the economic buyer. Other
roles (users, technical evaluators, blockers) are context for the note, not
leads; the script drops them. At most `dedupe.max_contacts_per_account`
people per company.

Confirm the person still works there when the source allows it; job-change
data is a common source of stale leads. Set `dmu_role` on each record. When a
signal is about a person (a new COO was appointed), check that the contact you
found is that person, by name or start date; if you cannot tell, say so in
`why_now` rather than implying it.

**Check before you pay.** Write the people you found (names, titles,
LinkedIn URLs, no emails yet) to a file and run them through `pipeline` with
`--no-backlog`. Nothing is committed. Its `dropped` list shows who is already
delivered, on the exclusion list, or a probable match for a do-not-contact
address (`excluded_dnc_probable`). Do not reveal contact details for anyone
it drops.

If the CRM is connected, search it for each remaining person and company now.
Drop anyone who already exists, and add customers or open deals you discover
to `exclusions.csv`.

### 6. Enrich and verify

Run the waterfall from `tool-stack.md` on the people left. For each, record:

- `email` and `email_status`. Write what the verifier said; the script reads
  `valid`, `deliverable` and `verified` as verified, `accept_all`,
  `catch-all` and `risky` as accept-all, `invalid` and `not_found` as no
  email, and anything else as unverified.
- `phone`, with `"phone_type": "switchboard"` when it is a main company line.
  A switchboard number is useful in the note but does not make a lead
  reachable.
- `linkedin_url`.
- `sources`: only the tools and pages that actually supplied a field on this
  record. A lookup that returned nothing is not a source; mention it in the
  handoff note ("email not found by <tool>") so nobody pays for it twice.

Reveal in order of shortlist score, and stop when the people with a verified
route number about a third more than today's targets. You do not need to
re-score after each reveal.

### 7. Score, tier and assign

```
python scripts/sdr.py pipeline -w <workspace> --in enriched.json --out result.json
```

Shortlist records can be passed in as they are; ids and scores are
recomputed. `result.json` has four lists:

- `deliver`: Hot and Warm leads for today, each with `score`, `tier`,
  `owner`, `task_due` and `flags`. All Hot leads are delivered even above
  target, because a hot lead does not keep.
- `held`: Warm leads above today's target, saved for tomorrow.
- `nurture`: fit but not ready; recorded so they are not re-researched for a
  month.
- `dropped`: with the reason for each.

Read the flags. Each `not_hot_because:` flag names one thing that kept a lead
out of Hot (`score_73_of_75`, `no_verified_contact`, `no_fresh_signal`,
`not_a_decision_role`, `unverified_must_have`). A lead held back only by
`no_verified_contact` is worth one more enrichment attempt with a different
provider, then re-run `pipeline`. `account_has_do_not_contact_person` means
someone else at that company asked not to be contacted: deliver the lead, and
say so in the note.

### 8. Write the handoff

Edit `result.json` and add three fields to each lead in `deliver`:

- `why_now`: see below.
- `opener`: one suggested first line for the rep.
- `handoff_note`: the full note from `crm-and-routing.md`.

Write them in `locale.rep_language`, or `locale.language` if that is empty.
This is the step where judgement matters most; do not template it.

### 9. Audit

```
python scripts/sdr.py audit -w <workspace> --in result.json
```

This is the last gate before a rep sees anything. It fails on a missing or
thin `why_now`, no contact name or contact route, no sources, placeholder-
looking data, a Hot lead without a dated and sourced signal, a tier the
record no longer supports, and anything that has landed on the exclusion list
since the run started. For each error, fix the record from evidence (then
re-run `pipeline` if scoring inputs changed) or remove the lead. Warnings
(email domain differs from the company's, generic mailbox, no title, no
opener) do not block, but check each one; they are where wrong-person leads
hide.

Do not deliver with audit errors outstanding.

### 10. Deliver and commit

**With a CRM:** write each lead following the write rules in
`crm-and-routing.md`, setting `crm_id` and `crm_status` (`synced` or
`failed`) on the lead in `result.json` as you go.

**Without a CRM:** there is nothing to write first. `commit` appends each
delivered lead to `lead-sheet.csv` in the workspace, with its owner, task
date, why now, opener and handoff note. If the team works from a shared
sheet instead, append the same rows there after `commit`.

Then:

```
python scripts/sdr.py commit -w <workspace> --in result.json
```

Commit after the CRM writes, never before: the ledger must describe what
actually landed. Leads marked `failed` are queued for the next run.
`commit` is safe to repeat.

### 11. Report and notify

Write your sections (see "The report") to
`<workspace>/reports/<date>.notes.md`, then:

```
python scripts/sdr.py report -w <workspace>
```

`report` builds the numbers, the funnel and the lead details from the
workspace, and inserts your notes file. It can be run again at any time
without losing anything. Send the summary and the per-rep digests as
`notifications` in `config.json` allows. If the workspace lives in a cloud
location or a git repository, save or push it now so the next run sees
today's ledger.

## Writing "why now"

One or two sentences a rep can say out loud. It must contain the specific
event, when it happened, and the link between that event and what the user
sells.

| Weak | Strong |
|---|---|
| "Growing company in the target industry." | "Opened a Riyadh branch on 3 March and is advertising for 12 drivers. New city, new fleet, no dispatcher hired yet." |
| "Recently raised funding." | "Closed a $4M seed on 18 Feb led by X; the announcement says the money is for a sales team, and they have no CRM listed in their stack." |
| "Decision maker at an ICP account." | "Joined as COO five weeks ago from a competitor that uses route optimisation. New operations leaders usually review tooling in the first 90 days." |

If there is no real event, say so plainly ("Strong fit, no trigger yet: same
profile as <similar client type>") and let it be Warm. Do not dress up a weak
reason.

## Judgement calls, settled

These come up in most runs. Decide them this way so every run decides them
the same way.

| Situation | Do this |
|---|---|
| A person looks like the owner of a do-not-contact email, but the email is not confirmed | Treat as do-not-contact. No lookup, no delivery. Propose adding their name to the `exclusions.csv` row. |
| Another person at a company where someone is do-not-contact | Deliver, with a line in the note. A do-not-contact entry with no person named covers the whole company. |
| A company cannot reach Warm even with a perfect contact | Spend nothing on it. `shortlist` drops it and remembers it. |
| A user or technical role is the only person found | Not a lead. Mention them in the note of a deliverable contact, or leave the company for another day. |
| A company operates in two of the rep territories | `country` is where the contact sits. If the trigger is elsewhere, set `routing_country` to route by the trigger. |
| A fact has a tool as its only source | Fine for `fit`. As a signal, `tool:<name>` with the tool's date; no date, no signal. |
| A rumour or unsourced claim | Never in `signals`. One line in the note, marked unverified. |
| `icp.md` and `config.json` disagree | `config.json` is what the scripts enforce; follow it today and report the mismatch. |
| The run is short of target and the remaining candidates are weak | Deliver fewer. Say what was missing. |

## When things go wrong

| Problem | Do this |
|---|---|
| A data tool is out of credits or erroring | Use the next tool for that job in `config.json` `tools`. If none is left, continue with free research and deliver fewer. |
| Search returns the same companies as previous days | Change the angle: another trigger, sub-industry, city or size band. Note the exhausted recipe for the report. |
| Many candidates fail the same must-have | The search filter is looser than the ICP. Tighten the filter rather than paying to research misses. |
| Almost nothing reaches Hot | Report which blocker dominates (`no_fresh_signal`, `no_verified_contact`, `not_a_decision_role`, or scores a few points short). This is a tuning question for the user, not something to fix by lowering the bar mid-run. |
| CRM write fails | See "When a write fails" in `crm-and-routing.md`. |
| Code cannot be run | Apply `scoring.md` by hand and keep the ledger as a table. Say so in the report. |
| The run is close to its time or tool-call limit | Stop sourcing, finish scoring, deliver what is ready, commit, report. A partial run that is committed is better than a full run that is lost. |
| Something looks wrong with the workspace (ledger empty or much smaller than the reports say, exclusions missing) | Deliver nothing and report it. A wrong ledger means duplicates and contacting clients. A ledger with rows but no past reports is not an alarm; reports may simply live elsewhere. |

Never make up for a shortfall by relaxing a must-have, accepting an
unverified email as verified, or delivering a nurture lead as Warm.

## The report

`report` writes the progress table, the funnel (sourced, shortlisted, scored,
delivered, nurture, held, drops by reason, credits), the split by owner and a
block per lead with its why now and opener. You write the judgement, in
`reports/<date>.notes.md`, in `locale.language`:

- **Headline:** delivered versus target, in one sentence, and whether the
  month is on pace.
- **What blocked more:** why the shortfall happened, in plain words. The
  counts are already in the funnel.
- **Needs your attention:** decisions only a human can make (a tool to
  reconnect, an unassigned lead, a signal worth acting on immediately, an
  ICP rule that is rejecting most of the market, a probable do-not-contact
  match to confirm).
- **What I would change:** at most two concrete suggestions, with the
  evidence. Do not apply targeting changes without approval.

Keep your notes to one screen: a manager should be able to read them on a
phone. The lead details below them can run longer; reps read only their own.

## A run in miniature

```
quota       -> hot 2, warm 5, source 21
sourced     -> 26 companies (9 with a fresh trigger)
shortlist   -> 5 dropped (2 clients, 1 in cooldown, 1 outside geography, 1 cannot reach warm); 21 to enrich
people      -> 31 contacts across 21 companies
pre-check   -> 3 dropped before any reveal (2 already delivered, 1 probable do-not-contact)
enrichment  -> 19 verified emails, 5 catch-all, 4 none
pipeline    -> 3 hot, 9 warm (5 delivered, 4 held), 6 nurture, 10 dropped
handoff     -> why_now, opener and note written on 8 leads
audit       -> 1 error (why_now too thin) fixed; 2 warnings checked
CRM         -> 8 created, 0 failed
commit      -> 8 in ledger, 6 nurture recorded, 4 held
report      -> "8 delivered (3 hot, 5 warm) against a target of 7. On pace."
```
