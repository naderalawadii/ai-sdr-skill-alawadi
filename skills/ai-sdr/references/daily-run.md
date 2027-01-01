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
  `shortlist.json`, `people.json`, `enriched.json`, `result.json`). They are disposable: the
  scripts copy everything worth keeping into the workspace (`ledger.csv`,
  `backlog.json`, `seen.json`, `runs.json`, the report).
- **Use the date you were given.** When the scheduled prompt names a date,
  pass `--date YYYY-MM-DD` to every command below except `validate`.
  Otherwise the scripts use today in `locale.timezone`.
- **Do not edit `icp.md` or `config.json` scoring on your own in an
  unattended run**, and never remove or change a row of `exclusions.csv`.
  Adding rows to `exclusions.csv` is always allowed, because a new row can
  only stop a contact: a customer or open deal found in the CRM (`client`,
  `open_deal`), a company another rep already owns (`open_deal`, with the
  owner in `note`), and every opt-out, unsubscribe or complaint (`dnc`).
  Everything else is a proposal for the report.
- **Pick up opt-outs first.** Where the CRM or the sending tool records
  unsubscribes, bounces marked "do not contact" or complaints, read the ones
  since the last run and add them as `dnc` rows before sourcing.
- **A second run the same day, on request.** When the user asks for more
  leads after today's run, agree how many, run `precheck` and `pipeline` with
  `--ignore-quota`, start the credit count from today's entry in
  `runs.json`, and add to `reports/<date>.notes.md` instead of replacing it.
  `commit` and `report` then describe the whole day.

## Step by step

### 1. Load and plan

```
python scripts/sdr.py validate -w <workspace>
python scripts/sdr.py quota    -w <workspace>
```

- `validate` errors, or `ready_for_daily_run: false`: stop and report them
  (the supervised pilot in `scheduling.md` is the one exception).
  Warnings do not stop the run. Put in "Needs your attention" every warning
  a human has to act on that the previous report did not already list (all
  of them when there is no previous report). A mismatch between `icp.md` and
  `config.json` is reported there too: follow `config.json` today.
- Not a working day, or `target_today_total` is 0: write a one-line report and
  stop. Spend nothing.
- Otherwise note `target_today` for hot and warm, and `candidates_to_source`.
- Read `icp.md` fully. If it has search recipes (section 8) and a change log
  (section 9), use them. If it has none yet: with data tools, build the
  queries from the ICP filters in section 2; with web search, start from
  `search-recipes.md`. Skim the last two reports, if any exist, for problems
  still open.

### 2. Check budgets

Call each data tool's usage or credits function if it has one, and note the
starting balance. This covers every tool that bills per call, including
paid search, page readers and scrapers. Skip any tool below its floor in
`budget.stop_when_remaining_below`, and stop using a tool once today's spend
reaches `budget.daily_credit_caps`. If neither is set, work to a cap of three
reveals per lead still owed today, and say in the report that no budget is
configured.

Keep a running count of credits spent per tool. Before `commit`, add it at
the top level of `result.json` so it lands in the report and in `runs.json`:

```json
"credits_used": {"email_finder": 5},
"balances":     {"email_finder": 35}
```

Use the same keys as `budget.daily_credit_caps` (a tool name or a job name,
whichever the config uses), so spend can be read against its cap.
`credits_used` is the total for the whole day so far, not the amount since
the last commit. Count every lookup the tool charged for, including the ones
that found nothing.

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

Query patterns for each trigger, in English and Arabic, and how to check a
signal before it is recorded, are in `search-recipes.md`.

For every company keep: name, domain, country, industry, size, and each
signal with its type, date and source. Write the list to `raw.json` in the
format from `scoring.md`.

**Setting `fit`.** For each ICP criterion set `true`, `false`, or leave it out
if unknown. `true` needs something you read in this run: a page, or a field a
data tool returned. An undated fact is fine here ("4 dispatcher openings"
with no date supports a hiring criterion) even though it cannot be a signal.
`false` needs the same: a tool that looked and answered "none" or "0"
confirms it; an empty or missing field does not, and stays unknown.

When the tool's label is not the ICP's wording, ask whether the company does
the thing the criterion describes, not whether the words match:
"Pharmaceutical distribution (cold chain)" meets a criterion that says "runs
cold-chain logistics", because the label states the activity. "Food
distribution" does not, because cold chain is a guess. If you would have to
guess, leave it unknown: an unknown must-have still allows Warm, and the
flag tells the rep what to check.

