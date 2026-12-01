# Revision log

Applied from verification-report.md, fingerprint cb42008a833be1d5, of 2026-12-01, verdict FAIL.

| Item | Location | What was done | Old wording | Code re-opened | Agrees with the report? |
| --- | --- | --- | --- | --- | --- |
| V-001 | `hld/03-integrations.md`, `hld/01-system-context.md` | Qualified `requires_login` as effective only in app mode and documented the pass-through decorator in non-app mode, including the remote polling summary. | "The remote telemetry and self-update routes are decorated with `requires_login`"; "Remote handlers use `requires_login`" | `app.py:59-75`, `app.py:108-141`, `app.py:157-174`, `app.py:433-442` | Yes |
| V-002 | `README.md`, `progress.md`, `ledger/coverage-ledger.md` | Distinguished the 36 inventoried source-file entries from the 28 coverage-gate source files with pages and refreshed source/citation totals from the current gate. | "36 source files"; "2,239/2,239 citations"; "2137" | `ledger/coverage-report.md` | Yes |
| N-01 | `lld/api/README.md`, `README.md` | Added a single index for the monitor-app and manager endpoint cards, in route order, and linked it from the analysis front page. | none | `app.py:90-181`, `manager.py:15-42` | Yes |
| N-02 | `verification-coverage.md` | Removed the prior verifier's coverage output from the analysis root before the next whole-repository verification. | none | `verification-report.md` | Yes |
| N-03 | `progress.md` | Replaced the obsolete discovery instruction with the current assembly-complete and whole-verification-next state. | "Run discover.py, then start each component in its own chat. No component started." | `next.py` final state and `verification-report.md` | Yes |
| N-04 | `hld/03-integrations.md`, `reference/risks-and-surprises.md` | Documented the manager's rendered plain-HTTP monitor link as a browser link rather than a manager network call; corrected the frontend function anchor. | "`#human_size`" | `manager.py:21-25`, `static/js/app.js:49-66`, `lld/web-frontend/static__js__app.js.md:89-91` | Yes |
| N-05 | `README.md`, `hld/01-system-context.md`, `hld/02-architecture.md` | Labeled Git remote edges with Git protocol and unspecified scheme/port, without claiming a transport scheme. | "git fetch and pull" | `repository.py:4-15` | Yes |

## Statements added

The consolidated endpoint index and manager-rendered monitor link.

## Statements corrected

Authentication-mode qualification, bookkeeping definitions and totals, stale progress, the function anchor, and Git protocol labels.

## Statements withdrawn

None.

## Questions closed or narrowed

None.

## Items not applied, with the reason

The verification report's standard citation sample, depth audit and other audit sections remain incomplete; this revision does not claim verification.
