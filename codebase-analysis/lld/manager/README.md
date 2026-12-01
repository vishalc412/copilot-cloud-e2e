---
id: lld/manager/README
kind: component
component: manager
source: [manager.py, supervisor-conf-gen.py]
summary: Manages monitor restarts and generates Supervisor configuration.
reads: [file:config.json]
writes: [file:supervisor-conf/smonitor.conf, file:supervisor-conf/smonitor-manager.conf]
exposes: [route:GET /, route:GET /restart]
---
# manager

| | |
| --- | --- |
| Kind | Flask application and configuration generator (`manager.py:6-8`, `supervisor-conf-gen.py:35-42`) |
| Folders and files | `manager.py`, `supervisor-conf-gen.py` |
| Technology | Python and Flask; Flask is unpinned in requirements (`manager.py:1-6`, `requirements.txt:1`). |
| Starts by | Importing configuration and, in self mode, starting a child; direct execution runs Flask (`manager.py:8-10`, `manager.py:53-57`). |
| Size | 2 files, 99 lines, 6 functions, 2 routes (`manager.py:1-57`, `supervisor-conf-gen.py:1-42`). |
| Depth | deep |

## Responsibility

The manager exposes a page with the configured mode and monitor link and a route to restart the monitor (`manager.py:15-42`). Self mode controls an `app.py` child process; supervisor mode invokes `supervisorctl` (`manager.py:34-37`, `manager.py:45-50`). A separate script generates Supervisor configuration files (`supervisor-conf-gen.py:17-42`). The monitor-app's background restart function calls the manager's restart URL (`app.py:328-331`).

## Structure

This shows restart paths and configuration generation; it omits Flask internals.

```mermaid
flowchart TB
  app["monitor-app<br/>app.py"]
  manager["manager.py<br/>routes and child control"]
  generator["supervisor-conf-gen.py<br/>generate program configs"]
  conf[("supervisor-conf files")]
  supervisor{{"supervisorctl"}}
  app -->|"GET /restart, HTTP"| manager
  manager -->|"start app.py process"| app
  manager -->|"restart smonitor command"| supervisor
  generator -->|"write program config"| conf
```

Shapes: rectangle = this system's units, cylinder = files, hexagon = external command.

| Element | Evidence |
| --- | --- |
| monitor-app -> manager | `app.py:328-331` |
| manager -> monitor-app | `manager.py:45-50` |
| manager -> supervisorctl | `manager.py:36-37` |
| generator -> files | `supervisor-conf-gen.py:35-42` |

## Modules

| Module page | Source file | Lines | Role | Main functions |
| --- | --- | --- | --- | --- |
| [manager](manager.md) | `manager.py` | 57 | Routes and subprocess lifecycle | `get_index`, `restart`, `_restart` (`manager.py:15-50`) |
| [supervisor-conf-gen](supervisor-conf-gen.md) | `supervisor-conf-gen.py` | 42 | Generate Supervisor program configuration | `_generate_conf`, `generate_main_conf`, `generate_manager_conf` (`supervisor-conf-gen.py:6-32`) |

## Public interface

