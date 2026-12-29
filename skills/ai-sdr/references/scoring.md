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
- Scoring by hand

## Candidate record

`shortlist` and `pipeline` read a JSON list of objects like this. Only an
identity (company or domain, or a person's email or LinkedIn URL) is required;
leave out anything unknown rather than guessing.

```json
{
  "company": "Acme Logistics",
  "domain": "acme-logistics.com",
  "country": "Egypt",
  "industry": "Last-mile delivery",
  "employees": 180,

  "contact_name": "Sara Hassan",
  "title": "Chief Operating Officer",
  "dmu_role": "economic_buyer",
  "email": "sara@acme-logistics.com",
  "email_status": "verified",
  "phone": "+20 10 0000 0000",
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
  "why_now": "Opened a Riyadh branch on 3 March and is hiring 12 drivers."
}
```

Field rules:

- `fit`: keys are the criterion ids in `config.json` `scoring.fit.criteria`.
  `true` = confirmed, `false` = confirmed not, missing or `null` = unknown.
- `anti_icp`: names of hard exclusion rules this company matches. Any entry
  disqualifies it.
- `signals[].type`: an id from `scoring.timing.signals`. Each needs a
  `source_url`, and a `date` (YYYY-MM-DD) unless the signal is evergreen.
- `email_status`: `verified`, `accept_all` (the server accepts any address,
  so it may still bounce) or `unverified`.
- `dmu_role`: `economic_buyer`, `decision_maker`, `champion`,
  `technical_evaluator`, `user` or `blocker`.
- For `shortlist`, records can be company-only (no person yet).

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
- Several signals of the same type count once (the best one). Different types
  add up, capped at 30.

**Reach (0 to 20).** Email: 12 if verified, 6 if accept-all, 2 if unverified.
Phone: 5. LinkedIn URL: 3. Capped at 20.

## Tiers

Checked in this order:

1. **Disqualified** if any `anti_icp` rule matched, or any must-have criterion
   is `false`.
2. **Hot** if all of these hold:
   - score at least `tiers.hot.min_score` (default 75)
   - at least one fresh dated signal with a source
   - reachable: a verified email or a phone number (an accept-all email
     counts only if `accept_catch_all` is true)
   - `dmu_role` is in `tiers.hot.roles`
   - no must-have criterion is unknown
3. **Warm** if the score is at least `tiers.warm.min_score` (default 50) and
   there is at least one contact route (email, phone or LinkedIn URL).
4. **Nurture** otherwise: recorded, not delivered, not counted.

A Warm lead that missed Hot for a reason other than score carries a
`not_hot_because:` flag naming the reason. Those flags are the fastest way to
see what to fix.

## Duplicate rules

A candidate is dropped, with the reason, if:

- its email, domain or normalised company name is in `exclusions.csv`
  (`excluded_client`, `excluded_open_deal`, `excluded_competitor`,
  `excluded_partner`, `excluded_dnc`)
- the same person was already delivered: same LinkedIn URL, same email, or
  same name at the same company (`already_delivered`)
- it scored Nurture within `dedupe.nurture_recheck_days` (`recently_evaluated`)
- it appears twice in today's batch (`duplicate_in_batch`)
- the company already has `dedupe.max_contacts_per_account` delivered
  contacts within `dedupe.account_cooldown_days` (`account_cap`)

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
`candidates_to_source` is the total target times `sourcing_multiplier`
(default 3), because roughly two in three candidates fall out along the way.

## Owner assignment

Hot leads are assigned first, highest score first. For each lead:

1. If the company already has an owner in the ledger, use that owner.
2. Otherwise take the active reps whose `segments` match the lead's country,
   industry and tier (empty lists match anything) and who are under
   `max_per_day`.
3. Among them, pick the one with the fewest leads of this tier this month
   divided by their `weight`.
4. If none is eligible, use `routing.fallback_owner`, or leave it unassigned
   and flag it.

## Scoring by hand

When code cannot run, keep a table with one row per candidate and these
columns, and fill them left to right:

| Company | Person | Excluded or duplicate? | Must-haves all true? | Fit pts | Signals (type, date, link) | Timing pts | Email status / phone / LinkedIn | Reach pts | Total | Decision role? | Tier |
|---|---|---|---|---|---|---|---|---|---|---|---|

Check the exclusion list and the ledger before researching a row any further.
State in the report that the run was scored manually, and keep the same
ledger columns so the script can take over later without conversion.
