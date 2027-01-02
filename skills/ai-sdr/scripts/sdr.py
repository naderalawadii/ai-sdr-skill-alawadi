#!/usr/bin/env python3
"""AI SDR workspace tools: the deterministic half of the pipeline.

The agent does the judgement work (research, reading signals, writing the
"why now"). This script does the arithmetic and bookkeeping that must come out
the same on every run: today's quota, duplicate removal, scoring and tiering,
owner assignment, the pre-delivery audit, the ledger and the daily report.

Standard library only. Python 3.8+.

    python sdr.py init      --workspace DIR
    python sdr.py validate  --workspace DIR
    python sdr.py quota     --workspace DIR [--date YYYY-MM-DD]
    python sdr.py shortlist --workspace DIR --in raw.json --limit N [--out f.json]
    python sdr.py precheck  --workspace DIR --in people.json
    python sdr.py simulate  --workspace DIR
    python sdr.py pipeline  --workspace DIR --in enriched.json [--out result.json]
    python sdr.py audit     --workspace DIR --in result.json
    python sdr.py commit    --workspace DIR --in result.json
    python sdr.py report    --workspace DIR [--date YYYY-MM-DD]
    python sdr.py stats     --workspace DIR [--days 30]

Every command prints JSON to stdout (report prints Markdown) and exits non-zero
with a readable message on bad input. With --out, the full result goes to the
file and only a short summary is printed. Every command except init and
validate takes --date YYYY-MM-DD; the default is today in locale.timezone.
"""
from __future__ import annotations

import argparse
import calendar
import csv
import datetime as dt
import hashlib
import io
import json
import math
import os
import re
import shutil
import sys
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATES = os.path.join(os.path.dirname(HERE), "assets", "templates")

LEDGER_FIELDS = [
    "date", "lead_id", "tier", "score", "company", "domain", "country",
    "industry", "contact_name", "title", "dmu_role", "email", "email_status",
    "phone", "linkedin_url", "top_signal", "signal_date", "source_url",
    "sources", "owner", "crm_id", "crm_status", "why_now", "opener",
]
SHEET_FIELDS = [
    "date", "tier", "score", "owner", "task_due", "company", "contact_name",
    "title", "dmu_role", "email", "email_status", "phone", "linkedin_url",
    "country", "industry", "why_now", "source_url", "opener", "handoff_note",
    "lead_id", "status", "rep_notes", "outcome",
]
EXCLUSION_FIELDS = ["type", "company", "domain", "email", "contact_name",
                    "linkedin_url", "note"]
OUTCOME_FIELDS = ["lead_id", "email", "outcome", "reason", "updated"]
DELIVERED_TIERS = ("hot", "warm")
DAY_NAMES = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
FREE_MAIL = {
    "gmail.com", "googlemail.com", "yahoo.com", "hotmail.com", "outlook.com",
    "live.com", "icloud.com", "me.com", "aol.com", "proton.me",
    "protonmail.com", "gmx.com", "mail.com", "yandex.com", "msn.com",
}
LEGAL_SUFFIXES = {
    "inc", "incorporated", "llc", "ltd", "limited", "corp", "corporation",
    "co", "company", "gmbh", "sa", "sas", "sarl", "srl", "bv", "nv", "plc",
    "pty", "ag", "fz", "fze", "fzco", "fzc", "llp", "lp", "sae", "wll",
    "dmcc", "jsc", "pjsc", "the",
    # Arabic company words, already folded by fold_arabic()
    "شركه", "مؤسسه", "ش", "م", "ذ",
}
# Titles written in front of a person's name, folded by fold_arabic().
HONORIFICS = {"dr", "mr", "mrs", "ms", "miss", "prof", "eng", "engr", "sir", "د", "ا", "دكتور",
              "الدكتور", "دكتوره", "الدكتوره", "مهندس", "المهندس", "مهندسه", "المهندسه", "استاذ",
              "الاستاذ", "استاذه", "الاستاذه", "السيد", "السيده"}
# Shared inboxes reach a department, not the decision maker.
GENERIC_MAILBOXES = {
    "info", "contact", "contactus", "hello", "hi", "sales", "support", "admin",
    "office", "enquiries", "inquiries", "enquiry", "inquiry", "mail", "team",
    "marketing", "hr", "jobs", "careers", "career", "billing", "accounts",
    "help", "service", "customerservice", "noreply", "no-reply", "webmaster",
    "reception", "general",
    # role mailboxes: a seat, not a named person, and often read by an assistant
    "ceo", "gm", "md", "cfo", "coo", "cto", "procurement", "purchasing", "finance",
    "accounting", "it", "press", "media", "pr", "orders", "order", "operations", "ops",
    "legal", "tenders", "partnerships", "recruitment", "talent", "bd", "business",
}
PLACEHOLDER_DOMAINS = {"example.com", "example.org", "example.net", "test.com",
                       "domain.com", "company.com"}
PLACEHOLDER_NAMES = {"john doe", "jane doe", "test", "test test", "first last",
                     "firstname lastname", "n a", "unknown", "tbd"}
# What different verifiers call the same three answers.
VERIFIED_WORDS = {"verified", "valid", "deliverable", "ok", "safe"}
CATCH_ALL_WORDS = {"accept_all", "acceptall", "catch_all", "catchall", "risky"}
INVALID_WORDS = {"invalid", "undeliverable", "bounce", "bounced", "disposable",
                 "not_found", "does_not_exist", "do_not_mail", "spamtrap", "abuse", "blocked"}
# An address a tool or a person built from a pattern is not evidence (ground rule 1).
GUESSED_MARKS = ("guess", "pattern", "generated", "constructed", "inferred", "predicted")
# What CRM exports call the exclusion columns.
EXCLUSION_ALIASES = {"company name": "company", "account": "company", "account name": "company",
                     "organisation": "company", "organization": "company", "website": "domain",
                     "url": "domain", "company domain": "domain", "email address": "email",
                     "e-mail": "email", "linkedin": "linkedin_url", "linkedin url": "linkedin_url",
                     "contact": "contact_name", "contact name": "contact_name", "name": "contact_name",
                     "notes": "note", "reason": "note"}
NO_VALUES = {"", "none", "no", "n/a", "na", "null", "nil", "-"}
# Words that turn an outcome around, folded by fold_arabic().
NEGATIONS = {"no", "not", "never", "didn", "wasn", "isn", "hasn", "haven", "couldn", "cannot",
             "didnt", "wont", "couldnt", "cant", "without", "لم", "لا", "ما", "مش", "مفيش", "غير", "لسه", "بدون"}
# furthest stage a lead reached, weakest first
OUTCOME_RANK = {"not_contacted": 0, "contacted": 1, "replied": 2, "meeting": 3,
                "qualified": 4, "won": 5}
SHARED_PHONE_TYPES = {"switchboard", "main", "company", "office", "general", "reception"}
DIRECT_PHONE_TYPES = {"direct", "mobile", "cell", "personal", "direct_dial", "work_direct"}
ROLE_ORDER = ["economic_buyer", "decision_maker", "champion", "technical_evaluator", "user",
              "blocker"]
SETUP_STEPS = ("brief", "exclusions", "targeting_approved", "goals_and_team",
               "tools", "lead_store", "pilot", "schedule")
# Spellings that mean the same country, so routing does not depend on which one a tool returns.
COUNTRY_ALIASES = {
    "egypt": ["eg", "egy", "مصر", "arab republic of egypt"],
    "saudi arabia": ["sa", "ksa", "saudi", "kingdom of saudi arabia", "السعودية",
                     "المملكة العربية السعودية"],
    "united arab emirates": ["uae", "ae", "emirates", "الامارات", "الإمارات العربية المتحدة"],
    "qatar": ["qa", "قطر"], "kuwait": ["kw", "الكويت"], "bahrain": ["bh", "البحرين"],
    "oman": ["om", "سلطنة عمان"], "jordan": ["jo", "الاردن"], "lebanon": ["lb", "لبنان"],
    "iraq": ["iq", "العراق"], "morocco": ["ma", "المغرب"], "tunisia": ["tn", "تونس"],
    "algeria": ["dz", "الجزائر"], "turkey": ["tr", "turkiye", "türkiye"],
    "united states": ["us", "usa", "united states of america"],
    "united kingdom": ["uk", "gb", "great britain"], "germany": ["de", "deutschland"],
    "france": ["fr"], "india": ["in"], "nigeria": ["ng"], "kenya": ["ke"],
    "south africa": ["za"],
}
PERSON_ROLES = ("economic_buyer", "decision_maker", "champion",
                "technical_evaluator", "user", "blocker")

LABELS = {
    "en": {
        "title": "AI SDR daily report", "company": "Company", "progress": "Progress",
        "tier": "Tier", "target": "Target today", "today": "Delivered today",
        "goal": "Monthly goal", "month": "Delivered this month", "left": "Remaining",
        "pace": "Pace", "hot": "Hot", "warm": "Warm", "days_left":
        "Working days left this month (including today)", "funnel": "Today's funnel",
        "sourced": "Companies sourced", "shortlisted": "Passed to enrichment",
        "scored": "People scored", "nurture": "Nurture (recorded, not delivered)",
        "held": "Held for the next run", "dropped": "Dropped, by reason",
        "credits": "Credits", "used": "used", "balance": "left",
        "distribution": "Distribution", "owner": "Owner", "none":
        "No leads were delivered today.", "leads": "leads", "score": "Score",
        "contact": "Contact", "signal": "Signal", "why": "Why now",
        "opener": "Suggested opener", "task": "Task due", "source": "source",
        "details": "Leads by owner", "unassigned": "Unassigned",
        "pending": "(contact pending)", "not_synced": "not synced",
        "note": "Note", "flags": "Check", "expected": "expected before today",
        "on_track": "on track", "behind": "behind", "ahead": "ahead",
        "not_work_day": "Not a working day: nothing was due.",
        "queued": "qualified leads are queued and will be offered first on the next run.",
        "waiting": "Waiting for a contact lookup",
        "waiting_text": "people who would qualify with an email were not looked up yet (cap or "
                        "target reached). They are offered first on the next run.",
    },
    "ar": {
        "title": "تقرير الـ AI SDR اليومي", "company": "الشركة", "progress": "التقدم",
        "tier": "التصنيف", "target": "المطلوب النهاردة", "today": "اتسلّم النهاردة",
        "goal": "هدف الشهر", "month": "اتسلّم الشهر ده", "left": "المتبقي",
        "pace": "المعدل", "hot": "Hot", "warm": "Warm", "days_left":
        "أيام الشغل المتبقية في الشهر (شاملة النهاردة)", "funnel": "مسار النهاردة",
        "sourced": "شركات اتلقت", "shortlisted": "عدّت للـ Enrichment",
        "scored": "أشخاص اتقيّموا", "nurture": "Nurture (متسجلين، ما اتسلّموش)",
        "held": "متأجلين للـ Run الجاي", "dropped": "المستبعد، حسب السبب",
        "credits": "الـ Credits", "used": "مستخدم", "balance": "متبقي",
        "distribution": "التوزيع", "owner": "المسؤول", "none":
        "مفيش Leads اتسلّمت النهاردة.", "leads": "Leads", "score": "الدرجة",
        "contact": "التواصل", "signal": "الـ Signal", "why": "ليه دلوقتي",
        "opener": "جملة افتتاحية مقترحة", "task": "ميعاد الـ Task", "source": "المصدر",
        "details": "الـ Leads حسب المسؤول", "unassigned": "من غير مسؤول",
        "pending": "(جهة الاتصال لسه)", "not_synced": "ما اتبعتش للـ CRM",
        "note": "ملاحظة", "flags": "راجع", "expected": "المفروض قبل النهاردة",
        "on_track": "ماشي على الخطة", "behind": "متأخر", "ahead": "سابق الخطة",
        "not_work_day": "مش يوم شغل: مفيش مطلوب.",
        "queued": "Leads مؤهلة مستنية وهتتعرض الأول في الـ Run الجاي.",
        "waiting": "مستنيين Lookup",
        "waiting_text": "أشخاص هيتأهلوا لو اتلقى إيميلهم، ولسه ما اتعملهمش Lookup (الحد أو "
                        "المطلوب اتقفل). هيتعرضوا الأول في الـ Run الجاي.",
    },
}
LABELS["ar_std"] = dict(LABELS["ar"], **{
    "target": "المطلوب اليوم", "today": "تم تسليمه اليوم", "month": "تم تسليمه هذا الشهر",
    "days_left": "أيام العمل المتبقية في الشهر (شاملة اليوم)", "funnel": "مسار اليوم",
    "sourced": "شركات تم العثور عليها", "shortlisted": "انتقلت إلى الـ Enrichment",
    "scored": "أشخاص تم تقييمهم", "nurture": "Nurture (مسجّلون، لم يُسلَّموا)",
    "held": "مؤجّلون للتشغيل القادم", "none": "لم يتم تسليم أي Leads اليوم.",
    "why": "لماذا الآن", "task": "موعد الـ Task", "unassigned": "بدون مسؤول",
    "pending": "(جهة الاتصال لم تُحدَّد بعد)", "not_synced": "لم يُرسَل إلى الـ CRM",
    "expected": "المتوقع قبل اليوم", "on_track": "على الخطة", "ahead": "متقدم على الخطة",
    "not_work_day": "ليس يوم عمل: لا شيء مطلوب.",
    "queued": "Leads مؤهلة في الانتظار وستُعرض أولاً في التشغيل القادم.",
    "waiting": "في انتظار البحث عن بيانات التواصل",
    "waiting_text": "أشخاص سيتأهلون إذا وُجد بريدهم، ولم يُبحث عنهم بعد (تم بلوغ الحد أو "
                    "المطلوب). سيُعرضون أولاً في التشغيل القادم.",
})


def language_key(value):
    """Map locale.language to a label set: en, ar (Egyptian) or ar_std. None if not recognised."""
    text = str(value or "").strip().lower()
    if not text:
        return "en"
    arabic_script = bool(re.search(r"[\u0600-\u06ff]", text))
    if text.startswith("en") or "english" in text:
        return "en"
    if text.startswith("ar") or "arab" in text or arabic_script:
        egyptian = any(w in text for w in ("eg", "مصر")) and "ar-ae" not in text
        return "ar" if egyptian else "ar_std"
    return None


class SdrError(Exception):
    """A problem the agent or user can fix; shown without a traceback."""


# --------------------------------------------------------------------------
# Files
# --------------------------------------------------------------------------

def ws_path(ws, *parts):
    return os.path.join(ws, *parts)


def load_json(path, what="file"):
    if not os.path.exists(path):
        raise SdrError(f"{what} not found: {path}")
    try:
        return json.loads(read_text(path))
    except json.JSONDecodeError as exc:
        raise SdrError(f"{what} is not valid JSON ({path}): {exc}")


def read_text(path):
    """A file as text, whatever saved it: UTF-8, UTF-16 (PowerShell, Excel) or a legacy code page."""
    with open(path, "rb") as fh:
        raw = fh.read()
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return raw.decode("utf-16")
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        pass
    lines = []
    for line in raw.split(b"\n"):  # one cell typed in Excel and saved as "ANSI" must not lose the file
        for encoding in ("utf-8", "cp1256", "latin-1"):
            try:
                lines.append(line.decode(encoding))
                break
            except UnicodeDecodeError:
                continue
    return "\n".join(lines).lstrip("\ufeff")


def write_file(path, write, bom=False):
    """Write to a temporary file and swap it in, so an interrupted run cannot leave half a file."""
    temp = path + ".tmp"
    with open(temp, "w", encoding="utf-8-sig" if bom else "utf-8", newline="") as fh:
        write(fh)
    os.replace(temp, path)


def save_json(path, data):
    write_file(path, lambda fh: fh.write(json.dumps(data, ensure_ascii=False, indent=2) + "\n"))


def load_config(ws):
    cfg = load_json(ws_path(ws, "config.json"), "config.json")
    if not isinstance(cfg, dict):
        raise SdrError("config.json must be a JSON object")
    wrong = shape_errors(cfg)
    if wrong:
        more = f" (and {len(wrong) - 4} more)" if len(wrong) > 4 else ""
        raise SdrError("config.json has values of the wrong kind: " + "; ".join(wrong[:4]) + more)
    return cfg


