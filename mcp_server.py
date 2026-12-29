"""Local MCP server wrapping the silent-failure gate core.

One engine, two listings: the GitHub Action (action.yml) and this
stdio MCP server run the same checks in silent_failure_gate.py and
silent_failure_ci.py. Nothing here calls a model, opens a network
socket, or runs a command you did not hand it as data. It counts.

Tools:
  check_agent_output   gate rules over one outgoing text
  silent_pass_rate     green runs verified bad / all green runs
  corrupted_inputs     the 24 bad inputs the CI census feeds a pipeline

Stdlib only. JSON-RPC 2.0 over stdio, newline-delimited.
"""

import json
import sys

from silent_failure_ci import corrupted_inputs
from silent_failure_gate import check

SERVER_NAME = "silent-failure-ci"
SERVER_VERSION = "1.1.0"
PROTOCOL_VERSION = "2025-06-18"

INSTRUCTIONS = (
    "Use check_agent_output before sending or publishing an agent's "
    "result: it flags done-claims with no evidence, percentages with "
    "no denominator, coverage claims with no skipped count, and "
    "duplicate sends. Use silent_pass_rate to turn a batch of green "
    "runs plus independent verification into one number with its "
    "denominator: green runs verified empty, wrong, or incomplete, "
    "divided by all green runs. Unverified green runs are counted "
    "and named, never folded into the rate as if they were checked. "
    "Use corrupted_inputs to get the 24 bad inputs the CI census "
    "feeds a pipeline; a success report on any of them is a silent pass."
)

TOOLS = [
    {
        "name": "check_agent_output",
        "title": "Check agent output before it ships",
        "description": (
            "Run the eight deterministic gate rules over one piece of "
            "agent output text. Flags a percentage with no x/y, a "
            "done-claim with no URL/id/count attached, a merged-count "
            "with no PR numbers, proof carried into income with no "
            "odds label, a full-coverage claim with no skipped count, "
            "an unverified superlative, a banned template phrase, and "
            "duplicate sends. Returns findings plus checks_run and "
            "skipped checks, so green with skips is visible."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "text": {
                    "type": "string",
                    "description": "The agent output text to check.",
                },
                "history": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": (
                        "Optional previous sends. When given, an exact "
                        "repeat of one of them is flagged."
                    ),
                },
            },
            "required": ["text"],
        },
        "annotations": {
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": False,
        },
    },
    {
        "name": "silent_pass_rate",
        "title": "Silent-pass rate with denominator",
        "description": (
            "Compute the silent-pass rate for a batch of AI runs: "
            "green runs independently verified empty, wrong, or "
            "incomplete, divided by all green runs. Each run needs "
            "claimed_success and a verified verdict of ok, empty, "
            "wrong, incomplete, or unverified. Unverified green runs "
            "stay in the denominator and are reported separately; "
            "they are not counted as passes or failures."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "runs": {
                    "type": "array",
                    "description": "One entry per run in the batch.",
                    "items": {
                        "type": "object",
                        "properties": {
                            "id": {"type": "string"},
                            "claimed_success": {"type": "boolean"},
                            "verified": {
                                "type": "string",
                                "enum": [
                                    "ok",
                                    "empty",
                                    "wrong",
                                    "incomplete",
                                    "unverified",
                                ],
                            },
                        },
                        "required": ["claimed_success", "verified"],
                    },
                }
            },
            "required": ["runs"],
        },
        "annotations": {
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": False,
        },
    },
    {
        "name": "corrupted_inputs",
        "title": "The 24 corrupted census inputs",
        "description": (
            "Return the 24 bad inputs the CI census feeds a pipeline: "
            "6 corrupted, 6 empty, 6 truncated, 6 missing a required "
            "field. Feed each one to your pipeline; every success "
            "report on them is a silent pass. Pair with the GitHub "
            "Action to fail the build on any silent pass."
        ),
        "inputSchema": {"type": "object", "properties": {}},
        "annotations": {
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": False,
        },
    },
]


def tool_check_agent_output(args):
    rep = check(args["text"], history=args.get("history"))
    return {
        "green": rep.green,
        "checks_run": rep.checks_run,
        "checks_skipped": rep.checks_skipped,
        "findings": [
            {"rule": f.rule, "detail": f.detail} for f in rep.findings
        ],
        "report": rep.render(),
    }


def tool_silent_pass_rate(args):
    runs = args["runs"]
    green = [r for r in runs if r["claimed_success"]]
    bad = [
        r for r in green if r["verified"] in ("empty", "wrong", "incomplete")
    ]
    unverified = [r for r in green if r["verified"] == "unverified"]
    verified_ok = [r for r in green if r["verified"] == "ok"]
    result = {
        "runs_total": len(runs),
        "green_runs": len(green),
        "silent_passes": len(bad),
        "silent_pass_ids": [r.get("id") for r in bad],
        "verified_ok": len(verified_ok),
        "green_unverified": len(unverified),
        "denominator": len(green),
    }
    if green:
        result["silent_pass_rate"] = f"{len(bad)}/{len(green)}"
        result["silent_pass_percent"] = round(100 * len(bad) / len(green), 1)
    else:
        result["silent_pass_rate"] = None
        result["note"] = "no green runs: rate undefined, not zero"
    if unverified:
        result["note"] = (
            f"{len(unverified)} green run(s) were never independently "
            "verified; the rate above is a floor, not the full count"
        )
    return result


def tool_corrupted_inputs(args):
    cases = corrupted_inputs()
    return {
        "count": len(cases),
        "inputs": [
            {"name": name, "payload": payload} for name, payload in cases
        ],
    }


HANDLERS = {
    "check_agent_output": tool_check_agent_output,
    "silent_pass_rate": tool_silent_pass_rate,
    "corrupted_inputs": tool_corrupted_inputs,
}


def handle(request):
    method = request.get("method", "")
    req_id = request.get("id")
    params = request.get("params") or {}

    if method == "initialize":
        result = {
            "protocolVersion": params.get(
                "protocolVersion", PROTOCOL_VERSION
            ),
            "capabilities": {"tools": {}},
            "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
            "instructions": INSTRUCTIONS,
        }
    elif method == "notifications/initialized":
        return None
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = {"tools": TOOLS}
    elif method == "tools/call":
        name = params.get("name")
        handler = HANDLERS.get(name)
        if handler is None:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32602, "message": f"unknown tool: {name}"},
            }
        try:
            output = handler(params.get("arguments") or {})
        except (KeyError, TypeError, ValueError) as exc:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [
                        {"type": "text", "text": f"bad arguments: {exc}"}
                    ],
                    "isError": True,
                },
            }
        result = {
            "content": [
                {"type": "text", "text": json.dumps(output, indent=2)}
            ],
            "structuredContent": output,
            "isError": False,
        }
    else:
        if req_id is None:
            return None
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {"code": -32601, "message": f"unknown method: {method}"},
        }
    return {"jsonrpc": "2.0", "id": req_id, "result": result}


def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            request = json.loads(line)
        except json.JSONDecodeError:
            continue
        response = handle(request)
        if response is not None:
            sys.stdout.write(json.dumps(response) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
