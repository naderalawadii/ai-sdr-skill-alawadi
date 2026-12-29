#!/usr/bin/env python3
"""AI SDR workspace tools: the deterministic half of the pipeline.

The agent does the judgement work (research, reading signals, writing the
"why now"). This script does the arithmetic and bookkeeping that must come out
the same on every run: today's quota, duplicate removal, scoring and tiering,
owner assignment, the ledger and the daily report.

Standard library only. Python 3.8+.

    python sdr.py init      --workspace DIR
    python sdr.py validate  --workspace DIR
    python sdr.py quota     --workspace DIR [--date YYYY-MM-DD]
    python sdr.py shortlist --workspace DIR --in raw.json --limit N [--out f.json]
    python sdr.py pipeline  --workspace DIR --in enriched.json [--out result.json]
    python sdr.py commit    --workspace DIR --in result.json
    python sdr.py report    --workspace DIR [--date YYYY-MM-DD]

Every command prints JSON to stdout (report prints Markdown) and exits non-zero
with a readable message on bad input.
"""
from __future__ import annotations

import argparse
import calendar
import csv
import datetime as dt
import hashlib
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
    "sources", "owner", "crm_id", "crm_status", "why_now",
]
EXCLUSION_FIELDS = ["type", "company", "domain", "email", "note"]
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
        with open(path, encoding="utf-8-sig") as fh:
            return json.load(fh)
    except json.JSONDecodeError as exc:
        raise SdrError(f"{what} is not valid JSON ({path}): {exc}")


def load_config(ws):
    cfg = load_json(ws_path(ws, "config.json"), "config.json")
    if not isinstance(cfg, dict):
        raise SdrError("config.json must be a JSON object")
    return cfg


def read_csv(path):
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8-sig", newline="") as fh:
        return [
            {(k or "").strip().lower(): (v or "").strip() for k, v in row.items()}
            for row in csv.DictReader(fh)
        ]


def load_candidates(path):
    data = load_json(path, "input")
    if isinstance(data, dict):
        merged = []
        for key in ("candidates", "leads", "deliver", "held", "nurture"):
            if isinstance(data.get(key), list):
                merged.extend(data[key])
        data = merged
    if not isinstance(data, list):
        raise SdrError("input must be a JSON list of candidate objects")
    bad = [i for i, c in enumerate(data) if not isinstance(c, dict)]
    if bad:
        raise SdrError(f"input items must be objects; bad positions: {bad[:5]}")
    return data


