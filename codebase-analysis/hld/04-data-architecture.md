---
id: hld/04-data-architecture
kind: hld
summary: Configuration, telemetry and process state are held in files or process memory; no first-party database schema is present.
---
# Data architecture

The application collects host and process telemetry, keeps runtime caches in memory, and reads or writes a small set of configuration files. The [data dictionary](../lld/data-dictionary.md) lists configuration keys and payload fields.

## Stores and ownership

| Store | Technology | Owned by | Read by | Schema in | Evidence |
| --- | --- | --- | --- | --- | --- |
| `config.json` | JSON file in process working directory | `monitor-app` and `manager` | Both Python processes | No schema file found; keys are indexed directly | `app.py:21-29`, `manager.py:8-10` |
| Monitor caches and retry state | Python process memory | `monitor-app` | Socket handlers and status worker | In-memory dictionaries | `app.py:44-49`, `app.py:334-430` |
| Static inventory and process cache | Python process memory | `node-collector` | Monitor API and worker | Python dictionaries | `collector.py:18-23`, `collector.py:72-99`, `collector.py:348-364` |
| Git working tree and refs | Local repository managed by Git | Deployment checkout | Update endpoints and collector package label | Git metadata | `repository.py:4-15` |
| Supervisor program files | Text files under `supervisor-conf/` | `supervisor-conf-gen.py` | Supervisor | Generated program configuration | `supervisor-conf-gen.py:6-14`, `supervisor-conf-gen.py:35-42` |
| Driver version file | Text file at `/usr/local/Ascend/version.info` | Host driver installation | `node-collector` | `version=` line | `pyacl.py:6`, `pyacl.py:76-84` |

The repository-wide database/cache search found four matches, all in third-party source files; no first-party schema, migration or cache definition was found (inferred: search recorded in [progress](../progress.md#sweep)). No relational data model diagram applies (inferred: no first-party schema was found). No durable business record with a code-managed lifecycle was found; status and retry information is transient process state (`app.py:334-430`, `collector.py:18-23`).

## Data flow

The diagram shows configuration and telemetry ownership. It omits the individual telemetry fields documented in the linked dictionary.

```mermaid
flowchart LR
  app["monitor-app<br/>HTTP and Socket.IO"]
  manager["manager<br/>Restart service"]
  collector["node-collector<br/>Host telemetry"]
  config[("config.json<br/>Runtime configuration")]
  state[("Process memory<br/>Caches and status")]
  git[("Git working tree<br/>Labels and update files")]
  generator["supervisor-conf-gen.py<br/>Config generator"]
  supervisor[("supervisor-conf files<br/>Program definitions")]
  app -->|"Reads at startup"| config
  manager -->|"Reads at import"| config
  app -->|"Calls in process"| collector
  app -->|"Caches remote info"| state
  collector -->|"Stores inventory and process records"| state
  app -->|"Fetches labels and pulls updates"| git
  generator -->|"Writes generated text"| supervisor
```

| Element | Evidence |
| --- | --- |
| Monitor and manager read runtime config | `app.py:21-24`, `manager.py:8-10` |
| Monitor calls collector and caches remote info | `app.py:101`, `app.py:111`, `app.py:391-411` |
| Collector stores inventory and process records | `collector.py:18-23`, `collector.py:348-364` |
| Update code uses repository state | `repository.py:4-15` |
| Generator writes Supervisor files | `supervisor-conf-gen.py:35-42` |

## Files and caches

Runtime config is loaded from `config.json`; the tracked `config_app.json`, `config_node.json` and `oauth.config.example.json` are examples. The shown monitor code does not open those examples (`app.py:21-29`, `app.py:67-71`). The driver reader treats `version.info` as optional and returns `None` if the file or expected key is absent (`pyacl.py:76-84`). The generator creates its output directory when needed, then writes two config files (`supervisor-conf-gen.py:35-42`).

The monitor's `clients`, `host_info` and worker references are in-memory state; per-host retry state and pending status maps are local to the worker (`app.py:44-49`, `app.py:334-430`). The collector's public/private static inventory and process map are also in memory and reset on cleanup (`collector.py:18-23`, `collector.py:54-73`, `collector.py:348-364`).

<!-- cites app.py@5affa67a1401b461ab9e91048648ea5414a5bbed -->

<!-- cites collector.py@514f64300dad6e4590f02b7fe62df6de66da6cb1 -->

<!-- cites manager.py@7347ce3df1490ae0cbd23ab9eee90612272f7fed -->

<!-- cites pyacl.py@c105d7216d4b8b2ecde03ca0a92d75b8379fa3ae -->

<!-- cites repository.py@9971e377e10a3bc25ee3dca59457f1fc16379ab6 -->

<!-- cites supervisor-conf-gen.py@edbf617e3af22b5520a74a12fe1c357c3be68d65 -->
