"""Tests for the subscriptions radar. Run: python test_radar.py   (no key, no cost, no installs)

1. The real pack: does it catch what a person caught by hand on Monday 18 Jan 2027?
2. A later date and a made-up sheet: does it work on data it has never seen?
3. The AI step, against a fake API on this machine: a good answer is used,
   and a wrong one is caught rather than trusted.
"""
import csv, http.server, io, json, os, sys, threading, unittest
from datetime import date
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "api"))
import radar as R

TOOLS = open(os.path.join(HERE, "data", "tools.csv"), encoding="utf-8-sig").read()
INBOX = open(os.path.join(HERE, "data", "inbox.csv"), encoding="utf-8-sig").read()
MON = date(2027, 1, 18)

def by_name(res):
    return {t["tool"]: t for t in res["tools"]}


class RealPack(unittest.TestCase):
    """Answer key: the calls made by hand on Monday 18 January."""
    @classmethod
    def setUpClass(cls):
        cls.res = R.radar(TOOLS, INBOX, MON)
        cls.t = by_name(cls.res)

    def test_apollo_notice_is_due_today(self):
        a = self.t["Apollo"]
        self.assertEqual((a["status"], a["why"]), ("Act now", "Notice due today"))
        self.assertEqual(a["unused_seat_cost_per_year_gbp"], 10800)
        self.assertIn("Notice must be in writing", a["flags"])

    def test_typeform_renews_this_week_and_is_unused(self):
        self.assertEqual(self.t["Typeform"]["status"], "Act now")
        self.assertIn("Nobody used it in the last 30 days", self.t["Typeform"]["flags"])

    def test_aws_card_and_zapier_login_are_at_risk(self):
        self.assertEqual(self.t["AWS"]["status"], "At risk")
        self.assertTrue(any("expires 31 Jan 2027" in f for f in self.t["AWS"]["flags"]))
        self.assertEqual(self.t["Zapier"]["status"], "At risk")
        self.assertIn("Only login belongs to someone who has left", self.t["Zapier"]["flags"])

    def test_overlaps_and_unused_seats(self):
        self.assertEqual(self.t["Otter"]["status"], "Overlap")
        self.assertEqual(self.t["Make"]["status"], "Overlap")
        self.assertEqual(self.t["Loom"]["status"], "Underused")

    def test_totals_match_the_sheet(self):
        self.assertEqual(self.res["totals"], {"spend": 187124, "unused": 18112})

    def test_quiet_tools_are_left_alone(self):
        for name in ["Slack", "Linear", "Figma", "Lemlist", "Intercom"]:
            self.assertEqual(self.t[name]["status"], "OK", name)

    def test_inbox_links_by_exact_name_only(self):
        self.assertEqual([m["id"] for m in self.t["Pleo"]["mentions"]], ["23"])
        self.assertEqual(self.t["Make"]["mentions"], [])            # "please make sure" is not the tool Make
        self.assertEqual([m["id"] for m in self.res["inbox_general"]], ["6"])   # Raj's tool spend question


class NewData(unittest.TestCase):
    def test_two_weeks_later_apollo_renews_without_review(self):
        t = by_name(R.radar(TOOLS, "", date(2027, 2, 1)))
        self.assertEqual(t["Apollo"]["status"], "Notice missed")
        self.assertEqual(t["Zapier"]["status"], "Act now")

    def test_a_sheet_it_has_never_seen(self):
        f = io.StringIO()
        csv.writer(f).writerows([
            ["tool", "used_for", "owner", "seats_paid", "seats_active_last_30d", "cost_per_year_gbp",
             "billing", "renewal_date", "notice_period_days", "auto_renews", "notes"],
            ["Gong", "Call recording", "Sam (left in May)", "10", "2", "12000", "Annual", "2027-06-30", "60", "Yes", ""],
            ["Miro", "Whiteboards", "Kim", "4", "4", "480", "Annual", "2028-01-01", "30", "Yes", "Card expires 03/27."],
            ["Chorus", "Call recording", "Kim", "2", "2", "900", "Annual", "2027-12-01", "30", "Yes", ""]])
        t = by_name(R.radar(f.getvalue(), "", date(2027, 4, 25)))
        self.assertEqual(t["Gong"]["status"], "Act now")              # notice by 1 May
        self.assertEqual(t["Gong"]["unused_seat_cost_per_year_gbp"], 9600)
        self.assertIn("Same job as Chorus", t["Gong"]["flags"])
        self.assertEqual(t["Miro"]["status"], "At risk")
        self.assertIn("Paid on a card that expired 31 Mar 2027; charges are failing now", t["Miro"]["flags"])


