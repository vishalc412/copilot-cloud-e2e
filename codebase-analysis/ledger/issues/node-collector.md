Title: Codebase analysis - component node-collector

Use the analyzing-a-codebase skill in component mode for `node-collector` only.
Size: 12 source files, 13 packets, about 4 sessions. Calls into: monitor-app. Called by: monitor-app.

Start every session with:
  python3 -I .github/skills/analyzing-a-codebase/scripts/next.py --repo . --analysis codebase-analysis --depth deep --budget 6 --component node-collector --new-session
and do exactly what it prints, running it again after each job, until it tells you to stop.

Write only inside these folders (other components work in parallel on other pull requests):
  codebase-analysis/lld/node-collector/
  codebase-analysis/lld/api/node-collector/
  codebase-analysis/ledger/components/node-collector/
Never run delta.py --apply, track.py --apply or delta.py --init here: when the code changed since the plan,
next.py says so in its last line and in ledger/components/node-collector/status.json and carries on with this component;
the update of the whole analysis runs later in a whole-mode session (the assembly).

Stop and end the session when next.py prints NEW CHAT, COMPONENT DONE, WAITING FOR ANSWERS,
STOP or DONE. Before you stop, write in the pull request description (in a later session on the same pull
request, where the description cannot be edited, write it as a new pull request comment instead):
  - what you finished in this session,
  - the first line next.py printed last (for example "NEW CHAT" or "COMPONENT DONE node-collector") and its last line verbatim,
  - any questions for the person, numbered.
If you hit a question only a person can answer, add it to codebase-analysis/ledger/components/node-collector/questions.md as a line "- [ ] Q1. ...",
then run next.py: it prints WAITING FOR ANSWERS and you stop.
When this pull request already has answers from the person, write each under its question,
change "- [ ]" to "- [x]", then run next.py again.
A failed call is a stop, not a restart: if a command or model request fails twice, stop and say what failed.

COMPONENT DONE covers this component only, not the whole analysis: the assembly runs after every component.
When it prints COMPONENT DONE, the next step is a verification of this component in a new session
with verifying-a-codebase-analysis. Use a different model when available. Give the verifier this component's branch.
