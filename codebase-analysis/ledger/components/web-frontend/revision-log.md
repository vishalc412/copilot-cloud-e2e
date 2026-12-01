# Revision log

Status: CORRECTED AFTER VERIFICATION (report of 2026-12-01; latest findings applied, not re-verified).

Applied from verification-report.md, fingerprint 9e4a7becd159562e

| Item | Location | What was done | Old wording | Code re-opened | Agrees with report? |
| --- | --- | --- | --- | --- | --- |
| V-001 | `lld/web-frontend/README.md` R-01 | Distinguished the missing-value class from separately constructed percentage text. | "Missing percentages display `N/A`; values under 80 have no severity class, 80 to under 90 are `warning`, and 90 or above are `danger`." | `static/js/app.js:68-79`, `static/js/app.js:192-195`, `static/ui/home.html:64-65` | Yes |
| V-002 | `lld/web-frontend/host.md` | Added a host screen page covering navigation, telemetry, conditionals and update action. | none | `static/ui/host.html:1-649`, `static/js/app.js:734-798` | Yes |
| V-003 | `lld/web-frontend/app.less.md`, `app.css.md`, `404.md` | Added pages describing each file and linked them in the component index. | none | `static/css/app.less:1-286`, `static/css/app.css:1-255`, `static/ui/404.html:1-11` | Yes |
| V-004 | `lld/web-frontend/static__js__app.js.md` | Added socket callback state changes and the unknown-host failure case. | "Copy the configuration, derive the site title, open Socket.IO at the current pathname plus `socket.io` with ten reconnection attempts, and register connection, error, timeout and ping callbacks" | `static/js/app.js:469-504`, `static/js/app.js:564-630`, `static/js/app.js:347-350` | Yes |
| V-005 | `lld/web-frontend/static__js__app.coffee.md` | Added corresponding callback effects and unknown-host failure. | "Copy the configuration, derive the site title, open Socket.IO at the current pathname plus `socket.io` with ten reconnection attempts, and register connection, error, timeout and ping callbacks" | `static/js/app.coffee:254-279`, `static/js/app.coffee:313-333`, `static/js/app.coffee:192-194` | Yes |
| V-006 | `lld/web-frontend/static__js__app.js.md` | Named swap outputs and added exact GPU power and performance formulas. | "For each optional GPU format memory, optional power and performance and each process; format memory for optional NPU devices, then return the modified status" | `static/js/app.js:242-245`, `static/js/app.js:270-296` | Yes; power display rounds at one decimal rather than merely dividing by 1000. |
| V-007 | `lld/web-frontend/static__js__app.coffee.md` | Added matching swap fields and exact GPU formulas. | "Format optional GPU memory, power, performance and processes, and optional NPU memory; return the status" | `static/js/app.coffee:128-130`, `static/js/app.coffee:141-157` | Yes; documented the actual rounding. |
| V-008 | `lld/web-frontend/README.md` outbound table | Marked the absence of explicit timeout and retries as an inference for the three GET call sites. | "No explicit timeout or retry in these calls; failure clears flag and can redirect or alert" | `static/js/app.js:390-451` | Yes |
| V-009 | `lld/web-frontend/static__js__app.js.md`, `static__js__app.coffee.md` | Removed isolated nodes from both graphs, including the matching CoffeeScript diagram finding. | none | `static/js/app.js:390-451`, `static/js/app.js:706-800`, `static/js/app.coffee:208-252`, `static/js/app.coffee:387-429` | Yes |
| V-010 | `lld/web-frontend/README.md` whole-system handoff | Recorded the 1760 versus 2815 inventory line discrepancy for assembly; shared `components.md` is outside component scope. | none | `static/index.html:1-27`, `static/css/app.less:1-286`, `static/css/app.css:1-255`, `static/js/app.js:1-804`, `static/js/app.coffee:1-429`, `static/js/activity-detector.js:1-154`, `static/ui/host.html:1-649`, `static/ui/home.html:1-159`, `static/ui/footer.html:1-41`, `static/ui/404.html:1-11` | Yes; deferred the shared-file correction. |
| V-011 | `lld/web-frontend/README.md` | Added source-evidenced configuration and server-update sequences with failure branches. | none | `app.py:90-105`, `app.py:144-174`, `static/js/app.js:390-429`, `static/js/app.js:469-504`, `static/js/app.js:688-702`, `static/ui/footer.html:15` | Yes |
| N-01 | Coverage findings | no change: the report's name-based gate limitation is recorded in lessons; new pages address the actual missing content. | none | `static/ui/host.html:1-649`, `static/css/app.less:1-286`, `static/css/app.css:1-255`, `static/ui/404.html:1-11` | Yes |
| N-02 | Shared coverage ledger | Recorded its stale static rows as an assembly follow-up; it is outside component scope. | none | `static/index.html:1-27`, `static/ui/host.html:1-649` | Yes |
| N-03 | Mark-sweep candidates | no change: the listed branch outcomes and interval are supported in the cited code. | none | `static/js/activity-detector.js:78-81`, `static/js/activity-detector.js:101-107`, `static/js/activity-detector.js:117-122`, `static/js/app.js:660-666`, `static/js/app.coffee:355-357` | Yes |

## Statements added

Host and fallback screen pages, stylesheet pages, callback behavior, formula details and two flow diagrams were added.

## Statements corrected

R-01 and timeout/retry wording were narrowed or marked; the two call graphs no longer have isolated nodes.

## Statements withdrawn

None beyond the replaced wording above.

## Questions closed or narrowed

None.

## Items not applied, with the reason

V-010 and the stale shared ledger remain for assembly because component mode may not modify shared planning files. No component page is independently re-verified after this revision.

Applied from verification-report-2026-12-01.md, fingerprint c2ff764f750e63dd

| Item | Location | What was done | Old wording | Code re-opened | Agrees with the report? |
| --- | --- | --- | --- | --- | --- |
| V-010 | `components.md`, `components.json` | Refreshed inventory and discover output, then corrected the catalog's web-frontend line total to the 2,815 lines in its ten first-party static files; kept JSON and Markdown catalog totals consistent. | "The row says 1760 lines" | `static/index.html:1-27`, `static/css/app.less:1-286`, `static/css/app.css:1-255`, `static/js/app.js:1-804`, `static/js/app.coffee:1-429`, `static/js/activity-detector.js:1-154`, `static/ui/host.html:1-649`, `static/ui/home.html:1-159`, `static/ui/footer.html:1-41`, `static/ui/404.html:1-11` | Yes |
| N-01 | `lld/web-frontend/static__js__app.js.md`, `static__js__app.coffee.md` | Fixed the duplicate step numbering in both `init` cards. | "2. Hide the reconnect dimmer on reconnection" | `static/js/app.js:469-686`, `static/js/app.coffee:254-370` | Yes |
| N-02 | `ledger/coverage-ledger.md`, `lld/web-frontend/README.md` | Updated the static inventory rows with their documented pages and removed the resolved assembly handoff. | "Assembly follow-up N-02: the shared coverage ledger still labels the `static/` entries unread" | `static/index.html:1-27`, `static/ui/host.html:1-649` | Yes |

## Items not applied, with the reason

None. The revised pages have not been independently re-verified.
