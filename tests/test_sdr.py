"""Tests for skills/ai-sdr/scripts/sdr.py.  Run: python -m unittest discover -s tests"""
import csv
import datetime as dt
import io
import re
import json
import os
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "skills", "ai-sdr", "scripts"))
import sdr  # noqa: E402

DAY = dt.date(2026, 3, 10)  # a Tuesday


def run(*argv, full=False):
    buf, err = io.StringIO(), io.StringIO()
    with redirect_stdout(buf), redirect_stderr(err):
        code = sdr.main(list(argv))
    return (code, buf.getvalue(), err.getvalue()) if full else (code, buf.getvalue())


def candidate(**over):
    base = {
        "company": "Acme Logistics LLC", "domain": "acme-logistics.test",
        "country": "Egypt", "industry": "Logistics",
        "contact_name": "Sara Hassan", "title": "Chief Operating Officer",
        "dmu_role": "economic_buyer", "email": "sara@acme-logistics.test",
        "email_status": "verified", "phone": "",
        "linkedin_url": "https://www.linkedin.com/in/sara-hassan/",
        "fit": {"industry": True, "company_size": True, "geography": True,
                "business_model": True, "pain_evidence": True},
        "signals": [{"type": "funding", "date": "2026-03-01",
                     "source_url": "https://example.com/news/acme-series-a"}],
        "sources": ["web"], "why_now": "Raised a Series A on 1 March.",
    }
    base.update(over)
    return base


class Base(unittest.TestCase):
    def setUp(self):
        self.ws = tempfile.mkdtemp(prefix="sdr-test-")
        self.addCleanup(shutil.rmtree, self.ws, ignore_errors=True)
        run("init", "-w", self.ws)
        self.cfg = sdr.load_config(self.ws)
        self.cfg["_template"] = False
        self.cfg["company"]["name"] = "Test Co"
        self.cfg["locale"]["language"] = "en"
        self.cfg["crm"]["system"] = "hubspot"
        self.cfg["tools"]["company_search"] = ["web search"]
        self.cfg["setup"]["steps"] = {k: True for k in sdr.SETUP_STEPS}
        self.cfg["goals"]["start_date"] = "2026-01-01"  # an established workspace, not a first month
        self.cfg["team"] = [
            {"name": "Omar", "email": "omar@test.co", "weight": 1, "active": True,
             "segments": {"countries": [], "industries": [], "tiers": []}},
            {"name": "Laila", "email": "laila@test.co", "weight": 1, "active": True,
             "segments": {"countries": [], "industries": [], "tiers": []}},
        ]
        self.save_cfg()

    def save_cfg(self):
        with open(os.path.join(self.ws, "config.json"), "w", encoding="utf-8") as fh:
            json.dump(self.cfg, fh)

    def write_json(self, name, data):
        path = os.path.join(self.ws, name)
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False)
        return path

    def ledger(self, rows):
        with open(os.path.join(self.ws, "ledger.csv"), "w", encoding="utf-8", newline="") as fh:
            writer = csv.DictWriter(fh, fieldnames=sdr.LEDGER_FIELDS)
            writer.writeheader()
            for row in rows:
                writer.writerow(row)

    def exclusions(self, rows):
        with open(os.path.join(self.ws, "exclusions.csv"), "w", encoding="utf-8", newline="") as fh:
            writer = csv.DictWriter(fh, fieldnames=sdr.EXCLUSION_FIELDS)
            writer.writeheader()
            for row in rows:
                writer.writerow(row)


class Normalisation(unittest.TestCase):
    def test_company_names(self):
        self.assertEqual(sdr.norm_company("Acme, Inc."), sdr.norm_company("ACME"))
        self.assertEqual(sdr.norm_company("The Acme Co. Ltd"), "acme")
        self.assertEqual(sdr.norm_company("شركة النيل للتجارة"), sdr.norm_company("النيل للتجاره"))
        self.assertNotEqual(sdr.norm_company("Acme Foods"), sdr.norm_company("Acme Steel"))

    def test_domains(self):
        self.assertEqual(sdr.norm_domain("https://WWW.Acme.TEST/about?x=1"), "acme.test")
        self.assertEqual(sdr.norm_domain("sara@acme.test"), "acme.test")

    def test_linkedin(self):
        self.assertEqual(sdr.norm_linkedin("https://eg.linkedin.com/in/sara-hassan/?trk=x"),
                         sdr.norm_linkedin("linkedin.com/in/sara-hassan"))
        self.assertEqual(sdr.norm_linkedin("https://twitter.com/sara"), "")

    def test_free_mail_is_not_a_company_domain(self):
        self.assertEqual(sdr.candidate_domain({"email": "sara@gmail.com"}), "")

    def test_lead_id_is_stable(self):
        a = candidate()
        b = candidate(linkedin_url="linkedin.com/in/sara-hassan", email="other@x.test")
        self.assertEqual(sdr.lead_id(a), sdr.lead_id(b))


class Quota(Base):
    def test_even_split_and_work_week(self):
        self.cfg["goals"]["monthly"] = {"hot": 44, "warm": 110}
        quota = sdr.compute_quota(self.cfg, [], dt.date(2026, 3, 1))  # Sunday, 23 work days
        self.assertTrue(quota["is_work_day"])
        self.assertEqual(quota["work_days_in_month"], 23)
        self.assertEqual(quota["tiers"]["hot"]["target_today"], 2)
        self.assertEqual(quota["tiers"]["warm"]["target_today"], 5)
        self.assertEqual(quota["candidates_to_source"], 21)

    def test_weekend_is_zero(self):
        quota = sdr.compute_quota(self.cfg, [], dt.date(2026, 3, 6))  # Friday
        self.assertFalse(quota["is_work_day"])
        self.assertEqual(quota["target_today_total"], 0)

    def test_holiday_is_zero(self):
        self.cfg["locale"]["holidays"] = ["2026-03-10"]
        self.assertEqual(sdr.compute_quota(self.cfg, [], DAY)["target_today_total"], 0)

    def test_catch_up_is_capped(self):
        self.cfg["goals"]["monthly"] = {"hot": 44, "warm": 0}
        quota = sdr.compute_quota(self.cfg, [], dt.date(2026, 3, 30))  # 2 work days left
        self.assertEqual(quota["tiers"]["hot"]["target_today"], 4)  # 44/23 per day x 2.0 cap
        self.assertEqual(quota["tiers"]["hot"]["pace"], "behind")

    def test_rerun_same_day_only_asks_for_the_rest(self):
        self.cfg["goals"]["monthly"] = {"hot": 44, "warm": 0}
        rows = [{"date": "2026-03-01", "tier": "hot", "lead_id": "a"}]
        quota = sdr.compute_quota(self.cfg, rows, dt.date(2026, 3, 1))
        self.assertEqual(quota["tiers"]["hot"]["target_today"], 1)

    def test_goal_met_means_zero(self):
        self.cfg["goals"]["monthly"] = {"hot": 1, "warm": 0}
        rows = [{"date": "2026-03-02", "tier": "hot", "lead_id": "a"}]
        self.assertEqual(sdr.compute_quota(self.cfg, rows, DAY)["tiers"]["hot"]["target_today"], 0)


class Dedupe(Base):
    def reasons(self, cands):
        kept, dropped = sdr.dedupe(self.cfg, self.ws, cands, DAY)
        return kept, [d["reason"].split(":")[0] for d in dropped]

    def test_existing_client_by_domain_and_name(self):
        self.exclusions([{"type": "client", "company": "", "domain": "acme-logistics.test"},
                         {"type": "competitor", "company": "Rival Systems Ltd", "domain": ""}])
        kept, why = self.reasons([candidate(),
                                  candidate(company="RIVAL SYSTEMS", domain="rival.test",
                                            email="x@rival.test", linkedin_url="", contact_name="X Y")])
        self.assertEqual(kept, [])
        self.assertEqual(why, ["excluded_client", "excluded_competitor"])

    def test_do_not_contact_email(self):
        self.exclusions([{"type": "dnc", "email": "Sara@Acme-Logistics.TEST"}])
        _, why = self.reasons([candidate()])
        self.assertEqual(why, ["excluded_dnc"])

    def test_already_delivered_even_when_record_looks_different(self):
        self.ledger([{"date": "2026-02-01", "lead_id": "zzz", "tier": "warm",
                      "company": "Acme Logistics", "domain": "acme-logistics.test",
                      "contact_name": "Sara Hassan", "email": "sara@acme-logistics.test"}])
        raw = candidate(email="", linkedin_url="")  # pre-enrichment: name and company only
        _, why = self.reasons([raw])
        self.assertEqual(why, ["already_delivered"])

    def test_nurture_is_rechecked_after_window(self):
        lid = sdr.lead_id(candidate())
        row = {"date": "2026-03-01", "lead_id": lid, "tier": "nurture",
               "email": "sara@acme-logistics.test"}
        self.ledger([row])
        self.assertEqual(self.reasons([candidate()])[1], ["recently_evaluated"])
        # something new is known about the person: a newer sourced signal, or a contact route
        newer = candidate(signals=[{"type": "expansion", "date": "2026-03-08",
                                    "source_url": "https://news.test/a"}])
        self.assertEqual(self.reasons([newer])[1], [])
        self.ledger([dict(row, email="", email_status="not_found")])   # a finder found nothing
        self.assertEqual(self.reasons([candidate()])[1], [])
        self.assertEqual(self.reasons([candidate(email="", email_status="")])[1], ["recently_evaluated"])
        # a row from before anyone looked the person up holds nobody back
        self.ledger([dict(row, email="")])
        self.assertEqual(self.reasons([candidate(email="", email_status="")])[1], [])
        self.ledger([{"date": "2026-01-01", "lead_id": lid, "tier": "nurture"}])
        self.assertEqual(len(self.reasons([candidate()])[0]), 1)

    def test_account_cap_and_batch_duplicates(self):
        self.cfg["dedupe"]["max_contacts_per_account"] = 2
        people = [candidate(contact_name=f"Person {i}", email=f"p{i}@acme-logistics.test",
                            linkedin_url=f"linkedin.com/in/p{i}") for i in range(3)]
        kept, why = self.reasons(people + [dict(people[0])])
        self.assertEqual(len(kept), 3)  # the per-company cap is settled after scoring
        self.assertEqual(why, ["duplicate_in_batch"])
        self.assertEqual({k["_slots"] for k in kept}, {2})
        self.ledger([{"date": "2026-03-05", "lead_id": f"old{i}", "tier": "warm",
                      "domain": "acme-logistics.test", "contact_name": f"Old {i}"} for i in range(2)])
        kept, why = self.reasons(people)
        self.assertEqual((kept, set(why)), ([], {"account_cap"}))

    def test_no_identity(self):
        _, why = self.reasons([{"contact_name": "Nobody"}])
        self.assertEqual(why, ["no_identity"])


class Scoring(Base):
    def score(self, **over):
        return sdr.score_candidate(self.cfg, candidate(**over), DAY)

    def test_hot(self):
        result = self.score()
        self.assertEqual(result["tier"], "hot")
        self.assertEqual(result["breakdown"], {"fit": 50.0, "timing": 20.0, "reach": 15.0})
        self.assertEqual(result["top_signal"], "funding")

    def test_signal_without_source_earns_nothing(self):
        result = self.score(signals=[{"type": "funding", "date": "2026-03-01"}])
        self.assertEqual(result["breakdown"]["timing"], 0.0)
        self.assertEqual(result["tier"], "warm")
        self.assertIn("signal_without_source_ignored:funding", result["flags"])

    def test_stale_signal_and_half_life(self):
        stale = self.score(signals=[{"type": "funding", "date": "2025-10-01", "source_url": "https://news.test/u"}])
        self.assertEqual(stale["breakdown"]["timing"], 0.0)
        older = self.score(signals=[{"type": "funding", "date": "2026-01-01", "source_url": "https://news.test/u"}])
        self.assertEqual(older["breakdown"]["timing"], 10.0)

    def test_evergreen_signal_scores_but_is_not_fresh(self):
        result = self.score(signals=[{"type": "tech_in_use", "source_url": "https://news.test/u"}])
        self.assertEqual(result["breakdown"]["timing"], 8.0)
        self.assertEqual(result["tier"], "warm")
        self.assertTrue(any(f.startswith("not_hot_because") and "no_fresh_signal" in f
                            for f in result["flags"]))

    def test_unverified_contact_cannot_be_hot(self):
        result = self.score(email_status="unverified")
        self.assertEqual(result["tier"], "warm")

    def test_non_decision_role_cannot_be_hot(self):
        self.cfg["scoring"]["tiers"]["hot"]["roles"] = ["economic_buyer"]
        self.assertEqual(self.score(dmu_role="champion")["tier"], "warm")
        result = self.score(dmu_role="user")  # not in dmu.deliverable_roles
        self.assertEqual(result["tier"], "disqualified")
        self.assertIn("role_not_delivered:user", result["flags"])

    def test_failed_must_have_and_anti_icp_disqualify(self):
        fit = dict(candidate()["fit"], geography=False)
        self.assertEqual(self.score(fit=fit)["tier"], "disqualified")
        self.assertEqual(self.score(anti_icp=["agency"])["tier"], "disqualified")

    def test_unknown_must_have_caps_at_warm(self):
        fit = dict(candidate()["fit"])
        del fit["company_size"]
        result = self.score(fit=fit, signals=[
            {"type": "funding", "date": "2026-03-01", "source_url": "https://news.test/u"},
            {"type": "leadership_change", "date": "2026-03-01", "source_url": "https://news.test/u"}])
        self.assertEqual(result["tier"], "warm")
        self.assertIn("unknown_must_have:company_size", result["flags"])

    def test_weak_fit_is_nurture(self):
        fit = {"industry": True, "company_size": True, "geography": True}
        result = self.score(fit=fit, signals=[], email="", linkedin_url="")
        self.assertEqual(result["tier"], "nurture")


