# Verification report

| | |
| --- | --- |
| Verdict | PASS AFTER CORRECTIONS |
| Re-check of | `verification-report-2026-12-01.md` (fingerprint 5beb1a84a00d6d58) |
| Analysis fingerprint | eff21d8959ff8d92 |
| Analysis snapshot | 73 inventoried files, 7,165 source lines, 2026-12-01; no version given |
| Repository at verification | 73 inventoried files, no version given; the 73 files match the inventory |
| Depth stated / depth found | deep / deep; after the re-audit 11 of 11 audited cards are Complete (earlier round: 6 Complete, 5 Partial) |
| Verified with | GitHub Copilot cloud agent, claude-sonnet-5.5 |
| Analysis produced with | Copilot Coding Agent (Copilot default model); revision by the same Copilot default model; front page: "Copilot Coding Agent; session model not recorded" |
| Sampling level | standard (earlier round); bounded re-check now |
| Date | 2026-12-01 |

After corrections: every flagged statement re-checked: 7 of 7 confirmed.

## Summary

This is a bounded re-check, allowed because the earlier report is PASS AFTER CORRECTIONS with accuracy 100.0% (at least 95%) and `revision-log.md` records the revision. The coverage gate was rerun and passes (2360 of 2360 citations resolve; 42 mark-sweep candidates). All seven earlier corrections (V-001 to V-007) were re-opened against the cited source lines and all hold. The five cards that were Partial are now Complete, so depth after the re-audit is 11 of 11 audited cards Complete (100.0%). No new blocking finding. The earlier verdict, PASS AFTER CORRECTIONS, is carried; it is the earlier round's verdict because this re-check draws no new sample. Authors' model and verifier's model differ (Copilot default model against claude-sonnet-5.5). No secret value was seen in the re-opened pages.

## Scores

Rows from the earlier round are labelled as such; the coverage rows and the depth rows are remeasured.

