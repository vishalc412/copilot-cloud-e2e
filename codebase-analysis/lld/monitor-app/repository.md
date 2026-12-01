---
id: lld/monitor-app/repository
kind: module
component: monitor-app
source: repository.py
summary: Queries and updates repository labels through subprocess commands.
---
# repository

Source file: `repository.py`

| | |
| --- | --- |
| Component | monitor-app |
| Lines | 15 (`repository.py:1-15`) |
| Role | Runs repository describe, fetch and pull subprocesses (`repository.py:4-15`). |
| Imports | `subprocess` (`repository.py:1`). |
| Module-level state | No mutable state is declared in this module (`repository.py:1-15`). |

## Summary

The module wraps subprocess invocations for the current repository. `collector._update_package_info` reads the running label, while app update operations fetch labels and optionally pull (`collector.py:102-108`, `app.py:320-325`, `app.py:166-167`).

## Index

| Symbol | Kind | Lines | Card |
| --- | --- | --- | --- |
| `get_head` | function | 4-5 | [card](#get_head) |
| `fetch` | function | 8-11 | [card](#fetch) |
| `pull` | function | 14-15 | [card](#pull) |

## Call graph

The module functions call subprocess; they do not call one another (`repository.py:4-15`).

```mermaid
flowchart LR
  head["get_head"]
  fetch["fetch"]
  pull["pull"]
  output["subprocess.check_output"]
  run["subprocess.run"]
  head -->|"describe"| output
  fetch -->|"fetch"| run
  fetch -->|"describe"| output
  pull -->|"pull"| run
```

## Functions and methods

### `get_head`

Source: `repository.py:4-5` <!-- code: 66b6177c38d3 -->

| | |
| --- | --- |
| Called by | `collector._update_package_info` (`collector.py:102-105`). |
| Calls | `subprocess.check_output` (`repository.py:5`). |
| Inputs | No explicit arguments (`repository.py:4`). |

**Steps**

1. Run `git describe --always`, decode the output and strip whitespace (`repository.py:5`).

**Pseudo-code**

```text
output = check_output(git describe --always)
decode output
return stripped output
```

**Output and errors**: Returns the label string; subprocess and decoding errors propagate (`repository.py:4-5`).

### `fetch`

Source: `repository.py:8-11` <!-- code: cd5d2cab37e2 -->

| | |
| --- | --- |
| Called by | `app._check_update` (`app.py:320-321`). |
| Calls | `subprocess.run`, `subprocess.check_output` (`repository.py:9-10`). |
| Inputs | No explicit arguments (`repository.py:8`). |

**Steps**

1. Run `git fetch` with `check=True` (`repository.py:9`).
2. Describe `HEAD` and `FETCH_HEAD`, decode, strip and split output; return elements zero and one under `head` and `fetch_head` (`repository.py:10-11`).

**Pseudo-code**

```text
run git fetch with check
labels = decode and split git describe --always HEAD FETCH_HEAD output
return head=labels[0], fetch_head=labels[1]
```

**Output and errors**: Returns a two-key dictionary; subprocess, decoding and indexing errors propagate (`repository.py:9-11`).

### `pull`

Source: `repository.py:14-15` <!-- code: 07470885f592 -->

| | |
| --- | --- |
| Called by | `app.self_update` when the repository label differs from latest (`app.py:166-167`). |
| Calls | `subprocess.run` (`repository.py:15`). |
| Inputs | No explicit arguments (`repository.py:14`). |

**Steps**

1. Run `git pull` with `check=True` (`repository.py:15`).

**Pseudo-code**

```text
run git pull with check
return implicitly
```

**Output and errors**: Has no explicit return; subprocess errors propagate (`repository.py:14-15`).

## Module-level code

Imports `subprocess` and defines the three helpers (`repository.py:1-15`).

## Surprises

`fetch` expects at least two whitespace-separated descriptions and does not check the list length before indexing (`repository.py:10-11`).

<!-- cites app.py@5affa67a1401b461ab9e91048648ea5414a5bbed -->

<!-- cites collector.py@514f64300dad6e4590f02b7fe62df6de66da6cb1 -->

<!-- cites repository.py@9971e377e10a3bc25ee3dca59457f1fc16379ab6 -->
