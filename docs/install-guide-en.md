# Install guide: run the AI SDR on any LLM

[النسخة العربية](install-guide-ar.md)

This guide gets the skill running on whatever AI assistant you use, including ones with no skill support at all. Find your platform below and follow the steps.

## First: what can your LLM do?

The skill is the brain. How much it can do depends on what your assistant is connected to:

| Level | Your assistant has | The skill will |
|---|---|---|
| 1 | Chat only | Run the full setup: brief, ICP, DMU, Anti-ICP, triggers, and score any list you give it |
| 2 | Chat + web search | All of the above, plus research companies and signals and return sourced leads (low volume) |
| 3 | Connectors / MCP servers + scheduling | Full autopilot: leads in your CRM every day, split across your team |

For level 3, use Claude, ChatGPT, Gemini or any agent that supports connectors.

## The two files you may need

| File | Use it for |
|---|---|
| [`ai-sdr.zip`](../dist/ai-sdr.zip) | Any platform with a Skills page (Claude, ChatGPT, Gemini) |
| [`ai-sdr-prompt.md`](../dist/ai-sdr-prompt.md) | Any other LLM: the whole skill in one file |

To download, open the file on GitHub and click **Download raw file**.

---

## The quick way (try this first)

Send this to your assistant. If it can open links, it will do the rest:

```text
Install and run the AI SDR skill from this repo:
https://github.com/naderalawadii/ai-sdr-skill-alawadi
Read INSTALL.md and follow it, then start the setup with me.
```

If it says it cannot open the link or install anything, use the manual steps for your platform.

---

## Claude (web, desktop, mobile)

1. Download `ai-sdr.zip`.
2. In the sidebar open **Customize**, then **Skills**. (Older versions: **Settings**, then **Capabilities**.)
3. Click **+**, then **Create skill**, then **Upload a skill**, and choose the zip as it is, without unpacking it.
4. Make sure **Code execution and file creation** is on under **Settings**, then **Capabilities**, so the helper script can run.
5. Open a new chat and type: `Run the AI SDR and start the setup`.

Upload from the web or desktop app; after that the skill is available on your account.

## Claude Code

```text
/plugin marketplace add naderalawadii/ai-sdr-skill-alawadi
/plugin install ai-sdr@ai-sdr-skill
```

Or without plugins:

```bash
git clone https://github.com/naderalawadii/ai-sdr-skill-alawadi.git
mkdir -p ~/.claude/skills && cp -r ai-sdr-skill-alawadi/skills/ai-sdr ~/.claude/skills/
```

## Claude Cowork

Same as Claude: upload `ai-sdr.zip` on the Skills page, or ask it to install the plugin from the repo.

## ChatGPT

1. Download `ai-sdr.zip`.
2. Open **Skills**, then **Create**, then **Upload from your computer**, and choose the file.
3. Wait for the scan to finish (a few seconds), open a new chat and type: `Use the ai-sdr skill and start the setup`.

If your account has no Skills page: create a **Project**, add `ai-sdr-prompt.md` as a file, and set the instructions to:

```text
You are my AI SDR. Read ai-sdr-prompt.md first and follow it exactly. Reply in my language.
```

## Gemini

1. Download `ai-sdr.zip`.
2. On the web (not the mobile app) open **Settings**, then the **Skills manager**, and upload the file.
3. Open a new chat and ask it to run the AI SDR.

If skills are not available to you: create a **Gem**, upload `ai-sdr-prompt.md` as knowledge, and use the same instruction line as above.

## Coding agents (Codex CLI, Gemini CLI, Cursor, VS Code Copilot and others)

The simplest route for any agent that supports Agent Skills:

```bash
npx skills add naderalawadii/ai-sdr-skill-alawadi
```

Or copy the `skills/ai-sdr` folder into the agent's skills directory yourself:

| Agent | Usual directory |
|---|---|
| Codex CLI | `~/.codex/skills/` |
| Gemini CLI | `~/.gemini/skills/` (or `gemini skills install`) |
| Cursor | `.cursor/skills/` in the project |
| VS Code Copilot | `.github/skills/` in the project, or `~/.copilot/skills/` |

These locations change between releases; if the skill does not appear, check the agent's documentation.

## Any other LLM (Grok, Perplexity, DeepSeek, Copilot, Le Chat, local models...)

No skill support? The whole skill ships as a single file:

1. Download `ai-sdr-prompt.md`.
2. Attach it to your first message, or put it in the system prompt, custom instructions or knowledge.
3. Send with it:

```text
Read the attached ai-sdr-prompt.md in full and act as my AI SDR. Start the setup at step 1.
```

- **Local models (Ollama, LM Studio):** put the file's contents in the system prompt. It is about 30,000 tokens, so pick a model with at least a 64K context window.
- **Through an API:** send the file's contents as the `system` message.
- **Without web search:** it will run the setup, build the ICP and score any list you provide, but it cannot find new leads on its own.

---

## After installing: three steps to running

1. **Connect your tools** on the connectors or MCP page: a data source (Apollo, Lusha, Hunter, ContactOut or Clay) and your CRM (HubSpot, Salesforce, Pipedrive, Zoho, or a Google Sheet).
2. **Start the setup:** type `Run the AI SDR` and answer its questions. Have your website link, any deck or case studies, and your current client list ready.
3. **Let it schedule itself** after the first pilot. From then on, leads arrive every working day.

## Troubleshooting

| Problem | Fix |
|---|---|
| The skill does not start on its own | Name it: `Use the ai-sdr skill` |
| The zip upload fails | Upload the file exactly as downloaded, not unpacked or renamed. If it keeps failing, try another browser |
| There is no Skills page | Your company admin has it turned off, or your plan does not include it. Use the `ai-sdr-prompt.md` route |
| It says it cannot run Python | Turn on code execution. If that is not available, the skill scores by hand and tells you so |
| The scheduled run cannot see your tools | When creating the schedule, select the connectors the task needs |
| Leads repeat | The workspace is not stored anywhere permanent. Ask it to move the workspace to a persistent folder or drive |
| It finds no leads | No data source is connected, or the credits ran out. Ask: `Which tools are connected and what is missing?` |

## Updating and removing

- **Update:** download the new `ai-sdr.zip` and upload it in place of the old one. In Claude Code: `claude plugin marketplace update ai-sdr-skill`, then `claude plugin update ai-sdr@ai-sdr-skill`. Your workspace data is not affected.
- **Remove:** delete the skill on the Skills page. Your workspace (ICP and ledger) stays with you.
