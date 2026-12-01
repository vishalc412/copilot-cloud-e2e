---
id: lld/api/manager/routes
kind: endpoint-group
component: manager
source: manager.py
exposes: [route:GET /, route:GET /restart]
---
# Manager endpoints

| Method | Path | Handler | Auth | Card |
| --- | --- | --- | --- | --- |
| GET | `/` | `get_index` (`manager.py:15-16`) | No check in handler (`manager.py:15-26`) | [card](#get-) |
| GET | `/restart` | `restart` (`manager.py:29-30`) | No check in handler (`manager.py:29-42`) | [card](#get-restart) |

## GET `/`

Handler: [`get_index`](../../manager/manager.md#get_index). Source: `manager.py:15-26` <!-- code: 4fab182b62fc -->

**Request**: The route and handler declare no request parameters or authentication check (`manager.py:15-26`).

**Processing**: Formats the mode and optional process PID and constructs a link to the configured monitor server (`manager.py:17-24`).

**Response**

| Status | When | Body | Evidence |
| --- | --- | --- | --- |
| Default (assumed: Flask response conversion) | Handler succeeds | HTML string with manager information and monitor link | `manager.py:25-26` |
| Framework-dependent | Configuration or formatting raises | No handler-specific error response | `manager.py:16-26` |

The sequence shows the handler and the configuration it reads; framework internals are omitted.

```mermaid
sequenceDiagram
  autonumber
  actor Client as Client
  participant Handler as get_index
  participant Config as config
  Client->>Handler: GET /
  Handler->>Config: Read manager mode and server address
  Config-->>Handler: Configured values
  alt Handler succeeds
    Handler-->>Client: HTML status and monitor link
  else Configuration or formatting raises
    Handler-->>Client: Framework dependent error
  end
```

| Step | Evidence |
| --- | --- |
| GET request to handler | `manager.py:15-16` |
| Read configuration and use values | `manager.py:17-24` |
| HTML returned | `manager.py:25-26` |
| Errors propagate to framework (inferred: no handler exception block) | `manager.py:16-26` |

## GET `/restart`

Handler: [`restart`](../../manager/manager.md#restart). Source: `manager.py:29-42` <!-- code: 8ab21786ed36 -->

**Request**: The handler declares no request parameters or authentication check (`manager.py:29-42`). `app._restart` calls this route using configured manager host and port (`app.py:328-331`).

**Processing**: Uses self-mode child restart or supervisor command according to the configured mode ([function card](../../manager/manager.md#restart); `manager.py:31-39`).

**Response**

| Status | When | Body | Evidence |
| --- | --- | --- | --- |
| Default (assumed: Flask response conversion) | Restart succeeds | JSON `success=true` | `manager.py:42` |
| Framework-dependent | Exception caught in restart operation or unsupported mode | Handler returns `(500, jsonify(error=str(e)))`; the integer precedes the response | `manager.py:38-41` |
| Framework-dependent | Configuration lookup fails before try | No handler-specific error response | `manager.py:31-33` |

The sequence shows both restart paths and the exception tuple; it omits subprocess internals.

```mermaid
sequenceDiagram
  autonumber
  actor Client as Client
  participant Handler as restart
  participant Child as manager._restart
  participant Supervisor as supervisorctl
  Client->>Handler: GET /restart
  alt Self mode
    Handler->>Child: Restart child process
  else Supervisor mode
    Handler->>Supervisor: restart smonitor
  else Unsupported mode or operation raises
    Handler-->>Client: Return error tuple with 500 first
  end
  opt Restart operation succeeds
    Handler-->>Client: JSON success true
  end
  opt Configuration lookup fails before try
    Handler-->>Client: Framework dependent error
  end
```

| Step | Evidence |
| --- | --- |
| GET request | `manager.py:29-30` |
| Self restart | `manager.py:34-35` |
| Supervisor restart | `manager.py:36-37` |
| Error tuple | `manager.py:38-41` |
| Success JSON | `manager.py:42` |
| Configuration lookup before try | `manager.py:31-33` |

<!-- cites app.py@5affa67a1401b461ab9e91048648ea5414a5bbed -->

<!-- cites manager.py@7347ce3df1490ae0cbd23ab9eee90612272f7fed -->