**Setting `anti_icp`.** List the names of the Anti-ICP rules the company
matches, exactly as `icp.md` section 4 and `config.json` `anti_icp` spell
them, hard and soft alike. The script knows which is which. A rule held as a
must-have (`must_have:<criterion id>` in `icp.md`) is not listed here: set
that criterion to `false` in `fit` instead.

**Setting `signals`.** A signal needs a type from `config.json`, a date and a
source.

| What you have | `source_url` | `date` |
|---|---|---|
| A page you opened and read | the page's URL | the date of the event; the publication date when the page does not give one |
| A search or news tool's result (headline, link, date) that you could not or did not open | the link | the result's publication date. It counts only if the headline itself states the event about this company; say "reported on <date>" in `why_now`, not "happened on" |
| A field from a data tool (a job count, a funding record, a job-change date) | `tool:<tool name>` | the tool's own date. No date: no signal; it goes in the note |
| A live page with no date anywhere (a job ad, a careers page, a "we are hiring" banner) | not a signal | none: never use today's date, or the date you read it. It can support a `fit` criterion and goes in the note as "open role seen on <date read>, posting date not shown" |
| A rumour, a forum post, a claim with no link | not a signal | mention it in the handoff note as unverified |

Open the page whenever you can; the second row is for when you cannot.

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

Each drop lists every reason that applies. `shortlist` writes `seen.json`
and `runs.json`; running it again the same day adds the new companies to the
day's counts without counting anyone twice.

