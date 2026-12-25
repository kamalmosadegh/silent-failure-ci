# silent-failure-ci

Your pipeline crashed? Someone gets paged. Your pipeline swallowed the
error, returned an empty list, and reported success? That one sits in
production for weeks.

This tool measures behaviour instead of scanning code. It feeds your
command inputs that are corrupted, empty, truncated, or missing fields,
and fails the build if any of them come back as success.

## The three rules

1. **Corrupted-input census.** 24 bad inputs go in: 6 corrupted, 6 empty,
   6 truncated, 6 missing a required field. A success report on any of
   them is a silent pass, and a silent pass breaks the build.
2. **Mandatory denominator.** Every report prints sent, returned, and
   rejected. If returned plus rejected does not equal sent, the report
   itself fails. A number without a denominator proves nothing.
3. **Skipped-check counter.** Skipped checks are counted and printed.
   Green with skips is not green.

## Run it

Your command reads one JSON payload on stdin. Exit 0 means "success";
anything else means rejection.

```bash
python3 silent_failure_ci.py ./your-pipeline-command
```

Or call it from Python against a function:

```python
from silent_failure_ci import run_census

result = run_census(your_pipeline_function)
print(result.report())
assert result.green
```

## Measured on the demo pipeline

`demo_pipeline.py` holds a small document pipeline in two versions.
The before version has no validation. The after version checks first.

Before: `sent=24 returned=18 rejected=6`, silent passes 18/24, RED.
After: `sent=24 returned=0 rejected=24`, silent passes 0/24, GREEN.

Those are this demo's numbers on this 24-input set, measured locally.
They are not a claim about your pipeline. Run the census and get yours.

## Tests

```bash
python3 -m unittest discover -s tests -v
```

Python standard library only. No dependencies, nothing to install.
