# Verification report

| | |
| --- | --- |
| Verdict | PASS AFTER CORRECTIONS |
| Scope | component web-frontend |
| Re-check of | verification-report-2026-12-01.md |
| Analysis fingerprint | c2ff764f750e63dd |
| Analysis snapshot | 10 source files, 1760 lines (components.md row, 2026-12-01); the line count is still wrong (V-010) |
| Repository at verification | 10 first-party source files in `static/`, 2815 lines (inventory); version not given |
| Depth stated / depth found | deep / deep (function cards with steps, pseudo-code, cited branches; two sequence diagrams added in the README) |
| Verified with | GitHub Copilot cloud agent (model not stated) |
| Analysis produced with | not stated |
| Sampling level | standard (bounded re-check, no new sample) |
| Date | 2026-12-01 |

After corrections: every flagged statement re-checked: 10 of 11 confirmed.

## Summary

This was a bounded re-check, not a full verification. It was allowed because the earlier report says `PASS AFTER CORRECTIONS`, its accuracy is 98.4% (at least 95%) and `revision-log.md` records the revision. I re-opened all 11 earlier corrections (V-001 to V-011) and the source they cite, plus the pages the status helper lists as changed or added. Ten corrections hold. One, V-010, is still open: `components.md` still gives the web-frontend row 1760 lines, but the inventory totals 2815. The revision did not change that shared planning file. It records the mismatch as a handoff in the README, which is accurate but does not correct the row. Because the re-check is accepted only when every item is confirmed, the verdict stays `PASS AFTER CORRECTIONS` and the open item is for the planning or assembly step. The coverage gate now passes with 407 of 407 citations resolving and 8 of 8 pages with front matter. No new blocking finding turned up.

## Scores

Measured scores of the earlier round, unchanged (no new sample was drawn).

| Measure | Value |
| --- | --- |
| Source files with a page | 10 / 10 (100.0%) by the gate; now 10 of 10 by my reading (host, app.less, app.css, 404 have pages) |
| Symbols accounted for | 18 / 18 (100.0%) |
| Functions with a full card (pseudo-code, branches cited) | 8 / 8 (100.0%) |
| Branch lines cited / call-graph edges drawn / front matter | 7 / 7, 5 / 5, 8 / 8 (100.0%) |
| Routes with an endpoint card | 3 / 3 (100.0%) |
| Citations that resolve | 407 / 407 (100.0%) |
| Coverage gate | PASS |
| Citations in the analysis / checked | 352 / 125 (earlier round) |
| Confirmed / Citation off / Overstated / Wrong / Unsupported | 123 / 0 / 2 / 0 / 0 (earlier round) |
| Omissions (significant) / Inconsistent | 2 (0) / 5 (earlier round) |
| Accuracy / citation quality | 98.4% / 98.4% (earlier round) |
| Cards audited: Complete / Partial / Shallow / Wrong | 5 / 4 / 0 / 0 (earlier round; the four Partial cards were re-opened, see below) |
| Depth / depth, usable | 55.6% / 100.0% (earlier round) |

## How the sample was selected

No new sample. The list is: (1) every earlier correction V-001 to V-011, with every occurrence of each pattern (the `init` and `process_full_status_message` cards exist in both the JavaScript and CoffeeScript pages, so each was fixed and re-checked in both); (2) every earlier claim outside `Confirmed` (README R-01, citation rows 40 and 41, is V-001); (3) the pages `status.py --pages-changed-since verification-report-2026-12-01.md --component web-frontend` lists: added `404.md`, `app.css.md`, `app.less.md`, `host.md`; changed `README.md`, `static__js__app.coffee.md`, `static__js__app.js.md`. On those pages I opened the lines named in the revision log, then the standard sample: all five rows of `app.css.md` and of `app.less.md`, both of `404.md`, all 14 of `host.md` (its table checked against `static/ui/host.html`), and the changed README sections (R-01, the outbound table, both sequence diagrams, the handoff bullets); on the two code pages a sample of rows by index (`citations.tsv` rows 203-406 divisible by 7). Bookkeeping named in the log was re-checked: the revision log's own status line and the `components.md` row.

## Earlier corrections re-confirmed

