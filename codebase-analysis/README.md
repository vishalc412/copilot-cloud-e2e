# smonitor: system reference

Status: CORRECTED AFTER VERIFICATION (report of 2026-12-01; 7 corrections applied, individual statements added or changed not counted, not re-verified). Independent re-check is reserved for a separate session.

| | |
| --- | --- |
| Depth | deep for all four components |
| Version given by the user | Not specified |
| Snapshot | 73 inventoried files, 7,165 source lines, 2026-12-01 |
| Coverage | 28/28 source files with a page, 100.0% symbols, 10/10 HTTP routes with endpoint cards, 2,360/2,360 citations (`coverage.py`, 2026-12-01; PASS); the inventory separately lists 36 source-file entries |

The source defines 10 HTTP routes and all 10 have endpoint cards. The coverage gate reports 13 route matches because it also matches 3 UI-route strings in excluded minified vendor files (`static/js/semantic.min.js:11` twice and `static/js/socket.io.min.js:6`).
| Produced with | Copilot Coding Agent; session model not recorded |
| Diagrams | Static syntax pre-flight passed; not rendered because no Mermaid CLI is installed |

## In two minutes

`smonitor` serves a browser interface for host telemetry and server or host update actions (`app.py:90-181`, `static/ui/home.html:46-83`). The `monitor-app` component exposes Flask routes and Socket.IO events, while the `web-frontend` component runs in the operator's browser (`app.py:90-105`, `static/index.html:12-25`). `node-collector` gathers host, process and optional GPU/NPU information in process memory (`collector.py:26-47`, `collector.py:80-99`). In app mode the monitor polls configured remote nodes; other monitor modes use local collection (`app.py:336-353`, `app.py:376-411`). The `manager` service restarts the monitor by spawning `app.py` or invoking `supervisorctl` (`manager.py:29-50`). Runtime configuration is loaded from `config.json` in the process working directory, whereas the tracked JSON files are examples (`app.py:21-29`, `manager.py:8-10`). Git operations provide revision labels and update the working tree; OAuth behavior is supplied by the external `auth_connect` package (`repository.py:4-15`, `app.py:67-71`). The repository defines no first-party database or shared cache; monitor and collector state is process-local (`app.py:44-49`, `collector.py:18-23`, [data dictionary](lld/data-dictionary.md)). Most important for future changes: both monitor and manager restart GET routes lack handler-level login checks, remote and manager calls use HTTP, and detailed telemetry contains process and user information (`app.py:177-181`, `manager.py:29-42`, `app.py:328-331`, `collector.py:350-352`, [risks](reference/risks-and-surprises.md)).

## At a glance

```mermaid
flowchart LR
  operator(["Monitor operator<br/>web browser"])
  subgraph smonitor["smonitor system"]
    frontend["web-frontend<br/>AngularJS browser app"]
    app["monitor-app<br/>Flask and Socket.IO"]
    collector["node-collector<br/>host metrics library"]
    manager["manager<br/>restart service"]
  end
  remote{{"Remote monitor node"}}
  auth{{"auth_connect<br/>external OAuth package"}}
  gitremote{{"Git remote"}}
  supervisor{{"supervisorctl"}}
  hostapis{{"Host metrics and accelerator APIs<br/>psutil, NVML and ACL"}}
  operator -->|"Uses browser UI"| frontend
  frontend -->|"HTTP and Socket.IO<br/>page scheme, server.port"| app
  app -->|"In-process collection"| collector
  app -->|"HTTP GET /restart<br/>manager.host:manager.port"| manager
  manager -->|"Starts app.py child"| app
  app -->|"HTTP GET telemetry and update<br/>host api_port/port/server.port"| remote
  collector -->|"In-process library and driver calls"| hostapis
  app -->|"OAuth calls"| auth
  app -.->|"Git fetch and pull; scheme and port unspecified"| gitremote
  manager -->|"restart smonitor"| supervisor
```

