# HTTPS Migration Summary Report: monitor-app, local, 2026-12-01

Phase: 1
Overall result: not proven

Selected rows: HTTP-001, HTTP-002, HTTP-006 (local). Not touched: HTTP-003, HTTP-004, HTTP-005, HTTP-007 (mutual TLS task), HTTP-008, HTTP-009, HTTP-010. Phase 1 is complete except the owner's confirmation of `https-migration/https-inventory.md`; no source file has been edited.

## Successfully Migrated Endpoints
| Endpoint | Role | Certificate (issuer, expires) | Renewal | Evidence |
| --- | --- | --- | --- | --- |

## Changed, live check pending
| Endpoint | Changed in | Live check | Human action |
| --- | --- | --- | --- |

## Endpoints Remaining on HTTP
| Endpoint URL | Reason | Priority | Action Required | Owner | Review date |
| --- | --- | --- | --- | --- | --- |

## Endpoints with Warnings
| Endpoint URL | Warning | Recommended Action |
| --- | --- | --- |

## Not proven
| Endpoint | Check | Reason not run | Who can run it |
| --- | --- | --- | --- |
| HTTP-001, HTTP-002, HTTP-006 | All Phase 3 checks and "Configuration alone" | Phase 1 only: no change made yet; no test environment; no application run and no network probe allowed | Migrator in Phase 3, after the owner confirms the inventory |

## Rollback
Nothing to roll back: only files under `https-migration/` were added.

## Statistics
- Total endpoints identified: 3
- Successfully migrated: 0 (0%)
- Changed, live check pending: 0
- Remaining on HTTP: 0 (0%)
- Blocked by infrastructure: 0
- Not proven: 3

## Phase 1 results
- Scanner: 109 raw plain-http lines, 5 after the allowlist, 5 locations needing a decision (`manager.py:24` in scope; `app.py:331`, `app.py:439`, `oauth.config.example.json:8`, `oauth.config.example.json:21` out of scope).
- Baseline: `python3 -m py_compile ...` exit 0, saved in `https-migration/tests-before.txt`. The repository has no test suite.
- `assessing-change-impact`: not installed, not run.
- Human action: owner confirms the inventory in a pull request comment, then answers the open decisions in the inventory.