| Earlier item | Outcome | Lines re-opened |
| --- | --- | --- |
| V-001 (R-01 overstated) | Confirmed. R-01 now says a missing percentage gets the class name `N/A` and that display text is formed separately by appending `%`. `percent_level` returns `N/A` as a class; `percent_h` is `percent + '%'` | `static/js/app.js:68-79`, `static/js/app.js:192-195`, `static/ui/home.html:62-65` |
| V-002 (no page for host.html) | Confirmed. `host.md` exists with 14 citation rows; each table row matches the template (user and breadcrumb dropdowns, error and update messages, update button on a package label mismatch, CPU, memory and swap, disk, GPU idle test, NPU, users with PID hidden on Windows, footer directive) | `static/ui/host.html:1-649`, `static/js/app.js:734-798` |
| V-003 (no pages for app.less, app.css, 404) | Confirmed. Three pages exist, are linked in the README module table, and their cited ranges resolve and describe the files | `static/css/app.less:1-286`, `static/css/app.css:1-255`, `static/ui/404.html:1-11` |
| V-004 (app.js `init` partial) | Confirmed. The card now states `connect` sets `init_success`, the error and timeout messages, `pong` stores `ping`, and the unknown-host throw (marked inferred) | `static/js/app.js:469-504`, `static/js/app.js:564-630`, `static/js/app.js:347-350` |
| V-005 (app.coffee `init` partial) | Confirmed, same additions | `static/js/app.coffee:254-279`, `static/js/app.coffee:313-333`, `static/js/app.coffee:190-194` |
| V-006 (app.js `process_full_status_message` partial) | Confirmed. The card gives `Math.round(value / 100) / 10` plus `W`, `percent = Math.round(usage / limit * 100)`, `performance * (-100 / 15) + 100`, and the swap `free_h` and `percent_h` | `static/js/app.js:240-245`, `static/js/app.js:270-287` |
| V-007 (app.coffee same) | Confirmed, same formulas | `static/js/app.coffee:128-152` |
| V-008 (unmarked absences) | Confirmed. Both outbound rows (`check_update`/`self_update`, `self_restart`) carry `(inferred: ...)`; the call sites supply no timeout option and the callbacks do not retry | `static/js/app.js:390-451` |
| V-009 (isolated call-graph nodes) | Confirmed. `home`, `host`, `reenable`, `hostupdate`, `update`, `restart` are gone from the app.js graph; all remaining nodes have edges | `static/js/app.js:706-800`, page lines 33-67 |
| V-010 (components.md line count) | Not confirmed. `components.md:10` still says 1760; the inventory total is 2815. The README handoff bullet states the discrepancy accurately but the row is uncorrected | `codebase-analysis/components.md:10`, `codebase-analysis/ledger/inventory.json` |
| V-011 (no sequence diagrams) | Confirmed. The README has a configuration flow and a server-update flow; branches match the code (matching labels alert; declined confirmation clears the flag; 401 with redirect URL redirects; other failure alerts the error), and each has an evidence table | `static/js/app.js:390-429`, `static/js/app.js:469-504`, `static/js/app.js:688-702`, `static/ui/footer.html:15`, `app.py:90-105`, `app.py:144-174` |

Result: 10 of 11 confirmed.

## Corrections

Unresolved from the earlier round:

| # | Page and line, or citation row | Verdict | Weight | What the code shows | Evidence | Correction |
| --- | --- | --- | --- | --- | --- | --- |
| V-010 | components.md:10 (web-frontend row) | Inconsistent | minor | The row says 1760 lines; the ten first-party source files total 2815 in the inventory. The file is a shared planning file, so the component revision left it unchanged | `codebase-analysis/ledger/inventory.json` | Correct the line count in `components.md` in the planning or assembly step, then re-check this item |

## Coverage findings

- Gate: `PASS` at depth deep (table in `verification-coverage.md`): 10 / 10 files, 18 / 18 symbols, 8 / 8 functions, 3 / 3 routes, 407 / 407 citations resolve, 7 / 7 branch lines, 5 / 5 call edges, 8 / 8 front matter, 0 calls into other components.
- `ledger/not-documented.md`: unchanged; its rows are third-party libraries, fonts, images, source maps and screenshots, each acceptable. The four files omitted earlier now have pages.
- Totals: source-file count 10 agrees with `components.md`; the line count does not (V-010). Source drift: none.
- The mark sweep lists 9 candidates, the same ones the earlier round judged supported by the cited lines. No change.

## Depth findings

No new audit. The four earlier `Partial` cards (`init` and `process_full_status_message`, in `app.js` and `app.coffee`) were re-opened and now state the missing branches, callbacks and formulas (V-004 to V-007); I did not re-score the earlier depth numbers because a bounded re-check carries them.

