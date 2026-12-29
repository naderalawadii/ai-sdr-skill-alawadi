# Scheduling the daily run

Setup step 7. Do this only after a pilot run the user was happy with.

## Contents
- The pilot
- A workspace kept in a drive
- What the schedule needs
- The scheduled prompt
- Creating the schedule
- The weekly review
- After it is live

## The pilot

Setup steps 1 to 6 must be done first: `shortlist` and `commit` refuse to
run otherwise, and `validate` says which step is open. When `pilot` is the
only step left, `validate` still prints `ready_for_daily_run: false`, and its
`next` line says to run the supervised pilot. That is the one case where a
run goes ahead before the workspace is ready; nothing unattended does.

The day's target is usually small or zero on a pilot day, so run `precheck`
and `pipeline` with `--ignore-quota`. Agree a credit ceiling for the pilot
with the user first and tell them what was spent, tool by tool.

Run the whole daily procedure once, interactively, for five to ten leads
(`pipeline --ignore-quota` is useful here). Show the user the leads before
writing them to the CRM and ask, for each one they would reject, why. Typical
answers and what they change:

- "Too small / wrong kind of company": tighten or add a fit criterion.
- "Right company, wrong person": fix the DMU titles and decision roles.
- "So what? Why now?": the trigger list or the freshness windows are weak.
- "We already know them": a gap in `exclusions.csv` or the CRM lookup.

Adjust `icp.md` and `config.json`, re-run on the same batch, and continue
until the user would pass most of the list to their reps. Then write the
approved pilot leads to the CRM and `commit` them. Set `setup.steps.pilot` to
true only after a pilot the user has seen; a schedule without one is the
commonest way this skill disappoints.

A change to `scoring` or `anti_icp` reopens the companies `shortlist`
rejected under the old rules, so a company that failed yesterday's model is
looked at again under today's. Nobody needs to edit `seen.json`.

## A workspace kept in a drive

When the workspace lives in a cloud drive and the agent's own disk is wiped
between runs, every run is pull, work, push:

1. **Pull.** Download every workspace file into a scratch folder: the two
   `.md` files, `config.json`, the `.csv` files, `backlog.json`, `seen.json`,
   `runs.json`. Keep them as plain files; a file converted into the drive's
   own document or sheet format comes back changed. If one is missing or
   cannot be read, stop and report it: a run without the ledger re-delivers
   old leads.
2. **Work** with `-w <scratch folder>`. `storage.workspace_location` keeps
   naming the drive folder, not the scratch path.
3. **Push** every file the run changed (`ledger.csv`, `lead-sheet.csv`,
   `backlog.json`, `seen.json`, `runs.json`, today's report and notes, and
   `exclusions.csv` or `config.json` if they changed), replacing the stored
   copy.
4. **Check.** Read the ledger back from the drive and compare its row count
   with the local one. If any upload failed, say so at the top of the
   report, name the files, and attach or paste them, so the next run does
   not start from a stale ledger.

`validate` warns while a workspace sits in a temporary folder with no
`storage.planned_location`, and refuses one that is marked as scheduled from
there.

## What the schedule needs

- **A time before the team starts.** Default 07:30 in `locale.timezone`,
  early enough that the run is finished when reps open the CRM.
- **Working days only.** The quota is zero on other days, but not firing at
  all avoids a wasted session.
- **A fresh session each run**, where the platform offers the choice. A daily
  run should start clean and read its state from the workspace, not from a
  conversation that grows for months.
- **The same tools the setup used.** Scheduled sessions sometimes start with
  a narrower set of connectors than an interactive one. Name the connectors
  the run needs when creating the task, and check after the first scheduled
  run that every tool in `config.json` `tools` was reachable.
- **A way to reach the workspace.** See "The workspace" in `SKILL.md`. If
  setup started in a working folder, move the workspace to
  `storage.planned_location` first and put the new place in
  `storage.workspace_location`: `validate` reports an error when a workspace
  in a temporary folder is marked as scheduled.
- **Somewhere to deliver the report** that the user will actually see.

## The scheduled prompt

A scheduled run starts with no memory of the setup conversation, so the
prompt must carry everything needed to find its footing. Fill this in and use
it as the task's instructions:

