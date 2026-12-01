---
id: hld/03-integrations
kind: hld
summary: HTTP routes and Socket.IO events connect the browser, monitor app, manager and remote monitor nodes.
---
# Integrations

## Inbound interfaces

| Component | Interface | Kind | Exposed to | Authentication | Card | Evidence |
| --- | --- | --- | --- | --- | --- | --- |
| `monitor-app` | `GET /` | HTTP | Browser | `requires_login` in app mode; pass-through otherwise | [index](../lld/api/monitor-app/routes.md#get-) | `app.py:59-75`, `app.py:90-93` |
| `monitor-app` | `GET /api/config` | HTTP | Browser | `requires_login` in app mode; pass-through otherwise | [config](../lld/api/monitor-app/routes.md#get-apiconfig) | `app.py:59-75`, `app.py:96-105` |
| `monitor-app` | `GET /api/info` | HTTP | Browser or remote monitor node | `requires_login` is effective in app mode; pass-through otherwise; data is loopback-only unless encrypted | [info](../lld/api/monitor-app/routes.md#get-apiinfo) | `app.py:67-75`, `app.py:108-117` |
| `monitor-app` | `GET /api/status` | HTTP | Browser or remote monitor node | `requires_login` is effective in app mode; pass-through otherwise; data is loopback-only unless encrypted | [status](../lld/api/monitor-app/routes.md#get-apistatus) | `app.py:67-75`, `app.py:120-129` |
| `monitor-app` | `GET /api/full_status` | HTTP | Browser or remote monitor node | `requires_login` is effective in app mode; pass-through otherwise; data is loopback-only unless encrypted | [full status](../lld/api/monitor-app/routes.md#get-apifull_status) | `app.py:67-75`, `app.py:132-141` |
| `monitor-app` | `GET /api/check_update` | HTTP | Browser | `requires_login` in app mode; pass-through otherwise | [check update](../lld/api/monitor-app/routes.md#get-apicheck_update) | `app.py:59-75`, `app.py:144-154` |
| `monitor-app` | `GET /api/self_update` | HTTP | Browser or remote monitor node | `requires_login` is effective in app mode; pass-through otherwise | [self update](../lld/api/monitor-app/routes.md#get-apiself_update) | `app.py:67-75`, `app.py:157-174` |
| `monitor-app` | `GET /api/self_restart` | HTTP | Browser | No `requires_login` decorator | [self restart](../lld/api/monitor-app/routes.md#get-apiself_restart) | `app.py:177-181` |
| `monitor-app` | `connect`, `disconnect`, `enable_full_status`, `disable_full_status`, `update` | Socket.IO events | Browser | Connection uses the app's OAuth user lookup when enabled; event-specific authorization is not shown | [event handlers](../lld/monitor-app/app.md#socket_connect) | `app.py:184-308` |
| `manager` | `GET /` | HTTP | Caller at configured `manager.host:manager.port` | No check in handler | [index](../lld/api/manager/routes.md#get-) | `manager.py:15-26`, `manager.py:53-57` |
| `manager` | `GET /restart` | HTTP | `monitor-app` or caller at configured `manager.host:manager.port` | No check in handler | [restart](../lld/api/manager/routes.md#get-restart) | `manager.py:29-42`, `manager.py:53-57` |

The monitor app declares eight GET routes; the manager declares two. Route cards detail inputs and responses (`app.py:90-181`, `manager.py:15-42`).

The remote telemetry and self-update routes use `requires_login` only in app mode; in other modes the decorator is a pass-through. The encrypted query affects telemetry representation, not the route decorator. The monitor's remote request helper passes URL and timeout to `requests.session.get` but no explicit OAuth cookie or token; whether the external `auth_connect` package allows the remote caller is not established by this repository (`app.py:67-75`, `app.py:108-141`, `app.py:157-174`, `app.py:433-442`).

## Outbound connections

| From | To | Purpose | Protocol | Scheme | Port | Address from | Authentication | Timeout, retry | Evidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `web-frontend` | `monitor-app` | Load config, check/update/restart server, exchange telemetry | Relative HTTP and Socket.IO | Follows page URL (assumed: browser URL resolution) | Page listener | `api/config`, `api/check_update`, `api/self_update`, `api/self_restart`; Socket.IO at current pathname plus `socket.io` | Config/check/update use `requires_login` in app mode; pass-through otherwise; `/api/self_restart` has no decorator | UI uses socket reconnect settings; the four GET call sites have no explicit timeout or retry | `static/js/app.js:390-451`, `static/js/app.js:469-504`, `static/js/app.js:690-702`, `app.py:59-75`, `app.py:90-105`, `app.py:144-181` |
| `monitor-app` | Remote monitor nodes | Poll `/api/status` or `/api/full_status`, refresh `/api/info`, and request `/api/self_update` | HTTP GET | HTTP | `api_port`, `port` or `server.port` | `api_address` or `address` from host config | `requires_login` is effective only in app mode; non-app mode uses a pass-through decorator. Caller sends no explicit OAuth cookie/token (inferred: helper passes URL and timeout only), so successful authentication depends on external `auth_connect` | Poll timeout `(0.2, monitor.interval)`; update timeout `(0.2, 30)`; no per-request retry, worker backs off from 1 to 20; telemetry paths append `?encrypted=1`, update does not | `app.py:67-75`, `app.py:261-275`, `app.py:336-340`, `app.py:376-411`, `app.py:433-442` |
| `monitor-app` | `manager` | Schedule monitor process restart | HTTP GET `/restart` | HTTP | `manager.port` | `manager.host` | Manager route has no handler check | One-second sleep before request; no timeout or retry is passed | `app.py:328-331`, `manager.py:29-42`, `manager.py:53-57` |
| `monitor-app` | Git remote | Compare labels and update working tree | Git subprocess | Not established | Not established | Git configuration (inferred from `fetch`/`pull`) | Not established in the calls | No timeout or retry in these subprocess calls; exceptions are caught by update handlers | `repository.py:4-15`, `app.py:147-172` |
| `monitor-app` | `auth_connect` and its OAuth provider | Initialize OAuth, decorate routes and obtain current user | In-process package call; provider traffic is external | Not established | Not established | External package configuration | Provided by external package; not established here | Not established here | `app.py:67-71`, `app.py:102`, `app.py:184-189` |
| `manager` | `app.py` child | Start or replace monitor process | Local subprocess | N/A | N/A | `sys.executable`, `app.py` | No credentials passed in command | No timeout; replacing child calls `kill()` then `Popen()` | `manager.py:45-50` |
| `manager` | `supervisorctl` | Restart `smonitor` in supervisor mode | Local subprocess | N/A | N/A | Executable name and command arguments | No credentials passed in command | `check=True`; route catches exceptions and returns `(500, jsonify(...))`; framework interpretation is not established (assumed: Flask tuple handling); no timeout or retry | `manager.py:33-42` |
| `node-collector` | Host metrics and accelerator APIs | Read CPU, memory, disks, GPU and NPU data | In-process library/driver calls | N/A | N/A | Local host and device handles | Local process/driver access | NVML and ACL initialization failures are logged; see component page | `collector.py:26-47`, `collector.py:135-143`, `collector.py:424-429`, `pyacl.py:40-57` |

## Link rendered by the manager

The manager's `GET /` response includes an HTML link to the configured monitor host and port. It builds an `http://` URL (substituting `localhost` when the configured host is `0.0.0.0`); this is a link rendered for the browser, not a network call made by the manager (`manager.py:21-25`).

## Dependency matrix

| From | To | Dependency | Evidence |
| --- | --- | --- | --- |
| `web-frontend` | `monitor-app` | Browser HTTP and Socket.IO requests | `static/js/app.js:390-403`, `static/js/app.js:690-702` |
| `monitor-app` | `node-collector` | In-process collection and cleanup calls | `app.py:101`, `app.py:111`, `app.py:123`, `app.py:135`, `app.py:486-492` |
| `monitor-app` | `manager` | HTTP restart request | `app.py:328-331` |
| `node-collector` | `monitor-app` | `repository.get_head` and `loggers.get_logger` | `collector.py:9-14`, `collector.py:102-108` |
| `manager` | `monitor-app` | Child process start in self mode | `manager.py:45-54` |
| `manager` | Supervisor | Local program restart command in supervisor mode | `manager.py:34-37` |
| `monitor-app` | Remote monitor node | Configured HTTP telemetry and update calls | `app.py:376-411`, `app.py:433-442` |

<!-- cites app.py@5affa67a1401b461ab9e91048648ea5414a5bbed -->

<!-- cites collector.py@514f64300dad6e4590f02b7fe62df6de66da6cb1 -->

<!-- cites manager.py@7347ce3df1490ae0cbd23ab9eee90612272f7fed -->

<!-- cites pyacl.py@c105d7216d4b8b2ecde03ca0a92d75b8379fa3ae -->

<!-- cites repository.py@9971e377e10a3bc25ee3dca59457f1fc16379ab6 -->

<!-- cites static/js/app.js@8eda678b61802d475d69d150b02c62d2b9b7447f -->