| Element | Evidence |
| --- | --- |
| Browser and monitor API | `app.py:90-105`, `app.py:490`, `static/index.html:12-25` |
| Local collector and remote polling | `app.py:101`, `app.py:336-353`, `app.py:376-411`, `app.py:433-442`, `config_app.json:19-25`, `collector.py:1-12`, `collector.py:26-47`, `pyacl.py:40-57` |
| Manager restart and external dependencies | `app.py:328-331`, `manager.py:29-57`, `repository.py:4-15` |

**Key line:** Treat `/api/self_restart` and manager `/restart` as unauthenticated server actions; a browser confirmation does not secure either handler (`app.py:177-181`, `manager.py:29-42`, [risk 1](reference/risks-and-surprises.md)).

## Components

| Component | Kind | Technology | Responsibility | Pages (files, lines, functions, routes) |
| --- | --- | --- | --- | --- |
| [`monitor-app`](lld/monitor-app/README.md) | Web application and coordinator | Python, Flask, Flask-SocketIO | Serves UI/API, coordinates local collection, remote polling, update and restart | 3 files, 517 lines, function count in LLD, 8 HTTP routes |
| [`node-collector`](lld/node-collector/README.md) | In-process library | Python, psutil, NVML, ACL | Collects host inventory and basic/detailed status | 12 files, 1,287 lines, function count in LLD, 0 routes |
| [`manager`](lld/manager/README.md) | Flask restart service and generator | Python, Flask | Restarts monitor child or Supervisor program; writes Supervisor config | 2 files, 99 lines, 6 functions, 2 routes |
| [`web-frontend`](lld/web-frontend/README.md) | Browser application | AngularJS, JavaScript/CoffeeScript, HTML, CSS | Displays telemetry and exposes host/server actions | 10 files, 2,815 lines, browser routes documented in LLD |

The component catalog and its call relationships are in [`components.md`](components.md) and [`components.json`](components.json). The component line counts are from the catalog; the snapshot totals include inventoried vendor and other source files.

## Reading paths

| You are | Read, in order |
| --- | --- |
| Manager or new joiner | This page, [mind map](00-mind-map.md), [system context](hld/01-system-context.md), [key flows](hld/05-key-flows.md) |
| Architect | [HLD 01](hld/01-system-context.md) through [HLD 06](hld/06-cross-cutting.md), then each component README |
| Engineer changing a component or route | Its `lld/<component>/README.md`, module pages, [API endpoint index](lld/api/README.md), endpoint cards and [data dictionary](lld/data-dictionary.md) |
| Operator | [Deployment and runtime](hld/02-architecture.md), [cross-cutting concerns](hld/06-cross-cutting.md), [configuration](reference/configuration.md) |

## Files

One line per analysis document, in reading order.