Only `enrich_these` goes forward. A record there with
`already_delivered_here` is a returning account: find a different person, and
only as many as `contact_slots_left`. A record flagged `needs_fit_check:<ids>`
reaches Warm only if those unknown criteria are true: try one more source for
them (the company's own site, a second tool) before looking for people. If
they are still unknown, or there is no second source, leave the company out
of today's run altogether: do not look for people there and do not pass it
to `precheck` or `pipeline`, so nothing is recorded against it and it is
open again on a day when a source can answer. List it under "Needs your
attention" with the criteria nobody could check.

If the list is much shorter than needed, go back to step 3 with a different
angle once or twice, then accept the shortfall. If every source in
`config.json` `tools` has already been queried with every angle the ICP
allows, do not repeat a search: accept the shortfall and say in the report
that the sources are exhausted for today.

### 5. Find people

For each shortlisted company, find people in the roles listed in
`dmu.deliverable_roles`, using the contact-search tools and the titles in
`icp.md`: the role marked "approach first", then the economic buyer. Other
roles (users, technical evaluators, blockers) are context for the note, not
leads; the script drops them. Record everyone the contact search returned,
each with a `dmu_role`: a person whose title is not in the DMU table at all
is a `user`. The script keeps the best `dedupe.max_contacts_per_account`
deliverable people per company whatever order they are listed in, and the
report's funnel counts everyone recorded.

Confirm the person still works there when the source allows it; job-change
data is a common source of stale leads. Set `dmu_role` on each record, and
`country` to where the person sits (the head office country when no source
says). When a signal is about a person (a new COO was appointed), check that
the contact you found is that person, by name or start date. If you cannot
tell, set `"contact_unconfirmed": true` and say so in `why_now`: the lead can
still be Warm, but not Hot on a signal that may describe someone else.

**Check before you pay.** Write the people you found (names, titles,
LinkedIn URLs, no emails yet), each with the company's `fit` and `signals`,
to `people.json` and run:

```
python scripts/sdr.py precheck -w <workspace> --in people.json
```

It writes nothing. `reveal_in_this_order` is who is worth a lookup, in the
order `pipeline` would deliver them if every lookup worked: people who could
be Hot, then by the score an email would give them. So credits go first to
the people a rep receives today, not to whoever happens to be listed first.
`today` gives the targets, how many places are already filled by leads held
from earlier runs, and how many lookups today's targets need. Each line has:

- `needed_today`: `true` for the lookups that fill today's places. Pay for
  these first, in order, cap allowing. `false` lines are spares, in the order
  to use them: one for each needed lookup that finds nothing on a
  `would become Warm` line, then a few more (about a third of today's
  target) so tomorrow starts with a backlog.
- `score_if_email`: the score a verified email would give.
- `held_from_earlier_run`: the person is waiting in the backlog from an
  earlier day; no need to search for them again.
- `lookup`: what a lookup could change, and on which field it depends:

| `lookup` | What it means |
|---|---|
| `could become Hot with a verified email` | The most valuable credit of the day. |
| `would become Warm with an email` | Without an email the person is not delivered at all. |
| `could become Hot only with a direct phone as well` | An email alone will not change the tier. Pay for the phone only when a phone finder is connected and the cap allows. |
| `tier would not change` | The person is delivered either way; the lookup gives the rep an email instead of only a LinkedIn profile. |

When nothing is `needed_today`, today's places are already filled: pay for
nobody. If the user asks for more leads than the target ("get me those eight
as well"), run `precheck` and `pipeline` with `--ignore-quota` for that
batch, inside the cap they approve for it.

`do_not_reveal` is everyone else, with the reason: already delivered, on the
exclusion list, a probable match for a do-not-contact address
(`excluded_dnc_probable`), over the per-company cap, an excluded title or
role, or unable to reach Warm. Spend nothing on them, whatever else the
entry says. A person's `lead_id` stays the same from here to the ledger as
long as the record keeps the company's name and domain as the shortlist
gave them, so your credit log can use it. Copy `domain` from the shortlist
onto every person; the same person written once with the domain and once
without is still recognised, by email, profile link or name.

If the CRM is connected, search it for each remaining person and company now.
Drop anyone who already exists, and add customers or open deals you discover
to `exclusions.csv`.

### 6. Enrich and verify

Run the waterfall from `tool-stack.md` on the people left. For each, record:

- `email` and `email_status`. Write what the verifier said; the script reads
  `valid`, `deliverable` and `verified` as verified, `accept_all`,
  `catch-all` and `risky` as accept-all, `invalid` and `not_found` as no
  email, and anything else as unverified. Two details matter: when a finder
  reports both "valid" and "accept all" for the same address, write
  `accept_all` (the server accepts every address, so the check proves
  nothing), or copy the tool's flag as `"accept_all": true` and the script
  does it for you; and when a finder was tried and found nothing, leave
  `email` empty and write `"email_status": "not_found"`. An empty status means
  nobody looked yet, and the two are treated differently in step 7.
- If the finder returns an address on a different domain from the company's
  (the company mails from another domain), keep it only when something you
  read ties that domain to this company (the finder names the company, or
  its site uses the domain), and say so in the note: `audit` warns about it
  so the rep checks before sending. Otherwise leave `email` empty and note
  which tool returned what. An address on the domain of an excluded company
  is dropped by the script whatever the company field says.
- `phone`, with `phone_type` when the source says what the number is:
  `mobile` or `direct` for the person's own line, `switchboard` for a main
  company line. If the source does not say, leave `phone_type` out and say
  in the note that the number is unconfirmed. Only a number labelled mobile
  or direct makes a lead reachable for Hot.
- `linkedin_url`.
- `sources`: only the tools and pages that actually supplied a field on this
  record. A lookup that returned nothing is not a source; mention it in the
  handoff note ("email not found by <tool>") so nobody pays for it twice.

Reveal in the order `precheck` gave: the `needed_today` lines first, then
spares as step 5 describes. Stop when today's places are filled by people
with a contact route plus about a third more, when the cap is reached, or
when the list runs out. You do not need to re-score after each reveal.

### 7. Score, tier and assign

```
python scripts/sdr.py pipeline -w <workspace> --in enriched.json --out result.json
```

Pass in everyone from `people.json`, including the people you did not
reveal, so the report's funnel and drop reasons cover the whole day; the
script drops them again for the same reasons. Shortlist records can be
passed in as they are; ids and scores are recomputed. `result.json` has four
lists:

- `deliver`: Hot and Warm leads for today, each with `score`, `tier`,
  `owner`, `task_due` and `flags`. All Hot leads are delivered even above
  target, because a hot lead does not keep.
- `held`: Warm leads above today's target, saved for tomorrow.
- `waiting`: people who would be Warm or Hot with an email and whom nobody
  has looked up yet (the cap or the target was reached first). `commit`
  keeps them in the backlog, `precheck` offers them first on the next run,
  and `shortlist` marks their company with `people_in_backlog` so you do not
  search for people there again. They wait at most
  `dedupe.nurture_recheck_days`.
- `nurture`: fit but not ready, including people whose lookup found nothing
  (`not_found`); recorded so they are not re-researched for a month. A
  nurture person is looked at again earlier when you bring a newer sourced
  signal or a newly found email or phone.
- `dropped`: with the reason for each.

Read the flags. Each `not_hot_because:` flag names one thing that kept a lead
out of Hot (`score_73_of_75`, `no_verified_contact`, `no_fresh_signal`,
`not_a_decision_role`, `unverified_must_have`, `contact_unconfirmed`). A lead
whose blockers would all clear with a verified email (`no_verified_contact`,
alone or with a score a few points short for the same reason) is worth one
more enrichment attempt with the next provider in `tools.email_finder`, if
there is one, then re-run `pipeline`. Re-run it from `enriched.json` with the
same `--out` file: the wording and CRM ids already written there for a lead
that keeps its tier are carried over.
`account_has_do_not_contact_person` means someone else at that company asked
not to be contacted: deliver the lead, and say so in the note.
`soft_exclusion:<rule>` means the company falls under a soft Anti-ICP rule:
it is delivered as Warm, and the note says which rule and why it matters to
the rep. `anti_icp_rule_not_in_config:<name>` means you used a rule name
`config.json` does not list: check the spelling against `icp.md`.
`phone_type_unknown_not_counted_as_direct` and `routing_country_ignored` are
information for the note, not errors.

### 8. Write the handoff

Edit `result.json` and add three fields to each lead in `deliver`:

- `why_now`: see below.
- `opener`: one suggested first line for the rep.
- `handoff_note`: the full note from `crm-and-routing.md`.

Write them in `locale.rep_language`, or `locale.language` if that is empty,
including the labels of the note. The source link lives in the signal and in
the note's "Why now" line; `why_now` itself is a sentence a rep can say, so
it needs the event and its date, not the URL. Put every warning a rep must
see in the note (see "The handoff note" in `crm-and-routing.md`): the report
prints the note in full. This is the step where judgement matters most; do
not template it.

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
opener, a phone with no type, an unconfirmed contact) do not block, but
check each one; they are where wrong-person leads hide.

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
`commit` is safe to repeat: leads already in the ledger are not added again
and the day's credits are not counted twice. If it stopped half-way (a
locked file, a full disk), run it again with the same file: it adds to the
lead sheet whatever the ledger already has and the sheet lacks. It dates
the rows with the `date` inside `result.json`, so a commit run after
midnight still belongs to the day the leads were scored for. A file with
no `held` list, an older day's file, or an earlier result of the same day
never empties the backlog. To correct the wording of a
lead delivered today, edit `why_now`, `opener` or `handoff_note` in
`result.json` and run `commit` again: it updates the ledger, the lead sheet
and the report's copy, and leaves the reps' own columns alone. (With a CRM,
update the record there too.) Do not edit the workspace CSV files by hand,
apart from adding rows to `exclusions.csv`. A
ledger written by an older version of the script is upgraded to the current
columns automatically.