def shape_errors(cfg):
    """Values of the wrong kind in config.json, said in words before they crash a run."""
    errors = []

    def get(path):
        node = cfg
        for part in path.split("."):
            node = node.get(part) if isinstance(node, dict) else None
        return node

    def number(label, value):
        if value in (None, ""):
            return
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            errors.append(f"{label} must be a number, not {json.dumps(value, ensure_ascii=False)}")

    objects = ("company", "markets", "locale", "goals", "goals.monthly", "scoring", "scoring.fit",
               "scoring.timing", "scoring.timing.signals", "scoring.reach", "scoring.reach.points",
               "scoring.tiers", "scoring.tiers.hot", "scoring.tiers.warm", "dedupe", "dmu", "routing",
               "tools", "budget", "budget.daily_credit_caps", "budget.stop_when_remaining_below",
               "crm", "crm.task_due_days", "notifications", "schedule", "storage", "setup",
               "setup.steps", "anti_icp")
    lists = ("team", "scoring.fit.criteria", "locale.work_days", "locale.holidays",
             "markets.countries", "anti_icp.hard", "anti_icp.soft", "dmu.deliverable_roles",
             "scoring.tiers.hot.roles", "scoring.tiers.hot.requires_signal_types",
             "notifications.recipients")
    for path in objects:
        if get(path) is not None and not isinstance(get(path), dict):
            errors.append(f"{path} must be an object ({{...}}), not "
                          f"{json.dumps(get(path), ensure_ascii=False)[:40]}")
    for path in lists:
        if get(path) is not None and not isinstance(get(path), list):
            errors.append(f"{path} must be a list ([...]), not "
                          f"{json.dumps(get(path), ensure_ascii=False)[:40]}")
    if errors:
        return errors
    for path in ("goals.monthly.hot", "goals.monthly.warm", "goals.max_daily_multiplier",
                 "goals.sourcing_multiplier", "scoring.fit.max", "scoring.timing.max",
                 "scoring.reach.max", "scoring.tiers.hot.min_score", "scoring.tiers.warm.min_score",
                 "scoring.tiers.hot.or_signal_count", "dedupe.max_contacts_per_account",
                 "dedupe.account_cooldown_days", "dedupe.nurture_recheck_days",
                 "dedupe.disqualified_recheck_days", "crm.task_due_days.hot",
                 "crm.task_due_days.warm"):
        number(path, get(path))
    for i, crit in enumerate(get("scoring.fit.criteria") or []):
        if not isinstance(crit, dict):
            errors.append(f"scoring.fit.criteria[{i}] must be an object with id, weight and must_have")
        else:
            number(f"scoring.fit.criteria[{crit.get('id', i)}].weight", crit.get("weight"))
    for kind, spec in (get("scoring.timing.signals") or {}).items():
        if not isinstance(spec, dict):
            errors.append(f'scoring.timing.signals.{kind} must be an object like '
                          '{"points": 20, "window_days": 90}')
        else:
            number(f"scoring.timing.signals.{kind}.points", spec.get("points"))
            number(f"scoring.timing.signals.{kind}.window_days", spec.get("window_days"))
    for key, value in (get("scoring.reach.points") or {}).items():
        number(f"scoring.reach.points.{key}", value)
    for key in ("daily_credit_caps", "stop_when_remaining_below"):
        for tool, value in (get("budget." + key) or {}).items():
            number(f"budget.{key}.{tool}", value)
    for i, member in enumerate(cfg.get("team") or []):
        if not isinstance(member, dict):
            errors.append(f'team[{i}] must be an object like {{"name": "...", "email": "..."}}, '
                          f"not {json.dumps(member, ensure_ascii=False)[:40]}")
            continue
        who = member.get("name") or i
        number(f"team[{who}].weight", member.get("weight"))
        number(f"team[{who}].max_per_day", member.get("max_per_day"))
        segments = member.get("segments")
        if segments is not None and not isinstance(segments, dict):
            errors.append(f"team[{who}].segments must be an object")
        for key, value in (segments or {}).items() if isinstance(segments, dict) else []:
            if value is not None and not isinstance(value, list):
                errors.append(f"team[{who}].segments.{key} must be a list, e.g. "
                              f"[{json.dumps(value, ensure_ascii=False)}]")
    return errors


def as_number(value):
    """Credits as a number, however the run wrote them down."""
    if isinstance(value, bool) or value is None:
        return 0
    if isinstance(value, (int, float)):
        return value
    if isinstance(value, dict):
        return sum(as_number(v) for v in value.values())
    found = re.search(r"-?\d[\d,]*(\.\d+)?", str(value))  # "7 credits", "1,200"
    return float(found.group().replace(",", "")) if found else 0


def norm_outcome(text):
    """What a rep typed in the outcome column, as one of the stages stats counts."""
    key = re.sub(r"[^\w]+", "_", fold_arabic(str(text or "").strip().lower())).strip("_")
    if not key or key in OUTCOME_RANK or key == "disqualified":
        return key
    words = set(key.split("_"))

    def says(marks):
        return any("_" + fold_arabic(mark) in "_" + key for mark in marks)  # at the start of a word

    rejected = ("disqual", "unqualified", "not_qualified", "not_a_fit", "not_fit", "bad_fit", "مرفوض",
                "مش_مناسب", "غير_مناسب", "مش_مؤهل", "غير_مؤهل")
    if not says(rejected) and (words & NEGATIONS or "_t_" in key + "_" or "مردش" in key or "ماردش" in key):
        # "no reply" is not a reply and "no meeting" is not a meeting
        if says(("answer", "repl", "respon", "رد", "الرد", "يرد", "بيرد")) or "ردش" in key:
            return "contacted"
        if says(("contact", "not_yet", "تواصل", "التواصل")):
            return "not_contacted"
        return key
    stages = (("disqualified", rejected),
              ("won", ("signed", "customer", "تم_البيع", "اتقفل", "تعاقد")),
              ("qualified", ("qualified", "opportunity", "proposal", "عرض_سعر")),
              ("meeting", ("meeting", "demo", "booked", "اجتماع", "ميتنج", "موعد")),
              ("replied", ("repl", "respon", "interested", "رد", "الرد")),
              ("contacted", ("contact", "called", "emailed", "reached", "attempt",
                             "تواصل", "التواصل", "اتصال", "اتصل")))
    for stage, marks in stages:
        if says(marks) or (stage == "won" and "won" in words):
            return stage
    return key


def csv_delimiter(text):
    """Comma, semicolon (Excel's separator in many locales) or tab, judged from the header row."""
    first = text.split("\n", 1)[0]
    return max((",", ";", "\t"), key=lambda d: (first.count(d), d == ","))


def csv_is_plain(path):
    """True when the file is comma-separated UTF-8, the form this script writes."""
    with open(path, "rb") as fh:
        raw = fh.read()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return False
    return csv_delimiter(text) == ","


def read_csv(path):
    if not os.path.exists(path):
        return []
    text = read_text(path)
    rows = [
        {k.strip().lower(): (v or "").strip() for k, v in row.items()
         if isinstance(k, str) and isinstance(v, (str, type(None)))}
        for row in csv.DictReader(io.StringIO(text, newline=""), delimiter=csv_delimiter(text))
    ]
    return [row for row in rows if any(row.values())]  # a spreadsheet leaves empty rows behind


def csv_header(path):
    if not os.path.exists(path) or os.path.getsize(path) == 0:
        return []
    text = read_text(path)
    return [h.strip().lower() for h in
            next(csv.reader(io.StringIO(text, newline=""), delimiter=csv_delimiter(text)), [])]


def safe_cell(value):
    """A cell a spreadsheet would run as a formula is stored as text instead."""
    text = str(value) if value is not None else ""
    if text[:1] in ("=", "+", "-", "@", "\t", "\r") and not re.fullmatch(r"[+-]?[\d\s().-]+", text):
        return "'" + text
    return text


def write_csv(path, fields, rows, bom=False):
    def write(fh):
        writer = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    write_file(path, write, bom)


def update_csv(path, key, columns, changes, bom=False):
    """Overwrite `columns` on the rows whose `key` is in `changes`. Other columns are untouched."""
    header = csv_header(path)
    if not header or not changes:
        return 0
    rows, touched = read_csv(path), 0
    for row in rows:
        new = changes.get(row.get(key))
        if new and row.get("date") == new.get("date"):
            for col in columns:
                if col in header and col in new and row.get(col, "") != safe_cell(new[col]):
                    row[col] = safe_cell(new[col])
                    touched += 1
    if touched:
        write_csv(path, header, rows, bom)
    return touched


def append_csv(path, fields, rows, bom=False):
    """Add rows. A file with older columns, or one a spreadsheet re-saved with another
    separator or encoding, is brought back to this script's form first, keeping every column."""
    header = csv_header(path)
    if header and len(set(header) & set(fields)) < 3:
        raise SdrError(f"{os.path.basename(path)} has a header row this script does not recognise "
                       f"({', '.join(header[:4])}...). Restore the header ({', '.join(fields[:5])}, "
                       "...) or the file from a backup; nothing was written")
    old_rows = read_csv(path) if header else []
    fields = list(fields) + [h for h in header if h and h not in fields]
    rows = [{k: safe_cell(v) for k, v in row.items()} for row in rows]
    if not rows and header and header == fields and csv_is_plain(path):
        return
    write_csv(path, fields, old_rows + rows, bom)


def load_candidates(path):
    data = load_json(path, "input")
    if isinstance(data, dict):
        keys = ("candidates", "leads", "people", "companies", "enrich_these", "deliver", "held",
                "waiting", "nurture")
        if any(isinstance(data.get(key), list) for key in keys):
            merged = []
            for key in keys:
                if isinstance(data.get(key), list):
                    merged.extend(data[key])
            data = merged
        elif any(data.get(k) for k in ("company", "domain", "contact_name", "email", "linkedin_url")):
            data = [data]  # one record, not wrapped in a list
        else:
            raise SdrError("input holds no candidates: expected a JSON list of records, or an object "
                           f"with one of these lists: {', '.join(keys)}")
    if not isinstance(data, list):
        raise SdrError("input must be a JSON list of candidate objects")
    bad = [i for i, c in enumerate(data) if not isinstance(c, dict)]
    if bad:
        raise SdrError(f"input items must be objects; bad positions: {bad[:5]}")
    for cand in data:
        if isinstance(cand.get("signals"), dict):
            cand["signals"] = [cand["signals"]]  # one signal, not wrapped in a list
    return data


def emit(obj, out=None, brief=None):
    """Print the result; with --out, save it and print only the summary."""
    if out:
        save_json(out, obj)
        obj = dict(brief if brief is not None else {"summary": obj.get("summary")},
                   written_to=out)
    print(json.dumps(obj, ensure_ascii=False, indent=2))


def num(value):
    """80.0 -> 80, 72.5 -> 72.5: scores read better without a trailing .0"""
    try:
        number = float(value)
    except (TypeError, ValueError):
        return value
    return int(number) if number == int(number) else round(number, 1)


# --------------------------------------------------------------------------
# Normalisation: two records are "the same" when these values match
# --------------------------------------------------------------------------

def fold_arabic(text):
    text = re.sub(r"[\u064B-\u0652\u0640]", "", text)  # tashkeel + tatweel
    return (text.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا")
            .replace("ة", "ه").replace("ى", "ي"))


def norm_company(name):
    if not name:
        return ""
    text = unicodedata.normalize("NFKC", str(name)).lower()
    text = fold_arabic(text)
    text = re.sub(r"[^\w\s]", " ", text, flags=re.UNICODE)
    tokens = [t for t in text.split() if t not in LEGAL_SUFFIXES]
    return " ".join(tokens or text.split())  # a name made only of such words is still a name


def plain_letters(text):
    """Latin letters without their accents: José is Jose. Arabic letters are left alone."""
    split = unicodedata.normalize("NFD", str(text or ""))
    return unicodedata.normalize("NFC", re.sub(r"[\u0300-\u036f]", "", split))


def company_forms(name):
    """The ways one company name is written: "A.B.C. Café & Co" is also "ABC Cafe and Co"."""
    plain = re.sub(r"[.'\u2019]", "", plain_letters(name)).replace("&", " and ")
    return [form for form in dict.fromkeys((norm_company(name), norm_company(plain))) if form]


def norm_person(name):
    """A person's name without what varies between sources: accents, a title in front
    ("Dr."), a middle initial, "Hassan, Sara" and the space in "عبد الرحمن"."""
    text = plain_letters(name)
    if text.count(",") == 1:
        last, first = text.split(",")
        text = f"{first} {last}" if first.strip() and last.strip() else text
    tokens = norm_company(text).split()
    while len(tokens) > 2 and tokens[0] in HONORIFICS:
        tokens = tokens[1:]
    if len(tokens) > 2:
        middle = [t for t in tokens[1:-1] if not re.fullmatch(r"[a-z]", t)]
        tokens = [tokens[0]] + middle + [tokens[-1]]
    return re.sub(r"\bعبد ", "عبد", " ".join(tokens))


def norm_domain(value):
    if not value:
        return ""
    text = str(value).strip().lower()
    text = re.sub(r"^[a-z]+://", "", text)
    text = text.split("/")[0].split("?")[0].split(":")[0]
    if "@" in text:
        text = text.split("@")[-1]
    text = re.sub(r"^www\.", "", text)
    return text.strip(".")


def norm_email(value):
    text = str(value or "").strip().lower()
    return text if re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", text) else ""


def norm_linkedin(value):
    if not value:
        return ""
    text = str(value).strip().lower()
    text = re.sub(r"^[a-z]+://", "", text)
    text = re.sub(r"^([a-z]{1,6}\.)?linkedin\.com", "linkedin.com", text)
    text = text.split("?")[0].split("#")[0].rstrip("/")
    # linkedin.com/in/name/ar is the same profile shown in another language
    text = re.sub(r"^(linkedin\.com/(?:in|pub|company)/[^/]+)/[a-z]{2}(?:[-_][a-z]{2})?$", r"\1", text)
    return text if text.startswith("linkedin.com/") else ""


def norm_role(value):
    """'Economic Buyer' and 'decision-maker' are the roles economic_buyer and decision_maker."""
    return re.sub(r"[\s-]+", "_", str(value or "").strip().lower())


def norm_country(value):
    text = fold_arabic(unicodedata.normalize("NFKC", str(value or "")).strip().lower())
    text = re.sub(r"[.]", "", text)
    for canonical, aliases in COUNTRY_ALIASES.items():
        if text == canonical or text in [fold_arabic(a) for a in aliases]:
            return canonical
    return text


def countable_phone(cand):
    """A number that reaches this person, not the front desk."""
    kind = str(cand.get("phone_type") or "").strip().lower()
    return bool(str(cand.get("phone") or "").strip()) and kind not in SHARED_PHONE_TYPES


def direct_phone(cand):
    """A number the source labelled as this person's own line."""
    kind = re.sub(r"[\s-]+", "_", str(cand.get("phone_type") or "").strip().lower())
    return countable_phone(cand) and kind in DIRECT_PHONE_TYPES


def is_generic_mailbox(email):
    local = re.sub(r"\d+", "", norm_email(email).split("@")[0])
    return bool(local) and (local in GENERIC_MAILBOXES
                            or re.sub(r"[-_]", "", local) in GENERIC_MAILBOXES)


def guessed_email(cand):
    """The status says the address was built from a pattern, not found."""
    status = str(cand.get("email_status") or "").strip().lower()
    return any(mark in status for mark in GUESSED_MARKS)


def lookup_failed(cand):
    """A finder was tried for this person and returned nothing (email_status says so)."""
    status = re.sub(r"[\s-]+", "_", str(cand.get("email_status") or "").strip().lower())
    return status in INVALID_WORDS


def is_waiting(lead):
    """A backlog entry that is waiting for a lookup, not a qualified lead that was held."""
    return bool(lead.get("waiting_since")) and lead.get("tier") not in DELIVERED_TIERS


def email_state(cand):
    """(email, state): verified, accept_all, unverified, generic, invalid, none."""
    email = norm_email(cand.get("email"))
    status = re.sub(r"[\s-]+", "_", str(cand.get("email_status") or "").strip().lower())
    if not email or guessed_email(cand):
        return "", "none"
    if status in INVALID_WORDS:
        return "", "invalid"
    if is_generic_mailbox(email):
        return email, "generic"
    accepts_all = str(cand.get("accept_all") or "").strip().lower() in ("true", "1", "yes")
    if status in CATCH_ALL_WORDS or (accepts_all and status in VERIFIED_WORDS):
        return email, "accept_all"  # the server accepts every address: "valid" proves nothing
    if status in VERIFIED_WORDS:
        return email, "verified"
    return email, "unverified"


AR_PREFIXES = ("وال", "بال", "لل", "ال")
EN_ENDINGS = ("", "s", "r", "rs", "er", "ers", "es")


def title_words(text):
    """Words of a title, folded so Arabic articles and feminine endings do not hide a match."""
    out = []
    for word in re.sub(r"[^\w]+", " ", fold_arabic(str(text or "").lower()), flags=re.UNICODE).split():
        if re.search(r"[\u0600-\u06FF]", word):
            for prefix in AR_PREFIXES:
                if word.startswith(prefix) and len(word) - len(prefix) >= 3:
                    word = word[len(prefix):]
                    break
            if len(word) > 3 and word[-1] in "ةه":
                word = word[:-1]
        out.append(word)
    return out


def phrase_in(words, phrase):
    """True when the words of `phrase` appear in order, allowing plural and -er forms in English."""
    need = title_words(phrase)
    if not need:
        return False
    for i in range(len(words) - len(need) + 1):
        if all(words[i + j] == n or (n.isascii() and words[i + j] in {n + e for e in EN_ENDINGS})
               for j, n in enumerate(need)):
            return True
    return False


def title_is_excluded(cfg, title):
    """The keyword, when the job title contains one the ICP says to skip."""
    dmu = cfg.get("dmu") or {}
    words = title_words(title)
    for keep in dmu.get("keep_title_phrases") or []:
        if str(keep).strip() and phrase_in(words, keep):
            return ""  # a senior seat whose title happens to contain an excluded word
    for word in dmu.get("exclude_title_keywords") or []:
        if str(word).strip() and phrase_in(words, word):
            return str(word).strip().lower()
    return ""


def candidate_domain(cand):
    domain = norm_domain(cand.get("domain") or cand.get("website"))
    if domain in FREE_MAIL:
        domain = ""  # a mail provider is nobody's company
    if not domain:
        mail_domain = norm_domain(norm_email(cand.get("email")))
        if mail_domain and mail_domain not in FREE_MAIL:
            domain = mail_domain
    return domain


def account_key(record):
    """One key per company: the domain when known, else the cleaned name."""
    return candidate_domain(record) or norm_company(record.get("company"))


def person_key(name, account):
    person = norm_person(name)
    return f"{person}@{account}" if person and account else ""


def is_company_only(cand):
    return not (str(cand.get("contact_name") or "").strip() or norm_email(cand.get("email"))
                or norm_linkedin(cand.get("linkedin_url")))


def lead_id(cand):
    """Stable id for a person at a company, so reruns never double count."""
    email = norm_email(cand.get("email"))
    linkedin = norm_linkedin(cand.get("linkedin_url"))
    domain = candidate_domain(cand)
    company = norm_company(cand.get("company"))
    person = norm_company(cand.get("contact_name"))
    if person and (domain or company):
        key = "pn:" + person + "@" + (domain or company)
    elif linkedin:
        key = "li:" + linkedin
    elif email:
        key = "em:" + email
    elif person:
        key = "pn:" + person + "@"
    else:
        key = "co:" + (domain or company)
    return hashlib.sha1(key.encode("utf-8")).hexdigest()[:12]


def name_tokens(name):
    text = unicodedata.normalize("NFKD", str(name or "")).encode("ascii", "ignore").decode()
    return [t for t in re.split(r"[^a-z]+", text.lower()) if len(t) >= 3]


