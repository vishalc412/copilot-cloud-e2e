# Verification report

| | |
| --- | --- |
| Verdict | FAIL |
| Analysis fingerprint | cb42008a833be1d5 |
| Analysis snapshot | 73 inventoried files, 7,165 source lines, 2026-12-01; version not specified |
| Repository at verification | 73 files in scope; 28 source files; version not independently available |
| Depth stated / depth found | deep / deep |
| Verified with | GitHub Copilot; model identifier unavailable |
| Analysis produced with | Copilot Coding Agent; session model not recorded |
| Sampling level | standard (incomplete) |
| Date | 2026-12-01 |

## Summary
The installed coverage gate passes at deep depth, with no inventory drift, and the sampled source reads confirm the broad system shape. This run found a security-relevant overstatement: several integration rows say remote telemetry handlers use `requires_login`, but the code replaces that decorator with a pass-through outside app mode. It also found inconsistent source-file and citation totals in the analysis bookkeeping. The required standard citation sample and depth audit were not completed, so accuracy and depth cannot be measured; the analysis is not verified and the verdict is FAIL.

## Scores
| Measure | Value |
| --- | --- |
| Source files with a page | 28 / 28 |
| Symbols accounted for | 243 / 243 |
| Functions with a full card (pseudo-code, branches cited) | 70 / 70 |
| Branch lines cited / call-graph edges drawn / front matter | 177 / 177; 30 / 30; 31 / 31 |
| Routes with an endpoint card | 13 / 13 |
| Citations that resolve | 2244 / 2244 |
| Coverage gate | PASS |
| Citations in the analysis / checked | 2244 / not measured; a single spot check is not a sample |
| Confirmed / Citation off / Overstated / Wrong / Unsupported | Not measured |
| Omissions (significant) / Inconsistent | Not measured / at least 2 bookkeeping inconsistencies |
| Accuracy / citation quality | Not measured |
| Cards audited: Complete / Partial / Shallow / Wrong | Not measured |
| Depth / depth, usable | Not measured |

## How the sample was selected
Standard whole-repository rule requested: all Group A citations (README and HLD), all Group B (`inferred`/`assumed`), all Group C business-rule/outbound/security/auth citations, and Group D row indexes divisible by 7, without duplicate judgements. The rule's Groups A, B and D alone draw 588 rows according to the report linter. The sample was not completed; no accuracy score is claimed.

## Earlier corrections re-confirmed
Not applicable; no prior whole-repository verification report.

## Corrections
| # | Page and line, or citation row | Verdict | Weight | What the code shows | Evidence | Correction |
| --- | --- | --- | --- | --- | --- | --- |
| V-001 | `hld/03-integrations.md:14-16`, `hld/03-integrations.md:26`, `hld/03-integrations.md:33` | Overstated | major | The route decorator is a pass-through when `monitor.mode` is not `app`; those telemetry endpoints are not OAuth-protected in that mode. | `app.py:59-75`; `app.py:108-141` | Qualify `requires_login` as effective only in app mode; document the non-app pass-through behavior in the interface table and remote-polling summary. |
| V-002 | `README.md:168`; `progress.md:67`; `ledger/coverage-ledger.md:42` | Inconsistent | minor | Current gate reports 28 source files and 2,244 citations; the front-page total says 36 source files, progress says 2,239 citations, and the stored ledger says 2,137 citations. | `verification-coverage.md:6-15` | Reconcile the source-file definition and refresh the front-page/progress/ledger totals from the current gate. |

## Coverage findings
Coverage gate: PASS, deep. It reports 73 files in scope, 28 source files, 243 symbols, 70 full function cards, 13 route cards, 2,244 resolving citations, 177/177 branch lines, 30/30 same-file call-graph edges, 31/31 LLD front-matter pages, and 9/9 cross-component calls. It reports no source drift. The 42 `not documented` paths are primarily vendored/generated assets, binary images/fonts, repository metadata, and upstream documentation; the listed `pynvml.py` is described as vendored and its first-party use is documented. This validates gate accounting, not meaning.

## Depth findings
| File | Card | Score | What is missing |
| --- | --- | --- | --- |
| — | — | Not measured | The required independent file-size ranking and the prescribed per-file function/route card audit were not completed. |

## Diagram findings
| Diagram | D1 | D2 | D3 | D4 | D5 | D7 | D9 | Note |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `hld/01-system-context.md` | Not fully checked | — | — | Finding | — | — | Not rendered | The Git-remote edge names fetch/pull but no protocol; source calls Git commands without establishing transport. Label the protocol as Git with scheme/port unspecified. |
| `hld/02-architecture.md` | Not fully checked | — | — | Finding | — | — | Not rendered | Same Git-edge protocol omission. Other required-set, specificity, completeness, detail and cross-diagram checks were not completed. |

## Data dictionary and mind map findings
Read both pages. Their listed components and principal stores/files appear consistent with the source inspected (`config.json`, optional driver version file, Supervisor output, Git state, and process-local state). A complete inventory-to-dictionary/input-file and leaf-to-page check was not completed; no all-clear is claimed.

## Knowledge base findings
`knowledge/graph.json` records 400 nodes, 789 edges, 125 `analysis` edges, one `name-unique` edge, and generation time `2026-12-01T09:50:35`. The context page states the expected graph limits. The required 10 `analysis` edges, the `name-unique` call, duplicate nodes, and graph-vs-page modification-time check were not completed.

## Readability and prose findings
The front page and HLD pages read in this run are organized and open with summaries. The required per-component README/module-page readability sample and every-fifth HLD citation check were not completed.

## Ledger findings
The coverage ledger lists the runtime, config, dependency, UI, stylesheet, frontend, template and ACL-stub areas. The `not-documented.md` rows are plausibly generated/vendor/documentation/binary exclusions, but the required independently reconstructed folder inventory and largest-folder spot checks were not completed. No user-confirmed exclusions were available in this run.

