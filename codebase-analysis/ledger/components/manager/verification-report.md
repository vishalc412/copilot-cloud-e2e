# Verification report

| | |
| --- | --- |
| Verdict | PASS |
| Analysis fingerprint | `441ee69ed55f7c51` |
| Analysis snapshot | 2 files, 99 lines, 2026-12-01 (`components.md`) |
| Repository at verification | 2 files, 99 lines (`manager.py` 57, `supervisor-conf-gen.py` 42) |
| Depth stated / depth found | deep / deep |
| Verified with | GitHub Copilot cloud agent (model not stated) |
| Analysis produced with | not stated |
| Sampling level | standard |
| Date | 2026-12-01 |
| Scope | component manager |

## Summary
The manager component is complete and accurate. Both source files, all 6 symbols and both routes have pages and cards, and every one of the 164 citations resolves. I reopened 71 citation rows in the source and all 71 are supported. The two largest cards read as complete against the code. The weakest points are two minor items: the "Default" column of the configuration table says "None supplied here" without an `(inferred` mark, and it does not point to the example configs that supply `manager` values. Nothing misleads about security, data or structure, so the verdict is PASS. The same model family may have written and verified this analysis: a person or another model should re-check a few confirmed statements.

## Scores
| Measure | Value |
| --- | --- |
| Source files with a page | 2 / 2 (100.0%) |
| Symbols accounted for | 6 / 6 (100.0%) |
| Functions with a full card (pseudo-code, branches cited) | 6 / 6 (100.0%) |
| Branch lines cited / call-graph edges drawn / front matter | 9 / 9; 3 / 3; 4 / 4 (all 100.0%) |
| Routes with an endpoint card | 2 / 2 (100.0%) |
| Citations that resolve | 164 / 164 (100.0%) |
| Coverage gate | PASS |
| Citations in the analysis / checked | 164 / 71 |
| Confirmed / Citation off / Overstated / Wrong / Unsupported | 71 / 0 / 0 / 0 / 0 |
| Omissions (significant) / Inconsistent | 0 / 2 (1 minor omission, not significant, is counted in Corrections) |
| Accuracy / citation quality | 100.0% / 100.0% |
| Cards audited: Complete / Partial / Shallow / Wrong | 2 / 0 / 0 / 0 |
| Depth / depth, usable | 100.0% / 100.0% |

## How the sample was selected
Standard level, from `ledger/components/manager/citations.tsv` (164 rows, written by the gate; unchanged by my run).

- Group A: every citation in the component README (`lld/manager/README.md`), rows 27-82, 56 rows.
- Group B: no row carries an `inferred` or `assumed` label in the table. The four inline marks were judged outside the sample (below).
- Group C: the only headings matching the rule words ("Business rules", "Outbound calls") are in the README, so they are already in group A.
- Group D: all other rows whose index is divisible by 7: rows 7, 14, 21, 84, 91, 98, 105, 112, 119, 126, 133, 140, 147, 154, 161 (15 rows).
- Group E: the component calls no other component (`calls_into` is empty in `components.json`). The one outbound action, `subprocess.Popen([sys.executable, 'app.py'])` (`manager.py:50`), is spawn-only and the card says so.

Total 71 rows, all opened in this round.

## Earlier corrections re-confirmed
Not applicable: first verification of this component.

## Corrections
| # | Page and line, or citation row | Verdict | Weight | What the code shows | Evidence | Correction |
| --- | --- | --- | --- | --- | --- | --- |
| V-001 | lld/manager/README.md:92-94 (rows 56, 59, 61) | Inconsistent | minor | "None supplied here" rests on the absence of a default in the two source files, so it needs the `(inferred` mark. | `manager.py:9-10`, `manager.py:31-39` | Write "None supplied here (inferred: no default in the two files)". |
| V-002 | lld/manager/README.md:92-94 | Omission | minor | `config_app.json` and `config_node.json` give example `manager` values: host `localhost`, port `6999`, mode `self`. The page names only `config.json`. | `config_app.json:7-11`, `config_node.json:7-11` | Add a note that the shipped example configs supply these values. |

## Coverage findings
Gate result PASS (report: `ledger/components/manager/verification-coverage.md`). All measures are 100.0%. The mark sweep lists four candidates: README lines 92-94 give V-001; `manager.md:59` "only" is shown by `manager.py:17-20` and needs no mark. No drift since the stored inventory. `ledger/not-documented.md` has no row for this component's files. Totals: 2 files and 99 lines in `components.md`, in the coverage report and in my own count.

