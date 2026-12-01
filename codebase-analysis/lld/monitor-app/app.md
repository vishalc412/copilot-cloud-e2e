---
id: lld/monitor-app/app
kind: module
component: monitor-app
source: app.py
summary: Serves monitor HTTP and Socket.IO interfaces and coordinates local and remote status collection.
reads: [file:config.json]
config: [config:server.secret, config:server.cookie_name, config:server.cookie_path, config:server.port, config:server.host, config:server.behind_proxy, config:security.secret, config:monitor.mode, config:monitor.host_groups, config:monitor.interval, config:manager.host, config:manager.port]
exposes: [route:GET /, route:GET /api/config, route:GET /api/info, route:GET /api/status, route:GET /api/full_status, route:GET /api/check_update, route:GET /api/self_update, route:GET /api/self_restart]
---

# app

Source file: `app.py`

| | |
| --- | --- |
| Component | `monitor-app` |
| Lines | 492 (`app.py:1-492`) |
| Role | HTTP and Socket.IO entry points, status polling, and update/restart coordination (`app.py:90-181`, `app.py:184-308`, `app.py:334-430`). |
| Imports that matter | Flask, Flask-SocketIO, requests, Fernet, `collector`, `loggers`, `repository`, and conditionally OAuth (`app.py:10-19`, `app.py:67-75`). |
| Module-level state | `config`, Flask `app`, `socket_io`, HTTP `session`, `clients` and its lock, `worker_thread` and its lock, `host_info`, and `_crypt` (`app.py:21-56`). |

## Summary

The module loads configuration and initializes web, socket, HTTP and encryption objects, then selects the login decorator by mode (`app.py:21-75`). HTTP routes expose configuration, collected data and update controls; socket handlers maintain client membership, subscriptions and remote update requests (`app.py:90-308`). The worker collects local or remote status, batches remote events, and the final helper performs remote requests (`app.py:334-483`). Read the routes and socket handlers first, then the worker and remote collection.

## Index

