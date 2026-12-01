# HTTPS inventory: monitor-app, manager, web-frontend (local)

Phase 1 inventory. No source file was changed. Environment: **local** (example configs `config_app.json`, `config_node.json`, `oauth.config.example.json`).

Confirmed by: vishalc412, in a comment on this pull request on 2026-12-01

## Scope

Rows taken from `https-migration/http-discovery.md` (status Approved, fingerprint `eff21d8959ff8d92` matches `status.py --fingerprint`; `status.py --check` exit 0, VERIFIED): **HTTP-001, HTTP-002, HTTP-006**, all `local`.

Not changed in this task: HTTP-003, HTTP-004, HTTP-005, HTTP-007 (mutual TLS, separate task), HTTP-008 (not approved), HTTP-009 and HTTP-010 (no change).

Owner answers: (1) TLS terminates in the application itself (Flask-SocketIO / Werkzeug listener), no proxy; (2) build and test command `python3 -m py_compile app.py collector.py manager.py pyacl.py loggers.py repository.py supervisor-conf-gen.py`; (3) hostnames owned: those in `config_app.json` and `config_node.json` (example values: `localhost`, `0.0.0.0` listener); (4) known external callers of the current HTTP URLs: none.

## Inbound

| Row | Listener | Evidence | Plan |
| --- | --- | --- | --- |
| HTTP-001 | Flask-SocketIO listener, `server.host` `0.0.0.0`, `server.port` `8999`, plain HTTP; same code runs in app mode and node mode | `app.py:490`, `config_app.json:2-5` | Terminate TLS in the application (certificate and key from configuration) |
| HTTP-002 | Socket.IO (polling and WebSocket) on the same listener; client path only, no scheme, so it follows the page scheme (`wss` on an HTTPS page) | `static/js/app.coffee:259-262`, `static/js/app.js:472`, `app.py:41` | No client change expected; follows HTTP-001 |
| HTTP-006 | Manager page `GET /` rendering a link to the monitor | `manager.py:24` | Build the link with `https` once HTTP-001 serves TLS |

Not in scope, report only: the manager listener `app.run(host=manager.host, port=manager.port)` (`manager.py:57`, HTTP-007, mutual TLS task). Health-check paths: none in the repository.

## Hard-coded URLs

Scanner (`scripts/find-http-urls.sh .`): **109 raw** plain-http lines; **5 after** the allowlist written in this run (`https-migration/https-allowlist.txt`, 12 entries); **5 locations needing a decision** (table below). The other 104 lines are non-network (licence headers, XML/SVG namespaces, DTD, documentation links in vendored `static/` files).

| Location | Class | Row | Decision |
| --- | --- | --- | --- |
| `manager.py:24` | own host | HTTP-006 | In scope: change to `https` after confirmation |
| `app.py:439` | own host (node polling URL) | HTTP-003, HTTP-004 | Out of scope (mutual TLS). **Decision needed**: see Open decisions 1 |
| `app.py:331` | own host (manager restart call) | HTTP-005 | Out of scope (mutual TLS); not changed |
| `oauth.config.example.json:8` | third party (OAuth provider, `localhost:8077`) | HTTP-008 | Not approved; not changed |
| `oauth.config.example.json:21` | own host (callback `client.url`, monitor `localhost:8999`) | HTTP-008 | Not approved. **Decision needed**: see Open decisions 2 |

Third-party endpoints: no plain-HTTP third party in code. `static/css/semantic.min.css:11` already uses `https://fonts.googleapis.com` (HTTP-010, no change).

## Outbound clients

| Call site | Library | Verification | Row |
| --- | --- | --- | --- |
| `app.py:42`, used at `app.py:442` | `requests.session()`, `session.get(url, timeout=timeout)` | on (default; no `verify=False` anywhere, scanner "Disabled verification": 0) | HTTP-003, HTTP-004 (mutual TLS task) |
| `app.py:331` | `requests.get` | on (default) | HTTP-005 (mutual TLS task) |
| `static/js/app.coffee:210-244`, `static/js/app.js:392-436` | AngularJS `$http.get` with relative URLs (`api/...`) | browser, follows page scheme | HTTP-001 |

Scanner flagged two redirect-following lines (`app.py:42`, `app.py:331`); both belong to mutual TLS rows and are not changed here.

## Cookies

