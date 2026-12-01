```text
NEXT PACKET 2 of 3 (1 done, 33%; 1 in this chat, budget 6)
Component: web-frontend
Read:      static/js/app.coffee lines 1-429 (of 429), in full
Large packet: read and take notes in roughly 400-line slices. Keep one complete card and stamp per declaration. Rerun after all slices are covered.
Model tier: high (large or dense source; read in slices)
Write:     codebase-analysis/lld/web-frontend/static__js__app.coffee.md (create; right under its title: Source file: `static/js/app.coffee`)
Templates: references/templates-common.md (Front matter); references/templates-component.md (module and function cards)

To do in this packet (1):
  - no page declares this file

When every item is written, write one line to the user, and run next.py again.
Write only under lld/web-frontend/, lld/api/web-frontend/ and ledger/components/web-frontend/: other components run in parallel.
Keep going: run next.py after every packet until it prints NEW CHAT or COMPONENT DONE. Do not end your turn in between.
Command: python3 -I .github/skills/analyzing-a-codebase/scripts/next.py --repo . --analysis codebase-analysis --depth deep --component web-frontend
NOT COMPLETE: 0 of 4 components done, 1 of 20 source files have a page, 36 inventoried source files including 16 unreadable, markup/style or deliberately skipped, assembly not run (13 whole-system pages missing), gate not passed yet. Continue with next.py (in a new session when this one ends); do not report the analysis as complete.
```
