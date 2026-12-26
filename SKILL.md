---
name: silent-failure-gate
description: Gate an agent's outgoing claims against documented silent-failure classes before send/publish/report. Deterministic text checks plus state hooks. Built from a 5-week census of one production agent (~119 documented failures, 14 classes, 10 of 14 ruled classes recurred after the rule).
---

# Silent Failure Gate

Rule zero: a claim without a denominator is a silent failure in progress.

## Before any send, publish, or done-report

1. Run the text gate on the exact outgoing text:
   `python3 silent_failure_gate.py < draft.txt`
   Exit 1 = fix the claim or attach the evidence. Never edit the checker
   to pass your own text.
2. State hooks (the text gate cannot see these; you must):
   - Duplicate: search the thread/seen-list for the same target in 24h.
     One owner per outward send.
   - Closed line: check the user's latest instruction and closed list.
     Latest instruction beats any schedule.
   - Fresh read: counts and status words (merged/landed/open) come from
     the source record now, never from a summary or a parallel run.
   - Coverage: report sent/returned/rejected; blocked items are named.
3. Print the contract lines: tier of each number (cash/proof/visibility),
   sent/returned/rejected, skipped checks by name. Green with skips is
   not green.

## Census (weekly)

Feed 24 corrupted inputs across the classes; count silent passes.
Target 0/24. A week with no census is a silent failure.
