# Scheduling the daily run

Setup step 7. Do this only after a pilot run the user was happy with.

## Contents
- The pilot
- What the schedule needs
- The scheduled prompt
- Creating the schedule
- After it is live

## The pilot

Setup steps 1 to 6 must be done first: `shortlist` and `commit` refuse to
run otherwise, and `validate` says which step is open.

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
  credits are spent, CRM writes limited to creating new records.
- Stay within the credit caps in config.json.
- Save the updated workspace when you finish.

Connectors this run needs: <the tools listed in config.json, by name>
Lead store: <CRM name, or the sheet's location>
Write the report and the notes for reps in: <language>
Rep notifications: <draft only | send to the channel in config.json>
Send the report to: <channel or address>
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
`setup.steps.schedule` to true.

To tell the user the daily numbers before a start date exists, run
`quota --date <a working day early next month>` and read `typical_per_day`;
today's `target_today` describes a month already under way.

If the workspace is ready but the assistant cannot schedule anything in the
current environment, say so plainly, give the user the filled-in prompt, and
explain the one-click alternative: opening a chat each morning and sending
"run today's leads". Leave `setup.steps.schedule` false and write the plan as
an open item.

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
