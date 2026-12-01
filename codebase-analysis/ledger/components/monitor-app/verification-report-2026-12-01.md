# Verification report

| | |
| --- | --- |
| Verdict | PASS AFTER CORRECTIONS |
| Scope | component monitor-app |
| Analysis fingerprint | 1986f137314610bb |
| Analysis snapshot | 3 source files, 517 lines (components.md row, 2026-12-01); no version given |
| Repository at verification | 3 source files, 517 lines (app.py 492, loggers.py 10, repository.py 15); unchanged; no version given |
| Depth stated / depth found | deep / deep |
| Verified with | GitHub Copilot coding agent, model not stated |
| Analysis produced with | not stated |
| Sampling level | standard (deep verification) |
| Date | 2026-12-01 |

## Summary
The monitor-app component pages are complete and accurate. The coverage gate passes at 100% on every measure. Of 181 sampled citation rows, 176 are confirmed and 5 point a line or two off the statement they support, so accuracy is 100.0% and citation quality is 97.2%. All three audited cards are complete. The weakest area is security-relevant omission: the Socket.IO server accepts any origin (`app.py:41`), and the OAuth login integration (`auth_connect`, the `oauth.config.example.json` example file) is mentioned only in passing and never described as an outside system. These two significant omissions rule out a plain PASS. The verdict is PASS AFTER CORRECTIONS: 2 major and 5 minor corrections. The same model family may have written and verified this analysis (the author is not stated), so a person or another model should re-check the two major omissions.

## Scores
| Measure | Value |
| --- | --- |
| Source files with a page | 3 of 3 (100.0%) |
| Symbols accounted for | 26 of 26 (100.0%) |
| Functions with a full card (pseudo-code, branches cited) | 26 of 26 (100.0%) |
| Branch lines cited / call-graph edges drawn / front matter | 67 of 67 (100.0%) / 9 of 9 (100.0%) / 5 of 5 (100.0%) |
| Routes with an endpoint card | 8 of 8 (100.0%) |
| Citations that resolve | 587 of 587 (100.0%) |
| Coverage gate | PASS |
| Citations in the analysis / checked | 587 / 181 |
| Confirmed / Citation off / Overstated / Wrong / Unsupported | 176 / 5 / 0 / 0 / 0 |
| Omissions (significant) / Inconsistent | 2 (2) / 0 |
| Accuracy / citation quality | 100.0% / 97.2% |
| Cards audited: Complete / Partial / Shallow / Wrong | 3 / 0 / 0 / 0 |
| Depth / depth, usable | 100.0% / 100.0% |

## How the sample was selected
`coverage.py --component monitor-app --report ledger/components/monitor-app/verification-coverage.md` rewrote `ledger/components/monitor-app/citations.tsv` (587 rows). Standard level applies to the component's own pages:

- Group A: every row on `lld/monitor-app/README.md` (rows 94-187, 94 rows). The component has no `hld/`.
- Group B: every row whose page line carries an `assumed` or `inferred` mark (13 rows: 16, 25, 27, 36, 38, 47, 49, 50, 60, 74, 75, 76, 90). The `label` column of the list is empty, so the marks were read from the page text.
- Group C: rows under a heading naming rule, outbound, integration, security, secret, auth or permission: the six rows under `gen_sec_secret` (417, 418, 419, 420, 421, 422). Business-rule and outbound-call tables sit on the README, already in group A.
- Group D: every other row whose index is divisible by 7 (68 rows: 7, 14, 21, 28, 35, 42, 56, 63, 70, 77, 84, 91, 189, 196, 203, 210, 217, 224, 231, 238, 245, 252, 259, 266, 273, 280, 287, 294, 301, 308, 315, 322, 329, 336, 343, 350, 357, 364, 371, 378, 385, 392, 399, 406, 413, 427, 434, 441, 448, 455, 462, 469, 476, 483, 490, 497, 504, 511, 518, 525, 532, 539, 546, 553, 560, 567, 574, 581).
- Group E: all 8 calls into `node-collector` listed in the coverage report (`app.py` lines 101, 111, 123, 135, 216, 324, 350, 354).

Total 181 rows (94 + 13 + 6 + 68). Group A rows are among the 94 with indexes 94-187.

## Earlier corrections re-confirmed
Not applicable: this is a first verification.

