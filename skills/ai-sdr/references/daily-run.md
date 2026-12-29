# Daily run

The full procedure for one unattended run. Read `icp.md` and `config.json`
first; this file tells you how to use them.

## Contents
- Before anything else
- Step by step
- Writing "why now"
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
  `shortlist.json`, `enriched.json`, `result.json`). They are disposable. Only
  the ledger, backlog and report are kept.

## Step by step

### 1. Load and plan

```
python scripts/sdr.py validate -w <workspace>
python scripts/sdr.py quota    -w <workspace>
```

- `validate` errors: stop and report them.
- Not a working day, or `target_today_total` is 0: write a one-line report and
  stop. Spend nothing.
- Otherwise note `target_today` for hot and warm, and `candidates_to_source`.
- Read `icp.md` fully, especially the search recipes and the change log, and
  skim the last two reports for problems still open.

### 2. Check budgets

Call each data tool's usage or credits function if it has one. Skip any tool
below its floor in `budget.stop_when_remaining_below`. Note the starting
balances so the report can show what this run used.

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

For every company keep: name, domain, country, industry, size, and each
signal with its type, date and source URL. Check each ICP criterion and set
`fit` to `true`, `false`, or leave it out if unknown; do not mark a criterion
true because it is probably true. Write the list to `raw.json` in the format
from `scoring.md`.

Rotate the angle between runs (different trigger, sub-industry or city each
day) so the same search is not exhausted. Add any recipe that worked to
`icp.md` section 8.

### 4. Shortlist

```
python scripts/sdr.py shortlist -w <workspace> --in raw.json \
    --limit <candidates_to_source> --out shortlist.json
```

This drops exclusions, anything already in the ledger and failed must-haves,
and ranks the rest. Only `enrich_these` goes forward. If the list is much
shorter than needed, go back to step 3 with a different angle once or twice,
then accept the shortfall.

### 5. Find people

For each shortlisted company, find the DMU roles from `icp.md` using the
contact-search tools: start with the role marked "approach first", then the
economic buyer. Respect the title exclusions. One to three people per company
(`dedupe.max_contacts_per_account`).

Confirm the person still works there when the source allows it; job-change
data is a common source of stale leads. Set `dmu_role` on each record.

If the CRM is connected, search it for each person and company now, before
spending credits. Drop anyone who already exists and add customers or open
deals you discover to `exclusions.csv`.

### 6. Enrich and verify

Run the waterfall from `tool-stack.md` on the people from step 5. For each,
record `email`, `email_status` (`verified`, `accept_all`, `unverified`),
`phone`, `linkedin_url` and the `sources` that supplied them.

Stop revealing when enough people have a verified route to cover today's
targets with a margin of roughly a third.

### 7. Score, tier and assign

```
python scripts/sdr.py pipeline -w <workspace> --in enriched.json --out result.json
```

The result has four lists:

- `deliver`: Hot and Warm leads for today, each with `score`, `tier`,
  `owner` and `flags`. All Hot leads are delivered even above target, because
  a hot lead does not keep.
- `held`: Warm leads above today's target, saved for tomorrow.
- `nurture`: fit but not ready; recorded so they are not re-researched for a
  month.
- `dropped`: with the reason for each.

Read the flags. `not_hot_because:no_verified_contact` on an otherwise strong
lead is worth one more enrichment attempt with a different provider, then
re-run `pipeline`.

### 8. Write the handoff

For each lead in `deliver`, add `why_now` (see below) and the full note from
`crm-and-routing.md`. This is the step where judgement matters most; do not
template it.

### 9. Deliver and commit

Write each lead to the CRM following the write rules in
`crm-and-routing.md`, setting `crm_id` and `crm_status` on the lead in
`result.json` as you go. Then:

```
python scripts/sdr.py commit -w <workspace> --in result.json
```

Commit after the CRM writes, never before: the ledger must describe what
actually landed. Leads marked `failed` are queued for the next run.
`commit` is safe to repeat.

### 10. Report and notify

```
python scripts/sdr.py report -w <workspace>
```

Add the sections described under "The report" below, save it in the
workspace `reports/` folder, and send the summary and the per-rep digests as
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

## When things go wrong

| Problem | Do this |
|---|---|
| A data tool is out of credits or erroring | Use the next tool for that job in `config.json` `tools`. If none is left, continue with free research and deliver fewer. |
| Search returns the same companies as previous days | Change the angle: another trigger, sub-industry, city or size band. Note the exhausted recipe in `icp.md`. |
| Many candidates fail the same must-have | The search filter is looser than the ICP. Tighten the filter rather than paying to research misses. |
| Almost nothing reaches Hot | Report which blocker dominates (`no_fresh_signal`, `no_verified_contact`, `not_a_decision_role`). This is a tuning question for the user, not something to fix by lowering the bar mid-run. |
| CRM write fails | See "When a write fails" in `crm-and-routing.md`. |
| Code cannot be run | Apply `scoring.md` by hand and keep the ledger as a table. Say so in the report. |
| The run is close to its time or tool-call limit | Stop sourcing, finish scoring, deliver what is ready, commit, report. A partial run that is committed is better than a full run that is lost. |
| Something looks wrong with the workspace (empty ledger after weeks of runs, missing exclusions) | Deliver nothing and report it. A wrong ledger means duplicates and contacting clients. |

Never make up for a shortfall by relaxing a must-have, accepting an
unverified email as verified, or delivering a nurture lead as Warm.

## The report

`report` writes the numbers and the lead list. Add these short sections, in
the user's language:

- **Headline:** delivered versus target, in one sentence, and whether the
  month is on pace.
- **What blocked more:** the main reasons candidates were dropped, with
  counts, and any shortfall explained.
- **Credits used** per tool, and the balance left.
- **Needs your attention:** decisions only a human can make (a tool to
  reconnect, an unassigned lead, a signal worth acting on immediately, an
  ICP rule that is rejecting most of the market).
- **What I would change:** at most two concrete suggestions, with the
  evidence. Do not apply targeting changes without approval.

Keep it to one screen. A manager should be able to read it on a phone.

## A run in miniature

```
quota       -> hot 2, warm 5, source 21
sourced     -> 26 companies (9 with a fresh trigger)
shortlist   -> 4 dropped (2 clients, 1 delivered in Feb, 1 outside geography); 21 to enrich
people      -> 31 contacts across 21 companies; 3 already in the CRM, dropped
enrichment  -> 19 verified emails, 5 catch-all, 4 none
pipeline    -> 3 hot, 9 warm (5 delivered, 4 held), 6 nurture, 10 dropped
CRM         -> 8 created, 0 failed
commit      -> 8 in ledger, 6 nurture recorded, 4 held
report      -> "8 delivered (3 hot, 5 warm) against a target of 7. On pace."
```
