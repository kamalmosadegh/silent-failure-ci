import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from demo_pipeline import pipeline_after, pipeline_before
from silent_failure_ci import CensusResult, corrupted_inputs, run_census


class CensusTests(unittest.TestCase):
    def test_24_bad_inputs(self):
        self.assertEqual(len(corrupted_inputs()), 24)

    def test_before_has_silent_passes(self):
        r = run_census(pipeline_before)
        self.assertEqual(r.sent, 24)
        self.assertEqual(r.returned + r.rejected, 24)
        self.assertGreater(len(r.silent_passes), 0)
        self.assertFalse(r.green)

    def test_after_zero_silent_passes(self):
        r = run_census(pipeline_after)
        self.assertEqual(len(r.silent_passes), 0)
        self.assertEqual(r.rejected, 24)
        self.assertTrue(r.green)

    def test_missing_denominator_fails(self):
        r = CensusResult(sent=24, returned=10, rejected=10)
        self.assertFalse(r.denominator_present)
        self.assertFalse(r.green)
        self.assertIn("missing denominator", r.report())

    def test_green_with_skips_is_not_green(self):
        r = run_census(pipeline_after, skipped_checks=2)
        self.assertEqual(len(r.silent_passes), 0)
        self.assertFalse(r.green)
        self.assertIn("skipped_checks=2", r.report())

    def test_report_always_prints_denominator(self):
        r = run_census(pipeline_after)
        self.assertIn("sent=24 returned=0 rejected=24", r.report())


if __name__ == "__main__":
    unittest.main()
