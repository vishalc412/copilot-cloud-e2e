```text
NEXT PACKET 3 of 3 (2 done, 66%; 2 in this chat, budget 6)
Component: web-frontend
Read:      static/js/activity-detector.js lines 1-154 (of 154), in full
Model tier: mid (trace dependencies and open cited evidence)
Write:     codebase-analysis/lld/web-frontend/activity-detector.md (create; right under its title: Source file: `static/js/activity-detector.js`)
Templates: references/templates-common.md (Front matter); references/templates-component.md (module and function cards)

To do in this packet (9):
  - no page declares this file
  - card `setState` (function, lines 67-77) - branch lines to cite: 69, 72; calls: none; stamp `<!-- code: ad660ce7375f -->`: not named on the page
  - card `handleUserActivityEvent` (function, lines 78-83) - branch lines to cite: 79; calls: `setState`; stamp `<!-- code: 4442b2c23caa -->`: not named on the page
  - card `handleUserInactivityEvent` (function, lines 84-87) - branch lines to cite: none; calls: `setState`; stamp `<!-- code: 0f40dc5f8c38 -->`: not named on the page
  - card `handleVisibilityChangeEvent` (function, lines 88-95) - branch lines to cite: none; calls: `setState`; stamp `<!-- code: 35c3b0c26102 -->`: not named on the page
  - card `init` (function, lines 96-114) - branch lines to cite: 105; calls: `setState`; stamp `<!-- code: c0717811537c -->`: not named on the page
  - card `on` (function, lines 115-116) - branch lines to cite: none; calls: none; stamp `<!-- code: 8ae80dc311d3 -->`: not named on the page
  - card `off` (function, lines 117-128) - branch lines to cite: 119; calls: none; stamp `<!-- code: ccca6dae8c56 -->`: not named on the page
  - card `stop` (function, lines 129-154) - branch lines to cite: 141, 146; calls: `init`; stamp `<!-- code: 4f3220a013c6 -->`: not named on the page

When every item is written, write one line to the user, and run next.py again.
Write only under lld/web-frontend/, lld/api/web-frontend/ and ledger/components/web-frontend/: other components run in parallel.
Keep going: run next.py after every packet until it prints NEW CHAT or COMPONENT DONE. Do not end your turn in between.
Command: python3 -I .github/skills/analyzing-a-codebase/scripts/next.py --repo . --analysis codebase-analysis --depth deep --component web-frontend
NOT COMPLETE: 0 of 4 components done, 2 of 20 source files have a page, 36 inventoried source files including 16 unreadable, markup/style or deliberately skipped, assembly not run (13 whole-system pages missing), gate not passed yet. Continue with next.py (in a new session when this one ends); do not report the analysis as complete.
```
