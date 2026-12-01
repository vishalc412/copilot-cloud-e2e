# Scores, verdict and report

## Scores

Over the citations in the selected sample:

- **Accuracy** = (`Confirmed` + `Citation off`) / checked
- **Citation quality** = `Confirmed` / checked

Over the cards in the depth audit:

- **Depth** = `Complete` / cards audited
- **Depth, usable** = (`Complete` + `Partial`) / cards audited

From `coverage.py`, run by you: every measure in its table, and its result.

## Verdict

| Verdict | Condition |
| --- | --- |
| `PASS` | `coverage.py` result `PASS` at the stated depth; accuracy at least 95%; depth at least 80% and no `Shallow` or `Wrong` card; no `Wrong` or `Unsupported` statement behind a diagram element; no folder missing from the ledger; no significant omission; no `major` correction; no secret value. `minor` corrections may remain. |
| `PASS AFTER CORRECTIONS` | Coverage at least 95% of files, symbols and routes; accuracy at least 85%; depth, usable at least 80%; at most five `major` corrections; every problem has a specific correction |
| `FAIL` | Anything else |

A secret value in the analysis makes the verdict at most `PASS AFTER CORRECTIONS`, with its removal as the first correction.

Whether the analysis counts as verified is decided by `status.py`, not by the front page: a `PASS` whose fingerprint matches the pages now. After `PASS AFTER CORRECTIONS` (or a `PASS` with corrections), the author applies them and a verifier re-checks every flagged statement and every changed one, fills "Earlier corrections re-confirmed", writes the line `After corrections: every flagged statement re-checked: X of Y confirmed.` under the header table, and replaces the fingerprint with the one of the pages it re-checked. In component scope, a correction whose fix lies outside the component's folders (for example a count in `components.md`) may be left for the assembly: write `X of Y confirmed, Z deferred to the assembly.` and name each deferred item in the report; the author records it in the revision log. `status.py` trusts a re-check only when X equals Y (X + Z in component scope) (a full round's own `PASS` may instead re-list the earlier items it could not confirm as `minor` corrections), and only after a round with accuracy of at least 95% (read from the full round its `Re-check of` row leads to; a report without that row is judged by its lowest Accuracy row). The skill's "Re-check after a revision" gives the steps: a bounded list, no new sample.

## Report template

Write `verification-report.md` in the analysis folder (component scope: in `ledger/components/<name>/`).
Positive verdicts require a recorded gate result, measured sample counts and
accuracy, card-depth counts and the checked-citation evidence. If no card
qualifies for the depth audit, record four zero counts and explain why under
**Depth findings**. In a bounded re-check, carry the earlier round's measured
scores and add the re-checked claims under **Everything checked**.

```markdown
# Verification report

| | |
| --- | --- |
| Verdict | <one of: PASS, PASS AFTER CORRECTIONS, FAIL> |
| Analysis fingerprint | <the output of `python3 -I <analyzing-a-codebase>/scripts/status.py --repo . --analysis <folder> --fingerprint` (component scope: add `--component <name>`), captured before judging and confirmed unchanged at finish> |
| Analysis snapshot | <file count, date, version given> |
| Repository at verification | <file count, version given> |
| Depth stated / depth found | |
| Verified with | <assistant and model; when you cannot tell your own model, the one the issue text names, else `not stated`> |
| Analysis produced with | <from the front page; component scope: from the issue text you were given, or `not stated` (never look it up with `gh`)> |
| Sampling level | |
| Date | |

## Summary
How complete, deep and reliable the analysis is, where it is weakest, and why the verdict is
what it is. Written for a manager deciding whether to rely on it.

## Scores
| Measure | Value |
| --- | --- |
| Source files with a page | |
| Symbols accounted for | |
| Functions with a full card (pseudo-code, branches cited) | |
| Branch lines cited / call-graph edges drawn / front matter | |
| Routes with an endpoint card | |
| Citations that resolve | |
| Coverage gate | PASS / GAPS |
| Citations in the analysis / checked | |
| Confirmed / Citation off / Overstated / Wrong / Unsupported | |
| Omissions (significant) / Inconsistent | |
| Accuracy / citation quality | |
| Cards audited: Complete / Partial / Shallow / Wrong | |
| Depth / depth, usable | |

## How the sample was selected

## Earlier corrections re-confirmed
Only when this verification follows a revision: each earlier correction, whether it holds, with the lines re-opened.

## Corrections
| # | Page and line, or citation row | Verdict | Weight | What the code shows | Evidence | Correction |
| --- | --- | --- | --- | --- | --- | --- |
| V-001 | lld/backend/upload_service.md:42 | Wrong | major | | `app/upload_service.py:212` | |

## Coverage findings
## Depth findings
| File | Card | Score | What is missing |
## Diagram findings
| Diagram | D1 | D2 | D3 | D4 | D5 | D7 | D9 | Note |
## Data dictionary and mind map findings
## Knowledge base findings
## Readability and prose findings
## Ledger findings
## Consistency findings
## Noticed outside the re-check
Only in a re-check: one row per minor item noticed outside its list, for the next full verification (`status.py` counts them).
| # | Page and line | Note |
| --- | --- | --- |

## Limits

## Page fingerprints
The output of `status.py --page-fingerprints` (component scope: `--component <name>`), pasted as it is.

## Everything checked
Every citation not simply confirmed, one row each. Confirmed ones may be index ranges per
group. Then statements checked outside the sample, and the diagram, ledger and consistency checks.

| Citation row | Why selected | Verdict | Note |

## For the skills
One bullet per observation about the skills' instructions or scripts (SKILL.md, Finish), or `none`.
```

## Limits to state

- A sample was checked, unless the level was `full`.
- The coverage script matches names; it does not read meaning. The depth audit covers the files it names, not every card.
- Verification shows the analysis matches the code, not that the code matches what runs in production.
- Diagrams were read, not rendered, unless you could render them. Say which.
- If the same model wrote and verified the analysis, say so, and recommend a person or another model re-check the `major` corrections and a few confirmed statements.

## Record the result

Before writing or archiving a report, run the author's
`status.py --fingerprint` again in the same scope used at the start. If it
differs, reopen the changed pages and re-run the relevant checks against a stable
snapshot before recording a verdict. Use that fingerprint for the report header
and `--page-fingerprints` for the page table.

Archive an existing report as `verification-report-<its Date>.md`. Add a
numeric suffix if the name exists. Run `status.py --report-lint <report path>`
on the new report and fix its findings. Give the path relative to the analysis
folder. For a component, use
`ledger/components/<name>/verification-report.md`. If the author's script is
unavailable, say so in Limits and label the result unrecorded.

Add **For the skills** observations to the report. Describe the slip in five
words, without code, secrets or personal names. Write `none` if there are none.
After lint passes, use the author's `status.py --write` for a whole analysis.
For a component, leave status to the component workflow.

Report the verdict, coverage and next action. A `PASS` supports reliance within
the ledger's scope. For `PASS AFTER CORRECTIONS`, hand the report to the author
and use the re-check route after revision. For `FAIL`, revise and run full
verification again.