def emit(obj, out=None):
    text = json.dumps(obj, ensure_ascii=False, indent=2)
    if out:
        with open(out, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
    print(text)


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
    return " ".join(tokens)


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
    text = re.sub(r"^([a-z]{2,3}\.)?linkedin\.com", "linkedin.com", text)
    text = text.split("?")[0].split("#")[0].rstrip("/")
    return text if text.startswith("linkedin.com/") else ""


def candidate_domain(cand):
    domain = norm_domain(cand.get("domain") or cand.get("website"))
    if not domain:
        mail_domain = norm_domain(norm_email(cand.get("email")))
        if mail_domain and mail_domain not in FREE_MAIL:
            domain = mail_domain
    return domain


def person_key(name, account):
    person = norm_company(name)
    return f"{person}@{account}" if person and account else ""


def lead_id(cand):
    """Stable id for a person at a company, so reruns never double count."""
    email = norm_email(cand.get("email"))
    linkedin = norm_linkedin(cand.get("linkedin_url"))
    domain = candidate_domain(cand)
    company = norm_company(cand.get("company"))
    person = norm_company(cand.get("contact_name"))
    if linkedin:
        key = "li:" + linkedin
    elif email:
        key = "em:" + email
    elif person:
        key = "pn:" + person + "@" + (domain or company)
    else:
        key = "co:" + (domain or company)
    return hashlib.sha1(key.encode("utf-8")).hexdigest()[:12]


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


# --------------------------------------------------------------------------
# Ledger and exclusions
# --------------------------------------------------------------------------

def load_ledger(ws):
    return read_csv(ws_path(ws, "ledger.csv"))


def append_ledger(ws, rows):
    path = ws_path(ws, "ledger.csv")
    new_file = not os.path.exists(path) or os.path.getsize(path) == 0
    with open(path, "a", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=LEDGER_FIELDS, extrasaction="ignore")
        if new_file:
            writer.writeheader()
        for row in rows:
            writer.writerow(row)


def load_backlog(ws):
    path = ws_path(ws, "backlog.json")
    if not os.path.exists(path):
        return []
    data = load_json(path, "backlog.json")
    return data if isinstance(data, list) else []


def save_backlog(ws, items):
    with open(ws_path(ws, "backlog.json"), "w", encoding="utf-8") as fh:
        json.dump(items, fh, ensure_ascii=False, indent=2)
        fh.write("\n")


def month_rows(ledger, day):
    prefix = day.strftime("%Y-%m")
    return [r for r in ledger if r.get("date", "").startswith(prefix)]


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
    elapsed = len([d for d in work_days if d < day])
    this_month = month_rows(ledger, day)

    out = {
        "date": day.isoformat(),
        "is_work_day": working_today,
        "work_days_in_month": len(work_days),
        "work_days_left_including_today": len(days_left),
        "tiers": {},
    }
    for tier in DELIVERED_TIERS:
        goal = int(goals.get(tier) or 0)
        delivered = len([r for r in this_month if r.get("tier") == tier])
        delivered_today = len([r for r in this_month
                               if r.get("tier") == tier and r.get("date") == day.isoformat()])
        remaining = max(0, goal - delivered)
        base = goal / len(work_days) if work_days else 0.0
        if not working_today or not days_left:
            target = 0
        else:
            even = math.ceil((remaining + delivered_today) / len(days_left))
            cap = math.ceil(base * multiplier) if base else 0
            target = max(0, min(even, cap) - delivered_today)
        expected = base * elapsed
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
            "pace": pace,
        }
    total = sum(t["target_today"] for t in out["tiers"].values())
    out["target_today_total"] = total
    out["candidates_to_source"] = math.ceil(total * sourcing)
    if not working_today:
        out["note"] = "Not a working day in locale.work_days/holidays; nothing is due."
    return out


# --------------------------------------------------------------------------
# dedupe
# --------------------------------------------------------------------------

def build_exclusion_index(ws):
    by_email, by_domain, by_name = {}, {}, {}
    for row in read_csv(ws_path(ws, "exclusions.csv")):
        kind = row.get("type") or "excluded"
        email = norm_email(row.get("email"))
        domain = norm_domain(row.get("domain"))
        name = norm_company(row.get("company"))
        if email:
            by_email[email] = kind
        if domain and domain not in FREE_MAIL:
            by_domain[domain] = kind
        if name:
            by_name[name] = kind
    return by_email, by_domain, by_name


