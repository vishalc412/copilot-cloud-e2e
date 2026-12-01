# Re-check a revision

Use this route when the earlier report says `PASS AFTER CORRECTIONS`, accuracy
is at least 95%, and `revision-log.md` records its revision. Use full verification
if any condition fails or the user requests it.

1. Record the snapshot and rerun the [coverage gate](checks.md#step-2-coverage-gate).
2. Build the list of claims to re-check:
   - Every earlier correction and every sampled claim outside `Confirmed`.
     Search every occurrence of a correction that applies to a pattern.
   - Every changed claim. Find changed pages with
     `status.py --pages-changed-since <earlier report>`. Use an analysis-relative
     report path. For a component, give the archive path under
     `ledger/components/<name>/` and add `--component <name>`. Judge citations on the
     lines named in the revision log and the standard sample on those pages.
     Re-check bookkeeping named in the log because page fingerprints omit it.
3. Open the cited lines and judge each claim using the
   [finding vocabulary](checks.md#finding-vocabulary). Record the number confirmed
   out of the whole list. Record unrelated minor observations separately. Add
   any new finding that would block a pass to the list as unconfirmed.
4. Use the [report template](report.md). Carry the earlier verdict and full
   scores, name the earlier report in `Re-check of`, list unresolved corrections
   and include `After corrections: every flagged statement re-checked: X of Y confirmed.`
   Then [record the result](report.md#record-the-result).

Status accepts the re-check only when every item is confirmed. A full verification
may list previously unconfirmed items as minor corrections if its own verdict allows it.