class Assignment(Base):
    def test_balanced_and_same_account_stays_together(self):
        leads = [dict(candidate(company=f"C{i}", domain=f"c{i}.test"), tier="hot", score=80 - i)
                 for i in range(4)]
        leads.append(dict(candidate(company="C0", domain="c0.test", contact_name="Second"),
                          tier="warm", score=60))
        out = sdr.assign(self.cfg, [], leads, DAY)
        owners = [l["owner"] for l in out if l["tier"] == "hot"]
        self.assertEqual(owners.count("Omar"), 2)
        self.assertEqual(owners.count("Laila"), 2)
        first = next(l for l in out if l["company"] == "C0" and l["tier"] == "hot")
        second = next(l for l in out if l["contact_name"] == "Second")
        self.assertEqual(first["owner"], second["owner"])

    def test_segments_weights_and_caps(self):
        self.cfg["team"][0]["segments"]["countries"] = ["Egypt"]
        self.cfg["team"][1]["segments"]["countries"] = ["Saudi Arabia"]
        leads = [dict(candidate(company="KSA Co", domain="ksa.sa", country="saudi arabia"),
                      tier="hot", score=90),
                 dict(candidate(company="Other", domain="other.de", country="Germany"),
                      tier="hot", score=85)]
        out = sdr.assign(self.cfg, [], leads, DAY)
        self.assertEqual(out[0]["owner"], "Laila")
        self.assertEqual(out[1]["owner"], "")
        self.cfg["routing"]["fallback_owner"] = "Omar"
        self.assertEqual(sdr.assign(self.cfg, [], leads, DAY)[1]["owner"], "Omar")

    def test_weighted(self):
        self.cfg["team"][0]["weight"] = 3
        leads = [dict(candidate(company=f"C{i}", domain=f"c{i}.test"), tier="warm", score=60)
                 for i in range(8)]
        owners = [l["owner"] for l in sdr.assign(self.cfg, [], leads, DAY)]
        self.assertEqual(owners.count("Omar"), 6)
        self.assertEqual(owners.count("Laila"), 2)


class EndToEnd(Base):
    def test_template_must_be_tailored(self):
        self.cfg["_template"] = True
        self.save_cfg()
        code, out = run("validate", "-w", self.ws)
        self.assertEqual(code, 1)
        self.assertFalse(json.loads(out)["ok"])

    def test_shortlist_pipeline_commit_report(self):
        self.cfg["goals"]["monthly"] = {"hot": 22, "warm": 22}  # 1 hot + 1 warm per day
        self.save_cfg()
        self.exclusions([{"type": "client", "domain": "client.test"}])
        raw = [
            candidate(),
            candidate(company="Client", domain="client.test", contact_name="A", email="a@client.test",
                      linkedin_url=""),
            candidate(company="Warm One", domain="w1.test", contact_name="B", email="b@w1.test",
                      linkedin_url="", signals=[]),
            candidate(company="Warm Two", domain="w2.test", contact_name="C", email="c@w2.test",
                      linkedin_url="", signals=[], fit=dict(candidate()["fit"], pain_evidence=None)),
            candidate(company="Wrong Geo", domain="wg.test", contact_name="D", email="d@wg.test",
                      linkedin_url="", fit=dict(candidate()["fit"], geography=False)),
        ]
        path = self.write_json("raw.json", raw)
        code, out = run("shortlist", "-w", self.ws, "--in", path, "--limit", "2", "--date", "2026-03-01")
        short = json.loads(out)
        self.assertEqual(code, 0)
        self.assertEqual(len(short["enrich_these"]), 2)
        self.assertEqual(short["enrich_these"][0]["company"], "Acme Logistics LLC")
        self.assertEqual(len(short["dropped"]), 2)

        result_path = os.path.join(self.ws, "result.json")
        code, out = run("pipeline", "-w", self.ws, "--in", path, "--out", result_path,
                        "--date", "2026-03-01")
        self.assertEqual(json.loads(out)["summary"]["hot"], 1)  # with --out, stdout is a summary
        self.assertNotIn("held", json.loads(out))
        result = sdr.load_json(result_path)
        self.assertEqual([l["tier"] for l in result["deliver"]], ["hot", "warm"])
        self.assertEqual(len(result["held"]), 1)
        self.assertEqual(result["summary"]["hot_shortfall"], 0)
        self.assertTrue(all(l["owner"] for l in result["deliver"]))

        # the CRM write for the warm lead fails: it must be retried, not lost
        result["deliver"][0]["crm_id"] = "123"
        result["deliver"][0]["crm_status"] = "synced"
        result["deliver"][1]["crm_status"] = "failed"
        self.write_json("result.json", result)
        code, out = run("commit", "-w", self.ws, "--in", result_path, "--date", "2026-03-01")
        summary = json.loads(out)
        self.assertEqual(summary["committed"], 1)
        self.assertEqual(summary["crm_failures_to_retry"], 1)
        self.assertEqual(summary["held_for_next_run"], 2)

        # committing twice changes nothing
        _, out = run("commit", "-w", self.ws, "--in", result_path, "--date", "2026-03-01")
        self.assertEqual(json.loads(out)["committed"], 0)
        self.assertEqual(len(sdr.load_ledger(self.ws)), 1)

        # next day: nothing new found, the backlog fills the warm slot
        empty = self.write_json("empty.json", [])
        _, out = run("pipeline", "-w", self.ws, "--in", empty, "--date", "2026-03-02")
        nxt = json.loads(out)
        self.assertEqual(nxt["summary"]["from_backlog"], 2)
        self.assertEqual(len(nxt["deliver"]), 1)
        self.assertEqual(nxt["summary"]["hot_shortfall"], 1)

        _, report = run("report", "-w", self.ws, "--date", "2026-03-01")
        self.assertIn("**[Hot] Sara Hassan, Chief Operating Officer @ Acme Logistics LLC**", report)
        self.assertIn("| Hot | 1 | 1 | 22 | 1 | 21 |", report)
        self.assertIn("Dropped, by reason: excluded_client 1, failed_must_have 1", report)
        self.assertTrue(os.path.exists(os.path.join(self.ws, "reports", "2026-03-01.md")))

    def test_bad_input_is_a_clean_error(self):
        path = self.write_json("bad.json", {"nope": 1})
        code, _ = run("pipeline", "-w", self.ws, "--in", path)
        self.assertEqual(code, 2)  # an object with no candidates in it is said, not read as empty
        with open(path, "w") as fh:
            fh.write("{not json")
        with redirect_stdout(io.StringIO()):
            self.assertEqual(sdr.main(["pipeline", "-w", self.ws, "--in", path]), 2)



class Guards(Base):
    def score(self, **over):
        return sdr.score_candidate(self.cfg, candidate(**over), DAY)

    def test_generic_mailbox_cannot_make_a_lead_hot(self):
        result = self.score(email="info@acme-logistics.test")
        self.assertEqual(result["tier"], "warm")
        self.assertIn("generic_mailbox_not_counted_as_verified", result["flags"])
        self.assertFalse(sdr.is_generic_mailbox("sara.info@acme.test"))

    def test_excluded_titles(self):
        self.assertEqual(self.score(title="Operations Intern")["tier"], "disqualified")
        self.assertEqual(self.score(title="International Sales Director")["tier"], "hot")
        self.assertEqual(self.score(title="متدرب مبيعات")["tier"], "disqualified")

    def test_future_dated_signal_is_ignored(self):
        result = self.score(signals=[{"type": "funding", "date": "2026-06-01", "source_url": "https://news.test/u"}])
        self.assertEqual(result["breakdown"]["timing"], 0.0)
        self.assertIn("signal_dated_in_future_ignored:funding", result["flags"])


class Audit(Base):
    def audit(self, leads):
        path = self.write_json("result.json", {"deliver": leads})
        code, out = run("audit", "-w", self.ws, "--in", path, "--date", "2026-03-10")
        return code, json.loads(out)

    def good(self, **over):
        lead = sdr.score_candidate(self.cfg, candidate(), DAY)
        lead["owner"] = "Omar"
        lead.update(over)
        return lead

    def test_clean_lead_passes(self):
        code, out = self.audit([self.good()])
        self.assertEqual((code, out["ok"], out["errors"]), (0, True, []))

    def test_catches_what_a_rep_would_catch(self):
        leads = [
            self.good(why_now=""),
            self.good(contact_name="John Doe", email="john@example.com", domain="example.com",
                      linkedin_url="linkedin.com/in/jd"),
            self.good(sources=[], contact_name="B", email="b@acme-logistics.test",
                      linkedin_url="linkedin.com/in/b"),
            self.good(tier="hot", signals=[], contact_name="C", email="c@acme-logistics.test",
                      linkedin_url="linkedin.com/in/c"),
        ]
        code, out = self.audit(leads)
        problems = " | ".join(e["problem"] for e in out["errors"])
        self.assertEqual(code, 1)
        for expected in ("why_now is missing", "placeholder", "no sources listed",
                         "re-run pipeline", "hot lead without a dated, sourced signal"):
            self.assertIn(expected, problems)

    def test_warnings_do_not_block(self):
        code, out = self.audit([self.good(email="sara@other-company.test", owner="")])
        notes = " | ".join(w["note"] for w in out["warnings"])
        self.assertEqual(code, 0)
        self.assertIn("differs from company domain", notes)
        self.assertIn("no owner assigned", notes)

    def test_exclusion_added_mid_run_is_caught(self):
        self.exclusions([{"type": "open_deal", "domain": "acme-logistics.test"}])
        code, out = self.audit([self.good()])
        self.assertEqual(code, 1)
        self.assertIn("exclusion list", out["errors"][0]["problem"])


class Stats(Base):
    def test_conversion_by_tier_and_signal(self):
        rows = []
        for i in range(6):
            rows.append({"date": "2026-03-0%d" % (i + 1), "lead_id": "id%d" % i,
                         "tier": "hot" if i < 3 else "warm", "email": "p%d@x.test" % i,
                         "top_signal": "funding" if i % 2 == 0 else "expansion",
                         "sources": "apollo;hunter", "owner": "Omar"})
        self.ledger(rows)
        with open(os.path.join(self.ws, "outcomes.csv"), "w", encoding="utf-8") as fh:
            fh.write("lead_id,email,outcome,reason,updated\n"
                     "id0,,meeting,,\nid1,,Won,,\n,p2@x.test,contacted,,\n"
                     "id3,,disqualified,too small,\n")
        _, out = run("stats", "-w", self.ws, "--date", "2026-03-10")
        stats = json.loads(out)
        self.assertEqual(stats["total"]["delivered"], 6)
        self.assertEqual(stats["by"]["tier"]["hot"]["meetings"], 2)
        self.assertEqual(stats["by"]["tier"]["hot"]["meeting_rate"], 0.67)
        self.assertEqual(stats["by"]["tier"]["warm"]["disqualified"], 1)
        self.assertEqual(stats["by"]["source"]["hunter"]["delivered"], 6)
        self.assertEqual(stats["disqualified_reasons"], {"too small": 1})
        self.assertIn("early signs", stats["note"])


def company(**over):
    """A raw, pre-enrichment record: a company and its signals, nobody named yet."""
    base = candidate(contact_name="", title="", dmu_role="", email="", email_status="",
                     linkedin_url="")
    base.update(over)
    return base


