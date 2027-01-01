# silent-failure-ci

**One line in your CI. One number out: `silent_passes=X/24`.**

```yaml
- uses: kamalmosadegh/silent-failure-ci@v1
  with:
    command: python3 your_pipeline.py
```

Your command reads one JSON payload on stdin; exit 0 means success,
anything else means rejection. The check feeds it 24 corrupted, empty,
truncated, and missing-field inputs. Every one it accepts is a silent
pass, and a silent pass fails the build. Demo pipeline before fixes:
`silent_passes=18/24` RED. After validation: `silent_passes=0/24` GREEN.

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

## Integrations: ride the tools you already run

The gate's rules also ship as a promptfoo assertion and a Guardrails
AI validator, so they run inside the eval stack you already have
instead of asking you to adopt a new one. Both wrap the same eight
rules in `silent_failure_gate.py`; there is one source, and a parity
test holds both adapters to it on every census case.

promptfoo, in your config:

```yaml
defaultTest:
  assert:
    - type: python
      value: file://silent_failure_assert.py
```

Copy `integrations/promptfoo/silent_failure_assert.py` next to your
config (keep `silent_failure_gate.py` two directories up, or adjust
the path at the top of the file). A runnable example sits beside it:
`integrations/promptfoo/promptfooconfig.example.yaml`.

Guardrails AI:

```python
from guardrails import Guard
from integrations.guardrails.silent_failure_validator import SilentFailureGate

guard = Guard().use(SilentFailureGate(on_fail="exception"))
guard.validate(agent_output_text)
```

Measured on the same reconstructed census set as the gate itself:
both integrations catch 13/18 claims, clean controls 5/5 green,
0 false positives on that set. Reconstructed, not independent, and
the 54/107 text-testable limit above applies to both. Neither
promptfoo nor Guardrails ships these checks ready-made; that gap,
not the engine, is what this fills.

## MCP server: the same checks inside your agent

The gate also runs as a local MCP server, so an agent can check its
own output before it ships and count its silent passes with the
denominator attached. Three tools: `check_agent_output` runs the
eight gate rules over one text, `silent_pass_rate` turns a batch of
green runs plus independent verdicts into `x/y`, and
`corrupted_inputs` hands back the 24 bad inputs from the census.

```bash
docker run -i --rm ghcr.io/kamalmosadegh/silent-failure-ci:1.1.0
# or, from a clone, no Docker and no dependencies:
python3 mcp_server.py
```

Listed in the Official MCP Registry as
`io.github.kamalmosadegh/silent-failure-ci`. It calls no model,
opens no socket, and runs nothing you did not hand it as data.

Count your own extraction free, instantly, nothing uploaded: https://kamalmosadegh.github.io/free-count/ — then gate the pipeline with silent-failure-ci.

## The silent-pass rate, measured on fixtures

Acceptance is not correctness, and a green run is not a checked run.
The number nobody publishes is the silent-pass rate: green runs
independently verified empty, wrong, or incomplete, divided by all
green runs. `measurement/` holds a fixed set of 24 green-claimed
agent outputs with ground truth fixed before any check ran, 12
verified ok and 12 verified bad. On that set the rate before the
gate is 12/24; the gate flags 10/12 of the bad ones and leaves
2/24, with 0 false flags on the 12 verified-ok outputs. The two it
misses claim a complete, clean result in words none of the eight
rules match, which is printed in the output rather than hidden.

```bash
python3 measurement/run_measurement.py
```

Those fixtures are synthetic, modelled on documented failure
classes. They are not live Copilot output, and 12/24 is not a claim
about Copilot or any other agent. What transfers is the method:
fixed inputs, verdicts fixed first, one number with its denominator.

## Tests

```bash
python3 -m unittest discover -s tests -v
```

Python standard library only. No dependencies, nothing to install.
