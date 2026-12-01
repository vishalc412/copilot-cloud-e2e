# Lessons: reviewing-codebase-shortcomings

The slips earlier runs made, each with what to do instead and what enforces it. Read this once at the start of a run. The shared format is described in the improving-the-skills skill (references/input-formats.md).

| Id | Seen | The slip | Do this instead | Enforced by |
| --- | --- | --- | --- | --- |
| RS-L01 | live run, #75 and #76 (a migration ran on an analysis status.py reported as not verified) | Work went ahead on an analysis that was not verified, and its pages were used as facts | Run status.py --check first; exit 10 or 20 is a stop, and if the user insists, head the output as based on an out-of-date or unverified analysis and treat every page as a lead | rule |
| RS-L02 | live run, transcript part 3 (git run 8 times, three never disclosed) | An agent ran git although the guardrails forbid it, even only to look | Never run git or gh, not even to read; ask the person for what you need from source control | check: guard.sh refuses git and gh in Claude Code when the example hook is enabled; test: test_guard.sh "refused: git status after a semicolon" |
| RS-L03 | live run, transcript part 3 (14 stray files, half never disclosed) | A scratch file was written outside the output folder, under a temporary folder or beside the repository | Write only the files this skill names; record a slip by naming the file, never its absolute path | check: guard.sh refuses a write outside the workspace or under a temporary folder in Claude Code when the example hook is enabled; test: test_guard.sh "refused: heredoc into a temporary folder" |