### 11. Report and notify

Write your sections (see "The report") to
`<workspace>/reports/<date>.notes.md`, then:

```
python scripts/sdr.py report -w <workspace>
```

`report` builds the numbers, the funnel and the leads grouped by owner from
the workspace, and inserts your notes file. It can be run again at any time
without losing anything. Each owner's section is that rep's digest (contact
route, why now, opener, handoff note, task date, things to check): send or
draft it as `notifications` in `config.json` allows, and do not write a
separate digest file. If the workspace lives in a cloud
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
| A person looks like the owner of a do-not-contact email, but the email is not confirmed | Treat as do-not-contact. No lookup, no delivery. In "Needs your attention", propose adding their name to that row's `contact_name` column (if the file has no such column, `validate` says to add it). |
| Another person at a company where someone is do-not-contact | Deliver, with a line in the note. A do-not-contact entry with no person named covers the whole company. |
| A company cannot reach Warm even with a perfect contact | Spend nothing on it. `shortlist` drops it and remembers it. |
| A user or technical role is the only person found | Not a lead. Mention them in the note of a deliverable contact, or leave the company for another day. |
| A company operates in two of the rep territories | `country` is where the contact sits, or the head office when no source says. Record where the trigger happened in `routing_country`. Which one decides the owner is the team's choice in `routing.route_by`, not yours; the default is the contact's country. |
| A signal names a role but not the person, and you cannot confirm your contact is that person | Set `contact_unconfirmed: true`. Warm at most. |
| A lookup could not change a person's tier | Pay only while the cap allows; it is the first spend to cut. |
| A tool returned a phone number without saying what kind | Keep it, leave `phone_type` out, say "number unconfirmed" in the note. It does not make the lead Hot. |
| A fact has a tool as its only source | Fine for `fit`. As a signal, `tool:<name>` with the tool's date; no date, no signal. |
| A rumour or unsourced claim | Never in `signals`. One line in the note, marked unverified. |
| A job ad or page that shows the event but no date | Not a signal, and no date of your own. It may support a `fit` criterion; the note says the posting date is not shown. |
| The only address found is a shared mailbox (`info@`, `sales@`) | Keep it for the note. It is no contact route: the person needs a named email, their own phone or a profile link to be delivered. |
| The finder's address is on another company's domain | Keep it only with evidence both belong to the same company; otherwise leave the email empty. |
| `icp.md` and `config.json` disagree | `config.json` is what the scripts enforce; follow it today and report the mismatch. `validate` finds mismatched ids and title keywords; report any other you notice. |
| The run is short of target and the remaining candidates are weak | Deliver fewer. Say what was missing. |

