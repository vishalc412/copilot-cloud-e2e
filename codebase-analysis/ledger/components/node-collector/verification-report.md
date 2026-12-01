# Verification report

| | |
| --- | --- |
| Verdict | PASS |
| Scope | component node-collector |
| Analysis fingerprint | `1b7eef62151f0dd7` (component node-collector, confirmed unchanged at finish) |
| Analysis snapshot | 12 source files (13 files in scope with `config_node.json`), 1,287 lines, from `components.md`, generated 2026-12-01 |
| Repository at verification | 12 source files, 1,287 lines, same commit as the snapshot |
| Depth stated / depth found | deep / deep |
| Verified with | GitHub Copilot coding agent (session model not disclosed to the agent) |
| Analysis produced with | not stated |
| Sampling level | standard |
| Date | 2026-12-01 |

## Summary
`node-collector` is a small, well-bounded in-process library (`collector.py`, `pyacl.py`, ten declaration-only
ACL stub files under `stubs/acl/`, plus the `config_node.json` example configuration). Every one of the 167
sampled citations (all of group A, the one `inferred`-marked citation in group B, and the 47 index-divisible-by-7
citations in group D) was reopened against the code and confirmed as written: no citation was off, overstated,
wrong or unsupported, and no omission or inconsistency was found. The depth audit covered the five largest
real-code functions (three in `collector.py`, three in `pyacl.py` — `_get_full_status_psutil` is the largest
function in the component and `acl_init` is `pyacl.py`'s largest) plus the four largest declaration-only stub
files (`stubs/acl/media.pyi`, `himpi.pyi`, `mdl.pyi`, and the package's `__init__.pyi`, the 3rd file in alphabetical
order); every card's steps, pseudo-code and branch table matched the code line for line. The component has no
routes of its own, so no endpoint cards or sequence diagrams were expected, and the single outbound call this
component makes into another component (`collector._update_package_info` to `monitor-app`'s `repository.get_head`)
is cited correctly on the calling card. The component's one diagram (its structure flowchart) names specific,
technology-labelled nodes with every edge evidenced and consistent with the modules table. Coverage is 100%
across every measure the gate checks. The analysis is reliable within this component's scope; a manager can rely
on the `node-collector` pages as accurate for the files and symbols they cover.

## Scores
| Measure | Value |
| --- | --- |
| Source files with a page | 12 / 12 (100%) |
| Symbols accounted for | 33 / 33 (100%) |
| Functions with a full card (pseudo-code, branches cited) | 30 / 30 (100%) |
| Branch lines cited / call-graph edges drawn / front matter | 94/94 branch lines; 13/13 same-file call edges; 13/13 pages with front matter (all 100%) |
| Routes with an endpoint card | 0 / 0 (100%, no routes declared in this component) |
| Citations that resolve | 449 / 449 (100%) |
| Coverage gate | PASS |
| Citations in the analysis / checked | 449 / 167 |
| Confirmed / Citation off / Overstated / Wrong / Unsupported | 167 / 0 / 0 / 0 / 0 |
| Omissions (significant) / Inconsistent | 0 (0 significant) / 0 |
| Accuracy / citation quality | 100.0% / 100.0% |
| Cards audited: Complete / Partial / Shallow / Wrong | 10 / 0 / 0 / 0 |
| Depth / depth, usable | 100.0% / 100.0% |

## How the sample was selected
Ran `coverage.py --component node-collector`, which wrote `ledger/components/node-collector/citations.tsv`
(449 rows) and `verification-coverage.md`. Selected at the `standard` level, applying the component-scope
rule that group A is the component's own `README.md` instead of `hld/`:

- **Group A** (citations on `lld/node-collector/README.md`, the component's front page): all 119 rows (indexes 1-119).
- **Group B** (citations labelled `inferred` or `assumed`): all rows with that label — 1 row (index 428, `lld/node-collector/pyacl.md:431`).
- **Group C** (citations under a heading containing "rule", "outbound", "calls out", "integration", "security",
  "secret", "auth" or "permission"): none of the headings on this component's pages (`## Business rules`,
  `## Call graph`, `## Declaration groups`, etc.) matched any of those words, so group C is empty for this
  component. (The business-rule rows R-01..R-07 already fall in group A, since they are on `README.md`.)
- **Group D** (all other citations, index divisible by 7): 47 rows, one from each of indexes 126, 133, 140, 147,
  ... 448 (every 7th row of the 449, skipping the 119 already counted in group A and the 1 in group B).
- **Group E** (calls into other components): the coverage report's "Calls into other components" list, 1 row —
  `collector.py`'s `_update_package_info` calling `monitor-app`'s `repository.get_head` at `collector.py:105`.

167 rows checked in total (119 + 1 + 47), plus the 1 group-E call. A second reader given the same fixed rule
(groups A and B in full, group D's index-divisible-by-7 rows) would select the same 167 rows from this
`citations.tsv`.

## Corrections
None. No sampled citation, card or diagram element required a correction.

## Coverage findings
The gate result is **PASS** at depth `deep`; every measure in `verification-coverage.md` reads 100% against
its needed share. `ledger/not-documented.md` lists no hand-written `node-collector` file (its entries are
vendored or generated files outside this component's paths, such as `pynvml.py` at the repository root, which
`components.json` does not list under `node-collector`). The component's row in `components.md` (12 source
files, 1,287 lines) matches today's count of `collector.py` (549), `pyacl.py` (172) and the ten `stubs/acl/*.pyi`
files (566 combined): no `Inconsistent` finding. The coverage report's two "To review" lists (3 unmarked
sweeping statements, 8 mark-sweep candidates) were each opened:
- The 3 unmarked sweeping statements (`README.md:28`, `README.md:59`, `README.md:170`) describe the diagram's
  own scope, the verification method (no renderer found) and an open-questions list — none states a fact about
  the code's behaviour that needs a citation mark; no change needed.
- The 8 mark-sweep candidates (`README.md:118-119`, `README.md:136-137`, `collector.md:230`, `collector.md:245`,
  `collector.md:259`, `collector.md:481`) each rest directly on an `if`/`for` condition in the cited code (for
  example `collector.py:298` `if other_partitions_total > 0`, `collector.py:124` `if win_version.minor`,
  `collector.py:503-513`'s loop over every public NPU device), not on an absence, a comment or a library; none
  needs an `(inferred` or `(assumed` mark.

## Depth findings
| File | Card | Score | What is missing |
| --- | --- | --- | --- |
| `collector.py` | `_get_full_status_psutil` (largest function, 104 lines) | Complete | — |
| `collector.py` | `_update_psutil_static_info` (2nd largest, 83 lines) | Complete | — |
| `collector.py` | `_get_full_status_nvml` (3rd largest, 57 lines) | Complete | — |
| `pyacl.py` | `acl_init` (largest function, 18 lines) | Complete | — |
| `pyacl.py` | `acl_shutdown` (2nd largest, 14 lines) | Complete | — |
| `pyacl.py` | `get_device_utilization_rates` (3rd largest, 13 lines) | Complete | — |
| `stubs/acl/media.pyi` | whole-file card (no functions, declarations only; largest stub file) | Complete | — |
| `stubs/acl/himpi.pyi` | whole-file card (2nd largest stub file) | Complete | — |
| `stubs/acl/mdl.pyi` | whole-file card (3rd largest stub file, also the 7th file alphabetically) | Complete | — |
| `stubs/acl/__init__.pyi` | whole-file card (3rd file alphabetically) | Complete | — |

No routes exist in this component (0 declared), so no endpoint cards were available to audit.

## Diagram findings
| Diagram | D1 | D2 | D3 | D4 | D5 | D7 | D9 | Note |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `lld/node-collector/README.md` structure flowchart | OK | OK | OK | OK | OK | OK | OK (read only) | Every edge has a row in the "Element / Evidence" table below it, each citation reopened and confirmed (for example `collector.py:102-105`/`repository.py:4-5` for the `collector.py`-to-`repository.py` edge). All eight nodes are named for the specific module or library they represent (`collector.py`, `pyacl.py`, `psutil and cpuinfo`, `pynvml`, `acl`, `repository.py`, `loggers.py`, `monitor-app`), none is generic. No route, deployment, data-model or lifecycle diagram was expected in this scope (no routes, no store owned by this component). No mermaid renderer was found in this environment (matching the page's own note), so the syntax was read, not rendered; no reserved words, unquoted labels or unclosed blocks were found by inspection. |

A repository-wide search for outside-system connections this component makes directly (sockets, files,
subprocesses, network clients) found none beyond what the diagram already shows (`pyacl.py` opens
`version.info` under a fixed local path; `collector.py` calls `repository.get_head`, which itself shells out —
but that subprocess call belongs to `monitor-app`'s `repository.py`, already drawn as an edge). No missing
outside system to add to this component's diagram.

## Data dictionary and mind map findings
Not applicable at component scope: this component owns no data store, and the data dictionary and mind map do
not exist yet (no front page/assembly). Left to the whole-system verification, as the skill directs.

## Knowledge base findings
Not applicable at component scope: `knowledge/graph.json`, `AGENT-CONTEXT.md` and the mind map are built at
assembly time, which has not run yet (`ledger/components/node-collector/next.md`: "assembly not run (13
whole-system pages missing)"). Left to the whole-system verification.

## Readability and prose findings
Read `lld/node-collector/README.md` and `collector.md`/`pyacl.md` as a new engineer would: each opens with a
summary row/table, the Modules table links to every page, and functions and routes can be found from the
README's Modules table and each module page's own function headings. No claim numbers (`C-154` style), no
evidence-bullet-list substitutes for explanation, and no template text were found. Checked every fifth
citing sentence/row on `README.md` (the group-A sample already covers this): none states more than its
citation supports.

## Ledger findings
Not this component's finding: `progress.md` and `ledger/coverage-ledger.md` belong to the planning step, which
a component session does not edit (confirmed: this component's writes were confined to `lld/node-collector/`
and `ledger/components/node-collector/`).

## Consistency findings
Component, module and library names (`collector.py`, `pyacl.py`, `psutil`, `pynvml`, the ten `stubs/acl/*.pyi`
files, `repository.py`, `loggers.py`, `monitor-app`) agree between `README.md`, the Modules table, each module
page, and `components.md`/`components.json`. The component's totals in `components.md` (12 files, 1,287 lines)
match both the coverage report and this session's own count. No secret value appears anywhere in the
component's pages (`config_node.json`'s `"secret": "ChangeThis"` is a placeholder in the source repository
itself, not a value introduced by the analysis, and the analysis pages do not repeat it).

## Limits
- A `standard`-level sample was checked (167 of 449 citations, plus 1 outbound call), not every citation.
- The coverage script matches names; it does not read meaning. The depth audit covers the ten cards it names
  (six real-code functions plus four whole-file stub cards), not every card on every page.
- Verification shows the analysis matches the code in this repository snapshot, not that the code matches
  what runs in production.
- The structure diagram was read, not rendered: no Mermaid renderer was available in this environment, which
  matches what the page itself states.
- This session was not told which model produced the analysis, so it cannot say whether the same model wrote
  and verified it. As a precaution, a person or a different model should re-check the confirmed statements at
  `README.md:17` (technology), `README.md:56` (`repository.py` call) and `pyacl.md:431` (the one `inferred`
  finding) before relying on this report without further review.

## Page fingerprints
| Page | Fingerprint |
| --- | --- |
| `lld/node-collector/README.md` | `252c2d7d36c5` |
| `lld/node-collector/__init__.md` | `4e916894f942` |
| `lld/node-collector/blas.md` | `0e28b4576e41` |
| `lld/node-collector/collector.md` | `6fd1806ee58b` |
| `lld/node-collector/fv.md` | `98d7901bd368` |
| `lld/node-collector/himpi.md` | `80ba11dd0834` |
| `lld/node-collector/mdl.md` | `1fed34f9a800` |
| `lld/node-collector/media.md` | `a245d998923b` |
| `lld/node-collector/op.md` | `3f6d42996a5e` |
| `lld/node-collector/prof.md` | `f5cae7afb74b` |
| `lld/node-collector/pyacl.md` | `0bf5afd02bbf` |
| `lld/node-collector/rt.md` | `2717c4e5b13b` |
| `lld/node-collector/util.md` | `0bee5f3f3c53` |
| (fingerprint) | `1b7eef62151f0dd7` |
| (scope) | `component:node-collector` |

## Everything checked
All 167 sampled rows were `Confirmed`; none needed a non-`Confirmed` row. Confirmed ranges by group:

| Citation row | Why selected | Verdict | Note |
| --- | --- | --- | --- |
| 1-119 | Group A: every citation on `lld/node-collector/README.md` | Confirmed | Technology, responsibility, structure diagram evidence, main types, modules, business rules (R-01..R-07), data, external I/O, risks and glossary all reopened against `collector.py`, `pyacl.py`, `pynvml`/`psutil` call sites, `stubs/acl/*.pyi`, `app.py` and `repository.py`/`loggers.py`. |
| 428 | Group B: the one `inferred`/`assumed`-labelled citation (`pyacl.md:431`, `get_running_processes` "Called by") | Confirmed | Repeated the search: `get_running_processes` has exactly one hit repository-wide, the declaration itself (`pyacl.py:171`); the `(inferred: ...)` mark is accurate. |
| 126, 133, 140, 147, 154, 161, 168, 175, 182, 189, 196, 203, 210, 217, 224, 231, 238, 245, 252, 259, 266, 273, 280, 287, 294, 301, 308, 315, 322, 329, 336, 343, 350, 357, 364, 371, 378, 385, 392, 399, 406, 413, 420, 427, 434, 441, 448 | Group D: every 7th row of the 449 (index divisible by 7) | Confirmed | Covers `__init__.md`, `blas.md`, `collector.md` (call graph, steps, pseudo-code, branches), `fv.md`, `himpi.md`, `mdl.md`, `media.md`, `op.md`, `prof.md`, `pyacl.md` (steps, branches, call sites including the two-caller citation at `pyacl.md:403`, verified against `collector.py:506` and `collector.py:525`), `rt.md`, `util.md`. |
| E-1 (`collector.py:105` -> `repository.py`) | Group E: the component's one outbound call | Confirmed | `collector._update_package_info` calls `repository.get_head()`; the card at `README.md:56`/`:136` and `collector.md` cite this correctly. |

Diagram, ledger and consistency checks: see the sections above; all passed with no findings.

## For the skills
none
