import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from silent_failure_gate import check


def rules(text, **kw):
    return {f.rule for f in check(text, **kw).findings}


class TestGate(unittest.TestCase):
    def test_percent_without_denominator(self):
        self.assertIn(
            "number-without-denominator", rules("Confidence is 67% on this call.")
        )

    def test_percent_with_denominator_clean(self):
        self.assertNotIn(
            "number-without-denominator", rules("Rate 35.9% (107/298) measured.")
        )

    def test_done_without_evidence(self):
        self.assertIn(
            "done-claim-without-evidence", rules("All done, published and verified.")
        )

    def test_done_with_evidence_clean(self):
        self.assertNotIn(
            "done-claim-without-evidence",
            rules("Published: https://example.com/x at 08:14"),
        )

    def test_label_drift(self):
        self.assertIn("label-drift", rules("We have 6 merged PRs now."))

    def test_label_with_numbers_clean(self):
        self.assertNotIn(
            "label-drift", rules("5 merged PRs (#7411, #7239, #7820) landed.")
        )

    def test_tier_conflation(self):
        self.assertIn("tier-conflation", rules("This proof will bring clients."))

    def test_tier_hedged_clean(self):
        self.assertNotIn(
            "tier-conflation",
            rules("Odds estimate: this may bring attention, UNPROVEN."),
        )

    def test_empathy_template(self):
        self.assertIn("template-reflex", rules("می‌فهمم که سخته."))

    def test_coverage_inflation(self):
        self.assertIn("coverage-inflation", rules("I read all 33 posts."))

    def test_coverage_with_blocked_clean(self):
        self.assertNotIn(
            "coverage-inflation", rules("Read all 33 posts; blocked: 28, skipped: 0.")
        )

    def test_superlative(self):
        self.assertIn("unverified-superlative", rules("It is #1 overall."))

    def test_duplicate_history(self):
        msg = "Your audit report is ready for review today."
        self.assertIn("duplicate-send-risk", rules(msg, history=[msg]))

    def test_skipped_named(self):
        rep = check("hello")
        self.assertTrue(any("duplicate-history" in s for s in rep.checks_skipped))


if __name__ == "__main__":
    unittest.main()
