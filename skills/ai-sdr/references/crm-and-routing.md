# CRM connection and lead distribution

How leads land in the CRM without creating a mess, and how they are split
across the sales team.

## Contents
- Setup step 6 procedure
- Field mapping
- Write rules
- The handoff note
- Routing
- Telling the reps
- No CRM
- When a write fails

## Setup step 6 procedure

1. **Read the CRM's shape.** List the objects in use (leads, contacts,
   companies, deals), required fields, pipelines and lifecycle stages, and the
   owners (users) with their ids. Use the CRM's schema or discovery tools; do
   not assume default field names.
2. **Decide what a new lead is here.** Some teams use a Lead object, some
   create a Contact and Company with a lifecycle stage, some open a Deal
   straight away. Follow how the team already works; ask if it is unclear.
3. **Agree the field mapping** (next section) and write it to
   `config.json` `crm.field_map`.
4. **Propose custom fields** if the standard ones cannot hold tier, score and
   signal. Create them only with the user's yes; otherwise put that
   information in the note.
5. **Match the team.** Fill `team[].crm_owner_id` for every rep from the CRM's
   owner list.
6. **Prove it.** Create one clearly marked test record, assigned to the user,
   with a note and a task. Give them the link and ask them to look. Leave it or
   remove it as they prefer.
7. **Import protections.** Pull current customers and open deals into
   `exclusions.csv` and tell the user the counts.

## Field mapping

Map each ledger field to the CRM's field. Typical targets:

| Lead field | Usual CRM field | Notes |
|---|---|---|
| `contact_name` | First name, last name | Split on the last space; keep Arabic names as written |
| `title` | Job title | |
| `email` | Email | The main duplicate key |
| `phone` | Phone or mobile | Keep the international format |
| `linkedin_url` | LinkedIn URL | Custom field in many CRMs |
| `company`, `domain` | Company name, website or domain | Domain is the company duplicate key |
| `country`, `industry` | Country, industry | Use the CRM's picklist values |
| `owner` | Owner | By `crm_owner_id`, not by name |
| `tier` | Lead status or a custom "AI SDR tier" | Hot, Warm |
| `score` | Custom "AI SDR score" | Number |
| `top_signal`, `signal_date`, `source_url` | Custom fields or the note | |
| `dmu_role` | Buying role, persona, or the note | |
| (constant) | Lead source | The value in `crm.lead_source_value`, default "AI SDR" |
| `why_now` and the opener | Note on the record | See below |

Setting a distinct lead source is important: it is how the review step later
finds these leads and measures what became of them.

## Write rules

The CRM belongs to the sales team. Treat it carefully.

- **Search before every create.** Look for the person by email, then by
  LinkedIn URL, then by name plus company domain. Look for the company by
  domain, then by name.
- **Person already exists:** do not create a duplicate and do not overwrite
  their fields. If they belong to a customer, an open deal or another rep,
  drop the lead and add the company to `exclusions.csv` so tomorrow's run
  skips it earlier. If the record is an old, unowned, inactive lead, add a
  note with the new signal and leave ownership to the user's rule.
- **Company exists, person is new:** attach the new contact to the existing
  company and give it to the company's current owner, whatever the routing
  says. Two reps on one account is worse than an uneven split.
- **Update only what this skill created** (lead source equals
  `crm.lead_source_value`). Never delete, merge or bulk-edit.
- **One record at a time, confirmed.** After each write, keep the returned id
  in the lead's `crm_id` and set `crm_status` to `synced`. If the write
  fails, set `crm_status` to `failed`; `commit` will queue it for the next
  run instead of losing it.
- **Create a task for the owner** when `crm.create_task_for_owner` is true,
  due today for Hot and within `crm.task_due_days.warm` days for Warm, titled
  with the company and the signal ("Call Acme Logistics: new COO, Series A").

## The handoff note

Reps decide in a few seconds whether a lead is worth their time. Give them
the reason first. Write the note in the language the team works in.