def matches_mailbox(name, local, strict=False):
    """Could `local` (the part before @) be this person's own address? `strict` asks for the
    whole address to fit the name, for someone who already has another address."""
    tokens = name_tokens(name)
    if not tokens:
        return False
    parts = [p for p in re.split(r"[^a-z]+", local.lower()) if p]
    joined = "".join(parts)
    first, last = tokens[0], tokens[-1]
    whole = joined in (first + last, last + first, first[0] + last, first + last[0])
    if strict:
        return whole or (len(parts) >= 2 and all(p in tokens for p in parts))
    return whole or any(p in tokens for p in parts if len(p) >= 3)


# --------------------------------------------------------------------------
# Dates
# --------------------------------------------------------------------------

def parse_date(value):
    if isinstance(value, dt.date):
        return value
    text = str(value or "").strip()
    if not text:
        return None
    try:
        return dt.date.fromisoformat(text[:10])
    except ValueError:
        return None


def today_for(cfg, override=None):
    if override:
        day = parse_date(override)
        if not day:
            raise SdrError(f"--date must be YYYY-MM-DD, got: {override}")
        return day
    tz = (cfg.get("locale") or {}).get("timezone")
    if tz:
        try:
            from zoneinfo import ZoneInfo
            return dt.datetime.now(ZoneInfo(tz)).date()
        except Exception:
            pass  # unknown zone or no tz database: fall back to UTC
    return dt.datetime.now(dt.timezone.utc).date()


def work_day_set(cfg):
    days = (cfg.get("locale") or {}).get("work_days") or DAY_NAMES[:5]
    wanted = {str(d).strip().lower()[:3] for d in days}
    unknown = wanted - set(DAY_NAMES)
    if unknown:
        raise SdrError(f"locale.work_days has unknown days: {sorted(unknown)}")
    return {DAY_NAMES.index(d) for d in wanted}


def is_work_day(cfg, day):
    holidays = {parse_date(h) for h in (cfg.get("locale") or {}).get("holidays") or []}
    return day.weekday() in work_day_set(cfg) and day not in holidays


def month_work_days(cfg, day):
    last = calendar.monthrange(day.year, day.month)[1]
    days = [dt.date(day.year, day.month, n) for n in range(1, last + 1)]
    return [d for d in days if is_work_day(cfg, d)]


def add_work_days(cfg, day, count):
    """The date `count` working days after `day` (0 = today, or the next working day)."""
    current, remaining = day, int(count or 0)
    for _ in range(400):
        if is_work_day(cfg, current):
            if remaining <= 0:
                return current
            remaining -= 1
        current += dt.timedelta(days=1)
    return day


# --------------------------------------------------------------------------
# Workspace state
# --------------------------------------------------------------------------

def load_ledger(ws):
    return read_csv(ws_path(ws, "ledger.csv"))


def load_backlog(ws):
    path = ws_path(ws, "backlog.json")
    if not os.path.exists(path):
        return []
    data = load_json(path, "backlog.json")
    return data if isinstance(data, list) else []


def load_state(ws, name):
    path = ws_path(ws, name)
    if not os.path.exists(path):
        return {}
    data = load_json(path, name)
    return data if isinstance(data, dict) else {}


def month_rows(ledger, day):
    """This month's rows up to `day`, so a report rebuilt for an earlier day says what it said then."""
    prefix, last = day.strftime("%Y-%m"), day.isoformat()
    return [r for r in ledger if r.get("date", "").startswith(prefix) and r.get("date", "")[:10] <= last]


def setting(section, key, default):
    """A number from config.json where 0 is a real answer, not "use the default"."""
    value = (section or {}).get(key)
    return default if value in (None, "") else value


def has_crm(cfg):
    return str((cfg.get("crm") or {}).get("system") or "").strip().lower() not in (
        "", "none", "no", "sheet", "spreadsheet", "csv")


def reason_code(reason):
    return str(reason).split(":")[0].strip()


DISQUALIFIERS = ("anti_icp", "failed_must_have", "excluded_title", "role_not_delivered",
                 "cannot_reach_warm")


def drop_code(reason):
    """Short label for a drop reason, used in summaries and the report."""
    reason = str(reason or "")
    if reason.startswith("disqualified: "):
        flags = [f.split(":")[0] for f in reason[len("disqualified: "):].split("; ")]
        return next((f for f in flags if f in DISQUALIFIERS), flags[0] if flags else "disqualified")
    return reason_code(reason)


# --------------------------------------------------------------------------
# quota
# --------------------------------------------------------------------------

def compute_quota(cfg, ledger, day):
    goals = (cfg.get("goals") or {}).get("monthly") or {}
    multiplier = float((cfg.get("goals") or {}).get("max_daily_multiplier") or 2.0)
    sourcing = float((cfg.get("goals") or {}).get("sourcing_multiplier") or 3.0)
    work_days = month_work_days(cfg, day)
    working_today = is_work_day(cfg, day)
    days_left = [d for d in work_days if d >= day]
    # A run that starts mid-month owes only the rest of that month's share. With no
    # goals.start_date, the start is the first day anything was recorded, or today.
    start = parse_date((cfg.get("goals") or {}).get("start_date"))
    start_from = "goals.start_date"
    if not start:
        recorded = [d for d in (parse_date(r.get("date")) for r in ledger) if d]
        start = min(recorded) if recorded else day
        start_from = "the first recorded run" if recorded else "today, the first run"
    prorated = (start.year, start.month) == (day.year, day.month) and \
        any(d < start for d in work_days)
    not_started = day < start
    active = [d for d in work_days if d >= start] if prorated else work_days
    elapsed = len([d for d in active if d < day])
    this_month = month_rows(ledger, day)

    out = {
        "date": day.isoformat(),
        "is_work_day": working_today,
        "work_days_in_month": len(work_days),
        "work_days_left_including_today": len(days_left),
        "tiers": {},
    }
    for tier in DELIVERED_TIERS:
        full_goal = int(goals.get(tier) or 0)
        goal = math.ceil(full_goal * len(active) / len(work_days)) if prorated and work_days else full_goal
        delivered = len([r for r in this_month if r.get("tier") == tier])
        delivered_today = len([r for r in this_month
                               if r.get("tier") == tier and r.get("date") == day.isoformat()])
        remaining = max(0, goal - delivered)
        base = full_goal / len(work_days) if work_days else 0.0
        if not working_today or not days_left or not_started:
            target = 0
        else:
            even = math.ceil((remaining + delivered_today) / len(days_left))
            cap = math.ceil(base * multiplier) if base else 0
            target = max(0, min(even, cap) - delivered_today)
        expected = 0.0 if not_started else base * elapsed
        gap = delivered - delivered_today - expected
        pace = "on_track"
        if gap < -max(1.0, 0.1 * goal):
            pace = "behind"
        elif gap > max(1.0, 0.1 * goal):
            pace = "ahead"
        out["tiers"][tier] = {
            "monthly_goal": goal,
            "delivered_this_month": delivered,
            "delivered_today": delivered_today,
            "remaining": remaining,
            "target_today": target,
            "expected_by_now": round(expected, 1),
            "pace": pace,
            "typical_per_day": round(base, 1),
        }
    total = sum(t["target_today"] for t in out["tiers"].values())
    out["target_today_total"] = total
    out["candidates_to_source"] = math.ceil(total * sourcing)
    if prorated:
        out["note"] = (f"First month: goals are prorated from {start_from} "
                       f"({start.isoformat()}), {len(active)} of {len(work_days)} working days.")
    if not_started:
        out["note"] = (f"goals.start_date is {start.isoformat()}: nothing is due before it. For a "
                       "pilot or an extra batch, run precheck and pipeline with --ignore-quota.")
    if not working_today:
        out["note"] = "Not a working day in locale.work_days/holidays; nothing is due."
    return out


# --------------------------------------------------------------------------
# dedupe
# --------------------------------------------------------------------------

def read_exclusions(ws):
    """exclusions.csv with the column names a CRM export uses mapped to this script's."""
    rows = []
    for row in read_csv(ws_path(ws, "exclusions.csv")):
        fixed = {}
        for key, value in row.items():
            fixed.setdefault(EXCLUSION_ALIASES.get(key, key), value)
        rows.append(fixed)
    return rows


def parent_domains(domain):
    """careers.acme.test is also acme.test: a client's subdomain is still the client."""
    parts = str(domain or "").split(".")
    return [".".join(parts[i:]) for i in range(max(1, len(parts) - 1))] if domain else []


SECOND_LEVEL = {"co", "com", "net", "org", "gov", "edu", "ac", "or", "ne", "go", "sch", "mil"}


def base_domain(domain):
    """The company's own domain as far as can be told without a suffix list: acme.test for
    shop.acme.test, acme.com.eg for acme.com.eg."""
    parts = str(domain or "").split(".")
    keep = 3 if len(parts) >= 3 and len(parts[-1]) == 2 and parts[-2] in SECOND_LEVEL else 2
    return ".".join(parts[-keep:])


def is_source(value):
    """A link, or tool:<name>. "n/a", "unknown" or a sentence is not where a fact came from."""
    return bool(re.match(r"^(tool:\S+|(https?://)?[\w-]+(\.[\w-]+)+([/?#]\S*)?)$",
                         str(value or "").strip(), re.I))


def as_list(value):
    if isinstance(value, str):
        return [] if value.strip().lower() in NO_VALUES else [value]
    return list(value) if isinstance(value, (list, tuple, set)) else []


def as_bool(value):
    if isinstance(value, bool):
        return value
    text = str(value).strip().lower() if isinstance(value, str) else ""
    return True if text in ("true", "yes", "y") else False if text in ("false", "no", "n") else None


def build_exclusion_index(ws):
    """Company-level and person-level exclusions.

    client, open_deal, competitor and partner rows always exclude the whole
    company. A dnc row excludes the company only when it names no person
    (no email, contact_name or linkedin_url); otherwise it excludes that
    person alone.
    """
    index = {"email": {}, "domain": {}, "name": {}, "linkedin": {}, "person": {},
             "dnc_locals": {}, "dnc_accounts": set(), "name_only": {}}
    rows = []
    for row in read_exclusions(ws):
        # one cell holding two domains or two addresses ("acme.test; acme.eg") is a row for each
        cells = [[part for part in re.split(r"[\s,;|]+", str(row.get(key) or "")) if part] or [""]
                 for key in ("domain", "email")]
        rows += [dict(row, domain=domain, email=email) for domain in cells[0] for email in cells[1]]
    for row in rows:
        kind = str(row.get("type") or "excluded").strip().lower()
        email = norm_email(row.get("email"))
        domain = norm_domain(row.get("domain")) or (
            norm_domain(email) if email and norm_domain(email) not in FREE_MAIL else "")
        name = norm_company(row.get("company"))
        linkedin = norm_linkedin(row.get("linkedin_url"))
        person = str(row.get("contact_name") or "").strip()
        person_level = kind == "dnc" and (email or linkedin or person)
        if email:
            index["email"][email] = kind
        if linkedin:
            index["linkedin"][linkedin] = kind
        if person:
            for account in (domain, name):
                key = person_key(person, account)
                if key:
                    index["person"][key] = kind
        if person_level:
            for account in (domain, name):
                if account:
                    index["dnc_accounts"].add(account)
            if email and domain:
                index["dnc_locals"].setdefault(domain, []).append(email.split("@")[0])
        else:
            if norm_domain(row.get("domain")) and norm_domain(row.get("domain")) not in FREE_MAIL:
                index["domain"][norm_domain(row.get("domain"))] = kind
            for form in company_forms(row.get("company")):
                index["name"][form] = kind
            if name:
                if not norm_domain(row.get("domain")):
                    index["name_only"][name] = kind
    return index


def exclusion_reason(index, cand):
    email = norm_email(cand.get("email"))
    linkedin = norm_linkedin(cand.get("linkedin_url"))
    domain = candidate_domain(cand)
    name = norm_company(cand.get("company"))
    if email and email in index["email"]:
        return f"excluded_{index['email'][email]}: email is on the exclusion list"
    if linkedin and linkedin in index["linkedin"]:
        return f"excluded_{index['linkedin'][linkedin]}: LinkedIn profile is on the exclusion list"
    for account in (domain, name):
        key = person_key(cand.get("contact_name"), account)
        if key and key in index["person"]:
            return f"excluded_{index['person'][key]}: this person is on the exclusion list"
    for listed in parent_domains(domain):
        if listed in index["domain"]:
            return f"excluded_{index['domain'][listed]}: domain is on the exclusion list"
    mail_domain = norm_domain(email) if email else ""
    for listed in parent_domains(mail_domain) if mail_domain not in FREE_MAIL else []:
        if listed in index["domain"]:
            return (f"excluded_{index['domain'][listed]}: the email address is on the domain of "
                    f"an excluded company ({listed})")
    for form in company_forms(cand.get("company")):
        if form in index["name"]:
            return f"excluded_{index['name'][form]}: company is on the exclusion list"
    if name:
        # A row with no domain can only be matched by name, so match its longer
        # and shorter forms too ("Norvik" and "Norvik Technologies").
        tokens = name.split()
        for listed, kind in index["name_only"].items():
            other = listed.split()
            short, long_ = (other, tokens) if len(other) <= len(tokens) else (tokens, other)
            if short != long_ and long_[:len(short)] == short and len("".join(short)) >= 5:
                return (f"excluded_{kind}_probable: name matches '{listed}' on the exclusion list, "
                        "which has no domain; add the domain there if this is a different company")
    # Someone who asked not to be contacted is still that person under a second address.
    for listed in parent_domains(domain):
        for local in index["dnc_locals"].get(listed, []):
            if matches_mailbox(cand.get("contact_name"), local, strict=bool(email)):
                return (f"excluded_dnc_probable: name matches the do-not-contact address "
                        f"{local}@{listed}; do not reveal or deliver without a human check")
    return None


def new_signal_since(cand, since, cfg=None, day=None):
    """A sourced, dated signal newer than `since` reopens a company. With `cfg` and `day` it
    must also be one the scorer would count: a known type, not dated in the future."""
    known = None if cfg is None else \
        set(((cfg.get("scoring") or {}).get("timing") or {}).get("signals") or {})
    for sig in cand.get("signals") or []:
        if isinstance(sig, dict) and is_source(sig.get("source_url")):
            when = parse_date(sig.get("date"))
            if known is not None and sig.get("type") not in known:
                continue
            if when and day and (when - day).days > 1:
                continue
            if when and (since is None or when > since):
                return True
    return False


def facts_stamp(cand):
    """Changes when the answers a company was rejected on change."""
    facts = json.dumps([cand.get("fit"), cand.get("anti_icp"), cand.get("anti_icp_soft")],
                       sort_keys=True, default=str, ensure_ascii=False)
    return hashlib.sha1(facts.encode("utf-8")).hexdigest()[:10]


def account_keys(domain, name, lookup=False):
    """The keys a company is filed under. A name matches a name only when one side has no
    domain, so two companies that share a name and have different domains stay apart."""
    keys = ["d:" + domain] if domain else []
    if name and lookup:
        keys.append(("nx:" if domain else "n:") + name)
    elif name:
        keys += ["n:" + name] + ([] if domain else ["nx:" + name])
    return keys


def something_new(cand, row, cfg=None, day=None):
    """Has this person gained a signal or a contact route since the ledger row was written?"""
    if new_signal_since(cand, parse_date(row.get("date")), cfg, day):
        return True
    if email_state(cand)[1] not in ("none", "invalid") and not norm_email(row.get("email")):
        return True
    return countable_phone(cand) and not str(row.get("phone") or "").strip()


def model_stamp(cfg):
    """Changes whenever the rules that reject a company change (scoring or Anti-ICP)."""
    rules = json.dumps([cfg.get("scoring") or {}, cfg.get("anti_icp") or {}], sort_keys=True)
    return hashlib.sha1(rules.encode("utf-8")).hexdigest()[:10]


