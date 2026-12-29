# Building the targeting model

ICP, DMU, Anti-ICP, trigger events and intent signals: how to derive them, how
specific they must be, and how they become scoring rules.

## Contents
- The test every line must pass
- ICP
- DMU
- Anti-ICP
- Trigger events
- Intent signals
- Turning the model into `config.json`
- Presenting it for approval
- Worked example

## The test every line must pass

A targeting model is useful only if a search tool or a person reading a web
page can decide yes or no. Before writing a line, ask: *could I check this for
a company I have never heard of, in under two minutes, from public data or a
connected tool?*

| Fails the test | Passes |
|---|---|
| "Innovative companies that value quality" | "Logistics and last-mile delivery companies, 50 to 500 employees, HQ in Egypt, KSA or UAE" |
| "Decision makers" | "COO, Head of Operations, Fleet Manager; in Arabic: مدير العمليات، مدير الأسطول" |
| "Companies that are growing" | "Posted 3 or more driver or dispatcher jobs in the last 45 days" |

Write the "how to verify" for every criterion. If there is no way to verify
it, it does not belong in scoring; keep it as a note for the reps instead.

## ICP

The ICP describes companies, not people. Derive it from the best existing
clients (see `setup-interview.md` step 2), not from who the user wishes they
sold to.

Cover these dimensions, and drop any that do not separate good customers from
bad for this business:

- **Firmographic:** industry and sub-industry, headcount or revenue band,
  geography (HQ and where they operate), ownership (family business, VC
  backed, listed, government), age or stage.
- **Operational:** business model (B2B, B2C, marketplace, subscription), team
  that would use the product and its size, sales motion, number of locations.
- **Technographic:** tools in use that the offer complements or replaces, or
  whose presence proves maturity.
- **Situational:** a visible form of the problem (slow site, bad reviews
  mentioning the issue, manual process visible in job ads).

For each, decide **must have** or **nice to have**. Keep must-haves to three
or four; every extra one shrinks the reachable market sharply. Then check the
market is large enough for the goals: run the firmographic filters in a
company search tool and note the count in `icp.md`. As a rule of thumb the
pool of companies should be at least ten times the number of companies a
year of goals will use up (annual lead goal divided by contacts per account).
With no search tool connected yet, skip the count and add the open item
`targeting_approved: market count once a company search tool is connected`.

Rank segments. If two kinds of customer buy for different reasons, they are
two segments with their own triggers and message, and the daily run should
work the best one first.

## DMU

The Decision Making Unit is the set of people who take part in the purchase.
Getting the company right and the person wrong wastes the lead.

For each role, record titles, seniority, what they care about, and whether to
approach them first:

