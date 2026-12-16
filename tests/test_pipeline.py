"""Offline tests for the parts of the pipeline that must be exact: block parsing, cut order, the fact check, the eligibility
filter, lead selection, scheduling arithmetic. No model call and no network. The render test runs only where tectonic is
installed, and is a real typeset of the fixture CV.

  python3 -m unittest discover -s tests -v
"""
import copy, csv, json, os, shutil, subprocess, sys, tempfile, unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KIT = ROOT / "skills" / "job-hunt-agent"
WS = Path(tempfile.mkdtemp(prefix="job-hunt-test-"))
subprocess.run([sys.executable, str(KIT / "scripts" / "init.py"), str(WS)], check=True, capture_output=True)
os.environ["JOB_HUNT_HOME"] = str(WS)
sys.path.insert(0, str(KIT / "scripts"))

import tailor, scan_ats, mail, sendq  # noqa: E402  (they read the workspace at import)

FIXTURE = json.loads((ROOT / "tests" / "fixtures" / "tailored.json").read_text())


def tailored(**changes):
    t = copy.deepcopy(FIXTURE); t.update(changes); return t


class Blocks(unittest.TestCase):
    def test_master_blocks_parse_with_groups_items_and_keep(self):
        bs = tailor.blocks()
        for b in ("current-job", "product", "retrieval", "forge", "skills"):
            self.assertIn(b, bs)
        self.assertTrue(bs["skills"]["keep"])
        self.assertEqual(bs["retrieval"]["group"], bs["forge"]["group"])

    def test_drop_block_removes_its_text(self):
        tex = tailor.MASTER.read_text()
        self.assertIn("Example Payments", tex)
        self.assertNotIn("Example Payments", tailor.drop_block(tex, "current-job"))


class CutOrder(unittest.TestCase):
    def test_unranked_first_then_least_relevant_and_pinned_last(self):
        tex = tailor.MASTER.read_text()
        t = tailored(rank=["retrieval", "product", "current-job"], keep=["retrieval"])
        order = tailor.removals(t, tex)
        self.assertNotIn("skills", order)                              # | keep blocks are never cut
        self.assertEqual(order[-1], "retrieval")                       # the pinned block goes last
        ranked = [b for b in order if b in ("product", "current-job")]
        self.assertEqual(ranked, ["current-job", "product"])           # least relevant ranked block first
        first_ranked = min(order.index("product"), order.index("current-job"))
        self.assertTrue(all(order.index(b) < first_ranked for b in ("writing", "research")))  # unranked before ranked

    def test_config_pins_apply_by_role_family(self):
        t = tailored(keep=[], lead={**FIXTURE["lead"], "role_family": "backend"})
        self.assertIn("forge", tailor.pins(t))
        t = tailored(keep=[], lead={**FIXTURE["lead"], "role_family": "technical writing", "role": "Technical Writer"},
                     title="Technical Writer")
        self.assertNotIn("forge", tailor.pins(t))


class FactCheck(unittest.TestCase):
    def test_fixture_is_clean(self):
        self.assertEqual(tailor.problems(tailored()), [])

    def test_number_not_in_evidence_fails(self):
        p = tailor.problems(tailored(note=FIXTURE["note"].replace("0.925", "0.977")))
        self.assertTrue(any("0.977" in x for x in p), p)

    def test_banned_word_and_em_dash_fail(self):
        p = tailor.problems(tailored(tagline="Leveraging retrieval — at scale"))
        self.assertTrue(p)

    def test_omitted_block_name_must_vanish(self):
        leaky = tailored(omit_blocks=["current-job"], note=FIXTURE["note"] + " I also work at Example Payments.")
        self.assertTrue(any("Example Payments" in x for x in tailor.problems(leaky)))
        self.assertNotIn("Example Payments", tailor.build_tex(tailored(omit_blocks=["current-job"])))

    def test_latex_escaping(self):
        self.assertEqual(tailor.esc("50% & R_D #1 $5"), r"50\% \& R\_D \#1 \$5")