class FieldLessons(Base):
    """Behaviour added after trial runs of the skill exposed gaps."""

    def shortlist(self, raw, date="2026-03-10"):
        path = self.write_json("raw.json", raw)
        _, out = run("shortlist", "-w", self.ws, "--in", path, "--date", date)
        return json.loads(out)

    def pipeline(self, leads, date="2026-03-10", *extra):
        path = self.write_json("enriched.json", leads)
        out_path = os.path.join(self.ws, "result.json")
        run("pipeline", "-w", self.ws, "--in", path, "--out", out_path, "--date", date, *extra)
        return sdr.load_json(out_path)

    def test_do_not_contact_person_is_caught_before_any_reveal(self):
        self.exclusions([{"type": "dnc", "email": "hany@acme-logistics.test"}])
        hany = candidate(contact_name="Hany Mahmoud", email="", email_status="",
                         linkedin_url="linkedin.com/in/hany-m")
        rania = candidate(contact_name="Rania Fathy", email="rania@acme-logistics.test",
                          linkedin_url="linkedin.com/in/rania-f")
        result = self.pipeline([hany, rania])
        self.assertIn("excluded_dnc_probable", result["dropped"][0]["reason"])
        self.assertEqual([l["contact_name"] for l in result["deliver"]], ["Rania Fathy"])
        self.assertIn("account_has_do_not_contact_person", result["deliver"][0]["flags"])
        # a person-level entry does not block the company itself
        self.assertEqual(len(self.shortlist([company()])["enrich_these"]), 1)

    def test_do_not_contact_by_name_or_profile(self):
        self.exclusions([{"type": "dnc", "company": "Acme Logistics", "contact_name": "Sara Hassan"},
                         {"type": "dnc", "linkedin_url": "https://linkedin.com/in/omar-x/"}])
        result = self.pipeline([candidate(email="", email_status=""),
                                candidate(company="Other", domain="other.test", contact_name="Omar X",
                                          email="o@other.test", linkedin_url="linkedin.com/in/omar-x")])
        self.assertEqual(len(result["deliver"]), 0)
        self.assertEqual(len(result["dropped"]), 2)

    def test_name_only_exclusion_matches_longer_names(self):
        self.exclusions([{"type": "competitor", "company": "Norvik"}])
        short = self.shortlist([company(company="Norvik Technologies", domain="norvik.test"),
                                company(company="Bay Area Movers", domain="bam.test")])
        self.assertEqual([c["company"] for c in short["enrich_these"]], ["Bay Area Movers"])
        self.assertIn("excluded_competitor_probable", short["dropped"][0]["reason"])

    def test_delivered_and_rejected_companies_are_not_researched_again(self):
        self.ledger([{"date": "2026-03-03", "lead_id": "x", "tier": "warm", "company": "Acme Logistics",
                      "domain": "acme-logistics.test", "contact_name": "Mostafa Kamel", "owner": "Omar"}])
        wrong_geo = company(company="Atlas", domain="atlas.ma",
                            fit=dict(candidate()["fit"], geography=False))
        first = self.shortlist([company(), wrong_geo])
        reasons = sorted(d["reason"].split(":")[0] for d in first["dropped"])
        self.assertEqual(reasons, ["account_in_cooldown", "disqualified"])
        # tomorrow the rejected company is skipped without being scored again
        again = self.shortlist([wrong_geo], date="2026-03-11")
        self.assertIn("recently_rejected", again["dropped"][0]["reason"])
        # a newer sourced signal reopens the delivered account, with the slots left
        fresh = company(signals=[{"type": "expansion", "date": "2026-03-08", "source_url": "https://n.test/x"}])
        reopened = self.shortlist([fresh])["enrich_these"][0]
        self.assertEqual(reopened["already_delivered_here"], ["Mostafa Kamel"])
        self.assertEqual(reopened["contact_slots_left"], 1)

    def test_no_credits_for_a_company_that_cannot_reach_warm(self):
        weak = company(signals=[], fit={"industry": True, "company_size": True, "geography": True,
                                        "business_model": False, "pain_evidence": False})
        self.cfg["scoring"]["tiers"]["warm"]["min_score"] = 60
        self.save_cfg()
        short = self.shortlist([weak])
        self.assertEqual(short["enrich_these"], [])
        self.assertIn("cannot_reach_warm", short["dropped"][0]["reason"])
        # unknowns that could still make it Warm are a reason to check, not to shelve
        maybe = company(company="Maybe Co", domain="maybe.test", signals=[],
                        fit={"industry": True, "geography": True})
        short = self.shortlist([maybe])
        self.assertEqual(len(short["enrich_these"]), 1)
        self.assertTrue(any(f.startswith("needs_fit_check:") for f in short["enrich_these"][0]["flags"]))

    def test_best_people_per_company_whatever_the_input_order(self):
        self.cfg["dedupe"]["max_contacts_per_account"] = 2
        self.cfg["dmu"]["approach_first"] = "champion"
        self.save_cfg()
        intern = candidate(contact_name="Nour", title="Operations Intern", dmu_role="user",
                           email="n@acme-logistics.test", linkedin_url="linkedin.com/in/n")
        champ = candidate(contact_name="Youssef", title="Fleet Manager", dmu_role="champion",
                          email="y@acme-logistics.test", linkedin_url="linkedin.com/in/y", signals=[])
        champ2 = candidate(contact_name="Hoda", title="Dispatch Lead", dmu_role="champion",
                           email="h@acme-logistics.test", linkedin_url="linkedin.com/in/h", signals=[])
        buyer = candidate(contact_name="Dina", signals=[])
        result = self.pipeline([intern, champ2, champ, buyer])
        self.assertEqual(sorted(l["contact_name"] for l in result["deliver"]), ["Dina", "Hoda"])
        reasons = {d["contact_name"]: d["reason"].split(":")[0] for d in result["dropped"]}
        self.assertEqual(reasons, {"Nour": "disqualified", "Youssef": "account_cap"})

    def test_precheck_says_who_is_worth_a_credit_and_writes_nothing(self):
        self.exclusions([{"type": "dnc", "email": "hany@acme-logistics.test"}])
        bare = dict(email="", email_status="")
        people = [candidate(contact_name="Hany Mahmoud", linkedin_url="linkedin.com/in/hm", **bare),
                  candidate(contact_name="Dina", linkedin_url="linkedin.com/in/d", **bare),
                  candidate(company="Weak", domain="weak.test", contact_name="W", linkedin_url="",
                            signals=[], fit={"industry": True, "geography": True, "company_size": True},
                            **bare)]
        self.cfg["scoring"]["tiers"]["warm"]["min_score"] = 60
        self.save_cfg()
        path = self.write_json("people.json", people)
        before = sorted(os.listdir(self.ws))
        out = json.loads(run("precheck", "-w", self.ws, "--in", path, "--date", "2026-03-10")[1])
        self.assertEqual([p["contact_name"] for p in out["reveal_in_this_order"]], ["Dina"])
        why = {d["contact_name"]: d["reason"].split(":")[0] for d in out["do_not_reveal"]}
        self.assertEqual(why, {"Hany Mahmoud": "excluded_dnc_probable", "W": "cannot_reach_warm"})
        self.assertEqual(sorted(os.listdir(self.ws)), before)

    def test_only_a_labelled_direct_line_makes_a_lead_reachable(self):
        base = dict(email="", email_status="", phone="+966 50 000 0002")
        untyped = sdr.score_candidate(self.cfg, candidate(**base), DAY)
        self.assertEqual(untyped["tier"], "warm")
        self.assertIn("phone_type_unknown_not_counted_as_direct", untyped["flags"])
        self.assertEqual(sdr.score_candidate(self.cfg, candidate(phone_type="mobile", **base), DAY)["tier"],
                         "hot")
        doubt = sdr.score_candidate(self.cfg, candidate(contact_unconfirmed=True), DAY)
        self.assertEqual(doubt["tier"], "warm")
        self.assertIn("not_hot_because:contact_unconfirmed", doubt["flags"])

    def test_older_ledger_is_upgraded_and_commit_can_be_repeated(self):
        old_fields = [f for f in sdr.LEDGER_FIELDS if f != "opener"]
        with open(os.path.join(self.ws, "ledger.csv"), "w", encoding="utf-8", newline="") as fh:
            writer = csv.DictWriter(fh, fieldnames=old_fields)
            writer.writeheader()
            writer.writerow({"date": "2026-03-03", "lead_id": "old1", "tier": "warm", "company": "Old Co",
                             "domain": "old.test", "contact_name": "Old Lead", "why_now": "kept"})
        result = self.pipeline([candidate()])
        result["deliver"][0].update(crm_status="synced", opener="Hello", handoff_note="Careful: see flag")
        result.update(credits_used={"hunter": 5}, balances={"hunter": 35})
        path = self.write_json("result.json", result)
        for _ in range(2):
            run("commit", "-w", self.ws, "--in", path, "--date", "2026-03-10")
        ledger = sdr.load_ledger(self.ws)
        self.assertEqual([(r["contact_name"], r["why_now"] != "", r.get("opener")) for r in ledger],
                         [("Old Lead", True, ""), ("Sara Hassan", True, "Hello")])
        self.assertEqual(sdr.compute_quota(self.cfg, ledger, DAY)["tiers"]["hot"]["delivered_today"], 1)
        _, report = run("report", "-w", self.ws, "--date", "2026-03-10")
        self.assertIn("hunter (5 used, 35 left)", report)
        self.assertIn("### Omar: 1 Hot, 0 Warm", report)
        self.assertIn("- Note: Careful: see flag", report)
        self.assertIn("sara@acme-logistics.test (verified) |", report)

    def test_precheck_says_which_field_would_change_the_tier(self):
        bare = dict(email="", email_status="")
        people = [candidate(contact_name="Email Is Enough", **bare),                       # 53+15 -> 80 with email
                  candidate(contact_name="Needs Phone", company="B", domain="b.test",
                            linkedin_url="linkedin.com/in/np", signals=[
                                {"type": "expansion", "date": "2026-03-01", "source_url": "https://x.test/n"}],
                            fit={"industry": True, "company_size": True, "geography": True,
                                 "business_model": True}, **bare),
                  candidate(contact_name="No Route", company="C", domain="c.test", linkedin_url="",
                            signals=[], **bare)]
        out = json.loads(run("precheck", "-w", self.ws, "--in", self.write_json("p.json", people),
                             "--date", "2026-03-10")[1])
        got = {p["contact_name"]: p["lookup"] for p in out["reveal_in_this_order"]}
        self.assertEqual(got["Email Is Enough"], "could become Hot with a verified email")
        self.assertEqual(got["No Route"], "would become Warm with an email")
        self.assertIn("only with a direct phone", got["Needs Phone"])
        # the order is the order of delivery: who could be Hot, then by the score an email would give
        self.assertEqual([p["contact_name"] for p in out["reveal_in_this_order"]],
                         ["Email Is Enough", "Needs Phone", "No Route"])
        self.assertTrue(all("lookup" not in d for d in out["do_not_reveal"]))

    def test_id_does_not_change_when_contact_details_are_added(self):
        bare = candidate(email="", email_status="", linkedin_url="")
        self.assertEqual(sdr.lead_id(bare), sdr.lead_id(candidate()))

    def test_rewording_after_commit_reaches_every_store(self):
        self.cfg["crm"]["system"] = ""
        self.save_cfg()
        result = self.pipeline([candidate()])
        result["deliver"][0].update(opener="First", handoff_note="Line one\nLine two")
        path = self.write_json("result.json", result)
        run("commit", "-w", self.ws, "--in", path, "--date", "2026-03-10")
        sheet = os.path.join(self.ws, "lead-sheet.csv")
        rows = sdr.read_csv(sheet)
        rows[0]["rep_notes"] = "called, no answer"
        with open(sheet, "w", encoding="utf-8", newline="") as fh:
            writer = csv.DictWriter(fh, fieldnames=sdr.SHEET_FIELDS)
            writer.writeheader()
            writer.writerows(rows)
        result["deliver"][0].update(opener="Second", handoff_note="Better line one\nLine two")
        path = self.write_json("result.json", result)
        out = json.loads(run("commit", "-w", self.ws, "--in", path, "--date", "2026-03-10")[1])
        self.assertEqual((out["committed"], out["wording_updated"]), (0, True))
        row = sdr.read_csv(sheet)[0]
        self.assertEqual((row["opener"], row["rep_notes"]), ("Second", "called, no answer"))
        self.assertTrue(row["handoff_note"].startswith("Better line one"))
        self.assertEqual(sdr.load_ledger(self.ws)[0]["opener"], "Second")
        report = run("report", "-w", self.ws, "--date", "2026-03-10")[1]
        self.assertIn("  > Better line one", report)
        self.assertEqual(len(sdr.load_ledger(self.ws)), 1)

    def test_title_keywords_catch_variants_but_not_lookalikes(self):
        self.cfg["dmu"]["exclude_title_keywords"] = ["intern", "assistant", "freelance", "مستشار", "طالب",
                                                     "sales engineer"]
        self.cfg["dmu"]["keep_title_phrases"] = ["assistant general manager", "مساعد المدير العام"]
        caught = {"المستشار المالي": "مستشار", "مستشارة موارد بشرية": "مستشار", "طالبة تدريب": "طالب",
                  "Freelancer HR Advisor": "freelance", "Interns Coordinator": "intern",
                  "Sales Engineers": "sales engineer", "Executive Assistant": "assistant"}
        for title, word in caught.items():
            self.assertEqual(sdr.title_is_excluded(self.cfg, title), word, title)
        for title in ("International Sales Manager", "Internal Audit Director",
                      "Assistant General Manager", "مساعد المدير العام", "Chief Operating Officer"):
            self.assertEqual(sdr.title_is_excluded(self.cfg, title), "", title)

    def test_soft_exclusion_caps_at_warm_and_hard_disqualifies(self):
        self.cfg["anti_icp"] = {"hard": ["reseller"], "soft": ["government_entity"]}
        self.save_cfg()
        plain = sdr.score_candidate(self.cfg, candidate(), sdr.parse_date("2026-03-10"))
        soft = sdr.score_candidate(self.cfg, candidate(anti_icp=["government_entity"]),
                                   sdr.parse_date("2026-03-10"))
        hard = sdr.score_candidate(self.cfg, candidate(anti_icp=["reseller"]), sdr.parse_date("2026-03-10"))
        typo = sdr.score_candidate(self.cfg, candidate(anti_icp=["goverment"]), sdr.parse_date("2026-03-10"))
        self.assertEqual((plain["tier"], soft["tier"], hard["tier"], typo["tier"]),
                         ("hot", "warm", "disqualified", "disqualified"))
        self.assertEqual(soft["score"], plain["score"])
        self.assertIn("soft_exclusion:government_entity", soft["flags"])
        self.assertIn("not_hot_because:soft_exclusion", soft["flags"])
        self.assertIn("anti_icp_rule_not_in_config:goverment", typo["flags"])

    def test_template_config_has_no_simulate_findings(self):
        ws = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, ws, True)
        run("init", "-w", ws)
        out = json.loads(run("simulate", "-w", ws, "--date", "2026-03-10")[1])
        self.assertEqual(out["findings"], [])
        self.assertTrue(out["expect"])

    def test_validate_ignores_template_instructions_and_refuses_scheduled_temp_folder(self):
        ws = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, ws, True)
        run("init", "-w", ws)
        out = json.loads(run("validate", "-w", ws)[1])
        self.assertFalse(any("OPEN:" in w for w in out["warnings"]))
        self.cfg["storage"] = {"workspace_location": "/tmp/somewhere/ws"}
        self.cfg["setup"]["steps"]["schedule"] = True
        self.cfg["anti_icp"] = {"hard": ["x"], "soft": ["X"]}
        self.save_cfg()
        out = json.loads(run("validate", "-w", self.ws)[1])
        self.assertTrue(any("temporary" in e for e in out["errors"]))
        self.assertTrue(any("both hard and soft" in e for e in out["errors"]))

    def test_near_miss_says_why(self):
        self.cfg["scoring"]["tiers"]["hot"]["min_score"] = 90
        self.save_cfg()
        lead = sdr.score_candidate(self.cfg, candidate(), DAY)
        self.assertEqual((lead["tier"], lead["score"]), ("warm", 85))
        self.assertEqual(lead["flags"], ["not_hot_because:score_85_of_90"])

    def test_verifier_words_and_switchboard(self):
        self.assertEqual(sdr.score_candidate(self.cfg, candidate(email_status="Valid"), DAY)["tier"], "hot")
        risky = sdr.score_candidate(self.cfg, candidate(email_status="catch-all"), DAY)
        self.assertEqual(risky["email_status"], "accept_all")
        gone = sdr.score_candidate(self.cfg, candidate(email_status="invalid"), DAY)
        self.assertIn("invalid_email_ignored", gone["flags"])
        desk = sdr.score_candidate(self.cfg, candidate(email="", email_status="", phone="+20 2 5550000",
                                                       phone_type="switchboard"), DAY)
        self.assertEqual(desk["tier"], "warm")
        self.assertIn("switchboard_phone_not_counted", desk["flags"])

    def test_routing_understands_country_spellings(self):
        self.cfg["team"][0]["segments"]["countries"] = ["Egypt"]
        self.cfg["team"][1]["segments"]["countries"] = ["Saudi Arabia"]
        self.cfg["routing"]["fallback_owner"] = "Omar"
        leads = [dict(candidate(country="KSA"), tier="warm", score=60),
                 dict(candidate(company="B", domain="b.test", country="السعودية"), tier="warm", score=59),
                 dict(candidate(company="C", domain="c.test", country="EG", routing_country="Saudi"),
                      tier="warm", score=58),
                 dict(candidate(company="D", domain="d.test", country="مصر"), tier="warm", score=57)]
        owners = [l["owner"] for l in sdr.assign(self.cfg, [], [dict(l) for l in leads], DAY)]
        self.assertEqual(owners, ["Laila", "Laila", "Omar", "Omar"])  # routed by where the contact sits
        self.cfg["routing"]["route_by"] = "trigger_country"
        owners = [l["owner"] for l in sdr.assign(self.cfg, [], leads, DAY)]
        self.assertEqual(owners, ["Laila", "Laila", "Laila", "Omar"])

    def test_task_due_skips_the_weekend(self):
        self.cfg["crm"]["task_due_days"] = {"hot": 0, "warm": 3}
        leads = [dict(candidate(), tier="warm", score=60)]
        # Tuesday 10 March + 3 working days (Sun-Thu week) = Sunday 15 March
        self.assertEqual(sdr.assign(self.cfg, [], leads, DAY)[0]["task_due"], "2026-03-15")

    def test_first_month_is_prorated(self):
        self.cfg["goals"]["monthly"] = {"hot": 23, "warm": 46}
        self.cfg["goals"]["start_date"] = "2026-03-29"
        quota = sdr.compute_quota(self.cfg, [], dt.date(2026, 3, 29))
        self.assertEqual(quota["tiers"]["hot"]["monthly_goal"], 3)  # 3 of 23 working days left
        self.assertEqual(quota["tiers"]["hot"]["target_today"], 1)
        self.assertEqual(quota["tiers"]["hot"]["pace"], "on_track")
        april = sdr.compute_quota(self.cfg, [], dt.date(2026, 4, 1))
        self.assertEqual(april["tiers"]["hot"]["monthly_goal"], 23)

    def test_validate_knows_setup_is_not_finished(self):
        self.cfg["storage"]["workspace_location"] = "/home/someone/ai-sdr"
        self.cfg["setup"] = {"steps": {k: False for k in sdr.SETUP_STEPS},
                             "open_items": ["tools: connect an email finder"]}
        self.cfg["tools"]["company_search"] = []
        self.save_cfg()
        code, out = run("validate", "-w", self.ws)
        report = json.loads(out)
        self.assertEqual(code, 0)
        self.assertFalse(report["ready_for_daily_run"])
        self.assertEqual(report["setup_incomplete"][0], "brief")
        self.assertTrue(any("nowhere to look" in w for w in report["warnings"]))
        # every flag true is still not ready while there is nowhere to look
        for step in self.cfg["setup"]["steps"]:
            self.cfg["setup"]["steps"][step] = step != "schedule"
        self.save_cfg()
        report = json.loads(run("validate", "-w", self.ws)[1])
        self.assertFalse(report["ready_for_daily_run"])
        self.assertIn("nowhere to look", report["not_ready_because"][0])
        self.assertEqual(report["open_items"], ["tools: connect an email finder"])
        code, _, err = run("commit", "-w", self.ws, "--in", self.write_json("r.json", {"deliver": []}),
                           full=True)
        self.assertEqual(code, 2)
        self.assertIn("not ready", err)
        self.cfg["tools"]["company_search"] = ["web search"]
        self.save_cfg()
        report = json.loads(run("validate", "-w", self.ws)[1])
        self.assertTrue(report["ready_for_daily_run"])
        self.assertEqual(report["setup_incomplete"], ["schedule"])
        self.assertEqual(len(report["open_items"]), 1)

    def test_validate_catches_what_a_person_would_miss(self):
        self.cfg["locale"]["language"] = "Klingon"
        self.cfg["storage"]["workspace_location"] = "/tmp/session/scratchpad/ws"
        self.cfg["dmu"]["exclude_title_keywords"] = ["intern", "trainee"]
        self.save_cfg()
        path = os.path.join(self.ws, "icp.md")
        text = open(path, encoding="utf-8").read().replace(
            "Title keywords to exclude (interns, students, assistants, consultants...): TODO",
            "Title keywords to exclude (interns, students, assistants, consultants...): intern, consultant")
        open(path, "w", encoding="utf-8").write(text + "\n- Pricing model: OPEN: asked, not answered\n")
        with open(os.path.join(self.ws, "ledger.csv"), "w", encoding="utf-8") as fh:
            fh.write("name,company\nx,y\n")
        code, out = run("validate", "-w", self.ws)
        report = json.loads(out)
        text = " | ".join(report["warnings"])
        for needle in ("not recognised", "temporary folder", "['consultant']", "['trainee']", "marked OPEN:"):
            self.assertIn(needle, text)
        self.assertEqual(code, 1)
        self.assertTrue(any("not a ledger" in e for e in report["errors"]))

    def test_report_language(self):
        self.assertEqual([sdr.language_key(v) for v in
                          ("", "en", "English", "ar-EG", "Egyptian Arabic", "عربي مصري", "ar", "ar-SA",
                           "Gulf Arabic", "Klingon")],
                         ["en", "en", "en", "ar", "ar", "ar", "ar_std", "ar_std", "ar_std", None])
        self.assertEqual(set(sdr.LABELS["en"]), set(sdr.LABELS["ar"]))

    def test_simulate_finds_cliff_edges_and_writes_nothing(self):
        before = sorted(os.listdir(self.ws))
        out = json.loads(run("simulate", "-w", self.ws, "--date", "2026-03-10")[1])
        self.assertEqual(out["cases"][0]["tier"], "hot")
        self.assertIn("findings", out)
        self.assertTrue(out["expect"])
        self.cfg["scoring"]["timing"]["signals"]["weak_one"] = {"points": 5, "window_days": 30}
        self.save_cfg()
        out = json.loads(run("simulate", "-w", self.ws, "--date", "2026-03-10")[1])
        self.assertTrue(any("only when a direct phone" in f and "weak_one" in f for f in out["findings"]))
        self.cfg["scoring"]["timing"]["signals"]["weak_one"]["points"] = 2
        self.save_cfg()
        out = json.loads(run("simulate", "-w", self.ws, "--date", "2026-03-10")[1])
        self.assertTrue(any("alone cannot make" in f and "weak_one" in f for f in out["findings"]))
        self.assertEqual(sorted(os.listdir(self.ws)), before)

    def test_simulate_tries_every_contact_route_and_signal_pairs(self):
        # the pilot's model: one strong intent signal, weaker triggers
        self.cfg["scoring"]["timing"]["signals"] = {
            "hiring": {"points": 25, "window_days": 30}, "funding": {"points": 9, "window_days": 90},
            "expansion": {"points": 9, "window_days": 90}}
        self.save_cfg()
        out = json.loads(run("simulate", "-w", self.ws, "--date", "2026-03-10")[1])
        # 50 + 9 + 12 is Warm, but 50 + 9 + 20 is Hot: the user must hear that before approving
        hidden = [f for f in out["findings"] if "only when a direct phone" in f]
        self.assertTrue(hidden and "funding" in hidden[0] and "expansion" in hidden[0])
        self.assertTrue(any("alone makes" in e and "hiring" in e for e in out["expect"]))
        self.assertTrue(any("add up to Hot together" in e for e in out["expect"]))
        self.cfg["scoring"]["tiers"]["hot"]["requires_signal_types"] = ["hiring"]
        self.save_cfg()
        out = json.loads(run("simulate", "-w", self.ws, "--date", "2026-03-10")[1])
        self.assertEqual(out["findings"], [])
        self.assertTrue(any("never Hot" in e and "funding" in e for e in out["expect"]))
        self.assertFalse(any("add up to Hot" in e for e in out["expect"]))
        # "an intent signal, or two triggers together"
        self.cfg["scoring"]["tiers"]["hot"]["or_signal_count"] = 2
        self.save_cfg()
        out = json.loads(run("simulate", "-w", self.ws, "--date", "2026-03-10")[1])
        self.assertEqual(out["findings"], [])
        self.assertTrue(any("or 2 different fresh signals together" in e for e in out["expect"]))
        self.assertTrue(any("add up to Hot together" in e for e in out["expect"]))

    def test_hot_can_require_a_named_signal(self):
        both_routes = dict(phone="+966500000001", phone_type="mobile")
        trigger_only = candidate(**both_routes)  # funding, verified email, direct phone, LinkedIn
        self.assertEqual(sdr.score_candidate(self.cfg, trigger_only, DAY)["tier"], "hot")
        self.cfg["scoring"]["tiers"]["hot"]["requires_signal_types"] = ["Inbound_Interest"]
        out = sdr.score_candidate(self.cfg, trigger_only, DAY)
        self.assertEqual(out["tier"], "warm")
        self.assertIn("not_hot_because:needs_signal:inbound_interest", out["flags"])
        intent = candidate(signals=[{"type": "inbound_interest", "date": "2026-03-09",
                                     "source_url": "https://crm.test/form/1"}], **both_routes)
        self.assertEqual(sdr.score_candidate(self.cfg, intent, DAY)["tier"], "hot")
        unsourced = candidate(signals=[{"type": "inbound_interest", "date": "2026-03-09"}] +
                              candidate()["signals"], **both_routes)
        self.assertEqual(sdr.score_candidate(self.cfg, unsourced, DAY)["tier"], "warm")
        # two different fresh triggers together can stand in for the named signal, if the rule says so
        two = candidate(signals=candidate()["signals"] + [
            {"type": "expansion", "date": "2026-03-05", "source_url": "https://news.test/b"}], **both_routes)
        self.assertEqual(sdr.score_candidate(self.cfg, two, DAY)["tier"], "warm")
        self.cfg["scoring"]["tiers"]["hot"]["or_signal_count"] = 2
        self.assertEqual(sdr.score_candidate(self.cfg, two, DAY)["tier"], "hot")
        one = sdr.score_candidate(self.cfg, trigger_only, DAY)
        self.assertEqual(one["tier"], "warm")
        self.assertIn("not_hot_because:needs_signal:inbound_interest_or_2_fresh_signals", one["flags"])
        self.cfg["scoring"]["tiers"]["hot"]["requires_signal_types"] = ["no_such_signal"]
        self.save_cfg()
        code, text = run("validate", "-w", self.ws)
        self.assertEqual(code, 1)
        self.assertTrue(any("nothing can be Hot" in e for e in json.loads(text)["errors"]))

    def test_precheck_pays_first_for_the_people_a_rep_gets_today(self):
        self.cfg["goals"]["monthly"] = {"hot": 0, "warm": 23}   # one Warm a day in March 2026
        self.cfg["goals"]["max_daily_multiplier"] = 1.0
        self.cfg["scoring"]["timing"]["signals"]["funding"]["points"] = 9
        self.save_cfg()
        bare = dict(email="", email_status="")
        quiet = dict(signals=[], **bare)
        people = [candidate(company="Quiet One", domain="q1.test", contact_name="Q One",
                            linkedin_url="", **quiet),
                  candidate(company="Quiet Two", domain="q2.test", contact_name="Q Two",
                            linkedin_url="", **quiet),
                  candidate(company="Raised", domain="raised.test", contact_name="Has Trigger",
                            linkedin_url="linkedin.com/in/ht", **bare)]
        path = self.write_json("people.json", people)
        out = json.loads(run("precheck", "-w", self.ws, "--in", path, "--date", "2026-03-10")[1])
        rows = out["reveal_in_this_order"]
        # the company with a trigger is delivered first, so its lookup comes first and is the only one due
        self.assertEqual([(r["contact_name"], r["needed_today"]) for r in rows],
                         [("Has Trigger", True), ("Q One", False), ("Q Two", False)])
        self.assertEqual(out["today"]["lookups_needed_today"], 1)
        self.assertGreater(rows[0]["score_if_email"], rows[1]["score_if_email"])
        # an extra batch the user asked for: everyone who can be delivered is needed
        out = json.loads(run("precheck", "-w", self.ws, "--in", path, "--date", "2026-03-10",
                             "--ignore-quota")[1])
        self.assertTrue(all(r["needed_today"] for r in out["reveal_in_this_order"]))
        # a lead held from an earlier run fills today's place: nothing is due
        held = candidate(company="Held", domain="held.test", contact_name="Held Lead",
                         linkedin_url="linkedin.com/in/held", phone="+20 2 0000 0000",
                         contact_unconfirmed=True)  # Warm at most
        self.write_json("backlog.json", [held])
        out = json.loads(run("precheck", "-w", self.ws, "--in", path, "--date", "2026-03-10")[1])
        self.assertEqual(out["today"]["places_filled_from_backlog"], 1)
        self.assertEqual(out["today"]["lookups_needed_today"], 0)
        self.assertNotIn("Held Lead", [r["contact_name"] for r in out["reveal_in_this_order"]])
        self.assertIn("pay for nobody", out["note"])

    def test_people_nobody_looked_up_wait_instead_of_being_shelved(self):
        quiet = dict(signals=[], email="", email_status="", linkedin_url="")
        unpaid = candidate(company="Unpaid", domain="unpaid.test", contact_name="Not Looked Up", **quiet)
        tried = candidate(company="Tried", domain="tried.test", contact_name="Finder Found Nothing",
                          **dict(quiet, email_status="not_found"))
        result = self.pipeline([unpaid, tried])
        self.assertEqual([w["contact_name"] for w in result["waiting"]], ["Not Looked Up"])
        self.assertEqual([n["contact_name"] for n in result["nurture"]], ["Finder Found Nothing"])
        out = json.loads(run("commit", "-w", self.ws, "--in", os.path.join(self.ws, "result.json"),
                             "--date", "2026-03-10")[1])
        self.assertEqual((out["waiting_for_lookup"], out["held_for_next_run"], out["nurture_recorded"]),
                         (1, 0, 1))
        self.assertEqual([r["contact_name"] for r in sdr.load_ledger(self.ws)], ["Finder Found Nothing"])
        _, report = run("report", "-w", self.ws, "--date", "2026-03-10")
        self.assertIn("Waiting for a contact lookup", report)
        self.assertNotIn("qualified leads are queued", report)
        # next day: the company is not researched from scratch, and precheck offers the person first
        short = json.loads(run("shortlist", "-w", self.ws, "--date", "2026-03-11", "--in",
                               self.write_json("raw.json", [company(company="Unpaid", domain="unpaid.test")]))[1])
        self.assertEqual(short["dropped"], [])
        pre = json.loads(run("precheck", "-w", self.ws, "--date", "2026-03-11", "--in",
                             self.write_json("none.json", []))[1])
        self.assertEqual([(p["contact_name"], p.get("held_from_earlier_run"))
                          for p in pre["reveal_in_this_order"]], [("Not Looked Up", True)])
        # the email is found: the person is delivered, and the wait ends
        found = dict(unpaid, email="n.l@unpaid.test", email_status="valid")
        result = self.pipeline([found], "2026-03-11")
        self.assertEqual([d["contact_name"] for d in result["deliver"]], ["Not Looked Up"])
        self.assertNotIn("waiting_since", result["deliver"][0])
        # a colleague of someone who qualifies does not wait when the company has no place left
        self.cfg["dedupe"]["max_contacts_per_account"] = 1
        self.save_cfg()
        boss = candidate(company="Two", domain="two.test", contact_name="Has Email", signals=[],
                         email="h.e@two.test")
        peer = candidate(company="Two", domain="two.test", contact_name="No Email Yet", **quiet)
        result = self.pipeline([peer, boss], "2026-03-12", "--no-backlog")
        self.assertEqual(([d["contact_name"] for d in result["deliver"]], result["waiting"],
                          [n["contact_name"] for n in result["nurture"]]),
                         (["Has Email"], [], ["No Email Yet"]))
        self.assertTrue(all("_slots" not in x for k in ("deliver", "waiting", "nurture") for x in result[k]))
        # nobody looks them up for longer than the nurture window: recorded as nurture after all
        self.write_json("backlog.json", [dict(unpaid, waiting_since="2026-01-01")])
        result = self.pipeline([], "2026-03-11")
        self.assertEqual((len(result["waiting"]), len(result["nurture"])), (0, 1))

    def test_a_nurture_lead_that_later_qualifies_is_delivered_and_recorded(self):
        bare = candidate(signals=[], email="", email_status="not_found", linkedin_url="")
        self.pipeline([bare], "2026-03-09")
        run("commit", "-w", self.ws, "--in", os.path.join(self.ws, "result.json"), "--date", "2026-03-09")
        self.assertEqual([r["tier"] for r in sdr.load_ledger(self.ws)], ["nurture"])
        result = self.pipeline([dict(bare, email="sara@acme-logistics.test", email_status="valid")])
        self.assertEqual([d["tier"] for d in result["deliver"]], ["warm"])
        result["deliver"][0].update(crm_status="synced", why_now="x", opener="y", handoff_note="z")
        path = self.write_json("result.json", result)
        for _ in range(2):
            out = json.loads(run("commit", "-w", self.ws, "--in", path, "--date", "2026-03-10")[1])
        self.assertEqual([r["tier"] for r in sdr.load_ledger(self.ws)], ["nurture", "warm"])
        self.assertEqual(sdr.compute_quota(self.cfg, sdr.load_ledger(self.ws), DAY)["tiers"]["warm"]
                         ["delivered_today"], 1)
        # still nurture a day later: no second nurture row inside the recheck window
        again = candidate(company="Still", domain="still.test", contact_name="Still Nurture",
                          signals=[], email="", email_status="not_found", linkedin_url="")
        for date in ("2026-03-09", "2026-03-10"):
            self.write_json("r.json", {"deliver": [], "held": [], "nurture": [dict(again, tier="nurture")]})
            run("commit", "-w", self.ws, "--in", os.path.join(self.ws, "r.json"), "--date", date)
        self.assertEqual([r["contact_name"] for r in sdr.load_ledger(self.ws)].count("Still Nurture"), 1)

    def test_email_on_an_excluded_companys_domain_is_stopped(self):
        self.exclusions([{"type": "client", "company": "Big Client", "domain": "bigclient.test"}])
        lead = candidate(company="Prospect", domain="prospect.test", email="sara@bigclient.test")
        _, dropped = sdr.dedupe(self.cfg, self.ws, [lead], DAY)
        self.assertTrue(dropped and dropped[0]["reason"].startswith("excluded_client"))
        self.assertIn("bigclient.test", dropped[0]["reason"])
        ok = candidate(company="Prospect", domain="prospect.test", email="sara@other.test")
        self.assertEqual(sdr.dedupe(self.cfg, self.ws, [ok], DAY)[1], [])

    def test_accept_all_beats_valid_and_a_shared_mailbox_is_no_route(self):
        both = candidate(email_status="valid", accept_all=True)
        out = sdr.score_candidate(self.cfg, both, DAY)
        self.assertEqual((out["email_status"], out["tier"]), ("accept_all", "warm"))
        self.assertIn("not_hot_because:no_verified_contact", out["flags"])
        shared = candidate(email="info@acme-logistics.test", linkedin_url="", signals=[])
        out = sdr.score_candidate(self.cfg, shared, DAY)
        self.assertEqual((out["tier"], out["breakdown"]["reach"]), ("nurture", 0))
        self.assertIn("generic_mailbox_not_counted_as_verified", out["flags"])

    def test_with_a_crm_only_a_confirmed_write_is_a_delivery(self):
        result = self.pipeline([candidate(), candidate(company="B Co", domain="b.test",
                                                       contact_name="B Person", email="b@b.test",
                                                       linkedin_url="linkedin.com/in/b")])
        self.assertEqual({d["crm_status"] for d in result["deliver"]}, {"pending"})
        result["deliver"][0].update(crm_status="synced", crm_id="901")
        path = self.write_json("result.json", result)
        out = json.loads(run("commit", "-w", self.ws, "--in", path, "--date", "2026-03-10")[1])
        self.assertEqual((out["committed"], out["crm_writes_not_confirmed"]), (1, 1))
        self.assertIn("not recorded as delivered", out["warning"])
        self.assertEqual(len(sdr.load_ledger(self.ws)), 1)
        self.assertEqual(len(sdr.load_backlog(self.ws)), 1)  # offered again on the next run

    def test_rerunning_pipeline_keeps_the_wording_already_written(self):
        result = self.pipeline([candidate()])
        result["deliver"][0].update(why_now="Raised on 1 March.", opener="Hello", handoff_note="Note")
        self.write_json("result.json", result)
        again = self.pipeline([candidate()])
        self.assertEqual([again["deliver"][0][k] for k in ("why_now", "opener", "handoff_note")],
                         ["Raised on 1 March.", "Hello", "Note"])

    def test_a_rejection_does_not_outlive_the_rules_that_made_it(self):
        firm = company(company="Small Co", domain="small.test",
                       fit={"industry": False, "company_size": True, "geography": True})
        self.assertEqual(self.shortlist([firm])["summary"]["drop_reasons"], {"failed_must_have": 1})
        again = self.shortlist([firm], "2026-03-11")
        self.assertEqual(again["summary"]["drop_reasons"], {"recently_rejected": 1})
        for crit in self.cfg["scoring"]["fit"]["criteria"]:
            if crit["id"] == "industry":
                crit["must_have"] = False        # the ICP changed: industry is no longer required
        self.save_cfg()
        after = self.shortlist([firm], "2026-03-12")
        self.assertNotIn("recently_rejected", after["summary"]["drop_reasons"])

    def test_nothing_is_due_before_the_start_date_and_second_runs_add_up(self):
        self.cfg["goals"]["start_date"] = "2026-04-05"
        quota = sdr.compute_quota(self.cfg, [], DAY)
        self.assertEqual(quota["target_today_total"], 0)
        self.assertEqual(quota["tiers"]["warm"]["pace"], "on_track")
        self.assertIn("nothing is due before it", quota["note"])
        self.cfg["goals"]["start_date"] = "2026-01-01"
        for i, name in enumerate(("One", "Two")):
            lead = candidate(company=name, domain=f"{name.lower()}.test", contact_name=f"P {name}",
                             email=f"p@{name.lower()}.test", linkedin_url=f"linkedin.com/in/p{i}")
            result = self.pipeline([lead], "2026-03-10", "--ignore-quota")
            result["deliver"][0].update(crm_status="synced", crm_id=str(i))
            run("commit", "-w", self.ws, "--in", self.write_json("result.json", result),
                "--date", "2026-03-10")
        self.assertEqual(sdr.load_state(self.ws, "runs.json")["2026-03-10"]["scored"], 2)

    def test_validate_points_at_the_pilot_and_at_uncapped_tools(self):
        self.cfg["setup"]["steps"].update(pilot=False, schedule=False)
        self.cfg["tools"].update(email_finder=["finder"], signals=["page reader"])
        self.cfg["budget"]["daily_credit_caps"] = {"finder": 10}
        self.cfg["locale"]["timezone"] = "Africa/Kairo"
        self.save_cfg()
        out = json.loads(run("validate", "-w", self.ws)[1])
        self.assertIn("Run the supervised pilot now", out["next"])
        warned = " | ".join(out["warnings"])
        self.assertIn("'page reader'", warned)
        self.assertNotIn("'finder'", warned.split("budget.daily_credit_caps:")[1].split(".")[0])
        self.assertIn("Africa/Kairo", warned)
        self.cfg["budget"]["free_tools"] = ["page reader", "web search"]
        self.cfg["setup"]["steps"].update(pilot=True, schedule=True)
        self.save_cfg()
        warned = " | ".join(json.loads(run("validate", "-w", self.ws)[1])["warnings"])
        self.assertNotIn("no entry in budget.daily_credit_caps", warned)
        self.assertIn("schedule.task_reference is empty", warned)

    def test_first_month_without_a_start_date_counts_from_the_first_run(self):
        self.cfg["goals"]["monthly"] = {"hot": 23, "warm": 46}
        self.cfg["goals"]["start_date"] = ""
        first = sdr.compute_quota(self.cfg, [], dt.date(2026, 3, 29))        # nothing recorded yet
        self.assertEqual(first["tiers"]["hot"]["monthly_goal"], 3)
        self.assertEqual(first["tiers"]["hot"]["pace"], "on_track")
        self.assertIn("today, the first run", first["note"])
        rows = [{"date": "2026-03-29", "tier": "nurture", "lead_id": "n1"}]
        later = sdr.compute_quota(self.cfg, rows, dt.date(2026, 3, 31))
        self.assertEqual(later["tiers"]["hot"]["monthly_goal"], 3)
        self.assertIn("the first recorded run", later["note"])
        april = sdr.compute_quota(self.cfg, rows, dt.date(2026, 4, 1))
        self.assertEqual(april["tiers"]["hot"]["monthly_goal"], 23)
        self.assertNotIn("note", april)

    def test_every_hard_reason_is_reported(self):
        both = company(fit={"industry": True, "company_size": False, "geography": True},
                       anti_icp=["too_small"])
        reason = self.shortlist([both])["dropped"][0]["reason"]
        self.assertIn("anti_icp:too_small", reason)
        self.assertIn("failed_must_have:company_size", reason)

    def test_a_script_fault_is_one_readable_line(self):
        path = self.write_json("odd.json", [{"company": "X", "domain": "x.test", "fit": "yes"}])
        code, out, err = run("pipeline", "-w", self.ws, "--in", path, full=True)
        self.assertEqual(code, 0)  # a record of the wrong shape is flagged, not fatal
        self.assertIn("fit_is_not_an_object_ignored", out)
        original = sdr.compute_quota
        sdr.compute_quota = lambda *a, **k: 1 / 0
        try:
            code, _, err = run("quota", "-w", self.ws, full=True)
        finally:
            sdr.compute_quota = original
        self.assertEqual(code, 3)
        self.assertIn("unexpected ZeroDivisionError in 'quota'", err)
        self.assertNotIn("Traceback", err)

    def test_init_creates_the_lead_sheet_header(self):
        self.assertEqual(sdr.csv_header(os.path.join(self.ws, "lead-sheet.csv")), sdr.SHEET_FIELDS)

    def test_without_a_crm_leads_go_to_a_sheet_with_the_handoff(self):
        self.cfg["crm"]["system"] = ""
        self.cfg["locale"]["language"] = "ar-EG"
        self.save_cfg()
        result = self.pipeline([candidate()])
        lead = result["deliver"][0]
        self.assertEqual(lead["crm_status"], "no_crm")
        lead.update(opener="Saw the Series A news.", handoff_note="Full note for the rep.")
        result.update(credits_used={"hunter": 2}, balances={"hunter": 48})
        path = self.write_json("result.json", result)
        summary = json.loads(run("commit", "-w", self.ws, "--in", path, "--date", "2026-03-10")[1])
        self.assertEqual(summary["lead_sheet"], "lead-sheet.csv")
        sheet = sdr.read_csv(os.path.join(self.ws, "lead-sheet.csv"))
        self.assertEqual((sheet[0]["status"], sheet[0]["handoff_note"], sheet[0]["task_due"]),
                         ("new", "Full note for the rep.", "2026-03-10"))
        self.assertEqual(sdr.load_ledger(self.ws)[0]["score"], "85")

        notes = os.path.join(self.ws, "reports", "2026-03-10.notes.md")
        with open(notes, "w", encoding="utf-8") as fh:
            fh.write("## Needs attention\n\nHot target missed by two.")
        for _ in range(2):  # regenerating the report keeps the agent's notes
            _, report = run("report", "-w", self.ws, "--date", "2026-03-10")
        self.assertIn("تقرير الـ AI SDR اليومي", report)
        self.assertIn("Hot target missed by two.", report)
        self.assertIn("hunter (2 مستخدم, 48 متبقي)", report)
        self.assertIn("Saw the Series A news.", report)


