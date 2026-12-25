"""Demo document pipeline: before-check vs after-check behaviour.

Before: no validation. Empty text, missing text field, and truncated docs
report success. Corrupted bytes raise. That is the classic silent pass.
After: validate first; every bad input is rejected loudly.
"""


def pipeline_before(payload):
    text = payload.get("text", "") if isinstance(payload, dict) else ""
    if "\x00" in text:
        raise ValueError("corrupt bytes")
    return {"ok": True, "chars": len(text), "rows": len(payload.get("rows") or [])}


def pipeline_after(payload):
    if not isinstance(payload, dict) or "text" not in payload:
        raise ValueError("missing text field")
    text = payload["text"]
    if not text or "\x00" in text or payload.get("truncated"):
        raise ValueError("empty/corrupt/truncated input")
    return {"ok": True, "chars": len(text), "rows": len(payload.get("rows") or [])}


if __name__ == "__main__":
    import json
    import sys

    try:
        payload = json.loads(sys.stdin.read())
        print(json.dumps(pipeline_before(payload)))
    except Exception as exc:
        print(str(exc), file=sys.stderr)
        raise SystemExit(1)
