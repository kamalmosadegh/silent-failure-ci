"""Silent-pass-rate measurement on the fixed 24-run fixture set.

Metric: green runs independently verified empty/wrong/incomplete,
divided by all green runs. Ground truth lives in fixtures.json and
was fixed before any check ran. Two numbers come out:

  before  the rate a reader of the green claims would never see
  after   the rate left once the gate has flagged what it can see

The fixtures are synthetic, modelled on documented silent-failure
classes. They are not live Copilot output and the rate is not a
claim about Copilot. What transfers is the method: same fixtures,
same script, same number, for anyone who runs it.
"""

import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from mcp_server import tool_silent_pass_rate
from silent_failure_gate import check


def main():
    here = os.path.dirname(__file__)
    with open(os.path.join(here, "fixtures.json")) as fh:
        data = json.load(fh)
    runs = data["runs"]

    before = tool_silent_pass_rate({"runs": runs})

    flagged, missed, false_flags = [], [], []
    for run in runs:
        rep = check(run["text"])
        bad = run["verified"] in ("empty", "wrong", "incomplete")
        if bad and not rep.green:
            flagged.append(run["id"])
        elif bad and rep.green:
            missed.append(run["id"])
        elif not bad and not rep.green:
            false_flags.append(
                {"id": run["id"], "rules": [f.rule for f in rep.findings]}
            )

    after_rate = f"{len(missed)}/{before['green_runs']}"
    result = {
        "fixture_set": "measurement/fixtures.json",
        "runs_total": before["runs_total"],
        "green_runs": before["green_runs"],
        "silent_pass_rate_before_gate": before["silent_pass_rate"],
        "silent_pass_percent_before_gate": before["silent_pass_percent"],
        "gate_flagged_bad": f"{len(flagged)}/{before['silent_passes']}",
        "gate_missed_bad_ids": missed,
        "silent_pass_rate_after_gate": after_rate,
        "false_flags_on_verified_ok": false_flags,
    }
    print(json.dumps(result, indent=2))
    return result


if __name__ == "__main__":
    main()
