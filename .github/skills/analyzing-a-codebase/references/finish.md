# Finish the analysis

After `next.py` prints `DONE`, apply the [quality gate](quality-gate.md).
Follow the commands printed under `DONE` in order. Label the baseline with the
user's version name when requested, rebuild the knowledge files, and record
status. Keep the front page at `DRAFT` until independent verification. Hand the
analysis to `verifying-a-codebase-analysis` in a new chat, preferably with a
different model.

## Lessons on exit

Use `ledger/components/<name>/lessons-candidates.md` in component mode and
`ledger/lessons-candidates.md` for the whole repository. Append one row for each corrected finding,
requested correction, script refusal or guardrail slip. Use paths relative to
the repository. For a revision, also copy the report's **For the skills** bullets
as rows. If nothing was corrected, write one row with kind `none`.

| Date | Skill | Source | Kind of slip | What was wrong | How it was caught | Lesson |
| --- | --- | --- | --- | --- | --- | --- |

Use five words for the kind. Name the report finding, review or gate under
Source. Use a lesson ID from [lessons.md](lessons.md) when known. Keep code,
secrets and personal names out of the ledger.