No cookie is set directly by this repository. Flask session settings are optional `SESSION_COOKIE_NAME` and `SESSION_COOKIE_PATH` (`app.py:34-39`); `SESSION_COOKIE_SECURE`, `SESSION_COOKIE_HTTPONLY` and `SESSION_COOKIE_SAMESITE` are not set (Flask defaults: Secure off, HttpOnly on, SameSite unset). The session cookie used with OAuth is created by the `auth_connect` submodule, which is not checked out (`.gitmodules:1-3`), so its flags are unverified.

## Scheme-dependent logic

- `manager.py:24` hard-codes `http://` for the monitor link (HTTP-006).
- `app.py:439` and `app.py:331` hard-code `http://` for node and manager calls (mutual TLS rows).
- No use of `request.scheme`, `url_for(_external=True)`, forwarded-scheme headers or an HTTP-to-HTTPS redirect in the application. `server.behind_proxy` only reads `X-Real-IP` for the client address (`app.py:195-197`).
- No public base URL setting exists.

## Runtime

Python 3.12.3, OpenSSL 3.0.13 (TLS 1.2 and TLS 1.3 available). Dependencies are unpinned (`requirements.txt`: flask, flask-socketio, eventlet, gunicorn, requests, cryptography and others).

## Built-in support

The application has no HTTPS setting today: `socket_io.run(app, host=..., port=...)` passes no certificate or key (`app.py:490`), and there is no secure-cookie, HSTS, redirect or base-URL setting. The migration therefore needs new configuration keys (certificate and key paths) and a human-supplied certificate. Whether the installed Flask-SocketIO and the eventlet or Werkzeug server accept the TLS arguments is not run or confirmed in this phase (no application code beyond the build command was run).

## Other plaintext protocols

None found in the repository. `git fetch` and `git pull` run as a subprocess (`repository.py:4-15`, HTTP-009, no change); the submodule URL is SSH (`.gitmodules:3`).

## Tests

No test suite exists, and nothing checks redirects, cookies or headers. Baseline: the build command compiles all seven files, exit 0, saved in `https-migration/tests-before.txt` (0 tests). A behaviour baseline cannot be recorded before the edit (no test environment, and running the application is not allowed in this task); recommend adding tests with the change. The "Configuration alone" check is `not run` (no test environment).

## Impact assessment

`assessing-change-impact` is not installed, so it was not run. The codebase analysis passed `status.py --check` (exit 0, VERIFIED, fingerprint `eff21d8959ff8d92`); its pages are leads for the files listed above.

## Open decisions for the owner

1. **Shared listener (node mode).** `app.py:490` is also the listener of every node. Enabling TLS in the application, which is HTTP-001's approved change, makes a node serve HTTPS when configured, while the monitor still polls nodes with `http://` (`app.py:439`, HTTP-003/004, owned by the mutual-TLS task). Proposed: add TLS as optional configuration, off by default, so nodes and the manager link keep working until the mutual-TLS task lands; the local example configs would not enable it. Confirm, or say to enable it in the example configs.
2. **OAuth callback (HTTP-008, not approved).** `oauth.config.example.json:21` (`client.url`) must become `https://` when the monitor serves HTTPS, and the provider must register the new callback. Proposed: leave it unchanged and list it as a human action.
3. **Certificate and key.** The application needs a certificate and private key (paths in configuration, never committed). Who issues them is a human action; the key is never printed.
4. **Manager link host (HTTP-006).** The link uses `localhost` for `0.0.0.0` (`manager.py:21-24`), which does not match a certificate name. Proposed: add a configured public base URL (or `server.public_url`) used for this link, falling back to the current host and port with `https` when TLS is on.
5. **Redirect and HSTS.** With no proxy, an HTTP to HTTPS redirect would need a second plain listener in the application, which the skill advises against. Proposed: list redirect (308) and HSTS (`max-age` 300) as human actions at the termination point, or confirm a small redirect listener is wanted.
6. **Wildcard CORS** (`app.py:41`) is a separate finding; reported, not changed.

## Phase 2 line map

The citations above are the pre-change lines. After the Phase 2 edit and the review fixes (`efaceb0`): `manager.py:22-32` (monitor link), `app.py:43-56` (TLS and cookie settings), `app.py:505-530` (listener), `app.py:456` (HTTP-003/004, unchanged), `app.py:348` (HTTP-005, unchanged).