| Role | Who they are |
|---|---|
| `economic_buyer` | Controls the budget and signs. In small companies, the founder or GM. |
| `decision_maker` | Owns the problem and chooses the solution. Often the same person as above in SMEs. |
| `champion` | Feels the pain daily and will push internally. Often the best first contact. |
| `technical_evaluator` | Checks that it works and integrates. Can veto. |
| `user` | Will use it. Useful for insight, rarely for starting a deal. |
| `blocker` | Loses something if the deal happens (procurement, an incumbent's sponsor). Know them; do not lead with them. |

Practical points:

- **Titles vary by company size.** The buyer for the same product is the
  Founder at 20 people, the Head of Sales at 200 and the VP Revenue Operations
  at 2,000. Write title lists per size band if the ICP spans more than one.
- **Include local-language titles and common variants.** In MENA, the same
  person may be listed as "General Manager", "Managing Director", "CEO" or
  "المدير العام". Search tools match on text, so list them all.
- **List exclusions too:** intern, student, assistant, freelancer, consultant,
  and titles that share a keyword but not the job ("Sales Engineer" when the
  target is "Head of Sales").
- **Decide who to approach first**, and mark exactly one role "approach
  first" in `icp.md`: the champion when the pain is felt below the budget
  holder and the sale needs an internal push, the economic buyer when the
  company is small or the purchase is the buyer's own call. Put the same role
  in `dmu.approach_first`. A daily run looks for that role first and the
  economic buyer second, and when a company has more qualified people than
  `dedupe.max_contacts_per_account`, that order decides who is kept.
- **Decide contacts per account.** Default two. Set
  `dedupe.max_contacts_per_account` and write the same number in `icp.md`.
- **Decide which roles are leads at all** (`dmu.deliverable_roles`). People in
  the other roles are not delivered; they are context for the note.
- **One role per person.** When someone is both champion and decision maker,
  record the more senior role: economic buyer, then decision maker, then
  champion. When the user names only who signs and who pushes, the signer is
  the economic buyer, the pusher is the champion, and the decision-maker row
  says "same person as the economic buyer" until the user says otherwise.
- The roles listed under `scoring.tiers.hot.roles` are the only ones that can
  make a lead Hot.

## Anti-ICP

Who not to sell to, written as checkable rules with the reason, so nobody
"fixes" the rule later without knowing why it exists.

Sources: bad past customers, lost-deal reasons, segments the offer cannot
serve (wrong country, wrong language, below minimum size, regulated sectors
the company is not licensed for).

- **Hard exclusions** disqualify outright: give the rule a name, list it in
  `config.json` under `anti_icp.hard`, and put that name in a matching
  candidate's `anti_icp` list. Or encode it as a must-have that fails.
- **Soft exclusions** are for customers worth having but not worth a rep's
  first call of the day (long tenders, many approvals, small deals). Name
  the rule, list it under `anti_icp.soft`, and put the name in the
  candidate's `anti_icp` list the same way: the script then delivers the
  lead as Warm at most, never Hot, with `soft_exclusion:<rule>` shown to the
  rep. If the user would rather never see them, the rule is hard.

Typical hard exclusions: below a minimum size, agencies and resellers when the
offer is for end customers, government entities when the company cannot bid,
companies that just signed a multi-year deal with a competitor, sanctioned
markets.

## Trigger events

A trigger is something that *happened to the company* and creates or sharpens
the need. It answers "why now". Start from the user's own wins: what had just
happened before each client bought?

| Family | Examples | Typical sources |
|---|---|---|
| Money | Funding round, acquisition, new budget year, big contract win | News, press releases, company blog, funding databases |
| People | New executive in the buying role, founder hire of first X | LinkedIn posts, press, "job change" filters in data tools |
| Hiring | Job ads for the team the product serves, or mentioning the problem | Company careers page, job boards |
| Growth | New office, new country, new product line, new branch count | News, website changes, maps listings |
| Change | Tool migration, rebrand, new website, new regulation or deadline | Technographic tools, changelogs, regulator sites |
| Pain | Public outage, bad reviews about the problem, a complaint post | Review sites, social posts, app store reviews |

For each trigger write: the `id`, why it creates a need for *this* offer, where
to look, and how long it stays fresh. A funding round is useful for about 90
days; a job ad for about 45; a website visit for about two weeks.

## Intent signals

A signal is something the company or person *does* that suggests they are
looking. Weaker than a trigger on its own, strong in combination.

- **First party** (the user's own data, strongest): demo or pricing page
  visits, form fills that went nowhere, email replies, webinar attendance,
  closed-lost deals now past their contract end date. Needs a connector to the
  website analytics, visitor identification tool, CRM or marketing platform.
- **Second party:** engagement with the user's or a competitor's posts,
  reviews left on a competitor, membership of a relevant community.
- **Third party:** topic research spikes from intent data vendors, technology
  installs, comparison-page activity.

Be honest in `icp.md` about which signals are actually obtainable with the
tools connected. A signal nobody can observe should not carry points.

## Turning the model into `config.json`

The model has to be mirrored into scoring, with matching ids:

- Each ICP criterion becomes an entry in `scoring.fit.criteria` with an `id`,
  a `label`, a `weight` and `must_have`. Weights are relative; give the
  criteria that best separated good clients from bad the largest weights.
- Each trigger and intent signal becomes an entry in
  `scoring.timing.signals` with `points` and `window_days` (`null` for
  evergreen facts such as technology in use). Give the most points to the
  events that preceded the user's real wins.
- Tier thresholds and the roles that count as decision roles go in
  `scoring.tiers`.
- The title exclusion keywords from the DMU section go in
  `dmu.exclude_title_keywords`, in every language the market uses. A title
  containing one is disqualified automatically. Matching is on whole words
  and phrases: "intern" does not catch "International" or "Internal". You do
  not need to list variants: English plurals and -er forms ("interns",
  "freelancer") and Arabic words with the article or a feminine ending
  ("المستشار", "مستشارة" for "مستشار") are caught by the base word.
- Some senior titles contain an excluded word: "Assistant General Manager"
  is a deputy, "Head of Student Affairs" runs a department. List the ones
  this market uses in `dmu.keep_title_phrases`; a title containing one of
  them is never dropped for a keyword. Check the template's list against the
  DMU table, and test doubtful titles by putting them through `precheck`.
- The order in which to work the segments stays in `icp.md` section 2, in
  words; the daily run reads it there.
- The roles worth delivering as leads go in `dmu.deliverable_roles`
  (default: economic buyer, decision maker, champion). People in other roles
  are context for the note, not leads. The number of contacts per company
  goes in `dedupe.max_contacts_per_account`; write the same number in
  `icp.md`.
- Keep in `scoring.timing.signals` only the signals something can observe.
  Web search counts: news, careers pages and company sites cover funding,
  expansion, leadership changes, hiring and public statements, so those stay
  even before any tool is connected. Remove the ones that need data nobody
  has: the template ships `inbound_interest` and `website_visit`, which need
  first-party data, and technology signals need a technographic tool. List
  what you removed in `icp.md` as "not active yet", and revisit the list
  after step 5, where each signal that stayed is tried once for real: a
  signal the connected tools cannot put a date on is not active either. A
  job ad with no posting date is the usual case.
- Give every Anti-ICP rule, hard and soft, a short name in `icp.md` (for
  example `ride_hailing_platform`), and list the names in `config.json`
  under `anti_icp.hard` and `anti_icp.soft`. The name is what goes in a
  candidate's `anti_icp` list; `config.json` decides whether it disqualifies
  or caps at Warm, and a name it does not list is treated as hard and
  flagged. Use an `anti_icp` name for "never, whatever else is true",
  and a must-have criterion for "required, and may be unknown at first". Do
  not encode the same rule both ways: when a hard rule is held as a must-have
  ("under 50 employees" as `company_size`), write `must_have:<criterion id>`
  in its Rule name column.
- The title keywords on the "Title keywords to exclude" line of `icp.md` and
  the list in `dmu.exclude_title_keywords` must be the same words; `validate`
  compares them.
- When the user's definition of Hot names a kind of evidence ("only when
  they are hiring for it", "funding alone is not enough"), put those signal
  types in `scoring.tiers.hot.requires_signal_types` (with
  `or_signal_count: 2` when the user adds "or two triggers together") and
  say so in the Hot definition in `icp.md`. Do not try to get the same effect from points
  alone: a verified email, a direct phone and LinkedIn add 20 points
  between them, so a weak signal still reaches Hot on a well-documented
  contact. `simulate` shows this case as a finding when the list is empty.
- `validate` warns when an id scored in `config.json` is not explained in
  `icp.md`. Keep the two in step.
- Then set `"_template": false` and run `validate`.

The split is 50 points for fit, 30 for timing and 20 for reach. Change the
`max` values only if the user has a reason, for example a business where
timing is everything.

## Presenting it for approval

Before showing anything, write `icp.md`, mirror it into `config.json` and
run `python scripts/sdr.py simulate -w <workspace>`. Fix each of its
`findings` by changing weights or thresholds; keep one only when changing it
would break something the user asked for, and then it goes on the page for
them to accept. This way one yes covers the model and its scoring.

**What Hot and Warm mean here** is part of the model (`icp.md` section 7 and
`scoring.tiers`). Offer the defaults and let the user edit:
- Hot: strong ICP fit, a fresh trigger or intent signal with a source, and a
  verified email or direct phone for a decision role. A rep should act today.
  A switchboard number does not count as direct.
- Warm: good fit and a way to reach someone relevant, but no fresh signal
  yet, or the contact is not confirmed as a decision maker. Worth a sequence,
  not a same-day call.

Show the model as a one-page summary in the user's language, not as the raw
file:

1. "Your best customers look like this" (three or four bullets, with the
   client evidence).
2. "So we will target" (the ICP table, must-haves marked).
3. "We will approach these people" (DMU, first contact marked).
4. "We will never contact" (Anti-ICP and exclusion counts).
5. "We will treat these as a reason to reach out now" (triggers and signals,
   and which ones the current tools can actually see).
6. "This gives a market of about N companies" (the count).
7. Two or three real example companies that match, as a sanity check. Run the
   exclusion check on them first.
8. "A lead is Hot when ..., Warm when ..." (the wording above, as agreed).
9. "In practice this means" (each `expect` line from `simulate` in plain
   words, for example "a company that matches everything but has no news and
   no email yet waits until we find one", and any finding you could not fix).

Items 6 and 7 need a search tool. If none is connected yet, say so, present
the rest, and add them as open items; they do not hold up the approval.

Ask what looks wrong rather than whether it looks right. Revise (and re-run
`simulate` when a weight, threshold or rule changed), and when the user says
yes, record their name and the date on the approval line in `icp.md` and set
`targeting_approved`. Approval is the user's yes to what they were shown; a
later session must not ask for it again unless the model changes, and when
it does (a weight, a threshold, a rule, a role), show the change and ask
again. Until the user has answered, the flag stays false and the question is
the first open item.

## Worked example

A company selling fleet-tracking software in Egypt and Saudi Arabia.

- **Evidence:** 38 clients; the 9 best by revenue are all last-mile delivery
  or FMCG distributors with 30 to 400 vehicles.
- **ICP:** industry in {last-mile delivery, FMCG distribution, cold chain}
  (must); 50 to 1,000 employees (must); operates in EG or KSA (must); owns its
  fleet rather than outsourcing (nice); job ads mention dispatch or route
  planning (nice).
- **DMU:** economic buyer = COO or GM; champion = Fleet Manager or Head of
  Operations; technical evaluator = IT Manager; blocker = the existing
  telematics vendor's internal sponsor.
- **Anti-ICP:** fewer than 15 vehicles (hard: deal too small to serve);
  ride-hailing platforms (hard: drivers own the vehicles); government fleets
  (soft: 12-month tender cycle).
- **Triggers:** `expansion` new branch or city, 90 days; `hiring_relevant_roles`
  three or more driver or dispatcher ads, 45 days; `leadership_change` new COO
  or Fleet Manager, 90 days; `funding`, 90 days.
- **Signals:** `website_visit` pricing page, 14 days; `public_pain_statement`
  reviews complaining of late deliveries, 60 days; `tech_in_use` a competitor's
  tracking app visible in driver job ads, evergreen.
- **Hot:** all must-haves, a fresh trigger with a link, verified email or
  direct phone for the COO, GM or Fleet Manager.