| File | Card | Score | What is missing |
| --- | --- | --- | --- |
| static/js/app.js | `init` | Partial (earlier); gap closed | none found on re-check |
| static/js/app.js | `process_full_status_message` | Partial (earlier); gap closed | none found on re-check |
| static/js/app.coffee | `init` | Partial (earlier); gap closed | none found on re-check |
| static/js/app.coffee | `process_full_status_message` | Partial (earlier); gap closed | none found on re-check |

## Diagram findings

| Diagram | D1 | D2 | D3 | D4 | D5 | D7 | D9 | Note |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| README structure | ok | ok | ok | ok | ok | ok | ok (read) | Unchanged |
| README configuration flow (new) | ok | ok | ok | ok | ok (alt branches present) | ok | ok (read) | Every step row cites lines that show it |
| README server-update flow (new) | ok | ok | ok | ok | ok | ok | ok (read) | Host updates are stated to be separate socket events |
| app.js and app.coffee call graphs | ok | ok | ok | ok | ok | ok | ok (read) | No isolated nodes remain |

## Data dictionary and mind map findings

Not in component scope.

## Knowledge base findings

Not in component scope. Front matter on all eight pages (gate: 8 / 8).

## Readability and prose findings

The new pages open with a summary and a table, and no template text or claim numbers remain.

## Ledger findings

`ledger/coverage-ledger.md` still shows the `static` rows as unread. It belongs to the planning step, and the README records it as assembly follow-up N-02. Not a component finding.

## Consistency findings

The revision log's status line still reads "changed statements not re-verified"; this report supersedes it. No secret value appears in the pages. The README follow-up bullet for V-010 links to `verification-report.md` and `revision-log.md`, which exist.

## Noticed outside the re-check

| # | Page and line | Note |
| --- | --- | --- |
| N-1 | lld/web-frontend/static__js__app.js.md:274 and static__js__app.coffee.md:272 | The `init` steps are numbered 1, 2, 2, 3, 4, 5 (two steps numbered 2) |

## Limits

- Bounded re-check: no new random sample. Scores are the earlier round's. README rows the revision did not touch were not all re-opened; the gate shows their citations resolve and the page fingerprint shows the page changed only where the log says.
- The coverage script matches names, not meaning.
- Verification shows the analysis matches the code, not what runs in production. The application was not run.
- Diagrams were read, not rendered.
- The model that wrote the revision is not stated; I recommend a person re-check V-010 once the planning step has corrected `components.md`.

## Page fingerprints

| Page | Fingerprint |
| --- | --- |
| `lld/web-frontend/404.md` | `94ea9c8f640a` |
| `lld/web-frontend/README.md` | `fbd84f280b64` |
| `lld/web-frontend/activity-detector.md` | `21128adb7e74` |
| `lld/web-frontend/app.css.md` | `cacd6779bf98` |
| `lld/web-frontend/app.less.md` | `a4a1e19140b3` |
| `lld/web-frontend/host.md` | `3411cdf331a5` |
| `lld/web-frontend/static__js__app.coffee.md` | `eb67eec3b6dc` |
| `lld/web-frontend/static__js__app.js.md` | `fe29ac9bb1f3` |
| (fingerprint) | `c2ff764f750e63dd` |
| (scope) | `component:web-frontend` |

## Everything checked

| Citation row | Why selected | Verdict | Note |
| --- | --- | --- | --- |
| 1-2 | `404.md`, new page | Confirmed | V-003 |
| 173-182 | `app.css.md`, `app.less.md`, new pages | Confirmed | V-003; ranges open on the stylesheet sections described |
| 183-196 | `host.md`, new page | Confirmed | V-002; table compared with the template |
| 203, 210, 217, 224, 231, 238, 245, 252, 259, 266, 273, 280, 287, 294, 301 | D: changed `app.coffee` page, index divisible by 7 | Confirmed | 245 and 273 also carry V-005 to V-007 |
| 308, 315, 322, 329, 336, 343, 350, 357, 364, 371, 378, 385, 392, 399, 406 | D: changed `app.js` page, index divisible by 7 | Confirmed | 336, 350, 378, 385 also carry V-001, V-004, V-006 |
| README R-01, outbound table, two sequence flows, handoff bullets | Changed sections | Confirmed, except the V-010 bookkeeping | V-001, V-008, V-011 |
| `components.md:10` | Bookkeeping named in the log | Inconsistent | V-010, open |

## For the skills

- Ran git log (guardrail slip).
- Checks reference omits re-check coverage note.
