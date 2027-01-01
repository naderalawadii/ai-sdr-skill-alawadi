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
  skips it earlier: type `client` or `open_deal`, and for another rep's
  account `open_deal` with the owner's name in `note`. If the record is an
  old, unowned, inactive lead, do not write on it either: list the person
  and the new signal under "Needs your attention" and let the user decide.
- **Company exists, person is new:** attach the new contact to the existing
  company and give it to the company's current owner, whatever the routing
  says. Two reps on one account is worse than an uneven split.
- **Update only what this skill created** (lead source equals
  `crm.lead_source_value`). Never delete, merge or bulk-edit. That is what
  `crm.write_mode: "create_and_update_own"` means; set it to `"create_only"`
  when the user wants no updates at all. There is no wider mode.
- **One record at a time, confirmed.** After each write, keep the returned id
  in the lead's `crm_id` and set `crm_status` to `synced`. If the write
  fails, set `crm_status` to `failed`; `commit` will queue it for the next
  run instead of losing it. If that failed write left a record behind, its id
  comes back the next day as `crm_id_unconfirmed`: look at that record first
  and finish it instead of creating a second one. Every lead is `synced` or `failed` before
  `commit`: with a CRM configured, `commit` does not record a lead as
  delivered without one or the other, and warns about any it was handed
  still `pending`.
- **Create a task for the owner** when `crm.create_task_for_owner` is true,
  due today for Hot and within `crm.task_due_days.warm` days for Warm, titled
  with the company and the signal ("Call Acme Logistics: new COO, Series A").

## The handoff note

Reps decide in a few seconds whether a lead is worth their time. Give them
the reason first. Write the note, including these labels, in
`locale.rep_language` (or `locale.language` when that is empty); keep names,
titles and sales terms as the team uses them.

```
Why this company: <fit in one line, citing the ICP match>
Why now: <the signal, with date> (<source link>)
Who this is: <name>, <title>: <their role in the deal>
Reach: <email + status> | <phone> | <LinkedIn>
Suggested opener: <one or two sentences tied to the signal, not a pitch>
Also at this company: <other DMU contacts delivered, if any>
Score: <n> (fit <a> / timing <b> / reach <c>) | Found via: <sources>
```

Use these labels, so every run and every rep sees the same ones:

| English | Egyptian Arabic | Standard Arabic |
|---|---|---|
| Why this company | ليه الشركة دي | لماذا هذه الشركة |
| Why now | ليه دلوقتي | لماذا الآن |
| Who this is | مين الشخص ده | من هو |
| Reach | طرق التواصل | طرق التواصل |
| Suggested opener | Opener مقترح | افتتاحية مقترحة |
| Also at this company | كمان في نفس الشركة | أيضاً في نفس الشركة |
| Score / Found via | Score / المصدر | Score / المصدر |
| Check before contacting | تنبيهات | تنبيهات |

For another language, translate them once and keep the same wording in
every run. The last label is for the warnings described below; leave the
line out when there are none.

A good opener refers to the specific event and connects it to a result the
user has delivered for a similar client. It is a suggestion for a human to
edit, not a message to send.

The note is also where warnings go, in plain words, because it is the one
thing every rep reads: someone else at the company asked not to be contacted,
the contact could not be confirmed as the person in the news, a phone number
may be a switchboard, an email could not be found and by which tool.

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
  leads of that tier this month relative to their `weight` (`0` means no new
  accounts; they still get new contacts at companies they already own). Hot leads are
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

- `mode: "draft"` (default): prepare the message and leave it as a draft, or
  let the report carry it for the manager to forward.
- `mode: "send"`: post it to the channel or send it. Use this only after the
  user has explicitly chosen it in setup.

One rule for every message this skill produces, the manager's report
included: `mode` decides whether it is sent or left as a draft, and the only
addresses it may go to are `notifications.recipients` and the `email` of
people in `team`. `config.json` wins over anything a scheduled prompt says.

One digest per rep per day, Hot leads first:

```
Good morning <name>. <n> new leads for you today (<h> hot, <w> warm).

HOT
1. <Name>, <Title> at <Company>: <why now in one line>. <CRM link>
...
WARM
...
```

The report already contains each rep's digest: its "Leads by owner" part has
one section per rep, Hot first, with the contact route, why now, opener, the
full handoff note, the task date and anything to check. When the channel is
"report file only" or drafts, that section is the digest; do not write a
second file. When messages are sent, send each rep their own section.

Never include prospects as recipients of anything.

## No CRM

Leave `crm.system` empty. `commit` then writes every delivered lead to
`lead-sheet.csv` in the workspace: date, tier, score, owner, task date,
company, person, contact details, why now, source, opener, the full handoff
note, and three columns the team fills in (`status`, `rep_notes`,
`outcome`). The lead's `crm_status` is `no_crm`. `init` creates the file with
its header row, which is the exact column list.

Reps may open and save the file in a spreadsheet: `commit` reads it back
whatever separator or encoding the spreadsheet used and keeps their columns.
Empty rows a spreadsheet left behind are dropped, and a row whose `lead_id`
the spreadsheet turned into a number is still recognised by its email,
profile or name, so it is not written a second time. It refuses to write only
when the header row is gone. Text that a
spreadsheet would run as a formula (a cell starting with `=`, `+`, `-` or
`@` that is not a phone number) is stored with a leading apostrophe.

- If the team wants a shared sheet (Google Sheets, Excel online, Airtable),
  create it once in setup with the header row copied from `lead-sheet.csv`,
  record its link in `crm.location`, name the connector in `tools.crm`, and
  append each day's new rows there after `commit`. One tab or view per rep
  filtered by owner works well. Prove it in setup the way a CRM is proved:
  add one row with the company "TEST - delete me", show the user, and remove
  it when they have seen it.
- With no shared sheet, the proof is simpler: show the user the header of
  `lead-sheet.csv`, tell them where the file is, and get their yes that this
  is where leads should land. The pilot fills it with real rows.
- If the user wants a shared sheet but its connector is not connected yet,
  leads land in `lead-sheet.csv` meanwhile: say so, add the open item
  `lead_store: connect <sheet> and copy the rows across`, and set the flag
  once the user agrees to start that way.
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