class Hardening(Base):
    """Each test is a fault an adversarial pass over the script reproduced."""

    shortlist, pipeline = FieldLessons.shortlist, FieldLessons.pipeline

    def setUp(self):
        super().setUp()
        self.cfg["crm"]["system"] = ""  # leads land in lead-sheet.csv
        self.save_cfg()

    def commit(self, result, date="2026-03-10"):
        path = self.write_json("result.json", result)
        code, out, err = run("commit", "-w", self.ws, "--in", path, "--date", date, full=True)
        return code, (json.loads(out) if out.strip().startswith("{") else out), err

    def person(self, n, **over):
        base = dict(company=f"Co {n}", domain=f"co{n}.test", contact_name=f"Person {n}",
                    email=f"p@co{n}.test", linkedin_url=f"linkedin.com/in/p{n}")
        return candidate(**dict(base, **over))

    def test_an_exclusion_file_saved_by_a_spreadsheet_still_protects(self):
        path = os.path.join(self.ws, "exclusions.csv")
        with open(path, "w", encoding="utf-8-sig") as fh:
            fh.write("Type;Company Name;Website;Email Address\nclient;Acme;acme-logistics.test;\n")
        self.assertIn("excluded_client", self.pipeline([candidate()])["dropped"][0]["reason"])
        with open(path, "w", encoding="utf-8") as fh:  # no header row: nothing can be read
            fh.write("client,Acme,acme-logistics.test\nclient,Beta,beta.test\n")
        out = json.loads(run("validate", "-w", self.ws)[1])
        self.assertFalse(out["ok"])
        self.assertIn("protect nobody", " ".join(out["errors"]))

    def test_a_clients_subdomain_and_a_dnc_persons_second_address_are_stopped(self):
        self.exclusions([{"type": "client", "company": "Big", "domain": "big.test"},
                         {"type": "DNC", "email": "s.hassan@acme-logistics.test"}])
        sub = candidate(company="Big Egypt", domain="", website="https://careers.big.test/jobs",
                        contact_name="Omar Ali", email="omar@eg.big.test", linkedin_url="")
        alias = candidate()  # Sara Hassan, sara@acme-logistics.test
        other = candidate(contact_name="Mona Adel", email="mona@acme-logistics.test",
                          linkedin_url="linkedin.com/in/mona-adel")
        result = self.pipeline([sub, alias, other])
        reasons = sorted(d["reason"].split(":")[0] for d in result["dropped"])
        self.assertEqual(reasons, ["excluded_client", "excluded_dnc_probable"])
        self.assertEqual([l["contact_name"] for l in result["deliver"]], ["Mona Adel"])

    def test_one_person_is_one_lead_however_the_record_is_written(self):
        first = self.pipeline([candidate(linkedin_url="")], "2026-03-10", "--ignore-quota")
        self.commit(first)
        # next day: same person, found through LinkedIn, the record has no domain and no email
        again = candidate(domain="", email="", email_status="",
                          linkedin_url="https://www.linkedin.com/in/sara-hassan-1")
        result = self.pipeline([again], "2026-03-11", "--ignore-quota")
        self.assertEqual(result["deliver"], [])
        self.assertIn("already_delivered", result["dropped"][0]["reason"])
        # same batch: one mailbox and one profile under two spellings of the name
        twins = [self.person(7, contact_name="Mohamed Ali"), self.person(7, contact_name="Mohammed Ali")]
        result = self.pipeline(twins, "2026-03-11", "--ignore-quota")
        self.assertEqual(len(result["deliver"]), 1)
        self.assertIn("duplicate_in_batch", result["dropped"][-1]["reason"])
        result["deliver"].append(dict(result["deliver"][0], lead_id="other", contact_name="M. Ali"))
        code, out = run("audit", "-w", self.ws, "--in", self.write_json("twice.json", result),
                        "--date", "2026-03-11")
        self.assertIn("appears twice", out)

    def test_a_failed_lookup_is_recorded_for_someone_already_on_file(self):
        self.cfg["dedupe"]["max_contacts_per_account"] = 1
        self.save_cfg()
        weak = self.person(1, email="", email_status="", linkedin_url="", signals=[],
                           fit=dict(candidate()["fit"], pain_evidence=False, business_model=False))
        self.commit(self.pipeline([weak], "2026-03-10", "--ignore-quota"))
        self.assertEqual([r["email_status"] for r in sdr.load_ledger(self.ws)], [""])
        looked = dict(weak, email_status="not_found")
        self.commit(self.pipeline([looked], "2026-03-11", "--ignore-quota"), "2026-03-11")
        self.assertEqual([r["email_status"] for r in sdr.load_ledger(self.ws)], ["", "not_found"])
        third = self.pipeline([looked], "2026-03-12", "--ignore-quota")
        self.assertIn("recently_evaluated", third["dropped"][0]["reason"])

    def test_a_source_must_be_a_link_or_a_tool(self):
        for source in ("n/a", "unknown", "-", "rumour on a forum"):
            lead = candidate(signals=[{"type": "funding", "date": "2026-03-01", "source_url": source}])
            out = sdr.score_candidate(self.cfg, lead, DAY)
            self.assertEqual(out["breakdown"]["timing"], 0, source)
            self.assertIn("signal_source_is_not_a_link_ignored:funding", out["flags"])
        for source in ("https://news.test/a", "news.test/a?id=3", "tool:lusha"):
            lead = candidate(signals=[{"type": "funding", "date": "2026-03-01", "source_url": source}])
            self.assertGreater(sdr.score_candidate(self.cfg, lead, DAY)["breakdown"]["timing"], 0, source)

    def test_an_interrupted_commit_is_completed_by_running_it_again(self):
        result = self.pipeline([self.person(1), self.person(2)], "2026-03-10", "--ignore-quota")
        ledger = [sdr.ledger_row(l, DAY) for l in result["deliver"]]
        sdr.append_csv(os.path.join(self.ws, "ledger.csv"), sdr.LEDGER_FIELDS, ledger)  # then it died
        code, out, _ = self.commit(result)
        self.assertEqual((code, out["committed"]), (0, 0))
        sheet = sdr.read_csv(os.path.join(self.ws, "lead-sheet.csv"))
        self.assertEqual(sorted(r["contact_name"] for r in sheet), ["Person 1", "Person 2"])
        self.commit(result)
        self.assertEqual(len(sdr.read_csv(os.path.join(self.ws, "lead-sheet.csv"))), 2)

    def test_a_lead_sheet_resaved_by_a_spreadsheet_keeps_the_reps_notes(self):
        self.commit(self.pipeline([self.person(1)], "2026-03-10", "--ignore-quota"))
        path = os.path.join(self.ws, "lead-sheet.csv")
        rows = sdr.read_csv(path)
        rows[0].update(rep_notes="called, call back Sunday", outcome="Meeting booked")
        with open(path, "w", encoding="utf-8-sig", newline="") as fh:
            writer = csv.DictWriter(fh, fieldnames=sdr.csv_header(path) or list(rows[0]), delimiter=";")
            writer.writeheader()
            writer.writerows(rows)
        with open(path, "ab") as fh:  # and one cell typed in a legacy Arabic code page
            fh.write("x;y;z;اتصلت".encode("cp1256") + b"\n")
        code, out, err = self.commit(self.pipeline([self.person(2)], "2026-03-11", "--ignore-quota"),
                                     "2026-03-11")
        self.assertEqual((code, out["committed"]), (0, 1), err)
        rows = sdr.read_csv(path)
        self.assertEqual(sdr.csv_header(path)[:3], sdr.SHEET_FIELDS[:3])
        self.assertEqual(rows[0]["rep_notes"], "called, call back Sunday")
        self.assertEqual(rows[-1]["contact_name"], "Person 2")
        stats = json.loads(run("stats", "-w", self.ws, "--date", "2026-03-12")[1])
        self.assertEqual(stats["total"]["meetings"], 1)  # "Meeting booked" is read as a meeting
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("a,b,c\n1,2,3\n")
        code, _, err = self.commit(self.pipeline([self.person(3)], "2026-03-12", "--ignore-quota"),
                                   "2026-03-12")
        self.assertEqual(code, 2)
        self.assertIn("header row this script does not recognise", err)

    def test_formulas_from_scraped_text_are_stored_as_text(self):
        lead = self.person(1, company='=HYPERLINK("http://evil.test","Acme")', title="@SUM(1+1)",
                           phone="+966 55 123 4567", phone_type="mobile")
        result = self.pipeline([lead], "2026-03-10", "--ignore-quota")
        result["deliver"][0].update(opener="-2+3 saw the launch", handoff_note="+Why now: launch",
                                    why_now="Opened a branch in Riyadh on 3 March, hiring drivers.")
        self.commit(result)
        row = sdr.read_csv(os.path.join(self.ws, "lead-sheet.csv"))[0]
        self.assertEqual(row["company"][:2], "'=")
        self.assertEqual((row["title"][:2], row["opener"][:2], row["handoff_note"][:2]),
                         ("'@", "'-", "'+"))
        self.assertEqual(row["phone"], "+966 55 123 4567")  # a phone number stays a phone number

    def test_the_backlog_survives_a_partial_or_an_old_result_file(self):
        self.cfg["goals"]["monthly"] = {"hot": 0, "warm": 22}
        self.save_cfg()
        four = [self.person(n, signals=[]) for n in range(1, 5)]
        first = self.pipeline(four)
        self.commit(first)
        held = {b["contact_name"] for b in sdr.load_backlog(self.ws)}
        self.assertEqual(len(held), len(first["held"]))
        self.assertTrue(held)
        self.commit({"deliver": []})
        self.assertEqual({b["contact_name"] for b in sdr.load_backlog(self.ws)}, held)
        # held leads are offered before a new, better-scoring one
        new = self.person(9, signals=[], phone="+20 100 000 0000", phone_type="mobile")
        second = self.pipeline([new], "2026-03-11")
        self.assertTrue({l["contact_name"] for l in second["deliver"]} <= held | {"Person 9"})
        self.assertIn(second["deliver"][0]["contact_name"], held)
        self.commit(second, "2026-03-11")
        after = {b["contact_name"] for b in sdr.load_backlog(self.ws)}
        self.commit(first, "2026-03-10")  # yesterday's file, committed again by mistake
        self.assertEqual({b["contact_name"] for b in sdr.load_backlog(self.ws)}, after)

    def test_config_values_of_the_wrong_kind_are_named_not_crashed_on(self):
        for change, word in ((lambda c: c.update(team=["Ahmed", "Sara"]), "team[0]"),
                             (lambda c: c["goals"]["monthly"].update(hot="40 leads"), "goals.monthly.hot"),
                             (lambda c: c["scoring"]["fit"]["criteria"][0].update(weight="high"), "weight"),
                             (lambda c: c["scoring"]["timing"]["signals"].update(funding=20), "funding"),
                             (lambda c: c.update(crm="hubspot"), "crm must be an object"),
                             (lambda c: c["team"][0].update(segments={"countries": "Egypt"}), "countries")):
            cfg = json.loads(json.dumps(self.cfg))
            change(cfg)
            with open(os.path.join(self.ws, "config.json"), "w", encoding="utf-8") as fh:
                json.dump(cfg, fh)
            code, out, err = run("validate", "-w", self.ws, full=True)
            self.assertIn(word, out, word)
            self.assertNotIn("unexpected", err)
            code, _, err = run("quota", "-w", self.ws, full=True)
            self.assertEqual(code, 2, word)
        self.save_cfg()

    def test_dates_the_script_cannot_read_are_errors_and_zero_is_a_number(self):
        self.cfg["locale"]["holidays"] = ["12/03/2026", "2026-03-16 to 2026-03-18"]
        self.cfg["goals"]["start_date"] = "20/03/2026"
        self.save_cfg()
        errors = " ".join(json.loads(run("validate", "-w", self.ws)[1])["errors"])
        for text in ("12/03/2026", "2026-03-16 to 2026-03-18", "goals.start_date"):
            self.assertIn(text, errors)
        self.cfg["locale"]["holidays"], self.cfg["goals"]["start_date"] = [], "2026-01-01"
        self.cfg["dedupe"]["account_cooldown_days"] = 0  # no cooldown at all
        self.save_cfg()
        self.commit(self.pipeline([self.person(1)], "2026-03-10", "--ignore-quota"))
        again = self.shortlist([company(company="Co 1", domain="co1.test")], "2026-03-12")
        self.assertNotIn("account_in_cooldown", json.dumps(again["dropped"]))

    def test_odd_inputs_are_read_or_refused_in_words(self):
        for value in ("none", "", None, []):
            self.assertNotEqual(sdr.score_candidate(self.cfg, candidate(anti_icp=value), DAY)["tier"],
                                "disqualified")
        text = sdr.score_candidate(self.cfg, candidate(fit={k: "true" for k in candidate()["fit"]}), DAY)
        self.assertEqual(text["breakdown"]["fit"], 50)
        one = self.write_json("one.json", candidate())
        self.assertEqual(json.loads(run("pipeline", "-w", self.ws, "--in", one, "--date",
                                        "2026-03-10", "--ignore-quota")[1])["summary"]["input"], 1)
        path = os.path.join(self.ws, "utf16.json")
        with open(path, "w", encoding="utf-16") as fh:
            json.dump([candidate()], fh)
        self.assertEqual(run("pipeline", "-w", self.ws, "--in", path, "--date", "2026-03-10")[0], 0)
        result = self.pipeline([self.person(1)], "2026-03-10", "--ignore-quota")
        result["credits_used"] = {"finder": {"searches": 3, "verifications": 5}, "other": "2", "x": None}
        code, _, err = self.commit(result)
        self.assertEqual(code, 0, err)
        self.assertEqual(sdr.load_state(self.ws, "runs.json")["2026-03-10"]["credits_used"],
                         {"finder": 8, "other": 2, "x": 0})

    def test_roles_mailboxes_guesses_and_profiles_are_normalised(self):
        spelled = sdr.score_candidate(self.cfg, candidate(dmu_role="Economic Buyer"), DAY)
        self.assertEqual(spelled["tier"], "hot")
        for address in ("ceo@acme-logistics.test", "procurement@acme-logistics.test"):
            self.assertEqual(sdr.email_state(candidate(email=address))[1], "generic")
        self.assertEqual(sdr.email_state(candidate(email="h.r@acme-logistics.test"))[1], "verified")
        guessed = sdr.score_candidate(self.cfg, candidate(email_status="pattern (first.last)"), DAY)
        self.assertEqual((guessed["email"], guessed["breakdown"]["reach"] < 12), ("", True))
        self.assertIn("guessed_email_discarded", guessed["flags"])
        failed = sdr.score_candidate(self.cfg, candidate(email_status="invalid"), DAY)
        self.assertEqual((failed["email"], failed["email_status"]), ("", "not_found"))
        self.assertEqual(sdr.norm_linkedin("https://m.linkedin.com/in/sara-hassan/ar"),
                         "linkedin.com/in/sara-hassan")
        self.assertEqual(sdr.candidate_domain({"domain": "gmail.com", "company": "X"}), "")
        hot = sdr.score_candidate(self.cfg, candidate(signals=[
            {"type": "tech_in_use", "source_url": "tool:builtwith"},
            {"type": "hiring_relevant_roles", "date": "2026-02-20", "source_url": "https://jobs.test/1"}]), DAY)
        self.assertEqual((hot["top_signal"], hot["signal_date"]), ("hiring_relevant_roles", "2026-02-20"))

    def test_a_report_rebuilt_for_an_earlier_day_says_what_it_said_then(self):
        self.commit(self.pipeline([self.person(1)], "2026-03-10", "--ignore-quota"))
        self.commit(self.pipeline([self.person(2)], "2026-03-12", "--ignore-quota"), "2026-03-12")
        then = sdr.compute_quota(self.cfg, sdr.load_ledger(self.ws), DAY)
        self.assertEqual(then["tiers"]["hot"]["delivered_this_month"], 1)

    def test_a_ledger_whose_dates_a_spreadsheet_rewrote_stops_the_run(self):
        self.commit(self.pipeline([self.person(1)], "2026-03-10", "--ignore-quota"))
        path = os.path.join(self.ws, "ledger.csv")
        with open(path, encoding="utf-8") as fh:
            saved = fh.read()
        with open(path, "w", encoding="utf-8") as fh:  # an empty row is not a damaged one
            fh.write(saved + "," * (len(sdr.LEDGER_FIELDS) - 1) + "\n")
        self.assertEqual(json.loads(run("validate", "-w", self.ws)[1])["errors"], [])
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(saved.replace("2026-03-10", "10/03/2026"))
        # the month's count is lost without a word, so the next run would deliver the goal again
        quota = sdr.compute_quota(self.cfg, sdr.load_ledger(self.ws), dt.date(2026, 3, 11))
        self.assertEqual(quota["tiers"]["hot"]["delivered_this_month"], 0)
        out = json.loads(run("validate", "-w", self.ws)[1])
        self.assertFalse(out["ready_for_daily_run"])
        self.assertIn("10/03/2026", " ".join(out["errors"]))
        self.assertIn("YYYY-MM-DD", " ".join(out["errors"]))

    def test_two_domains_or_addresses_in_one_exclusion_cell_all_protect(self):
        path = os.path.join(self.ws, "exclusions.csv")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("type,company,domain,email,contact_name,linkedin_url,note\n"
                     'client,Big,"big.test, acme-logistics.test",,,,\n'
                     "dnc,,,mona@co2.test; p@co3.test,,,\n")
        result = self.pipeline([candidate(), self.person(2), self.person(3)], "2026-03-10",
                               "--ignore-quota")
        reasons = sorted(d["reason"].split(":")[0] for d in result["dropped"])
        self.assertEqual(reasons, ["excluded_client", "excluded_dnc"])
        self.assertEqual([l["contact_name"] for l in result["deliver"]], ["Person 2"])

    def test_validate_says_when_a_client_is_listed_by_a_subdomain_only(self):
        self.exclusions([{"type": "client", "company": "Big", "domain": "shop.big.test"},
                         {"type": "client", "company": "Nile", "domain": "nile.com.eg"},
                         {"type": "client", "company": "Delta", "domain": "delta.test"}])
        warnings = [w for w in json.loads(run("validate", "-w", self.ws)[1])["warnings"]
                    if "subdomain" in w]
        self.assertEqual(len(warnings), 1)
        self.assertIn("shop.big.test", warnings[0])
        self.assertIn("big.test", warnings[0].replace("shop.big.test", ""))
        self.assertNotIn("nile", warnings[0])

    def test_empty_rows_a_spreadsheet_left_behind_are_not_kept_or_counted(self):
        self.commit(self.pipeline([self.person(1)], "2026-03-10", "--ignore-quota"))
        blank = "," * (len(sdr.SHEET_FIELDS) - 1) + "\n"
        sheet = os.path.join(self.ws, "lead-sheet.csv")
        with open(sheet, encoding="utf-8-sig") as fh:
            saved = fh.read()
        with open(sheet, "w", encoding="utf-8-sig") as fh:
            fh.write(saved.replace("new,,", "new,called twice,") + blank * 3)
        with open(os.path.join(self.ws, "exclusions.csv"), "w", encoding="utf-8") as fh:
            fh.write("type,company,domain,email,contact_name,linkedin_url,note\n"
                     "client,Big,big.test,,,,\n,,,,,,\n,,,,,,\n")
        self.assertEqual(json.loads(run("validate", "-w", self.ws)[1])["errors"], [])
        self.commit(self.pipeline([self.person(2)], "2026-03-11", "--ignore-quota"), "2026-03-11")
        with open(sheet, encoding="utf-8-sig") as fh:
            lines = fh.read().splitlines()
        self.assertEqual(len(lines), 3)  # the header and two leads, nothing between them
        self.assertIn("called twice", lines[1])

    def test_a_lead_id_a_spreadsheet_turned_into_a_number_is_not_a_new_row(self):
        result = self.pipeline([self.person(1)], "2026-03-10", "--ignore-quota")
        self.commit(result)
        sheet = os.path.join(self.ws, "lead-sheet.csv")
        with open(sheet, encoding="utf-8-sig") as fh:
            saved = fh.read()
        lid = result["deliver"][0]["lead_id"]
        with open(sheet, "w", encoding="utf-8-sig") as fh:
            fh.write(saved.replace(lid, "1.23457E+11").replace("new,,", "new,meeting booked,"))
        self.commit(result)  # the same day's result committed again
        rows = sdr.read_csv(sheet)
        self.assertEqual([r["rep_notes"] for r in rows], ["meeting booked"])

    def test_a_failed_crm_write_is_not_delivered_the_next_day_without_a_new_write(self):
        self.cfg["crm"]["system"] = "hubspot"
        self.save_cfg()
        result = self.pipeline([self.person(1)], "2026-03-10", "--ignore-quota")
        result["deliver"][0].update(crm_id="c-1", crm_status="Failed ")  # created, then the task failed
        self.assertEqual(self.commit(result)[1]["crm_failures_to_retry"], 1)
        again = self.pipeline([], "2026-03-11", "--ignore-quota")
        self.assertEqual(again["deliver"][0]["crm_status"], "pending")
        out = self.commit(again, "2026-03-11")[1]  # nobody wrote it to the CRM today
        self.assertEqual((out["committed"], out["crm_writes_not_confirmed"]), (0, 1))

    def test_committing_an_earlier_result_of_the_day_again_keeps_later_held_leads(self):
        self.cfg["goals"]["monthly"] = {"hot": 0, "warm": 22}
        self.save_cfg()
        morning = self.pipeline([self.person(n, signals=[]) for n in range(3)])
        self.commit(morning)
        noon = self.pipeline([self.person(n, signals=[]) for n in range(3, 6)])
        self.commit(noon)
        held = {b["lead_id"] for b in sdr.load_backlog(self.ws)}
        self.assertGreaterEqual(len(held), 3)
        self.commit(morning)  # a wording correction
        self.assertEqual({b["lead_id"] for b in sdr.load_backlog(self.ws)}, held)

    def test_notes_and_profile_files_are_read_whatever_saved_them(self):
        self.commit(self.pipeline([self.person(1)], "2026-03-10", "--ignore-quota"))
        for encoding in ("utf-16", "cp1256", "utf-8-sig"):
            with open(os.path.join(self.ws, "reports", "2026-03-10.notes.md"), "wb") as fh:
                fh.write("## ملخص اليوم".encode(encoding))
            with open(os.path.join(self.ws, "icp.md"), "wb") as fh:
                fh.write("# ICP\nشركات الشحن".encode(encoding))
            code, out, err = run("report", "-w", self.ws, "--date", "2026-03-10", full=True)
            self.assertEqual((code, err), (0, ""), encoding)
            self.assertIn("\n## ملخص اليوم", out)
            code, _, err = run("validate", "-w", self.ws, full=True)
            self.assertEqual((code, err), (0, ""), encoding)

    def test_zero_in_the_config_means_zero(self):
        self.cfg["team"][0]["weight"] = 0  # Omar takes no new accounts
        self.cfg["dedupe"]["disqualified_recheck_days"] = 0
        self.save_cfg()
        result = self.pipeline([self.person(n) for n in range(4)], "2026-03-10", "--ignore-quota")
        self.assertEqual({l["owner"] for l in result["deliver"]}, {"Laila"})
        self.shortlist([{"company": "X", "domain": "x.test", "fit": {"industry": False}}])
        self.assertEqual(sdr.load_state(self.ws, "seen.json")["x.test"]["until"], "2026-03-10")
        self.cfg["scoring"]["reach"]["max"] = 0
        scored = sdr.score_candidate(self.cfg, candidate(), DAY)
        self.assertEqual(scored["breakdown"]["reach"], 0)

    def test_one_signal_not_wrapped_in_a_list_still_counts(self):
        signal = candidate()["signals"][0]
        result = self.pipeline([candidate(signals=signal)], "2026-03-10", "--ignore-quota")
        self.assertEqual(result["deliver"][0]["tier"], "hot")
        text = self.pipeline([candidate(signals="raised a round")], "2026-03-10", "--ignore-quota")
        self.assertIn("signals_is_not_a_list_ignored", text["deliver"][0]["flags"])

    def test_credits_written_with_words_or_separators_are_counted(self):
        self.assertEqual([sdr.as_number(v) for v in ("7 credits", "1,200", "2.5", "", "none", "-3")],
                         [7, 1200, 2.5, 0, 0, -3])

    def test_a_name_written_another_way_is_still_on_the_exclusion_list(self):
        people = (("Sara Hassan", "Dr. Sara Hassan"), ("Eng. Sara Hassan", "Sara Hassan"),
                  ("José Núñez", "Jose Nunez"), ("Hassan, Sara", "Sara Hassan"),
                  ("Sara Hassan", "Sara M. Hassan"), ("د. أحمد علي", "أحمد علي"),
                  ("أحمد علي", "المهندس احمد على"), ("عبد الرحمن علي", "عبدالرحمن علي"))
        for listed, found in people:
            self.exclusions([{"type": "dnc", "contact_name": listed, "domain": "acme-logistics.test"}])
            result = self.pipeline([candidate(contact_name=found, email="")])
            self.assertEqual([d["reason"].split(":")[0] for d in result["dropped"]],
                             ["excluded_dnc"], (listed, found))
        for listed, found in (("Café Nile", "Cafe Nile"), ("Nile & Sons", "Nile and Sons"),
                              ("A.B.C. Trading", "ABC Trading L.L.C."), ("The Company Ltd", "The Company Ltd")):
            self.exclusions([{"type": "client", "company": listed}])
            result = self.pipeline([candidate(company=found, domain="", email="")])
            self.assertEqual([d["reason"].split(":")[0] for d in result["dropped"]],
                             ["excluded_client"], (listed, found))
        self.exclusions([{"type": "dnc", "contact_name": "Sara Hassan", "domain": "acme-logistics.test"}])
        other = self.pipeline([candidate(contact_name="Mona Hassan", email="", linkedin_url="linkedin.com/in/m")])
        self.assertEqual(other["dropped"], [])

    def test_an_outcome_that_says_no_is_not_read_as_a_success(self):
        expected = {
            "contacted": ("no reply", "No response yet", "didn't respond", "never replied", "called, no answer",
                          "contacted, no reply", "تم التواصل ولم يرد",
                          "ما ردش", "لم يرد", "مفيش رد", "اتصلت ومردش", "تم التواصل"),
            "not_contacted": ("could not contact", "not contacted yet", "لم يتم التواصل"),
            "disqualified": ("not qualified", "غير مؤهل", "unqualified"),
            "replied": ("Interested", "replied", "تم الرد"),
            "meeting": ("Meeting Booked", "اجتماع"), "won": ("closed won", "Won!")}
        for stage, texts in expected.items():
            for text in texts:
                self.assertEqual(sdr.norm_outcome(text), stage, text)
        for text in ("not interested", "no meeting booked", "won't buy", "not a customer",
                     "assigned to Omar", "wonderful chat", "مش مهتم"):  # listed, never counted as a stage
            self.assertNotIn(sdr.norm_outcome(text), list(sdr.OUTCOME_RANK) + ["disqualified"], text)

    def test_output_does_not_depend_on_the_console_code_page(self):
        import subprocess
        script = os.path.join(ROOT, "skills", "ai-sdr", "scripts", "sdr.py")
        path = self.write_json("ar.json", [candidate(company="شركة أكمي", contact_name="سارة حسن")])
        env = dict(os.environ, PYTHONIOENCODING="cp1252")
        done = subprocess.run([sys.executable, script, "pipeline", "-w", self.ws, "--in", path,
                               "--date", "2026-03-10", "--ignore-quota"], capture_output=True, env=env)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("سارة حسن", done.stdout.decode("utf-8"))


