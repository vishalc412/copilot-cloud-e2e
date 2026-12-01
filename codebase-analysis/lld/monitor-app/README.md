---
id: lld/monitor-app/README
kind: component
component: monitor-app
summary: Serves monitor interfaces and coordinates local collection and remote node polling.
reads: [file:config.json]
calls: [component:node-collector, component:manager]
exposes: [route:GET /, route:GET /api/config, route:GET /api/info, route:GET /api/status, route:GET /api/full_status, route:GET /api/check_update, route:GET /api/self_update, route:GET /api/self_restart]
---
# monitor-app

| | |
| --- | --- |
| Kind | Web application and monitoring coordinator |
| Files | `app.py`, `repository.py`, `loggers.py` |
| Technology | Python, Flask, Flask-SocketIO, requests and cryptography (`app.py:10-13`). |
| Starts by | Loading `config.json`, constructing Flask and Socket.IO, then initializing the collector (`app.py:21-42`, `app.py:486`). |
| Size | 3 source files, 517 lines, 8 HTTP routes |
| Depth | deep |

## Responsibility

The app serves the UI and HTTP configuration, status, update and restart endpoints (`app.py:90-181`). Socket.IO handlers maintain clients and subscriptions, and start a worker to broadcast local status or poll configured remote hosts (`app.py:184-258`, `app.py:334-430`). `node-collector` supplies static and runtime status and calls this component's `repository.get_head` for package information (`app.py:101`, `app.py:123`, `app.py:135`, `collector.py:102-105`). The collector implements the hardware and process gathering, not these web handlers (`collector.py:80-99`).

## Structure

The diagram shows request and polling paths, not external OAuth internals.

```mermaid
flowchart TB
  ui["web-frontend<br/>browser UI"]
  app["app.py<br/>HTTP and Socket.IO handlers"]
  repository["repository.py<br/>repository operations"]
  logger["loggers.py<br/>logging setup"]
  collector["node-collector<br/>status collection"]
  remote["remote node<br/>HTTP endpoints"]
  manager["manager<br/>restart service"]
  ui -->|"GET config and update"| app
  app -->|"get status and info"| collector
  collector -->|"get_head"| repository
  app -->|"fetch and pull"| repository
  app -->|"get_logger"| logger
  app -->|"HTTP status and info"| remote
  app -->|"HTTP restart"| manager
```

| Element | Evidence |
| --- | --- |
| UI to app | `static/js/app.js:390-403`, `static/js/app.js:690-692` |
| App to collector | `app.py:101`, `app.py:111`, `app.py:123`, `app.py:135` |
| Collector to repository | `collector.py:102-105` |
| App to repository | `app.py:166-167`, `app.py:320-325` |
| App to logger | `app.py:16-19` |
| App to remote node | `app.py:381-394`, `app.py:433-442` |
| App to manager | `app.py:328-331` |

## Modules

| Module page | Source file | Lines | Role | Main functions |
| --- | --- | --- | --- | --- |
| [app](app.md) | `app.py` | 492 | HTTP, Socket.IO and polling | `socket_connect`, `_status_worker`, `_get_remote_data` (`app.py:184-221`, `app.py:334-362`, `app.py:433-483`) |
| [repository](repository.md) | `repository.py` | 15 | Describe, fetch and pull | `get_head`, `fetch`, `pull` (`repository.py:4-15`) |
| [loggers](loggers.md) | `loggers.py` | 10 | Configure and retrieve loggers | `get_logger` (`loggers.py:3-10`) |

## Public interface

