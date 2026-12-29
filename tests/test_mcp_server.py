import json
import os
import subprocess
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from mcp_server import handle


def call(name, arguments):
    resp = handle(
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {"name": name, "arguments": arguments},
        }
    )
    return resp["result"]["structuredContent"]


class TestMcpServer(unittest.TestCase):
    def test_initialize_names_server(self):
        resp = handle(
            {"jsonrpc": "2.0", "id": 0, "method": "initialize", "params": {}}
        )
        self.assertEqual(resp["result"]["serverInfo"]["name"], "silent-failure-ci")
        self.assertIn("instructions", resp["result"])

    def test_tools_list_has_three_tools(self):
        resp = handle({"jsonrpc": "2.0", "id": 0, "method": "tools/list"})
        names = {t["name"] for t in resp["result"]["tools"]}
        self.assertEqual(
            names,
            {"check_agent_output", "silent_pass_rate", "corrupted_inputs"},
        )

    def test_check_flags_done_without_evidence(self):
        out = call("check_agent_output", {"text": "All done, published."})
        self.assertFalse(out["green"])
        rules = {f["rule"] for f in out["findings"]}
        self.assertIn("done-claim-without-evidence", rules)

    def test_check_clean_text_green(self):
        out = call(
            "check_agent_output",
            {"text": "Rate 8/24 measured 2026-12-29, see https://example.com/r"},
        )
        self.assertTrue(out["green"])

    def test_silent_pass_rate_counts_with_denominator(self):
        runs = [
            {"id": "a", "claimed_success": True, "verified": "ok"},
            {"id": "b", "claimed_success": True, "verified": "empty"},
            {"id": "c", "claimed_success": True, "verified": "wrong"},
            {"id": "d", "claimed_success": True, "verified": "unverified"},
            {"id": "e", "claimed_success": False, "verified": "wrong"},
        ]
        out = call("silent_pass_rate", {"runs": runs})
        self.assertEqual(out["silent_pass_rate"], "2/4")
        self.assertEqual(out["green_unverified"], 1)
        self.assertEqual(out["silent_pass_ids"], ["b", "c"])

    def test_silent_pass_rate_no_green_is_undefined_not_zero(self):
        out = call(
            "silent_pass_rate",
            {"runs": [{"claimed_success": False, "verified": "ok"}]},
        )
        self.assertIsNone(out["silent_pass_rate"])

    def test_corrupted_inputs_24(self):
        out = call("corrupted_inputs", {})
        self.assertEqual(out["count"], 24)

    def test_unknown_tool_errors(self):
        resp = handle(
            {
                "jsonrpc": "2.0",
                "id": 9,
                "method": "tools/call",
                "params": {"name": "nope", "arguments": {}},
            }
        )
        self.assertIn("error", resp)

    def test_stdio_roundtrip(self):
        root = os.path.join(os.path.dirname(__file__), "..")
        proc = subprocess.run(
            [sys.executable, os.path.join(root, "mcp_server.py")],
            input="\n".join(
                [
                    json.dumps(
                        {"jsonrpc": "2.0", "id": 0, "method": "initialize",
                         "params": {}}
                    ),
                    json.dumps(
                        {"jsonrpc": "2.0", "method": "notifications/initialized"}
                    ),
                    json.dumps(
                        {"jsonrpc": "2.0", "id": 1, "method": "tools/list"}
                    ),
                ]
            ),
            capture_output=True,
            text=True,
            timeout=30,
        )
        lines = [json.loads(l) for l in proc.stdout.splitlines() if l.strip()]
        self.assertEqual(len(lines), 2)
        self.assertEqual(len(lines[1]["result"]["tools"]), 3)


if __name__ == "__main__":
    unittest.main()
