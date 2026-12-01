```text
NEXT PACKET 1 of 2 (0 done, 0%; 0 in this chat, budget 6)
Component: manager
Read:      manager.py lines 1-57 (of 57), in full
Model tier: mid (trace dependencies and open cited evidence)
Write:     codebase-analysis/lld/manager/manager.md (create; right under its title: Source file: `manager.py`)
Templates: references/templates-common.md (Front matter); references/templates-component.md (module and function cards); references/templates-interfaces-data.md (lld/api/manager/<group>.md)

To do in this packet (6):
  - no page declares this file
  - card `get_index` (function, lines 15-26) - branch lines to cite: 19, 22; calls: `str`; stamp `<!-- code: 4fab182b62fc -->`: not named on the page
  - card `restart` (function, lines 29-42) - branch lines to cite: 34, 36, 39, 40; calls: `_restart`, `subprocess.run`, `RuntimeError`, `jsonify`, `str`; stamp `<!-- code: 8ab21786ed36 -->`: not named on the page
  - card `_restart` (function, lines 45-50) - branch lines to cite: 48; calls: `subprocess.Popen`, `process.kill`; stamp `<!-- code: 08feb0d34ded -->`: not named on the page
  - endpoint GET / -> `get_index` (line 15): no endpoint card in lld/api/ (heading with method and path, Request, Response, sequence diagram); stamp `<!-- code: 4fab182b62fc -->`
  - endpoint GET /restart -> `restart` (line 29): no endpoint card in lld/api/ (heading with method and path, Request, Response, sequence diagram); stamp `<!-- code: 8ab21786ed36 -->`

When every item is written, write one line to the user, and run next.py again.
Write only under lld/manager/, lld/api/manager/ and ledger/components/manager/: other components run in parallel.
Keep going: run next.py after every packet until it prints NEW CHAT or COMPONENT DONE. Do not end your turn in between.
Command: python3 -I .github/skills/analyzing-a-codebase/scripts/next.py --repo . --analysis codebase-analysis --depth deep --component manager
NOT COMPLETE: 0 of 4 components done, 0 of 20 source files have a page, 36 inventoried source files including 16 unreadable, markup/style or deliberately skipped, assembly not run (13 whole-system pages missing), gate not passed yet. Continue with next.py (in a new session when this one ends); do not report the analysis as complete.
```