```
Why this company: <fit in one line, citing the ICP match>
Why now: <the signal, with date> (<source link>)
Who this is: <name>, <title>: <their role in the deal>
Reach: <email + status> | <phone> | <LinkedIn>
Suggested opener: <one or two sentences tied to the signal, not a pitch>
Also at this company: <other DMU contacts delivered, if any>
Score: <n> (fit <a> / timing <b> / reach <c>) | Found via: <sources>
```

A good opener refers to the specific event and connects it to a result the
user has delivered for a similar client. It is a suggestion for a human to
edit, not a message to send.

## Routing

`sdr.py pipeline` assigns an owner to every delivered lead from
`config.json`:

- **Same account, same owner.** A new contact at a company that already has
  an owner in the ledger goes to that owner (`routing.keep_account_owner`).
- **Segments.** A rep with `segments.countries`, `industries` or `tiers`
  filled only receives matching leads; empty lists mean "anything". Country
  spellings are matched for you (KSA, Saudi, السعودية). Industry values must
  match the `industry` you write on candidates, so agree the list in setup
  and write it in `icp.md`.
- **Balance.** Among eligible reps, the lead goes to whoever has the fewest
  leads of that tier this month relative to their `weight`. Hot leads are
  assigned first, so they are spread evenly rather than piling on one person.
- **Caps.** `max_per_day` stops a rep being flooded; `0` means no cap.
- **Fallback.** If nobody is eligible, the lead goes to
  `routing.fallback_owner`, or is left unassigned and flagged in the report.
- A rep on leave: set `"active": false` and their share is redistributed.

Each lead carries an `owner_reason` explaining the choice. If the CRM has its
own assignment rules or round-robin, ask the user which system should decide;
running both produces surprises.

## Telling the reps

Per `notifications` in `config.json`:

- `mode: "draft"` (default): prepare the message and leave it as a draft or
  include it in the report for the manager to forward.
- `mode: "send"`: post it to the channel or send it. Use this only after the
  user has explicitly chosen it in setup, and only to internal recipients
  listed in `notifications.recipients`.

One digest per rep per day, Hot leads first:

```
Good morning <name>. <n> new leads for you today (<h> hot, <w> warm).

HOT
1. <Name>, <Title> at <Company>: <why now in one line>. <CRM link>
...
WARM
...
```

Never include prospects as recipients of anything.

## No CRM

Leave `crm.system` empty. `commit` then writes every delivered lead to
`lead-sheet.csv` in the workspace: date, tier, score, owner, task date,
company, person, contact details, why now, source, opener, the full handoff
note, and three columns the team fills in (`status`, `rep_notes`,
`outcome`). The lead's `crm_status` is `no_crm`.

- If the team wants a shared sheet (Google Sheets, Excel online, Airtable),
  create it once in setup with the same columns, record its link in
  `crm.location`, name the connector in `tools.crm`, and append each day's
  new rows there after `commit`. One tab or view per rep filtered by owner
  works well. Prove it in setup with one test row, as with a CRM.
- `team[].crm_owner_id` stays empty; the owner is the rep's name.
- There are no CRM tasks, so the follow-up date is the `task_due` column and
  appears in each rep's digest.
- Never overwrite the reps' columns. When reading outcomes for the weekly
  review, read the shared sheet if there is one.

Everything else in this file still applies: an owner on every row, and the
ledger and exclusions are checked before anything is added. If the user
plans to adopt a CRM later, tell them the sheet imports cleanly as a CSV.

## When a write fails

- **Permission or missing-scope error:** stop writing, keep all leads as
  `failed` so they are queued, and explain exactly which permission is
  missing in the report. Do not try other write paths.
- **Validation error on one field** (for example a picklist value): fix the
  value if the right one is obvious, otherwise write the record without that
  field and mention it.
- **Rate limit or timeout:** wait and retry once. A timed-out create may have
  succeeded, so search for the record before creating it again.
- **CRM unreachable:** deliver through the report instead, queue the leads,
  and say so at the top of the report.
