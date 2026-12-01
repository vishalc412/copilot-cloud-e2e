# Verification report

| | |
| --- | --- |
| Verdict | PASS AFTER CORRECTIONS |
| Scope | component web-frontend |
| Analysis fingerprint | 9e4a7becd159562e |
| Analysis snapshot | 10 source files, 1760 lines (components.md row, 2026-12-01); the source-file count matches today's count (10), the line count does not (see V-010) |
| Repository at verification | 10 first-party source files in `static/`, 2815 lines; version not given |
| Depth stated / depth found | deep / deep (function cards with steps, pseudo-code, cited branches; no sequence diagrams) |
| Verified with | GitHub Copilot cloud agent (model not stated) |
| Analysis produced with | not stated |
| Sampling level | standard |
| Date | 2026-12-01 |

## Summary

The component's four pages (README and three module pages) are accurate: of 125 sampled citation rows, 123 are confirmed exactly and 2 rest on one overstated sentence (README rule R-01). The coverage gate passes at 100%. Nothing was found that misleads about security, data or how the parts connect; the restart route without a login check is correctly reported.

The weaknesses are depth and completeness. Of nine audited function cards, five are `Complete` and four are `Partial`: the `init` cards do not say what the socket callbacks set, and the `process_full_status_message` cards leave out the GPU power-percent and performance formulas. Three hand-written files have no page or card: `static/ui/host.html` (649 lines, the largest template), `static/css/app.less`/`app.css` and `static/ui/404.html`. The gate counted them as covered only because other pages mention their names. Depth (55.6%) is below the 80% a `PASS` needs, so the verdict is `PASS AFTER CORRECTIONS`: coverage, accuracy and usable depth meet that bar, and there is one major correction.

## Scores

| Measure | Value |
| --- | --- |
| Source files with a page | 10 / 10 (100.0%) by the gate; 6 of 10 by my reading (V-002, V-003) |
| Symbols accounted for | 18 / 18 (100.0%) |
| Functions with a full card (pseudo-code, branches cited) | 8 / 8 (100.0%) |
| Branch lines cited / call-graph edges drawn / front matter | 7 / 7, 5 / 5, 4 / 4 (100.0%) |
| Routes with an endpoint card | 3 / 3 (100.0%) |
| Citations that resolve | 352 / 352 (100.0%) |
| Coverage gate | PASS |
| Citations in the analysis / checked | 352 / 125 |
| Confirmed / Citation off / Overstated / Wrong / Unsupported | 123 / 0 / 2 / 0 / 0 |
| Omissions (significant) / Inconsistent | 2 (0) / 5 |
| Accuracy / citation quality | 98.4% / 98.4% |
| Cards audited: Complete / Partial / Shallow / Wrong | 5 / 4 / 0 / 0 |
| Depth / depth, usable | 55.6% / 100.0% |

## How the sample was selected

Standard level on `ledger/components/web-frontend/citations.tsv` (352 rows). Group A is the component README (rows 1-87, all). Groups B and C contributed no further rows: no row outside the README carries an `inferred` or `assumed` label or mark, and no module-page citation sits under a heading containing "rule", "outbound", "calls out", "integration", "security", "secret", "auth" or "permission". Group D is every row outside the README whose index is divisible by 7 (38 rows: 91, 98, ..., 350). Total 125 rows, each judged with its cited lines opened. Group E: the component records no calls into another component (the gate lists 0); I still opened the browser-to-`monitor-app` request lines in README rows 54-66 and the matching `app.py` handlers.

## Earlier corrections re-confirmed

Not applicable: this is a first verification of the component.

## Corrections

