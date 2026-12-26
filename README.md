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

## Second module: the outgoing-text gate

Pipelines are not the only thing that reports success it did not earn.
Agents do it in plain text: "done, verified, published" when nothing
was saved, "67% confidence" with no denominator behind it, "all 33
posts read" when five were open and the rest sat behind a login.

`silent_failure_gate.py` checks an agent's outgoing text before it is
sent. It flags a percentage with no x/y, a done-claim with no evidence
attached, a merged-count with no PR numbers, proof carried into income
with no odds label, full-coverage claims with no skipped count, and
duplicate sends. English and Persian patterns, standard library only.

```bash
python3 silent_failure_gate.py < draft.txt   # exit 1 = do not send
python3 census.py                            # measured catch rate
```

Measured honestly: on 18 claims reconstructed from documented
incidents (five weeks, one production agent, ~119 recorded silent
failures in 14 classes), the gate catches 13/18. Reconstructed, not
independent. Clean controls: 5/5 green, 0 false positives on that set.
Of 107 rows counted in the census tables, text-testable classes hold
54/107; the rest are action and state failures no text checker can
see. `SKILL.md` covers those with state hooks. A wrong number carrying
a denominator still passes, and the census prints that limit instead
of hiding it.

## Tests

```bash
python3 -m unittest discover -s tests -v
```

Python standard library only. No dependencies, nothing to install.