- [`README.md`](README.md)
- [`revision-log.md`](revision-log.md)
- [`00-mind-map.md`](00-mind-map.md)
- [`components.md`](components.md)
- [`hld/01-system-context.md`](hld/01-system-context.md)
- [`hld/02-architecture.md`](hld/02-architecture.md)
- [`hld/03-integrations.md`](hld/03-integrations.md)
- [`hld/04-data-architecture.md`](hld/04-data-architecture.md)
- [`hld/05-key-flows.md`](hld/05-key-flows.md)
- [`hld/06-cross-cutting.md`](hld/06-cross-cutting.md)
- [`lld/data-dictionary.md`](lld/data-dictionary.md)
- [`lld/monitor-app/README.md`](lld/monitor-app/README.md)
- [`lld/monitor-app/app.md`](lld/monitor-app/app.md)
- [`lld/monitor-app/repository.md`](lld/monitor-app/repository.md)
- [`lld/monitor-app/loggers.md`](lld/monitor-app/loggers.md)
- [`lld/api/monitor-app/routes.md`](lld/api/monitor-app/routes.md)
- [`lld/api/README.md`](lld/api/README.md)
- [`lld/node-collector/README.md`](lld/node-collector/README.md)
- [`lld/node-collector/collector.md`](lld/node-collector/collector.md)
- [`lld/node-collector/pyacl.md`](lld/node-collector/pyacl.md)
- [`lld/node-collector/__init__.md`](lld/node-collector/__init__.md)
- [`lld/node-collector/blas.md`](lld/node-collector/blas.md)
- [`lld/node-collector/fv.md`](lld/node-collector/fv.md)
- [`lld/node-collector/himpi.md`](lld/node-collector/himpi.md)
- [`lld/node-collector/mdl.md`](lld/node-collector/mdl.md)
- [`lld/node-collector/media.md`](lld/node-collector/media.md)
- [`lld/node-collector/op.md`](lld/node-collector/op.md)
- [`lld/node-collector/prof.md`](lld/node-collector/prof.md)
- [`lld/node-collector/rt.md`](lld/node-collector/rt.md)
- [`lld/node-collector/util.md`](lld/node-collector/util.md)
- [`lld/manager/README.md`](lld/manager/README.md)
- [`lld/manager/manager.md`](lld/manager/manager.md)
- [`lld/manager/supervisor-conf-gen.md`](lld/manager/supervisor-conf-gen.md)
- [`lld/api/manager/routes.md`](lld/api/manager/routes.md)
- [`lld/web-frontend/README.md`](lld/web-frontend/README.md)
- [`lld/web-frontend/static__js__app.js.md`](lld/web-frontend/static__js__app.js.md)
- [`lld/web-frontend/static__js__app.coffee.md`](lld/web-frontend/static__js__app.coffee.md)
- [`lld/web-frontend/activity-detector.md`](lld/web-frontend/activity-detector.md)
- [`lld/web-frontend/host.md`](lld/web-frontend/host.md)
- [`lld/web-frontend/404.md`](lld/web-frontend/404.md)
- [`lld/web-frontend/app.less.md`](lld/web-frontend/app.less.md)
- [`lld/web-frontend/app.css.md`](lld/web-frontend/app.css.md)
- [`reference/glossary.md`](reference/glossary.md)
- [`reference/configuration.md`](reference/configuration.md)
- [`reference/risks-and-surprises.md`](reference/risks-and-surprises.md)
- [`reference/open-questions.md`](reference/open-questions.md)
- [`knowledge/AGENT-CONTEXT.md`](knowledge/AGENT-CONTEXT.md)
- [`knowledge/README.md`](knowledge/README.md)
- [`progress.md`](progress.md)
- [`ledger/coverage-ledger.md`](ledger/coverage-ledger.md)
- [`ledger/coverage-report.md`](ledger/coverage-report.md)
- [`ledger/lessons-candidates.md`](ledger/lessons-candidates.md)
- [`ledger/not-documented.md`](ledger/not-documented.md)
- [`ledger/symbol-checklist.md`](ledger/symbol-checklist.md)
- [`ledger/next.md`](ledger/next.md)
- [`run-notes.md`](run-notes.md)
- [`ledger/issues/plan.md`](ledger/issues/plan.md)
- [`ledger/issues/assemble.md`](ledger/issues/assemble.md)
- [`ledger/issues/monitor-app.md`](ledger/issues/monitor-app.md)
- [`ledger/issues/node-collector.md`](ledger/issues/node-collector.md)
- [`ledger/issues/manager.md`](ledger/issues/manager.md)
- [`ledger/issues/web-frontend.md`](ledger/issues/web-frontend.md)
- [`ledger/components/monitor-app/verification-report.md`](ledger/components/monitor-app/verification-report.md)
- [`ledger/components/monitor-app/verification-report-2026-12-01.md`](ledger/components/monitor-app/verification-report-2026-12-01.md)
- [`ledger/components/monitor-app/verification-coverage.md`](ledger/components/monitor-app/verification-coverage.md)
- [`ledger/components/monitor-app/revision-log.md`](ledger/components/monitor-app/revision-log.md)
- [`ledger/components/monitor-app/coverage-report.md`](ledger/components/monitor-app/coverage-report.md)
- [`ledger/components/monitor-app/lessons-candidates.md`](ledger/components/monitor-app/lessons-candidates.md)
- [`ledger/components/monitor-app/next.md`](ledger/components/monitor-app/next.md)
- [`ledger/components/node-collector/verification-report.md`](ledger/components/node-collector/verification-report.md)
- [`ledger/components/node-collector/verification-coverage.md`](ledger/components/node-collector/verification-coverage.md)
- [`ledger/components/node-collector/coverage-report.md`](ledger/components/node-collector/coverage-report.md)
- [`ledger/components/node-collector/lessons-candidates.md`](ledger/components/node-collector/lessons-candidates.md)
- [`ledger/components/node-collector/next.md`](ledger/components/node-collector/next.md)
- [`ledger/components/manager/verification-report.md`](ledger/components/manager/verification-report.md)
- [`ledger/components/manager/verification-coverage.md`](ledger/components/manager/verification-coverage.md)
- [`ledger/components/manager/revision-log.md`](ledger/components/manager/revision-log.md)
- [`ledger/components/manager/coverage-report.md`](ledger/components/manager/coverage-report.md)
- [`ledger/components/manager/lessons-candidates.md`](ledger/components/manager/lessons-candidates.md)
- [`ledger/components/manager/next.md`](ledger/components/manager/next.md)
- [`ledger/components/web-frontend/verification-report.md`](ledger/components/web-frontend/verification-report.md)
- [`ledger/components/web-frontend/verification-report-2026-12-01.md`](ledger/components/web-frontend/verification-report-2026-12-01.md)
- [`ledger/components/web-frontend/verification-coverage.md`](ledger/components/web-frontend/verification-coverage.md)
- [`ledger/components/web-frontend/revision-log.md`](ledger/components/web-frontend/revision-log.md)
- [`ledger/components/web-frontend/coverage-report.md`](ledger/components/web-frontend/coverage-report.md)
- [`ledger/components/web-frontend/lessons-candidates.md`](ledger/components/web-frontend/lessons-candidates.md)
- [`ledger/components/web-frontend/next.md`](ledger/components/web-frontend/next.md)

