# HTTP discovery

**Status: Approved** for the row and environment pairs below only. HTTP-008 is not approved and stays open.

## Approval

- Approved by: @vishalc412 (repository owner), in a pull request comment (comment id 7308722771), 2026-12-01.
- Environment: **local** (the example configs `config_app.json`, `config_node.json` and `oauth.config.example.json` are the configuration in scope).
- Approved for `migrating-http-to-https` (server TLS, no client certificates): `HTTP-001 / local`, `HTTP-002 / local`, `HTTP-006 / local`.
- Approved for `migrating-service-calls-to-tls` (mutual TLS, client and server certificates), side both: `HTTP-003 / local`, `HTTP-004 / local` (monitor-app to node), `HTTP-005 / local`, `HTTP-007 / local` (monitor-app to manager, and the manager's listener).
- Not approved, stays open: `HTTP-008 / local` (`auth_connect` is not checked out; the OAuth provider owns it).
- No change: `HTTP-009 / local`, `HTTP-010 / local`.
- Approval applies only to these pairs. Reconfirm a changed row, scope or effective route.

### Owner answers to the open items (this run)

1. Example configs only.
2. No proxy; TLS terminates in the application.
3. Open.
4. Treat the manager as reachable off-host, so it is in scope for mutual TLS.
5. A local test CA created by the TLS skill's local script.
6. Leave as an observation.
7. Observations only.

- Analysis folder: `codebase-analysis/`
- Analysis status: `VERIFIED` (`status.py --check`, exit 0); fingerprint `eff21d8959ff8d92`
- Scope: whole repository (`monitor-app`, `node-collector`, `manager`, `web-frontend`)
- Generated: 2026-12-01
- Reviewed environments: **local** (example configs) only. The repository ships `config_app.json` (app mode) and `config_node.json` (node mode) as examples. The real `config.json` is read at runtime (`app.py:22-24`, `manager.py:9-10`) and is not in the repository, so effective deployed values are unknown.
- Evidence limits: source and example configuration only. No Dockerfile, proxy, ingress, systemd or supervisor files are checked in (`supervisor-conf-gen.py` only generates supervisor programs, and has no ports). The `auth_connect` submodule (`.gitmodules:1-3`) is not checked out, so OAuth traffic is unverified. No application code was run and no network probes were made. Scanner output was used for locations only.

## Component coverage

| Component | Environment | Files or evidence checked | HTTP row IDs or reason none found | Gaps |
| --- | --- | --- | --- | --- |
| `monitor-app` | local | `app.py`, `config_app.json`, `config_node.json`, `oauth.config.example.json`, `repository.py`, `loggers.py` | HTTP-001 to HTTP-006, HTTP-008. `repository.py` and `loggers.py` open no HTTP path; git is a subprocess (HTTP-009). | Real `config.json`, `behind_proxy` deployment, `auth_connect` |
| `node-collector` | local | `collector.py`, `pyacl.py`, `pynvml.py`, `config_node.json` | HTTP-003, HTTP-004 (a node runs the same `app.py` listener; collector has no HTTP client or listener, no `http`/`requests`/`socket` use found in `collector.py`) | Node `config.json` values |
| `manager` | local | `manager.py`, `supervisor-conf-gen.py` | HTTP-005, HTTP-006, HTTP-007. `supervisor-conf-gen.py` opens no HTTP path. | Supervisor deployment |
| `web-frontend` | local | `static/index.html`, `static/js/app.coffee`, `static/js/app.js`, `static/ui/*.html`, `static/css/semantic.min.css` | HTTP-001, HTTP-002, HTTP-010. Bundled `static/js/*.min.js` are vendored libraries (not read in full). | none |

## HTTP paths

| ID | Environment | Caller and purpose | Configuration and precedence | Listener or upstream | Proxy hops and TLS termination | Impacted components | Evidence | Disposition |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| HTTP-001 | local | Browser loads `/`, static files and calls `GET api/config`, `api/check_update`, `api/self_update`, `api/self_restart` (relative URLs, so the scheme follows the page) | `server.host` `0.0.0.0`, `server.port` `8999` (`config_app.json:2-5`, `config_node.json`). Cookie keys `server.cookie_name`/`cookie_path` optional (`app.py:34-39`). | Flask-SocketIO dev server `socket_io.run(app, host, port)` (`app.py:490`), plain HTTP. Owner: monitor-app. | None in repo. `server.behind_proxy` (`app.py:195`) reads `X-Real-IP`, so a proxy may exist in deployment; its TLS termination is **unknown**. | monitor-app, web-frontend | `app.py:41`, `app.py:90-105`, `app.py:144-181`, `app.py:490`, `static/js/app.coffee:210-244`, `static/js/app.js:392-436`, `static/js/app.js:517`, `static/js/app.js:691` | **HTTPS** (approved, local): TLS terminates in the application (owner answer 2). Protect browser access and the `self_restart` route. |
| HTTP-002 | local | Browser Socket.IO (long-polling and WebSocket) to the same listener, path `<pathname>socket.io` | Path from `window.location.pathname`; no scheme in client. Server uses `cors_allowed_origins='*'` (`app.py:41`). | Same listener as HTTP-001 (`app.py:490`) | Unknown. A proxy must pass WebSocket upgrades if used. | monitor-app, web-frontend | `static/js/app.coffee:259-262`, `static/js/app.js:472`, `app.py:41`, `app.py:184-308` | **HTTPS** (approved, local): follows HTTP-001 (`wss`). The wildcard CORS origin is a separate finding; no change proposed. |
| HTTP-003 | local (app mode) | monitor-app polls each node: `GET /api/status`, `/api/full_status`, `/api/info` with `?encrypted=1` | URL is hard-coded `http://%s:%d%s` (`app.py:439`). Host from `host_groups[].hosts[].api_address` else `address`; port from `api_port`, else `port`, else `server.port` (`app.py:434-435`). Example nodes: `localhost`, `gpu1.internal.com`, `gpu2.internal.com`, `db1.internal.com`, `db2.internal.com`, `mail.internal.com`, `static.internal.com`, `proc.internal.com` (`config_app.json`), all on port 8999. | Node listener: the same `app.py:490` in node mode (`config_node.json`). Payload is Fernet-encrypted by `security.secret` (`app.py:78-87`), so transport is not otherwise protected. Unencrypted access is limited to `127.0.0.1` (`app.py:115-117`). | None in repo; node-side proxies **unknown**. | monitor-app, node-collector | `app.py:365-398`, `app.py:433-442`, `config_app.json`, `config_node.json` | **mTLS** (approved, local, both sides): replace the hard-coded scheme with a per-host/global scheme setting and add client certificates; `requests` verifies certificates by default, so internal CA trust must be provided. Must protect polling availability: failures show as host errors. |
| HTTP-004 | local (app mode) | monitor-app asks a node to update: `GET /api/self_update` (no `?encrypted`) | Same URL construction (`app.py:275`, `app.py:439`); timeout `(0.2, 30)`. | Node `GET /api/self_update` (`app.py:157-174`) | Unknown | monitor-app, node-collector | `app.py:261-275`, `app.py:439`, `app.py:157-174` | **mTLS** (approved, local, both sides): same change as HTTP-003. The response is plain JSON, so it benefits most. |
| HTTP-005 | local | monitor-app asks the manager to restart: `GET http://<manager.host>:<manager.port>/restart`, from `_restart` (self update/restart) | `manager.host` `localhost`, `manager.port` `6999`, `manager.mode` `self` (`config_app.json`, `config_node.json`). Scheme hard-coded (`app.py:331`). | Flask dev server `app.run(host=manager.host, port=manager.port)` (`manager.py:57`). `/restart` has no auth check (`manager.py:29-42`). Owner: manager. | None. Loopback by default. | monitor-app, manager | `app.py:328-331`, `manager.py:15-42`, `manager.py:57` | **mTLS** (approved, local, both sides): owner treats the manager as reachable off-host (answer 4), so the retain-on-loopback option does not apply. Client certificate on the `requests.get` call (`app.py:331`) and server certificate on the manager listener (`manager.py:57`). |
| HTTP-006 | local | Manager's page links back to the monitor: HTML anchor to `http://<server.host>:<server.port>` (`0.0.0.0` becomes `localhost`) | `server.host`, `server.port` from the manager's `config.json` (`manager.py:21-24`) | Browser follows the link to the monitor listener (HTTP-001). This is a rendered link, not a manager network call. | Unknown | manager, monitor-app | `manager.py:21-26` | **HTTPS** (approved, local): build the link with `https` (or a configured base URL) once HTTP-001 is HTTPS. The `localhost` substitution only works for a browser on the same machine. |
| HTTP-007 | local | Browser (or operator) opens the manager `GET /` and `GET /restart` | `manager.host`/`manager.port` as in HTTP-005 | `manager.py:57` | None | manager | `manager.py:15-42`, `manager.py:57` | **mTLS** (approved, local, both sides): follows HTTP-005; the manager's listener requires client certificates. Browser access to the manager page then needs a client certificate. |
| HTTP-008 | local | OAuth in app mode: `auth_connect` redirects the browser to the OAuth provider and calls token/profile APIs; callback returns to the monitor | `oauth.config.example.json`: `server.url` `http://localhost:8077` (`:8`), `client.url` `http://localhost:8999` (`:21`), `callback_path` `/oauth-callback`. The loader is in the external package, so precedence is unknown. Used only when `monitor.mode` is `app` (`app.py:67-71`). | Provider listener on port 8077 is outside this repository. The callback is the monitor listener (HTTP-001). | Unknown | monitor-app (app mode) | `oauth.config.example.json:8`, `oauth.config.example.json:21`, `app.py:67-71`, `.gitmodules:1-3` | **unresolved** (not approved): needs the `auth_connect` source (submodule not checked out) and the real `oauth.config.json`; owner: OAuth provider and monitor-app. When HTTP-001 moves to HTTPS, `client.url` must change with it, and the provider must register the new callback. |
| HTTP-009 | local | monitor-app runs `git fetch` / `git pull` (check and self update) | Git remote config in the working tree; submodule URL is SSH (`.gitmodules:3`) | Git remote, not an HTTP call from this code | Unknown | monitor-app | `repository.py:4-15`, `.gitmodules:3` | **out of scope** (no change, owner confirmed): a subprocess; the scheme depends on the git remote, which is not in the repository. |
| HTTP-010 | local | Browser loads the web font stylesheet from `https://fonts.googleapis.com` via `@import` | Hard-coded in the vendored CSS | External Google Fonts | External | web-frontend | `static/css/semantic.min.css:11` | **retain** (no change, owner confirmed): already HTTPS; external owner. Other `http://` strings in `semantic.min.css` and `static/js/*` are licence comments or namespaces, not requests (out of scope). |

## Migration rows

See Approval above for which rows are approved; the last column is the decision.

| ID | Caller | Callee | Current scheme | Change | Evidence | Decision (local) |
| --- | --- | --- | --- | --- | --- | --- |
| HTTP-001 | Browser | monitor-app `:8999` | http | TLS on the listener (in the application) | `app.py:490` | Approved: `migrating-http-to-https` |
| HTTP-002 | Browser (Socket.IO) | monitor-app `:8999` | http/ws | Follows HTTP-001 (`wss`) | `static/js/app.coffee:259-262` | Approved: `migrating-http-to-https` |
| HTTP-003 | monitor-app | node `/api/status`, `/api/full_status`, `/api/info` | http | Configurable scheme, mTLS | `app.py:439` | Approved: `migrating-service-calls-to-tls`, both sides |
| HTTP-004 | monitor-app | node `/api/self_update` | http | Same as HTTP-003 | `app.py:275`, `app.py:439` | Approved: `migrating-service-calls-to-tls`, both sides |
| HTTP-005 | monitor-app | manager `:6999 /restart` | http | mTLS | `app.py:331` | Approved: `migrating-service-calls-to-tls`, both sides |
| HTTP-006 | Browser | monitor link from manager `GET /` | http | `https` link | `manager.py:24` | Approved: `migrating-http-to-https` |
| HTTP-007 | Browser | manager `GET /`, `/restart` | http | Follows HTTP-005 (manager listener) | `manager.py:57` | Approved: `migrating-service-calls-to-tls`, both sides |
| HTTP-008 | Browser/monitor-app | OAuth provider and callback | http | Update `server.url` and `client.url` after review of `auth_connect` | `oauth.config.example.json:8`, `:21` | Not approved, open |

## Open items

1. Real `config.json` values for each environment (listener hosts, ports, `host_groups`, `api_address`/`api_port`, `manager.host`, `behind_proxy`). Owner: deployer. **Open.** Owner answer: example configs only.
2. Proxy, ingress or load balancer in front of the monitor, and where TLS terminates. Owner: platform. **Open.** Owner answer for local: no proxy, TLS terminates in the application.
3. `auth_connect` submodule source and the real `oauth.config.json`; the provider's registered callback. Owner: OAuth provider owner. **Open.**
4. Whether `manager` is ever reachable off-host. Owner: monitor-app owner. **Open.** Owner answer: treat as reachable off-host.
5. Whether nodes in other environments can be reached over HTTPS (certificate source, internal CA trust). Owner: platform. **Open.** Owner answer for local: a local test CA from the TLS skill's local script.
6. The `supervisor-conf-gen.py` generated programs launch `smonitor.py`, which does not exist here, so supervisor-mode deployment is unconfirmed (`supervisor-conf-gen.py:20`). **Open.** Owner: leave as an observation.
7. **Open.** Observation, no change proposed: `/api/self_restart` has no `requires_login` (`app.py:177`); `manager.py:41` returns `500, jsonify(...)` as a tuple in the wrong order.
