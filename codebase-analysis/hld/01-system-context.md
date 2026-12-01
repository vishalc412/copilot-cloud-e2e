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
  operator -->|"Uses browser UI"| frontend
  frontend -->|"Relative HTTP and Socket.IO"| app
  app -->|"In-process collection"| collector
  app -->|"HTTP GET /restart"| manager
  manager -->|"Starts app.py child"| app
  app -->|"HTTP GET info, status, full_status"| remote
  app -->|"OAuth initialization and user lookup"| auth
  app -.->|"git fetch and pull; remote from Git configuration"| gitremote
  manager -->|"restart smonitor"| supervisor
```

Shapes: rounded = people, rectangle = system units, hexagon = outside dependencies. Dashed edge = inferred target. The operator's browser and the server-side monitor are separate runtimes (`static/index.html:2-25`, `app.py:90-105`).

| Person or outside system | What the system uses it for | Protocol, scheme, port | Address from | Authentication | Evidence |
| --- | --- | --- | --- | --- | --- |
| Monitor operator | View host telemetry and request server or host updates | Browser requests and Socket.IO; scheme follows the served page; direct listener uses configured `server.port` | Browser address | App routes generally use `requires_login`; manager route has no check in its handler | `static/ui/home.html:46-83`, `static/ui/footer.html:14-16`, `app.py:90-105`, `app.py:490`, `manager.py:15-26` |
| Remote monitor node | Fetch remote static info and status; request remote update | HTTP; `api_port`, `port` or local server port | `api_address` or `address` in host configuration | App-mode endpoints use `requires_login`; telemetry may be encrypted with the shared configured key | `app.py:433-442`, `app.py:108-141`, `config_app.json:19-25` |
| `auth_connect` package | Initialize OAuth and obtain the current user | In-process package call; provider protocol and endpoint are not established here | Package configuration is outside this repository | OAuth behavior supplied by the external package | `app.py:67-71`, `app.py:102`, `app.py:184-189` |
| Git remote | Fetch labels and pull updates | Git transport; scheme and port are not shown | Git remote configuration (inferred from `git fetch` and `git pull`) | Not established by these calls | `repository.py:4-15` |
| `supervisorctl` | Restart the `smonitor` program in supervisor mode | Local subprocess; no network port | Executable name in the manager command | No credentials are passed in the command | `manager.py:29-41` |

<!-- cites app.py@5affa67a1401b461ab9e91048648ea5414a5bbed -->

<!-- cites config_app.json@b824f45db61b467e0338d253d9f126fd879762ac -->

<!-- cites manager.py@7347ce3df1490ae0cbd23ab9eee90612272f7fed -->

<!-- cites repository.py@9971e377e10a3bc25ee3dca59457f1fc16379ab6 -->

<!-- cites static/index.html@9aa2ad762e0f95e4083b9e16da838e5003e0f965 -->

<!-- cites static/ui/footer.html@813d9c4d1f9f677b286dca6c8c019564e3083493 -->

<!-- cites static/ui/home.html@9a3f00ce3739e0506a0a1ac3fceabdeeea121a52 -->