def dedupe(cfg, ws, candidates, day):
    rules = cfg.get("dedupe") or {}
    max_per_account = int(rules.get("max_contacts_per_account") or 2)
    cooldown = int(setting(rules, "account_cooldown_days", 90))
    recheck = int(setting(rules, "nurture_recheck_days", 30))
    index = build_exclusion_index(ws)
    seen_cache = load_state(ws, "seen.json")
    stamp = model_stamp(cfg)

    delivered_ids, recent_nurture, account_counts = set(), {}, {}
    delivered_contacts, last_delivery, nurture_accounts, known = set(), {}, {}, {}
    domains_of = {}
    for row in load_ledger(ws):
        row_day = parse_date(row.get("date"))
        age = (day - row_day).days if row_day else 0
        tier = str(row.get("tier") or "").strip().lower()
        row_domain, row_name = norm_domain(row.get("domain")), norm_company(row.get("company"))
        keys = account_keys(row_domain, row_name)
        if row_domain and row_name:
            domains_of.setdefault(row_name, set()).add(row_domain)
        if tier in DELIVERED_TIERS:
            delivered_ids.add(row.get("lead_id"))
            for key in (norm_email(row.get("email")), norm_linkedin(row.get("linkedin_url")),
                        person_key(row.get("contact_name"), row_domain),
                        person_key(row.get("contact_name"), row_name)):
                if key:
                    delivered_contacts.add(key)
            if age <= cooldown:
                for key in keys:
                    account_counts[key] = account_counts.get(key, 0) + 1
                    known.setdefault(key, []).append(row.get("contact_name") or row.get("email"))
                    if row_day and (key not in last_delivery or row_day > last_delivery[key]):
                        last_delivery[key] = row_day
        elif tier == "nurture" and age <= recheck:
            # A row with no email and no failed lookup was never looked up: it does not block.
            if norm_email(row.get("email")) or lookup_failed(row) or str(row.get("phone") or "").strip():
                recent_nurture[row.get("lead_id")] = row
            for key in keys if row_day else []:
                nurture_accounts[key] = max(row_day, nurture_accounts.get(key, row_day))

    # The same company written once with its domain and once without is one company: give the
    # record without one the domain, when the name points to exactly one.
    batch = [dict(c) for c in candidates]
    for cand in batch:
        if candidate_domain(cand) and norm_company(cand.get("company")):
            domains_of.setdefault(norm_company(cand.get("company")), set()).add(candidate_domain(cand))
    for cand in batch:
        found = domains_of.get(norm_company(cand.get("company"))) or ()
        if not candidate_domain(cand) and len(found) == 1:
            cand["domain"] = next(iter(found))

    kept, dropped, seen, seen_contacts = [], [], set(), set()
    for cand in batch:
        cand["lead_id"] = lead_id(cand)
        email = norm_email(cand.get("email"))
        linkedin = norm_linkedin(cand.get("linkedin_url"))
        domain = candidate_domain(cand)
        name = norm_company(cand.get("company"))
        account = domain or name
        look = account_keys(domain, name, lookup=True)
        count = max([account_counts.get(k, 0) for k in look] or [0])
        last = max([last_delivery[k] for k in look if k in last_delivery], default=None)
        shelved_on = max([nurture_accounts[k] for k in look if k in nurture_accounts], default=None)
        people_here = []
        for key in look:
            people_here += [p for p in known.get(key, []) if p not in people_here]
        contacts = {k for k in (email, linkedin, person_key(cand.get("contact_name"), domain),
                                person_key(cand.get("contact_name"), name)) if k}
        company_only = is_company_only(cand)
        remembered = seen_cache.get(account) if company_only and account else None
        reason = exclusion_reason(index, cand)
        if reason:
            pass
        elif not account and not email and not linkedin:
            reason = "no_identity: needs a company, domain, email or LinkedIn URL"
        elif cand["lead_id"] in delivered_ids or contacts & delivered_contacts:
            reason = "already_delivered: this person is already in the ledger"
        elif cand["lead_id"] in recent_nurture \
                and not something_new(cand, recent_nurture[cand["lead_id"]], cfg, day):
            reason = (f"recently_evaluated: scored below warm in the last {recheck} days; looked at "
                      "again on a newer sourced signal or a newly found email or phone")
        elif cand["lead_id"] in seen or contacts & seen_contacts:
            reason = "duplicate_in_batch"
        elif account and count >= max_per_account:
            reason = (f"account_cap: {max_per_account} contacts already delivered "
                      f"for this company in the last {cooldown} days")
        elif company_only and last and not new_signal_since(cand, last, cfg, day):
            reason = (f"account_in_cooldown: {count} contact(s) delivered, "
                      f"last on {last.isoformat()}; reopened only by a newer sourced signal")
        elif company_only and shelved_on and not new_signal_since(cand, shelved_on, cfg, day):
            reason = (f"recently_evaluated: scored below warm on "
                      f"{shelved_on.isoformat()}; rechecked after {recheck} days "
                      "or on a newer sourced signal")
        elif remembered and parse_date(remembered.get("until")) and day <= parse_date(remembered["until"]) \
                and remembered.get("date") != day.isoformat() \
                and remembered.get("model") in (None, stamp) \
                and remembered.get("facts") in (None, facts_stamp(cand)) \
                and not new_signal_since(cand, parse_date(remembered.get("date")), cfg, day):
            reason = (f"recently_rejected: {remembered.get('reason')} "
                      f"(on {remembered.get('date')}, rechecked after {remembered.get('until')})")
        if reason:
            dropped.append({"lead_id": cand["lead_id"], "company": cand.get("company"),
                            "contact_name": cand.get("contact_name"), "reason": reason})
            continue
        seen.add(cand["lead_id"])
        seen_contacts |= contacts
        if domain and not cand.get("domain"):
            cand["domain"] = domain
        notes = []
        if {domain, name} & index["dnc_accounts"] - {""}:
            notes.append("account_has_do_not_contact_person")
        if people_here:
            cand["already_delivered_here"] = people_here
            cand["contact_slots_left"] = max(0, max_per_account - len(people_here))
            notes.append("account_reopened_by_new_signal")
        if notes:
            cand["account_notes"] = notes
        if account:
            cand["_slots"] = max(0, max_per_account - count)
        kept.append(cand)
    return kept, dropped


def role_rank(cfg, lead):
    dmu = cfg.get("dmu") or {}
    order = [norm_role(dmu.get("approach_first"))] + \
        [norm_role(r) for r in (dmu.get("deliverable_roles") or [])] + ROLE_ORDER
    order = [r for i, r in enumerate(order) if r and r not in order[:i]]
    role = norm_role(lead.get("dmu_role"))
    return order.index(role) if role in order else len(order)


def apply_account_cap(cfg, leads):
    """Keep the best people per company: Hot first, then by role, then by score."""
    limit = int((cfg.get("dedupe") or {}).get("max_contacts_per_account") or 2)
    # One person per role before a second person in the same role.
    nth, seen_roles = {}, {}
    for lead in sorted(leads, key=lambda l: (l["tier"] != "hot", -float(l["score"]))):
        key = (account_key(lead), norm_role(lead.get("dmu_role")))
        nth[lead["lead_id"]] = seen_roles.get(key, 0)
        seen_roles[key] = seen_roles.get(key, 0) + 1
    ranked = sorted(leads, key=lambda l: (l["tier"] != "hot", nth[l["lead_id"]],
                                          role_rank(cfg, l), -float(l["score"])))
    taken, keep, over = {}, [], []
    for lead in ranked:
        account = account_key(lead)
        slots = lead.get("_slots", limit)
        if account and taken.get(account, 0) >= slots:
            over.append({"lead_id": lead["lead_id"], "company": lead.get("company"),
                         "contact_name": lead.get("contact_name"),
                         "reason": f"account_cap: only {limit} contact(s) per company "
                                   "(dedupe.max_contacts_per_account); higher-priority people "
                                   "at this company were kept"})
            continue
        taken[account] = taken.get(account, 0) + 1
        keep.append(lead)
    return keep, over


# --------------------------------------------------------------------------
# score
# --------------------------------------------------------------------------

def hot_signal_types(cfg):
    """Signal types of which a Hot lead must show at least one. Empty: any fresh signal will do."""
    hot = (((cfg.get("scoring") or {}).get("tiers") or {}).get("hot") or {})
    return [str(t).strip().lower() for t in (hot.get("requires_signal_types") or []) if str(t).strip()]


def hot_signal_count(cfg):
    """How many different fresh signals together stand in for a required type. 0: none do."""
    hot = (((cfg.get("scoring") or {}).get("tiers") or {}).get("hot") or {})
    try:
        return max(0, int(hot.get("or_signal_count") or 0))
    except (TypeError, ValueError):
        return 0


def score_candidate(cfg, cand, day, stage="full"):
    scoring = cfg.get("scoring") or {}
    fit_cfg = scoring.get("fit") or {}
    timing_cfg = scoring.get("timing") or {}
    reach_cfg = scoring.get("reach") or {}
    tiers = scoring.get("tiers") or {}
    flags = list(cand.get("account_notes") or [])

    # Fit: how closely the company matches the ICP.
    criteria = fit_cfg.get("criteria") or []
    fit_max = float(setting(fit_cfg, "max", 50))
    answers = cand.get("fit")
    if not isinstance(answers, dict):
        if answers:
            flags.append("fit_is_not_an_object_ignored")  # expected {"criterion_id": true/false}
        answers = {}
    answers = {key: as_bool(value) for key, value in answers.items()}
    total_weight = sum(float(c.get("weight") or 0) for c in criteria) or 1.0
    earned, failed_must, unknown_must = 0.0, [], []
    for crit in criteria:
        value = answers.get(crit.get("id"))
        if value is True:
            earned += float(crit.get("weight") or 0)
        elif crit.get("must_have"):
            (failed_must if value is False else unknown_must).append(crit.get("id"))
    fit_points = round(fit_max * earned / total_weight, 1)
    unknown_weight = sum(float(c.get("weight") or 0) for c in criteria
                         if answers.get(c.get("id")) is None)
    fit_if_confirmed = round(fit_max * (earned + unknown_weight) / total_weight, 1)
    unknown_ids = [c.get("id") for c in criteria if answers.get(c.get("id")) is None]
    rules = cfg.get("anti_icp") or {}
    known_soft = {str(r).strip().lower() for r in (rules.get("soft") or [])}
    known_hard = {str(r).strip().lower() for r in (rules.get("hard") or [])}
    named = [str(a).strip() for a in as_list(cand.get("anti_icp")) if str(a).strip()]
    named_soft = [str(a).strip() for a in as_list(cand.get("anti_icp_soft")) if str(a).strip()]
    # config.json decides which rules are hard; a rule it does not list is treated as hard.
    anti = [a for a in named if a.lower() not in known_soft] + \
           [a for a in named_soft if a.lower() in known_hard]
    soft = [a for a in named if a.lower() in known_soft] + \
           [a for a in named_soft if a.lower() not in known_hard]
    unlisted = [a for a in named + named_soft
                if (known_soft or known_hard) and a.lower() not in known_soft | known_hard
                and not a.lower().startswith("must_have:")]

    # Timing: evidence that now is a good moment. No source, no points.
    signal_cfg = timing_cfg.get("signals") or {}
    timing_max = float(setting(timing_cfg, "max", 30))
    best, fresh, top, top_rank, counted, fresh_kinds = {}, False, None, None, set(), set()
    if cand.get("signals") and not isinstance(cand["signals"], list):
        flags.append("signals_is_not_a_list_ignored")
    for sig in cand.get("signals") or []:
        if not isinstance(sig, dict):
            continue
        kind = sig.get("type")
        spec = signal_cfg.get(kind)
        if spec is None:
            flags.append(f"unknown_signal_type:{kind}")
            continue
        if not str(sig.get("source_url") or "").strip():
            flags.append(f"signal_without_source_ignored:{kind}")
            continue
        if not is_source(sig.get("source_url")):
            flags.append(f"signal_source_is_not_a_link_ignored:{kind}")
            continue
        points = float(spec.get("points") or 0)
        window = spec.get("window_days")
        sig_day = parse_date(sig.get("date"))
        if window in (None, 0, ""):
            factor, is_fresh = 1.0, False  # evergreen, e.g. technology in use
        elif not sig_day:
            flags.append(f"signal_without_date_ignored:{kind}")
            continue
        elif (sig_day - day).days > 1:
            flags.append(f"signal_dated_in_future_ignored:{kind}")
            continue
        else:
            age = max(0, (day - sig_day).days)
            if age > int(window):
                flags.append(f"stale_signal:{kind}")
                continue
            factor, is_fresh = (1.0 if age <= int(window) / 2 else 0.5), True
        value = points * factor
        if value > best.get(kind, 0):
            best[kind] = value
        counted.add(str(kind).lower())
        if is_fresh:
            fresh_kinds.add(str(kind).lower())
        fresh = fresh or is_fresh
        if top is None or (is_fresh, value) > top_rank:  # the dated event is the one a rep quotes
            top, top_rank = (value, sig), (is_fresh, value)
    timing_points = round(float(min(timing_max, sum(best.values()))), 1)

    # Reach: can a rep actually get hold of this person?
    reach_points_cfg = reach_cfg.get("points") or {}
    reach_max = float(setting(reach_cfg, "max", 20))
    email, state = email_state(cand)
    has_phone = countable_phone(cand)
    has_linkedin = bool(norm_linkedin(cand.get("linkedin_url")))
    if str(cand.get("phone") or "").strip() and not has_phone:
        flags.append("switchboard_phone_not_counted")
    if state == "generic":
        flags.append("generic_mailbox_not_counted_as_verified")  # info@ is not this person
    elif state == "invalid":
        flags.append("invalid_email_ignored")
    reach = 0.0
    personal_email = bool(email) and state != "generic"
    if personal_email:
        key = {"verified": "email_verified", "accept_all": "email_accept_all"}.get(
            state, "email_unverified")
        reach += float(reach_points_cfg.get(key) or 0)
    if has_phone:
        reach += float(reach_points_cfg.get("phone") or 0)
    if has_linkedin:
        reach += float(reach_points_cfg.get("linkedin") or 0)
    reach_points = round(min(reach_max, reach), 1)

    if stage == "fit":
        score = round(fit_points + timing_points, 1)
    else:
        score = round(fit_points + timing_points + reach_points, 1)

    hot = tiers.get("hot") or {}
    warm = tiers.get("warm") or {}
    hot_min = float(setting(hot, "min_score", 75))
    warm_min = float(setting(warm, "min_score", 50))
    reachable = (state == "verified" or direct_phone(cand)
                 or (bool(hot.get("accept_catch_all")) and state == "accept_all"))
    if has_phone and not direct_phone(cand):
        flags.append("phone_type_unknown_not_counted_as_direct")
    role = norm_role(cand.get("dmu_role"))
    hot_roles = [norm_role(r) for r in (hot.get("roles") or [])]
    deliverable = [norm_role(r) for r in
                   ((cfg.get("dmu") or {}).get("deliverable_roles") or [])]
    bad_title = title_is_excluded(cfg, cand.get("title"))

    hard = []
    if anti:
        hard.append("anti_icp:" + ",".join(str(a) for a in anti))
    if failed_must:
        hard.append("failed_must_have:" + ",".join(failed_must))
    if bad_title:
        hard.append("excluded_title:" + bad_title)
    if hard:
        tier = "disqualified"
        flags += hard
    elif stage == "fit":
        tier = "shortlist"
        ceiling = fit_if_confirmed + timing_points + reach_max
        if ceiling < warm_min:
            tier = "disqualified"
            flags.append(f"cannot_reach_warm:best_possible_{num(ceiling)}_of_{num(warm_min)}")
        elif score + reach_max < warm_min:
            # Only reachable if the unknown criteria turn out true: check them before paying.
            flags.append("needs_fit_check:" + ",".join(str(i) for i in unknown_ids))
    elif deliverable and role and role not in deliverable:
        tier = "disqualified"
        flags.append("role_not_delivered:" + role)
    else:
        hot_blockers = []
        if score < hot_min:
            hot_blockers.append(f"score_{num(score)}_of_{num(hot_min)}")
        if hot.get("requires_fresh_signal", True) and not fresh:
            hot_blockers.append("no_fresh_signal")
        needed, together = hot_signal_types(cfg), hot_signal_count(cfg)
        if needed and not counted & set(needed) and not (together and len(fresh_kinds) >= together):
            hot_blockers.append("needs_signal:" + "/".join(needed)
                                + (f"_or_{together}_fresh_signals" if together else ""))
        if hot.get("requires_reachable", True) and not reachable:
            hot_blockers.append("no_verified_contact")
        if cand.get("contact_unconfirmed"):
            hot_blockers.append("contact_unconfirmed")
        if soft:
            hot_blockers.append("soft_exclusion")
        if hot_roles and role not in hot_roles:
            hot_blockers.append("not_a_decision_role")
        if unknown_must:
            hot_blockers.append("unverified_must_have")
        if not hot_blockers:
            tier = "hot"
        elif score >= warm_min and (personal_email or has_phone or has_linkedin):
            tier = "warm"
            flags += ["not_hot_because:" + b for b in hot_blockers]
        else:
            tier = "nurture"
    if unknown_must:
        flags.append("unknown_must_have:" + ",".join(unknown_must))
    if soft and tier != "disqualified":
        flags.append("soft_exclusion:" + ",".join(soft))
    if unlisted:
        flags.append("anti_icp_rule_not_in_config:" + ",".join(unlisted))

    result = dict(cand)
    result.pop("account_notes", None)
    if stage == "fit":
        result.pop("_slots", None)
    result.update({
        "score": num(score),
        "tier": tier,
        "breakdown": {"fit": num(fit_points), "timing": num(timing_points),
                      "reach": 0 if stage == "fit" else num(reach_points)},
        "flags": flags,
    })
    if state != "none":
        result["email_status"] = "not_found" if state == "invalid" else state
    if state == "invalid" or guessed_email(cand):
        result["email"] = ""  # an address that failed, or was built from a pattern, is not kept
        if guessed_email(cand):
            flags.append("guessed_email_discarded")
            result["email_status"] = ""
    if stage != "fit":
        # the most this person could score with a perfect contact route
        result["best_possible"] = num(fit_points + timing_points + reach_max)
    if top:
        result["top_signal"] = top[1].get("type")
        result["signal_date"] = top[1].get("date") or ""
        result["source_url"] = top[1].get("source_url") or ""
    return result


# --------------------------------------------------------------------------
# assign
# --------------------------------------------------------------------------

def routing_country(cfg, lead):
    """The country a lead is routed by: where the contact sits, unless the team routes by trigger."""
    by_trigger = str((cfg.get("routing") or {}).get("route_by") or "").lower() == "trigger_country"
    return (lead.get("routing_country") if by_trigger else "") or lead.get("country")


def rep_matches(cfg, rep, lead):
    seg = rep.get("segments") or {}

    def ok(key, value, norm=lambda v: str(v or "").strip().lower()):
        wanted = [norm(x) for x in (seg.get(key) or []) if str(x).strip()]
        return not wanted or norm(value) in wanted

    return (ok("countries", routing_country(cfg, lead), norm_country) and ok("industries", lead.get("industry"))
            and ok("tiers", lead.get("tier")))


