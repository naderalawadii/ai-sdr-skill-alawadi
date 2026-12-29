# Review and tuning

A targeting model that never changes slowly gets worse. This is how the SDR
learns from what the sales team did with its leads.

## Weekly review

Run it when asked, or as a second weekly schedule if the user wants one.

1. **Pull outcomes.** From the CRM, read the current status of every lead
   whose source is `crm.lead_source_value` delivered in the last 30 days:
   contacted or not, replied, meeting booked, qualified, disqualified and the
   reason, deal opened, deal value. Without a CRM, read the `status` and
   `outcome` columns the reps fill in.
2. **Write them to `outcomes.csv`** (columns `lead_id` or `email`,
   `outcome`, `reason`, `updated`; outcome values are listed in
   `scoring.md`), then run `python scripts/sdr.py stats -w <workspace>
   --days 30`. (With no CRM, the reps' `outcome` column in `lead-sheet.csv` is
   read directly.) It joins outcomes to the ledger and gives delivered, meetings,
   disqualified and rates by tier, signal, source, DMU role and owner, plus
   the disqualification reasons ranked.
3. **Answer five questions:**
   - Are Hot leads converting better than Warm? If not, the Hot definition is
     not measuring anything.
   - Which signal types led to meetings, and which never did?
   - Which fit criteria do the disqualified leads share?
   - Which data source produced bounced emails or wrong people?
   - Are leads being worked? Untouched Hot leads after two working days are a
     process problem to raise with the manager, not a targeting problem.
4. **Propose changes**, each tied to the evidence:
   - raise or lower a signal's points or window
   - add, remove or re-weight a fit criterion; promote one to must-have
   - add an Anti-ICP rule from a repeated disqualification reason
   - reorder or drop a data provider
   - change title lists for the DMU
5. **Get approval** for anything that changes who is targeted. Apply it to
   both `icp.md` and `config.json`, add a row to the ICP change log, and run
   `validate`. Companies `shortlist` rejected under the old rules are looked
   at again by themselves once `scoring` or `anti_icp` changes. An
   unattended review (see `scheduling.md`) stops at step 4.

With fewer than about twenty outcomes, present the patterns as early signs
rather than conclusions, and avoid changing several things at once: one
change per week makes it possible to tell what helped.

## Weekly summary format

```
AI SDR weekly review: <date range>

Delivered: <n> hot, <n> warm. Month to date: <n>/<goal> hot, <n>/<goal> warm.
Worked by sales: <n> contacted, <n> replies, <n> meetings, <n> disqualified.
Hot to meeting: <x>%   Warm to meeting: <y>%

What is working: <signal or segment, with the numbers>
What is not: <signal, source or criterion, with the numbers>
Untouched hot leads: <n> (<owners>)

Proposed changes (need your OK):
1. <change>: because <evidence>
2. <change>: because <evidence>
```

## Monthly

- Compare delivered against the goals, and goals against what sales could
  actually work. If reps cannot keep up, fewer and better leads is the fix.
- Refresh `exclusions.csv` from the CRM: new customers and new open deals.
- Re-check credit balances and plan limits against next month's goals.
- Re-run the market count for the ICP. If most of the reachable market is
  already in the ledger, it is time to open a new segment or geography; raise
  it before the runs start coming back empty.
- Ask the user whether the offer, pricing or target market changed, and
  update `company-profile.md`.

## When the user says the leads are bad

Ask for three examples and the reason for each before changing anything.
Then find which part of the pipeline let each one through:

| Complaint | Usual cause | Fix |
|---|---|---|
| Wrong kind of company | A criterion too loose, or marked true without checking | Tighten the criterion; make it a must-have |
| Right company, wrong person | DMU titles too broad | Narrow titles; restrict `tiers.hot.roles` |
| Emails bounce | A weak provider, or catch-all treated as good | Reorder the waterfall; keep `accept_catch_all` false |
| "No reason to call them" | Stale or weak signals | Shorten windows; raise the Hot threshold; rewrite the why-now |
| We already talk to them | Missing exclusions | Refresh from CRM; add the CRM lookup before enrichment |
| Too many leads to work | Goals above team capacity | Lower the goals or set `max_per_day` |
