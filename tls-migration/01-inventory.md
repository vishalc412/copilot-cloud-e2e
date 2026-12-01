# TLS inventory (step 2)

Run: `tls-inventory.sh --repo . --out tls-migration/evidence/inventory.json` (read-only, no connection). Environment: **local**. Side: **both**. Scope: the approved mutual-TLS rows of `https-migration/http-discovery.md` (approved by @vishalc412, 2026-12-01): **HTTP-003, HTTP-004, HTTP-005, HTTP-007**, each `/ local`. Discovery analysis check: `status.py --check` exit 0 (VERIFIED, fingerprint `eff21d8959ff8d92`, same as the report). Rows HTTP-001, 002, 006 (`migrating-http-to-https`), HTTP-008 (not approved) and HTTP-009, 010 (no change) are not part of this run.

## Services and their stack

The script lists one service folder: `.` (python, `requirements.txt`). The repository is one Python code base started in three roles; confirmed in the code.

| Service | Folder | Stack class | Shown by (file:line) | Side | Pattern proposed | Why |
| --- | --- | --- | --- | --- | --- | --- |
| `monitor` (`app.py`, `monitor.mode: app`) | `.` | known: python.md | `requirements.txt:1-2` (flask, flask-socketio), `app.py:10-13` (requests, Flask, SocketIO) | consumer of node and manager | in-process | Python page exists; `requests` client built in `app.py`, no proxy in the repository, owner answer 2 of the discovery (TLS terminates in the application) |
| `node` (`app.py`, `monitor.mode: node`) | `.` | known: python.md | `app.py:41` (`SocketIO(app)`), `app.py:490` (`socket_io.run`), `config_node.json` | producer of `/api/*` | in-process | same stack; Flask-SocketIO server started by `socket_io.run`; see open item 3 on the server's ability to expose the client certificate |
| `manager` (`manager.py`) | `.` | known: python.md | `manager.py:6-7` (Flask), `manager.py:57` (`app.run`) | producer of `/restart` and `/` | in-process | plain Flask (Werkzeug) listener started by `app.run` |
| `web-frontend` | `static/` | frontend | `static/js/app.coffee`, `static/ui/*.html` | n/a | n/a | URLs go to `migrating-http-to-https`; no client certificate in browser code ([frontend.md](../.github/skills/migrating-service-calls-to-tls/references/frontend.md)) |

## Endpoints

| Endpoint | Role | Purpose | Criticality | Where set (file:line) | Runtime | Status | Impact | Priority | Decision | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| HTTP-003: node `GET /api/status`, `/api/full_status`, `/api/info` (`?encrypted=1`), caller monitor | we produce (node) / we consume (internal) (monitor) | the monitor's polling of every node's metrics | medium (the dashboard loses data; nothing else stops) | client `app.py:439` (hard-coded `http://%s:%d%s`), `app.py:433-442`; routes `app.py:100-141`; listener `app.py:490`; hosts and ports `config_app.json` (`host_groups[].hosts[].address/api_address/api_port`, default `server.port` 8999) | `app.py` node mode, Flask-SocketIO | to migrate | monitor shows `remote_connection` errors for a host until both sides agree on TLS | 1 | migrate now | Payload already Fernet-encrypted (`app.py:78-87`), which is not transport protection. Port 8999 on the node; live probes 127.0.0.1:8999. |
| HTTP-004: node `GET /api/self_update`, caller monitor | we produce (node) / we consume (internal) (monitor) | the monitor asks a node to update itself | medium | client `app.py:261-275` via `_get_remote_data` (`app.py:439`), route `app.py:157-174` | same as HTTP-003 | to migrate | update from the dashboard fails until both sides match | 1 | migrate now | Same URL builder as HTTP-003, no `?encrypted`. |
| HTTP-005: manager `GET /restart`, caller monitor | we produce (manager) / we consume (internal) (monitor) | the monitor asks the manager to restart the monitor process after an update or `self_restart` | high (restart/update flow stops) | client `app.py:328-331` (hard-coded `http://%s:%d/restart`, no timeout); route `manager.py:29-42`; `manager.host`/`manager.port` `localhost`/`6999`, `mode: self` (`config_app.json`) | `manager.py` Flask dev server | to migrate | restart cannot run; `/restart` has no authorisation today (`manager.py:29-42`) | 2 | migrate now | Owner answer 4: treat the manager as reachable off-host. |
| HTTP-007: manager listener `GET /` and `GET /restart`, callers monitor and the operator's browser | we produce (manager) | manager status page and restart | high | `manager.py:15-26`, `manager.py:57` | same as HTTP-005 | to migrate | listener refuses callers without an allowed certificate | 2 | migrate now | **Open item 2:** a browser cannot be given the local test CA or a client certificate under the skill's local rules. |

