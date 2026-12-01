---
id: lld/manager/manager
kind: module
component: manager
source: manager.py
summary: Hosts manager routes and restarts the monitor process.
reads: [file:config.json]
exposes: [route:GET /, route:GET /restart]
---
# manager

Source file: `manager.py`

| | |
| --- | --- |
| Component | manager |
| Lines | 57 |
| Role | Serve a status page and restart the monitor (`manager.py:15-50`). |
| Imports that matter | Flask and jsonify, subprocess, sys, threading and json (`manager.py:1-6`). |
| Module-level state | `app`, `config`, `process` and `process_lock` (`manager.py:8-12`). |

## Summary

The module loads `config.json`, registers two Flask routes and manages a child process in self mode (`manager.py:8-15`, `manager.py:29-54`). Its [endpoint cards](../api/manager/routes.md) describe the HTTP interface.

## Index

| Symbol | Kind | Lines | Card |
| --- | --- | --- | --- |
| `get_index` | function | `manager.py:15-26` | [card](#get_index) |
| `restart` | function | `manager.py:29-42` | [card](#restart) |
| `_restart` | function | `manager.py:45-50` | [card](#_restart) |

## Call graph

The graph shows calls between functions defined in this module.

```mermaid
flowchart LR
  index["get_index"]
  restart["restart"]
  child["manager._restart"]
  restart -->|"self mode"| child
```

## Functions and methods

### `get_index`
Source: `manager.py:15-26` <!-- code: 4fab182b62fc -->

| | |
| --- | --- |
| Called by | Flask route registration for `GET /` (`manager.py:15-16`). |
| Calls | `str` for the process PID (`manager.py:20`). |
| Inputs | Reads global configuration and process state (`manager.py:17-24`). |

**Steps**

1. Read the manager mode and format it as `mode=<mode>`; append the process PID only in self mode when `process` is not `None` (`manager.py:17-20`).
2. Read the server host; replace `0.0.0.0` with `localhost` and construct an HTTP address using the configured port (`manager.py:21-24`).
3. Return HTML containing the mode information and a link whose target and text are the address (`manager.py:25-26`).

**Pseudo-code**

```text
info = formatted manager mode
if mode is self and process is not None: append process PID
host = configured server host, replacing 0.0.0.0 with localhost
return HTML with info and HTTP link using host and server port
```

**Branches and errors**

| Line | Branch | When | What happens |
| --- | --- | --- | --- |
| `manager.py:19` | if | Self mode and process is not `None` | Append PID; otherwise leave info unchanged. |
| `manager.py:22` | if | Host equals `0.0.0.0` | Use `localhost`; otherwise retain the host. |

**Output and side effects**: Returns an HTML string (`manager.py:24-26`).

### `restart`
Source: `manager.py:29-42` <!-- code: 8ab21786ed36 -->

| | |
| --- | --- |
| Called by | Flask route registration for `GET /restart` (`manager.py:29-30`); `app._restart` sends a request to this path (`app.py:328-331`). |
| Calls | `_restart`, `subprocess.run`, `RuntimeError`, `jsonify`, `str` (`manager.py:34-42`). |
| Inputs | Reads `config['manager']['mode']` (`manager.py:31-32`). |

**Steps**

1. Read manager mode before entering the try block (`manager.py:31-33`).
2. In self mode call `_restart`; in supervisor mode run `supervisorctl restart smonitor` with `check=True` and piped stdout (`manager.py:34-37`).
3. For any other mode raise `RuntimeError`; catch `Exception` from the try block and return a tuple containing `500` first and a JSON error response second (`manager.py:38-41`).
4. If the try block succeeds, return JSON with `success=True` (`manager.py:42`).

**Pseudo-code**

```text
mode = manager configuration mode
try:
    if self: restart child process
    elif supervisor: run supervisorctl restart smonitor, checking result
    else: raise unsupported mode RuntimeError
except Exception as e: return (500, JSON error string)
return JSON success true
```

**Branches and errors**

| Line | Branch | When | What happens |
| --- | --- | --- | --- |
| `manager.py:34` | if | Mode is `self` | Call `_restart`; otherwise test supervisor mode. |
| `manager.py:36` | elif | Mode is `supervisor` | Run supervisorctl; otherwise raise unsupported mode. |
| `manager.py:39` | raise | Mode is neither supported value | Raise `RuntimeError` with the mode. |
| `manager.py:40` | except | An `Exception` occurs inside the try | Return the error tuple. |

**Output and side effects**: Initiates a restart and returns JSON on success; returns the reversed error tuple on caught exceptions (`manager.py:34-42`). Configuration lookup errors before the try are not caught by this handler (`manager.py:31-33`).

### `_restart`
Source: `manager.py:45-50` <!-- code: 08feb0d34ded -->

| | |
| --- | --- |
| Called by | `restart` in self mode (`manager.py:34-35`); module-level self-mode initialization (`manager.py:53-54`). |
| Calls | `process.kill`, `subprocess.Popen` (`manager.py:48-50`). |
| Inputs | Global `process`, `process_lock` and `sys.executable` (`manager.py:46-50`). |

**Steps**

1. Acquire `process_lock`; if the current process is truthy, call its `kill` method (`manager.py:46-49`).
2. Start `[sys.executable, 'app.py']` with `subprocess.Popen` and store the returned process globally (`manager.py:50`).

**Pseudo-code**

```text
with process_lock:
    if process: kill process
    process = Popen current Python executable and app.py
```

**Branches and errors**

| Line | Branch | When | What happens |
| --- | --- | --- | --- |
| `manager.py:48` | if | Existing process is truthy | Kill it before spawning; otherwise spawn directly. |

**Output and side effects**: Replaces global `process`; subprocess errors propagate to the caller (`manager.py:45-50`).

## Module-level code

At import, the module constructs a Flask app, loads `config.json`, initializes a process reference and lock, and invokes `_restart` if the configured manager mode is `self` (`manager.py:8-12`, `manager.py:53-54`). When run as the main module, it starts Flask with configured manager host and port (`manager.py:56-57`).

## Surprises

The exception handler returns `(500, jsonify(...))`, rather than the response followed by status (`manager.py:40-41`); the actual framework handling is dependent on Flask's tuple interpretation (assumed: Flask response conversion).

<!-- cites app.py@5affa67a1401b461ab9e91048648ea5414a5bbed -->

<!-- cites manager.py@7347ce3df1490ae0cbd23ab9eee90612272f7fed -->
