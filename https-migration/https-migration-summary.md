# HTTPS Migration Summary Report: monitor-app, local, 2026-12-01

Phase: 2
Overall result: not proven

Selected rows: HTTP-001, HTTP-002, HTTP-006 (local). Not touched: HTTP-003, HTTP-004, HTTP-005, HTTP-007 (mutual TLS task), HTTP-008, HTTP-009, HTTP-010. The owner confirmed the inventory (`Confirmed by` line in `https-migration/https-inventory.md`). Phase 2 is done for these rows; Phase 3 live checks are not run.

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
| HTTP-001, HTTP-002, HTTP-006 | Redirect, Form POST, Serves TLS, Scheme header, No redirect loop, Old protocols off, HSTS, Cookies, Configuration alone | Flask is not installed; application not run; no network probe; no certificate yet | Owner, on a deployed endpoint |

## Rollback
Remove `server.tls_cert` and `server.tls_key` (and `public_url`) from `config.json`: the listener serves plain HTTP again and the manager link returns to the old form. Code rollback: revert `app.py`, `manager.py` and the README section. The redirect and HSTS are not added here.

## Statistics
- Total endpoints identified: 3
- Successfully migrated: 0 (0%)
- Changed, live check pending: 0
- Remaining on HTTP: 0 (0%)
- Blocked by infrastructure: 0
- Not proven: 3

## Phase 2 results
Files changed (`https-migration/changed-files.txt`): `app.py`, `manager.py`, `README.md`.

| Row | Change | Check | Result |
| --- | --- | --- | --- |
| HTTP-001 | Optional `server.tls_cert`, `server.tls_key`: the listener serves TLS 1.2 or later when both are set, plain HTTP when unset (`app.py:501-521`); an explicit TLS 1.2 minimum is set on the `SSLContext` in every branch (eventlet: its green `SSLContext` with a hand-built listener; other modes: `ssl_context`). Only one of the two set stops start-up. Unset in `config_app.json` and `config_node.json`. | Build command | pass |
| HTTP-001 | Session cookie `Secure`, `HttpOnly`, `SameSite=Lax` when TLS is on or `public_url` is `https` (`app.py:48-52`) | Cookies check | not run |
| HTTP-002 | No client change: the Socket.IO client has no scheme and follows the page (`static/js/app.coffee:259-262`) | Serves TLS check | not run |
| HTTP-006 | Manager link built from `server.public_url`; without it, the old host and port, with `https` when `tls_cert` and `tls_key` are set; `localhost` substitution only without `public_url` (`manager.py:21-29`) | Build command | pass |

Unchanged on purpose: `app.py:451` (HTTP-003/004), `app.py:343` (HTTP-005), `oauth.config.example.json:8` and `:21` (HTTP-008). The two redirect-following lines the strict scan reports (`app.py:42`, `app.py:343`) belong to those mutual-TLS rows.

Checks (Phase 3, `scripts/find-http-urls.sh` output in `https-migration/scan-strict.txt`):
- Tests (build command, `https-migration/tests-after.txt`): pass. 0 tests before and after; the repository has no test suite and no test was added.
- Outbound verification, strict scan: fail. Exit 1 only for the 2 redirect-following lines of the mutual-TLS rows above; 0 disabled-verification lines.
- No leftovers: 4 plain-http lines remain, all accounted for: `app.py:343`, `app.py:451`, `oauth.config.example.json:8`, `oauth.config.example.json:21`.
- In this session: Redirect, Form POST, Serves TLS, Scheme header, No redirect loop, Old protocols off, HSTS, Cookies, Configuration alone: not run (Flask not installed here, the application was not run and no connection was made). See the developer-machine evidence below.

Deployment order: the TLS listener and the redirect must be live before the `Secure` cookie ships; with `tls_cert` set the cookie is Secure at once, and it is not sent over plain HTTP.

Evidence from the developer machine (run by the owner on 2026-12-01, not from this session; node mode, eventlet 0.41.3, Flask-SocketIO from `requirements.txt`, throwaway local CA with a `localhost`/`127.0.0.1` server certificate, listener `127.0.0.1:18999`). This ran the earlier listener code that relied on the library default minimum; the explicit TLS 1.2 minimum added after it is built and compiled here, and not yet run:
- Serves TLS: pass (`curl --cacert ca.crt https://localhost:18999/api/info` returned 200, `ssl_verify_result` 0).
- Plain HTTP on the TLS port: pass (no HTTP answer).
- Old protocols off: pass (`openssl s_client -tls1` and `-tls1_1` with `-cipher DEFAULT:@SECLEVEL=0`: server alert 'protocol version'); TLS 1.2 and 1.3 negotiate with 'Verify return code: 0'.
- Client-side certificate verification: pass (curl without the CA exited 60).
- Cookies: not applicable in node mode (no session cookie set); app mode not run (`auth_connect` not checked out).
- Redirect, HSTS: human actions, as decided. Configuration alone: not run. Re-run Serves TLS and Old protocols off on the developer machine against the explicit-minimum listener.

Human actions:
1. Issue the certificate and key (for local, the test CA created by `local-tls-up.sh` of the mutual-TLS skill, on the developer machine); set `server.tls_cert`, `server.tls_key`, `server.public_url` in `config.json`; never commit keys.
2. Redirect HTTP to HTTPS with `308` at the termination point (no proxy and no second plain listener, as decided).
3. Add `Strict-Transport-Security` with a short `max-age` (300) at the termination point; no `includeSubDomains` or `preload`.
4. Re-register the OAuth callback (`oauth.config.example.json:21`) when the monitor serves HTTPS.
5. Run the live Phase 3 checks on a deployed endpoint (Flask-SocketIO TLS arguments for the installed async mode are unconfirmed).
6. Do not set `tls_cert` on a node before the mutual-TLS task: the monitor still polls nodes over plain HTTP.