```
Run the ai-sdr skill in DAILY RUN mode.

Workspace: <exact location: folder path, repository, drive folder or page>
Company: <name>
Timezone: <IANA timezone, e.g. Africa/Cairo>

This is an unattended scheduled run:
- Load the workspace first. If it cannot be read, stop and report that.
- Do not ask me questions. Decide cautiously, finish what you can, and put
  anything that needs me under "Needs your attention" in the report.
- Follow the skill's daily-run procedure and ground rules exactly: no
  invented contacts or signals, exclusions and duplicates checked before any
  credits are spent, CRM writes limited to new records and updates of
  records this skill created.
- Stay within the credit caps in config.json.
- Save the updated workspace when you finish.

Connectors this run needs: <the tools listed in config.json, by name>
Lead store: <CRM name, or the sheet's location>
Write the report and the notes for reps in: <language>
Messages (rep digests and the report): as notifications in config.json says
Report goes to: <channel or address already listed in config.json>
```

Do not hand over or schedule this prompt until `validate` reports
`ready_for_daily_run: true`. This comes before everything in "Creating the
schedule": on a workspace that is not ready, give the user the list of open
items instead of a prompt.

If the skill is not installed where the schedule runs, add the location of
its files (for example the repository URL) so the run can read `SKILL.md`
and the references first.

## Creating the schedule

Use whatever scheduling the current assistant provides; look at the available
tools and commands rather than assuming. Product names and menus change, so
treat the list below as orientation and confirm against the product's current
help.

| Where the skill is running | Typical way to schedule |
|---|---|
| Claude Code (web, desktop or CLI) and Claude Cowork | The built-in scheduled tasks (ask Claude to "schedule this daily", or the `/schedule` command where available). Choose a new session per run. |
| ChatGPT | The scheduled tasks feature: ask it to run the prompt every working day at the chosen time. |
| Gemini | Scheduled actions in the Gemini app. |
| A terminal agent on an always-on machine (Claude Code, Codex CLI, Gemini CLI) | A cron job or system scheduler that starts the agent in non-interactive mode with the prompt above. |
| No native scheduling, or the run must reach tools the assistant cannot | An automation platform (n8n, Make, Zapier) that triggers the assistant on a schedule. |

Write the cron-style schedule in the user's local time. For Sunday to
Thursday at 07:30 Cairo time that is `30 7 * * 0-4` in `Africa/Cairo`; for
Monday to Friday it is `30 7 * * 1-5`.

Record in `config.json` `schedule`: the time, the cron expression, the
platform, and the task's id or name so it can be found, paused or changed
later. `schedule.time` and `schedule.cron` hold the plan and may be filled
before anything is scheduled; `schedule.task_reference` is filled only when
the task really exists, and an empty one means "not scheduled yet". Set
`goals.start_date` to the first scheduled day, then set
`setup.steps.schedule` to true. Before that day `quota` asks for nothing and
says so. With no start date at all, the first month counts from the first
run in the ledger, so a pilot late in the month is not reported as behind.

To tell the user the daily numbers before a start date exists, run
`quota --date <a working day early next month>` and read `typical_per_day`;
today's `target_today` describes a month already under way.

If the workspace is ready but the assistant cannot schedule anything in the
current environment, say so plainly, give the user the filled-in prompt, and
explain the alternative: opening a chat each working morning and sending
that prompt. A bare "run today's leads" works only where the assistant
already knows where the workspace is, for example a project whose
instructions name it. Set `goals.start_date` to the first day they will do
that, leave `setup.steps.schedule` false and write the plan as an open item.

## The weekly review

Offer it when the daily schedule is created: a second task, once a week,
after the last working day's run.

```
Run the ai-sdr skill in REVIEW mode.

Workspace: <exact location>
Company: <name>

This is an unattended review. Read references/review-and-tuning.md, run
stats for the last 30 days, and write what you found and what you propose
to reports/review-<date>.md. Propose only: do not change icp.md, config.json
scoring or the schedule, and do not source or deliver leads.
```

Changes to who is targeted wait for the user's yes, as in an interactive
review.

## After it is live

- Tell the user when the first scheduled run will happen and where the report
  will appear.
- After the first run, read its report with the user. Most problems (a
  connector missing in scheduled mode, the workspace not saved) show up on
  day one.
- To pause for a holiday, add the dates to `locale.holidays` rather than
  deleting the schedule.
- If a run fails two days in a row, the report should say so at the top; do
  not let it fail silently.