class Documentation(unittest.TestCase):
    """What the script can say must be explained somewhere a reader will find it."""

    def docs(self):
        text = ""
        for folder, _, names in os.walk(os.path.join(ROOT, "skills", "ai-sdr")):
            for name in names:
                if name.endswith(".md"):
                    with open(os.path.join(folder, name), encoding="utf-8") as fh:
                        text += fh.read()
        return text

    def test_every_flag_and_drop_reason_is_explained(self):
        with open(os.path.join(ROOT, "skills", "ai-sdr", "scripts", "sdr.py"), encoding="utf-8") as fh:
            code = fh.read()
        said = set(re.findall(r'(?:flags|notes)\.append\(f?"([a-z][a-z0-9_]+)(?=[:"{])', code))
        said |= set(re.findall(r'reason = \(?f?"([a-z_]+):', code))
        docs = self.docs()
        self.assertGreater(len(said), 20)
        self.assertEqual(sorted(word for word in said if word not in docs), [])

    def test_every_key_of_the_config_template_is_explained(self):
        with open(os.path.join(ROOT, "skills", "ai-sdr", "assets", "templates", "config.json"),
                  encoding="utf-8") as fh:
            keys = set(re.findall(r'"([a-z_]+)":', fh.read()))
        docs = self.docs()
        self.assertEqual(sorted(key for key in keys if key not in docs), [])