def dedupe(cfg, ws, candidates, day):
    rules = cfg.get("dedupe") or {}
    max_per_account = int(rules.get("max_contacts_per_account") or 3)
    cooldown = int(rules.get("account_cooldown_days") or 90)
    recheck = int(rules.get("nurture_recheck_days") or 30)
    by_email, by_domain, by_name = build_exclusion_index(ws)

    delivered_ids, recent_nurture, account_counts = set(), set(), {}
    delivered_contacts = set()
    for row in load_ledger(ws):
        row_day = parse_date(row.get("date"))
        age = (day - row_day).days if row_day else 0
        tier = row.get("tier")
        if tier in DELIVERED_TIERS:
            delivered_ids.add(row.get("lead_id"))
            account = norm_domain(row.get("domain")) or norm_company(row.get("company"))
            for key in (norm_email(row.get("email")), norm_linkedin(row.get("linkedin_url")),
                        person_key(row.get("contact_name"), account)):
                if key:
                    delivered_contacts.add(key)
            if account and age <= cooldown:
                account_counts[account] = account_counts.get(account, 0) + 1
        elif tier == "nurture" and age <= recheck:
            recent_nurture.add(row.get("lead_id"))

    kept, dropped, seen = [], [], set()
    for cand in candidates:
        cand = dict(cand)
        cand["lead_id"] = lead_id(cand)
        email = norm_email(cand.get("email"))
        linkedin = norm_linkedin(cand.get("linkedin_url"))
        domain = candidate_domain(cand)
        name = norm_company(cand.get("company"))
        account = domain or name
        reason = None
        if not account and not email and not linkedin:
            reason = "no_identity: needs a company, domain, email or LinkedIn URL"
        elif email and email in by_email:
            reason = f"excluded_{by_email[email]}: email is on the exclusion list"
        elif domain and domain in by_domain:
            reason = f"excluded_{by_domain[domain]}: domain is on the exclusion list"
        elif name and name in by_name:
            reason = f"excluded_{by_name[name]}: company is on the exclusion list"
        elif (cand["lead_id"] in delivered_ids or email in delivered_contacts
              or linkedin in delivered_contacts
              or person_key(cand.get("contact_name"), account) in delivered_contacts):
            reason = "already_delivered: this person is already in the ledger"
        elif cand["lead_id"] in recent_nurture:
            reason = f"recently_evaluated: scored below warm in the last {recheck} days"
        elif cand["lead_id"] in seen:
            reason = "duplicate_in_batch"
        elif account and account_counts.get(account, 0) >= max_per_account:
            reason = (f"account_cap: {max_per_account} contacts already delivered "
                      f"for this company in the last {cooldown} days")
        if reason:
            dropped.append({"lead_id": cand["lead_id"], "company": cand.get("company"),
                            "contact_name": cand.get("contact_name"), "reason": reason})
            continue
        seen.add(cand["lead_id"])
        if account:
            account_counts[account] = account_counts.get(account, 0) + 1
        if domain and not cand.get("domain"):
            cand["domain"] = domain
        kept.append(cand)
    return kept, dropped


# --------------------------------------------------------------------------
# score
# --------------------------------------------------------------------------

