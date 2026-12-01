# Revision log

Applied from verification-report.md, fingerprint 5beb1a84a00d6d58, of 2026-12-01, verdict PASS AFTER CORRECTIONS.

| Item | Location | What was done | Old wording | Code re-opened | Agrees with the report? |
| --- | --- | --- | --- | --- | --- |
| V-001 | `ledger/not-documented.md` | Identified the test-repository and upstream readmes separately. | "Upstream project readme; product documentation is not source behavior" | `README.md:1-9`, `README.upstream.md:3-7` | Yes |
| V-002 | `lld/node-collector/collector.md`, `run-notes.md` | Removed the inference mark from the positive-total branch and corrected the earlier gate note. | "inferred from the positive-total branch" | `collector.py:140-141`, `collector.py:193-196` | Yes |
| V-003 | `lld/node-collector/collector.md` | Added device fields, the brand fallback branch, output, side effects and propagating errors to the static-info card. | none | `collector.py:135-217` | Yes |
| V-004 | `lld/node-collector/collector.md` | Expanded process and returned fields and added output, side effects and errors to the psutil full-status card. | none | `collector.py:318-421` | Yes |
| V-005 | `lld/node-collector/collector.md` | Added the unguarded PID lookup and KeyError, GPU memory formula, sorting fallback, output and errors to the NVML full-status card. | none | `collector.py:443-499` | Yes |
| V-006 | `lld/web-frontend/static__js__app.js.md` | Added complete branches, ordered pseudo-code, output and errors for `process_info_message`. The report's evidence range refers to a different function; used the requested corrected range. | none | `static/js/app.js:98-164` | Yes, except the report's evidence range |
| V-007 | `lld/web-frontend/static__js__app.js.md` | Added the complete initializer's branches, callbacks, loops, error paths, output and ordered pseudo-code. | none | `static/js/app.js:453-687`, `static/js/app.js:347-350` | Yes |

## Current round summary

The five Partial cards now include pseudo-code, branches and errors, and outputs. No questions were closed. The corrected and added statements await independent re-check; no report item was deliberately left unapplied.

Applied from verification-report.md, fingerprint cb42008a833be1d5, of 2026-12-01, verdict FAIL.

| Item | Location | What was done | Old wording | Code re-opened | Agrees with the report? |
| --- | --- | --- | --- | --- | --- |
| V-001 | `hld/01-system-context.md`, `hld/03-integrations.md`, `hld/05-key-flows.md`, `lld/api/README.md`, `lld/api/monitor-app/routes.md`, `lld/monitor-app/README.md` | Qualified all route and remote-polling statements: `requires_login` is effective in app mode; non-app mode substitutes a pass-through decorator. Confirmed the corresponding wording in `hld/06-cross-cutting.md` and `knowledge/AGENT-CONTEXT.md` already says this; the reference page only describes the un-decorated restart route. | "The remote telemetry and self-update routes are decorated with `requires_login`"; "Remote handlers use `requires_login`"; "Remote telemetry handlers are decorated with `requires_login`" | `app.py:59-75`, `app.py:90-181`, `app.py:433-442` | Yes |
| V-002 | `README.md`, `progress.md`, `ledger/coverage-ledger.md` | Distinguished the 36 inventoried source-file entries from the coverage gate's 28 source files with pages; reconciled citations to 2,294 in all three summaries. | "36 source files"; "2,239/2,239 citations"; "2137" | `ledger/coverage-report.md` | Yes |
| N-01 | `lld/api/README.md`, `README.md` | Added a single index for the monitor-app and manager endpoint cards, in route order, and linked it from the analysis front page. | none | `app.py:90-181`, `manager.py:15-42` | Yes |
| N-02 | `verification-coverage.md` | Removed the prior verifier's coverage output from the analysis root before the next whole-repository verification. | none | `verification-report.md` | Yes |
| N-03 | `progress.md` | Replaced the obsolete discovery instruction with the current assembly-complete and whole-verification-next state. | "Run discover.py, then start each component in its own chat. No component started." | `next.py` final state and `verification-report.md` | Yes |
| N-04 | `hld/03-integrations.md`, `reference/risks-and-surprises.md` | Documented the manager's rendered plain-HTTP monitor link as a browser link rather than a manager network call; corrected the frontend function anchor. | "`#human_size`" | `manager.py:21-25`, `static/js/app.js:49-66`, `lld/web-frontend/static__js__app.js.md:89-91` | Yes |
| N-05 | `README.md`, `hld/01-system-context.md`, `hld/02-architecture.md` | Labeled Git remote edges with Git protocol and unspecified scheme/port, without claiming a transport scheme. | "git fetch and pull" | `repository.py:4-15` | Yes |
| N-06 | `verification-report.md` | Removed the prior author-session verification artifact as requested; its auth-mode and bookkeeping findings are retained above as V-001 and V-002 for correction. Independent whole-repository verification is deferred to a separate post-merge session. | none | `app.py:59-75`, `ledger/coverage-report.md` | Yes |
| N-07 | `README.md`, `progress.md`, `ledger/coverage-ledger.md`, `lld/monitor-app/app.md` | Documented 10 HTTP routes with 10 endpoint cards, explaining that the gate's 13 matches include 3 UI-route false positives in excluded minified vendor files; qualified all seven login-decorated route labels as enforced only in app mode. | "13 of 13 endpoint cards"; "13/13 route cards"; "Login-decorated HTTP route" | `app.py:59-75`, `app.py:90-181`, `manager.py:15-42`, `static/js/semantic.min.js:11`, `static/js/socket.io.min.js:6` | Yes |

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