def assign(cfg, ledger, leads, day):
    team = [r for r in (cfg.get("team") or []) if r.get("active", True) and r.get("name")]
    routing = cfg.get("routing") or {}
    fallback = routing.get("fallback_owner") or ""
    keep_owner = routing.get("keep_account_owner", True)
    due_days = (cfg.get("crm") or {}).get("task_due_days") or {}

    month = month_rows(ledger, day)
    load = {}       # (owner, tier) -> delivered this month
    today_load = {}  # owner -> delivered today
    account_owner = {}
    for row in ledger:
        account = norm_domain(row.get("domain")) or norm_company(row.get("company"))
        if account and row.get("owner") and row.get("tier") in DELIVERED_TIERS:
            account_owner[account] = row["owner"]
    for row in month:
        if row.get("tier") in DELIVERED_TIERS and row.get("owner"):
            key = (row["owner"], row["tier"])
            load[key] = load.get(key, 0) + 1
            if row.get("date") == day.isoformat():
                today_load[row["owner"]] = today_load.get(row["owner"], 0) + 1

    names = {r["name"] for r in team}
    order = sorted(leads, key=lambda l: (l.get("tier") != "hot", -float(l.get("score") or 0)))
    for lead in order:
        account = account_key(lead)
        owner, why = None, ""
        if keep_owner and account_owner.get(account) in names:
            owner, why = account_owner[account], "same account as an earlier lead"
        else:
            eligible = [r for r in team if rep_matches(cfg, r, lead)
                        and float(setting(r, "weight", 1)) > 0]
            if lead.get("routing_country") and routing_country(cfg, lead) != lead["routing_country"]:
                lead.setdefault("flags", []).append("routing_country_ignored:routing.route_by_is_contact_country")
            pool = [r for r in eligible
                    if not r.get("max_per_day")
                    or today_load.get(r["name"], 0) < int(r["max_per_day"])]
            if pool:
                rep = min(pool, key=lambda r: (
                    load.get((r["name"], lead.get("tier")), 0) / float(setting(r, "weight", 1)),
                    team.index(r)))
                owner = rep["name"]
                why = "balanced by tier and weight" + (
                    "" if len(eligible) == len(team) else " within matching segment")
            elif fallback:
                owner, why = fallback, "no eligible rep (segment or daily cap); fallback owner"
            else:
                owner, why = "", "unassigned: no eligible rep and no routing.fallback_owner"
        lead["owner"] = owner
        lead["owner_reason"] = why
        lead["task_due"] = add_work_days(cfg, day, due_days.get(lead.get("tier"), 0)).isoformat()
        if owner:
            rep_cfg = next((r for r in team if r["name"] == owner), {})
            lead["owner_crm_id"] = rep_cfg.get("crm_owner_id", "")
            lead["owner_email"] = rep_cfg.get("email", "")
            key = (owner, lead.get("tier"))
            load[key] = load.get(key, 0) + 1
            today_load[owner] = today_load.get(owner, 0) + 1
            if account:
                account_owner[account] = owner
    return leads


# --------------------------------------------------------------------------
# Commands
# --------------------------------------------------------------------------

def readiness(cfg):
    """What still stops an unattended run. Empty list: nothing does."""
    blocking = []
    steps = (cfg.get("setup") or {}).get("steps")
    if isinstance(steps, dict):
        blocking += [f"setup step not finished: {s}" for s in SETUP_STEPS
                     if s not in ("pilot", "schedule") and not steps.get(s)]
    tools = cfg.get("tools") or {}
    if not any(tools.get(k) for k in ("company_search", "signals")):
        blocking.append("tools.company_search and tools.signals are both empty: nowhere to look")
    if not (cfg.get("team") or []):
        blocking.append("team is empty: nobody to give leads to")
    return blocking


def require_ready(cfg, command):
    blocking = readiness(cfg)
    if blocking:
        raise SdrError(f"{command} refused: this workspace is not ready ("
                       + "; ".join(blocking) + "). Run validate and finish Setup first.")


def cmd_init(args):
    os.makedirs(ws_path(args.workspace, "reports"), exist_ok=True)
    created, kept = [], []
    for name in sorted(os.listdir(TEMPLATES)):
        target = ws_path(args.workspace, name)
        if os.path.exists(target):
            kept.append(name)
        else:
            shutil.copyfile(os.path.join(TEMPLATES, name), target)
            created.append(name)
    if not os.path.exists(ws_path(args.workspace, "backlog.json")):
        save_json(ws_path(args.workspace, "backlog.json"), [])
        created.append("backlog.json")
    emit({"workspace": os.path.abspath(args.workspace), "created": created,
          "already_present": kept,
          "next": "Record this folder in storage.workspace_location and tell the user where it is."})


def cmd_validate(args):
    errors, warnings = [], []
    ws = args.workspace
    for name in ("config.json", "company-profile.md", "icp.md", "exclusions.csv"):
        if not os.path.exists(ws_path(ws, name)):
            errors.append(f"missing file: {name}")
    cfg = {}
    if os.path.exists(ws_path(ws, "config.json")):
        try:
            cfg = load_config(ws)
        except SdrError as exc:
            errors.append(str(exc))
    if cfg:
        if cfg.get("_template"):
            errors.append("config.json is still the untouched template: tailor scoring, goals and team "
                          "to this company, then set \"_template\": false")
        goals = (cfg.get("goals") or {}).get("monthly") or {}
        if not (int(goals.get("hot") or 0) or int(goals.get("warm") or 0)):
            errors.append("goals.monthly.hot and goals.monthly.warm are both 0")
        try:
            work_day_set(cfg)
        except SdrError as exc:
            errors.append(str(exc))
        scoring = cfg.get("scoring") or {}
        criteria = (scoring.get("fit") or {}).get("criteria") or []
        if not criteria:
            errors.append("scoring.fit.criteria is empty: the ICP has not been turned into scoring rules")
        ids = [c.get("id") for c in criteria]
        if len(ids) != len(set(ids)):
            errors.append("scoring.fit.criteria has duplicate ids")
        if not any(c.get("must_have") for c in criteria):
            warnings.append("no must_have fit criteria: nothing can be disqualified on fit")
        if not (scoring.get("timing") or {}).get("signals"):
            errors.append("scoring.timing.signals is empty: no trigger events or intent signals are scored")
        tiers = scoring.get("tiers") or {}
        hot_min = float((tiers.get("hot") or {}).get("min_score") or 0)
        warm_min = float((tiers.get("warm") or {}).get("min_score") or 0)
        if hot_min <= warm_min:
            errors.append("scoring.tiers.hot.min_score must be higher than warm.min_score")
        maximum = sum(float((scoring.get(k) or {}).get("max") or 0) for k in ("fit", "timing", "reach"))
        if maximum and hot_min > maximum:
            errors.append(f"scoring.tiers.hot.min_score ({num(hot_min)}) is above the maximum "
                          f"possible score ({num(maximum)}): nothing can be Hot")
        known_signals = {str(k).lower() for k in ((scoring.get("timing") or {}).get("signals") or {})}
        needed = hot_signal_types(cfg)
        if needed and not set(needed) & known_signals:
            errors.append(f"scoring.tiers.hot.requires_signal_types {needed} names no signal that "
                          "scoring.timing.signals scores: nothing can be Hot")
        elif set(needed) - known_signals:
            warnings.append(f"scoring.tiers.hot.requires_signal_types lists signals that are not "
                            f"scored: {sorted(set(needed) - known_signals)}")
        raw_count = (tiers.get("hot") or {}).get("or_signal_count")
        if raw_count not in (None, "", 0) and (not needed or hot_signal_count(cfg) < 2):
            warnings.append("scoring.tiers.hot.or_signal_count does nothing here: it needs "
                            "requires_signal_types to be filled, and a whole number of 2 or more")
        hot_roles = [str(r).lower() for r in ((tiers.get("hot") or {}).get("roles") or [])]
        deliverable = [str(r).lower() for r in ((cfg.get("dmu") or {}).get("deliverable_roles") or [])]
        unknown_roles = sorted(set(hot_roles + deliverable) - set(PERSON_ROLES))
        if unknown_roles:
            warnings.append(f"unknown DMU roles {unknown_roles}: use {list(PERSON_ROLES)}")
        if deliverable and set(hot_roles) - set(deliverable):
            warnings.append("scoring.tiers.hot.roles lists roles that dmu.deliverable_roles does not: "
                            "those people will never be delivered")
        team = [r for r in (cfg.get("team") or []) if r.get("active", True) and r.get("name")]
        if not team:
            warnings.append("team is empty: leads will be unassigned")
        elif (cfg.get("routing") or {}).get("fallback_owner") and \
                (cfg["routing"]["fallback_owner"] not in {r["name"] for r in team}):
            warnings.append("routing.fallback_owner is not an active team member")
        if not has_crm(cfg):
            warnings.append("crm.system is empty: delivered leads go to lead-sheet.csv in the "
                            "workspace instead of a CRM")
        tools = cfg.get("tools") or {}
        if not any(tools.get(k) for k in ("company_search", "contact_search", "signals")):
            warnings.append("tools has no company_search, contact_search or signals source: "
                            "a daily run has nowhere to look")
        budget = cfg.get("budget") or {}
        if any(tools.get(k) for k in ("contact_search", "email_finder", "verifier")) and not (
                budget.get("daily_credit_caps") or budget.get("stop_when_remaining_below")):
            warnings.append("budget has no daily_credit_caps or stop_when_remaining_below: "
                            "nothing limits credit spend in an unattended run")
        dated = [("locale.holidays", h) for h in (cfg.get("locale") or {}).get("holidays") or []]
        if str((cfg.get("goals") or {}).get("start_date") or "").strip():
            dated.append(("goals.start_date", cfg["goals"]["start_date"]))
        for where, entry in dated:
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(entry).strip()) or not parse_date(entry):
                errors.append(f"{where}: '{entry}' is not a date the script reads. Write YYYY-MM-DD"
                              + (", one entry per day (a range is one entry for each day)"
                                 if where == "locale.holidays" else ""))
        zone = (cfg.get("locale") or {}).get("timezone")
        if not zone:
            warnings.append("locale.timezone is empty: 'today' will be computed in UTC")
        else:
            try:
                from zoneinfo import ZoneInfo
                ZoneInfo(zone)
            except ImportError:
                warnings.append("this Python has no zoneinfo module (needs 3.9+): 'today' is computed "
                                "in UTC. Pass --date to every command")
            except Exception:
                warnings.append(f"locale.timezone '{zone}' is not a time zone this machine knows (a "
                                "misspelling, or no time zone data installed): 'today' is computed in "
                                "UTC. Fix the name, or pass --date to every command")
        named = sorted({str(t).strip().lower() for job in ("company_search", "contact_search",
                        "email_finder", "verifier", "signals") for t in (tools.get(job) or [])
                        if str(t).strip()})
        covered = {str(k).strip().lower() for key in ("daily_credit_caps", "stop_when_remaining_below")
                   for k in (budget.get(key) or {})} | \
            {str(t).strip().lower() for t in (budget.get("free_tools") or [])}
        uncapped = [t for t in named if t not in covered]
        if uncapped and (budget.get("daily_credit_caps") or budget.get("stop_when_remaining_below")):
            warnings.append(f"tools with no entry in budget.daily_credit_caps: {uncapped}. Give each one "
                            "that bills per call a cap (searches, page readers and scrapers count), "
                            "and list the ones that cost nothing in budget.free_tools")
        steps_now = ((cfg.get("setup") or {}).get("steps") or {})
        if isinstance(steps_now, dict) and steps_now.get("schedule") and \
                not str((cfg.get("schedule") or {}).get("task_reference") or "").strip():
            warnings.append("setup.steps.schedule is true but schedule.task_reference is empty: "
                            "nothing shows that a scheduled task exists")
        if language_key((cfg.get("locale") or {}).get("language")) is None:
            warnings.append(f"locale.language '{cfg['locale']['language']}' is not recognised: the "
                            "report's fixed labels will be English. Use en, ar-EG (Egyptian) or ar "
                            "(standard Arabic); your own notes can be in any language")
        location = str((cfg.get("storage") or {}).get("workspace_location") or "")
        if re.search(r"(^|[\\/])(tmp|temp|scratch|scratchpad|cache)([\\/]|$)", location.lower()) \
                or location.lower().startswith(("/var/folders", "/private/var", "/home/claude",
                                                "/mnt/user-data", "/mnt/data", "/home/sandbox")):
            warnings.append("storage.workspace_location looks like a temporary folder: a scheduled run "
                            "on a clean machine will not find the ledger. Move the workspace "
                            "somewhere that persists before scheduling")
            if ((cfg.get("setup") or {}).get("steps") or {}).get("schedule"):
                errors.append("setup.steps.schedule is true while the workspace is in a temporary "
                              "folder: move it, update storage.workspace_location, then schedule")
        notify = cfg.get("notifications") or {}
        mode = str((cfg.get("crm") or {}).get("write_mode") or "create_and_update_own")
        if mode not in ("create_and_update_own", "create_only"):
            warnings.append(f"crm.write_mode '{mode}' is not supported: use create_and_update_own "
                            "or create_only. Nothing wider is allowed")
        site = norm_domain((cfg.get("company") or {}).get("website"))
        outside = [r for r in (notify.get("recipients") or [])
                   if "@" in str(r) and site and norm_domain(r) != site]
        if outside and str(notify.get("mode") or "draft").lower() == "send":
            warnings.append(f"notifications.recipients outside {site}: {outside}. Lead data would be "
                            "sent there: confirm each one with the user")
        if "mail" in str(notify.get("channel") or "").lower() and not notify.get("recipients"):
            warnings.append("notifications.channel is email but notifications.recipients is empty")
        no_email = [r["name"] for r in team if not r.get("email")]
        if no_email and ("mail" in str(notify.get("channel") or "").lower() or has_crm(cfg)):
            warnings.append(f"team members without an email: {no_email} (needed to match the CRM "
                            "owner or to send their digest)")
    header = csv_header(ws_path(ws, "ledger.csv"))
    if header:
        missing = [f for f in ("date", "lead_id", "tier", "company", "domain", "owner") if f not in header]
        if missing:
            errors.append(f"ledger.csv has no {missing} column(s): it is not a ledger this script "
                          "wrote. Restore it from a backup; do not run until it is fixed")
        elif header != LEDGER_FIELDS:
            warnings.append("ledger.csv was written by an older version: the next commit upgrades "
                            "its columns automatically, nothing to do")
        try:
            recorded = [r for r in load_ledger(ws) if any(r.values())]
        except Exception as exc:
            recorded = []
            errors.append(f"ledger.csv cannot be read ({exc}): restore it from a backup")
        undated = [r.get("date", "") for r in recorded if "date" in header and not (
            re.fullmatch(r"\d{4}-\d{2}-\d{2}", r.get("date", "")) and parse_date(r.get("date")))]
        if undated:
            errors.append(f"ledger.csv: {len(undated)} of {len(recorded)} row(s) have a date that is "
                          f"not YYYY-MM-DD (e.g. '{undated[0]}'), as happens when a spreadsheet "
                          "re-saves the file. Those rows are not counted in this month's deliveries, "
                          "so targets, pace and cooldowns would be wrong. Restore the file from a "
                          "backup, or write the date column back as YYYY-MM-DD; do not run until "
                          "it is fixed")
        if not (cfg.get("storage") or {}).get("workspace_location"):
            warnings.append("storage.workspace_location is empty: a scheduled run will not know where this workspace lives")
    texts = {}
    for name in ("company-profile.md", "icp.md"):
        path = ws_path(ws, name)
        if os.path.exists(path):
            texts[name] = read_text(path)
            body = "\n".join(ln for ln in texts[name].splitlines() if not ln.lstrip().startswith(">"))
            if "TODO" in body:
                flag = {"company-profile.md": "brief", "icp.md": "targeting_approved"}[name]
                done = ((cfg.get("setup") or {}).get("steps") or {}) if cfg else {}
                if isinstance(done, dict) and done.get(flag):
                    warnings.append(f"{name} still contains TODO placeholders although "
                                    f"setup.steps.{flag} is true: the flag is not earned yet")
                else:
                    warnings.append(f"{name} still contains TODO placeholders")
            unanswered = len(re.findall(r"\bOPEN:", body))
            if unanswered:
                warnings.append(f"{name} has {unanswered} item(s) marked OPEN: (asked, not yet answered)")
    if cfg and "icp.md" in texts:
        scoring = cfg.get("scoring") or {}
        ids = [c.get("id") for c in (scoring.get("fit") or {}).get("criteria") or []] + \
            list((scoring.get("timing") or {}).get("signals") or {})
        missing = [i for i in ids if i and str(i) not in texts["icp.md"]]
        if missing:
            warnings.append(f"ids scored in config.json but not explained in icp.md: {missing}")
        rules = cfg.get("anti_icp") or {}
        names = [str(r) for r in (rules.get("hard") or []) + (rules.get("soft") or []) if str(r).strip()]
        unexplained = [r for r in names if r not in texts["icp.md"]]
        if unexplained:
            warnings.append(f"anti_icp rules in config.json that icp.md section 4 does not name: {unexplained}")
        both = sorted(set(map(str.lower, map(str, rules.get("hard") or []))) &
                      set(map(str.lower, map(str, rules.get("soft") or []))))
        if both:
            errors.append(f"anti_icp rules listed as both hard and soft: {both}")
        line = re.search(r"^Title keywords to exclude[^:\n]*:(.*)$", texts["icp.md"], re.M)
        if line and "TODO" not in line.group(1):
            in_icp = {w.strip(" .`\"'").lower() for w in re.split(r"[,،;]", line.group(1)) if w.strip(" .")}
            in_cfg = {str(w).strip().lower() for w in
                      ((cfg.get("dmu") or {}).get("exclude_title_keywords") or [])}
            if in_icp - in_cfg:
                warnings.append(f"title keywords excluded in icp.md but not in config.json "
                                f"dmu.exclude_title_keywords: {sorted(in_icp - in_cfg)} "
                                "(the scripts only enforce config.json)")
            if in_cfg - in_icp:
                warnings.append(f"title keywords in config.json dmu.exclude_title_keywords that "
                                f"icp.md does not list: {sorted(in_cfg - in_icp)}")
    rows = read_exclusions(ws)
    header = [EXCLUSION_ALIASES.get(h, h) for h in csv_header(ws_path(ws, "exclusions.csv"))]
    unreadable = [r for r in rows if not any(r.get(k) for k in ("company", "domain", "email",
                                                               "linkedin_url", "contact_name"))]
    if unreadable:
        errors.append(f"exclusions.csv: {len(unreadable)} of {len(rows)} row(s) have no company, "
                      "domain, email, linkedin_url or contact_name the script can read, so they "
                      "protect nobody. The first row must be the header "
                      "type,company,domain,email,contact_name,linkedin_url,note")
    sheet_header = csv_header(ws_path(ws, "lead-sheet.csv"))
    if sheet_header and "lead_id" not in sheet_header:
        errors.append("lead-sheet.csv has no lead_id column: its header row was changed or lost. "
                      "Restore the header before the next commit")
    if header and not {"contact_name", "linkedin_url"} <= set(header):
        warnings.append("exclusions.csv has no contact_name / linkedin_url columns: add them so a "
                        "do-not-contact person can be recognised by name before their email is known")
    narrow = sorted({norm_domain(part) for r in rows
                     if not (str(r.get("type") or "").strip().lower() == "dnc" and any(
                         r.get(k) for k in ("email", "contact_name", "linkedin_url")))
                     for part in re.split(r"[\s,;|]+", str(r.get("domain") or ""))
                     if norm_domain(part) and base_domain(norm_domain(part)) != norm_domain(part)})
    if narrow:
        warnings.append(f"{len(narrow)} exclusion row(s) list a subdomain (e.g. {narrow[0]}): only "
                        f"that subdomain is protected, not {base_domain(narrow[0])}. If the company "
                        "owns the main domain, add a row for it; leave it when the main domain "
                        "is a shared platform")
    if os.path.exists(ws_path(ws, "exclusions.csv")) and not rows:
        warnings.append("exclusions.csv is empty: existing clients are not protected from being prospected")
    no_domain = [r.get("company") for r in rows if r.get("company") and not r.get("domain")
                 and not r.get("email")]
    if no_domain:
        warnings.append(f"{len(no_domain)} exclusion row(s) have a company name but no domain "
                        f"(e.g. {no_domain[0]}): they match by name only; add the domain, and a "
                        "row for each Arabic or trading name")

    # Setup progress: a workspace can be valid and still never have run a pilot.
    steps = (cfg.get("setup") or {}).get("steps") if cfg else None
    incomplete = [s for s in SETUP_STEPS if not steps.get(s)] if isinstance(steps, dict) else []
    if isinstance(steps, dict) and steps.get("schedule") and \
            not (cfg.get("goals") or {}).get("start_date"):
        warnings.append("setup.steps.schedule is true but goals.start_date is empty: the first "
                        "month is not prorated, so quota and the report will say 'behind' from day one")
    blocking = [s for s in incomplete if s != "schedule"]
    not_ready = readiness(cfg) if cfg else []
    ready = not errors and not blocking and not not_ready
    out = {"ok": not errors, "ready_for_daily_run": ready, "errors": errors, "warnings": warnings}
    if not_ready:
        out["not_ready_because"] = not_ready
    if incomplete:
        out["setup_incomplete"] = incomplete
    open_items = (cfg.get("setup") or {}).get("open_items") or []
    if open_items:
        out["open_items"] = open_items
    if errors:
        out["next"] = "Fix the errors, then run validate again."
    elif blocking == ["pilot"] and not not_ready:
        out["next"] = ("Run the supervised pilot now (references/scheduling.md): one full daily run "
                       "with the user watching. Set setup.steps.pilot to true after they have seen "
                       "the leads. Do not schedule or run unattended before that.")
    elif blocking:
        out["next"] = (f"Resume Setup at step: {blocking[0]}. Close its open items; do not repeat "
                       "what is already written. Do not start a daily run yet.")
    elif not_ready:
        out["next"] = "Not ready: " + not_ready[0]
    elif incomplete:
        out["next"] = "Ready to run by hand. The daily schedule is not set up yet."
    elif open_items:
        out["next"] = "Ready. Raise the open items with the user in the next report."
    emit(out)
    return 0 if not errors else 1


