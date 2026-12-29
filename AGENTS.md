# Notes for AI agents

**Were you sent this repository to install or run the skill?** Read
[INSTALL.md](INSTALL.md) and follow it.

**Are you working on the repository itself?**

- The skill is `skills/ai-sdr/`. `SKILL.md` is the entry point and stays
  under 500 lines; detail belongs in `references/`.
- `skills/ai-sdr/scripts/sdr.py` must stay standard-library only.
- Run the tests before committing: `python -m unittest discover -s tests`
- Rebuild the package after any change under `skills/ai-sdr/`:
  `python tools/package.py`
- Never commit a real workspace, client list or lead data. Example data uses
  invented companies on the `.test` domain.
