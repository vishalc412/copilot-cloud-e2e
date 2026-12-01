---
id: lld/api/monitor-app/routes
kind: endpoint-group
component: monitor-app
exposes: [route:GET /, route:GET /api/config, route:GET /api/info, route:GET /api/status, route:GET /api/full_status, route:GET /api/check_update, route:GET /api/self_update, route:GET /api/self_restart]
---
# HTTP endpoints

The login decorator is imported in app mode and is a pass-through in other modes; its external implementation is not shown here (`app.py:59-75`).

| Method | Path | Handler | Auth | Card |
| --- | --- | --- | --- | --- |
| GET | `/` | `index` | `requires_login` in app mode; pass-through otherwise | [index](#get-) |
| GET | `/api/config` | `get_config` | `requires_login` in app mode; pass-through otherwise | [config](#get-apiconfig) |
| GET | `/api/info` | `get_static_info` | `requires_login` in app mode; pass-through otherwise; data local-or-encrypted | [info](#get-apiinfo) |
| GET | `/api/status` | `get_status` | `requires_login` in app mode; pass-through otherwise; data local-or-encrypted | [status](#get-apistatus) |
| GET | `/api/full_status` | `get_full_status` | `requires_login` in app mode; pass-through otherwise; data local-or-encrypted | [full status](#get-apifull_status) |
| GET | `/api/check_update` | `check_update` | `requires_login` in app mode; pass-through otherwise | [check update](#get-apicheck_update) |
| GET | `/api/self_update` | `self_update` | `requires_login` in app mode; pass-through otherwise | [self update](#get-apiself_update) |
| GET | `/api/self_restart` | `self_restart` | no decorator | [restart](#get-apiself_restart) |

## GET `/`

Handler: [`index`](../../monitor-app/app.md#index). Source: `app.py:90-93` <!-- code: d3b5e31dfd1a -->

**Who may call**: `requires_login` applies in app mode; non-app mode uses the pass-through decorator (`app.py:59-75`, `app.py:90-93`).

**Request**: no inputs are read by this handler (`app.py:90-93`).

**Processing**: see [`index`](../../monitor-app/app.md#index). **Data**: reads the static `index.html` through Flask (`app.py:93`). **Outbound**: none in the handler (`app.py:90-93`).

**Response**: the handler returns the static-file response; status and missing-file handling are delegated to Flask (assumed: Flask response handling) (`app.py:93`).

The sequence shows the handler and static-file call; decorator internals are external.

```mermaid
sequenceDiagram
  autonumber
  participant Client as Client
  participant App as app.index
  participant Static as Flask static files
  Client->>App: GET /
  App->>Static: send index.html
  Static-->>Client: file response
```

| Step | Evidence |
| --- | --- |
| Request, file call and returned response | `app.py:90-93` |

## GET `/api/config`

Handler: [`get_config`](../../monitor-app/app.md#get_config). Source: `app.py:96-105` <!-- code: c28f4fa818aa -->

**Who may call**: `requires_login` applies in app mode; non-app mode uses the pass-through decorator (`app.py:59-75`, `app.py:96-97`). The UI loads configuration initially and on reconnect (`static/js/app.js:517-521`, `static/js/app.js:690-692`).

**Request**: no inputs are read by the handler (`app.py:98-105`).

**Processing**: see [`get_config`](../../monitor-app/app.md#get_config). **Data**: copies monitor config, adds server port and package, and optionally the current user (`app.py:99-105`). **Outbound**: `collector.get_static_info` and, when available, `oauth.get_user` (`app.py:101-104`).

**Response**: JSON containing monitor config, `port`, `package`, and optional `user`; status is not explicitly set (assumed: Flask defaults to 200) (`app.py:99-105`).

The sequence omits the external decorator implementation.

```mermaid
sequenceDiagram
  autonumber
  participant Client as UI
  participant App as app.get_config
  participant Collector as collector
  Client->>App: GET /api/config
  App->>Collector: get_static_info
  Collector-->>App: package information
  App-->>Client: JSON config
```

| Step | Evidence |
| --- | --- |
| UI request | `static/js/app.js:690-692` |
| Collector call and JSON response | `app.py:99-105` |

## GET `/api/info`

Handler: [`get_static_info`](../../monitor-app/app.md#get_static_info). Source: `app.py:108-117` <!-- code: dcdab8e49b91 -->

**Who may call**: `requires_login` applies in app mode; non-app mode uses the pass-through decorator. Independently, absent a truthy `encrypted` query value, only `request.remote_addr == '127.0.0.1'` receives data (`app.py:59-75`, `app.py:108-117`). The app polls remote hosts through `_get_remote_data` (`app.py:393-396`).

**Request**

| Part | Name | Type | Required | Validation | Evidence |
| --- | --- | --- | --- | --- | --- |
| query | `encrypted` | string | no | truthiness only; any nonempty value selects encrypted output | `app.py:113-114` |

**Processing**: see [`get_static_info`](../../monitor-app/app.md#get_static_info). **Data**: reads collector public static info (`collector.py:76-77`). **Outbound**: calls `collector.get_static_info` (`app.py:111`).

**Response**

| Status | When | Body | Evidence |
| --- | --- | --- | --- |
| 200 (assumed: Flask default) | `encrypted` truthy | encrypted binary, `application/octet-stream` | `app.py:113-114` |
| 403 | unencrypted and remote address not loopback | JSON `error: Access forbidden` | `app.py:115-116` |
| 200 (assumed: Flask default) | unencrypted and loopback | JSON static info | `app.py:115-117` |

The sequence shows the data-access check after collection.

```mermaid
sequenceDiagram
  autonumber
  participant Client as Client
  participant App as app.get_static_info
  participant Collector as collector
  Client->>App: GET /api/info
  App->>Collector: get_static_info
  Collector-->>App: static info
  alt encrypted query present
    App-->>Client: encrypted binary
  else remote address is not loopback
    App-->>Client: 403 access forbidden
  else loopback
    App-->>Client: JSON static info
  end
```

| Step | Evidence |
| --- | --- |
| Request and collector call | `app.py:108-111` |
| Response branches | `app.py:113-117` |

## GET `/api/status`

Handler: [`get_status`](../../monitor-app/app.md#get_status). Source: `app.py:120-129` <!-- code: 6c8f4b17aee6 -->

**Who may call**: `requires_login` applies in app mode; non-app mode uses the pass-through decorator. An unencrypted response also requires the loopback address (`app.py:59-75`, `app.py:120-129`). Remote app-mode polling calls this route (`app.py:388-390`).

**Request**

| Part | Name | Type | Required | Validation | Evidence |
| --- | --- | --- | --- | --- | --- |
| query | `encrypted` | string | no | truthiness only | `app.py:125-126` |

**Processing**: see [`get_status`](../../monitor-app/app.md#get_status). **Data**: reads collector basic status (`app.py:123`). **Outbound**: `collector.get_status` (`app.py:123`).

**Response**

| Status | When | Body | Evidence |
| --- | --- | --- | --- |
| 200 (assumed: Flask default) | `encrypted` truthy | encrypted binary, `application/octet-stream` | `app.py:125-126` |
| 403 | unencrypted and remote address not loopback | JSON `error: Access forbidden` | `app.py:127-128` |
| 200 (assumed: Flask default) | unencrypted and loopback | JSON basic status | `app.py:127-129` |

The sequence shows the data-access check after collection.

```mermaid
sequenceDiagram
  autonumber
  participant Client as Client
  participant App as app.get_status
  participant Collector as collector
  Client->>App: GET /api/status
  App->>Collector: get_status
  Collector-->>App: basic status
  alt encrypted query present
    App-->>Client: encrypted binary
  else remote address is not loopback
    App-->>Client: 403 access forbidden
  else loopback
    App-->>Client: JSON basic status
  end
```

| Step | Evidence |
| --- | --- |
| Request and collector call | `app.py:120-123` |
| Response branches | `app.py:125-129` |

## GET `/api/full_status`

Handler: [`get_full_status`](../../monitor-app/app.md#get_full_status). Source: `app.py:132-141` <!-- code: 09316e472a15 -->

**Who may call**: `requires_login` applies in app mode; non-app mode uses the pass-through decorator. An unencrypted response also requires the loopback address (`app.py:59-75`, `app.py:132-141`). App-mode polling uses this route for hosts with room subscribers (`app.py:376-381`).

**Request**

| Part | Name | Type | Required | Validation | Evidence |
| --- | --- | --- | --- | --- | --- |
| query | `encrypted` | string | no | truthiness only | `app.py:137-138` |

**Processing**: see [`get_full_status`](../../monitor-app/app.md#get_full_status). **Data**: reads collector full status (`app.py:135`). **Outbound**: `collector.get_full_status` (`app.py:135`).

**Response**

| Status | When | Body | Evidence |
| --- | --- | --- | --- |
| 200 (assumed: Flask default) | `encrypted` truthy | encrypted binary, `application/octet-stream` | `app.py:137-138` |
| 403 | unencrypted and remote address not loopback | JSON `error: Access forbidden` | `app.py:139-140` |
| 200 (assumed: Flask default) | unencrypted and loopback | JSON with `basic` and `full` status | `app.py:139-141`, `collector.py:90-99` |

The sequence shows the data-access check after collection.

```mermaid
sequenceDiagram
  autonumber
  participant Client as Client
  participant App as app.get_full_status
  participant Collector as collector
  Client->>App: GET /api/full_status
  App->>Collector: get_full_status
  Collector-->>App: full status
  alt encrypted query present
    App-->>Client: encrypted binary
  else remote address is not loopback
    App-->>Client: 403 access forbidden
  else loopback
    App-->>Client: JSON full status
  end
```

| Step | Evidence |
| --- | --- |
| Request and collector call | `app.py:132-135` |
| Response branches | `app.py:137-141` |

## GET `/api/check_update`

Handler: [`check_update`](../../monitor-app/app.md#check_update). Source: `app.py:144-154` <!-- code: 14279f4a4033 -->

**Who may call**: `requires_login` applies in app mode; non-app mode uses the pass-through decorator (`app.py:59-75`, `app.py:144-145`); the UI requests it before updating (`static/js/app.js:390-403`).

**Request**: no handler inputs (`app.py:146-154`). **Processing**: see [`check_update`](../../monitor-app/app.md#check_update). **Data**: reads repository and runtime labels (`app.py:147-150`, `app.py:320-325`). **Outbound**: `repository.fetch` invokes a fetch subprocess (`repository.py:8-11`).

**Response**

| Status | When | Body | Evidence |
| --- | --- | --- | --- |
| 200 (assumed: Flask default) | check succeeds | JSON `repo_label`, `runtime_label`, `latest_label` | `app.py:148-150` |
| 500 | exception during check | JSON `error` with exception text | `app.py:151-154` |

The sequence shows both the successful check and its caught error.

```mermaid
sequenceDiagram
  autonumber
  participant Client as UI
  participant App as app.check_update
  participant Repo as repository
  Client->>App: GET /api/check_update
  App->>Repo: fetch labels
  alt check succeeds
    Repo-->>App: labels
    App-->>Client: JSON labels
  else exception
    Repo-->>App: error
    App-->>Client: 500 JSON error
  end
```

| Step | Evidence |
| --- | --- |
| Request | `static/js/app.js:390-392` |
| Fetch and labels | `app.py:148-150`, `app.py:320-325` |
| Error response | `app.py:151-154` |

## GET `/api/self_update`

Handler: [`self_update`](../../monitor-app/app.md#self_update). Source: `app.py:157-174` <!-- code: 48f963a3fb3d -->

**Who may call**: `requires_login` applies in app mode; non-app mode uses the pass-through decorator (`app.py:59-75`, `app.py:157-158`); UI calls it after confirmation (`static/js/app.js:399-403`), and the socket update handler calls the remote route (`app.py:261-275`).

**Request**: no handler inputs (`app.py:159-174`). **Processing**: see [`self_update`](../../monitor-app/app.md#self_update). **Data**: reads labels; may pull the repository and schedule restart (`app.py:162-168`). **Outbound**: `repository.fetch`, optionally `repository.pull`, and background `_restart` (`app.py:162-168`, `app.py:320-331`).

**Response**

| Status | When | Body | Evidence |
| --- | --- | --- | --- |
| 200 (assumed: Flask default) | runtime already latest | JSON `success`, `already_latest`, `label` | `app.py:163-165` |
| 200 (assumed: Flask default) | update scheduled | JSON `success`, `repo_label`, `runtime_label`, `latest_label` | `app.py:166-168`, `app.py:173-174` |
| 500 | check, pull, or scheduling raises | JSON `error` with exception text | `app.py:161-172` |

The sequence omits the later manager restart call from the scheduled task.

```mermaid
sequenceDiagram
  autonumber
  participant Client as Client
  participant App as app.self_update
  participant Repo as repository
  Client->>App: GET /api/self_update
  App->>Repo: fetch labels
  alt runtime already latest
    App-->>Client: JSON already latest
  else update needed
    opt repository label differs
      App->>Repo: pull
    end
    App-->>Client: JSON success after scheduling restart
  else exception during check or update
    App-->>Client: 500 JSON error
  end
```

| Step | Evidence |
| --- | --- |
| Request and check | `app.py:157-162`, `app.py:320-325` |
| Already latest response | `app.py:163-165` |
| Pull and scheduling | `app.py:166-168` |
| Success and error responses | `app.py:169-174` |

## GET `/api/self_restart`

Handler: [`self_restart`](../../monitor-app/app.md#self_restart). Source: `app.py:177-181` <!-- code: e16cd523db27 -->

**Who may call**: this route has no `requires_login` decorator (`app.py:177-181`); the UI requests it after confirmation (`static/js/app.js:431-436`).

**Request**: no handler inputs (`app.py:177-181`). **Processing**: see [`self_restart`](../../monitor-app/app.md#self_restart). **Data**: schedules a background task; that task calls the configured manager over HTTP after a delay (`app.py:179-180`, `app.py:328-331`). **Outbound**: background `requests.get` to manager `/restart` (`app.py:328-331`).

**Response**: JSON `success: true` once scheduling returns; no explicit status (assumed: Flask default 200). Scheduling errors are not caught in this handler (`app.py:177-181`).

The sequence distinguishes task scheduling from the later manager call.

```mermaid
sequenceDiagram
  autonumber
  participant Client as UI
  participant App as app.self_restart
  participant Worker as app.restart task
  participant Manager as manager
  Client->>App: GET /api/self_restart
  App->>Worker: schedule restart
  App-->>Client: JSON success
  Worker->>Manager: GET /restart over HTTP
```

| Step | Evidence |
| --- | --- |
| UI request | `static/js/app.js:431-436` |
| Scheduling and response | `app.py:177-181` |
| Delayed manager request | `app.py:328-331` |

<!-- cites app.py@5affa67a1401b461ab9e91048648ea5414a5bbed -->

<!-- cites collector.py@514f64300dad6e4590f02b7fe62df6de66da6cb1 -->

<!-- cites repository.py@9971e377e10a3bc25ee3dca59457f1fc16379ab6 -->

<!-- cites static/js/app.js@8eda678b61802d475d69d150b02c62d2b9b7447f -->