## Totals

| Measure | Count |
| --- | --- |
| Components / inventoried source-file entries / source lines | 4 / 36 / 7,165 |
| Classes and functions documented / full cards | 243 symbols accounted for; 70 of 70 functions have full cards |
| Routes documented | 10 of 10 HTTP routes have endpoint cards |
| Outside systems / data stores / tables / input files | See [integrations](hld/03-integrations.md) and [data dictionary](lld/data-dictionary.md); no first-party database schema found |
| Flows traced / diagrams | 3 HLD end-to-end flows; 44 diagrams, including 5 mind maps and 15 sequence diagrams |
| Business rules | 20 rows across the four component pages |
| Statements marked inferred / assumed | 50 explicit marks across analysis pages, excluding progress and ledger records |
| Risks and surprises / open questions | 14 risks and surprises / 0 recorded questions |
| Knowledge graph / edges / chunks | 401 nodes / 789 edges / 399 chunks |

<!-- cites app.py@5affa67a1401b461ab9e91048648ea5414a5bbed -->

<!-- cites collector.py@514f64300dad6e4590f02b7fe62df6de66da6cb1 -->

<!-- cites config_app.json@b824f45db61b467e0338d253d9f126fd879762ac -->

<!-- cites manager.py@7347ce3df1490ae0cbd23ab9eee90612272f7fed -->

<!-- cites pyacl.py@c105d7216d4b8b2ecde03ca0a92d75b8379fa3ae -->

<!-- cites repository.py@9971e377e10a3bc25ee3dca59457f1fc16379ab6 -->

<!-- cites static/index.html@9aa2ad762e0f95e4083b9e16da838e5003e0f965 -->

<!-- cites static/js/semantic.min.js@7efd12e18de2f755462cf80d71dd902f9c0a996b -->

<!-- cites static/js/socket.io.min.js@7738dec17d5c0c701fb6c94b59f02706c3fab511 -->

<!-- cites static/ui/home.html@9a3f00ce3739e0506a0a1ac3fceabdeeea121a52 -->