| # | Page and line, or citation row | Verdict | Weight | What the code shows | Evidence | Correction |
| --- | --- | --- | --- | --- | --- | --- |
| V-001 | lld/web-frontend/README.md:76 (rows 40, 41) | Overstated | minor | `percent_level` returns the string `N/A` as a CSS class name for a missing percentage; the text shown comes from `percent_h`, which is built as `percent + '%'` | `static/js/app.js:68-71`, `static/js/app.js:193-195`, `static/ui/home.html:65` | Reword R-01: a missing percentage gets the class name `N/A`, not displayed text |
| V-002 | lld/web-frontend (no page) | Omission | major | `static/ui/host.html` (649 lines) is the host detail template and has no page or card, and no row in `ledger/not-documented.md`; only a diagram node and two route sentences mention it | `static/ui/host.html:1-649`, `lld/web-frontend/README.md:33` | Add a page for `host.html` covering the telemetry fields it binds, or list it in `not-documented.md` with a reason |
| V-003 | lld/web-frontend (no page) | Omission | minor | `static/css/app.less`, `static/css/app.css` and `static/ui/404.html` are hand-written and have no page, no citation and no `not-documented.md` row | `static/css/app.less:1-286`, `static/css/app.css:1-255`, `static/ui/404.html:1-11` | Add a short page or a not-documented row for each |
| V-004 | lld/web-frontend/static__js__app.js.md:271 (`init`) | Inconsistent | minor | Card is `Partial`: "register ... ping callbacks" does not say that `pong` stores latency in `ping`, that `connect` sets `init_success`, or that errors set the messages `WebSocket: connection error` and `WebSocket: connection timeout`; a keyed message for an unknown host name would throw on `host_map[name]` | `static/js/app.js:476-504`, `static/js/app.js:574-630` | State what each callback sets and the unknown-host case |
| V-005 | lld/web-frontend/static__js__app.coffee.md:271 (`init`) | Inconsistent | minor | Same gap in the CoffeeScript card | `static/js/app.coffee:259-279`, `static/js/app.coffee:313-350` | Same |
| V-006 | lld/web-frontend/static__js__app.js.md:167 (`process_full_status_message`) | Inconsistent | minor | Card is `Partial`: it does not state `gpu.power.percent = round(usage / limit * 100)`, `gpu.power.usage_h`/`limit_h` as value / 1000 in W, or `performance_percent = performance * (-100/15) + 100`; swap `free_h` and `percent_h` are not named | `static/js/app.js:272-281`, `static/js/app.js:239-242` | Add the formulas and the swap fields |
| V-007 | lld/web-frontend/static__js__app.coffee.md:166 (`process_full_status_message`) | Inconsistent | minor | Same gap in the CoffeeScript card | `static/js/app.coffee:128-157` | Same |
| V-008 | lld/web-frontend/README.md:96-98 | Inconsistent | minor | "No explicit timeout or retry in these calls" rests on an absence but carries no `(inferred` mark | `static/js/app.js:390-451` | Add `(inferred: ...)` to the three absence statements |
| V-009 | lld/web-frontend/static__js__app.js.md:33-75 (call graph) | Inconsistent | minor | Nodes `home`, `host`, `reenable`, `hostupdate`, `update` and `restart` are drawn with no edge and no evidence row | `static/js/app.js:706-800` | Remove the isolated nodes or draw their edges |
| V-010 | components.md (web-frontend row) | Inconsistent | minor | The row says 1760 lines; the 10 first-party source files total 2815 lines (inventory) and there is no drift | `codebase-analysis/ledger/inventory.json` | Correct the line count (this file belongs to the planning step) |
| V-011 | lld/web-frontend (diagrams) | Omission | minor | No sequence diagram for the flows with three or more participants (page load and configuration, live telemetry subscription, server update and restart: browser, `monitor-app`, user) | `static/js/app.js:390-451`, `static/js/app.js:690-702` | Add sequence diagrams for at least the configuration and server-update flows |

## Coverage findings

- The gate result is `PASS` (table above). Its "page" test is name-based, so V-002 and V-003 pass it.
- `ledger/not-documented.md`: the rows for the component are third-party minified libraries, vendored fonts and images, source maps and logos. Each is acceptable. `app.less`, `app.css`, `host.html` and `404.html` are not listed (V-002, V-003).
- Totals: source-file count agrees with `components.md` (10); line count does not (V-010).
- Source drift: none (gate and `status.json` agree).

## Depth findings

Files: five largest (`app.js` 804, `host.html` 649, `app.coffee` 429, `app.less` 286, `app.css` 255), the file declaring the most routes (`app.js`), the 3rd (`index.html`) and 7th (`404.html`) in path order. Only `app.js`, `app.coffee` and `activity-detector.js` hold functions; the others have no card to audit (host.html, app.less, app.css and 404.html have no page, see V-002, V-003; `index.html` is only a README row). Cards audited: the three largest of each of the three JavaScript files.

| File | Card | Score | What is missing |
| --- | --- | --- | --- |
| static/js/app.js | `init` | Partial | Effects of the socket callbacks; unknown-host case (V-004) |
| static/js/app.js | `process_full_status_message` | Partial | GPU power and performance formulas; swap fields (V-006) |
| static/js/app.js | `HostController` | Complete | |
| static/js/app.coffee | `init` | Partial | Same as app.js (V-005) |
| static/js/app.coffee | `process_full_status_message` | Partial | Same (V-007) |
| static/js/app.coffee | `HostController` | Complete | |
| static/js/activity-detector.js | `stop` | Complete | |
| static/js/activity-detector.js | `init` | Complete | |
| static/js/activity-detector.js | `setState` | Complete | |

