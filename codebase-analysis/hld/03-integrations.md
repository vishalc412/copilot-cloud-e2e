---
id: hld/03-integrations
kind: hld
summary: HTTP routes and Socket.IO events connect the browser, monitor app, manager and remote monitor nodes.
---
# Integrations

## Inbound interfaces

| Component | Interface | Kind | Exposed to | Authentication | Card | Evidence |
| --- | --- | --- | --- | --- | --- | --- |
| `monitor-app` | `GET /` | HTTP | Browser | `requires_login` | [index](../lld/api/monitor-app/routes.md#get-) | `app.py:90-93` |
| `monitor-app` | `GET /api/config` | HTTP | Browser | `requires_login` | [config](../lld/api/monitor-app/routes.md#get-apiconfig) | `app.py:96-105` |
| `monitor-app` | `GET /api/info` | HTTP | Browser or remote monitor node | `requires_login`; data is loopback-only unless encrypted | [info](../lld/api/monitor-app/routes.md#get-apiinfo) | `app.py:108-117` |
| `monitor-app` | `GET /api/status` | HTTP | Browser or remote monitor node | `requires_login`; data is loopback-only unless encrypted | [status](../lld/api/monitor-app/routes.md#get-apistatus) | `app.py:120-129` |
| `monitor-app` | `GET /api/full_status` | HTTP | Browser or remote monitor node | `requires_login`; data is loopback-only unless encrypted | [full status](../lld/api/monitor-app/routes.md#get-apifull_status) | `app.py:132-141` |
| `monitor-app` | `GET /api/check_update` | HTTP | Browser | `requires_login` | [check update](../lld/api/monitor-app/routes.md#get-apicheck_update) | `app.py:144-154` |
| `monitor-app` | `GET /api/self_update` | HTTP | Browser or remote monitor node | `requires_login` | [self update](../lld/api/monitor-app/routes.md#get-apiself_update) | `app.py:157-174` |
| `monitor-app` | `GET /api/self_restart` | HTTP | Browser | No `requires_login` decorator | [self restart](../lld/api/monitor-app/routes.md#get-apiself_restart) | `app.py:177-181` |
| `monitor-app` | `connect`, `disconnect`, `enable_full_status`, `disable_full_status`, `update` | Socket.IO events | Browser | Connection uses the app's OAuth user lookup when enabled; event-specific authorization is not shown | [event handlers](../lld/monitor-app/app.md#socket_connect) | `app.py:184-308` |
| `manager` | `GET /` | HTTP | Caller not identified in source | No check in handler | [index](../lld/api/manager/routes.md#get-) | `manager.py:15-26` |
| `manager` | `GET /restart` | HTTP | `monitor-app` or caller | No check in handler | [restart](../lld/api/manager/routes.md#get-restart) | `manager.py:29-42` |

The monitor app declares eight GET routes; the manager declares two. Route cards detail inputs and responses (`app.py:90-181`, `manager.py:15-42`).

## Outbound connections

| From | To | Purpose | Protocol | Scheme | Port | Address from | Authentication | Timeout, retry | Evidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `web-frontend` | `monitor-app` | Load config, check/update/restart server, exchange telemetry | Relative HTTP and Socket.IO | Follows page URL (assumed: browser URL resolution) | Page listener | Relative API paths and current pathname plus `socket.io` | API decorators; server restart route has no decorator | UI uses socket reconnect settings; the three GET call sites have no explicit timeout or retry | `static/js/app.js:390-451`, `static/js/app.js:469-504`, `static/js/app.js:690-702`, `app.py:90-105` |
| `monitor-app` | Remote monitor nodes | Poll info/status/full status and request node update | HTTP | HTTP | `api_port`, `port` or `server.port` | `api_address` or `address` from host config | App-mode route decorators; optional encrypted payload for data routes | Requests use `(0.2, interval)` for polls; retry wait doubles to a cap of 20; update request uses `(0.2, 30)` | `app.py:376-411`, `app.py:433-442`, `app.py:261-275` |
| `monitor-app` | `manager` | Schedule monitor process restart | HTTP | HTTP | `manager.port` | `manager.host` | Manager route has no handler check | One-second sleep before request; no timeout or retry is passed | `app.py:328-331`, `manager.py:29-42` |
| `monitor-app` | Git remote | Compare labels and update working tree | Git subprocess | Not established | Not established | Git configuration (inferred from `fetch`/`pull`) | Not established in the calls | No timeout or retry in these subprocess calls; exceptions are caught by update handlers | `repository.py:4-15`, `app.py:147-172` |
| `monitor-app` | `auth_connect` and its OAuth provider | Initialize OAuth, decorate routes and obtain current user | In-process package call; provider traffic is external | Not established | Not established | External package configuration | Provided by external package; not established here | Not established here | `app.py:67-71`, `app.py:102`, `app.py:184-189` |
| `manager` | `app.py` child | Start or replace monitor process | Local subprocess | N/A | N/A | `sys.executable`, `app.py` | No credentials passed in command | No timeout; replacing child calls `kill()` then `Popen()` | `manager.py:45-50` |
| `manager` | `supervisorctl` | Restart `smonitor` in supervisor mode | Local subprocess | N/A | N/A | Executable name and command arguments | No credentials passed in command | `check=True`; route catches exceptions; no timeout or retry | `manager.py:33-41` |
| `node-collector` | Host metrics and accelerator APIs | Read CPU, memory, disks, GPU and NPU data | In-process library/driver calls | N/A | N/A | Local host and device handles | Local process/driver access | NVML and ACL initialization failures are logged; see component page | `collector.py:26-47`, `collector.py:135-143`, `collector.py:424-429`, `pyacl.py:40-57` |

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
