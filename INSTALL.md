# Install guide for AI assistants

You are reading this because someone sent you this repository and asked you
to install or run the AI SDR skill. Follow the first section that matches
where you are running, then go to "After installing".

Before you install anything, tell the user in one or two sentences what this
is and where it comes from: an open-source skill (Markdown instructions, five
templates and one Python script that uses only the standard library and makes
no network calls). You may read `skills/ai-sdr/scripts/sdr.py` first if you
want to confirm that.

Repository: `https://github.com/naderalawadii/ai-sdr-skill-alawadi`
Skill folder: `skills/ai-sdr/`
Packaged skill: `https://github.com/naderalawadii/ai-sdr-skill-alawadi/raw/main/dist/ai-sdr.zip`
Raw files: `https://raw.githubusercontent.com/naderalawadii/ai-sdr-skill-alawadi/main/skills/ai-sdr/<path>`

## A. You can run shell commands

**Claude Code**

```bash
claude plugin marketplace add naderalawadii/ai-sdr-skill-alawadi
claude plugin install ai-sdr@ai-sdr-skill
```

or, inside a session, `/plugin marketplace add naderalawadii/ai-sdr-skill-alawadi` then
`/plugin install ai-sdr@ai-sdr-skill`. If plugins are unavailable, copy the
folder instead:

```bash
git clone https://github.com/naderalawadii/ai-sdr-skill-alawadi.git
mkdir -p ~/.claude/skills && cp -r ai-sdr-skill-alawadi/skills/ai-sdr ~/.claude/skills/
```

**Any other agent that supports Agent Skills** (Codex CLI, Gemini CLI,
Cursor and others): clone the repository and copy `skills/ai-sdr` into that
agent's skills directory. Check the agent's own documentation or help command
for the location; common ones are `~/.codex/skills/`, `~/.gemini/skills/`
and a project-level `.agents/skills/`. Where the agent has an installer
command (for example `gemini skills install`), prefer it.

A newly installed skill is usually picked up in the next session. You do not
need to wait for that: read `skills/ai-sdr/SKILL.md` from the clone now and
continue in this conversation.

## B. You are a chat assistant that cannot write to its own skill store

This covers the Claude, ChatGPT and Gemini apps in most configurations. Only
the user can add a skill there, so do both of these:

1. **Give the user the permanent install**, in their language:
   download `dist/ai-sdr.zip` from the link above, then upload it on the
   Skills page of the app's settings (in Claude: Settings, then the Skills
   section; in ChatGPT: Skills, Create, Upload from your computer; in Gemini:
   the skills manager on the web). Menu names change; if the user cannot find
   it, tell them to search the app's help for "upload a skill". Their
   workspace admin may need to allow skill uploads.
2. **Start now without waiting.** Fetch `SKILL.md` from the raw URL above,
   follow it for this conversation, and fetch each file under `references/`
   at the point `SKILL.md` tells you to read it. If you cannot fetch URLs,
   ask the user to upload `ai-sdr.zip` or paste `SKILL.md` into the chat.

If you cannot run Python, `SKILL.md` explains how to apply the scoring rules
by hand.

## C. The user wants a project, custom GPT or Gem instead of a skill

Add the contents of `skills/ai-sdr/` as the project's knowledge files and use
this as the instruction: "You are the user's AI SDR. Read SKILL.md first and
follow it, opening each reference file when SKILL.md tells you to."

## After installing

1. Confirm to the user what was installed and where.
2. Start the skill in **Setup** mode: tell them there are seven steps and
   begin with step 1 (brief and knowledge base). Ask for their website and any
   material they already have before asking questions.
3. Be straightforward about what they will need: at least one data source for
   companies and contacts, a way to verify emails, and a CRM or spreadsheet.
   The skill is free; those tools have their own free tiers and credit limits.
4. Speak the user's language.