Route cards: `/`, `/hosts/:hid` and the fallback route match `static/js/app.js:13-23`; the pages state the template, the controller and the hash-based mode (`$locationProvider.html5Mode(false)`, `static/js/app.coffee:4`). No server endpoints belong to this component.

## Diagram findings

| Diagram | D1 | D2 | D3 | D4 | D5 | D7 | D9 | Note |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| README structure | Missing sequences (V-011) | ok | ok | ok | ok | ok | ok (read) | Every edge has an evidence row and each row was judged `Confirmed` |
| app.js call graph | ok | ok | ok | ok | ok | ok | ok (read) | Isolated nodes (V-009) |
| app.coffee call graph | ok | ok | ok | ok | ok | ok | ok (read) | Same isolated-node pattern as app.js |
| activity-detector call graph | ok | ok | ok | ok | ok | ok | ok (read) | The dotted "factory tail" edge is a documented artefact of the indexed range, not a call |

No outside system or data store is missing from the README diagram: the only target is `monitor-app` (HTTP and Socket.IO). I found no other network client, storage or external program in `static/`.

## Data dictionary and mind map findings

Not in component scope: the data dictionary and mind map do not exist yet. Data owned by this component is in-memory Angular scope state only (README "Data"); no browser storage was found in `static/js/app.js` or `static/js/activity-detector.js`.

## Knowledge base findings

Not in component scope. The four pages carry knowledge-graph front matter (gate: 4 / 4).

## Readability and prose findings

- The README and the three module pages open with a table or summary, follow a sensible order, and every function is findable from the index. No claim numbers or template text remain.
- I checked every cited README row (all in the sample) and found nothing stated beyond its citation except V-001 and the unmarked absences (V-008).
- Nine mark-sweep candidates from the gate: each is backed by the cited lines (`every 30 seconds` is `30 * 1000`, `nothing`/`only` match the branch code); no change needed.

## Ledger findings

`ledger/coverage-ledger.md` still shows the `static` rows as "not read (pass 3 not started)". It belongs to the planning step, so it is not a finding for this component. No folder is missing.

## Consistency findings

Component, store and outside-system names agree across the README and module pages (`monitor-app`, `static/js/app.js`). The README's function ranges agree with the module pages. No secret value appears in the pages. The line total in `components.md` is wrong (V-010). The README's claim that `/api/self_restart` has no login decorator is correct (`app.py:177`), and it is the most useful finding in the component for the whole-system pages.

## Noticed outside the re-check

Not applicable.

## Limits

- A sample was checked (125 of 352 rows), not every citation.
- The coverage script matches names, not meaning; the depth audit covers nine cards, not all.
- Verification shows the analysis matches the code, not what runs in production. The application was not run.
- Diagrams were read, not rendered (no renderer installed).
- The model that wrote the pages is not stated, so I cannot say whether the same model verified them. I recommend a person re-check V-002 and a few confirmed statements.
- The data dictionary, mind map, HLD and knowledge graph do not exist yet and are left to the whole verification.

## Page fingerprints

| Page | Fingerprint |
| --- | --- |
| `lld/web-frontend/README.md` | `9651b733c1dc` |
| `lld/web-frontend/activity-detector.md` | `21128adb7e74` |
| `lld/web-frontend/static__js__app.coffee.md` | `672d5199565b` |
| `lld/web-frontend/static__js__app.js.md` | `e0d64063ce0f` |
| (fingerprint) | `9e4a7becd159562e` |
| (scope) | `component:web-frontend` |

## Everything checked

| Citation row | Why selected | Verdict | Note |
| --- | --- | --- | --- |
| 1-39, 42-87 | A: README | Confirmed | Lines opened; 57-59 also carry V-008 as a separate mark finding |
| 40, 41 | A: README R-01 | Overstated | V-001 |
| 91, 98, 105, 112, 119, 126, 133, 140, 147, 154, 161, 168, 175, 182, 189, 196, 203, 210, 217, 224, 231, 238, 245, 252, 259, 266, 273, 280, 287, 294, 301, 308, 315, 322, 329, 336, 343, 350 | D: index divisible by 7 | Confirmed | Lines opened in `activity-detector.js`, `app.coffee`, `app.js`; row 105 default values checked at `activity-detector.js:5-24` |

Statements checked outside the sample: the `/api/config`, `/api/check_update`, `/api/self_update`, `/api/self_restart` and `connect`/`update` handlers in `app.py` (matching the browser calls); `app.js:540-560` (clients), `app.js:596-660` (keyed and local dispatch), `activity-detector.js:1-53` and `76-95`; `inventory.json` line counts against `components.md`. Gate, ledger and consistency checks are in the sections above.

## For the skills

- Ran git status and branch (guardrail slip).
- Gate page test counts name mentions.
