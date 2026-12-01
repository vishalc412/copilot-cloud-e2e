---
id: hld/05-key-flows
kind: hld
summary: Browser initialization, remote telemetry polling and server updates are the main end-to-end journeys.
---
# Key flows

| # | Flow | Trigger | Components | Endpoint cards | Evidence |
| --- | --- | --- | --- | --- | --- |
| 1 | Load monitor UI and configuration | Operator opens `/` | `web-frontend`, `monitor-app`, `node-collector`, `auth_connect` | [`GET /`](../lld/api/monitor-app/routes.md#get-), [`GET /api/config`](../lld/api/monitor-app/routes.md#get-apiconfig) | `app.py:90-105`, `static/js/app.js:688-702` |
| 2 | Poll remote host telemetry | Connected browser clients keep the worker active | `monitor-app`, remote monitor node, `node-collector`, `web-frontend` | [`GET /api/status`](../lld/api/monitor-app/routes.md#get-apistatus), [`GET /api/full_status`](../lld/api/monitor-app/routes.md#get-apifull_status), [`GET /api/info`](../lld/api/monitor-app/routes.md#get-apiinfo) | `app.py:334-430` |
| 3 | Update and restart the monitor | Operator confirms an available server update | `web-frontend`, `monitor-app`, repository, `manager` | [`GET /api/check_update`](../lld/api/monitor-app/routes.md#get-apicheck_update), [`GET /api/self_update`](../lld/api/monitor-app/routes.md#get-apiself_update), [`GET /restart`](../lld/api/manager/routes.md#get-restart) | `app.py:144-174`, `app.py:328-331`, `manager.py:29-50` |

## 1. Load monitor UI and configuration

**Trigger:** an operator opens the monitor page. **Outcome:** the browser receives monitor configuration, package information and optional user information, then initializes the Socket.IO client. The diagram omits framework-internal login behavior.

```mermaid
sequenceDiagram
  autonumber
  actor Operator as Monitor operator
  participant Browser as web-frontend
  participant App as monitor-app
  participant Collector as node-collector
  participant OAuth as auth_connect
  Operator->>Browser: Open monitor page
  Browser->>App: GET /
  App-->>Browser: index.html
  Browser->>App: GET /api/config
  App->>Collector: get_static_info
  Collector-->>App: package information
  opt OAuth is active
    App->>OAuth: get_user
    OAuth-->>App: optional user data
  end
  alt Configuration succeeds
    App-->>Browser: JSON configuration
    Browser->>App: Socket.IO connect
    alt Connection accepted
      App-->>Browser: connect and initial info events
      Browser-->>Operator: Render monitor view
    else OAuth rejects connection
      App-->>Browser: Reject connection
    end
  else Configuration request fails
    App-->>Browser: Error response
    Browser-->>Operator: Redirect on 401 or show error
  end
```

| Step | What happens | Evidence |
| --- | --- | --- |
| 1-3 | Browser loads `/`, then asks for configuration. | `app.py:90-105`, `static/js/app.js:688-702` |
| 4-8 | App copies monitor settings, adds port/package and optionally reads the user from the collector and OAuth package. | `app.py:96-105` |
| 9-12 | Socket connection records the client and emits initial information; connection errors are handled by the browser. | `app.py:184-231`, `static/js/app.js:469-504`, `static/js/app.js:694-702` |

**Failure paths:** the UI handles configuration errors, including 401 with a redirect URL; Socket.IO connection errors and timeouts populate an initialization message. OAuth package behavior beyond the call sites is external (`static/js/app.js:483-498`, `static/js/app.js:694-702`, `app.py:184-189`).

## 2. Poll remote host telemetry

**Trigger:** at least one browser client keeps the status worker active in app mode. **Outcome:** the worker polls basic status for hosts without a full-status room subscriber, requests full status for subscribed hosts, caches host information and emits updates to Socket.IO rooms (`app.py:376-390`).

```mermaid
sequenceDiagram
  autonumber
  participant Worker as monitor-app status worker
  participant Collector as node-collector
  participant Remote as remote monitor node
  participant Browser as web-frontend
  Note over Worker,Remote: In app mode, remote handlers use requires_login; other modes replace it with a pass-through. Caller sends no explicit OAuth cookie or token
  loop Clients remain connected
    alt App mode
      Worker->>Remote: GET /api/status or /api/full_status with encrypted=1
      alt Remote request succeeds
        Remote-->>Worker: JSON or encrypted telemetry
        opt Host info is missing or status failed
          Worker->>Remote: GET /api/info with encrypted=1
          Remote-->>Worker: Static host information
        end
        Worker-->>Browser: info, status and full_status events
      else Connection or response fails
        Worker->>Worker: Set typed error and increase retry wait up to 20
        Worker-->>Browser: Error status event
      end
    else Local node mode
      Worker->>Collector: get_status or get_full_status
      Collector-->>Worker: Local telemetry
      Worker-->>Browser: status event
    end
  end
```

| Step | What happens | Evidence |
| --- | --- | --- |
| 1-5 | In app mode, poll basic or subscribed full status, optionally refresh static info, and emit the host data. | `app.py:376-396`, `app.py:414-430` |
| 6-7 | Turn connection, HTTP status, decrypt or parse failures into typed error objects; retry wait doubles up to 20. | `app.py:397-411`, `app.py:433-483` |
| 8-10 | In non-app mode, the worker gets local status from the collector and emits it. | `app.py:336-353`, `collector.py:80-99` |

**Authentication boundary:** remote telemetry handlers use `requires_login` in app mode; outside app mode the decorator is replaced with a pass-through. The polling call site passes a URL and timeout but no explicit OAuth cookie or token. Successful remote authentication in app mode therefore depends on external `auth_connect` behavior and is not established by this repository (`app.py:59-75`, `app.py:108-141`, `app.py:433-442`).

**Failure paths:** the remote client uses a connect/read timeout tuple based on configured `monitor.interval`; non-200 responses, including an authorization rejection, become typed status errors, and the worker retains retry state with a cap of 20. The direct manager restart request is a separate flow (`app.py:336-340`, `app.py:397-411`, `app.py:443-460`).

## 3. Update and restart the monitor

**Trigger:** the operator checks for an update, confirms when labels differ, and the server schedules a restart after updating its working tree. **Outcome:** the manager starts a replacement process in self mode or invokes Supervisor.

```mermaid
sequenceDiagram
  autonumber
  actor Operator as Monitor operator
  participant Browser as web-frontend
  participant App as monitor-app
  participant Repo as repository
  participant Manager as manager
  participant Supervisor as supervisorctl
  Operator->>Browser: Select check update
  Browser->>App: GET /api/check_update
  App->>Repo: Fetch labels
  alt Check fails
    Repo-->>App: Exception
    App-->>Browser: 500 JSON error
  else Runtime already current
    Repo-->>App: Labels match
    App-->>Browser: Already latest
  else Update is available
    Repo-->>App: Labels differ
    Browser-->>Operator: Ask for confirmation
    alt Operator confirms
      Browser->>App: GET /api/self_update
      App->>Repo: Fetch labels and pull when needed
      alt Update succeeds
        App-->>Browser: Success and restart scheduled
        App->>Manager: Background GET /restart
        alt Self mode
            Manager->>Manager: Kill current child and start app.py
            Manager-->>App: Restart success or error
          else Supervisor mode
            Manager->>Supervisor: restart smonitor
            Supervisor-->>Manager: Command result
          end
      else Update fails
        App-->>Browser: 500 JSON error
      end
    else Operator declines
      Browser-->>Operator: Clear update state
    end
  end
```

| Step | What happens | Evidence |
| --- | --- | --- |
| 1-4 | UI requests a check; the app fetches labels and reports a caught error or the three labels. | `static/js/app.js:390-403`, `app.py:144-154`, `app.py:320-325` |
| 5-8 | If the runtime is not current, UI confirmation controls the update request; the app pulls when repository and latest labels differ. | `static/js/app.js:399-429`, `app.py:157-168` |
| 8-11 | The app starts a background restart call; manager either restarts the child or runs `supervisorctl`. | `app.py:168-174`, `app.py:328-331`, `manager.py:29-50` |

**Failure paths:** check and update endpoints catch exceptions and return 500 JSON errors. The manager catches restart errors but returns a tuple with `500` first; its framework conversion is not established by this code (`app.py:151-154`, `app.py:169-172`, `manager.py:38-42`).

<!-- cites app.py@5affa67a1401b461ab9e91048648ea5414a5bbed -->

<!-- cites collector.py@514f64300dad6e4590f02b7fe62df6de66da6cb1 -->

<!-- cites manager.py@7347ce3df1490ae0cbd23ab9eee90612272f7fed -->

<!-- cites static/js/app.js@8eda678b61802d475d69d150b02c62d2b9b7447f -->