## Corrections
| # | Page and line, or citation row | Verdict | Weight | What the code shows | Evidence | Correction |
| --- | --- | --- | --- | --- | --- | --- |
| V-001 | `lld/monitor-app/app.md` (module-level code, line 913) and `lld/monitor-app/README.md` (Structure, Configuration read) | Omission | major | `SocketIO(app, cors_allowed_origins='*')` accepts Socket.IO connections from any origin. No page states this. | `app.py:41` | State the wildcard CORS setting in the README security or surprises section and in the module-level code of `app.md`. |
| V-002 | `lld/monitor-app/README.md` (Outbound calls, Configuration read, Public interface) | Omission | major | In app mode the module imports the external `auth_connect` package and calls `oauth.init_app`; routes use its `requires_login` and sockets use `oauth.get_user`. The component's `oauth.config.example.json` (and `config_app.json`) are in scope but no page mentions them, and the README outbound table has no OAuth row. | `app.py:67-71`, `app.py:102`, `app.py:187-189`, `oauth.config.example.json:1-27`, `config_app.json:1-69` | Add an OAuth integration row to the README Outbound calls table and a short section on the two config files (keys, example values only, no secrets). |
| V-003 | citation row 144, `lld/monitor-app/README.md:96` | Citation off | minor | The `collector.get_static_info()` call in `socket_connect` is on line 216; line 215 is `else:`. | `app.py:216` | Cite `app.py:216`. |
| V-004 | citation row 159, `lld/monitor-app/README.md:107` | Citation off | minor | The listener host and port are used on line 490; line 489 is `try:`. | `app.py:490` | Cite `app.py:490`. |
| V-005 | citation row 135, `lld/monitor-app/README.md:87` | Citation off | minor | `config['security']['secret']` is read on line 51; line 52 is `try:`. | `app.py:51` | Cite `app.py:51-53`. |
| V-006 | citation row 172, `lld/monitor-app/README.md:119` | Citation off | minor | The connection log call is on lines 208-209; lines 205-206 close the client dictionary. | `app.py:208-209` | Cite `app.py:208-209`. |
| V-007 | citation row 138, `lld/monitor-app/README.md:88` | Citation off | minor | The client dictionary is stored on line 207 and removed on lines 228-229; lines 190-205 only build the value. | `app.py:207`, `app.py:228-229` | Cite `app.py:207` and `app.py:228-229`. |

## Coverage findings
The coverage gate passes (see its table above). The coverage report lists no gaps and no drift: 3 source files, 517 lines, as in `components.md`. `ledger/not-documented.md` lists only third-party, generated or binary files outside this component's paths; no row hides hand-written monitor-app code. Mark-sweep candidates (12 in the coverage report) were not all individually re-judged; the ones that fall in the sample (`routes.md:86`, `README.md:79-80`) are confirmed.

## Depth findings
| File | Card | Score | What is missing |
| --- | --- | --- | --- |
| `app.py` | `_collect_remote_status` (`app.py:365-430`, largest card) | Complete | none; every loop, branch, retry doubling to 20, batch flush and the same-pass decrement match the code |
| `repository.py` | `fetch` (`repository.py:8-11`, largest card) | Complete | none; `git fetch` with check, describe of `HEAD` and `FETCH_HEAD`, and propagated errors match |
| `loggers.py` | `get_logger` (`loggers.py:9-10`, only card) | Complete | none; module-level setup is described in the page's module section |

The component has fewer than seven files, so the largest card of each file was audited. `_get_remote_data` was also read and matches its card.

## Diagram findings
| Diagram | D1 | D2 | D3 | D4 | D5 | D7 | D9 | Note |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `README.md` structure flowchart | ok | ok | flagged | ok | ok | ok | ok | No OAuth node (V-002). Every edge has an evidence row that was judged. |
| `app.md` call graph | ok | ok | ok | ok | ok | ok | ok | Dashed edges match the callbacks passed to `start_background_task`. |
| `loggers.md`, `repository.md` call graphs | ok | ok | ok | ok | ok | ok | ok | |
| `routes.md` eight sequence diagrams | ok | ok | ok | ok | ok | ok | ok | `self_update` and `self_restart` read and match `app.py:157-181`, `app.py:328-331`; the manager call is shown separately for restart. |

Diagrams were read, not rendered. No data-model diagram is expected in component scope.

## Data dictionary and mind map findings
Not applicable in component scope. The only data the component owns are in-memory maps (`clients`, `host_info`, `host_retry`); they are described in the README Data table (see V-007).

## Knowledge base findings
Not applicable in component scope; front matter on the five pages is present and measured by the gate.