| Interface | Kind | Card | Evidence |
| --- | --- | --- | --- |
| `GET /` | route | [card](../api/manager/routes.md#get-) | `manager.py:15-26` |
| `GET /restart` | route; called by monitor-app `app._restart` | [card](../api/manager/routes.md#get-restart) | `manager.py:29-42`, `app.py:328-331` |

## Business rules

| # | Rule | Enforced in | Triggered by | Evidence |
| --- | --- | --- | --- | --- |
| R-01 | Self mode kills an existing child before starting `app.py` under the lock. | `_restart` | Startup in self mode or restart route in self mode | `manager.py:45-54` |
| R-02 | Supervisor mode runs `supervisorctl restart smonitor`; unsupported modes raise an error. | `restart` | `GET /restart` | `manager.py:29-40` |
| R-03 | A `0.0.0.0` server host is displayed as `localhost` in the monitor link. | `get_index` | `GET /` | `manager.py:21-26` |

## Data

| Store or file | Reads | Writes | Evidence |
| --- | --- | --- | --- |
| `config.json` | Manager loads JSON at import | — | `manager.py:9-10` |
| `supervisor-conf/smonitor.conf` and `supervisor-conf/smonitor-manager.conf` | — | Generator writes program definitions | `supervisor-conf-gen.py:35-42` |

## Outbound calls

| Target | Purpose | Protocol and scheme | Address from | Timeout, retry, fallback | Evidence |
| --- | --- | --- | --- | --- | --- |
| monitor-app `app.py` | Spawn child in self mode | Local subprocess | `sys.executable`, `app.py` | No timeout or retry in call | `manager.py:45-50` |
| `supervisorctl` | Restart `smonitor` in supervisor mode | Local subprocess | Executable name on command line | No timeout or retry in call; errors caught by route | `manager.py:33-41` |

## Configuration read

| Key | Purpose | Default | Source | Evidence |
| --- | --- | --- | --- | --- |
| `manager.mode` | Select restart strategy and startup | Not specified (inferred: neither source file sets a default) | `config.json` | `manager.py:9-10`, `manager.py:31-39`, `manager.py:53-54` |
| `manager.host`, `manager.port` | Flask listener | Not specified (inferred: neither source file sets a default) | `config.json` | `manager.py:9-10`, `manager.py:56-57` |
| `server.host`, `server.port` | Monitor link | Not specified (inferred: neither source file sets a default) | `config.json` | `manager.py:9-10`, `manager.py:21-24` |

The shipped `config_app.json` and `config_node.json` examples both set `manager.host` to `localhost`, `manager.port` to `6999` and `manager.mode` to `self` (`config_app.json:7-11`, `config_node.json:7-11`).

## Errors and resilience

The restart handler catches `Exception` inside its try block, including unsupported modes and subprocess failures, and returns a tuple with `500` before the JSON response (`manager.py:33-41`). Configuration lookups before the try and import-time failures are not caught there (`manager.py:9-10`, `manager.py:31-33`). The lock serializes child replacement (`manager.py:45-50`).

## Logging and monitoring

The index page reports the mode and, when available in self mode, the child PID (`manager.py:17-20`). No explicit logger is used in the two component source files (inferred: searched `logger|logging` in `manager.py` and `supervisor-conf-gen.py`, 0 hits).

## Tests

The component's behavior is described from its source; test coverage is not established by these files (`manager.py:1-57`, `supervisor-conf-gen.py:1-42`).

## Surprises

The generator uses `smonitor.py`, while the self-mode manager launches `app.py` (`supervisor-conf-gen.py:18-23`, `manager.py:50`). The handler's error tuple puts `500` first (`manager.py:40-41`); framework behavior depends on Flask response conversion (assumed: Flask tuple handling). The manager routes have no authentication checks in their handlers (`manager.py:15-26`, `manager.py:29-42`).

## For the whole-system pages

| Kind | Finding | Evidence |
| --- | --- | --- |
| Integration | monitor-app sends HTTP `GET /restart` to the manager, and self mode starts `app.py`. | `app.py:328-331`, `manager.py:45-50` |
| Risk | The restart route has no authentication check in its handler. | `manager.py:29-42` |
| Surprise | The error tuple is ordered as `(500, response)`, unlike the monitor-app error tuple. | `manager.py:40-41`, `app.py:151-154` |
| Surprise | Supervisor generator names `smonitor.py` while self mode launches `app.py`. | `supervisor-conf-gen.py:20`, `manager.py:50` |
| Glossary | `self` and `supervisor` are manager restart modes. | `manager.py:34-37` |

<!-- cites app.py@5affa67a1401b461ab9e91048648ea5414a5bbed -->

<!-- cites config_app.json@b824f45db61b467e0338d253d9f126fd879762ac -->

<!-- cites config_node.json@1c791d40f8ef227fa13bfa143689be9acc41b07f -->

<!-- cites manager.py@7347ce3df1490ae0cbd23ab9eee90612272f7fed -->

<!-- cites requirements.txt@b4e7df2fc25888bcfb53c323f59acbff1e81d638 -->

<!-- cites supervisor-conf-gen.py@edbf617e3af22b5520a74a12fe1c357c3be68d65 -->
