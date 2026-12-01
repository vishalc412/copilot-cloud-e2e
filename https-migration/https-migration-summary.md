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
| HTTP-001, HTTP-002, HTTP-006 | Redirect, Form POST, Scheme header, No redirect loop, HSTS, Cookies (app mode), Configuration alone | Not run in this session: Flask is not installed; application not run; no network probe; no certificate yet. Serves TLS, Socket.IO polling over TLS and Old protocols off passed on the developer machine (owner-run, node mode, head `7a39f8c`) | Owner, on a deployed endpoint |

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
| HTTP-001 | Optional `server.tls_cert`, `server.tls_key`: the listener serves TLS 1.2 or later when both are set, plain HTTP when unset (`app.py:505-530`); an explicit TLS 1.2 minimum is set on the `SSLContext` in every branch (eventlet: its green `SSLContext` with a hand-built listener; other modes: `ssl_context`). Only one of the two set stops start-up, and so does `tls_cert` together with a `public_url` that uses the plain HTTP scheme (`app.py:43-52`). In the eventlet branch the listener address family is resolved with `socket.getaddrinfo`, as `SocketIO.run` does, so an IPv6 `server.host` such as `::` works (`app.py:518-522`). The `tls_cert` and `tls_key` settings apply only when started with `python app.py`; under gunicorn or another WSGI server the server's own `--certfile` and `--keyfile` are used (README section "HTTPS for the monitor listener"). Unset in `config_app.json` and `config_node.json`. | Build command | pass |
| HTTP-001 | Session cookie `Secure`, `HttpOnly`, `SameSite=Lax` when TLS is on or `public_url` starts with `https://`, compared case-insensitively (`app.py:53-56`) | Cookies check | not run |
| HTTP-002 | No client change: the Socket.IO client has no scheme and follows the page (`static/js/app.coffee:259-262`) | Socket.IO polling over TLS, run by the owner on the developer machine (node mode, head `7a39f8c`) | pass |
| HTTP-006 | Manager link built from `server.public_url`; without it, the old host and port, with `https` when `tls_cert` and `tls_key` are set; `localhost` substitution only without `public_url`. `public_url` is used only when it starts with `https://` (case-insensitive) and is HTML-escaped with `markupsafe.escape` (`manager.py:22-32`) | Build command | pass |

Unchanged on purpose: `app.py:456` (HTTP-003/004), `app.py:348` (HTTP-005), `oauth.config.example.json:8` and `:21` (HTTP-008). The two redirect-following lines the strict scan reports (`app.py:59`, `app.py:348`) belong to those mutual-TLS rows.

Checks (Phase 3, `scripts/find-http-urls.sh` output in `https-migration/scan-strict.txt`):
- Tests (build command, `https-migration/tests-after.txt`): pass. 0 tests before and after; the repository has no test suite and no test was added.
- Outbound verification, strict scan: fail. Exit 1 only for the 2 redirect-following lines of the mutual-TLS rows above; 0 disabled-verification lines.
- No leftovers: 4 plain-http lines remain, all accounted for: `app.py:348`, `app.py:456`, `oauth.config.example.json:8`, `oauth.config.example.json:21`.
- In this session: Redirect, Form POST, Scheme header, No redirect loop, HSTS, Cookies (app mode), Configuration alone: not run (Flask not installed here, the application was not run and no connection was made). The checks the owner ran are below.

Evidence from the developer machine for head `7a39f8c` (run by the owner on the developer machine, not by this session; node mode, eventlet 0.41.3, listener `127.0.0.1:18999`, throwaway local CA):
- Serves TLS: pass (`curl --cacert ca.crt https://localhost:18999/api/info` returned 200, `ssl_verify_result` 0).
- HTTP-002 Socket.IO polling over TLS: pass (`curl --cacert ca.crt 'https://localhost:18999/socket.io/?EIO=4&transport=polling'` returned 200).
- Plain HTTP on the TLS port: pass (no HTTP answer).
- Old protocols off: pass (`openssl s_client -tls1` and `-tls1_1` with `-cipher DEFAULT:@SECLEVEL=0`: server alert 'protocol version'; `-tls1_2`: 'Verify return code: 0').
- Cookies: not run (app mode not run; node mode sets no session cookie). Configuration alone: not run.
- Redirect, HSTS: human actions, as decided.
- Owner re-run on the developer machine against `efaceb0` (the review fixes): IPv4 Serves TLS pass (200, verified); Socket.IO polling over TLS pass (200); plain HTTP on the TLS port pass (no answer); TLS 1.1 refused pass (protocol version alert); IPv6 listener with `server.host: '::'` pass (TLS served over `[::1]`); start-up refuses `tls_cert` with an `http://` `public_url` pass.
- The changes in `efaceb0` were made by a Claude stand-in (Sonnet) for the Copilot cloud agent, whose monthly AI credits ran out.

Human actions:
1. Issue the certificate and key (for local, the test CA created by `local-tls-up.sh` of the mutual-TLS skill, on the developer machine); set `server.tls_cert`, `server.tls_key`, `server.public_url` in `config.json`; never commit keys.
2. Redirect HTTP to HTTPS with `308` at the termination point (no proxy and no second plain listener, as decided).
3. Add `Strict-Transport-Security` with a short `max-age` (300) at the termination point; no `includeSubDomains` or `preload`.
4. Re-register the OAuth callback (`oauth.config.example.json:21`) when the monitor serves HTTPS.
5. Run the live Phase 3 checks on a deployed endpoint (Flask-SocketIO TLS arguments for the installed async mode are unconfirmed).
6. Do not set `tls_cert` on a node before the mutual-TLS task: the monitor still polls nodes over plain HTTP.
