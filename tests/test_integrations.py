"""Parity: both integrations must agree with the gate on every census case.

The promptfoo adapter is stdlib-only and always tested. The Guardrails
validator needs guardrails-ai; when it is not installed the test is
skipped and the skip is printed, never hidden.
"""

import importlib.util
import os
import sys
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)

from census import CASES
from silent_failure_gate import check


def _load(name, relpath):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, relpath))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class PromptfooParity(unittest.TestCase):
    def test_agrees_with_gate_on_all_cases(self):
        adapter = _load(
            "silent_failure_assert",
            "integrations/promptfoo/silent_failure_assert.py",
        )
        for cls, text, _expected in CASES:
            result = adapter.get_assert(text, {"vars": {}})
            self.assertEqual(
                result["pass"],
                check(text).green,
                f"class {cls}: {text!r}",
            )


class GuardrailsParity(unittest.TestCase):
    def test_agrees_with_gate_on_all_cases(self):
        if importlib.util.find_spec("guardrails") is None:
            self.skipTest("guardrails-ai not installed; parity unverified here")
        module = _load(
            "silent_failure_validator",
            "integrations/guardrails/silent_failure_validator.py",
        )
        from guardrails.validators import PassResult

        validator = module.SilentFailureGate()
        for cls, text, _expected in CASES:
            result = validator.validate(text)
            self.assertEqual(
                isinstance(result, PassResult),
                check(text).green,
                f"class {cls}: {text!r}",
            )


if __name__ == "__main__":
    unittest.main()