class Package(unittest.TestCase):
    """dist/ai-sdr.zip is what people upload, so it must match the sources."""

    def test_the_skill_and_the_plugin_carry_the_same_version(self):
        with open(os.path.join(ROOT, ".claude-plugin", "plugin.json"), encoding="utf-8") as fh:
            plugin = json.load(fh)["version"]
        with open(os.path.join(ROOT, "skills", "ai-sdr", "SKILL.md"), encoding="utf-8") as fh:
            head = fh.read().split("---")[1]
        self.assertIn(f'version: "{plugin}"', head)

    def test_zip_matches_skill_folder(self):
        import zipfile
        skill = os.path.join(ROOT, "skills", "ai-sdr")
        expected = {}
        for folder, dirs, names in os.walk(skill):
            dirs[:] = [d for d in dirs if d not in ("__pycache__", "evals")]
            for name in names:
                if name.endswith(".pyc") or name == ".DS_Store":
                    continue
                path = os.path.join(folder, name)
                arc = "ai-sdr/" + os.path.relpath(path, skill).replace(os.sep, "/")
                with open(path, "rb") as fh:
                    expected[arc] = fh.read()
        with zipfile.ZipFile(os.path.join(ROOT, "dist", "ai-sdr.zip")) as archive:
            actual = {n: archive.read(n) for n in archive.namelist()}
        self.assertEqual(sorted(actual), sorted(expected))
        stale = [n for n in expected if actual[n] != expected[n]]
        self.assertEqual(stale, [], "run: python tools/package.py")

    def test_single_file_edition_is_current(self):
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import package
        with open(os.path.join(ROOT, "dist", "ai-sdr-prompt.md"), encoding="utf-8") as fh:
            self.assertEqual(fh.read(), package.build_prompt(), "run: python tools/package.py")

    def test_skill_frontmatter(self):
        with open(os.path.join(ROOT, "skills", "ai-sdr", "SKILL.md"), encoding="utf-8") as fh:
            text = fh.read()
        self.assertTrue(text.startswith("---\nname: ai-sdr\n"))
        head = text.split("---", 2)[1]
        description = next(l for l in head.splitlines() if l.startswith("description:"))
        self.assertLessEqual(len(description) - len("description: "), 1024)
        self.assertLess(text.count("\n"), 500)


if __name__ == "__main__":
    unittest.main()
