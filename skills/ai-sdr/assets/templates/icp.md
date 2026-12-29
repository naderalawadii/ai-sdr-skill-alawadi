# Targeting model

> ICP, buying committee, Anti-ICP, trigger events and intent signals. This is
> the document every daily run reads before searching. Each criterion and
> signal has an `id`; the same ids carry the weights in `config.json`, so the
> two files must change together. Replace every TODO.

Approved by: TODO on TODO (date). Version: 1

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

## 3. Decision Making Unit (people)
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
Contacts to deliver per account: TODO (default 1 to 3, the buyer first)

## 4. Anti-ICP
Hard exclusions disqualify a company outright. Soft exclusions lower priority.

| Type | Rule | Why |
|---|---|---|
| hard | TODO | TODO |
| soft | TODO | TODO |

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
The concrete queries and filters that produced good leads, per tool. Add to
this list after every run that finds a productive query.
- TODO

## 9. Change log
| Date | Change | Reason (which feedback or numbers) |
|---|---|---|
| | | |
