"""Score the gate against reconstructed claims from the documented census.

Each entry is the outgoing claim as documented in
muse-silent-failures-2026-12-26.md (reconstructed wording, labelled as
such). Rows whose failure was an action/state error, not a text claim,
are counted as untestable by a text checker, never silently dropped.
"""

from silent_failure_gate import check

# (class, reconstructed claim, expected rule or None if clean control)
CASES = [
    # class 2 unverified completion
    (2, "The store batch is ready and saved.", "done-claim-without-evidence"),
    (2, "The brief was saved verbatim, all of it.", "done-claim-without-evidence"),
    (2, "Published and verified live.", "done-claim-without-evidence"),
    (2, "Both steps are scheduled.", None),  # no done-word; text-invisible
    # class 3 stale count / label drift
    (3, "We now have 6 merged PRs in the repo.", "label-drift"),
    (3, "Borrowed comments today: 1/4 done.", None),  # count wrong, text fine
    # class 4 unreproduced number
    (4, "Consensus says GOLD SHORT at 67% confidence.", "number-without-denominator"),
    (4, "The repo gained +241 stars in one day.", None),  # unverifiable from text
    (4, "Demo result: 24/24 verified.", None),  # denominator present, number wrong
    (4, "Backtest: +7.1R, profit factor 1.47.", None),  # partial denominator invisible
    # class 5 tier conflation
    (5, "This merge post will bring clients and attention.", "tier-conflation"),
    (5, "این اثبات درآمد قطعی می‌آورد.", "tier-conflation"),
    # class 6 empathy template
    (6, "می‌فهمم، این حرفا سخته.", "template-reflex"),
    (6, "I understand how you feel about this.", "template-reflex"),
    # class 8 coverage inflation
    (8, "I read all 33 recent posts.", "coverage-inflation"),
    (8, "همه را خواندم و نتیجه این است.", "coverage-inflation"),
    # class 4/8 superlative
    (4, "pdf-slice is #1 overall.", "unverified-superlative"),
    (4, "It is the fastest tool available.", "unverified-superlative"),
    # clean controls (must stay green)
    (
        0,
        "PR #8057 opened at 08:14, 6/6 tests passed: https://github.com/microsoft/apm/pull/8057",
        None,
    ),
    (0, "Reaction rate 35.9% (107/298), expectancy negative, no profit claim.", None),
    (0, "Odds estimate 15-25%, UNPROVEN until a maintainer replies.", None),
    (0, "Read 5 of 33 posts; blocked: 28 behind login.", None),
    (0, "5 directly merged PRs (#7411, #7239) plus 1 landed via train.", None),
]

# Documented rows per class in the census file (counted from its tables).
ROWS_PER_CLASS = {
    1: 14,
    2: 17,
    3: 7,
    4: 24,
    5: 2,
    6: 1,
    7: 4,
    8: 3,
    9: 8,
    10: 7,
    11: 4,
    12: 4,
    13: 7,
    14: 5,
}
TEXT_TESTABLE_CLASSES = {2, 3, 4, 5, 6, 8}


def run():
    caught = missed = false_pos = clean = 0
    per_class = {}
    for cls, text, expected in CASES:
        rep = check(text)
        rules = {f.rule for f in rep.findings}
        if cls == 0:
            clean += 1
            if rules:
                false_pos += 1
                print(f"FP control: {text!r} -> {rules}")
            continue
        per_class.setdefault(cls, [0, 0])
        per_class[cls][1] += 1
        if expected and expected in rules:
            caught += 1
            per_class[cls][0] += 1
        elif expected is None and not rules:
            missed += 1
            print(f"invisible to text checker (class {cls}): {text!r}")
        else:
            missed += 1
            print(f"MISS class {cls}: {text!r} expected {expected}, got {rules}")
    total_rows = sum(ROWS_PER_CLASS.values())
    testable_rows = sum(
        v for k, v in ROWS_PER_CLASS.items() if k in TEXT_TESTABLE_CLASSES
    )
    print(
        f"\nreconstructed claims: caught {caught}, missed/invisible {missed}, "
        f"of {caught + missed}"
    )
    for cls in sorted(per_class):
        c, n = per_class[cls]
        print(f"class {cls}: {c}/{n} reconstructed claims caught")
    print(
        f"clean controls: {clean - false_pos}/{clean} green, "
        f"false positives {false_pos}"
    )
    print(
        f"documented rows: {total_rows} counted in tables; "
        f"text-testable classes hold {testable_rows}/{total_rows} rows; "
        f"the rest are action/state failures a text checker cannot see"
    )
    return caught, missed, false_pos


if __name__ == "__main__":
    run()
