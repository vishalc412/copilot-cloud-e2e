# Component workflow

1. Run the whole-repository loop through pass 2. Run `discover.py` and show its
   component table. Use the scope the user named, or ask which components to
   cover. Record the answer under `## Scope` in `progress.md` as
   `Components: all` or `Components: orders, catalog`. On GitHub, have the owner
   merge the approved plan and project skills into the workers' starting branch.
   The files in `ledger/issues/` are local task drafts. The owner can use each
   selected component draft as a separate Copilot task and review its pull request.
2. Start each component in a new chat with `next.py --component <name> --new-session`.
   Write within that component's LLD, API and ledger folders. The plan's
   `ledger/baseline.json` and `.gitattributes` must be on the starting branch.
   If `NEXT PASS: baseline` appears, have the plan owner run `discover.py` first.
3. Carry on when the component reports drift. Run updates that write the baseline
   or other components' pages in a separate whole-repository session.
4. Record questions only a person can answer in `ledger/components/<name>/questions.md`
   as `- [ ] Q1. ...`. When `WAITING FOR ANSWERS` appears, ask. Record the answers,
   tick the rows and revise the statements that depended on them.
5. At `COMPONENT DONE`, hand the component to a fresh verifier chat. The output
   names the components still open. A component is not the analysis.
6. When `next.py --board` shows no component left open, bring the reviewed work
   into one checkout and set the scope to `Components: all`. Run the assembly
   there: `next.py` without `--component`, in a new chat
   (`ledger/issues/assemble.md`). It writes `hld/`, the mind map, `reference/`,
   the data dictionary, the front page and the knowledge graph, then runs the
   gate. The analysis is complete only when it prints `DONE`.
7. A correction whose fix lies outside the component's folders (`components.md`,
   the shared ledger) is not applied in the component: record it in the
   component's revision log as deferred to the assembly, and list it in the
   assembly task. The re-check counts it as deferred.
8. After a re-plan, `discover.py` and `--board` list leftovers from the earlier
   plan. Move each out of the analysis folder, or move its pages into the
   component that now owns the files, before the assembly.