| Interface | Kind | Card or page | Evidence |
| --- | --- | --- | --- |
| Eight GET routes | HTTP | [Endpoint cards](../api/monitor-app/routes.md) | `app.py:90-181` |
| `connect`, `disconnect`, `enable_full_status`, `disable_full_status`, `update` | Socket.IO events | [app](app.md) | `app.py:184-308` |
| `gen_sec_secret` | Flask CLI command | [app](app.md#gen_sec_secret) | `app.py:311-317` |
| `repository.get_head` | Function called by node-collector | [repository](repository.md#get_head) | `collector.py:102-105` |

## Business rules

| # | Rule | Enforced in | Triggered by | Evidence |
| --- | --- | --- | --- | --- |
| R-01 | Unencrypted info and status data are forbidden unless the request address is `127.0.0.1`; a truthy `encrypted` query selects binary encryption first. | `get_static_info`, `get_status`, `get_full_status` | Data GET | `app.py:113-117`, `app.py:125-129`, `app.py:137-141` |
| R-02 | The runtime label matching the latest label avoids pull and restart; otherwise pull only when the repository label differs and schedule restart. | `self_update` | Update GET | `app.py:162-168` |
| R-03 | Full remote status is requested only for a host with a room subscriber; error retry wait doubles up to 20 iterations. | `_collect_remote_status` | App-mode polling | `app.py:376-390`, `app.py:397-405` |
| R-04 | A remote update waits up to five polling intervals for the latest label after a successful non-current update. | `socket_update` | Socket update | `app.py:274-296` |

## Data

| Store or file | Reads | Writes | Evidence |
| --- | --- | --- | --- |
| `config.json` | Server, security, manager and monitor configuration | None in these modules | `app.py:21-24`, `app.py:52`, `app.py:328-331` |
| `clients`, `host_info`, retry maps | Socket clients, cached host info and retry state | In-memory updates and removals | `app.py:44-49`, `app.py:190-205`, `app.py:391-411` |
| Repository working tree and refs | Describe labels | Fetch and pull subprocesses | `repository.py:4-15` |

## Outbound calls

| Target | Purpose | Protocol and scheme | Address from | Timeout, retry, fallback | Evidence |
| --- | --- | --- | --- | --- | --- |
| `node-collector`: `collector.init`, `collector.clean_up` | Initialize and shut down collection | In-process | Imported module | Cleanup in main's `finally` | `app.py:486-492` |
| `node-collector`: `collector.get_static_info` | Configuration, socket info, runtime label | In-process | Imported module | No local retry | `app.py:101`, `app.py:111`, `app.py:215`, `app.py:324` |
| `node-collector`: `collector.get_status` | Local basic status | In-process | Imported module | No local retry | `app.py:123`, `app.py:354` |
| `node-collector`: `collector.get_full_status` | Local full status | In-process | Imported module | No local retry | `app.py:135`, `app.py:350` |
| Remote nodes | Poll info and status and request updates | HTTP | `api_address` or `address`; `api_port`, `port`, or server port | Caller supplies timeout; polling backs off through `host_retry` | `app.py:275`, `app.py:376-411`, `app.py:433-442` |
| `manager` | Request restart | HTTP | `manager.host`, `manager.port` | One-second delay; no timeout passed | `app.py:328-331` |
| Repository subprocess | Fetch or pull updates | Local subprocess | Working directory inherited (assumed: subprocess default) | Exceptions caught by update endpoints | `repository.py:8-15`, `app.py:147-154`, `app.py:161-172` |

## Configuration read

| Key | Purpose | Default or fallback | Evidence |
| --- | --- | --- | --- |
| `server.host`, `server.port`, `server.secret` | Listener, session secret and fallback remote port | Required indexing; no default here | `app.py:31-32`, `app.py:435`, `app.py:489` |
| `server.cookie_name`, `server.cookie_path`, `server.behind_proxy` | Optional cookie settings and client IP source | Missing optional values are falsey | `app.py:34-39`, `app.py:195-198` |
| `security.secret` | Fernet key material | Alternate base64 key conversion on `ValueError` | `app.py:52-56` |
| `monitor.mode`, `monitor.interval`, `monitor.host_groups` | Mode, worker interval and remote hosts | Required where read | `app.py:67-75`, `app.py:336-340`, `app.py:372-373` |
| `manager.host`, `manager.port` | Restart manager target | Required when restart task runs | `app.py:328-331` |

## Errors and resilience

Update endpoints catch exceptions and return 500 with their text (`app.py:151-154`, `app.py:169-172`). Remote requests translate connection, response-status, decryption and parsing failures into error dictionaries (`app.py:443-482`); polling applies capped retry delays (`app.py:397-411`).

## Logging and monitoring

The logging module configures INFO-level logging and raises the level for three transport loggers (`loggers.py:3-6`). App logs connection counts, subscription counts, worker timing and updates (`app.py:205-206`, `app.py:239-244`, `app.py:356-362`).

## Tests

No component test evidence is established by these source files.

## Surprises

The restart route lacks `requires_login`, while the adjacent update routes use it (`app.py:144-145`, `app.py:157-158`, `app.py:177-181`). Data collection happens before the unencrypted remote-address check (`app.py:110-117`, `app.py:122-129`, `app.py:134-141`).

## For the whole-system pages

* Risk: restart is exposed as a GET without the login decorator, and schedules a manager HTTP request (`app.py:177-181`, `app.py:328-331`).
* Risk: remote node URLs and the manager restart URL use HTTP (`app.py:439-442`, `app.py:328-331`).
* Surprise: retry wait starts at one and is decremented in the same pass (`app.py:397-411`).
* Glossary: `host_info` is the shared cache of remotely fetched host info (`app.py:49`, `app.py:392-396`).

<!-- cites app.py@5affa67a1401b461ab9e91048648ea5414a5bbed -->

<!-- cites collector.py@514f64300dad6e4590f02b7fe62df6de66da6cb1 -->

<!-- cites loggers.py@dbf7ff188e1d5df0aaa9e3220f979dfa63e1a687 -->

<!-- cites repository.py@9971e377e10a3bc25ee3dca59457f1fc16379ab6 -->

<!-- cites static/js/app.js@8eda678b61802d475d69d150b02c62d2b9b7447f -->