## When things go wrong

| Problem | Do this |
|---|---|
| A data tool is out of credits or erroring | Use the next tool for that job in `config.json` `tools`. If none is left, continue with free research and deliver fewer. |
| A tool refuses a filter or caps results because of the plan | Not an error: do not retry. Search without that feature (split by city or sub-industry), and report the limit once under "Needs your attention". |
| The saved workspace could not be written back (drive upload or push failed) | Say so at the top of the report, name the files, and attach them. The next run must not start from yesterday's ledger. |
| Search returns the same companies as previous days | Change the angle: another trigger, sub-industry, city or size band. Note the exhausted recipe for the report. |
| Many candidates fail the same must-have | The search filter is looser than the ICP. Tighten the filter rather than paying to research misses. |
| Almost nothing reaches Hot | Report which blocker dominates (`no_fresh_signal`, `no_verified_contact`, `not_a_decision_role`, or scores a few points short). This is a tuning question for the user, not something to fix by lowering the bar mid-run. |
| CRM write fails | See "When a write fails" in `crm-and-routing.md`. |
| Code cannot be run | Apply `scoring.md` by hand and keep the ledger as a table. Say so in the report. |
| A command prints `error: unexpected ...` | A script fault or a damaged file. Do not edit workspace files by hand to get past it. Run `validate`. If the failure is before `commit`: deliver nothing and report the line. If it is after `commit` (in `report`): the leads are delivered and recorded; write the report yourself from `result.json`, put the error line at the top, and stop. |
| `validate` says ledger rows have a date that is not YYYY-MM-DD | A spreadsheet re-saved `ledger.csv` and rewrote the dates, so this month's deliveries are no longer counted. Deliver nothing. Restore the file from a backup, or write the `date` column back as YYYY-MM-DD when every row's day is certain (ask the user when a date such as 03/04/2026 could be read two ways), then run `validate` again. |
| The run is close to its time or tool-call limit | Stop sourcing, finish scoring, deliver what is ready, commit, report. A partial run that is committed is better than a full run that is lost. |
| Something looks wrong with the workspace (ledger empty or much smaller than the reports say, exclusions missing) | Deliver nothing and report it. A wrong ledger means duplicates and contacting clients. A ledger with rows but no past reports is not an alarm; reports may simply live elsewhere. |

Never make up for a shortfall by relaxing a must-have, accepting an
unverified email as verified, or delivering a nurture lead as Warm.

## The report

`report` writes the progress table, the funnel (sourced, shortlisted, scored,
delivered, nurture, held, drops by reason, credits), the split by owner, and
a section per owner with each lead's contact route, signal, why now, opener,
handoff note, task date and flags to check. In the progress table, "expected
before today" is the share of the monthly goal that the working days already
gone should have produced. You write the judgement, in
`reports/<date>.notes.md`, in `locale.language`, as four `##` sections with
these names translated, in this order (the file is inserted as it is, after
the progress table):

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
precheck    -> 24 worth a lookup; 7 not (2 already delivered, 1 probable do-not-contact, 4 over the per-company cap)
enrichment  -> 19 verified emails, 5 catch-all, 4 none
pipeline    -> 3 hot, 9 warm (5 delivered, 4 held), 6 nurture, 10 dropped
handoff     -> why_now, opener and note written on 8 leads
audit       -> 1 error (why_now too thin) fixed; 2 warnings checked
CRM         -> 8 created, 0 failed
commit      -> 8 in ledger, 6 nurture recorded, 4 held
report      -> "8 delivered (3 hot, 5 warm) against a target of 7. On pace."
```