class Eligibility(unittest.TestCase):
    def tier(self, loc, text=""):
        return scan_ats.tier({"location": loc, "text": text})[0]

    def test_open_locations(self):
        self.assertEqual(self.tier("Remote - Worldwide"), "A")
        self.assertEqual(self.tier("Remote, Global"), "A")

    def test_regions_to_confirm(self):
        self.assertEqual(self.tier("Remote (EMEA)"), "A (confirm)")
        self.assertEqual(self.tier("Remote"), "A (confirm)")

    def test_elsewhere_only(self):
        self.assertIsNone(self.tier("US Only"))
        self.assertTrue(scan_ats.elsewhere_only("Canada Only"))
        self.assertFalse(scan_ats.elsewhere_only("Anywhere"))


class Leads(unittest.TestCase):
    def setUp(self):
        self.sheet = WS / "outreach" / "jobs-test.csv"
        rows = [dict(company="Acme", role="Backend Engineer", tier="A", decision="apply"),
                dict(company="Acme", role="Platform Engineer", tier="A", decision="apply"),          # second role, same company
                dict(company="Beta", role="AI Engineer", tier="A (confirm)", decision=""),           # eligibility unread
                dict(company="Gamma", role="Data Engineer", tier="A", decision="skip: US only"),
                dict(company="Delta", role="ML Engineer", tier="A (confirm)", decision='apply (confirmed: "EMEA incl. Africa")')]
        with open(self.sheet, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=scan_ats.COLS); w.writeheader()
            for r in rows:
                w.writerow({**{c: "" for c in scan_ats.COLS}, **r})

    def tearDown(self):
        self.sheet.unlink()

    def test_one_per_company_and_unread_or_skipped_rows_left_out(self):
        names = [(l["name"], l["role"]) for l in tailor.leads()]
        self.assertIn(("Acme", "Backend Engineer"), names)
        self.assertNotIn(("Acme", "Platform Engineer"), names)
        self.assertNotIn("Beta", [n for n, _ in names])
        self.assertNotIn("Gamma", [n for n, _ in names])
        self.assertIn("Delta", [n for n, _ in names])


class Scheduling(unittest.TestCase):
    def test_followup_counts_working_days(self):
        fri = datetime(2026, 12, 11, 9, tzinfo=timezone.utc)
        self.assertEqual(mail.add_workdays(fri, 5).date().isoformat(), "2026-12-18")

    def test_send_window_in_recipient_time(self):
        sendq.wj(sendq.TZFILE, {"acme-backend": {"tz": "America/New_York", "why": "test"},
                                "c-shop": {"tz": "Europe/London", "why": "test"}})
        tue_9am_ny = datetime(2026, 12, 15, 14, 0, tzinfo=timezone.utc)
        self.assertTrue(sendq.in_window("acme-backend", tue_9am_ny)[0])
        self.assertFalse(sendq.in_window("acme-backend", datetime(2026, 12, 15, 4, tzinfo=timezone.utc))[0])
        fri_10am_london = datetime(2026, 12, 18, 10, tzinfo=timezone.utc)
        self.assertFalse(sendq.in_window("c-shop", fri_10am_london)[0])   # pitches go Monday to Thursday only
        self.assertFalse(sendq.in_window("no-tz-key")[0])

    def test_tick_refuses_without_recorded_approval(self):
        r = subprocess.run([sys.executable, str(KIT / "scripts" / "sendq.py"), "tick"], cwd=WS, capture_output=True, text=True,
                           env={**os.environ, "JOB_HUNT_HOME": str(WS)})
        self.assertIn("no approval recorded", r.stdout)


@unittest.skipUnless(shutil.which("tectonic"), "tectonic not installed")
class Render(unittest.TestCase):
    def test_fixture_renders_within_its_page_target(self):
        t = tailored()
        out = WS / "applications" / t["key"]
        tailor.render_one(t)
        pages = int((out / "pages.txt").read_text().split()[0])
        self.assertLessEqual(pages, tailor.target_pages(t))
        self.assertTrue(any(p.suffix == ".pdf" for p in out.iterdir()))


if __name__ == "__main__":
    unittest.main()