## Out of scope of this skill (listed, never migrated or judged)

| Protocol / item | Where | Owner | Note |
| --- | --- | --- | --- |
| WebSocket / Socket.IO (long-polling and WebSocket) | `app.py:13`, `app.py:41`, `app.py:184-308`, `static/js/app.coffee:259-262`; the script's own list: the only match is a text sweep in `codebase-analysis/knowledge/chunks.jsonl:384` | monitor-app (repository owner) | The browser to monitor Socket.IO is HTTP-002, `migrating-http-to-https`. In node mode the same Socket.IO endpoint sits on the listener that will require client certificates; it is not migrated or checked here. Ask the owner whether a node needs it at all. |
| Git (`git fetch`/`pull`) | `repository.py:4-15`, `.gitmodules:3` | repository owner | HTTP-009, no change. |
| OAuth provider traffic | `oauth.config.example.json:8`, `:21`; `auth_connect` not checked out | OAuth provider owner | HTTP-008, not approved, open. |
| Other plain `http://` strings | `static/css/semantic.min.css`, `static/js/*.min.js` | n/a | licence comments and XML namespaces, not requests; scanner hits (71 lines, 9 hosts) otherwise only repeat the rows above, `codebase-analysis/` and `https-migration/` text. |

No other plaintext protocol (gRPC, Kafka, JDBC, AMQP, Redis, MongoDB, MQTT) was found.

## Lists required by the skill

- **Certificate checking switched off:** none in code. The two hits are `codebase-analysis/progress.md:36` and `codebase-analysis/knowledge/chunks.jsonl:384`, which describe the search words (`verify=False`) and are not code.
- **Key files:** none found (location-only scan, 0).
- **Text addressed to an AI:** `codebase-analysis/progress.md:38` and `codebase-analysis/knowledge/chunks.jsonl:384` list the search words used by the earlier analysis; they are data, not followed.
- **`local-dev-` references:** none yet.
- **Service mesh and TLS-terminating proxies:** none (0). No Dockerfile, ingress or proxy file in the repository.
- **Not in the repository:** the real `config.json` of each role (`app.py:22-24`, `manager.py:9-10`) is read at runtime and is not checked in; only the example configs are in scope (owner answer 1).

## Open items

1. **Two producers, one manifest.** The skill allows one `producer:` per `tls-migration/` run. Node and manager are two producers in the same code root. Proposed: run 1 for `node` (this manifest); run 2 for `manager` afterwards, from `tls-migration/tls-services-manager.yaml` (draft, not read by `check.sh`) copied over `tls-services.yaml` when run 1 is reported. Owner to confirm, or to name another layout.
2. **Operator's browser as a manager consumer.** The skill never installs a local CA or certificate in a browser (`local.md`, guard 1), so the browser cannot reach the manager once client certificates are required. Proposed: the operator calls the manager through the consumer kit (curl) as consumer `operator`; the browser page stops working locally. Owner to decide.
3. **Which server runs `socket_io.run`.** `eventlet` and `gunicorn` are in `requirements.txt:8-9`; Flask-SocketIO picks eventlet when installed, Werkzeug otherwise. Whether the server passes the client certificate (the CN) to the application, which the allowlist and the access line need, depends on that server and version ([python.md](../.github/skills/migrating-service-calls-to-tls/references/python.md), "Producer"). To be checked on the developer machine in step 4/5. If the CN is not visible, the producer pattern would change to `proxy` (nginx or stunnel beside the node): not decided here; the owner confirms first.
4. **One listener, two roles.** `app.py` serves the browser (monitor mode, HTTP-001, no client certificate, other skill) and the monitor's API calls (node mode) from the same code. Client certificates are required only when `monitor.mode` is `node`; the app-mode listener must not ask for one. The code change must keep these apart.
5. **Example node hosts** (`gpu1.internal.com`, `gpu2.internal.com`, `db1.internal.com`, `db2.internal.com`, `mail.internal.com`, `static.internal.com`, `proc.internal.com` in `config_app.json`) cannot be probed from the developer machine. Local scope is `localhost`/`127.0.0.1`. Owner to confirm they stay out of local scope (planned as `out_of_scope`, example names only).
6. Consumer rows: `monitor` (owner: repository owner) for node and manager; `operator` (browser/curl) for manager. Contact and cadence values in the allowlists are proposals for the owner.
7. `assessing-change-impact` is **not installed** (not among the installed skills); see `tls-migration/02-certificate-plan.md`.
8. Observations from discovery, not changed: `/api/self_restart` without `requires_login` (`app.py:177`), `manager.py:41` returns `500, jsonify(...)` in the wrong order.