| Symbol | Kind | Lines | Card |
| --- | --- | --- | --- |
| `_dummy_requires_login` | decorator | 59-64 | [card](#_dummy_requires_login) |
| `_encrypt` | function | 78-81 | [card](#_encrypt) |
| `_decrypt` | function | 84-87 | [card](#_decrypt) |
| `index` | HTTP route | 90-93 | [card](#index) |
| `get_config` | HTTP route | 96-105 | [card](#get_config) |
| `get_static_info` | HTTP route | 108-117 | [card](#get_static_info) |
| `get_status` | HTTP route | 120-129 | [card](#get_status) |
| `get_full_status` | HTTP route | 132-141 | [card](#get_full_status) |
| `check_update` | HTTP route | 144-154 | [card](#check_update) |
| `self_update` | HTTP route | 157-174 | [card](#self_update) |
| `self_restart` | HTTP route | 177-181 | [card](#self_restart) |
| `socket_connect` | Socket.IO handler | 184-221 | [card](#socket_connect) |
| `socket_disconnect` | Socket.IO handler | 224-232 | [card](#socket_disconnect) |
| `socket_enable_full_status` | Socket.IO handler | 235-244 | [card](#socket_enable_full_status) |
| `socket_disable_full_status` | Socket.IO handler | 247-258 | [card](#socket_disable_full_status) |
| `socket_update` | Socket.IO handler | 261-308 | [card](#socket_update) |
| `gen_sec_secret` | CLI command | 311-317 | [card](#gen_sec_secret) |
| `_check_update` | function | 320-325 | [card](#_check_update) |
| `_restart` | background task | 328-331 | [card](#_restart) |
| `_status_worker` | background task | 334-362 | [card](#_status_worker) |
| `_collect_remote_status` | function | 365-430 | [card](#_collect_remote_status) |
| `_get_remote_data` | function | 433-483 | [card](#_get_remote_data) |

## Call graphs

These diagrams show calls between file functions and application modules; framework and standard-library calls and standalone handlers are omitted. Dashed edges designate callbacks passed to the background-task API or a wrapper whose target is dynamic.

### Login and telemetry routes

The route calls that obtain or transform collector data are shown; route dispatch and library calls are left out.

```mermaid
flowchart LR
  wrapped["login wrapper"]
  dynamic["wrapped function target"]
  config["get_config"]
  info["get_static_info"]
  status["get_status"]
  full["get_full_status"]
  encrypt["_encrypt"]
  static["collector.get_static_info"]
  basic["collector.get_status"]
  complete["collector.get_full_status"]
  user["oauth.get_user"]
  wrapped -.->|"calls supplied function"| dynamic
  config -->|"reads collector info"| static
  config -->|"looks up user when OAuth is enabled"| user
  info -->|"gets static info"| static
  info -->|"encrypts response"| encrypt
  status -->|"gets status"| basic
  status -->|"encrypts response"| encrypt
  full -->|"gets full status"| complete
  full -->|"encrypts response"| encrypt
```

### Update and restart routes

The update routes' repository and restart calls are shown; framework response handling is left out.

```mermaid
flowchart LR
  check["check_update"]
  update["self_update"]
  restart["self_restart"]
  checkhelper["_check_update"]
  restarter["_restart"]
  fetch["repository.fetch"]
  pull["repository.pull"]
  static["collector.get_static_info"]
  check -->|"checks update"| checkhelper
  update -->|"checks update"| checkhelper
  update -->|"pulls update"| pull
  update -.->|"schedules restart"| restarter
  restart -.->|"schedules restart"| restarter
  checkhelper -->|"fetches labels"| fetch
  checkhelper -->|"reads current label"| static
```

### Socket event calls

The socket events that call another application function or start the worker are shown; direct state and emit operations are omitted.

```mermaid
flowchart LR
  connect["socket_connect"]
  disconnect["socket_disconnect"]
  enable["socket_enable_full_status"]
  disable["socket_disable_full_status"]
  sockupdate["socket_update"]
  user["oauth.get_user"]
  static["collector.get_static_info"]
  worker["_status_worker"]
  remote["_get_remote_data"]
  connect -->|"looks up user when OAuth is enabled"| user
  connect -->|"gets info in node mode"| static
  connect -.->|"starts worker"| worker
  sockupdate -->|"requests remote update"| remote
```

### Status worker calls

The local/remote data collection and decryption calls are shown; event emission and retry-state mutations are left out.

```mermaid
flowchart LR
  worker["_status_worker"]
  collect["_collect_remote_status"]
  remote["_get_remote_data"]
  basic["collector.get_status"]
  complete["collector.get_full_status"]
  decrypt["_decrypt"]
  worker -->|"collects remote data"| collect
  worker -->|"gets local status"| basic
  worker -->|"gets local full status"| complete
  collect -->|"fetches remote status and info"| remote
  remote -->|"decrypts response"| decrypt
```

| Element | Evidence |
| --- | --- |
| Login wrapper and route-to-collector/encryption calls | `app.py:59-64`, `app.py:96-141` |
| Update and restart edges | `app.py:147-150`, `app.py:161-168`, `app.py:177-181`, `app.py:320-331` |
| Socket and worker edges | `app.py:184-216`, `app.py:261-275`, `app.py:334-354`, `app.py:365-394` |
| Remote decryption | `app.py:433-442`, `app.py:460-466` |
| Standalone route, handlers and command omitted from call graph | `app.py:90-93`, `app.py:224-258`, `app.py:311-317` |

## Functions and methods

### `_dummy_requires_login`

Source: `app.py:59-64` <!-- code: d72797517e2a -->

| | |
| --- | --- |
| Kind | Decorator |
| Called by | Used as `requires_login` outside app mode (`app.py:67-75`), then applied to the decorated HTTP functions (`app.py:90-97`, `app.py:108-109`, `app.py:120-121`, `app.py:132-133`, `app.py:144-145`, `app.py:157-158`). |
| Calls | The supplied function `f` through its wrapper (`app.py:61-62`). |
| Inputs | `f`, the function to wrap; wrapper forwards positional and keyword arguments unchanged (`app.py:59-62`). |

**Steps**

1. Construct a `wraps(f)`-decorated wrapper that calls `f` with its arguments and returns its result (`app.py:60-62`).
2. Return the wrapper (`app.py:64`).

**Pseudo-code**

```text
return wrapper(*args, **kwargs): return f(*args, **kwargs)
```

**Output and errors**: Returns the wrapper; exceptions from `f` are not caught here (`app.py:61-64`).

### `_encrypt`

Source: `app.py:78-81` <!-- code: 5fce9844e2fe -->

| | |
| --- | --- |
| Kind | Serialization/encryption helper |
| Called by | `get_static_info`, `get_status`, `get_full_status` (`app.py:114`, `app.py:126`, `app.py:138`). |
| Calls | JSON encoding, gzip compression, `_crypt.encrypt`, URL-safe base64 decoding (`app.py:79-81`). |
| Inputs | `content`, a JSON-serializable object (`app.py:78-79`). |

**Steps**

1. Serialize as JSON and UTF-8 bytes, then gzip-compress (`app.py:79-80`).
2. Encrypt the compressed bytes and base64-decode the returned token to bytes (`app.py:81`).

**Pseudo-code**

```text
return urlsafe_b64decode(crypt.encrypt(gzip.compress(json_utf8(content))))
```

**Output and errors**: Returns bytes; serialization, compression and encryption errors are not caught here (`app.py:79-81`).

### `_decrypt`

Source: `app.py:84-87` <!-- code: 456e70ae59e2 -->

| | |
| --- | --- |
| Kind | Decryption/deserialization helper |
| Called by | `_get_remote_data` for encrypted responses (`app.py:463-464`). |
| Calls | URL-safe base64 encoding, `_crypt.decrypt`, gzip decompression, UTF-8 decoding, JSON parsing (`app.py:85-87`). |
| Inputs | `content`, encrypted response bytes (`app.py:84-85`). |

**Steps**

1. Base64-encode and decrypt the input, then decompress it (`app.py:85-86`).
2. Decode UTF-8 and parse JSON (`app.py:87`).

**Pseudo-code**

```text
return json.loads(gzip.decompress(crypt.decrypt(urlsafe_b64encode(content))).decode("utf-8"))
```

**Output and errors**: Returns the parsed JSON value; decode/decrypt/decompress/parse failures propagate to the caller (`app.py:85-87`).

### `index`

Source: `app.py:90-93` <!-- code: d3b5e31dfd1a -->

| | |
| --- | --- |
| Kind | Login-decorated HTTP route `/` (enforced in app mode only; pass-through otherwise, `app.py:59-75`) |
| Called by | Flask route dispatch (`app.py:90-92`). |
| Calls | `app.send_static_file` (`app.py:93`). |
| Inputs | No explicit arguments (`app.py:92`). |

**Steps**

1. Return the static file `index.html` (`app.py:93`).

**Pseudo-code**

```text
return send_static_file("index.html")
```

**Output and errors**: Returns the static-file response; this body catches no errors (`app.py:92-93`).

### `get_config`

Source: `app.py:96-105` <!-- code: c28f4fa818aa -->

| | |
| --- | --- |
| Kind | Login-decorated HTTP route `/api/config` (enforced in app mode only; pass-through otherwise, `app.py:59-75`) |
| Called by | Flask route dispatch (`app.py:96-98`). |
| Calls | `collector.get_static_info`, optionally `oauth.get_user` and `user.to_dict`, `jsonify` (`app.py:101-105`). |
| Inputs | Global monitor/server configuration, static package info and optional OAuth user (`app.py:99-104`). |

**Steps**

1. Copy monitor configuration, add server `port` and the collector's `package` (`app.py:99-101`).
2. Get the user if OAuth exists; if truthy add its dictionary, then return JSON (`app.py:102-105`).

**Pseudo-code**

```text
result = copy(monitor); result.port = server.port; result.package = static_info.package
user = oauth.get_user() if oauth exists else None
if user: result.user = user.to_dict()
return jsonify(result)
```

**Branches and errors**

| Line | Branch | When | What happens |
| --- | --- | --- | --- |
| `app.py:102` | conditional expression | OAuth is absent | Uses `None`; otherwise calls `get_user`. |
| `app.py:103` | if | User is truthy | Adds `user.to_dict()` (`app.py:103-104`). |

**Output and errors**: Returns JSON; configuration, collector, OAuth and serialization failures are not caught in this body (`app.py:99-105`).

### `get_static_info`

Source: `app.py:108-117` <!-- code: dcdab8e49b91 -->

| | |
| --- | --- |
| Kind | Login-decorated HTTP route `/api/info` (enforced in app mode only; pass-through otherwise, `app.py:59-75`) |
| Called by | Flask route dispatch; remote polling requests this path (`app.py:108-110`, `app.py:393-394`). |
| Calls | `collector.get_static_info`, `_encrypt`, `Response`, `jsonify` (`app.py:111-117`). |
| Inputs | Query argument `encrypted` and `request.remote_addr` (`app.py:113-116`). |

**Steps**

1. Collect static information before testing access (`app.py:111-113`).
2. A truthy `encrypted` argument returns encrypted bytes with octet-stream MIME; otherwise non-loopback addresses receive a 403 error and `127.0.0.1` gets JSON (`app.py:113-117`).

**Pseudo-code**

```text
data = collector.get_static_info()
if encrypted: return octet_stream(_encrypt(data))
elif remote_addr != "127.0.0.1": return {"error": "Access forbidden"}, 403
return jsonify(data)
```

**Branches and errors**

| Line | Branch | When | What happens |
| --- | --- | --- | --- |
| `app.py:113` | if | `encrypted` query value is truthy | Returns encrypted octet stream (`app.py:113-114`). |
| `app.py:115` | elif | Not encrypted and address is not `127.0.0.1` | Returns JSON error and 403 (`app.py:115-116`). |

**Output and errors**: Returns collected info or the specified 403; collection/encryption errors are uncaught here (`app.py:111-117`).

### `get_status`

Source: `app.py:120-129` <!-- code: 6c8f4b17aee6 -->

| | |
| --- | --- |
| Kind | Login-decorated HTTP route `/api/status` (enforced in app mode only; pass-through otherwise, `app.py:59-75`) |
| Called by | Flask route dispatch; remote polling requests this path (`app.py:120-122`, `app.py:388-390`). |
| Calls | `collector.get_status`, `_encrypt`, `Response`, `jsonify` (`app.py:123-129`). |
| Inputs | Query argument `encrypted` and `request.remote_addr` (`app.py:125-128`). |

**Steps**

1. Collect basic status before testing access (`app.py:123-125`).
2. Return encrypted octet stream when requested; otherwise reject addresses other than `127.0.0.1` with 403, or return JSON (`app.py:125-129`).

**Pseudo-code**

```text
data = collector.get_status()
if encrypted: return octet_stream(_encrypt(data))
elif remote_addr != "127.0.0.1": return {"error": "Access forbidden"}, 403
return jsonify(data)
```

**Branches and errors**

| Line | Branch | When | What happens |
| --- | --- | --- | --- |
| `app.py:125` | if | `encrypted` query value is truthy | Returns encrypted octet stream (`app.py:125-126`). |
| `app.py:127` | elif | Not encrypted and address is not `127.0.0.1` | Returns JSON error and 403 (`app.py:127-128`). |

**Output and errors**: Returns status or the specified 403; collection/encryption errors are uncaught here (`app.py:123-129`).

### `get_full_status`

Source: `app.py:132-141` <!-- code: 09316e472a15 -->

| | |
| --- | --- |
| Kind | Login-decorated HTTP route `/api/full_status` (enforced in app mode only; pass-through otherwise, `app.py:59-75`) |
| Called by | Flask route dispatch; remote polling requests this path (`app.py:132-134`, `app.py:380-381`). |
| Calls | `collector.get_full_status`, `_encrypt`, `Response`, `jsonify` (`app.py:135-141`). |
| Inputs | Query argument `encrypted` and `request.remote_addr` (`app.py:137-140`). |

**Steps**

1. Collect full status before testing access (`app.py:135-137`).
2. Return encrypted octet stream when requested; otherwise reject addresses other than `127.0.0.1` with 403, or return JSON (`app.py:137-141`).

**Pseudo-code**

```text
data = collector.get_full_status()
if encrypted: return octet_stream(_encrypt(data))
elif remote_addr != "127.0.0.1": return {"error": "Access forbidden"}, 403
return jsonify(data)
```

**Branches and errors**

| Line | Branch | When | What happens |
| --- | --- | --- | --- |
| `app.py:137` | if | `encrypted` query value is truthy | Returns encrypted octet stream (`app.py:137-138`). |
| `app.py:139` | elif | Not encrypted and address is not `127.0.0.1` | Returns JSON error and 403 (`app.py:139-140`). |

**Output and errors**: Returns full status or the specified 403; collection/encryption errors are uncaught here (`app.py:135-141`).

### `check_update`

Source: `app.py:144-154` <!-- code: 14279f4a4033 -->

| | |
| --- | --- |
| Kind | Login-decorated HTTP route `/api/check_update` (enforced in app mode only; pass-through otherwise, `app.py:59-75`) |
| Called by | Flask route dispatch (`app.py:144-146`). |
| Calls | `_check_update`, logger, `jsonify` (`app.py:147-154`). |
| Inputs | No explicit arguments (`app.py:146`). |

**Steps**

1. Log start, fetch latest, repository and runtime labels, and return them in JSON (`app.py:147-150`).
2. On `Exception`, log its string and return it in JSON with status 500 (`app.py:151-154`).

**Pseudo-code**

```text
log start
Attempt _check_update
On success, return latest, repository and runtime labels as JSON
On Exception, log its string and return JSON error with status 500
```

**Branches and errors**

| Line | Branch | When | What happens |
| --- | --- | --- | --- |
| `app.py:151` | except | An `Exception` occurs in the try block | Log and return its string with 500 (`app.py:151-154`). |

**Output and side effects**: Returns labels or error JSON and writes log messages (`app.py:147-154`).

### `self_update`

Source: `app.py:157-174` <!-- code: 48f963a3fb3d -->

| | |
| --- | --- |
| Kind | Login-decorated HTTP route `/api/self_update` (enforced in app mode only; pass-through otherwise, `app.py:59-75`) |
| Called by | Flask route dispatch; `socket_update` requests the path on a remote host (`app.py:157-159`, `app.py:274-275`). |
| Calls | `_check_update`, optionally `repository.pull`, `socket_io.start_background_task` with `_restart`, logger, `jsonify` (`app.py:160-174`). |
| Inputs | Labels returned by `_check_update` (`app.py:162`). |

**Steps**

1. Log start and check labels; if runtime equals latest, return success with `already_latest` and the label (`app.py:160-165`).
2. Otherwise pull when repository label differs, and schedule `_restart` (`app.py:166-168`).
3. Convert any `Exception` from the try block into logged error JSON and 500; otherwise log success and return the original three labels (`app.py:169-174`).

**Pseudo-code**

```text
try:
    latest, repo, runtime = _check_update()
    if runtime == latest: return success, already_latest, label=latest
    if repo != latest: repository.pull()
    schedule _restart
except Exception as e: log e; return error=str(e), 500
return success, repo, runtime, latest
```

**Branches and errors**

| Line | Branch | When | What happens |
| --- | --- | --- | --- |
| `app.py:163` | if | Runtime label equals latest | Return `already_latest` without pulling or scheduling (`app.py:163-165`). |
| `app.py:166` | if | Repository label differs from latest | Pull (`app.py:166-167`). |
| `app.py:169` | except | `Exception` in try block | Log and return error JSON, 500 (`app.py:169-172`). |

**Output and side effects**: May pull and schedule a restart; returned labels are those read before the pull (`app.py:162-168`, `app.py:173-174`).

### `self_restart`

Source: `app.py:177-181` <!-- code: e16cd523db27 -->

| | |
| --- | --- |
| Kind | HTTP route `/api/self_restart`, without `requires_login` in its declaration (`app.py:177-178`). |
| Called by | Flask route dispatch (`app.py:177-178`). |
| Calls | Logger and `socket_io.start_background_task` with `_restart` (`app.py:179-180`). |
| Inputs | No explicit arguments (`app.py:178`). |

**Steps**

1. Log start, schedule `_restart`, and return `success=True` as JSON (`app.py:179-181`).

**Pseudo-code**

```text
log start; schedule _restart; return JSON success=true
```

**Output and errors**: Returns success after scheduling, not after restart completion; scheduling errors are not caught here (`app.py:179-181`).

### `socket_connect`

Source: `app.py:184-221` <!-- code: 84ee7322ec2f -->

| | |
| --- | --- |
| Kind | Socket.IO `connect` handler |
| Called by | Socket.IO event dispatch (`app.py:184-185`). |
| Calls | `oauth.get_user`, `user.to_dict`, `collector.get_static_info`, `socket.gethostbyaddr`, socket emits and background-task scheduling (`app.py:187-221`). |
| Inputs | Current socket `request`, configured proxy/mode, OAuth and shared clients/worker state (`app.py:187-216`). |

**Steps**

1. Resolve the optional OAuth user; return `False` on `oauth.OAuthError` (`app.py:186-189`).
2. Under `clients_lock`, select real-IP header when behind a proxy, falling back only when it is `None`; store SID suffix, address, empty hostname, optional user dictionary and user agent in `clients`, and log (`app.py:191-209`).
3. Under `worker_thread_lock`, start `_status_worker` if no worker is recorded (`app.py:210-212`).
4. Emit `host_info` in app mode or collector static info otherwise; attempt reverse DNS, ignore `socket.herror`, then broadcast `clients` (`app.py:213-221`).

**Pseudo-code**

```text
try: user = oauth.get_user() if oauth exists else None
except oauth.OAuthError: return False
with clients_lock:
    address = proxy real-IP header if behind_proxy else None
    if address is None: address = remote_addr
    clients[sid] = {short_id, address, hostname: None, user: user.to_dict() if user else None, user_agent}
    log; with worker_thread_lock: if worker_thread is None: start _status_worker
emit info = host_info if app mode else collector.get_static_info()
try: client.hostname = reverse_dns(address)
except socket.herror: pass
broadcast clients
```

**Branches and errors**

| Line | Branch | When | What happens |
| --- | --- | --- | --- |
| `app.py:187` | conditional expression | OAuth is `None` | Uses no user; otherwise calls `get_user`. |
| `app.py:188` | except | `oauth.OAuthError` | Returns `False` (`app.py:188-189`). |
| `app.py:195` | if | Configured behind proxy | Reads `HTTP_X_REAL_IP` (`app.py:195-196`). |
| `app.py:197` | if | Address remains `None` | Uses `request.remote_addr` (`app.py:197-198`). |
| `app.py:204` | conditional expression | User is truthy | Stores `user.to_dict()`; otherwise `None`. |
| `app.py:211` | if | Worker is `None` | Schedules worker and stores handle (`app.py:211-212`). |
| `app.py:213` | if/else | Mode is `app` | Emits cached host info; otherwise local static info (`app.py:213-216`). |
| `app.py:219` | except | Reverse lookup raises `socket.herror` | Ignore it (`app.py:219-220`). |

**Output and side effects**: May reject connection, otherwise adds client, may start worker, emits info and clients; errors other than the two handled cases are not caught here (`app.py:186-221`).

### `socket_disconnect`

Source: `app.py:224-232` <!-- code: b4bd3f12cd7e -->

| | |
| --- | --- |
| Kind | Socket.IO `disconnect` handler |
| Called by | Socket.IO event dispatch (`app.py:224-225`). |
| Calls | Socket broadcast and logger (`app.py:231-232`). |
| Inputs | Current SID and shared `clients` (`app.py:226-230`). |

**Steps**

1. Under `clients_lock`, remove the SID if present, broadcast remaining clients only if nonempty, and log SID and count (`app.py:226-232`).

**Pseudo-code**

```text
with clients_lock:
    if sid in clients: delete clients[sid]
    if clients: broadcast clients
    log sid and count
```

**Branches and errors**

| Line | Branch | When | What happens |
| --- | --- | --- | --- |
| `app.py:228` | if | SID is present | Deletes it (`app.py:228-229`). |
| `app.py:230` | if | Clients remain | Broadcasts the dictionary (`app.py:230-231`). |

**Output and errors**: Mutates `clients`; exceptions are not caught in this handler (`app.py:226-232`).

### `socket_enable_full_status`

Source: `app.py:235-244` <!-- code: a78305114ed5 -->

| | |
| --- | --- |
| Kind | Socket.IO `enable_full_status` handler |
| Called by | Socket.IO event dispatch (`app.py:235-236`). |
| Calls | `join_room`, room manager and logger (`app.py:237-244`). |
| Inputs | `host` supplied in the event; mode and current SID (`app.py:236-240`). |

**Steps**

1. In app mode join the supplied host room and log its subscriber count; otherwise join `local` and log that count (`app.py:237-244`).

**Pseudo-code**

```text
if app mode:
    room = host
else:
    room = "local"
join_room(room)
log len(rooms["/"].get(room) or ())
```

**Branches and errors**

| Line | Branch | When | What happens |
| --- | --- | --- | --- |
| `app.py:237` | if/else | Mode is `app` | Join host room; otherwise join `local` (`app.py:237-244`). |

**Output and errors**: Changes room membership; room-manager or join errors are not caught here (`app.py:237-244`).

### `socket_disable_full_status`

Source: `app.py:247-258` <!-- code: 3866018a34eb -->

| | |
| --- | --- |
| Kind | Socket.IO `disable_full_status` handler |
| Called by | Socket.IO event dispatch (`app.py:247-248`). |
| Calls | `leave_room`, room manager and logger (`app.py:249-258`). |
| Inputs | `host` supplied in the event; mode and current SID (`app.py:248-253`). |

**Steps**

1. In app mode leave the supplied host room and log its remaining subscriber count; otherwise leave `local` and log that count (`app.py:249-258`).

**Pseudo-code**

```text
if app mode:
    room = host
else:
    room = "local"
leave_room(room)
log len(rooms["/"].get(room) or ())
```

**Branches and errors**

| Line | Branch | When | What happens |
| --- | --- | --- | --- |
| `app.py:249` | if/else | Mode is `app` | Leave host room; otherwise leave `local` (`app.py:249-258`). |

**Output and errors**: Changes room membership; room-manager or leave errors are not caught here (`app.py:249-258`).

### `socket_update`

Source: `app.py:261-308` <!-- code: 50664929d2db -->

| | |
| --- | --- |
| Kind | Socket.IO `update` handler |
| Called by | Socket.IO event dispatch (`app.py:261-262`). |
| Calls | `_get_remote_data`, `time.sleep`, socket `emit`, logger (`app.py:263-308`). |
| Inputs | `host_id`; configured host groups and interval; shared `host_info` (`app.py:262-285`). |

**Steps**

1. Reject non-app mode with an error log and no result event; find the first host with matching `name` across configured groups (`app.py:263-274`).
2. For a found host, request `/api/self_update` without encrypted decoding using `(0.2, 30)` timeout; emit the result immediately on failure or `already_latest` (`app.py:274-278`, `app.py:307-308`).
3. For other successes, remove cached info if present, then up to five times sleep the configured interval and examine refreshed info. Skip missing/error entries, discard entries with a mismatched package label, and stop on a match (`app.py:279-295`).
4. Emit the original result on a match; otherwise emit a `restart_daemon` error. A missing host produces no event in this body (`app.py:274-308`).

**Pseudo-code**

```text
if mode != app: log error; return
find first host with name == host_id across host_groups
if host:
    result = remote(host, "/api/self_update", (0.2, 30), encrypted=False)
    if not result.success or result.already_latest: emit result
    else:
        updated = False; remove cached host info if present
        repeat 5 times:
            sleep interval; info = host_info.get(host_id)
            if info is None or has error: continue
            if info.package.label != result.latest_label: delete host_info[host_id]
            else: updated = True; break
        emit result if updated else restart_daemon error
```

**Branches and errors**

| Line | Branch | When | What happens |
| --- | --- | --- | --- |
| `app.py:263` | if | Mode is not `app` | Log error and return (`app.py:263-265`). |
| `app.py:267` | for | Each host group | Search its hosts (`app.py:267-268`). |
| `app.py:268` | for | Each host in group | Compare name (`app.py:268-269`). |
| `app.py:269` | if | Name matches `host_id` | Save host and break inner loop (`app.py:269-271`). |
| `app.py:272` | if | A host was found | Break outer loop (`app.py:272-273`). |
| `app.py:274` | if | Host was found | Request update; otherwise no event (`app.py:274-275`). |
| `app.py:276` | if/else | Result has truthy `success` | Handle successful update; otherwise emit result (`app.py:276-278`, `app.py:307-308`). |
| `app.py:277` | if/else | Result has truthy `already_latest` | Emit immediately; otherwise wait for refresh (`app.py:277-280`). |
| `app.py:281` | if | Host info cached | Delete to force refresh (`app.py:281-282`). |
| `app.py:283` | for | Each of five attempts | Sleep and examine cached info (`app.py:283-285`). |
| `app.py:286` | if | Info is `None` | Continue (`app.py:286-287`). |
| `app.py:288` | if | Info contains `error` | Continue (`app.py:288-289`). |
| `app.py:291` | if/else | Package label differs from latest | Delete cache; otherwise mark updated and break (`app.py:291-295`). |
| `app.py:296` | if/else | Updated | Emit result; otherwise emit `restart_daemon` error (`app.py:296-305`). |

**Output and errors**: Emits `update_result` when a host is found; malformed results, absent package keys and other exceptions are not caught by this handler (`app.py:274-308`).

### `gen_sec_secret`

Source: `app.py:311-317` <!-- code: 76e8011408a9 -->

| | |
| --- | --- |
| Kind | Flask CLI command `gen_sec_secret` |
| Called by | Flask CLI command dispatch (`app.py:311-312`). |
| Calls | `secrets.token_bytes`, URL-safe base64 encoding, `print` (`app.py:314-317`). |
| Inputs | No explicit arguments (`app.py:312`). |

**Steps**

1. Generate 32 random bytes, encode them with URL-safe base64 and print the decoded string (`app.py:314-317`).

**Pseudo-code**

```text
print(urlsafe_b64encode(secrets.token_bytes(32)).decode())
```

**Output and errors**: Prints a generated secret; errors are not caught here (`app.py:314-317`).

### `_check_update`

Source: `app.py:320-325` <!-- code: 88b00536a459 -->

| | |
| --- | --- |
| Kind | Update helper |
| Called by | `check_update` and `self_update` (`app.py:149`, `app.py:162`). |
| Calls | `repository.fetch`, `collector.get_static_info` (`app.py:321-324`). |
| Inputs | Fetch result keys `head` and `fetch_head`, and static package `label` (`app.py:321-324`). |

**Steps**

1. Fetch labels, read repository head and fetch head, and read runtime package label (`app.py:321-324`).
2. Return `(latest_label, repo_label, runtime_label)` in that order (`app.py:325`).

**Pseudo-code**

```text
labels = repository.fetch()
return labels.fetch_head, labels.head, collector.get_static_info().package.label
```

**Output and errors**: Returns a three-tuple; fetch, collection and missing-key errors propagate (`app.py:321-325`).

### `_restart`

Source: `app.py:328-331` <!-- code: 6268a8cb6189 -->

| | |
| --- | --- |
| Kind | Background restart task |
| Called by | Scheduled by `self_update` and `self_restart` (`app.py:168`, `app.py:180`). |
| Calls | `time.sleep`, logger, `requests.get` (`app.py:329-331`). |
| Inputs | Manager `host` and `port` from configuration (`app.py:331`). |

**Steps**

1. Sleep one second, log, then issue HTTP GET to the configured manager's `/restart` (`app.py:329-331`).

**Pseudo-code**

```text
sleep 1; log; requests.get("http://{manager.host}:{manager.port}/restart")
```

**Output and errors**: Does not inspect the response or specify a timeout; request failures are not caught here (`app.py:328-331`).

### `_status_worker`

Source: `app.py:334-362` <!-- code: 3f49189cd61f -->

| | |
| --- | --- |
| Kind | Socket.IO background worker |
| Called by | Scheduled from `socket_connect` when `worker_thread` is `None` (`app.py:210-212`). |
| Calls | `_collect_remote_status`, `collector.get_full_status` (`app.py:350`), `collector.get_status` (`app.py:354`), socket emits/sleep and logger (`app.py:336-362`). |
| Inputs | `clients`, configured mode and interval, room membership (`app.py:337-349`). |

**Steps**

1. Log start; derive app mode, request timeout `(0.2, interval)`, batch timeout `min(0.2, interval)`, and an empty retry map (`app.py:335-342`).
2. While clients exist, collect remote status in app mode; otherwise emit local full status split into basic broadcast and full `local` room if subscribed, or basic status alone (`app.py:343-354`).
3. Sleep the unused portion of the interval or warn if elapsed time is not less; once the loop ends, clear the worker handle under its lock and log termination (`app.py:355-362`).

**Pseudo-code**

```text
interval = config.monitor.interval; app_mode = mode == app
request_timeout = (0.2, interval); batch_timeout = min(0.2, interval); retry = {}
while clients:
    start = now()
    if app_mode: collect_remote_status(retry, request_timeout, batch_timeout)
    elif rooms and rooms.get("local"):
        full = collector.get_full_status(); broadcast full.basic; emit full.full to local
    else: broadcast collector.get_status()
    elapsed = now() - start
    if elapsed < interval: socket_sleep(interval - elapsed)
    else: warn
with worker_thread_lock: worker_thread = None
log termination
```

**Branches and errors**

| Line | Branch | When | What happens |
| --- | --- | --- | --- |
| `app.py:343` | while | `clients` is nonempty | Execute another status iteration. |
| `app.py:345` | if/else | App mode | Collect remote status; otherwise handle local rooms (`app.py:345-349`). |
| `app.py:349` | if/else | Local room has subscribers | Collect full and emit both portions; otherwise collect basic (`app.py:349-354`). |
| `app.py:356` | if/else | Elapsed less than interval | Sleep remainder; otherwise warn (`app.py:356-359`). |

**Output and errors**: Emits events, updates shared worker handle on normal termination; exceptions are not caught or cleared in a `finally` block (`app.py:343-362`).

### `_collect_remote_status`

Source: `app.py:365-430` <!-- code: 724f4022ebd4 -->

| | |
| --- | --- |
| Kind | Remote status collection and batching helper |
| Called by | `_status_worker` in app mode (`app.py:345-346`). |
| Calls | `_get_remote_data`, socket emits, time functions (`app.py:369-430`). |
| Inputs | Mutable `host_retry`, request timeout, batch timeout; host groups, rooms and `host_info` (`app.py:365-375`). |

**Steps**

1. Create info, basic status and full status maps, snapshot room mapping and start the batch timer (`app.py:366-371`).
2. Iterate configured groups and hosts; fetch only if no retry entry exists or `wait_remain <= 0`. A subscribed host gets full status split into `basic` and `full`, or its error copied to both maps; other hosts get basic status (`app.py:372-390`).
3. Fetch info when status is an error, cached info is missing, or cached info has an error; update both outgoing info map and `host_info` (`app.py:391-396`).
4. For status or freshly fetched info errors, create a retry with wait 1 or double existing wait capped at 20; otherwise remove an existing retry. Decrement any remaining retry counter, including one just set (`app.py:397-411`).
5. After each host, if batch time exceeds the limit, emit nonempty info and status maps and each full status to its host room, clear the maps and restart the timer. Flush remaining maps after iteration (`app.py:412-430`).

**Pseudo-code**

```text
status_map = {}; full_status_map = {}; info_map = {}
rooms = rooms_for_namespace; batch_start = now()
for group in host_groups:
    for host in group.hosts:
        name = host.name; retry = host_retry.get(name)
        if retry is None or retry.wait_remain <= 0:
            if rooms is not None and rooms.get(name):
                status = remote(host, full_status, request_timeout, encrypted=True)
                if error in status: status_map[name] = status; full_status_map[name] = status
                else: status_map[name] = status.basic; full_status_map[name] = status.full
            else:
                status = remote(host, status, request_timeout, encrypted=True); status_map[name] = status
            info = {}; existing = host_info.get(name)
            if status has error or existing is None or existing has error:
                info = remote(host, info, request_timeout, encrypted=True)
                info_map[name] = info; host_info[name] = info
            if status has error or info has error:
                if retry exists: retry.wait = min(20, retry.wait * 2); retry.wait_remain = retry.wait
                else: host_retry[name] = retry = {wait: 1, wait_remain: 1}
            else if retry exists: delete host_retry[name]; retry = None
        if retry exists: retry.wait_remain -= 1
        if now() - batch_start > batch_timeout:
            emit nonempty info and status; emit each full status to its host room
            clear all maps; batch_start = now()
emit nonempty remaining info and status; emit each remaining full status to its host room
```

**Branches and errors**

| Line | Branch | When | What happens |
| --- | --- | --- | --- |
| `app.py:372` | for | Each configured group | Iterate its hosts (`app.py:372-373`). |
| `app.py:373` | for | Each host | Read its name and retry entry (`app.py:373-375`). |
| `app.py:376` | if | No retry or wait remaining is nonpositive | Fetch status and possibly info; otherwise skip fetch (`app.py:376-377`). |
| `app.py:378` | if | Room exists and contains host | Set full-status fetch flag (`app.py:378-379`). |
| `app.py:380` | if/else | Full-status flag set | Fetch full status; otherwise fetch basic (`app.py:380-381`, `app.py:388-390`). |
| `app.py:382` | if/else | Full-status response contains `error` | Copy error to both maps; otherwise split `basic` and `full` (`app.py:382-387`). |
| `app.py:393` | if | Status error, missing cached info, or cached info error | Fetch info and replace cache (`app.py:393-396`). |
| `app.py:397` | if/else | Status or newly fetched info contains `error` | Update retry; otherwise potentially clear it (`app.py:397-407`). |
| `app.py:398` | if/else | Retry already exists | Double capped wait and reset remaining; otherwise create wait 1 (`app.py:398-405`). |
| `app.py:407` | if | Successful fetch and retry exists | Delete retry and set local variable to `None` (`app.py:407-409`). |
| `app.py:410` | if | Retry remains | Decrement remaining (`app.py:410-411`). |
| `app.py:412` | if | Elapsed batch time exceeds timeout | Flush and clear maps, reset timer (`app.py:412-422`). |
| `app.py:413` | if | Info map nonempty | Emit info (`app.py:413-414`). |
| `app.py:415` | if | Status map nonempty | Emit status (`app.py:415-416`). |
| `app.py:417` | for | Each full-status map item | Emit to matching host room (`app.py:417-418`). |
| `app.py:425` | if | Remaining info map nonempty | Emit info (`app.py:425-426`). |
| `app.py:427` | if | Remaining status map nonempty | Emit status (`app.py:427-428`). |
| `app.py:429` | for | Each remaining full-status item | Emit to matching host room (`app.py:429-430`). |

**Output and errors**: Mutates `host_retry` and `host_info` and emits batches. Error dictionaries affect retry as described; missing expected response keys and other exceptions are not caught here (`app.py:382-411`).

### `_get_remote_data`

Source: `app.py:433-483` <!-- code: 8b02ad68ddc9 -->

| | |
| --- | --- |
| Kind | Remote HTTP request and decoding helper |
| Called by | `socket_update` requests an update (`app.py:275`); `_collect_remote_status` requests full status, basic status and info (`app.py:381`, `app.py:389`, `app.py:394`). |
| Calls | `session.get`, `_decrypt`, `json.loads` (`app.py:442`, `app.py:464-466`). |
| Inputs | Host configuration, path, requests timeout and encrypted flag (`app.py:433-442`). |

**Steps**

1. Select the truthy `api_address` or `address`, and the truthy `api_port`, `port`, or server port; construct an HTTP URL and append `?encrypted=1` if requested (`app.py:434-441`).
2. Call `session.get` with the supplied timeout. On any exception return a `remote_connection` error with its text (`app.py:442-450`).
3. If there is a response with status other than 200, return a `remote_status_request` error containing the status. For status 200, decrypt encrypted content or decode and parse JSON (`app.py:451-466`).
4. Convert `InvalidToken` to `remote_status_decryption`, and other decoding errors to `remote_status_parsing`, both with exception text; return the data (`app.py:467-483`).

**Pseudo-code**

```text
address = host.api_address or host.address
port = host.api_port or host.port or config.server.port
response = None; data = None
try:
    url = HTTP address, port and path
    if encrypted: append encrypted query
    response = session.get(url, timeout)
except Exception as e:
    data = remote_connection error with str(e)
if response is not None:
    if response.status_code != 200: data = remote_status_request error
    else:
        try:
            if encrypted: data = _decrypt(response.content)
            else: data = json.loads(response.content.decode())
        except InvalidToken as e: data = remote_status_decryption error
        except Exception as e: data = remote_status_parsing error
return data
```

**Branches and errors**

| Line | Branch | When | What happens |
| --- | --- | --- | --- |
| `app.py:440` | if | Encryption requested | Append the encrypted query parameter (`app.py:440-441`). |
| `app.py:443` | except | Request or URL construction raises | Set a `remote_connection` error (`app.py:443-450`). |
| `app.py:451` | if | Response exists | Inspect its status; otherwise return current data (`app.py:451-452`, `app.py:483`). |
| `app.py:452` | if/else | Status is not 200 | Set `remote_status_request`; otherwise parse content (`app.py:452-461`). |
| `app.py:463` | if/else | Encryption requested | Decrypt content; otherwise decode and parse JSON (`app.py:463-466`). |
| `app.py:467` | except | Decryption raises `InvalidToken` | Set a `remote_status_decryption` error (`app.py:467-474`). |
| `app.py:475` | except | Another decoding exception occurs | Set a `remote_status_parsing` error (`app.py:475-482`). |

**Output and side effects**: Returns parsed remote data or an error dictionary and makes an HTTP request (`app.py:439-483`). Host selection errors before the try block are not caught by this function (`app.py:434-439`).

## Module-level code

At import, the module reads `config.json` from the working directory or prints a message and exits; it constructs Flask and Socket.IO, configures optional cookie settings, initializes a requests session, locks and shared maps, and builds Fernet with a fallback key conversion on `ValueError` (`app.py:19-56`). Socket.IO is configured with `cors_allowed_origins='*'` (`app.py:41`). In app mode it initializes OAuth; otherwise the pass-through login decorator is selected (`app.py:67-75`). Route, socket and CLI decorators register the shown handlers (`app.py:90-181`, `app.py:184-312`). It invokes `collector.init()` on load; when executed as main it runs Socket.IO and calls `collector.clean_up()` in `finally` (`app.py:486-492`).

## Surprises

* The restart route has no `requires_login` decorator in its declaration, unlike the neighboring update route (`app.py:157-158`, `app.py:177-181`).
* The data routes collect data before deciding whether an unencrypted non-loopback request is forbidden (`app.py:110-117`, `app.py:122-129`, `app.py:134-141`).
* A newly established retry starts at one and is decremented in the same pass; the next pass can fetch again when the counter is zero (`app.py:397-411`).

<!-- cites app.py@5affa67a1401b461ab9e91048648ea5414a5bbed -->
