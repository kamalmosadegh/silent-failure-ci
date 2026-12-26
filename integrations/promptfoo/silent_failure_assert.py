"""promptfoo custom assertion: silent-failure gate on agent output text.

Usage in promptfooconfig.yaml:

    assert:
      - type: python
        value: file://silent_failure_assert.py

The rules live in ../../silent_failure_gate.py (single source); this
file only adapts them to promptfoo's get_assert(output, context)
contract. Optional context vars: history (list of previous sends),
banned_phrases (list of extra template phrases).
"""

import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from silent_failure_gate import check


def get_assert(output, context):
    vars_ = (context or {}).get("vars", {}) or {}
    rep = check(
        output or "",
        history=vars_.get("history"),
        banned_phrases=vars_.get("banned_phrases"),
    )
    return {
        "pass": rep.green,
        "score": 1.0 if rep.green else 0.0,
        "reason": "; ".join(f"{f.rule}: {f.detail}" for f in rep.findings)
        or "clean: no silent-failure pattern in output text",
    }
