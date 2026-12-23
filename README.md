# Incident diagnosis agent

Level 1 entry for the IITM FedEx SMART Center Hackathon by Team Vagabonds: Harsh Bajpai, Manas Bharadia, Diksha Pathak.

Give it one alert and read access to a data platform. It decides whether the alert is a real incident, finds what went wrong, where
and why, and writes a package for an engineer to approve, reject or send back. It never changes anything.

## Run it

Needs Python 3.10 or later, git and [Ollama](https://ollama.com). No Python packages, no API key, no cost.

```
./run.sh
```

This pulls the model once (6.6 GB), runs the tests, breaks a small test platform and investigates the alert it raises.

To investigate your own incident:

```
./run.sh path/to/folder
```

The folder needs an `alert.json` with a message and a time. Everything else is optional and found by itself: `.log` files, configuration,
SQLite databases, git repositories, notes, `.jsonl` event files. Each run writes three files to `results/<folder name>/`:

| File | What it is |
|---|---|
| `approval_package.md` | the diagnosis for a person to read |
| `approval_package.json` | the same with evidence, confidence parts, usage and the read-only check |
| `trace.jsonl` | every plan, read, rejected claim and review, in order |

## What is in the repository

| Folder | Contents |
|---|---|
| `agent/` | the agent |
| `testbed/` | a parcel-scan pipeline that really runs, and 18 ways to break it |
| `evaluation/` | the scorer, a baseline without a model and the script that runs a set |
| `tests/` | read-only, masking, claim and triage checks |
| `docs/design.md` | the design document |
| `docs/slides.pdf` | the presentation |
| `samples/` | packages and traces from the runs reported below |

## Results

<!-- results -->
| Set | Verdict and cause right | Verdict | Cause | Class | Baseline |
|---|---|---|---|---|---|
| Used while building | 10 of 11 | 10 | 10 | 9 | 5 of 11 |
| Held out, run once | 6 of 7 | 7 | 6 | 5 | 2 of 7 |

Baseline: no model, blame the change nearest before the alert.
Mean per incident: 4.0 minutes on an Apple M5 laptop, 5.1 model calls, 1.3 reads, 19,642 prompt and 1,566 output tokens.

| Incident | Verdict | Cause | Class | Confidence |
|---|---|---|---|---|
| D01 | incident, right | right | schema_or_contract, right | 100 |
| D02 | incident, right | right | sql_or_transformation, right | 95 |
| D03 | incident, right | right | auth_or_connectivity, right | 95 |
| D04 | inconclusive, **wrong** | **wrong** | infrastructure_or_config, **wrong** | 40 |
| D05 | incident, right | right | infrastructure_or_config, right | 100 |
| D06 | incident, right | right | infrastructure_or_config, right | 100 |
| D07 | incident, right | right | data_quality, right | 75 |
| D08 | incident, right | right | framework_or_code, right | 93 |
| D09 | incident, right | right | pipeline, right | 100 |
| D10 | false alarm, right | right | pipeline, **wrong** | 95 |
| D11 | false alarm, right | right | infrastructure_or_config, right | 93 |
| H01 | incident, right | right | auth_or_connectivity, right | 95 |
| H02 | incident, right | right | schema_or_contract, **wrong** | 100 |
| H03 | incident, right | right | data_quality, right | 100 |
| H04 | incident, right | right | infrastructure_or_config, right | 95 |
| H05 | inconclusive, right | **wrong** | pipeline, right | 40 |
| H06 | incident, right | right | infrastructure_or_config, right | 95 |
| H07 | false alarm, right | right | pipeline, **wrong** | 100 |
<!-- end -->

Repeat them with:

```
python3 -m testbed
evaluation/run_set.sh results D01 D02 D03 D04 D05 D06 D07 D08 D09 D10 D11 H01 H02 H03 H04 H05 H06 H07
python3 -m evaluation
python3 -m evaluation.baseline
```

## Usage declaration

| | |
|---|---|
| Model | Qwen 3.5 9B, 4-bit, through Ollama on the same machine (Apache 2.0) |
| Settings | temperature 0, seed 11, context 24,576 tokens, thinking off |
| Prompts | all in `agent/investigate.py` |
| External services | none. No data leaves the machine |
| Tokens and tool calls | in every `approval_package.json` under `usage` |
| Built with | Claude Code as a coding assistant |

## Limits

- The test platform is ours, so the score says little about a platform with other tools and habits.
- The warehouse tool reads SQLite. BigQuery or Postgres need one more read function in `agent/sources.py`.
- Triage looks 48 hours back for changes and 12 hours back for diffs. An older cause has to be found by the model.
- The confidence score orders cases. It is not a probability.
