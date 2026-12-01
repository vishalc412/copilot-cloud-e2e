# Revision log

Status: CORRECTED AFTER VERIFICATION (report of 2026-12-01; changed statements await independent re-check).

Applied from verification-report.md, fingerprint 1986f137314610bb

| Item | Location | What was done | Old wording | Code re-opened | Agrees with the report? |
| --- | --- | --- | --- | --- | --- |
| V-001 | `lld/monitor-app/README.md`, `lld/monitor-app/app.md` | Added the Socket.IO wildcard origin setting to the component security handoff and module initialization. | none | `app.py:41` | Yes. |
| V-002 | `lld/monitor-app/README.md` | Added the external OAuth integration to the structure, interface and outbound table, and documented the two example configuration files without secret values. The package's configuration loading remains unverified. | none | `app.py:21-28`, `app.py:67-71`, `app.py:90-91`, `app.py:102`, `app.py:184-189`, `config_app.json:2-19`, `oauth.config.example.json:2-25` | Yes; the example file does not establish that the module loads it. |
| V-003 | `lld/monitor-app/README.md` | Corrected the socket collector call citation to `app.py:216`. | none | `app.py:213-216` | Yes. |
| V-004 | `lld/monitor-app/README.md` | Corrected the listener citation to `app.py:490`. | none | `app.py:488-490` | Yes. |
| V-005 | `lld/monitor-app/README.md` | Corrected both security secret read citations to include the read and key construction. | none | `app.py:51-56` | Yes. |
| V-006 | `lld/monitor-app/README.md` | Corrected the connection-log citation; narrowed the sentence to the cited log examples. | "App logs connection counts, subscription counts, worker timing and updates" | `app.py:208-209`, `app.py:239-244`, `app.py:356-362` | Yes. |
| V-007 | `lld/monitor-app/README.md` | Added citations for the client map insertion and removal. | none | `app.py:207`, `app.py:228-229` | Yes. |
| N-01 | `lld/monitor-app/README.md` | Added the OAuth integration node and cited edge to the structure diagram, addressing the diagram finding. | none | `app.py:67-71`, `app.py:102`, `app.py:187` | Yes. |
| N-02 | Component handoff | No change: the report's model-independence limit requires a fresh verifier, not a source claim. Changed statements and the major omissions need re-checking. | none | `app.py:41`, `app.py:67-71` | Yes. |

## Statements added

Socket.IO wildcard origin configuration, OAuth integration and example configuration descriptions.

## Statements corrected

Five citation findings and the corresponding logging summary; the configuration secret read citation was corrected wherever it appeared in the component README.

## Statements withdrawn

None.

## Questions closed or narrowed

None.

## Items not applied, with the reason

The verifier's model-independence concern remains for the independent re-check (N-02).