def cmd_quota(args):
    cfg = load_config(args.workspace)
    emit(compute_quota(cfg, load_ledger(args.workspace), today_for(cfg, args.date)))


def run_log(ws, day):
    runs = load_state(ws, "runs.json")
    return runs, runs.setdefault(day.isoformat(), {})


def cmd_shortlist(args):
    """Rank raw candidates before any credits are spent on contact reveals."""
    cfg = load_config(args.workspace)
    ws = args.workspace
    day = today_for(cfg, args.date)
    rules = cfg.get("dedupe") or {}
    require_ready(cfg, "shortlist")
    raw = load_candidates(args.input)
    kept, dropped = dedupe(cfg, ws, raw, day)
    scored = [score_candidate(cfg, c, day, stage="fit") for c in kept]
    good = [c for c in scored if c["tier"] != "disqualified"]

    # Remember rejected companies so they are not researched again tomorrow.
    seen = load_state(ws, "seen.json")
    for cand in scored:
        if cand["tier"] != "disqualified":
            continue
        reason = "; ".join(cand["flags"])
        dropped.append({"lead_id": cand["lead_id"], "company": cand.get("company"),
                        "contact_name": cand.get("contact_name"),
                        "reason": "disqualified: " + reason})
        account = account_key(cand)
        if account and is_company_only(cand):
            soft = any(f.startswith("cannot_reach_warm") for f in cand["flags"])
            days = int(setting(rules, "nurture_recheck_days", 30)) if soft else \
                int(setting(rules, "disqualified_recheck_days", 180))
            seen[account] = {"date": day.isoformat(), "reason": reason, "model": model_stamp(cfg),
                             "facts": facts_stamp(cand),
                             "until": (day + dt.timedelta(days=days)).isoformat()}
    save_json(ws_path(ws, "seen.json"), seen)

    # People already found at a company and still in the backlog need no second people search.
    found = {}
    for lead in load_backlog(ws):
        if account_key(lead) and lead.get("contact_name"):
            found.setdefault(account_key(lead), []).append(lead["contact_name"])
    for cand in good:
        if account_key(cand) in found:
            cand["people_in_backlog"] = found[account_key(cand)]

    good.sort(key=lambda c: -float(c["score"]))
    limit = args.limit if args.limit and args.limit > 0 else len(good)
    summary = {"input": len(raw), "to_enrich": len(good[:limit]),
               "not_needed_today": len(good[limit:]), "dropped": len(dropped)}
    reasons = {}
    for item in dropped:
        code = drop_code(item["reason"])
        reasons[code] = reasons.get(code, 0) + 1
    summary["drop_reasons"] = reasons

    runs, log = run_log(ws, day)
    sourced = set(log.get("sourced_ids") or []) | {c["lead_id"] for c in kept} | \
        {d["lead_id"] for d in dropped}
    stage = log.setdefault("shortlist_dropped", {})
    for item in dropped:
        stage[item["lead_id"]] = drop_code(item["reason"])
    log["sourced_ids"] = sorted(sourced)
    log["shortlisted_ids"] = sorted(set(log.get("shortlisted_ids") or [])
                                    | {c["lead_id"] for c in good[:limit]})
    save_json(ws_path(ws, "runs.json"), runs)

    emit({"date": day.isoformat(), "enrich_these": good[:limit],
          "not_needed_today": [{"lead_id": c["lead_id"], "company": c.get("company"),
                                "score": c["score"]} for c in good[limit:]],
          "dropped": dropped, "summary": summary},
         args.out, {"summary": summary, "dropped": dropped})


def cmd_pipeline(args):
    cfg = load_config(args.workspace)
    ws = args.workspace
    day = today_for(cfg, args.date)
    ledger = load_ledger(ws)
    quota = compute_quota(cfg, ledger, day)
    candidates = load_candidates(args.input)
    backlog_used, held_ids = 0, set()
    backlog_read = sorted({b.get("lead_id") or lead_id(b) for b in load_backlog(ws)})
    since = {lead_id(b): b.get("waiting_since") for b in load_backlog(ws) if b.get("waiting_since")}
    if not args.no_backlog:
        fresh_ids = {lead_id(c) for c in candidates}
        backlog = [b for b in load_backlog(ws) if lead_id(b) not in fresh_ids]
        backlog_used = len(backlog)
        held_ids = {lead_id(b) for b in backlog if not is_waiting(b)}
        candidates = candidates + backlog
    kept, dropped = dedupe(cfg, ws, candidates, day)
    scored = [score_candidate(cfg, c, day) for c in kept]
    for cand in scored:
        if cand["tier"] == "disqualified":
            dropped.append({"lead_id": cand["lead_id"], "company": cand.get("company"),
                            "contact_name": cand.get("contact_name"),
                            "reason": "disqualified: " + "; ".join(cand["flags"])})
    qualified, over = apply_account_cap(cfg, [c for c in scored if c["tier"] in DELIVERED_TIERS])
    dropped += over
    hot = sorted([c for c in qualified if c["tier"] == "hot"], key=lambda c: -float(c["score"]))
    # leads held from an earlier run go first, as the report promised, then by score
    warm = sorted([c for c in qualified if c["tier"] == "warm"],
                  key=lambda c: (c["lead_id"] not in held_ids, -float(c["score"])))
    # Nurture only because nobody has looked for an email yet: keep them for the next run's lookups
    # instead of shelving them for a month. A lookup that found nothing (email_status not_found) is
    # a real answer, and so is waiting longer than the nurture window.
    patience = int(setting(cfg.get("dedupe"), "nurture_recheck_days", 30))
    nurture, waiting = [], []
    for cand in scored:
        cand.pop("waiting_since", None)
        if cand["tier"] != "nurture":
            continue
        began = parse_date(since.get(cand["lead_id"])) or day
        probe = {k: v for k, v in cand.items() if k not in ("score", "tier", "flags", "breakdown")}
        probe.update(email="lookup.pending@" + (candidate_domain(cand) or "unknown.invalid"),
                     email_status="verified")
        if email_state(cand)[1] == "none" and not lookup_failed(cand) \
                and (day - began).days <= patience \
                and score_candidate(cfg, probe, day)["tier"] in DELIVERED_TIERS:
            waiting.append(dict(cand, waiting_since=began.isoformat()))
        else:
            nurture.append(cand)
    # Only as many wait per company as it still has places after today's qualified people.
    limit = int((cfg.get("dedupe") or {}).get("max_contacts_per_account") or 2)
    placed = {}
    for cand in qualified:
        placed[account_key(cand)] = placed.get(account_key(cand), 0) + 1
    kept_waiting, _ = apply_account_cap(cfg, [
        dict(c, tier="warm", _slots=max(0, c.get("_slots", limit) - placed.get(account_key(c), 0)))
        for c in waiting])
    keep_ids = {c["lead_id"] for c in kept_waiting}
    nurture += [c for c in waiting if c["lead_id"] not in keep_ids]
    waiting = [c for c in waiting if c["lead_id"] in keep_ids]
    for cand in scored + waiting + nurture:
        cand.pop("_slots", None)

    hot_target = quota["tiers"]["hot"]["target_today"]
    warm_target = quota["tiers"]["warm"]["target_today"]
    if args.ignore_quota:
        deliver, held = hot + warm, []
    else:
        # A hot lead goes stale quickly, so every hot lead is delivered today.
        # Warm leads beyond today's target are held and offered first tomorrow.
        deliver = hot + warm[:warm_target]
        held = warm[warm_target:]
    deliver = assign(cfg, ledger, deliver, day)
    written = {}
    if args.out and os.path.exists(args.out):
        try:
            earlier = load_json(args.out, "earlier result")
            if isinstance(earlier, dict) and earlier.get("date") == day.isoformat():
                written = {l.get("lead_id"): l for l in earlier.get("deliver") or [] if isinstance(l, dict)}
        except SdrError:
            written = {}
    for lead in deliver:
        status = str(lead.get("crm_status") or "").strip().lower()
        if status in ("failed", "error") and lead.get("crm_id"):
            # an id left by a write that failed confirms nothing: keep it only as a place to look
            lead["crm_id_unconfirmed"] = lead.pop("crm_id")
        if status in ("", "failed", "error"):
            lead["crm_status"] = "pending" if has_crm(cfg) else "no_crm"  # a retry starts clean
        before = written.get(lead["lead_id"])
        if before and before.get("tier") == lead["tier"]:
            for field in ("why_now", "opener", "handoff_note", "crm_id"):
                if before.get(field):
                    lead[field] = before[field]  # what was written into the result file wins
            if before.get("crm_id") and before.get("crm_status"):
                lead["crm_status"] = before["crm_status"]
    reasons = {}
    for item in dropped:
        code = drop_code(item["reason"])
        reasons[code] = reasons.get(code, 0) + 1
    summary = {
        "input": len(candidates), "from_backlog": backlog_used,
        "hot": len(hot), "warm_delivered": len(deliver) - len(hot),
        "warm_held": len(held), "waiting_for_lookup": len(waiting),
        "nurture": len(nurture), "dropped": len(dropped),
        "drop_reasons": reasons,
        "hot_target": hot_target, "warm_target": warm_target,
        "hot_shortfall": max(0, hot_target - len(hot)),
        "warm_shortfall": max(0, warm_target - (len(deliver) - len(hot))),
    }
    brief = {"summary": summary,
             "deliver": [{"lead_id": l["lead_id"], "contact_name": l.get("contact_name"),
                          "company": l.get("company"), "tier": l["tier"], "score": l["score"],
                          "owner": l.get("owner"), "flags": l["flags"]} for l in deliver],
             "dropped": dropped,
             "next": "Write why_now, opener and handoff_note on each lead in the file, then run audit."}
    emit({"date": day.isoformat(), "backlog_merged": not args.no_backlog,
          "backlog_read": backlog_read, "quota": quota,
          "deliver": deliver, "held": held, "waiting": waiting, "nurture": nurture,
          "dropped": dropped, "summary": summary}, args.out, brief)


def cmd_precheck(args):
    """Who is worth paying to reveal, before any credit is spent. Writes nothing."""
    cfg = load_config(args.workspace)
    ws = args.workspace
    day = today_for(cfg, args.date)
    quota = compute_quota(cfg, load_ledger(ws), day)
    warm_min = float(setting(((cfg.get("scoring") or {}).get("tiers") or {}).get("warm"), "min_score", 50))
    people = load_candidates(args.input)
    # Leads held from earlier runs are delivered first by pipeline, so they fill today's places too.
    fresh_ids = {lead_id(c) for c in people}
    backlog = [] if args.no_backlog else [b for b in load_backlog(ws) if lead_id(b) not in fresh_ids]
    held_ids = {lead_id(b) for b in backlog}
    kept, dropped = dedupe(cfg, ws, people + backlog, day)
    dropped = [d for d in dropped if d.get("lead_id") not in held_ids]
    scored = [score_candidate(cfg, c, day) for c in kept]
    for cand in scored:
        if cand["tier"] == "disqualified" and cand["lead_id"] not in held_ids:
            dropped.append({"lead_id": cand["lead_id"], "company": cand.get("company"),
                            "contact_name": cand.get("contact_name"),
                            "reason": "disqualified: " + "; ".join(cand["flags"])})
    alive = [c for c in scored if c["tier"] != "disqualified"]

    def if_found(cand, phone):
        """This person as scored if a lookup returned a verified email (and a mobile)."""
        probe = {k: v for k, v in cand.items() if k not in ("score", "tier", "flags", "breakdown")}
        if email_state(cand)[1] != "verified":
            probe.update(email="precheck.person@" + (candidate_domain(cand) or "unknown.invalid"),
                         email_status="verified")
        if phone:
            probe.update(phone="+10000000000", phone_type="mobile")
        return score_candidate(cfg, probe, day)

    for cand in alive:
        with_email = if_found(cand, False)
        cand["tier_if_email"], cand["score_if_email"] = with_email["tier"], with_email["score"]
        cand["tier_if_phone_too"] = if_found(cand, True)["tier"]
    possible = [dict(c, tier=c["tier_if_phone_too"]) for c in alive
                if c["tier_if_phone_too"] in DELIVERED_TIERS]
    keep, over = apply_account_cap(cfg, possible)
    over = [o for o in over if o.get("lead_id") not in held_ids]
    keep_ids = {c["lead_id"] for c in keep}

    def gain(c):
        if c["tier"] != "hot" and c["tier_if_email"] == "hot":
            return "could become Hot with a verified email"
        if c["tier"] == "nurture" and c["tier_if_email"] in DELIVERED_TIERS:
            return "would become Warm with an email"
        if c["tier"] != "hot" and c["tier_if_phone_too"] == "hot":
            return "could become Hot only with a direct phone as well"
        if c["tier"] == "nurture":
            return "would become Warm only with a direct phone as well"
        return "tier would not change: a lookup only adds a contact route"

    # The order pipeline would deliver in if every lookup worked: every Hot lead, then Warm leads
    # by score up to today's target. Paying in that order puts credits on the people a rep gets today.
    order = {"hot": 0, "warm": 1}
    ranked = sorted([c for c in alive if c["lead_id"] in keep_ids],
                    key=lambda c: (order.get(c["tier_if_email"], 2), -float(c["score_if_email"]),
                                   -float(c["best_possible"])))
    warm_places = None if args.ignore_quota else quota["tiers"]["warm"]["target_today"]
    taken = from_backlog = 0
    reveal = []
    for c in ranked:
        if c["tier_if_email"] == "hot":
            needed = True
        elif c["tier_if_email"] == "warm":
            needed = warm_places is None or taken < warm_places
            taken += 1 if needed else 0
        else:
            needed = False
        c["needed_today"] = needed
        if c["lead_id"] in held_ids:
            from_backlog += 1 if needed else 0
        state = email_state(c)[1]
        if state == "verified" or (state != "none" and c["tier_if_email"] == c["tier"]
                                   and c["tier_if_phone_too"] == c["tier"]):
            continue  # already has an email and nothing more would change: a place, no cost
        reveal.append(c)
    weak = [c for c in alive if c["tier_if_phone_too"] not in DELIVERED_TIERS
            and c["lead_id"] not in held_ids]

    def line(c, lookup=True):
        out = {"lead_id": c["lead_id"], "contact_name": c.get("contact_name"),
               "company": c.get("company"), "dmu_role": c.get("dmu_role"),
               "tier_now": c["tier"], "tier_if_email": c["tier_if_email"],
               "tier_if_phone_too": c["tier_if_phone_too"], "score_now": c["score"]}
        if lookup:
            out.update(score_if_email=c["score_if_email"], needed_today=c["needed_today"],
                       lookup=gain(c))
            if c["lead_id"] in held_ids:
                out["held_from_earlier_run"] = True
        return out

    needed_count = len([c for c in reveal if c["needed_today"]])
    if needed_count:
        advice = ("Pay from the top. Lines with needed_today fill today's places if the lookup works, "
                  "so they come first, cap allowing. The rest are spares, in the order to use them: "
                  "one for each needed lookup that finds nothing on a 'would become Warm' line, and a "
                  "few more (about a third of today's target) to start tomorrow's backlog.")
    elif reveal:
        advice = ("Today's places are already filled by what was delivered today or held from earlier "
                  "runs: pay for nobody, unless the user asked for an extra batch (then run precheck "
                  "and pipeline with --ignore-quota).")
    else:
        advice = "Nobody here is worth a lookup."
    emit({"date": day.isoformat(),
          "today": {"hot_target": quota["tiers"]["hot"]["target_today"],
                    "warm_target": quota["tiers"]["warm"]["target_today"],
                    "quota_ignored": bool(args.ignore_quota),
                    "places_filled_from_backlog": from_backlog,
                    "lookups_needed_today": needed_count},
          "reveal_in_this_order": [line(c) for c in reveal],
          "do_not_reveal": dropped + over + [
              dict(line(c, False), reason=f"cannot_reach_warm: best possible {c['best_possible']} "
                                          f"of {num(warm_min)}") for c in weak],
          "note": "Nothing was written. " + advice + " A 'only with a direct phone' line changes tier "
                  "only when a phone finder is connected. Never pay for anyone in do_not_reveal."})


