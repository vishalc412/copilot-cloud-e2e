# The summary

Write `https-migration/https-migration-summary.md` after the final scan, and keep it current from the first session on. Its core headings match the summary of `migrating-service-calls-to-tls`, so one reader can compare both; that summary adds Timing and Consumers, and its results come from `check.sh`. `scripts/check-records.py --repo . --folder https-migration` checks this file against the tree ("Checked by check-records.py" below); every line must still rest on the verification output.

```markdown
# HTTPS Migration Summary Report: <application>, <environment>, <date>

Phase: <1 | 2 | 3: the phase this run has reached>
Overall result: <pass | pass, pending sign-off | not proven | fail>

## Successfully Migrated Endpoints
| Endpoint | Role | Certificate (issuer, expires) | Renewal | Evidence |
| --- | --- | --- | --- | --- |
| https://<host>/<path> | we serve / we call | <issuer>, <date> | <who renews it> | <check in verification.md, with its output> |

## Changed, live check pending
| Endpoint | Changed in | Live check | Human action |
| --- | --- | --- | --- |
| https://<host>/<path> | <file:line> | <check in verification.md that needs the deployed endpoint> | <who runs it, where> |

## Endpoints Remaining on HTTP
| Endpoint URL | Reason | Priority | Action Required | Owner | Review date |
| --- | --- | --- | --- | --- | --- |

## Endpoints with Warnings
| Endpoint URL | Warning | Recommended Action |
| --- | --- | --- |

## Not proven
| Endpoint | Check | Reason not run | Who can run it |
| --- | --- | --- | --- |

## Rollback
How to undo each change: the termination point, the redirect, HSTS, the application change.

## Statistics
- Total endpoints identified: X
- Successfully migrated: Y (Z%)
- Changed, live check pending: P
- Remaining on HTTP: A (B%)
- Blocked by infrastructure: C
- Not proven: D
```

Rules:

- **"Migrated" needs evidence.** A row counts only when its Evidence cell names a check from [verification.md](verification.md) that passed for that endpoint. A URL that was merely edited is not migrated.
- **Changed, live check pending:** the URL is `https://` in the code and its `http://` form is gone, the tests pass, and the only check left needs the deployed endpoint. Each row names that check and the human action. Use it instead of "0 migrated" after a working, tested change; it never counts as migrated.
- **Remaining on HTTP** lists every endpoint that stays on plain HTTP, each with an owner and a review date. Keep the section even when it is empty.
- **Endpoints with Warnings:** an endpoint that answers on HTTPS with a problem a person must look at: a self-signed or expired certificate, a certificate that expires within 30 days, a name mismatch.
- **Blocked by infrastructure:** the rows of "Remaining on HTTP" whose reason is that the other side, or the infrastructure in between, has no HTTPS.
- **Statistics are counted from the tables,** not estimated. Percentages are of the total.
- **The overall result never claims more than the checks.** A check that was not run makes it "not proven".

## Checked by check-records.py

Run `python3 -I scripts/check-records.py --repo . --folder https-migration` last, after the summary is written; fix every finding before you stop. Exit 0 is clean, 1 lists findings. It checks:

1. no absolute machine path in any file of `https-migration/` (a home folder, a temporary folder, a CI runner's work folder, a drive letter);
2. every backticked citation in the folder's `.md` files names a file of the repository and lines it has, one range per citation;
3. `Phase:` and `Overall result:` before the first heading; `pass` is refused while a table row here says "not run", "fail", "skipped" or "not proven", a row of a verification table of the folder gives any result but a pass (`n/a` and `pending` included), or "Not proven" has a row;
4. every "Successfully Migrated" URL occurs as `https://` in the tree and its `http://` form is gone; every "Remaining on HTTP" URL still occurs and carries `TODO: HTTPS not supported` on its line or in the three lines above, outside documentation, unless the row says `marker: not added (<reason>)` (for example the owner said not to change the file, or the format has no comments);
5. every "Changed, live check pending" URL as in 4, and the row names the human action;
6. at Phase 2 or 3, `tests-before.txt` and `tests-after.txt` both exist and the test count after is not smaller than before;
7. once `changed-files.txt` lists a file outside the folder, `https-inventory.md` holds the line `Confirmed by: <who>, <where>`; a missing `changed-files.txt` while the summary says files were changed (Phase 2 or 3, or a migrated or pending row) fails.
