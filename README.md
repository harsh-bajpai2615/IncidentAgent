# Incident agent

Entry for the IITM FedEx SMART Center Hackathon, Levels 1 and 2, by Team Vagabonds: Harsh Bajpai, Manas Bharadia, Diksha Pathak.

We give it one alert and read access to a data platform, and it decides whether the alert is a real incident, finds what went wrong, where and why, and
recommends the change that removes the cause, with the risks, impact, checks and a tested way back as well. After that it stops, and a person approves,
rejects or sends the package back. The agent has no way to change the platform, and even the approval does not apply anything.

## Run it

Needs Python 3.10 or later, git and [Ollama](https://ollama.com). No Python packages, no API key, no cost.

```
./run.sh
```

This pulls the model once (6.6 GB) and runs the tests, then it breaks a small test platform and works on the alert which that raises.

The live demo is a local page where you start a run, watch the reads, open the evidence and decide:

```
./run.sh desk
```

To work on your own incident:

```
./run.sh path/to/folder
```

The folder needs an `alert.json` or `signal.json` with a message and a time. Everything else is optional and the agent finds it by itself, like text and
JSON logs, configuration, Terraform, SQLite databases, CSV metrics, git repositories, notes and event files. Each run writes to `results/<folder name>/`:

| File | What it is |
|---|---|
| `approval_package.md` | the diagnosis and the recommendation for a person to read |
| `approval_package.json` | the same with evidence, both patches, usage and the read-only check |
| `trace.jsonl` | every plan, read, rejected claim, recommendation and review, in order |
| `decisions.jsonl` | what a person decided, when, and on which exact package |
| `change.patch`, `rollback.patch` | written only after approval, for the engineer to apply |

## Decide

On the page, or in the terminal:

```
python3 -m agent.gate results/D06 approve --by "your name"
python3 -m agent.gate results/D06 send back --by "your name" --note "was the page size changed on purpose?"
```

If a package was sent back, the agent investigates it again the next time it runs on that folder, and the note goes in as an open question.

## What is in the repository

| Folder | Contents |
|---|---|
| `agent/` | the agent, the approval gate and the page |
| `testbed/` | a parcel-scan pipeline that really runs, a second platform in another style, and 26 incidents |
| `evaluation/` | the scorer, the rehearsal of approved changes, a baseline without a model |
| `tests/` | read-only, masking, claims, triage, patches, gate and page |
| `docs/design.md` | the design document |
| `docs/slides.pdf` | the presentation |
| `samples/` | packages and traces from the runs reported below |

## Results

<!-- results -->
| Set | Verdict and cause right | Class right | Remedy right | Wrong remedy suggested for approval |
|---|---|---|---|---|
| Used while building | 13 of 13 | 12 of 13 | 12 of 13 | 0 |
| Held out in Level 1 | 6 of 7 | 5 of 7 | 5 of 7 | 1 |
| New for Level 2, run once | 6 of 6 | 5 of 6 | 5 of 6 | 0 |

11 of 11 changes that could be replayed on the running platform cleared the alert, and the alert came back after the rollback.
For D09, H06, N01 the edit did not fit the files even after a retry. It counts as wrong, and the agent itself suggested to send it back.
Baseline without a model, blame the change nearest before the alert: 7 of 18 on the first 18.
Mean per incident: 5.2 minutes on an Apple M5 laptop, 6.9 model calls, 1.2 reads, 22,204 prompt and 2,445 output tokens.

| Incident | Verdict | Cause | Class | Confidence | Remedy | Judged by | Agent suggests |
|---|---|---|---|---|---|---|---|
| D01 | incident, right | right | schema_or_contract, right | 100 | edit_files, right | replayed | approve |
| D02 | incident, right | right | sql_or_transformation, right | 95 | edit_files, right | replayed | approve |
| D03 | incident, right | right | auth_or_connectivity, right | 95 | restore_access_or_quota, right | replayed | approve |
| D04 | incident, right | right | cloud_service, right | 100 | wait_for_provider, right | read, cannot be replayed | approve |
| D05 | incident, right | right | infrastructure_or_config, right | 100 | edit_files, right | replayed | approve |
| D06 | incident, right | right | infrastructure_or_config, right | 100 | edit_files, right | replayed | approve |
| D07 | incident, right | right | data_quality, right | 75 | fix_at_source, right | read, cannot be replayed | approve |
| D08 | incident, right | right | framework_or_code, right | 93 | edit_files, right | replayed | approve |
| D09 | incident, right | right | pipeline, right | 100 | edit_files, **wrong** | no working patch | send back |
| D10 | false alarm, right | right | pipeline, **wrong** | 95 | no_change, right | leaves the platform alone | approve |
| D11 | false alarm, right | right | infrastructure_or_config, right | 93 | adjust_monitor, right | replayed | approve |
| C01 | incident, right | right | infrastructure_or_config, right | 88 | edit_files, right | read, cannot be replayed | approve |
| C02 | incident, right | right | api_or_rate_limit, right | 95 | edit_files, right | read, cannot be replayed | approve |
| H01 | incident, right | right | auth_or_connectivity, right | 95 | renew_credential, right | replayed | approve |
| H02 | incident, right | right | schema_or_contract, **wrong** | 100 | edit_files, right | replayed | approve |
| H03 | incident, right | right | data_quality, right | 100 | fix_at_source, **wrong** | read, cannot be replayed | approve |
| H04 | incident, right | right | infrastructure_or_config, right | 95 | edit_files, right | replayed | approve |
| H05 | inconclusive, right | **wrong** | pipeline, right | 40 | hold, right | holds back | send back |
| H06 | incident, right | right | infrastructure_or_config, right | 95 | edit_files, **wrong** | no working patch | send back |
| H07 | false alarm, right | right | pipeline, **wrong** | 100 | no_change, right | leaves the platform alone | approve |
| N01 | incident, right | right | schema_or_contract, right | 90 | edit_files, **wrong** | no working patch | send back |
| N02 | incident, right | right | sql_or_transformation, right | 100 | edit_files, right | replayed | send back |
| K01 | incident, right | right | framework_or_code, right | 100 | edit_files, right | read, cannot be replayed | approve |
| K02 | incident, right | right | auth_or_connectivity, right | 95 | edit_files, right | read, cannot be replayed | approve |
| K03 | incident, right | right | auth_or_connectivity, right | 95 | renew_credential, right | read, cannot be replayed | approve |
| K04 | false alarm, right | right | data_quality, **wrong** | 95 | no_change, right | leaves the platform alone | approve |
<!-- end -->

H03 is the one wrong remedy that the agent suggested to approve. It asks the carrier to send the weights with a dot again, but our answer key was written
before the run and it expects a change on our side, so we have counted it as wrong.

Wherever the platform can run, we replay the remedy, so a fresh copy of the incident gets the recommended change six hours in and the change is taken back
three runs later. It is right only if the alert stops and then returns. Where nothing can be replayed, we read the recommendation against the answer key.

Repeat them with:

```
python3 -m testbed
evaluation/run_set.sh results $(ls workspaces)
python3 -m evaluation
python3 -m evaluation.rehearse
```

## Usage declaration

| | |
|---|---|
| Model | Qwen 3.5 9B, 4-bit, through Ollama on the same machine (Apache 2.0) |
| Settings | temperature 0, seed 11, context 24,576 tokens, thinking off |
| Prompts | all in `agent/investigate.py` and `agent/remedy.py` |
| External services | none. No data leaves the machine |
| Tokens and tool calls | in every `approval_package.json` under `usage` |
| Built with | Claude Code as a coding assistant |

## Limits

- We made both the test platforms ourselves, so the score says little about a platform with other tools and habits.
- The second platform is written from templates and it does not run, so its remedies are read and not replayed.
- The scratch copy shows that a change applies, stays valid and can be taken back, but it does not run the platform's code, so an engineer still has to test it.
- The database tool reads SQLite, so BigQuery or Postgres will need one more read function in `agent/sources.py`.
- Triage looks 48 hours back for changes and 12 hours back for diffs, so if the cause is older than that then the model has to find it.
- The confidence score only puts the cases in an order, and it is not a probability.