def cmd_simulate(args):
    """Score made-up archetypes so thresholds and weights can be checked. Writes nothing."""
    cfg = load_config(args.workspace)
    day = today_for(cfg, args.date)
    scoring = cfg.get("scoring") or {}
    criteria = (scoring.get("fit") or {}).get("criteria") or []
    signals = (scoring.get("timing") or {}).get("signals") or {}
    hot = (scoring.get("tiers") or {}).get("hot") or {}
    roles = hot.get("roles") or (cfg.get("dmu") or {}).get("deliverable_roles") or ["economic_buyer"]
    full = {c.get("id"): True for c in criteria}
    musts = {c.get("id"): bool(c.get("must_have")) for c in criteria}
    nice = [c.get("id") for c in criteria if not c.get("must_have")]
    needed = [t for t in hot_signal_types(cfg) if t in {str(k).lower() for k in signals}]
    points = lambda k: float(signals[k].get("points") or 0)  # noqa: E731
    pool = [k for k in signals if str(k).lower() in needed] or list(signals)
    strongest = max(pool, key=points) if pool else None

    def run(label, fit, kinds, route):
        kinds = [kinds] if isinstance(kinds, str) else list(kinds or [])
        cand = {"company": "Simulated Co", "domain": "simulated.invalid", "contact_name": "Sim Person",
                "dmu_role": roles[0], "fit": fit,
                "signals": [{"type": k, "date": day.isoformat(), "source_url": "tool:simulate"}
                            for k in kinds]}
        if "email" in route:
            cand.update(email="sim.person@simulated.invalid", email_status="verified")
        if "LinkedIn" in route:
            cand["linkedin_url"] = "linkedin.com/in/sim-person"
        if "phone" in route:
            cand.update(phone="+10000000000", phone_type="mobile")
        out = score_candidate(cfg, cand, day)
        return {"case": label, "signal": " + ".join(kinds) or "none", "contact": route,
                "score": out["score"], "tier": out["tier"],
                "why_not_hot": [f.split(":", 1)[1] for f in out["flags"]
                                if f.startswith("not_hot_because:")]}

    email, link = "verified email + LinkedIn", "LinkedIn only"
    only_email, every = "verified email only", "verified email + direct phone + LinkedIn"
    ideal = run("ideal lead", full, strongest, email)
    alone = {k: run(f"full fit, only signal is {k}", full, k, only_email) for k in signals}
    best = {k: run(f"full fit, only signal is {k}, every contact route", full, k, every)
            for k in signals}
    no_signal = [run("full fit, no signal", full, None, email), run("full fit, no signal", full, None, link)]
    minus = [run(f"full fit except {n}, no signal", dict(full, **{n: False}), None, link) for n in nice]
    bare = [run("must-haves only", musts, None, link), run("must-haves only", musts, strongest, email)]

    findings, expect = [], []
    if ideal["tier"] != "hot":
        findings.append("The ideal lead is not Hot: " + ", ".join(ideal["why_not_hot"]))
    evergreen = [k for k in signals if not signals[k].get("window_days")]
    barred = [k for k in signals if needed and str(k).lower() not in needed]
    timed = [k for k in signals if k not in evergreen and k not in barred]
    enough = [k for k in timed if alone[k]["tier"] == "hot"]
    with_phone = [k for k in timed if alone[k]["tier"] != "hot" and best[k]["tier"] == "hot"]
    never = [k for k in timed if best[k]["tier"] != "hot"]
    if enough:
        expect.append(f"Each of these signals alone makes a full-fit lead with a verified email Hot: {enough}.")
    if with_phone:
        findings.append(f"These signals alone make a full-fit lead Hot only when a direct phone is found "
                        f"as well; with a verified email alone the lead is Warm: {with_phone}. Decide which "
                        "is meant: raise their points if one of them should be enough, or, if Hot should "
                        "need a stronger signal, list the signals Hot needs in "
                        "scoring.tiers.hot.requires_signal_types. Otherwise the user accepts it as it is.")
    if never:
        findings.append(f"These signals alone cannot make a full-fit lead Hot, whatever contact route is "
                        f"found: {never}. Raise their points, or have the user accept that they need a "
                        "second signal.")
    together = hot_signal_count(cfg)
    if barred:
        rule = f"Hot needs one of {needed}" + (f", or {together} different fresh signals together"
                                               if together else "")
        expect.append(f"{rule} (scoring.tiers.hot.requires_signal_types). Alone, each of these adds "
                      f"points and can make a lead Warm, never Hot: {barred}.")
    if evergreen:
        expect.append(f"An evergreen signal never makes a lead Hot by itself: {evergreen}.")
    short = [k for k in signals if k not in evergreen and alone[k]["tier"] != "hot"]
    pair = next(((a, b) for i, a in enumerate(short) for b in short[i + 1:]
                 if run("pair", full, [a, b], only_email)["tier"] == "hot"), None)
    if pair:
        expect.append(f"Two signals that are not enough alone add up to Hot together, for example "
                      f"{pair[0]} with {pair[1]}, with a verified email.")
    if no_signal[1]["tier"] != "warm":
        findings.append("A full-fit company reached only through LinkedIn is not Warm: lower the Warm "
                        "threshold or raise reach.points.linkedin.")
    lost = [n for n, c in zip(nice, minus) if c["tier"] != "warm"]
    if lost:
        expect.append(f"A company missing one of {lost}, with no signal and only a LinkedIn profile, is "
                      "Nurture until an email is found or a signal appears.")
    if bare[1]["tier"] == "hot":
        expect.append(f"A company that meets only the must-haves is Hot when it shows '{strongest}' and "
                      "has a verified email.")
    else:
        expect.append("A company that meets only the must-haves is never Hot on one signal: it needs "
                      "nice-to-have criteria as well.")
    soft_rules = [str(r) for r in ((cfg.get("anti_icp") or {}).get("soft") or []) if str(r).strip()]
    if soft_rules:
        expect.append(f"A company under a soft exclusion {soft_rules} is delivered as Warm at most, "
                      "never Hot, with the rule shown to the rep.")
    cases = [ideal] + [alone[k] for k in signals if k != strongest] + [best[k] for k in signals] + \
        no_signal + minus + bare
    emit({"cases": cases, "findings": findings, "expect": expect,
          "note": "Nothing was written. `findings` contradict what most people mean by Hot and Warm: "
                  "fix each one, or show it to the user and record that they accept it, before asking "
                  "for approval. `expect` is how the model behaves: read those lines to the user as "
                  "part of the approval, no change needed."})


def audit_lead(cfg, lead, day):
    """Problems a rep would notice. Errors must be fixed before delivery."""
    errors, warnings = [], []
    email = norm_email(lead.get("email"))
    raw_email = str(lead.get("email") or "").strip()
    domain = norm_domain(lead.get("domain") or lead.get("website"))
    mail_domain = email.split("@")[-1] if email else ""
    sources = lead.get("sources") or []
    tier = str(lead.get("tier") or "").strip().lower()

    if not str(lead.get("contact_name") or "").strip():
        errors.append("no contact name: a rep cannot act on a company alone")
    elif norm_company(lead.get("contact_name")) in PLACEHOLDER_NAMES:
        errors.append("contact name looks like a placeholder")
    if raw_email and not email:
        errors.append(f"email is not a valid address: {raw_email}")
    if mail_domain in PLACEHOLDER_DOMAINS or domain in PLACEHOLDER_DOMAINS:
        errors.append("placeholder domain: this record looks invented")
    if not (email or str(lead.get("phone") or "").strip() or norm_linkedin(lead.get("linkedin_url"))):
        errors.append("no contact route (email, phone or LinkedIn URL)")
    if not sources:
        errors.append("no sources listed: every field must be traceable to a tool or page")
    if len(" ".join(str(lead.get("why_now") or "").split())) < 25:
        errors.append("why_now is missing or too thin to be useful to a rep")

    fresh = score_candidate(cfg, lead, day)
    order = {"disqualified": 0, "nurture": 1, "warm": 2, "hot": 3}
    if order.get(tier, 0) > order.get(fresh["tier"], 0):
        errors.append(f"tier is '{tier}' but the record scores as '{fresh['tier']}' "
                      f"({'; '.join(fresh['flags']) or 'score ' + str(fresh['score'])}): "
                      "re-run pipeline rather than editing tiers by hand")
    hot_rule = ((cfg.get("scoring") or {}).get("tiers") or {}).get("hot") or {}
    if tier == "hot" and hot_rule.get("requires_fresh_signal", True):
        dated = [s for s in (lead.get("signals") or []) if isinstance(s, dict)
                 and is_source(s.get("source_url")) and parse_date(s.get("date"))]
        if not dated:
            errors.append("hot lead without a dated, sourced signal")

    if email and domain and mail_domain not in FREE_MAIL and mail_domain != domain \
            and not mail_domain.endswith("." + domain) and not domain.endswith("." + mail_domain):
        warnings.append(f"email domain ({mail_domain}) differs from company domain ({domain}): "
                        "confirm the person works there")
    if mail_domain in FREE_MAIL:
        warnings.append("personal mailbox used as a business contact")
    if email and is_generic_mailbox(email):
        warnings.append("generic mailbox: find the person's own address if possible")
    if not str(lead.get("title") or "").strip():
        warnings.append("no job title")
    if not str(lead.get("dmu_role") or "").strip():
        warnings.append("no dmu_role: the rep will not know this person's part in the deal")
    if not str(lead.get("owner") or "").strip():
        warnings.append("no owner assigned")
    if not str(lead.get("opener") or "").strip():
        warnings.append("no suggested opener")
    if not str(lead.get("handoff_note") or "").strip():
        warnings.append("no handoff_note: the rep gets no context beyond why_now")
    if countable_phone(lead) and not direct_phone(lead):
        warnings.append("phone has no phone_type (mobile, direct or switchboard): it is not "
                        "counted as a direct line; set phone_type if the source said which it is")
    markets = [norm_country(c) for c in ((cfg.get("markets") or {}).get("countries") or [])]
    if markets and (lead.get("fit") or {}).get("geography") is True and \
            norm_country(lead.get("country")) not in markets and \
            norm_country(lead.get("routing_country")) not in markets:
        warnings.append(f"fit.geography is true but country '{lead.get('country')}' is not in "
                        "markets.countries: say in the note where they operate in our markets")
    if lead.get("contact_unconfirmed"):
        warnings.append("contact_unconfirmed: say in why_now and the note that this contact "
                        "could not be confirmed as the person the signal is about")
    if "account_has_do_not_contact_person" in (lead.get("flags") or []):
        warnings.append("someone else at this company is on the do-not-contact list: "
                        "say so in the handoff note")
    for sig in lead.get("signals") or []:
        url = str((sig or {}).get("source_url") or "").strip() if isinstance(sig, dict) else ""
        if url and not re.match(r"^(https?://|tool:)", url):
            warnings.append(f"signal source is neither a link nor tool:<name>: {url[:60]}")
    return errors, warnings


def cmd_audit(args):
    """Last check before anything is written to the CRM."""
    cfg = load_config(args.workspace)
    day = today_for(cfg, args.date)
    data = load_json(args.input, "input")
    leads = data.get("deliver") if isinstance(data, dict) else data
    if not isinstance(leads, list):
        raise SdrError("audit expects the JSON written by `pipeline`")
    index = build_exclusion_index(args.workspace)
    problems, notes, seen = [], [], set()
    for lead in leads:
        lid = lead.get("lead_id") or lead_id(lead)
        label = f"{lead.get('contact_name') or '?'} at {lead.get('company') or lead.get('domain') or '?'}"
        errors, warnings = audit_lead(cfg, lead, day)
        excluded = exclusion_reason(index, lead)
        if excluded:
            errors.append(f"now on the exclusion list ({reason_code(excluded)}): remove from this delivery")
        routes = {k for k in (norm_email(lead.get("email")), norm_linkedin(lead.get("linkedin_url"))) if k}
        if lid in seen or routes & seen:
            errors.append("appears twice in this delivery (same person, email or LinkedIn profile)")
        seen |= {lid} | routes
        problems += [{"lead_id": lid, "lead": label, "problem": e} for e in errors]
        notes += [{"lead_id": lid, "lead": label, "note": w} for w in warnings]
    emit({"ok": not problems, "checked": len(leads), "errors": problems, "warnings": notes,
          "next": ("Fix or remove the leads with errors, then run audit again."
                   if problems else "Safe to deliver.")})
    return 0 if not problems else 1


def ledger_row(lead, day, tier=None):
    sources = lead.get("sources") or []
    if isinstance(sources, list):
        sources = ";".join(str(s) for s in sources)
    row = {field: lead.get(field, "") for field in LEDGER_FIELDS}
    row.update({"date": day.isoformat(), "lead_id": lead.get("lead_id") or lead_id(lead),
                "tier": tier or lead.get("tier", ""), "sources": sources,
                "score": num(lead.get("score", "")),
                "domain": candidate_domain(lead),
                "why_now": " ".join(str(lead.get("why_now") or "").split()),
                "opener": " ".join(str(lead.get("opener") or "").split())})
    return row


def cmd_commit(args):
    require_ready(load_config(args.workspace), "commit")
    return _commit(args)


def _commit(args):
    """Record what was actually delivered. Safe to run twice."""
    cfg = load_config(args.workspace)
    ws = args.workspace
    data = load_json(args.input, "input")
    if not isinstance(data, dict):
        raise SdrError("commit expects the JSON object written by `pipeline`")
    # rows carry the day the leads were scored for, also when commit runs after midnight
    day = today_for(cfg, args.date or (data.get("date") if parse_date(data.get("date")) else None))
    crm = has_crm(cfg)
    recheck = int(setting(cfg.get("dedupe"), "nurture_recheck_days", 30))
    def answered(record):
        """A lookup was made for this person: an address, a number, or "found nothing"."""
        return bool(norm_email(record.get("email")) or lookup_failed(record)
                    or str(record.get("phone") or "").strip())

    known, shelved = set(), {}  # delivered before; recorded as nurture inside the recheck window
    delivered_today = set()
    for row in load_ledger(ws):
        if row.get("tier") in DELIVERED_TIERS:
            known.add(row.get("lead_id"))
            if row.get("date") == day.isoformat():
                delivered_today.add(row.get("lead_id"))
        else:
            row_day = parse_date(row.get("date"))
            if row_day and (day - row_day).days <= recheck:
                shelved[row.get("lead_id")] = answered(row) or shelved.get(row.get("lead_id"), False)
    def sheet_row(lead):
        return dict(ledger_row(lead, day), task_due=lead.get("task_due", ""),
                    handoff_note=str(lead.get("handoff_note") or "").strip(),
                    status="new", rep_notes="", outcome="")

    rows, sheet, retry, skipped, amended, unconfirmed = [], [], [], 0, {}, 0
    def sheet_keys(record):
        """What says a sheet row is this person, also after a spreadsheet rewrote its lead_id."""
        return {k for k in (record.get("lead_id"), norm_email(record.get("email")),
                            norm_linkedin(record.get("linkedin_url")),
                            person_key(record.get("contact_name"), norm_company(record.get("company"))))
                if k}

    on_sheet = set()
    for row in [] if crm else read_csv(ws_path(ws, "lead-sheet.csv")):
        on_sheet |= sheet_keys(row)
    for lead in data.get("deliver") or []:
        lid = lead.get("lead_id") or lead_id(lead)
        lead["tier"] = str(lead.get("tier") or "").strip().lower()
        status = str(lead.get("crm_status") or "").strip().lower()
        if not crm and lid in delivered_today and not ({lid} | sheet_keys(lead)) & on_sheet:
            # an earlier commit wrote the ledger and stopped before the lead sheet
            sheet.append(sheet_row(lead))
            on_sheet |= {lid} | sheet_keys(lead)
        if lid in known:
            skipped += 1
            # delivered earlier today: later wording replaces the earlier wording
            amended[lid] = dict(ledger_row(lead, day),
                                handoff_note=str(lead.get("handoff_note") or "").strip())
        elif status in ("failed", "error") or (crm and status != "synced" and not lead.get("crm_id")):
            # the CRM write failed or was never confirmed: not delivered, tried again next run
            unconfirmed += 0 if status in ("failed", "error") else 1
            retry.append(lead)
        else:
            if not crm:
                lead["crm_status"] = "no_crm"
            rows.append(ledger_row(lead, day))
            sheet.append(sheet_row(lead))
            known.add(lid)
    nurture_rows = []
    for lead in data.get("nurture") or []:
        lid = lead.get("lead_id") or lead_id(lead)
        # one nurture row per person inside the window, plus one more when a lookup has been
        # made since: "never looked up" and "looked up, nothing found" are different facts
        if lid not in known and (lid not in shelved or (answered(lead) and not shelved[lid])):
            nurture_rows.append(ledger_row(lead, day, tier="nurture"))
            shelved[lid] = answered(lead)
    append_csv(ws_path(ws, "ledger.csv"), LEDGER_FIELDS, rows + nurture_rows)
    if not crm and sheet:
        append_csv(ws_path(ws, "lead-sheet.csv"), SHEET_FIELDS, sheet, bom=True)
    text = ("why_now", "opener")
    reworded = update_csv(ws_path(ws, "ledger.csv"), "lead_id", text, amended)
    if not crm:
        reworded += update_csv(ws_path(ws, "lead-sheet.csv"), "lead_id",
                               text + ("handoff_note",), amended, bom=True)

    # The backlog is replaced only by a result that read it: a file with no held list, or an
    # older day's file committed again, adds to the backlog and takes nothing away.
    stale = any(str(d) > day.isoformat() for d in load_state(ws, "runs.json"))
    merged = data.get("backlog_merged", "held" in data or "waiting" in data)
    carried = load_backlog(ws)
    if merged and not stale:
        # leads queued after this result was made (a later run today) are not in it: keep them
        read = data.get("backlog_read")
        carried = [b for b in carried if (b.get("lead_id") or lead_id(b)) not in read] \
            if isinstance(read, list) else []
    queue = retry if stale else (data.get("held") or []) + retry + (data.get("waiting") or [])
    backlog, queued = [], set()
    for lead in queue + carried:
        lid = lead.get("lead_id") or lead_id(lead)
        if lid not in known and lid not in queued:
            backlog.append(lead)
            queued.add(lid)
    save_json(ws_path(ws, "backlog.json"), backlog)

    # Keep what the report needs; the working files are disposable.
    runs, log = run_log(ws, day)
    quota = data.get("quota") or {}
    if "targets" not in log and quota.get("tiers"):
        log["targets"] = {t: quota["tiers"][t]["target_today"] for t in DELIVERED_TIERS
                          if t in quota["tiers"]}
    summary = data.get("summary") or {}
    ids = {l.get("lead_id") for key in ("deliver", "held", "waiting", "nurture", "dropped")
           for l in (data.get(key) or []) if isinstance(l, dict) and l.get("lead_id")}
    if ids:
        log["scored_ids"] = sorted(set(log.get("scored_ids") or []) | ids)
    log["scored"] = max(int(log.get("scored") or 0), int(summary.get("input") or 0),
                        len(log.get("scored_ids") or []))
    log["nurture"] = max(int(log.get("nurture") or 0), len(data.get("nurture") or []))
    log["held"] = len([b for b in backlog if not is_waiting(b)])
    log["waiting"] = len([b for b in backlog if is_waiting(b)])
    log["crm_failures"] = len(retry)
    stage = log.setdefault("pipeline_dropped", {})
    for item in data.get("dropped") or []:
        stage[item.get("lead_id") or ""] = drop_code(item.get("reason"))
    # credits_used is the day's running total per tool, so repeating commit changes nothing
    for key in ("credits_used", "balances"):
        if isinstance(data.get(key), dict):
            merged = dict(log.get(key) or {})
            for tool, value in data[key].items():
                merged[tool] = (num(max(as_number(merged.get(tool, 0)), as_number(value)))
                                if key == "credits_used" else value)
            log[key] = merged
    extras = log.setdefault("leads", {})
    queued_again = {l.get("lead_id") or lead_id(l) for l in retry}
    for lead in data.get("deliver") or []:
        lid = lead.get("lead_id") or lead_id(lead)
        if lid not in queued_again:
            extras[lid] = {"task_due": lead.get("task_due", ""),
                           "handoff_note": str(lead.get("handoff_note") or "").strip(),
                           "flags": list(lead.get("flags") or [])}
    save_json(ws_path(ws, "runs.json"), runs)

    emit({"date": day.isoformat(), "committed": len(rows),
          "nurture_recorded": len(nurture_rows), "already_in_ledger": skipped,
          "wording_updated": bool(reworded),
          "held_for_next_run": log["held"], "waiting_for_lookup": log["waiting"],
          "crm_failures_to_retry": len(retry), "crm_writes_not_confirmed": unconfirmed,
          "lead_sheet": None if crm else "lead-sheet.csv",
          **({"warning": f"{unconfirmed} lead(s) had no crm_status 'synced' and no crm_id, so they "
                         "were not recorded as delivered. Write them to the CRM, set crm_id and "
                         "crm_status, and run commit again; otherwise they are retried next run."}
             if unconfirmed else {})})


