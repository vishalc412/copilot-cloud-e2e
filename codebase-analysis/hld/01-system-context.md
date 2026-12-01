---
id: hld/01-system-context
kind: hld
summary: Browser-based host monitoring with local collection, remote node polling and process restart services.
---
# System context

The diagram shows user access, the in-process collector, the manager, remote monitor nodes and repository/auth dependencies. OAuth provider traffic is not visible in this repository.

```mermaid
flowchart LR
  operator(["Monitor operator<br/>web browser"])
  subgraph smonitor["smonitor system"]
    frontend["web-frontend<br/>AngularJS browser app<br/>Displays host telemetry"]
    app["monitor-app<br/>Python Flask and Socket.IO<br/>HTTP API and coordinator"]
    manager["manager<br/>Python Flask service<br/>Restarts monitor process"]
    collector["node-collector<br/>Python library<br/>Reads local host metrics"]
  end
  remote{{"Remote monitor node<br/>monitor-app API"}}
  auth{{"auth_connect<br/>external OAuth package"}}
  gitremote{{"Git remote<br/>selected by repository configuration"}}
  supervisor{{"supervisorctl<br/>local OS command"}}
  hostapis{{"Host metrics and accelerator APIs<br/>psutil, NVML and ACL"}}
  operator -->|"Uses browser UI"| frontend
  frontend -->|"HTTP and Socket.IO<br/>page scheme, server.port"| app
  app -->|"In-process collection"| collector
  app -->|"HTTP GET /restart<br/>manager.host:manager.port"| manager
  manager -->|"Starts app.py child"| app
  app -->|"HTTP GET telemetry and update<br/>host api_port/port/server.port"| remote
  collector -->|"In-process library and driver calls"| hostapis
  app -->|"OAuth initialization and user lookup"| auth
  app -.->|"Git fetch and pull; scheme and port unspecified"| gitremote
  manager -->|"restart smonitor"| supervisor
```

Shapes: rounded = people, rectangle = system units, hexagon = outside dependencies. Dashed edge = inferred target. The operator's browser and the server-side monitor are separate runtimes (`static/index.html:2-25`, `app.py:90-105`).

| Person or outside system | What the system uses it for | Protocol, scheme, port | Address from | Authentication | Evidence |
| --- | --- | --- | --- | --- | --- |
| Monitor operator | View host telemetry and request server or host updates | Browser requests and Socket.IO; scheme follows the served page; direct listener uses configured `server.port` | Browser address | App-mode routes generally use `requires_login`; in non-app mode it is a pass-through. Manager route has no check in its handler | `static/ui/home.html:46-83`, `static/ui/footer.html:14-16`, `app.py:59-75`, `app.py:90-105`, `app.py:490`, `manager.py:15-26` |
| Remote monitor node | Fetch remote static info and status; request remote update | HTTP; `api_port`, `port` or local server port | `api_address` or `address` in host configuration | `requires_login` is effective in app mode; non-app mode uses a pass-through decorator. The polling caller supplies no explicit OAuth credentials (inferred: its `session.get` call passes only URL and timeout), so successful authentication depends on external `auth_connect` behavior | `app.py:67-75`, `app.py:108-141`, `app.py:157-174`, `app.py:433-442`, `config_app.json:19-25` |
| `auth_connect` package | Initialize OAuth and obtain the current user | In-process package call; provider protocol and endpoint are not established here | Package configuration is outside this repository | OAuth behavior supplied by the external package | `app.py:67-71`, `app.py:102`, `app.py:184-189` |
| Git remote | Fetch labels and pull updates | Git transport; scheme and port are not shown | Git remote configuration (inferred from `git fetch` and `git pull`) | Not established by these calls | `repository.py:4-15` |
| `supervisorctl` | Restart the `smonitor` program in supervisor mode | Local subprocess; no network port | Executable name in the manager command | No credentials are passed in the command | `manager.py:29-41` |
| Host metrics and accelerator APIs | Read local host and device information | In-process library and driver calls | Local host and device handles | Local process/driver access | `collector.py:1-12`, `collector.py:26-47`, `pyacl.py:40-57` |

<!-- cites app.py@5affa67a1401b461ab9e91048648ea5414a5bbed -->

<!-- cites collector.py@514f64300dad6e4590f02b7fe62df6de66da6cb1 -->

<!-- cites config_app.json@b824f45db61b467e0338d253d9f126fd879762ac -->

<!-- cites manager.py@7347ce3df1490ae0cbd23ab9eee90612272f7fed -->

<!-- cites pyacl.py@c105d7216d4b8b2ecde03ca0a92d75b8379fa3ae -->

<!-- cites repository.py@9971e377e10a3bc25ee3dca59457f1fc16379ab6 -->

<!-- cites static/index.html@9aa2ad762e0f95e4083b9e16da838e5003e0f965 -->

<!-- cites static/ui/footer.html@813d9c4d1f9f677b286dca6c8c019564e3083493 -->

<!-- cites static/ui/home.html@9a3f00ce3739e0506a0a1ac3fceabdeeea121a52 -->
