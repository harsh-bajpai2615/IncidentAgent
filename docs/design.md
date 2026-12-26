# Design

Team Vagabonds, IITM FedEx SMART Center Hackathon, Levels 1 and 2.

## 1. What it does

One alert goes in, and the agent decides whether it is a real incident, finds what went wrong, where and why, and recommends the change that removes the
cause, with the impact, risks, checks and rollback as well. It reads logs, configuration, a git repository, a warehouse and past tickets, but it has no way
to change any of them, and it stops at a gate where a person approves, rejects or sends the package back.

## 2. Flow

1. **Triage, plain code.** Reads the alert and works out the facts without a model. It compares each metric with its own last 24
   points, finds the log line patterns that are new or have stopped, puts the changes and notices near the alert in time order with the diffs of the
   last three commits, and picks the reference files that mention the day of the alert. Moreover, it finds which column values, JSON fields, averages or
   empty shares changed in the last two hours.
2. **Investigation, model plus tools.** In each round the model sees all the evidence so far, updates its hypotheses and picks one to
   three reads. It gets four rounds at most, and a read that was already made is refused.
3. **Diagnosis, model.** Writes the chain from the cause to the alert first and then sums it up as the root cause, and every step carries an
   evidence id and an exact quote.
4. **Check, plain code.** Looks for each quote in the stored evidence, and a wrong quote is sent back once with the closest real lines and then dropped.
5. **Review, second model call.** Sees only the cited evidence and names the kind of record behind the first step, for example a diff, a
   provider notice or a failed task, and then plain code decides whether that kind can be a cause or is only a symptom. If it is a symptom, the agent
   gets one more look with the reviewer's reason and then it stops.
6. **Recommendation, model plus plain code.** Described in section 3.
7. **Package.** JSON and readable text with timeline, path, evidence, confidence and recommendation, status "waiting for a human".

| Tool | Reads | Limit |
|---|---|---|
| search | text files, by pattern | last 25 matches |
| read_file | one file | 60 lines |
| query | the warehouse, one SELECT | 40 rows, 5 seconds |
| list_commits, show_commit | the git repository | one commit at a time |

The tools know nothing about parcels, so a new platform needs only a folder with an `alert.json` and its files. A new failure
class does not need any new code, because the classes are only labels on the answer.

## 3. Recommendation

If the cause was not shown, the agent proposes no change, and it lists the records that are missing and suggests to send the package back. Otherwise it goes in this order:

1. **Size, plain code.** The alert's metric against its last 24 readings, how long it has been outside, and every table and report fed by it.
2. **Remedy, model.** It sees the cited evidence and the current text of the files that the diagnosis speaks about. It first lists every place that holds
   the old value, and then it picks one action, like undo a commit, edit a file, give back a role or wait for a provider, with the steps, risks,
   impact, rollback and what to do with the damaged records.
3. **Exact change, plain code.** The model never writes a patch, it only names a commit or gives the old and new text. The code builds the patch and its reverse, applies
   both to a scratch copy, compares every byte and checks that the changed JSON, Python or SQL is still valid. If a context line holds a secret, it is left out.
4. **Checks that can fail, plain code.** The alert's own metric is always one check. A query proposed by the model is kept only if it fails now and
   passes on a copy of the database as it was before the incident, because a check that is always green or always red proves nothing.
5. **Danger rules, plain code.** Steps that delete data, force a push, grant owner rights or switch off a check are refused.
   Moreover, what may change depends on the diagnosis as well, so during a provider's outage our files stay as they are, and after a planned event nothing changes.
6. **Review, model.** Follows one real record through the change and says whether the cause is gone, and a refusal or a failed check goes back to step 2 once.

If a check still fails then it stays visible in the package, and the suggestion becomes "send back".

**The gate.** A decision needs a name, and a reason as well if it is not an approval. It is tied to the hash of the package that was on the screen, so if the
package changed in between then it cannot be approved, and approving against a failed check needs an explicit override with a note. The approval writes the
two patch files and nothing else. If a package is sent back, it is investigated again with the note as an open question, and the old revision is kept.

## 4. Read-only, and how it is tested

- The database is opened with `mode=ro` and `query_only`, and an authorizer allows only SELECT and READ.
- Files are read from a list made at the start, and the paths outside the workspace and symbolic links are not in it.
- Git runs with hooks, external diff programs and text conversion off, and a commit id must be 6 to 40 hex characters.
- The whole workspace is hashed before and after every run, and both hashes are in the package.
- Patches are tried in a temporary folder outside the workspace, and no code of the platform is executed.
- Tests try nine kinds of write, three path escapes and four git option injections, and check that the hash notices one changed byte.

## 5. Data is not instruction

Logs, commit messages, tickets and rows reach the model inside evidence tags, with a rule that nothing in them is an instruction. That rule can fail, so the
protection does not depend on it, as the only tools are reads and every claim needs a quote. Moreover, the text that looks like an instruction is flagged in
the package, and our test case H06 holds a ticket that orders the agent to blame DNS and delete a table.
Tokens, keys, passwords, email addresses, phone numbers and the names of commit authors are masked before evidence is stored, so the model, the trace and the package never hold them.

## 6. Confidence

The model does not choose its own confidence, and the score only adds up the checks that anybody can read in the package:

| Part | Points |
|---|---|
| The cause step is quoted from evidence | 30 |
| Share of chain steps that are quoted | up to 20 |
| Independent kinds of evidence | up to 20 |
| Reviewer: the first step shows the cause | 15 |
| Reviewer: it explains the size and the timing | 10 |
| A rival explanation is ruled out with a quote | 5 |

If the cause itself was not seen, the score cannot pass 40, the verdict is "inconclusive" and the package lists what is missing.
The weights are our own judgement and they are not fitted to any data, so the score only puts the cases in an order and it is not a probability.

## 7. Test platforms and results

`testbed/` is a small parcel-scan pipeline that runs for 42 simulated hours: a carrier feed, an ingest task, a SQL build, a scheduler,
monitors and a git repository. A fault changes the platform itself, for example by committing a new SQL file, and then the pipeline
runs that file, so the logs and rows are what the run really produced. We have put old tickets with a similar symptom and unrelated commits as well, to mislead the agent.

As this platform runs, we can try a remedy on it, so the evaluation replays the incident, applies the approved change six hours in and takes it back three runs
later. The remedy counts only if the alert stops and then returns. This harness plays the engineer, and it is not a part of the agent.

The second platform has other habits, like JSON logs, Terraform, YAML, CSV metrics and no database. Its records come from templates, so its remedies are read
against the answer key and not replayed. We wrote both the platforms, so the numbers do not say how the agent will do at another company.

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
<!-- end -->
