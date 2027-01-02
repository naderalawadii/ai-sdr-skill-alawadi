# Candidate records and scoring

The data contract for `scripts/sdr.py`, and the scoring rules written out so
they can be explained to a user or applied by hand when code cannot run.

## Contents
- Candidate record
- Score = fit + timing + reach
- Tiers
- Duplicate rules
- Daily quota
- Owner assignment
- The audit
- Outcomes and stats
- Reading the output (flags, summary counts, config keys easy to miss)
- Scoring by hand

## Candidate record

`shortlist` and `pipeline` read a JSON list of objects like this. Only an
identity (company or domain, or a person's email or LinkedIn URL) is required;
leave out anything unknown rather than guessing.

```json
{
  "company": "Acme Logistics",
  "domain": "acme-logistics.test",
  "country": "Egypt",
  "industry": "Last-mile delivery",
  "employees": 180,

  "contact_name": "Sara Hassan",
  "title": "Chief Operating Officer",
  "dmu_role": "economic_buyer",
  "email": "sara@acme-logistics.test",
  "email_status": "verified",
  "phone": "+20 10 0000 0000",
  "phone_type": "direct",
  "linkedin_url": "https://www.linkedin.com/in/sara-hassan",

  "fit": {"industry": true, "company_size": true, "geography": true,
          "business_model": true},
  "anti_icp": [],
  "signals": [
    {"type": "expansion", "date": "2026-03-03",
     "source_url": "https://example.com/news/acme-riyadh",
     "note": "Opened a Riyadh branch"}
  ],

  "sources": ["web_search", "hunter"],
  "why_now": "Opened a Riyadh branch on 3 March and is hiring 12 drivers.",
  "opener": "Saw the Riyadh launch. How are you planning dispatch for the new fleet?",
  "handoff_note": "Runs operations and signs for tooling. ..."
}
```

Field rules:

- `fit`: keys are the criterion ids in `config.json` `scoring.fit.criteria`.
  `true` = confirmed, `false` = confirmed not, missing or `null` = unknown.
  A tool that looked and answered "none" or "0" confirms `false`; a field the
  tool left empty or `null` is unknown.
- `anti_icp`: names of the Anti-ICP rules this company matches, as written
  in `icp.md` section 4 and listed in `config.json` under `anti_icp.hard` and
  `anti_icp.soft`. A hard rule disqualifies. A soft rule keeps the lead out
  of Hot and adds `soft_exclusion:<rule>`. A name `config.json` does not list
  is treated as hard and flagged `anti_icp_rule_not_in_config`.
- `signals[].type`: an id from `scoring.timing.signals`. Each needs a
  `source_url`, and a `date` (YYYY-MM-DD) unless the signal is evergreen.
  `source_url` is the page you read, or `tool:<name>` when a data tool
  returned the fact and there is no page. Anything else ("n/a", "unknown",
  a sentence) is not a source: the signal earns nothing and is flagged
  `signal_source_is_not_a_link_ignored`.
- `email_status`: what the verifier said. The script reads `verified`,
  `valid` and `deliverable` as **verified**; `accept_all`, `catch-all` and
  `risky` as **accept-all** (the server accepts any address, so it may still
  bounce); `invalid`, `undeliverable` and `not_found` as **no email**; and
  anything else as **unverified**. `"accept_all": true` beside a "valid"
  status makes it accept-all. A shared mailbox (`info@`, `sales@`, `hr@`)
  becomes **generic**: it is kept for the note, earns no points and is not a
  contact route; role mailboxes such as `ceo@` and `procurement@` count as
  shared too. A status that says the address was guessed or built from a
  pattern discards the address (`guessed_email_discarded`), and an address
  the verifier rejected is not kept. Results and the ledger carry one of
  `verified`, `accept_all`, `unverified`, `generic` or `not_found`.
- `dmu_role`: `economic_buyer`, `decision_maker`, `champion` and so on.
  "Economic Buyer" and "decision-maker" are read as the same roles.
- `fit` values are `true`, `false` or left out. The words "true"/"yes" and
  "false"/"no" are accepted; anything else counts as unknown.
- `phone_type`: `direct` or `mobile` when the source says the number is the
  person's own; `switchboard` for a main company line, which is kept for the
  note but earns no points. Leave it out when the source does not say: the
  number then earns its points but does not make the lead reachable for Hot,
  and `audit` reminds you.
- `contact_unconfirmed`: set to `true` when the signal is about a person (a
  new COO was appointed) and you could not confirm that this contact is that
  person. The lead keeps its points but cannot be Hot.
- `dmu_role`: `economic_buyer`, `decision_maker`, `champion`,
  `technical_evaluator`, `user` or `blocker`. One role per person: when
  someone is both champion and decision maker, use the more senior role.
- `country`: where the contact sits; when no source says, the country of
  the company's head office. Routing reads it, and understands common
  spellings (Egypt, EG, مصر; Saudi Arabia, KSA, السعودية; UAE, and so on).
- `routing_country`: where the trigger happened, when that is a different
  country. Always record it when you know it. It changes the owner only if
  `routing.route_by` is `trigger_country`; otherwise the lead is routed by
  `country` and carries a `routing_country_ignored` flag.
- `sources`: the tools and pages that supplied a field on this record. A
  lookup that returned nothing is not a source.
- `why_now`, `opener`, `handoff_note`: written by you after `pipeline`, on
  the leads in `deliver` (see `daily-run.md` step 8).
- For `shortlist`, records are company-only (no person yet). Its output
  records can be passed to `pipeline` as they are, with people added.

## Score = fit + timing + reach

Default maximum 100: fit 50, timing 30, reach 20. All numbers come from
`config.json` and can be changed there.

**Fit (0 to 50).** Add the weights of the criteria that are `true`, divide by
the total weight of all criteria, multiply by 50. Unknown counts as not
earned.

**Timing (0 to 30).** For each signal type present:
- No `source_url`: ignored. An unsourced signal earns nothing.
- Evergreen signal (`window_days` is null): full points, but it does not
  count as "fresh".
- Dated signal: full points if its age is within the first half of its
  window, half points in the second half, nothing once the window has passed.
  A date in the future is ignored (usually a mis-read page).
- Several signals of the same type count once (the best one). Different types
  add up, capped at 30.

**Reach (0 to 20).** Email: 12 if verified, 6 if accept-all, 2 if unverified.
Phone: 5 (a switchboard number earns nothing). LinkedIn URL: 3.
Capped at 20. A shared inbox (`info@`, `sales@`,
`contact@` and similar) scores as unverified whatever the verifier says: it
may be deliverable, but it does not reach this person.

## Tiers

Checked in this order:

1. **Disqualified** if a hard `anti_icp` rule matched, any must-have
   criterion is `false`, the job title contains a keyword from
   `dmu.exclude_title_keywords`, or `dmu_role` is set and is not in
   `dmu.deliverable_roles`. Keywords match whole words and phrases, so
   "intern" does not catch "International"; English plurals and -er forms and
   Arabic articles and feminine endings are folded, so "freelance" catches
   "Freelancer" and "مستشار" catches "المستشارة". A title containing a phrase
   from `dmu.keep_title_phrases` ("Assistant General Manager") is never
   dropped for a keyword. Every reason that applies is listed. At the
   shortlist stage a company is also dropped when it could not reach Warm
   even with a perfect contact and every unknown criterion confirmed
   (`cannot_reach_warm`). A company that reaches Warm only if its unknown
   criteria turn out true stays in, flagged `needs_fit_check:<ids>`: check
   those criteria from a second source before paying for its people.
2. **Hot** if all of these hold:
   - score at least `tiers.hot.min_score` (default 75)
   - at least one fresh dated signal with a source
   - when `tiers.hot.requires_signal_types` lists signal types, at least one
     counted signal of a listed type. Use it when the user's rule is "Hot
     only on intent" or "a funding round alone is not Hot": weights cannot
     express that reliably, because a strong contact route adds up to 20
     points. Empty (the default) means any fresh signal will do. For "that
     signal, or two others together", also set `tiers.hot.or_signal_count`
     to 2: that many different fresh signal types then stand in for a listed
     one. The flag on a lead it holds back is
     `not_hot_because:needs_signal:<types>`.
   - reachable: a verified email, or a phone number labelled `direct` or
     `mobile` (an accept-all email counts only if `accept_catch_all` is true)
   - `dmu_role` is in `tiers.hot.roles`
   - no must-have criterion is unknown
   - `contact_unconfirmed` is not set
   - no soft `anti_icp` rule matched
3. **Warm** if the score is at least `tiers.warm.min_score` (default 50) and
   there is at least one contact route (email, phone or LinkedIn URL).
4. **Nurture** otherwise: recorded, not delivered, not counted.

A Warm lead carries one `not_hot_because:` flag for each thing that kept it
out of Hot: `score_73_of_75`, `no_fresh_signal`, `no_verified_contact`,
`not_a_decision_role`, `unverified_must_have`, `contact_unconfirmed`,
`soft_exclusion`, `needs_signal:<types>`. Those flags are the fastest way to see what to fix, and
near misses on score are worth a line in the report.

**Check the thresholds against the weights.** After setting weights in setup,
run `python scripts/sdr.py simulate -w <workspace>`. It scores made-up leads
with the real config and writes nothing: the ideal lead, a full-fit company
with each signal on its own, once with only a verified email and once with
every contact route (verified email, direct phone and LinkedIn), pairs of
signals, full fit with no signal, full fit minus each nice-to-have reached
only through LinkedIn, and a company with nothing but the must-haves. The
output has two lists:

- `findings`: results that contradict what most people mean by Hot and Warm
  (the ideal lead is not Hot; a signal that makes a lead Hot only when a
  direct phone happens to be found as well, so the tier depends on the
  contact route and not on the signal; a fresh signal too weak to make an
  otherwise ideal lead Hot whatever is found; a full-fit company with a
  LinkedIn profile that is not Warm). Fix each by changing weights or
  thresholds, or, when the user means "Hot needs this kind of signal", by
  naming those signals in `tiers.hot.requires_signal_types`. Keep one only
  if the user accepts it in plain words, and record that in the `icp.md`
  change log. The template's own weights produce no findings.
- `expect`: how the model behaves, with nothing to fix (which signals make a
  lead Hot on their own; which never do because of
  `requires_signal_types`; that two weaker signals add up to Hot together;
  an evergreen signal never makes a lead Hot alone; a company missing a
  nice-to-have, with no signal and only LinkedIn, waits in Nurture; whether
  a must-haves-only company can be Hot; what a soft exclusion does). Read
  these to the user in
  plain words as part of the approval ("a company that matches everything
  but has no visible pain will not be delivered until we find an email").

Run it before asking for approval in step 3, and again whenever a weight,
threshold or rule changes.

## Duplicate rules

A candidate is dropped, with the reason, if:

- its email, domain or normalised company name is in `exclusions.csv`
  (`excluded_client`, `excluded_open_deal`, `excluded_competitor`,
  `excluded_partner`, `excluded_dnc`). `client`, `open_deal`, `competitor`
  and `partner` rows exclude the whole company. A `dnc` row excludes the
  whole company when it names nobody, and only that person when it has an
  `email`, `contact_name` or `linkedin_url`. Names match without accents,
  a title in front ("Dr.", "د."), a middle initial or the order
  ("Hassan, Sara"); an Arabic and a Latin spelling do not match each other.
- the row has a company name but no domain, and the candidate's name starts
  with it or the reverse, such as "Norvik" and "Norvik Technologies"
  (`excluded_*_probable`)
- the person has no email yet, works at the domain of a do-not-contact
  address, and their name matches the part before the @
  (`excluded_dnc_probable`)
- the same person was already delivered: same LinkedIn URL, same email, or
  same name at the same company, whether the company was written with its
  domain or only its name (`already_delivered`); two records in one batch
  that share an email or a profile are one person (`duplicate_in_batch`)
- the company's domain, a subdomain of it, or the email's domain is on the
  exclusion list
- it scored Nurture within `dedupe.nurture_recheck_days`
  (`recently_evaluated`), unless something new is known about the person: a
  sourced signal newer than that day, or an email or phone the ledger row
  did not have
- it appears twice in today's batch (`duplicate_in_batch`)
- the company already has `dedupe.max_contacts_per_account` delivered
  contacts within `dedupe.account_cooldown_days`, or more people qualified
  today than the slots left (`account_cap`). The cap is applied after
  scoring, so the order of the input does not matter: Hot leads are kept
  first, then one person per role before a second in the same role, in the
  order `dmu.approach_first` (if set), `dmu.deliverable_roles`, then score.
- it is a company-only record for a company with delivered contacts inside
  the cooldown, and it carries no sourced signal newer than the last delivery
  (`account_in_cooldown`). With a newer signal it comes back, marked with
  `already_delivered_here` and `contact_slots_left`.
- it is a company-only record that `shortlist` rejected on an earlier day
  (`recently_rejected`): for `dedupe.disqualified_recheck_days` (default 180)
  after a failed must-have or Anti-ICP match, and for
  `dedupe.nurture_recheck_days` after `cannot_reach_warm`. A newer sourced
  signal reopens it. These are kept in `seen.json`.

Company names are compared after lower-casing and removing punctuation and
legal forms (Inc, LLC, Ltd, GmbH, FZ-LLC, شركة, مؤسسة ...), with Arabic letter
variants folded (أ إ آ to ا, ة to ه, ى to ي). Domains are compared without
`www`, protocol or path. Free mailbox domains (gmail.com and similar) are
never treated as a company domain.

## Daily quota

For each tier:

```
remaining      = monthly goal - delivered so far this month
days left      = working days from today to month end, including today
today's target = round up (remaining / days left)
cap            = round up (monthly goal / working days in month × max_daily_multiplier)
target         = the smaller of the two; 0 on non-working days
```

The cap stops a bad week turning into one huge, low-quality catch-up run.
In the month of `goals.start_date`, the monthly goal is prorated to the
working days from that date, so a run that starts on the 20th is not told it
is three weeks behind. When `goals.start_date` is empty, the start is the
first day anything was recorded in the ledger, or today for a workspace that
has never run, so a pilot late in the month is measured the same way. Set
`goals.start_date` when the schedule starts (setup step 7) if that should be
a different day.
`candidates_to_source` is the total target times `sourcing_multiplier`
(default 3), because roughly two in three candidates fall out along the way.

## Owner assignment

Hot leads are assigned first, highest score first. For each lead:

1. If the company already has an owner in the ledger, use that owner.
2. Otherwise take the active reps whose `segments` match the lead's country
   (`country`, or `routing_country` when `routing.route_by` is
   `trigger_country`), industry and tier (empty lists match anything) and who
   are under `max_per_day`. Countries match across common spellings;
   industries must be spelled the way `segments.industries` spells them.
3. Among them, pick the one with the fewest leads of this tier this month
   divided by their `weight`.
4. If none is eligible, use `routing.fallback_owner`, or leave it unassigned
   and flag it.

Each lead also gets `task_due`: today plus `crm.task_due_days` for its tier,
counted in working days.

## The audit

`audit` re-checks every lead in `deliver` just before delivery. Errors (must
fix): no contact name, placeholder-looking name or domain, invalid email, no
contact route, no `sources`, `why_now` missing or under about 25 characters,
a tier better than the record scores, a Hot lead with no dated sourced
signal, a lead now on the exclusion list, the same lead twice. Warnings
(check): email domain differs from the company domain, personal or generic
mailbox, no title, no `dmu_role`, no owner, no opener, another person at the
company is do-not-contact, a signal source that is neither a link nor
`tool:<name>`, a phone with no `phone_type`, `contact_unconfirmed`, and a
country outside `markets.countries` on a lead whose geography is marked
true.

## Outcomes and stats

`outcomes.csv` has one row per lead sales has touched: `lead_id` or `email`,
`outcome` (`not_contacted`, `contacted`, `replied`, `meeting`, `qualified`,
`won` or `disqualified`), `reason`, `updated`. Record the furthest stage
reached. Without a CRM, reps fill the `outcome` column of `lead-sheet.csv`
instead and `stats` reads it from there. Free text is read where its
meaning is plain ("Meeting booked", "اجتماع", "Won!"; "no reply" and
"ما ردش" count as contacted); anything else, such as "not interested", is
listed under `outcomes_not_understood` instead of being counted as a stage.
`stats` joins outcomes to the ledger and reports delivered, meetings,
disqualified and rates by tier, signal, source, DMU role and owner.

## Reading the output

Every scored record carries `flags`. They say why a number is what it is;
quote them in the report notes instead of guessing.

| Flag or reason | Meaning |
|---|---|
| `not_hot_because:<why>` | Scored Warm; the reason it is not Hot (score, no fresh signal, no verified contact, role, signal type) |
| `cannot_reach_warm:best_possible_X_of_Y` | Even with a verified email and a phone it stays under Warm; do not spend a lookup |
| `unknown_must_have:<ids>` | A must-have criterion was left out of `fit`; research it, it is not a pass |
| `unknown_signal_type:<type>` | The signal's `type` is not in `scoring.timing.signals`; no points |
| `stale_signal:<type>` | Dated outside its `window_days`; no points |
| `signal_without_date_ignored`, `signal_without_source_ignored`, `signal_source_is_not_a_link_ignored`, `signal_dated_in_future_ignored` | The signal lacks what makes it checkable; no points |
| `fit_is_not_an_object_ignored` | `fit` was not `{"criterion_id": true/false}`; fit scored as unknown |
| `signals_is_not_a_list_ignored` | `signals` was text, not a list of objects; no timing points |
| `generic_mailbox_not_counted_as_verified` | A shared or role mailbox; no email points |
| `invalid_email_ignored`, `guessed_email_discarded` | The address failed verification or was built from a pattern; not kept |
| `switchboard_phone_not_counted` | The number is a company line, not this person's |
| `role_not_delivered:<role>` | The `dmu_role` is not in `dmu.deliverable_roles` |
| `account_reopened_by_new_signal` | The company already has delivered contacts; `already_delivered_here` names them and `contact_slots_left` says how many more may go |
| `no_identity` | The record has no company, domain, email or LinkedIn URL |

`best_possible` on a record is its score if every contact route were found.
In summaries: `waiting_for_lookup` counts people who would qualify with an
email and have not been looked up; `not_needed_today` (precheck) are good
candidates beyond today's quota, left for the next run without spending;
`crm_writes_not_confirmed` (commit) are leads whose CRM write was never
marked `synced` or given a `crm_id`, so they were queued, not recorded.

Config keys that are easy to miss:

- `locale.work_days`: three-letter day names (`sun` … `sat`). Quota, task
  dates and "nothing is due today" all follow it, with `locale.holidays`.
- `scoring.reach.points`: `email_verified`, `email_accept_all`,
  `email_unverified`, `phone` (a direct or mobile number) and `linkedin`.
- `scoring.tiers.hot.requires_fresh_signal` and `requires_reachable`
  (both true unless set to false): Hot needs a dated signal inside its
  window, and a verified email or a direct phone.
- Keys starting with `_` (`_readme`, `_template`) are notes for people; the
  script reads only `_template`, to know the file was never tailored.

## Scoring by hand

When code cannot run, keep a table with one row per candidate and these
columns, and fill them left to right:

| Company | Person | Excluded or duplicate? | Must-haves all true? | Fit pts | Signals (type, date, link) | Timing pts | Email status / phone / LinkedIn | Reach pts | Total | Decision role? | Tier |
|---|---|---|---|---|---|---|---|---|---|---|---|

Check the exclusion list and the ledger before researching a row any further.
State in the report that the run was scored manually, and keep the same
ledger columns so the script can take over later without conversion.