class FakeAPI(http.server.BaseHTTPRequestHandler):
    reply, seen = {}, None
    def do_POST(self):
        FakeAPI.seen = json.loads(self.rfile.read(int(self.headers["content-length"])))
        out = {"content": [{"type": "text", "text": json.dumps(FakeAPI.reply)}],
               "usage": {"input_tokens": 1234, "output_tokens": 567}}
        self.send_response(200); self.send_header("content-type", "application/json"); self.end_headers()
        self.wfile.write(json.dumps(out).encode())
    def log_message(self, *a): pass


class AIStep(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = http.server.HTTPServer(("127.0.0.1", 0), FakeAPI)
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        os.environ.update(ANTHROPIC_API_KEY="test", ANTHROPIC_API_URL=f"http://127.0.0.1:{cls.srv.server_port}/v1/messages")

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown(); cls.srv.server_close()

    def go(self, reply):
        FakeAPI.reply = reply
        return R.radar(TOOLS, INBOX, MON, use_ai=True)

    def test_good_answer_is_used_and_only_tools_needing_a_decision_are_sent(self):
        res = self.go({"summary": ["Apollo's notice is due today, £14,400 a year."],
                       "actions": [{"tool": "Apollo", "action": "Cut seats", "seats_to_keep": 3, "reason": "3 of 12 used.",
                                    "needs_approval": "Founder", "message_to_owner": "Hi Ana"}]})
        self.assertEqual(res["ai"]["actions"][0]["seats_to_keep"], 3)
        self.assertEqual(res["usage"]["input_tokens"], 1234)
        sent = json.loads(FakeAPI.seen["messages"][0]["content"])
        names = [t["tool"] for t in sent["tools_needing_a_decision"]]
        self.assertIn("Apollo", names); self.assertNotIn("Slack", names)
        self.assertFalse(any("isn't in the data" in p for p in res["ai_problems"]))

    def test_wrong_answer_is_caught_not_trusted(self):
        res = self.go({"summary": ["Cancelling Apollo saves £20,000 a year."],
                       "actions": [{"tool": "Apollo", "action": "Cut seats", "seats_to_keep": 40, "reason": "x",
                                    "needs_approval": "Founder", "message_to_owner": "x"},
                                   {"tool": "Netflix", "action": "Keep", "seats_to_keep": None, "reason": "x",
                                    "needs_approval": "None", "message_to_owner": "x"}]})
        p = res["ai_problems"]
        self.assertIn("Apollo: impossible seat count 40, dropped", p)
        self.assertIn("Unknown tool in AI reply: 'Netflix'", p)
        self.assertIn("No AI recommendation for Typeform", p)
        self.assertIn("Summary uses £20,000, which isn't in the data", p)

    def test_no_key_turns_the_ai_off_cleanly(self):
        key = os.environ.pop("ANTHROPIC_API_KEY")
        try:
            res = R.radar(TOOLS, INBOX, MON, use_ai=True)
            self.assertIsNone(res["ai"]); self.assertIn("ANTHROPIC_API_KEY", res["ai_error"])
        finally:
            os.environ["ANTHROPIC_API_KEY"] = key


if __name__ == "__main__":
    unittest.main(verbosity=2)
