---
id: lld/monitor-app/loggers
kind: module
component: monitor-app
source: loggers.py
summary: Configures logging and returns named loggers.
---
# loggers

Source file: `loggers.py`

| | |
| --- | --- |
| Component | monitor-app |
| Lines | 10 (`loggers.py:1-10`) |
| Role | Configure logging and provide a named logger (`loggers.py:3-10`). |
| Imports | Python `logging` (`loggers.py:1`). |
| Module-level state | `muted_loggers` names three loggers (`loggers.py:4-6`). |

## Summary

Importing the module configures the logging format and level, then sets three named loggers to warning level (`loggers.py:3-6`). `app` and `collector` request their module logger through `get_logger` (`app.py:19`, `collector.py:14`).

## Index

| Symbol | Kind | Lines | Card |
| --- | --- | --- | --- |
| `get_logger` | function | 9-10 | [card](#get_logger) |

## Call graph

The function delegates to the logging library (`loggers.py:9-10`).

```mermaid
flowchart LR
  get["get_logger"]
  logging["logging.getLogger"]
  get -->|"gets logger"| logging
```

## Functions and methods

### `get_logger`

Source: `loggers.py:9-10` <!-- code: 92208352f5d8 -->

| | |
| --- | --- |
| Called by | `app` and `collector` at module level (`app.py:19`, `collector.py:14`). |
| Calls | `logging.getLogger` (`loggers.py:10`). |
| Inputs | Optional `name: str`, default `None` (`loggers.py:9`). |

**Steps**

1. Return `logging.getLogger(name)` (`loggers.py:10`).

**Pseudo-code**

```text
accept name, default None
look up logger by name
return the logger
```

**Output and errors**: Returns the library's logger; no exceptions are handled in this function (`loggers.py:9-10`).

## Module-level code

Calls `logging.basicConfig` with INFO level and a timestamp, level, module and message format, then sets `engineio`, `socketio`, and `geventwebsocket.handler` to WARNING (`loggers.py:3-6`).

## Surprises

The setup runs at import time (`loggers.py:3-6`).

<!-- cites app.py@5affa67a1401b461ab9e91048648ea5414a5bbed -->

<!-- cites collector.py@514f64300dad6e4590f02b7fe62df6de66da6cb1 -->

<!-- cites loggers.py@dbf7ff188e1d5df0aaa9e3220f979dfa63e1a687 -->