| Measure | Value |
| --- | --- |
| Source files with a page | 28 of 28 |
| Symbols accounted for | 243 of 243 |
| Functions with a full card (pseudo-code, branches cited) | 70 of 70 |
| Branch lines cited / call-graph edges drawn / front matter | 177 of 177 / 30 of 30 / 32 of 32 |
| Routes with an endpoint card | 13 of 13 matched (10 real routes plus 3 vendor-file false matches the README explains) |
| Citations that resolve | 2360 of 2360 |
| Coverage gate | PASS |
| Citations in the analysis / checked | 2308 / 797 (earlier round's sample) |
| Confirmed / Citation off / Overstated / Wrong / Unsupported | 797 / 0 / 0 / 0 / 0 |
| Omissions (significant) / Inconsistent | 0 / 2 (earlier round; both corrected and re-confirmed) |
| Accuracy / citation quality | 100.0% / 100.0% |
| Cards audited: Complete / Partial / Shallow / Wrong | 11 / 0 / 0 / 0 (after re-auditing the five Partial cards) |
| Depth / depth, usable | 100.0% / 100.0% |

## How the sample was selected

No new sample was drawn. The list is every earlier correction (V-001 to V-007, seven items; no other sampled claim was outside Confirmed), plus every page `status.py --pages-changed-since verification-report.md` listed as changed: `README.md`, `lld/node-collector/collector.md`, `lld/web-frontend/static__js__app.js.md`, and the generated `knowledge/` files. The README bookkeeping named in the revision log (36 inventoried source entries against 28 gated files, 2,360 citations, 10 routes) was re-checked as the log says its page fingerprint omits it. The five Partial cards were re-audited in full against the code, the way the depth audit scores cards.

## Earlier corrections re-confirmed

| # | Statement now | Lines re-opened | Result |
| --- | --- | --- | --- |
| V-001 | `ledger/not-documented.md` rows: `README.md` is the test-repository readme, `README.upstream.md` the upstream readme | `README.md:1-9` (test repository, names `README.upstream.md` as the application's own readme at line 9), `README.upstream.md:3-7` (application introduction) | Confirmed |
| V-002 | `collector.md` step 3 states the positive-total branch plainly; `run-notes.md` records the correction | `collector.py:140-141` (`other_partitions = None`, total set to 0), `collector.py:193-196` (`if other_partitions_total > 0:` builds `{'total': ...}`). The branch is visible in code, so no inference mark is needed; no `inferred` remains on it (searched `collector.md` and `run-notes.md`) | Confirmed |
| V-003 | `_update_psutil_static_info` card: device fields, brand fallback, output, side effects, propagating errors | `collector.py:135-217`: device holds `name`, `fstype`, `mount_points`, then `category` and `total`; `brand` is `cpu_info.get('brand') or cpu_info.get('brand_raw')` (line 202); no `try`; returns nothing. Branch line numbers 143, 144, 146, 149, 163, 166, 167, 171, 179, 180, 193, 202 all land on the stated statements | Confirmed |
| V-004 | `_get_full_status_psutil` card: process fields, returned fields, output, errors | `collector.py:318-421`: process attributes (350-352), cpu_times total, rss/vms/optional shared (356-363), top 30 filters (365-368), Linux-only buffers and cached (379-383), users fields (412-418); no `try`; `vm.total` divisor at 374-375, so zero total raises | Confirmed |
| V-005 | `_get_full_status_nvml` card: unguarded PID lookup and `KeyError`, memory formula, sort fallback, output, errors | `collector.py:443-499`: `_process_info[p.pid]` at 460 has no guard; `int(1000.0 * mem_info.used / mem_info.total) / 10.0` at 453; sort key `i['gpu_memory'] or 0` at 463; four separate `except NVMLError_NotSupported` at 473, 477, 481, 488 | Confirmed |
| V-006 | `process_info_message` card: complete branches, pseudo-code, output, errors | `static/js/app.js:98-164`: error early return (111-113), memory total always formatted (114), system/boot/others if-else with `N/A` (115-135), optional swap (136-138), partitions loop (139-145), Moment boot time and uptime (146-148), GPU and NPU loops (149-162), returns the same object (163). The earlier report's evidence range (169-195) belongs to `process_status_message`, as the log says; the corrected range 98-164 is right | Confirmed |
| V-007 | `init(raw_config)` card: callbacks, branches, error paths, ordered pseudo-code | `static/js/app.js:453-687` and `347-350`: socket options (472-475); connect, connect_error, connect_timeout, pong, reconnect, reconnect_attempt with 401 redirect and error alert (517-533), reconnect_failed, clients parsing (539-562); app-mode host map and four keyed handlers (563-630); local mode (631-658); uptime interval and destroy (662-667); detector (668-686) with implicit `undefined` return otherwise. `host_map[name]` undefined for an unknown name makes `handle_update_result_message` throw at `host.update_result` (349), as the card says and marks inferred | Confirmed |

## Corrections

Unresolved corrections: none. Every earlier correction was applied and holds (7 of 7). No new correction.

## Coverage findings

`verification-coverage.md` was rewritten by this run: PASS at deep depth, 2360 of 2360 citations, 13 route matches (10 real, 3 in excluded minified vendor files, as the README explains), 42 mark-sweep candidates (38 earlier plus 4 in the revised cards). `ledger/not-documented.md` rows were read again: the two readme rows are now accurate, the rest are vendored, minified, binary or generated files. The 36 inventoried source entries against 28 gated files is explained in `README.md:10`; the inventory does hold 36 entries of kind source. The 2,360 total matches the gate, `progress.md:67` and `ledger/coverage-ledger.md`. Ten route decorators in `app.py` and `manager.py` match the 10 routes claimed.

## Depth findings

| File | Card | Score | What is missing |
| --- | --- | --- | --- |
| app.py | `_collect_remote_status` | Complete | nothing (earlier round) |
| app.py | `_get_remote_data` | Complete | nothing (earlier round) |
| app.py | `socket_connect` | Complete | nothing (earlier round) |
| app.py | `GET /api/check_update` | Complete | nothing (earlier round) |
| manager.py | `GET /restart` | Complete | nothing (earlier round) |
| loggers.py | `get_logger` | Complete | nothing (earlier round) |
| collector.py | `_update_psutil_static_info` | Complete | nothing; was Partial |
| collector.py | `_get_full_status_psutil` | Complete | nothing; was Partial |
| collector.py | `_get_full_status_nvml` | Complete | nothing; was Partial |
| static/js/app.js | `process_info_message` | Complete | nothing; was Partial |
| static/js/app.js | `init(raw_config)` | Complete | nothing; was Partial |

Depth after the re-audit: 11 of 11 Complete (100.0%), against 6 of 11 (54.5%) before. The six cards that were Complete are in pages whose fingerprints are unchanged.

## Diagram findings

Not re-checked: no diagram page changed in the revision beyond the earlier round's. No per-diagram score is claimed.

## Data dictionary and mind map findings

Not re-checked; the mind map page fingerprint is unchanged (`088fcf005ee6`).

## Knowledge base findings

`knowledge/` files are generated and changed with the card edits. Not re-sampled; their edges were not part of the list.

## Readability and prose findings

The five revised cards read in order: steps, pseudo-code, branches table, output and errors. They are plain and specific.

## Ledger findings

Re-read `ledger/not-documented.md`; see Coverage findings.

## Consistency findings

The totals 28 of 28, 243, 70, 10 routes, 36 inventoried entries and 2,360 citations agree among `README.md`, `progress.md`, `ledger/coverage-ledger.md` and the gate's own output.

## Noticed outside the re-check

| # | Page and line | Note |
| --- | --- | --- |
| N-01 | `README.md:3` | The status line still says "not re-verified. Independent re-check is reserved for a separate session"; it is stale once this re-check is recorded. The author should update it. |
| N-02 | `lld/web-frontend/static__js__app.js.md:171` | The caller citation `static/js/app.js:582-591` for the `info` handler spills into the `status` handler (588 onward); `static/js/app.js:574-587` would be exact. The call at line 583 is inside the range, so the statement holds. |

## Limits

- Bounded re-check: no new citation sample was drawn; the 797-row sample and its 100% accuracy are the earlier round's. Of that round's limits, about 450 sampled rows were read by hand and the rest were accepted on an identifier match; this round did not extend that.
- Only the seven corrected statements, the five Partial cards, the README bookkeeping and the changed pages named above were re-opened; unchanged cards were not re-audited.
- The coverage script matches names, not meaning. The 42 mark-sweep candidates were not individually judged.
- The depth audit covers 11 named cards, not every card.
- Diagrams were not re-read or rendered; the knowledge graph was not re-sampled.
- Verification shows the analysis matches the code, not what runs in production; the application was not run.
- The author's model is recorded only as the Copilot default model (the front page says the session model is not recorded), so whether it differs from the verifier is not confirmed from the analysis itself.

## Page fingerprints

| Page | Fingerprint |
| --- | --- |
| `00-mind-map.md` | `088fcf005ee6` |
| `README.md` | `f4dc83938ace` |
| `hld/01-system-context.md` | `27d0a94d7ed2` |
| `hld/02-architecture.md` | `e4b9ffce7eed` |
| `hld/03-integrations.md` | `5ee17d9a2df2` |
| `hld/04-data-architecture.md` | `560235ad5f59` |
| `hld/05-key-flows.md` | `7bcef939b1be` |
| `hld/06-cross-cutting.md` | `6e9130f492d3` |
| `knowledge/AGENT-CONTEXT.md` | `c4d52c9bdb50` |
| `knowledge/README.md` | `c3b10b9c9dd0` |
| `knowledge/chunks.jsonl` | `c63bfdd94ad4` |
| `knowledge/edges.csv` | `b42ccd2b60c8` |
| `knowledge/graph.json` | `65307e98d126` |
| `knowledge/nodes.csv` | `522b127c2139` |
| `knowledge/symbol-index.json` | `1aabbc144782` |
| `lld/api/README.md` | `47a7196d6aaa` |
| `lld/api/manager/routes.md` | `06d30923745e` |
| `lld/api/monitor-app/routes.md` | `6f2c2afa6466` |
| `lld/data-dictionary.md` | `cbac2442c7ad` |
| `lld/manager/README.md` | `ffa96d818152` |
| `lld/manager/manager.md` | `ecf0915a20a1` |
| `lld/manager/supervisor-conf-gen.md` | `ac2cffe3b1fe` |
| `lld/monitor-app/README.md` | `09cd1ab38434` |
| `lld/monitor-app/app.md` | `ad23c315c525` |
| `lld/monitor-app/loggers.md` | `8ae9e21920db` |
| `lld/monitor-app/repository.md` | `c26c942ce24a` |
| `lld/node-collector/README.md` | `0611cc57a9bf` |
| `lld/node-collector/__init__.md` | `4e916894f942` |
| `lld/node-collector/blas.md` | `0e28b4576e41` |
| `lld/node-collector/collector.md` | `9e3d9ef4fcf5` |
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
| `lld/web-frontend/static__js__app.js.md` | `0948976cb007` |
| `reference/configuration.md` | `451ffe916b1a` |
| `reference/glossary.md` | `a7fde7c589d1` |
| `reference/open-questions.md` | `c5b17c9aed79` |
| `reference/risks-and-surprises.md` | `330f6e7670b1` |
| (fingerprint) | `eff21d8959ff8d92` |
| (scope) | `whole` |

## Everything checked

Re-checked claims: V-001 to V-007, 7 of 7 Confirmed (see Earlier corrections re-confirmed). Bookkeeping re-checked: the 36 source entries in `ledger/inventory.json`, the 10 route decorators in `app.py` and `manager.py`, the 2,360 citation total across `README.md`, `progress.md`, `ledger/coverage-ledger.md` and the gate. The five earlier Partial cards were re-audited in full against their functions.

| Citation row | Why selected | Verdict | Note |
| --- | --- | --- | --- |
| rows on `collector.md` card for `_update_psutil_static_info` (`collector.py:135-217`) | V-002, V-003 | Confirmed | every branch line number checked against the code |
| rows on `collector.md` card for `_get_full_status_psutil` (`collector.py:318-421`) | V-004 | Confirmed | |
| rows on `collector.md` card for `_get_full_status_nvml` (`collector.py:443-499`) | V-005 | Confirmed | |
| rows on `static__js__app.js.md` card for `process_info_message` (`static/js/app.js:98-164`) | V-006 | Confirmed | |
| rows on `static__js__app.js.md` card for `init(raw_config)` (`static/js/app.js:453-687`) | V-007 | Confirmed | |
| `ledger/not-documented.md` readme rows | V-001 | Confirmed | |

## For the skills

- none
