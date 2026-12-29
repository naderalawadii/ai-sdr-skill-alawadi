#!/usr/bin/env python3
"""Build the two things people install from.

    python tools/package.py

dist/ai-sdr.zip        The skill folder as one uploadable file. It has a single
                       top-level folder, ai-sdr/, with SKILL.md inside it, which
                       is the layout skill uploaders expect.
dist/ai-sdr-prompt.md  The whole skill as one Markdown file, for assistants
                       that have no skill support: paste it, attach it, or use
                       it as a system prompt or knowledge file.
"""
import os
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.join(ROOT, "skills", "ai-sdr")
OUT = os.path.join(ROOT, "dist", "ai-sdr.zip")
PROMPT_OUT = os.path.join(ROOT, "dist", "ai-sdr-prompt.md")
REFERENCE_ORDER = [
    "setup-interview.md", "targeting-model.md", "tool-stack.md",
    "crm-and-routing.md", "scheduling.md", "daily-run.md", "search-recipes.md",
    "scoring.md", "review-and-tuning.md", "compliance.md",
]
TEMPLATE_ORDER = ["company-profile.md", "icp.md", "config.json"]

PROMPT_HEADER = """# AI SDR: single-file edition

You are the user's AI Sales Development Rep. This one file is the complete
AI SDR skill, for assistants that cannot install skills. Everything below is
your operating manual: follow it for the rest of this conversation.

How to read it:
- Part 1 is the entry point (`SKILL.md`). Start there.
- Part 2 holds the reference files. When Part 1 says to read
  `references/<name>.md`, go to the section with that file name below.
- Part 3 holds the workspace templates. When Part 1 says to create the
  workspace, create these documents for the user (as files if you can write
  files, otherwise as documents in the conversation or in their drive).
- The helper script `scripts/sdr.py` is not included here. Wherever the
  manual says to run it, apply the same rules by hand from
  `references/scoring.md` and say in your report that you did.
- If you have no web access and no connected tools, say so at the start. You
  can still run the whole setup and build the targeting model, and score any
  lead list the user gives you. Finding new leads needs web search or a data
  tool.

Begin by greeting the user in their language and starting Setup step 1.
"""

SKIP_DIRS = {"__pycache__", "evals"}


def main():
    if not os.path.exists(os.path.join(SKILL, "SKILL.md")):
        sys.exit("skills/ai-sdr/SKILL.md not found")
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    files = []
    for folder, dirs, names in os.walk(SKILL):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
        for name in sorted(names):
            if name.endswith(".pyc") or name == ".DS_Store":
                continue
            files.append(os.path.join(folder, name))
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in files:
            arc = "ai-sdr/" + os.path.relpath(path, SKILL).replace(os.sep, "/")
            info = zipfile.ZipInfo(arc, date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = (0o755 if path.endswith(".py") else 0o644) << 16
            with open(path, "rb") as fh:
                archive.writestr(info, fh.read())
    print(f"wrote {os.path.relpath(OUT, ROOT)} ({len(files)} files, {os.path.getsize(OUT)} bytes)")
    with open(PROMPT_OUT, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(build_prompt())
    print(f"wrote {os.path.relpath(PROMPT_OUT, ROOT)} ({os.path.getsize(PROMPT_OUT)} bytes)")


def read(*parts):
    with open(os.path.join(SKILL, *parts), encoding="utf-8") as fh:
        return fh.read().strip()


def build_prompt():
    """SKILL.md, every reference and the main templates in one document."""
    refs = sorted(os.listdir(os.path.join(SKILL, "references")))
    missing = [r for r in refs if r not in REFERENCE_ORDER]
    if missing:
        sys.exit(f"add these references to REFERENCE_ORDER: {missing}")
    skill = read("SKILL.md").split("---", 2)[2].strip()
    parts = [PROMPT_HEADER.strip(), "", "---", "", "# PART 1: SKILL.md", "", skill]
    parts += ["", "---", "", "# PART 2: REFERENCE FILES"]
    for name in REFERENCE_ORDER:
        parts += ["", "---", "", f"<!-- FILE: references/{name} -->", "", read("references", name)]
    parts += ["", "---", "", "# PART 3: WORKSPACE TEMPLATES"]
    for name in TEMPLATE_ORDER:
        body = read("assets", "templates", name)
        fence = "json" if name.endswith(".json") else "markdown"
        parts += ["", f"## Template: {name}", "", "````" + fence, body, "````"]
    parts += ["", "## Template: exclusions.csv", "", "`" + read("assets", "templates", "exclusions.csv") + "`",
              "", "## Template: ledger.csv", "", "`" + read("assets", "templates", "ledger.csv") + "`",
              "", "## Template: outcomes.csv", "", "`" + read("assets", "templates", "outcomes.csv") + "`",
              "", "## Template: lead-sheet.csv", "", "`" + read("assets", "templates", "lead-sheet.csv") + "`"]
    return "\n".join(parts) + "\n"


if __name__ == "__main__":
    main()