def score_candidate(cfg, cand, day, stage="full"):
    scoring = cfg.get("scoring") or {}
    fit_cfg = scoring.get("fit") or {}
    timing_cfg = scoring.get("timing") or {}
    reach_cfg = scoring.get("reach") or {}
    tiers = scoring.get("tiers") or {}
    flags = []

    # Fit: how closely the company matches the ICP.
    criteria = fit_cfg.get("criteria") or []
    fit_max = float(fit_cfg.get("max") or 50)
    answers = cand.get("fit") or {}
    total_weight = sum(float(c.get("weight") or 0) for c in criteria) or 1.0
    earned, failed_must, unknown_must = 0.0, [], []
    for crit in criteria:
        value = answers.get(crit.get("id"))
        if value is True:
            earned += float(crit.get("weight") or 0)
        elif crit.get("must_have"):
            (failed_must if value is False else unknown_must).append(crit.get("id"))
    fit_points = round(fit_max * earned / total_weight, 1)
    anti = [a for a in (cand.get("anti_icp") or []) if a]

    # Timing: evidence that now is a good moment. No source, no points.
    signal_cfg = timing_cfg.get("signals") or {}
    timing_max = float(timing_cfg.get("max") or 30)
    best, fresh, top = {}, False, None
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
        points = float(spec.get("points") or 0)
        window = spec.get("window_days")
        sig_day = parse_date(sig.get("date"))
        if window in (None, 0, ""):
            factor, is_fresh = 1.0, False  # evergreen, e.g. technology in use
        elif not sig_day:
            flags.append(f"signal_without_date_ignored:{kind}")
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
        fresh = fresh or is_fresh
        if top is None or value > top[0]:
            top = (value, sig)
    timing_points = round(float(min(timing_max, sum(best.values()))), 1)

    # Reach: can a rep actually get hold of this person?
    reach_points_cfg = reach_cfg.get("points") or {}
    reach_max = float(reach_cfg.get("max") or 20)
    status = str(cand.get("email_status") or "").strip().lower()
    has_email = bool(norm_email(cand.get("email")))
    has_phone = bool(str(cand.get("phone") or "").strip())
    reach = 0.0
    if has_email:
        key = {"verified": "email_verified", "valid": "email_verified",
               "accept_all": "email_accept_all", "catch_all": "email_accept_all",
               }.get(status, "email_unverified")
        reach += float(reach_points_cfg.get(key) or 0)
    if has_phone:
        reach += float(reach_points_cfg.get("phone") or 0)
    if norm_linkedin(cand.get("linkedin_url")):
        reach += float(reach_points_cfg.get("linkedin") or 0)
    reach_points = round(min(reach_max, reach), 1)

    if stage == "fit":
        score = round(fit_points + timing_points, 1)
    else:
        score = round(fit_points + timing_points + reach_points, 1)

    hot = tiers.get("hot") or {}
    warm = tiers.get("warm") or {}
    verified = has_email and status in ("verified", "valid")
    catch_all_ok = bool(hot.get("accept_catch_all")) and has_email and status in ("accept_all", "catch_all")
    reachable = verified or catch_all_ok or has_phone
    roles = [str(r).lower() for r in (hot.get("roles") or [])]
    role_ok = not roles or str(cand.get("dmu_role") or "").lower() in roles

    if anti:
        tier = "disqualified"
        flags.append("anti_icp:" + ",".join(str(a) for a in anti))
    elif failed_must:
        tier = "disqualified"
        flags.append("failed_must_have:" + ",".join(failed_must))
    elif stage == "fit":
        tier = "shortlist"
    else:
        hot_blockers = []
        if score < float(hot.get("min_score") or 75):
            hot_blockers.append("score")
        if hot.get("requires_fresh_signal", True) and not fresh:
            hot_blockers.append("no_fresh_signal")
        if hot.get("requires_reachable", True) and not reachable:
            hot_blockers.append("no_verified_contact")
        if not role_ok:
            hot_blockers.append("not_a_decision_role")
        if unknown_must:
            hot_blockers.append("unverified_must_have")
        if not hot_blockers:
            tier = "hot"
        elif score >= float(warm.get("min_score") or 50) and (has_email or has_phone or norm_linkedin(cand.get("linkedin_url"))):
            tier = "warm"
            if hot_blockers != ["score"]:
                flags.append("not_hot_because:" + ",".join(hot_blockers))
        else:
            tier = "nurture"
    if unknown_must:
        flags.append("unknown_must_have:" + ",".join(unknown_must))

    result = dict(cand)
    result.update({
        "score": score,
        "tier": tier,
        "breakdown": {"fit": fit_points, "timing": timing_points,
                      "reach": 0.0 if stage == "fit" else reach_points},
        "flags": flags,
    })
    if top:
        result["top_signal"] = top[1].get("type")
        result["signal_date"] = top[1].get("date") or ""
        result["source_url"] = top[1].get("source_url") or ""
    return result


# --------------------------------------------------------------------------
# assign
# --------------------------------------------------------------------------

def rep_matches(rep, lead):
    seg = rep.get("segments") or {}

    def ok(key, value):
        wanted = [str(x).strip().lower() for x in (seg.get(key) or []) if str(x).strip()]
        return not wanted or str(value or "").strip().lower() in wanted

    return (ok("countries", lead.get("country")) and ok("industries", lead.get("industry"))
            and ok("tiers", lead.get("tier")))


