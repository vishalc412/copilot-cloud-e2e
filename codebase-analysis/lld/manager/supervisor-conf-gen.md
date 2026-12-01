---
id: lld/manager/supervisor-conf-gen
kind: module
component: manager
source: supervisor-conf-gen.py
summary: Generates Supervisor configuration for the monitor and manager.
writes: [file:supervisor-conf/smonitor.conf, file:supervisor-conf/smonitor-manager.conf]
---
# supervisor-conf-gen

Source file: `supervisor-conf-gen.py`

| | |
| --- | --- |
| Component | manager |
| Lines | 42 |
| Role | Generate two Supervisor program configuration files (`supervisor-conf-gen.py:6-42`). |
| Imports that matter | `getpass`, `os`, `sys` (`supervisor-conf-gen.py:1-3`). |
| Module-level state | The main block sets `output_dir` to `supervisor-conf` (`supervisor-conf-gen.py:35-36`). |

## Summary

The generator formats Supervisor program definitions and writes monitor and manager files when run as a script (`supervisor-conf-gen.py:6-14`, `supervisor-conf-gen.py:35-42`).

## Index

| Symbol | Kind | Lines | Card |
| --- | --- | --- | --- |
| `_generate_conf` | function | `supervisor-conf-gen.py:6-14` | [card](#_generate_conf) |
| `generate_main_conf` | function | `supervisor-conf-gen.py:17-23` | [card](#generate_main_conf) |
| `generate_manager_conf` | function | `supervisor-conf-gen.py:26-32` | [card](#generate_manager_conf) |

## Call graph

The graph shows calls among this file's functions.

```mermaid
flowchart LR
  main["generate_main_conf"]
  manager["generate_manager_conf"]
  format["_generate_conf"]
  main -->|"format monitor"| format
  manager -->|"format manager"| format
```

## Functions and methods

### `_generate_conf`
Source: `supervisor-conf-gen.py:6-14` <!-- code: c5139847fc13 -->

| | |
| --- | --- |
| Called by | `generate_main_conf` (`supervisor-conf-gen.py:23`), `generate_manager_conf` (`supervisor-conf-gen.py:32`). |
| Calls | No function calls in its body (`supervisor-conf-gen.py:6-14`). |
| Inputs | Program name, user, command, working directory, auto-start and auto-restart flags (`supervisor-conf-gen.py:6-12`). |

**Steps**

1. Format the program header and the user, command and directory fields (`supervisor-conf-gen.py:7-10`).
2. Format `autostart` and `autorestart` as lowercase `true` or `false` based on their respective flags; append a newline and return the string (`supervisor-conf-gen.py:11-14`).

**Pseudo-code**

```text
build program header and user, command, directory lines
append autostart and autorestart as true or false from flags
append newline and return configuration text
```

**Branches and errors**

| Line | Branch | When | What happens |
| --- | --- | --- | --- |
| `supervisor-conf-gen.py:11` | conditional expression | `auto_start` is truthy | Write `true`; otherwise `false`. |
| `supervisor-conf-gen.py:12` | conditional expression | `auto_restart` is truthy | Write `true`; otherwise `false`. |

**Output and side effects**: Returns a configuration string (`supervisor-conf-gen.py:7-14`).

### `generate_main_conf`
Source: `supervisor-conf-gen.py:17-23` <!-- code: e74447103a09 -->

| | |
| --- | --- |
| Called by | Script main block writing `smonitor.conf` (`supervisor-conf-gen.py:39-40`). |
| Calls | `getpass.getuser`, `os.getcwd`, `_generate_conf` (`supervisor-conf-gen.py:18-23`). |
| Inputs | Current user, Python executable and working directory (`supervisor-conf-gen.py:18-22`). |

**Steps**

1. Get the current user, `sys.executable`, and working directory; compose the command using `smonitor.py` (`supervisor-conf-gen.py:18-22`).
2. Return the `smonitor` configuration with autostart and autorestart enabled (`supervisor-conf-gen.py:23`).

**Pseudo-code**

```text
command = current Python executable plus smonitor.py
return configuration for smonitor, current user and directory, both flags true
```

**Output and side effects**: Returns the formatted string; errors from the invoked functions propagate (`supervisor-conf-gen.py:18-23`).

### `generate_manager_conf`
Source: `supervisor-conf-gen.py:26-32` <!-- code: cc939ff573c4 -->

| | |
| --- | --- |
| Called by | Script main block writing `smonitor-manager.conf` (`supervisor-conf-gen.py:41-42`). |
| Calls | `os.getcwd`, `_generate_conf` (`supervisor-conf-gen.py:31-32`). |
| Inputs | Python executable and working directory (`supervisor-conf-gen.py:28-31`). |

**Steps**

1. Set user to `root`, use `sys.executable`, and compose a command for `manager.py` in the current working directory (`supervisor-conf-gen.py:27-31`).
2. Return the `smonitor-manager` configuration with autostart and autorestart enabled (`supervisor-conf-gen.py:32`).

**Pseudo-code**

```text
command = current Python executable plus manager.py
return configuration for smonitor-manager, root and current directory, both flags true
```

**Output and side effects**: Returns the formatted string; errors from the invoked functions propagate (`supervisor-conf-gen.py:27-32`).

## Module-level code

When run as a script, create `supervisor-conf` if it is not already a directory, then open `smonitor.conf` and `smonitor-manager.conf` in write mode and write the generated configuration to each (`supervisor-conf-gen.py:35-42`).

## Surprises

The main Supervisor command names `smonitor.py` (`supervisor-conf-gen.py:20`), whereas the self-mode manager starts `app.py` (`manager.py:50`). The generator specifies `root` for the manager program (`supervisor-conf-gen.py:27-32`).

<!-- cites manager.py@7347ce3df1490ae0cbd23ab9eee90612272f7fed -->

<!-- cites supervisor-conf-gen.py@edbf617e3af22b5520a74a12fe1c357c3be68d65 -->
