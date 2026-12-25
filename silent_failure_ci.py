"""Silent-failure CI law: measure behaviour, not code shape.

Three rules:
1. Corrupted-input census: inject corrupted/empty/truncated/missing inputs;
   a target that reports success on them fails the build.
2. Mandatory denominator: every report prints sent/returned/rejected;
   a missing denominator is a failure.
3. Skipped-check counter: skipped checks are counted and printed;
   green with skips is not green.

Python stdlib only.
"""
from __future__ import annotations

import json
import subprocess
import sys
from dataclasses import dataclass, field
from typing import Callable, Iterable, Optional


@dataclass
class CensusResult:
    sent: int = 0
    returned: int = 0
    rejected: int = 0
    silent_passes: list = field(default_factory=list)
    skipped_checks: int = 0

    @property
    def denominator_present(self) -> bool:
        return self.sent > 0 and (self.returned + self.rejected) == self.sent

    @property
    def green(self) -> bool:
        return (
            self.denominator_present
            and not self.silent_passes
            and self.skipped_checks == 0
        )

    def report(self) -> str:
        lines = [
            f"sent={self.sent} returned={self.returned} rejected={self.rejected}",
            f"silent_passes={len(self.silent_passes)}/{self.sent}",
            f"skipped_checks={self.skipped_checks}",
        ]
        if not self.denominator_present:
            lines.append("FAIL: missing denominator (returned+rejected != sent)")
        if self.silent_passes:
            lines.append(f"FAIL: silent passes on {self.silent_passes}")
        if self.skipped_checks:
            lines.append("FAIL: green with skips is not green")
        lines.append("GREEN" if self.green else "RED")
        return "\n".join(lines)


def corrupted_inputs() -> list[tuple[str, object]]:
    """24 bad inputs: 6 each of corrupted, empty, truncated, missing-field."""
    cases: list[tuple[str, object]] = []
    for i in range(6):
        cases.append((f"corrupted-{i}", {"text": f"\x00\xff bad bytes {i}", "rows": "NaN"}))
    for i in range(6):
        cases.append((f"empty-{i}", {"text": "", "rows": []}))
    for i in range(6):
        cases.append((f"truncated-{i}", {"text": "half a docum", "rows": [{"a": 1}], "truncated": True}))
    for i in range(6):
        cases.append((f"missing-{i}", {"rows": [{"a": 1}]}))  # no text field
    return cases


def run_census(target: Callable[[object], object],
               cases: Optional[Iterable[tuple[str, object]]] = None,
               skipped_checks: int = 0) -> CensusResult:
    """Target signals rejection by raising or returning a falsy/'error' result.
    Returning a success-looking result on a bad input is a silent pass."""
    result = CensusResult(skipped_checks=skipped_checks)
    for name, payload in (cases if cases is not None else corrupted_inputs()):
        result.sent += 1
        try:
            out = target(payload)
        except Exception:
            result.rejected += 1
            continue
        if out is None or out is False or (isinstance(out, dict) and out.get("error")):
            result.rejected += 1
        else:
            result.returned += 1
            result.silent_passes.append(name)
    return result


def run_command_census(argv: list[str],
                       cases: Optional[Iterable[tuple[str, object]]] = None) -> CensusResult:
    """Feed each bad input as JSON on stdin; exit 0 = success claim."""
    result = CensusResult()
    for name, payload in (cases if cases is not None else corrupted_inputs()):
        result.sent += 1
        proc = subprocess.run(argv, input=json.dumps(payload),
                              capture_output=True, text=True, timeout=30)
        if proc.returncode == 0:
            result.returned += 1
            result.silent_passes.append(name)
        else:
            result.rejected += 1
    return result


def main(argv: Optional[list[str]] = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv:
        print("usage: silent_failure_ci.py <command> [args...]  "
              "# command reads JSON on stdin, exit 0 = success", file=sys.stderr)
        return 2
    result = run_command_census(argv)
    print(result.report())
    return 0 if result.green else 1


if __name__ == "__main__":
    raise SystemExit(main())
