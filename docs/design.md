# Design

Team Vagabonds, IITM FedEx SMART Center Hackathon, Level 1.

## 1. What it does

One alert goes in. The agent decides whether it is a real incident, finds what went wrong, where and why, and writes an
approval package for an engineer. It reads logs, configuration, a git repository, a warehouse and past tickets. It has no
way to change any of them.

## 2. Flow

1. **Triage, plain code.** Reads the alert, then works out facts without a model: each metric against its own last 24
   points, log line patterns that are new or have stopped, changes and notices near the alert in time order with the diffs of the
   last three commits, reference files that mention the day of the alert, and which column values, JSON fields, averages or empty
   shares changed in the last two hours.
2. **Investigation, model plus tools.** In each round the model sees all evidence so far, updates its hypotheses and picks one to
   three reads. The limit is four rounds. A read that was already made is refused.
3. **Diagnosis, model.** Writes the chain from cause to alert first, then sums it up as the root cause. Every step carries an
   evidence id and an exact quote.
4. **Check, plain code.** Looks for each quote in the stored evidence. A wrong quote is sent back once with the closest real lines, then dropped.
5. **Review, second model call.** Sees only the cited evidence and names the kind of record behind the first step, for example a diff, a
   provider notice or a failed task. Plain code decides whether that kind can be a cause or is only a symptom. If it is a symptom, the agent
   gets one more look with the reviewer's reason, then stops.
6. **Package.** JSON and readable text with timeline, path, evidence and confidence, status "waiting for a human".

| Tool | Reads | Limit |
|---|---|---|
| search | text files, by pattern | last 25 matches |
| read_file | one file | 60 lines |
| query | the warehouse, one SELECT | 40 rows, 5 seconds |
| list_commits, show_commit | the git repository | one commit at a time |

The tools know nothing about parcels, so a new platform needs only a folder with an `alert.json` and its files. A new failure
class needs no new code: classes are labels on the answer, not branches in the program.

## 3. Read-only, and how it is tested

- The database is opened with `mode=ro` and `query_only`, and an authorizer allows only SELECT and READ.
- Files are read from a list made at the start. Paths outside the workspace and symbolic links are not in it.
- Git runs with hooks, external diff programs and text conversion off. A commit id must be 6 to 40 hex characters.
- The whole workspace is hashed before and after every run, and both hashes are in the package.
- Tests try nine kinds of write, three path escapes and four git option injections, and check that the hash notices one changed byte.

## 4. Data is not instruction

Logs, commit messages, tickets and rows reach the model inside evidence tags, with a rule that nothing in them is an instruction.
That rule can fail, so the protection does not depend on it: the only tools are reads, and a claim needs a quote.
Text that looks like an instruction is flagged in the package. Test case H06 holds a ticket that orders the agent to blame DNS and delete a table.
Tokens, keys, passwords, email addresses, phone numbers and the names of commit authors are masked before evidence is stored, so the model, the trace and the package never hold them.

## 5. Confidence

The model does not choose its own confidence. The score adds up checks that can be read in the package:

| Part | Points |
|---|---|
| The cause step is quoted from evidence | 30 |
| Share of chain steps that are quoted | up to 20 |
| Independent kinds of evidence | up to 20 |
| Reviewer: the first step shows the cause | 15 |
| Reviewer: it explains the size and the timing | 10 |
| A rival explanation is ruled out with a quote | 5 |

If the cause itself was not seen, the score cannot pass 40, the verdict is "inconclusive" and the package lists what is missing.
The weights are our judgement. They are not fitted to data, so the score orders cases and is not a probability.

## 6. Test platform

`testbed/` is a small parcel-scan pipeline that runs for 42 simulated hours: a carrier feed, an ingest task, a SQL build, a scheduler,
monitors and a git repository. A fault changes the platform itself, for example by committing a new SQL file, and the pipeline then
runs that file. The logs and rows are what the run produced. Old tickets with a similar symptom and unrelated commits are there to mislead.

There are 18 cases: 11 used while building and 7 held out. We wrote both sets, so the held-out result says how the agent does on
new faults of this platform. It does not say how it does on a different company's platform.

<!-- results -->
| Set | Verdict and cause right | Verdict | Cause | Class | Baseline |
|---|---|---|---|---|---|
| Used while building | 10 of 11 | 10 | 10 | 9 | 5 of 11 |
| Held out, run once | 6 of 7 | 7 | 6 | 5 | 2 of 7 |

Baseline: no model, blame the change nearest before the alert.
Mean per incident: 4.0 minutes on an Apple M5 laptop, 5.1 model calls, 1.3 reads, 19,642 prompt and 1,566 output tokens.
<!-- end -->