def cmd_report(args):
    cfg = load_config(args.workspace)
    ws = args.workspace
    day = today_for(cfg, args.date)
    t = LABELS[language_key((cfg.get("locale") or {}).get("language")) or "en"]
    ledger = load_ledger(ws)
    quota = compute_quota(cfg, ledger, day)
    log = load_state(ws, "runs.json").get(day.isoformat(), {})
    today = [r for r in ledger if r.get("date") == day.isoformat()
             and r.get("tier") in DELIVERED_TIERS]
    company = (cfg.get("company") or {}).get("name") or ""
    lines = [f"# {t['title']}: {day.isoformat()}", ""]
    if company:
        lines += [f"{t['company']}: {company}", ""]

    lines += [f"## {t['progress']}", "",
              f"| {t['tier']} | {t['target']} | {t['today']} | {t['goal']} | {t['month']} "
              f"| {t['left']} | {t['pace']} |", "|---|---|---|---|---|---|---|"]
    targets = log.get("targets") or {}
    for tier in DELIVERED_TIERS:
        info = quota["tiers"][tier]
        target = targets.get(tier, info["target_today"] + info["delivered_today"])
        pace = t[info["pace"]]
        if info["pace"] != "on_track":
            pace += f" ({t['expected']}: {num(round(info['expected_by_now']))})"
        lines.append(f"| {t[tier]} | {target} | {info['delivered_today']} | {info['monthly_goal']} | "
                     f"{info['delivered_this_month']} | {info['remaining']} | {pace} |")
    lines += ["", f"{t['days_left']}: {quota['work_days_left_including_today']}", ""]
    if not quota["is_work_day"] and not today:
        lines += [t["not_work_day"], ""]

    drops = {}
    by_lead = dict(log.get("shortlist_dropped") or {}, **(log.get("pipeline_dropped") or {}))
    for code in by_lead.values():
        drops[code] = drops.get(code, 0) + 1
    if log:
        lines += [f"## {t['funnel']}", ""]
        if log.get("sourced_ids"):
            lines.append(f"- {t['sourced']}: {len(log['sourced_ids'])}")
            lines.append(f"- {t['shortlisted']}: {len(log.get('shortlisted_ids') or [])}")
        if log.get("scored"):
            lines.append(f"- {t['scored']}: {log['scored']}")
        lines.append(f"- {t['today']}: {len(today)}")
        # counted from the ledger: someone recorded as nurture this morning and delivered in a
        # later run today is a delivery, not a nurture
        delivered_ids = {r.get("lead_id") for r in today}
        shelved = {r.get("lead_id") for r in ledger if r.get("date") == day.isoformat()
                   and r.get("tier") == "nurture"} - delivered_ids
        if shelved:
            lines.append(f"- {t['nurture']}: {len(shelved)}")
        if log.get("held"):
            lines.append(f"- {t['held']}: {log['held']}")
        if log.get("waiting"):
            lines.append(f"- {t['waiting']}: {log['waiting']}")
        if drops:
            ranked = sorted(drops.items(), key=lambda kv: (-kv[1], kv[0]))
            lines.append(f"- {t['dropped']}: " + ", ".join(f"{k} {v}" for k, v in ranked))
        if log.get("credits_used") or log.get("balances"):
            tools = sorted(set(log.get("credits_used") or {}) | set(log.get("balances") or {}))
            parts = []
            for tool in tools:
                used = (log.get("credits_used") or {}).get(tool)
                left = (log.get("balances") or {}).get(tool)
                bits = ([f"{used} {t['used']}"] if used is not None else []) + \
                       ([f"{left} {t['balance']}"] if left is not None else [])
                parts.append(f"{tool} ({', '.join(bits)})")
            lines.append(f"- {t['credits']}: " + "; ".join(parts))
        lines.append("")

    lines += [f"## {t['distribution']}", ""]
    if today:
        owners = {}
        for row in today:
            entry = owners.setdefault(row.get("owner") or t["unassigned"], {"hot": 0, "warm": 0})
            entry[row["tier"]] += 1
        lines += [f"| {t['owner']} | {t['hot']} | {t['warm']} |", "|---|---|---|"]
        for owner in sorted(owners):
            lines.append(f"| {owner} | {owners[owner]['hot']} | {owners[owner]['warm']} |")
    else:
        lines.append(t["none"])
    lines.append("")

    # The agent's own sections (headline, blockers, attention, suggestions)
    # live in a notes file so regenerating the report never loses them.
    notes_path = ws_path(ws, "reports", f"{day.isoformat()}.notes.md")
    if os.path.exists(notes_path):
        lines += [read_text(notes_path).strip(), ""]

    # One section per owner: this is the digest each rep reads.
    extras = log.get("leads") or {}
    if today:
        lines += [f"## {t['details']}", ""]
    by_owner = {}
    for row in today:
        by_owner.setdefault(row.get("owner") or t["unassigned"], []).append(row)
    for owner in sorted(by_owner):
        rows = sorted(by_owner[owner], key=lambda r: (r["tier"] != "hot", -float(r.get("score") or 0)))
        hot_n = len([r for r in rows if r["tier"] == "hot"])
        lines += [f"### {owner}: {hot_n} {t['hot']}, {len(rows) - hot_n} {t['warm']}", ""]
        for row in rows:
            more = extras.get(row.get("lead_id")) or {}
            who = row.get("contact_name") or t["pending"]
            title = f", {row['title']}" if row.get("title") else ""
            lines.append(f"**[{t[row['tier']]}] {who}{title} @ {row.get('company') or row.get('domain')}**")
            crm = row.get("crm_id") or row.get("crm_status") or t["not_synced"]
            due = f" | {t['task']}: {more['task_due']}" if more.get("task_due") else ""
            lines.append(f"- {t['score']}: {num(row.get('score'))} | CRM: {crm}{due}")
            email = row.get("email") or ""
            if email and row.get("email_status"):
                email += f" ({row['email_status']})"
            contact = [c for c in (email, row.get("phone"), row.get("linkedin_url")) if c]
            if contact:
                lines.append(f"- {t['contact']}: {' | '.join(contact)}")
            if row.get("top_signal"):
                when = f" {row['signal_date']}" if row.get("signal_date") else ""
                source = f" ([{t['source']}]({row['source_url']}))" if str(
                    row.get("source_url") or "").startswith("http") else (
                    f" ({row['source_url']})" if row.get("source_url") else "")
                lines.append(f"- {t['signal']}: {row['top_signal']}{when}{source}")
            note = more.get("handoff_note") or ""
            if row.get("why_now") and row["why_now"] not in note:
                lines.append(f"- {t['why']}: {row['why_now']}")
            if row.get("opener") and row["opener"] not in note:
                lines.append(f"- {t['opener']}: {row['opener']}")
            note_lines = [ln.strip() for ln in note.splitlines() if ln.strip()]
            if len(note_lines) == 1:
                lines.append(f"- {t['note']}: {note_lines[0]}")
            elif note_lines:
                lines.append(f"- {t['note']}:")
                lines += [f"  > {ln}  " for ln in note_lines]
            if more.get("flags"):
                lines.append(f"- {t['flags']}: " + ", ".join(more["flags"]))
            lines.append("")

    backlog = load_backlog(ws)
    held = [b for b in backlog if not is_waiting(b)]
    if held:
        lines += [f"## {t['held']}", "", f"{len(held)} {t['queued']}", ""]
    if len(backlog) > len(held):
        lines += [f"## {t['waiting']}", "", f"{len(backlog) - len(held)} {t['waiting_text']}", ""]
    text = "\n".join(lines).rstrip() + "\n"
    os.makedirs(ws_path(ws, "reports"), exist_ok=True)
    path = ws_path(ws, "reports", f"{day.isoformat()}.md")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)
    print(text)
    print(f"<!-- saved to {path} -->")


def cmd_stats(args):
    """What became of delivered leads: the evidence for tuning."""
    cfg = load_config(args.workspace)
    ws = args.workspace
    day = today_for(cfg, args.date)
    since = day - dt.timedelta(days=args.days)
    rows = [r for r in load_ledger(ws) if r.get("tier") in DELIVERED_TIERS
            and (parse_date(r.get("date")) or day) >= since]
    outcomes, unread = {}, {}
    # outcomes.csv is filled from the CRM; lead-sheet.csv by reps when there is no CRM
    for name in ("lead-sheet.csv", "outcomes.csv"):
        for row in read_csv(ws_path(ws, name)):
            outcome = norm_outcome(row.get("outcome"))
            reason = row.get("reason") or row.get("rep_notes") or ""
            if outcome and outcome not in OUTCOME_RANK and outcome != "disqualified":
                unread[row.get("outcome")] = unread.get(row.get("outcome"), 0) + 1
            for key in (row.get("lead_id"), norm_email(row.get("email"))):
                if key and outcome:
                    outcomes[key] = (outcome, reason)

    def bucket():
        return {"delivered": 0, "with_outcome": 0, "contacted": 0, "replied": 0,
                "meetings": 0, "won": 0, "disqualified": 0}

    groups = {"tier": {}, "signal": {}, "owner": {}, "source": {}, "dmu_role": {}}
    total, reasons = bucket(), {}

    def add(entry, outcome):
        entry["delivered"] += 1
        if outcome is None:
            return
        entry["with_outcome"] += 1
        if outcome == "disqualified":
            entry["disqualified"] += 1
            return
        rank = OUTCOME_RANK.get(outcome, 0)
        entry["contacted"] += rank >= 1
        entry["replied"] += rank >= 2
        entry["meetings"] += rank >= 3
        entry["won"] += rank >= 5

    for row in rows:
        found = outcomes.get(row.get("lead_id")) or outcomes.get(norm_email(row.get("email")))
        outcome = found[0] if found else None
        if outcome == "disqualified" and found[1]:
            reasons[found[1]] = reasons.get(found[1], 0) + 1
        add(total, outcome)
        keys = {"tier": [row.get("tier")], "signal": [row.get("top_signal") or "(no signal)"],
                "owner": [row.get("owner") or "(unassigned)"],
                "dmu_role": [row.get("dmu_role") or "(unknown)"],
                "source": [s for s in (row.get("sources") or "").split(";") if s] or ["(unknown)"]}
        for name, values in keys.items():
            for value in values:
                add(groups[name].setdefault(value, bucket()), outcome)

    def rates(entry):
        base = entry["with_outcome"]
        entry["meeting_rate"] = round(entry["meetings"] / base, 2) if base else None
        entry["disqualified_rate"] = round(entry["disqualified"] / base, 2) if base else None
        return entry

    out = {"period": {"from": since.isoformat(), "to": day.isoformat()},
           "total": rates(total),
           "by": {name: {k: rates(v) for k, v in sorted(g.items())} for name, g in groups.items()},
           "disqualified_reasons": dict(sorted(reasons.items(), key=lambda kv: -kv[1]))}
    if unread:
        out["outcomes_not_understood"] = unread
        out["warning"] = ("Some outcome values are not one of: not_contacted, contacted, replied, "
                          "meeting, qualified, won, disqualified. They count as recorded but not "
                          "toward any stage; rewrite them in the file.")
    if not outcomes:
        out["note"] = ("No outcomes recorded: fill outcomes.csv from the CRM (columns lead_id or "
                       "email, outcome, reason), or the outcome column of lead-sheet.csv, to see "
                       "conversion by tier, signal and source.")
    elif total["with_outcome"] < 20:
        out["note"] = "Fewer than 20 outcomes: treat these rates as early signs, not conclusions."
    emit(out)


def build_parser():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)

    def add(name, func, help_text):
        cmd = sub.add_parser(name, help=help_text)
        cmd.add_argument("--workspace", "-w", required=True, help="workspace folder")
        cmd.set_defaults(func=func)
        return cmd

    add("init", cmd_init, "create a workspace from the templates")
    add("validate", cmd_validate, "check that the workspace is ready for a daily run")
    for name, func, text in (("quota", cmd_quota, "how many hot and warm leads are due today"),
                             ("report", cmd_report, "write and print the daily report")):
        add(name, func, text).add_argument("--date", help="YYYY-MM-DD, default today in locale.timezone")
    cmd = add("shortlist", cmd_shortlist, "dedupe and rank raw candidates before enrichment")
    cmd.add_argument("--in", dest="input", required=True)
    cmd.add_argument("--limit", type=int, default=0)
    cmd.add_argument("--out")
    cmd.add_argument("--date")
    cmd = add("pipeline", cmd_pipeline, "dedupe, score, tier and assign enriched candidates")
    cmd.add_argument("--in", dest="input", required=True)
    cmd.add_argument("--out")
    cmd.add_argument("--date")
    cmd.add_argument("--no-backlog", action="store_true", help="do not merge held leads from earlier runs")
    cmd.add_argument("--ignore-quota", action="store_true", help="deliver every warm lead, not just today's target")
    cmd = add("precheck", cmd_precheck, "who is worth paying to reveal; writes nothing")
    cmd.add_argument("--in", dest="input", required=True)
    cmd.add_argument("--date")
    cmd.add_argument("--no-backlog", action="store_true", help="do not count held leads from earlier runs")
    cmd.add_argument("--ignore-quota", action="store_true", help="an extra batch: everyone who can be delivered is needed")
    cmd = add("simulate", cmd_simulate, "score archetype leads to check thresholds; writes nothing")
    cmd.add_argument("--date")
    cmd = add("audit", cmd_audit, "check leads for missing evidence before delivery")
    cmd.add_argument("--in", dest="input", required=True)
    cmd.add_argument("--date")
    cmd = add("commit", cmd_commit, "write delivered leads to the ledger")
    cmd.add_argument("--in", dest="input", required=True)
    cmd.add_argument("--date")
    cmd = add("stats", cmd_stats, "outcomes of delivered leads by tier, signal, source and owner")
    cmd.add_argument("--days", type=int, default=30)
    cmd.add_argument("--date")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        try:  # Arabic names must print on a console whose code page is not UTF-8
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError, OSError):
            pass
    try:
        return args.func(args) or 0
    except SdrError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:  # a bug or a damaged workspace file: say so in one line
        print(f"error: unexpected {type(exc).__name__} in '{args.command}': {exc}. "
              "This is a script fault or a damaged workspace file, not a reason to improvise: "
              "run validate, and if it reports nothing, stop and report this line.",
              file=sys.stderr)
        return 3


if __name__ == "__main__":
    sys.exit(main())
