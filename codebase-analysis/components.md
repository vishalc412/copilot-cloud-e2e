# Components

Written by `discover.py` on 2026-12-01 from the plan under `## Components` in `progress.md`. 4 components, 29 packets; about 11 sessions in all at 6 packets per session (each component's packets in sessions, plus one for its page and check; depth `deep`).

| Component | Paths | Source files | Lines | Packets | Sessions (est.) | Routes | Calls into | Called by |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `monitor-app` | `app.py`, `loggers.py`, `repository.py`, `config_app.json`, `oauth.config.example.json` | 3 | 517 | 4 | 2 | 8 | `node-collector` | `node-collector` |
| `node-collector` | `collector.py`, `pyacl.py`, `stubs/`, `config_node.json` | 12 | 1287 | 13 | 4 | 0 | `monitor-app` | `monitor-app` |
| `manager` | `manager.py`, `supervisor-conf-gen.py` | 2 | 99 | 2 | 2 | 2 | none | none |
| `web-frontend` | `static/` | 10 | 2815 | 10 | 3 | 0 | none | none |

Sessions (est.) is the packets divided by the packets per session, rounded up, plus one for the component page and its check. Verification is one more session per component.

## Calls between components

The diagram shows cross-component function calls and omits the lower-level calls within each component.

```mermaid
flowchart LR
  monitor_app["monitor-app"]
  node_collector["node-collector"]
  manager["manager"]
  web_frontend["web-frontend"]
  monitor_app -->|"get_full_status, get_static_info, get_status"| node_collector
  node_collector -->|"get_head"| monitor_app
```

| Edge | Evidence |
| --- | --- |
| `monitor-app` to `node-collector` | `app.py:101`, `app.py:111`, `app.py:123`, `app.py:135` |
| `node-collector` to `monitor-app` | `collector.py:102-105` |

## How to run

Start each scoped component in a new chat. Replace NAME with its component name.

    python3 -I .github/skills/analyzing-a-codebase/scripts/next.py --repo . --analysis codebase-analysis --depth deep --budget 6 --component NAME --new-session

Show component status.

    python3 -I .github/skills/analyzing-a-codebase/scripts/next.py --repo . --analysis codebase-analysis --depth deep --budget 6 --board

- On GitHub, merge the approved plan and project skills into the starting branch, then use one draft from `ledger/issues/` per selected component as a separate Copilot task. Review its pull request.
- When every component is done: the assemble step (`ledger/issues/assemble.md`).

<!-- cites app.py@5affa67a1401b461ab9e91048648ea5414a5bbed -->

<!-- cites collector.py@514f64300dad6e4590f02b7fe62df6de66da6cb1 -->