## Depth findings
| File | Card | Score | What is missing |
| --- | --- | --- | --- |
| `manager.py` | `restart` (`manager.py:29-42`) | Complete | Nothing: the mode read before the try, both modes, `check=True`, the unsupported-mode raise, the catch of `Exception` and the 500-first tuple are all described. |
| `supervisor-conf-gen.py` | `_generate_conf` (`supervisor-conf-gen.py:6-14`) | Complete | Nothing: field order, lowercase booleans and the trailing newline are covered. |

The component has fewer than seven files, so the largest card of each file was audited. Endpoint cards: `GET /` and `GET /restart` list inputs (none), auth (none in handler), response paths and data touched, matching `manager.py:15-42`.

## Diagram findings
| Diagram | D1 | D2 | D3 | D4 | D5 | D7 | D9 | Note |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| README structure flowchart | ok | ok | ok | ok | ok | ok | ok | Four edges, each with an evidence row, judged. Read, not rendered. |
| manager.md call graph | ok | ok | ok | ok | ok | ok | ok | One edge `restart` to `_restart` (`manager.py:34-35`). |
| supervisor-conf-gen.md call graph | ok | ok | ok | ok | ok | ok | ok | Edges at `supervisor-conf-gen.py:23`, `:32`. |
| routes.md `GET /` sequence | ok | ok | ok | ok | ok | ok | ok | `alt` for framework-dependent errors, marked inferred. |
| routes.md `GET /restart` sequence | ok | ok | ok | ok | ok | ok | ok | Four participants; `alt`/`opt` blocks closed. |

No dashed edges. No outside system is missing: `supervisorctl` and `app.py` are drawn.

## Data dictionary and mind map findings
Not present yet in component scope; left to the whole verification. The files the component owns are `config.json` (read, `manager.py:9`) and the two generated `.conf` files (written, `supervisor-conf-gen.py:36-42`); the README data table lists all three.

## Knowledge base findings
Not present yet; left to the whole verification. The four pages carry front matter whose `reads`, `writes` and `exposes` match the code.

## Readability and prose findings
The README opens with a summary table and responsibility, in a sensible order. Every function is findable from the module index. No claim numbers or template text left. Every fifth cited README sentence or row says no more than its citation.

## Ledger findings
`progress.md` and `ledger/coverage-ledger.md` belong to planning and are not this component's finding. No `not-documented.md` row concerns it.

## Consistency findings
Names (`manager`, `supervisorctl`, `app.py`, `smonitor`) agree across the four pages. The README's "2 files, 99 lines, 6 functions, 2 routes" matches the code. No secret value appears in the pages. The page claim that the generator names `smonitor.py` and the manager launches `app.py` holds (`supervisor-conf-gen.py:20`, `manager.py:50`).

## Noticed outside the re-check

## Limits
A standard sample was checked, not every citation. The coverage script matches names, not meaning, and the depth audit covers only the two largest cards and the two endpoint cards. Diagrams were read, not rendered. Verification shows the analysis matches the code, not what runs in production. Flask's handling of `return 500, jsonify(...)` was not run; the pages hedge it with an `assumed` mark, which is consistent. The model that wrote the analysis is not stated, so I cannot say whether the same model wrote and verified it; a person or another model should re-check a few confirmed statements.

## Page fingerprints
| Page | Fingerprint |
| --- | --- |
| `lld/api/manager/routes.md` | `06d30923745e` |
| `lld/manager/README.md` | `7bc01a964ca5` |
| `lld/manager/manager.md` | `ecf0915a20a1` |
| `lld/manager/supervisor-conf-gen.md` | `ac2cffe3b1fe` |
| (fingerprint) | `441ee69ed55f7c51` |
| (scope) | `component:manager` |

## Everything checked
| Citation row | Why selected | Verdict | Note |
| --- | --- | --- | --- |
| 27-55, 57-58, 60, 62-82 | Group A | Confirmed | Lines reopened; app.py:328-331 is `_restart` calling `requests.get(.../restart)`; app.py:151-154 is the monitor's `jsonify(error), 500`; requirements.txt:1 is `flask`. |
| 56, 59, 61 | Group A | Confirmed | Citations hold; the missing mark is V-001. |
| 7, 14, 21, 84, 91, 98, 105, 112, 119, 126, 133, 140, 147, 154, 161 | Group D | Confirmed | Lines reopened. |
| routes.md:162, 188; manager.md:284; README:102 | Marks outside the sample | Confirmed | `assumed`/`inferred` marks rest on Flask conversion, no handler exception block, and a search for `logger\|logging` with 0 hits (repeated). |
| Group E | Calls into other components | Confirmed | None exist. |
| Diagrams, ledger, consistency | Steps 6-7 | Confirmed | See findings above. |

## For the skills
none