def assign(cfg, ledger, leads, day):
    team = [r for r in (cfg.get("team") or []) if r.get("active", True) and r.get("name")]
    routing = cfg.get("routing") or {}
    fallback = routing.get("fallback_owner") or ""
    keep_owner = routing.get("keep_account_owner", True)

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
        account = candidate_domain(lead) or norm_company(lead.get("company"))
        owner, why = None, ""
        if keep_owner and account_owner.get(account) in names:
            owner, why = account_owner[account], "same account as an earlier lead"
        else:
            eligible = [r for r in team if rep_matches(r, lead)]
            pool = [r for r in eligible
                    if not r.get("max_per_day")
                    or today_load.get(r["name"], 0) < int(r["max_per_day"])]
            if pool:
                rep = min(pool, key=lambda r: (
                    load.get((r["name"], lead.get("tier")), 0) / float(r.get("weight") or 1),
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
    emit({"workspace": os.path.abspath(args.workspace), "created": created,
          "already_present": kept})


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
        criteria = ((cfg.get("scoring") or {}).get("fit") or {}).get("criteria") or []
        if not criteria:
            errors.append("scoring.fit.criteria is empty: the ICP has not been turned into scoring rules")
        ids = [c.get("id") for c in criteria]
        if len(ids) != len(set(ids)):
            errors.append("scoring.fit.criteria has duplicate ids")
        if not any(c.get("must_have") for c in criteria):
            warnings.append("no must_have fit criteria: nothing can be disqualified on fit")
        if not ((cfg.get("scoring") or {}).get("timing") or {}).get("signals"):
            errors.append("scoring.timing.signals is empty: no trigger events or intent signals are scored")
        tiers = (cfg.get("scoring") or {}).get("tiers") or {}
        hot_min = float((tiers.get("hot") or {}).get("min_score") or 0)
        warm_min = float((tiers.get("warm") or {}).get("min_score") or 0)
        if hot_min <= warm_min:
            errors.append("scoring.tiers.hot.min_score must be higher than warm.min_score")
        team = [r for r in (cfg.get("team") or []) if r.get("active", True) and r.get("name")]
        if not team:
            warnings.append("team is empty: leads will be unassigned")
        if not (cfg.get("crm") or {}).get("system"):
            warnings.append("crm.system is empty: leads will only be written to the ledger")
        if not (cfg.get("locale") or {}).get("timezone"):
            warnings.append("locale.timezone is empty: 'today' will be computed in UTC")
        if not (cfg.get("storage") or {}).get("workspace_location"):
            warnings.append("storage.workspace_location is empty: a scheduled run will not know where this workspace lives")
    for name in ("company-profile.md", "icp.md"):
        path = ws_path(ws, name)
        if os.path.exists(path):
            with open(path, encoding="utf-8") as fh:
                if "TODO" in fh.read():
                    warnings.append(f"{name} still contains TODO placeholders")
    if os.path.exists(ws_path(ws, "exclusions.csv")) and not read_csv(ws_path(ws, "exclusions.csv")):
        warnings.append("exclusions.csv is empty: existing clients are not protected from being prospected")
    emit({"ok": not errors, "errors": errors, "warnings": warnings})
    return 0 if not errors else 1


def cmd_quota(args):
    cfg = load_config(args.workspace)
    emit(compute_quota(cfg, load_ledger(args.workspace), today_for(cfg, args.date)))


def cmd_shortlist(args):
    """Rank raw candidates before any credits are spent on contact reveals."""
    cfg = load_config(args.workspace)
    day = today_for(cfg, args.date)
    raw = load_candidates(args.input)
    kept, dropped = dedupe(cfg, args.workspace, raw, day)
    scored = [score_candidate(cfg, c, day, stage="fit") for c in kept]
    good = [c for c in scored if c["tier"] != "disqualified"]
    for cand in scored:
        if cand["tier"] == "disqualified":
            dropped.append({"lead_id": cand["lead_id"], "company": cand.get("company"),
                            "contact_name": cand.get("contact_name"),
                            "reason": "disqualified: " + "; ".join(cand["flags"])})
    good.sort(key=lambda c: -c["score"])
    limit = args.limit if args.limit and args.limit > 0 else len(good)
    emit({"date": day.isoformat(), "enrich_these": good[:limit],
          "not_needed_today": [{"lead_id": c["lead_id"], "company": c.get("company"),
                                "score": c["score"]} for c in good[limit:]],
          "dropped": dropped,
          "summary": {"input": len(raw), "to_enrich": len(good[:limit]),
                      "not_needed_today": len(good[limit:]), "dropped": len(dropped)}},
         args.out)


def cmd_pipeline(args):
    cfg = load_config(args.workspace)
    ws = args.workspace
    day = today_for(cfg, args.date)
    ledger = load_ledger(ws)
    quota = compute_quota(cfg, ledger, day)
    candidates = load_candidates(args.input)
    backlog_used = 0
    if not args.no_backlog:
        fresh_ids = {lead_id(c) for c in candidates}
        backlog = [b for b in load_backlog(ws) if lead_id(b) not in fresh_ids]
        backlog_used = len(backlog)
        candidates = candidates + backlog
    kept, dropped = dedupe(cfg, ws, candidates, day)
    scored = [score_candidate(cfg, c, day) for c in kept]
    for cand in scored:
        if cand["tier"] == "disqualified":
            dropped.append({"lead_id": cand["lead_id"], "company": cand.get("company"),
                            "contact_name": cand.get("contact_name"),
                            "reason": "disqualified: " + "; ".join(cand["flags"])})
    hot = sorted([c for c in scored if c["tier"] == "hot"], key=lambda c: -c["score"])
    warm = sorted([c for c in scored if c["tier"] == "warm"], key=lambda c: -c["score"])
    nurture = [c for c in scored if c["tier"] == "nurture"]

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
    for lead in deliver:
        lead.setdefault("crm_status", "pending")
    emit({
        "date": day.isoformat(),
        "backlog_merged": not args.no_backlog,
        "quota": quota,
        "deliver": deliver,
        "held": held,
        "nurture": nurture,
        "dropped": dropped,
        "summary": {
            "input": len(candidates), "from_backlog": backlog_used,
            "hot": len(hot), "warm_delivered": len(deliver) - len(hot),
            "warm_held": len(held), "nurture": len(nurture), "dropped": len(dropped),
            "hot_target": hot_target, "warm_target": warm_target,
            "hot_shortfall": max(0, hot_target - len(hot)),
            "warm_shortfall": max(0, warm_target - (len(deliver) - len(hot))),
        },
    }, args.out)


def ledger_row(lead, day, tier=None):
    sources = lead.get("sources") or []
    if isinstance(sources, list):
        sources = ";".join(str(s) for s in sources)
    row = {field: lead.get(field, "") for field in LEDGER_FIELDS}
    row.update({"date": day.isoformat(), "lead_id": lead.get("lead_id") or lead_id(lead),
                "tier": tier or lead.get("tier", ""), "sources": sources,
                "domain": candidate_domain(lead),
                "why_now": " ".join(str(lead.get("why_now") or "").split())})
    return row


def cmd_commit(args):
    """Record what was actually delivered. Safe to run twice."""
    cfg = load_config(args.workspace)
    ws = args.workspace
    day = today_for(cfg, args.date)
    data = load_json(args.input, "input")
    if not isinstance(data, dict):
        raise SdrError("commit expects the JSON object written by `pipeline`")
    known = {r.get("lead_id") for r in load_ledger(ws)}
    rows, retry, skipped = [], [], 0
    for lead in data.get("deliver") or []:
        lid = lead.get("lead_id") or lead_id(lead)
        if lid in known:
            skipped += 1
        elif str(lead.get("crm_status") or "").lower() in ("failed", "error"):
            retry.append(lead)  # CRM write failed: try again on the next run
        else:
            rows.append(ledger_row(lead, day))
            known.add(lid)
    nurture_rows = []
    for lead in data.get("nurture") or []:
        lid = lead.get("lead_id") or lead_id(lead)
        if lid not in known:
            nurture_rows.append(ledger_row(lead, day, tier="nurture"))
            known.add(lid)
    append_ledger(ws, rows + nurture_rows)
    carried = [] if data.get("backlog_merged", True) else load_backlog(ws)
    backlog, queued = [], set()
    for lead in (data.get("held") or []) + retry + carried:
        lid = lead.get("lead_id") or lead_id(lead)
        if lid not in known and lid not in queued:
            backlog.append(lead)
            queued.add(lid)
    save_backlog(ws, backlog)
    emit({"date": day.isoformat(), "committed": len(rows),
          "nurture_recorded": len(nurture_rows), "already_in_ledger": skipped,
          "held_for_next_run": len(backlog), "crm_failures_to_retry": len(retry)})


def cmd_report(args):
    cfg = load_config(args.workspace)
    ws = args.workspace
    day = today_for(cfg, args.date)
    ledger = load_ledger(ws)
    quota = compute_quota(cfg, ledger, day)
    today = [r for r in ledger if r.get("date") == day.isoformat()
             and r.get("tier") in DELIVERED_TIERS]
    company = (cfg.get("company") or {}).get("name") or "your company"
    lines = [f"# AI SDR daily report: {day.isoformat()}", "", f"Company: {company}", ""]
    lines += ["## Progress", "",
              "| Tier | Today | Monthly goal | Delivered this month | Remaining | Pace |",
              "|---|---|---|---|---|---|"]
    for tier in DELIVERED_TIERS:
        info = quota["tiers"][tier]
        lines.append(f"| {tier.title()} | {info['delivered_today']} | {info['monthly_goal']} | "
                     f"{info['delivered_this_month']} | {info['remaining']} | "
                     f"{info['pace'].replace('_', ' ')} |")
    lines += ["", f"Working days left this month (including today): "
              f"{quota['work_days_left_including_today']}", ""]

    lines += ["## Distribution", ""]
    if today:
        owners = {}
        for row in today:
            entry = owners.setdefault(row.get("owner") or "Unassigned", {"hot": 0, "warm": 0})
            entry[row["tier"]] += 1
        lines += ["| Owner | Hot | Warm |", "|---|---|---|"]
        for owner in sorted(owners):
            lines.append(f"| {owner} | {owners[owner]['hot']} | {owners[owner]['warm']} |")
    else:
        lines.append("No leads were delivered today.")
    lines.append("")

    for tier in DELIVERED_TIERS:
        rows = sorted([r for r in today if r["tier"] == tier],
                      key=lambda r: -float(r.get("score") or 0))
        if not rows:
            continue
        lines += [f"## {tier.title()} leads ({len(rows)})", ""]
        for row in rows:
            who = row.get("contact_name") or "(contact pending)"
            title = f", {row['title']}" if row.get("title") else ""
            lines.append(f"### {who}{title} at {row.get('company') or row.get('domain')}")
            lines.append(f"- Score: {row.get('score')} | Owner: {row.get('owner') or 'Unassigned'}"
                         f" | CRM: {row.get('crm_id') or row.get('crm_status') or 'not synced'}")
            contact = [c for c in (row.get("email"), row.get("phone"), row.get("linkedin_url")) if c]
            if contact:
                email_note = f" (email {row['email_status']})" if row.get("email_status") else ""
                lines.append(f"- Contact: {' | '.join(contact)}{email_note}")
            if row.get("top_signal"):
                when = f" on {row['signal_date']}" if row.get("signal_date") else ""
                source = f" ([source]({row['source_url']}))" if row.get("source_url") else ""
                lines.append(f"- Signal: {row['top_signal']}{when}{source}")
            if row.get("why_now"):
                lines.append(f"- Why now: {row['why_now']}")
            lines.append("")

    backlog = load_backlog(ws)
    if backlog:
        lines += ["## Held for the next run", "",
                  f"{len(backlog)} qualified leads are queued and will be offered first tomorrow.", ""]
    text = "\n".join(lines).rstrip() + "\n"
    os.makedirs(ws_path(ws, "reports"), exist_ok=True)
    path = ws_path(ws, "reports", f"{day.isoformat()}.md")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)
    print(text)
    print(f"<!-- saved to {path} -->")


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
    cmd = add("commit", cmd_commit, "write delivered leads to the ledger")
    cmd.add_argument("--in", dest="input", required=True)
    cmd.add_argument("--date")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        return args.func(args) or 0
    except SdrError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
