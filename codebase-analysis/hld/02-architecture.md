---
id: hld/02-architecture
kind: hld
summary: A Python monitor process serves static UI and APIs, coordinates local or remote collection, and delegates restarts to a manager.
---
# Architecture

## Containers

The diagram shows runtime units and their direct calls. There are no repository-defined container or orchestration boundaries.

```mermaid
flowchart LR
  operator(["Monitor operator<br/>browser"])
  subgraph sys["smonitor"]
    web["web-frontend<br/>AngularJS, CoffeeScript, JavaScript<br/>Browser UI"]
    app["monitor-app<br/>Python, Flask, Flask-SocketIO<br/>HTTP API and polling"]
    collector["node-collector<br/>Python library<br/>Local host inventory"]
    manager["manager<br/>Python, Flask<br/>Restart control"]
    generator["supervisor-conf-gen.py<br/>Python script<br/>Writes program configs"]
  end
  remote{{"Remote monitor-app<br/>HTTP API"}}
  oauth{{"auth_connect<br/>external Python package"}}
  gitremote{{"Git remote<br/>external to repository"}}
  supervisor{{"supervisorctl<br/>local executable"}}
  conf[("supervisor-conf files<br/>generated text")]
  operator -->|"Uses browser"| web
  web -->|"HTTP and Socket.IO; page-relative address"| app
  app -->|"In-process function calls"| collector
  app -->|"HTTP /restart, manager.host and manager.port"| manager
  manager -->|"Local process spawn, app.py"| app
  app -->|"HTTP status and info requests"| remote
  app -->|"In-process OAuth calls"| oauth
  app -.->|"git fetch and pull"| gitremote
  manager -->|"Local process, restart smonitor"| supervisor
  generator -->|"Writes two program files"| conf
```

| Element | Evidence |
| --- | --- |
| Browser UI served and loaded | `app.py:90-93`, `static/index.html:12-25` |
| UI to monitor API and Socket.IO | `static/js/app.js:390-403`, `static/js/app.js:690-693`, `app.py:184-185` |
| Monitor app to collector | `app.py:101`, `app.py:111`, `app.py:123`, `app.py:135` |
| Monitor app to manager | `app.py:328-331` |
| Manager to child and Supervisor | `manager.py:29-50` |
| Monitor app to remote nodes | `app.py:376-411`, `app.py:433-442` |
| OAuth package calls | `app.py:67-71`, `app.py:102`, `app.py:184-189` |
| Git operations | `repository.py:4-15` |
| Generated configuration files | `supervisor-conf-gen.py:35-42` |

Shapes: rounded = person, rectangle = this system's units, cylinder = files, hexagon = outside dependencies. The inferred Git remote is dashed.

## Deployment and process start

