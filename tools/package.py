#!/usr/bin/env python3
"""Build dist/ai-sdr.zip: the skill folder as one uploadable file.

    python tools/package.py

The archive has a single top-level folder, ai-sdr/, with SKILL.md inside it,
which is the layout skill uploaders expect. File times are fixed so the same
sources always produce the same bytes.
"""
import os
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.join(ROOT, "skills", "ai-sdr")
OUT = os.path.join(ROOT, "dist", "ai-sdr.zip")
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


if __name__ == "__main__":
    main()