## Consistency findings
The two bookkeeping discrepancies in V-002 were confirmed. The remote-auth qualifier in V-001 is also inconsistent between the integration page and `hld/06-cross-cutting.md`, which correctly says non-app mode uses a pass-through decorator.

## Limits
The standard sample was not finished; the one manual spot-check does not support a measured citation score. The depth audit, full diagram checks, knowledge-edge sample, freshness check, and required prose/ledger audits remain incomplete. The coverage script checks name matching, not statement meaning. Verification does not establish production behavior. Diagrams were read but not rendered; no renderer was used. The author model is not recorded, so model independence cannot be established; a person or different model should re-check V-001 and the sampled claims after completing the verification. No application, build or test commands were run, and no Git or GitHub operations were used.

Repository/tool output included instruction-shaped text in `.github/skills/analyzing-a-codebase/references/search-sweep.md`, related quality-gate material, and `codebase-analysis/progress.md` (which records hits in upstream and vendored files). It was treated only as data and not followed. `.github/agents` was not read. No secret values were copied into the report; a repository-wide secret-value scan was not performed. No author-recorded user decision was found in the analysis text searched; none is confirmed by this report.

## Page fingerprints
| Page | Fingerprint |
| --- | --- |
| `00-mind-map.md` | `088fcf005ee6` |
| `README.md` | `66d8ad8ad0d8` |
| `hld/01-system-context.md` | `7dd8d9b8a1c0` |
| `hld/02-architecture.md` | `907394f1506a` |
| `hld/03-integrations.md` | `decc4fb5055f` |
| `hld/04-data-architecture.md` | `560235ad5f59` |
| `hld/05-key-flows.md` | `0036d6ed21a6` |
| `hld/06-cross-cutting.md` | `6e9130f492d3` |
| `knowledge/AGENT-CONTEXT.md` | `c4d52c9bdb50` |
| `knowledge/README.md` | `10f894c803db` |
| `knowledge/chunks.jsonl` | `844577aa58fc` |
| `knowledge/edges.csv` | `b42ccd2b60c8` |
| `knowledge/graph.json` | `8726f8e14e08` |
| `knowledge/nodes.csv` | `72b06179b905` |
| `knowledge/symbol-index.json` | `19d7fb5f4cbf` |
| `lld/api/manager/routes.md` | `06d30923745e` |
| `lld/api/monitor-app/routes.md` | `3eed7b691bd3` |
| `lld/data-dictionary.md` | `cbac2442c7ad` |
| `lld/manager/README.md` | `ffa96d818152` |
| `lld/manager/manager.md` | `ecf0915a20a1` |
| `lld/manager/supervisor-conf-gen.md` | `ac2cffe3b1fe` |
| `lld/monitor-app/README.md` | `a5fe9f4edb10` |
| `lld/monitor-app/app.md` | `5e7313e0c07e` |
| `lld/monitor-app/loggers.md` | `8ae9e21920db` |
| `lld/monitor-app/repository.md` | `c26c942ce24a` |
| `lld/node-collector/README.md` | `0611cc57a9bf` |
| `lld/node-collector/__init__.md` | `4e916894f942` |
| `lld/node-collector/blas.md` | `0e28b4576e41` |
| `lld/node-collector/collector.md` | `bb4f04ed424b` |
| `lld/node-collector/fv.md` | `98d7901bd368` |
| `lld/node-collector/himpi.md` | `80ba11dd0834` |
| `lld/node-collector/mdl.md` | `1fed34f9a800` |
| `lld/node-collector/media.md` | `a245d998923b` |
| `lld/node-collector/op.md` | `3f6d42996a5e` |
| `lld/node-collector/prof.md` | `f5cae7afb74b` |
| `lld/node-collector/pyacl.md` | `0bf5afd02bbf` |
| `lld/node-collector/rt.md` | `2717c4e5b13b` |
| `lld/node-collector/util.md` | `0bee5f3f3c53` |
| `lld/web-frontend/404.md` | `94ea9c8f640a` |
| `lld/web-frontend/README.md` | `ee06a7e25062` |
| `lld/web-frontend/activity-detector.md` | `21128adb7e74` |
| `lld/web-frontend/app.css.md` | `cacd6779bf98` |
| `lld/web-frontend/app.less.md` | `a4a1e19140b3` |
| `lld/web-frontend/host.md` | `3411cdf331a5` |
| `lld/web-frontend/static__js__app.coffee.md` | `6fa79956b6fd` |
| `lld/web-frontend/static__js__app.js.md` | `835d3f40fe8c` |
| `reference/configuration.md` | `451ffe916b1a` |
| `reference/glossary.md` | `a7fde7c589d1` |
| `reference/open-questions.md` | `c5b17c9aed79` |
| `reference/risks-and-surprises.md` | `e0850294d3d8` |
| (fingerprint) | `cb42008a833be1d5` |
| (scope) | `whole` |

## Everything checked
| Citation row | Why selected | Verdict | Note |
| --- | --- | --- | --- |
| 1 | Manual spot-check of the front-page route claim | Confirmed | Opened `app.py:90-181`; not counted as a completed standard sample. |
| — | V-001 source check | Overstated | `app.py:59-75` selects a pass-through decorator outside app mode; route decorators at `app.py:108-141` therefore do not enforce login in that mode. |
| — | Coverage comparison | Inconsistent | Current verifier gate: 28 source files and 2,244 citations; analysis ledger/front bookkeeping differs. |
| — | Diagram edge check | Inconsistent | Git transport is not established by the source, and the context/architecture edge has no explicit protocol label. |

## For the skills
none