## Readability and prose findings
The README opens with a summary, is ordered sensibly and is specific. No claim numbers or template text left in. Every fifth citing sentence on the README was checked; none states more than its citation beyond the citation-off rows above.

## Ledger findings
`progress.md` and `ledger/coverage-ledger.md` belong to the planning step and were not judged. No secret value appears in the component's pages: the example secrets in the config files are not copied.

## Consistency findings
Names of `app.py`, `repository.py`, `loggers.py`, `node-collector` and `manager` agree across the README, module pages and the card tables. The README size row (3 files, 517 lines, 8 routes) matches the gate and the files.

## Noticed outside the re-check
Not a re-check.

## Limits
- A sample was checked (standard level), not every citation; 181 of 587 rows.
- The coverage script matches names; it does not read meaning. The depth audit covers the largest card of each file, not every card.
- Verification shows the analysis matches the code, not that the code matches what runs in production. `auth_connect` is an external submodule that is not in this repository, so OAuth behaviour was not verified.
- Diagrams were read, not rendered.
- Whole-system pages and the data dictionary, mind map and knowledge base do not exist yet; they are left to the whole verification.
- The verifier cannot tell which model wrote the analysis; if the same model verified it, a person or another model should re-check the two major omissions.

## Page fingerprints
| Page | Fingerprint |
| --- | --- |
| `lld/api/monitor-app/routes.md` | `ef2f878276b3` |
| `lld/monitor-app/README.md` | `a01c71184bb0` |
| `lld/monitor-app/app.md` | `6489b6138c42` |
| `lld/monitor-app/loggers.md` | `8ae9e21920db` |
| `lld/monitor-app/repository.md` | `c26c942ce24a` |
| (fingerprint) | `1986f137314610bb` |
| (scope) | `component:monitor-app` |

## Everything checked
| Citation row | Why selected | Verdict | Note |
| --- | --- | --- | --- |
| 94, 95, 96, 97, 98, 99, 100, 101, 102, 103, 104, 105, 106, 107, 108, 109, 110, 111, 112, 113, 114, 115, 116, 117, 118, 119, 120, 121, 122, 123, 124, 125, 126, 127, 128, 129, 130, 131, 132, 133, 134, 136, 137, 139, 140, 141, 142, 143, 145, 146, 147, 148, 149, 150, 151, 152, 153, 154, 155, 156, 157, 158, 160, 161, 162, 163, 164, 165, 166, 167, 168, 169, 170, 171, 173, 174, 175, 176, 177, 178, 179, 180, 181, 182, 183, 184, 185, 186, 187 | Group A (README) | Confirmed | Lines re-opened in this round |
| 135, 138, 144, 159, 172 | Group A (README) | Citation off | V-005, V-007, V-003, V-004, V-006 |
| 16, 25, 27, 36, 38, 47, 49, 50, 60, 74, 75, 76, 90 | Group B (assumed marks) | Confirmed | Flask default 200 marks rest on no explicit status in the handler |
| 417, 418, 419, 420, 421, 422 | Group C (`gen_sec_secret`) | Confirmed | Generates 32 random bytes, prints URL-safe base64; no error handling |
| 7, 14, 21, 28, 35, 42, 56, 63, 70, 77, 84, 91, 189, 196, 203, 210, 217, 224, 231, 238, 245, 252, 259, 266, 273, 280, 287, 294, 301, 308, 315, 322, 329, 336, 343, 350, 357, 364, 371, 378, 385, 392, 399, 406, 413, 427, 434, 441, 448, 455, 462, 469, 476, 483, 490, 497, 504, 511, 518, 525, 532, 539, 546, 553, 560, 567, 574, 581 | Group D (index divisible by 7) | Confirmed | Lines re-opened in this round |
| Group E: calls at `app.py` 101, 111, 123, 135, 216, 324, 350, 354 | Calls into `node-collector` | Confirmed | Each call and the called `collector.py` function (`get_static_info` at `collector.py:76-77`, `get_status` at `collector.py:80-87`, `get_full_status` at `collector.py:90-99`) opened; the cards describe how the result is used |
| `collector.py:102-105`, `collector.py:14`, `static/js/app.js:390-403`, `431-436`, `690-692` | Cross-component lines cited by sampled rows | Confirmed | `repository.get_head` called by the collector; UI requests the routes |
| Diagram, ledger and consistency checks | Steps 6 and 7 | Confirmed | Results in the sections above |

## For the skills
- Ran a source-control status command by mistake, early in the run; no file was changed by it.
- Group B labels are blank in the citation list.