The repository defines source files and runtime configuration, not a prescribed host topology, replica count or resource limits. A deployment diagram is not included: the search for container, orchestration, pipeline and test manifests found no matching files, as recorded in [progress](../progress.md#sweep).

| Component | Packaged as | Built by | Started by | Port | Replicas, limits | Mounts and volumes | Evidence |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `web-frontend` | Static files served by `monitor-app` | No build step is defined in the repository | Browser loads `/` | Same listener as monitor app | Not specified | Static files in the application tree | `app.py:90-93`, `static/index.html:12-25` |
| `monitor-app` | Python source checkout | No build manifest; dependencies are listed without pins | Direct execution runs Socket.IO; manager can spawn `app.py` | `server.port` | Not specified | Reads `config.json` from current working directory | `app.py:21-29`, `app.py:486-492`, `manager.py:45-50`, `requirements.txt:1-9` |
| `node-collector` | Python library imported by monitor app | Same source checkout | `app.py` calls `collector.init()` | None; in-process | One per monitor process in the shown flow | Reads host metrics and accelerator APIs | `app.py:486`, `collector.py:26-47` |
| `manager` | Python source checkout | No build manifest; dependencies are listed without pins | Direct execution runs Flask; may spawn monitor in self mode | `manager.host`, `manager.port` | Not specified | Reads `config.json`; no configured volume | `manager.py:8-10`, `manager.py:45-57`, `requirements.txt:1-9` |
| `supervisor-conf-gen.py` | Python script | No build manifest | Direct execution writes the two config files | None | Not specified | Writes `supervisor-conf/` under current working directory | `supervisor-conf-gen.py:35-42` |

Direct listener addresses and ports are configuration values; sample manager values are `localhost:6999`, while deployment-specific monitor values are not fixed in source (`app.py:490`, `manager.py:56-57`, `config_app.json:7-11`, `config_node.json:7-11`). The code also supports a Supervisor-managed restart mode (`manager.py:34-37`).

## Node-collector module map

This map groups the ACL declaration stubs as one package; the component README lists the individual stub modules.

```mermaid
flowchart LR
  collector["collector.py<br/>Inventory and status"]
  aclwrap["pyacl.py<br/>ACL lifecycle and queries"]
  nvml["pynvml.py<br/>GPU bindings"]
  repo["repository.py<br/>Package label"]
  logger["loggers.py<br/>Logger"]
  stubs["stubs/acl<br/>ACL declarations"]
  hostlibs["psutil, cpuinfo, distro<br/>Host data"]
  acl["acl runtime<br/>NPU data"]
  collector -->|"Imports and queries"| aclwrap
  collector -->|"Imports and queries"| nvml
  collector -->|"Gets package label"| repo
  collector -->|"Gets logger"| logger
  collector -->|"Reads host metrics"| hostlibs
  aclwrap -->|"Calls ACL runtime"| acl
  stubs -->|"Declares ACL interfaces"| acl
```

| Element | Evidence |
| --- | --- |
| Collector imports and uses host metrics and NVML | `collector.py:1-12`, `collector.py:26-47`, `collector.py:318-320`, `collector.py:424-429` |
| Collector uses `pyacl`, repository and logger | `collector.py:9-14`, `collector.py:40-47`, `collector.py:102-108` |
| `pyacl` calls the ACL runtime | `pyacl.py:40-52`, `pyacl.py:140-161` |
| ACL stubs declare imported API types | `stubs/acl/__init__.pyi:1-9`, `stubs/acl/rt.pyi:1-20` |

## Technology and versions

| Layer | Technology | Version | Declared in | Evidence |
| --- | --- | --- | --- | --- |
| Runtime | Python | Runtime version not pinned | No runtime version manifest found | `app.py:1-13`, `requirements.txt:1-9` |
| Server | Flask | Unpinned | `requirements.txt` | `requirements.txt:1` |
| Realtime server | Flask-SocketIO | Unpinned | `requirements.txt` | `requirements.txt:2` |
| HTTP client | requests | Unpinned | `requirements.txt` | `requirements.txt:4` |
| Host metrics | psutil, distro, py-cpuinfo | Unpinned | `requirements.txt` | `requirements.txt:3-6` |
| Encryption and async runtime | cryptography, eventlet, gunicorn | Unpinned | `requirements.txt` | `requirements.txt:7-9` |
| Browser UI | AngularJS, Socket.IO client, jQuery, Moment, UAParser, Semantic UI | Bundled assets; versions are not pinned in `requirements.txt` | `static/index.html` | `static/index.html:12-25` |

## Configuration sources

| Component | Configuration source | Environments or profiles | Evidence |
| --- | --- | --- | --- |
| `monitor-app` | `config.json` in current working directory; `config_app.json` is named as an example | Monitor `mode` selects app or local behavior; no named deployment profiles | `app.py:21-29`, `app.py:67-75` |
| `node-collector` | No direct config argument in collector functions; monitor app loads `config.json`; `config_node.json` is an example | Hardware availability controls optional GPU/NPU data | `app.py:21-29`, `collector.py:26-47` |
| `manager` | `config.json` in current working directory | `manager.mode` selects self or supervisor | `manager.py:8-10`, `manager.py:29-39` |
| `web-frontend` | `/api/config` response, containing monitor settings, port, package label and optional user | Browser receives the active server configuration | `app.py:96-105`, `static/js/app.js:690-702` |
| OAuth integration | Example `oauth.config.example.json`; `app.py` initializes external `auth_connect` but does not load this file | Runtime loading behavior is external/unknown | `app.py:67-71`, `oauth.config.example.json:2-25` |

<!-- cites app.py@5affa67a1401b461ab9e91048648ea5414a5bbed -->

<!-- cites collector.py@514f64300dad6e4590f02b7fe62df6de66da6cb1 -->

<!-- cites config_app.json@b824f45db61b467e0338d253d9f126fd879762ac -->

<!-- cites config_node.json@1c791d40f8ef227fa13bfa143689be9acc41b07f -->

<!-- cites manager.py@7347ce3df1490ae0cbd23ab9eee90612272f7fed -->

<!-- cites oauth.config.example.json@22944075a02cdb87a18359ddd7828126c433f87e -->

<!-- cites pyacl.py@c105d7216d4b8b2ecde03ca0a92d75b8379fa3ae -->

<!-- cites repository.py@9971e377e10a3bc25ee3dca59457f1fc16379ab6 -->

<!-- cites requirements.txt@b4e7df2fc25888bcfb53c323f59acbff1e81d638 -->

<!-- cites static/index.html@9aa2ad762e0f95e4083b9e16da838e5003e0f965 -->

<!-- cites static/js/app.js@8eda678b61802d475d69d150b02c62d2b9b7447f -->

<!-- cites stubs/acl/__init__.pyi@e43b2bb31d4e7a037a7ae5e127e8fe2a49bd67f2 -->

<!-- cites stubs/acl/rt.pyi@e26c52e9a15eea859fcc2fd04eb4c3a87c4f7bfc -->

<!-- cites supervisor-conf-gen.py@edbf617e3af22b5520a74a12fe1c357c3be68d65 -->
