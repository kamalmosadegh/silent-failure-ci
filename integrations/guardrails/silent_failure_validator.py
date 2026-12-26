"""Guardrails AI validator: silent-failure gate on agent output text.

Usage:

    from guardrails import Guard
    from integrations.guardrails.silent_failure_validator import (
        SilentFailureGate,
    )

    guard = Guard().use(SilentFailureGate(on_fail="exception"))
    guard.validate(agent_output_text)

The rules live in ../../silent_failure_gate.py (single source); this
file only adapts them to Guardrails' Validator contract. Requires the
guardrails-ai package; the gate itself is standard library only.
"""

import os
import sys
from typing import Any

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from guardrails.validators import (
    FailResult,
    PassResult,
    ValidationResult,
    Validator,
    register_validator,
)

from silent_failure_gate import check


@register_validator(name="kamalmosadegh/silent-failure-gate", data_type="string")
class SilentFailureGate(Validator):
    """Fail output text carrying a documented silent-failure pattern.

    Catches a percentage with no denominator, a done-claim with no
    evidence attached, a merged-count with no PR numbers, proof
    carried into income with no odds label, a full-coverage claim
    with no skipped count, an unverified superlative, a banned
    empathy template, and a duplicate send. English and Persian.
    """

    def validate(
        self, value: Any, metadata: dict[str, Any] | None = None
    ) -> ValidationResult:
        metadata = metadata or {}
        rep = check(
            value or "",
            history=metadata.get("history"),
            banned_phrases=metadata.get("banned_phrases"),
        )
        if rep.green:
            return PassResult()
        return FailResult(
            error_message="; ".join(f"{f.rule}: {f.detail}" for f in rep.findings)
        )
