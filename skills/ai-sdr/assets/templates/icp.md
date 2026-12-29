# Targeting model

> ICP, buying committee, Anti-ICP, trigger events and intent signals. This is
> the document every daily run reads before searching. Each criterion and
> signal has an `id`; the same ids carry the weights in `config.json`, so the
> two files must change together. Replace every TODO.

Approved by: TODO (the user's name) on TODO (date). Version: 1

## 1. Evidence base
What the model was derived from: number of existing clients analysed, which
ones are the best customers and why (revenue, retention, speed to close,
referrals), and which facts are assumptions still to be tested.
- TODO

## 2. Ideal Customer Profile (companies)
| id | Criterion | Target values | Must have? | How to verify |
|---|---|---|---|---|
| industry | Industry | TODO | yes | TODO |
| company_size | Headcount / revenue | TODO | yes | TODO |
| geography | Countries, cities | TODO | yes | TODO |
| business_model | Business model | TODO | no | TODO |
| pain_evidence | Visible sign of the problem | TODO | no | TODO |

Segments, best first (each can have its own message and owner):
1. TODO

Spelling used on candidate records, so routing matches: industry values are
written exactly as in `team[].segments.industries` in config.json (TODO: list
them). `country` is where the contact sits.

## 3. Decision Making Unit (people)
Mark exactly one role "yes" under Approach first, and put the same role in `dmu.approach_first` in config.json.

| Role in the deal | Typical titles (and Arabic / local equivalents) | Seniority | What they care about | Approach first? |
|---|---|---|---|---|
| economic_buyer | TODO | | | |
| champion | TODO | | | |
| decision_maker | TODO | | | |
| technical_evaluator | TODO | | | |
| user | TODO | | | |
| blocker | TODO | | | no |

Title keywords to search: TODO
Title keywords to exclude (interns, students, assistants, consultants...): TODO
(One line, comma-separated, the same words as `dmu.exclude_title_keywords` in config.json; `validate` compares them.)
Senior titles to keep even though they contain one of those words (`dmu.keep_title_phrases`): TODO
Roles that are delivered as leads (must equal `dmu.deliverable_roles` in config.json): TODO
Contacts to deliver per account (must equal `dedupe.max_contacts_per_account`): TODO (default 2; the role marked "approach first", then the economic buyer)

## 4. Anti-ICP
Hard exclusions disqualify a company outright. Soft exclusions are delivered
as Warm at most, never Hot, with the rule shown to the rep. Every rule name
is also listed in `config.json` under `anti_icp.hard` or `anti_icp.soft`.

| Type | Rule name (goes in a candidate's `anti_icp` list) | Rule | Why |
|---|---|---|---|
| hard | TODO_rule_name (or `must_have:<criterion id>` when the rule is held as a must-have) | TODO | TODO |
| soft | TODO_rule_name | TODO | TODO |

Always excluded, whatever the fit: existing clients, open deals, competitors,
partners and anyone on the do-not-contact list (`exclusions.csv`).

## 5. Trigger events
Things that happen to a company that make now a good time.

| id | Event | Why it creates a need | Where to find it | Fresh for (days) |
|---|---|---|---|---|
| funding | TODO | | | 90 |
| leadership_change | TODO | | | 90 |
| hiring_relevant_roles | TODO | | | 45 |
| expansion | TODO | | | 90 |
| tech_change | TODO | | | 120 |

## 6. Intent signals
Things a company or person does that show interest in solving the problem.

| id | Signal | Party (1st / 2nd / 3rd) | Where to find it | Fresh for (days) |
|---|---|---|---|---|
| inbound_interest | TODO | 1st | | 14 |
| website_visit | TODO | 1st | | 14 |
| public_pain_statement | TODO | 3rd | | 60 |
| tech_in_use | TODO | 3rd | | evergreen |

## 7. Tier definitions
- Hot: TODO (default: strong fit, a fresh trigger or intent signal with a
  source link, and a verified way to reach a decision role)
- Warm: TODO (default: good fit and a contact channel, but no fresh signal or
  not yet a verified decision role)
- Nurture: fits, not ready. Recorded, re-checked later, never counted.

## 8. Search recipes
The concrete queries and filters that produced good leads, per tool, with the
date each was last run and what it returned. Start from
`references/search-recipes.md`. Unattended runs propose additions in their
report; add the ones that worked here at the weekly review.
- TODO

## 9. Change log
| Date | Change | Reason (which feedback or numbers) |
|---|---|---|
| | | |
