Title: Codebase analysis - assemble the whole bible

After every component pull request is merged, confirm 'Components: all' under '## Scope' in progress.md.
Use the analyzing-a-codebase skill without --component.
  python3 -I .github/skills/analyzing-a-codebase/scripts/next.py --repo . --analysis codebase-analysis --depth deep --budget 6 --new-session
It hands out the whole-system passes: sweep, data dictionary, HLD, mind map, front page, reference,
knowledge base and the full quality gate, which also checks that each component's page names its callers.
When the code changed since the plan's baseline it prints NEXT DELTA first: the update of the whole analysis runs here,
never in a component session. Continue until it prints DONE, then do its numbered steps in order.

Stop and end the session when next.py prints NEW CHAT, COMPONENT DONE, WAITING FOR ANSWERS,
STOP or DONE. Before you stop, write in the pull request description (in a later session on the same pull
request, where the description cannot be edited, write it as a new pull request comment instead):
  - what you finished in this session,
  - the first line next.py printed last (for example "NEW CHAT" or "COMPONENT DONE ") and its last line verbatim,
  - any questions for the person, numbered.
If you hit a question only a person can answer, add it to codebase-analysis/ledger/questions.md as a line "- [ ] Q1. ...",
then run next.py: it prints WAITING FOR ANSWERS and you stop.
When this pull request already has answers from the person, write each under its question,
change "- [ ]" to "- [x]", then run next.py again.
A failed call is a stop, not a restart: if a command or model request fails twice, stop and say what failed.

After DONE, request whole-repository verification in a fresh session, using a different model when available.
