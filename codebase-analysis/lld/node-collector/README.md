---
id: lld/node-collector/README
kind: component
component: node-collector
source: [collector.py, pyacl.py]
summary: Collect local host inventory and basic and detailed host and accelerator status.
depends_on: [component:monitor-app]
uses: [symbol:get_head, symbol:get_logger]
---

# node-collector

| | |
| --- | --- |
| Kind | In-process collection library used by `monitor-app`. |
| Files | `collector.py`, `pyacl.py` and ten ACL stub files under `stubs/acl/`. |
| Technology | Python, psutil, py-cpuinfo, distro, NVML and ACL (`collector.py:1-12`, `pyacl.py:40-45`, `requirements.txt:3-6`). |
| Starts by | `app.py` calls `collector.init()` during module initialization (`app.py:486`). |
| Size | 12 source files, 1,287 lines; no route is declared in `collector.py` or `pyacl.py` (`collector.py:1-549`, `pyacl.py:1-172`). |
| Depth | deep |

## Responsibility

The collector gathers static package, platform, CPU, memory, disk and accelerator inventory at initialization (`collector.py:26-46`, `collector.py:197-217`, `collector.py:220-276`). It supplies basic and detailed snapshots, combining host metrics with initialized GPU or NPU data (`collector.py:80-99`). `monitor-app` calls these functions for its HTTP handlers and socket worker (`app.py:108-141`, `app.py:334-354`). HTTP access policy and transport are handled by the app, not the collector (`app.py:108-141`).

## Structure

The diagram follows the in-process collection path; HTTP clients and ACL declaration stubs are outside its scope.

```mermaid
flowchart TB
  app["monitor-app<br/>HTTP and socket handlers"]
  collector["collector.py<br/>inventory and status"]
  psutil["psutil and cpuinfo<br/>host metrics"]
  nvml["pynvml<br/>GPU metrics"]
  pyacl["pyacl.py<br/>ACL wrapper"]
  acl["acl<br/>NPU runtime"]
  repo["repository.py<br/>package label"]
  logger["loggers.py<br/>logger"]
  app -->|"collect status and inventory"| collector
  collector -->|"host metrics"| psutil
  collector -->|"GPU metrics"| nvml
  collector -->|"NPU metrics"| pyacl
  pyacl -->|"device operations"| acl
  collector -->|"get_head"| repo
  collector -->|"get_logger"| logger
```

| Element | Evidence |
| --- | --- |
| `monitor-app` to `collector.py` | `app.py:101`, `app.py:111`, `app.py:123`, `app.py:135`, `app.py:350-354`, `app.py:486` |
| `collector.py` to psutil and cpuinfo | `collector.py:135-143`, `collector.py:197-202`, `collector.py:318-320` |
| `collector.py` to pynvml | `collector.py:32-36`, `collector.py:424-429` |
| `collector.py` to `pyacl.py` | `collector.py:40-44`, `collector.py:502-507` |
| `pyacl.py` to ACL | `pyacl.py:40-52`, `pyacl.py:140-144` |
| `collector.py` to `repository.py` | `collector.py:102-105`, `repository.py:4-5` |
| `collector.py` to `loggers.py` | `collector.py:9-14`, `loggers.py:9-10` |

Shapes: rectangles are modules or libraries. Diagram syntax was checked by reading; Mermaid rendering was not performed.

## Modules

| Module page | Source file | Lines | Role | Main functions |
| --- | --- | --- | --- | --- |
| [collector](collector.md) | `collector.py` | 549 | Inventory and status | `init`, `get_status`, `get_full_status` (`collector.py:26-99`) |
| [pyacl](pyacl.md) | `pyacl.py` | 172 | ACL wrapper | `acl_init`, `get_device_memory_info` (`pyacl.py:40-57`, `pyacl.py:140-151`) |
| [acl package](__init__.md) | `stubs/acl/__init__.pyi` | 43 | Package exports and declarations | `init`, `finalize`, `get_version` (`stubs/acl/__init__.pyi:1-9`, `stubs/acl/__init__.pyi:28-29`) |
| [blas](blas.md) | `stubs/acl/blas.pyi` | 12 | BLAS declarations | `gemm_ex`, `gemv_ex` (`stubs/acl/blas.pyi:7-8`) |
| [fv](fv.md) | `stubs/acl/fv.pyi` | 22 | Feature-related declarations | `repo_add`, `search` (`stubs/acl/fv.pyi:18-20`) |
| [himpi](himpi.md) | `stubs/acl/himpi.pyi` | 120 | HIMPI declarations | `sys_init`, `vpc_resize` (`stubs/acl/himpi.pyi:16`, `stubs/acl/himpi.pyi:116`) |
| [mdl](mdl.md) | `stubs/acl/mdl.pyi` | 72 | Model declarations | `execute`, `load_from_file` (`stubs/acl/mdl.pyi:13`, `stubs/acl/mdl.pyi:46`) |
| [media](media.md) | `stubs/acl/media.pyi` | 163 | Media declarations | `dvpp_malloc`, `venc_send_frame` (`stubs/acl/media.pyi:51`, `stubs/acl/media.pyi:148`) |
| [op](op.md) | `stubs/acl/op.pyi` | 29 | Operator declarations | `execute`, `infer_shape` (`stubs/acl/op.pyi:8`, `stubs/acl/op.pyi:11`) |
| [prof](prof.md) | `stubs/acl/prof.pyi` | 35 | Profiling declarations | `start`, `stop` (`stubs/acl/prof.pyi:34-35`) |
| [rt](rt.md) | `stubs/acl/rt.pyi` | 63 | Runtime declarations | `get_device_count`, `get_mem_info` (`stubs/acl/rt.pyi:15`, `stubs/acl/rt.pyi:20`) |
| [util](util.md) | `stubs/acl/util.pyi` | 7 | Utility declarations | `bytes_to_ptr`, `start_thread` (`stubs/acl/util.pyi:1`, `stubs/acl/util.pyi:6`) |

## Main types

The ACL wrapper's result containers and exception are shown; external ACL types are omitted.

```mermaid
classDiagram
  class ACLError
  class ACLDeviceUtilizationRate {
    +float cube
    +float vector
    +float aicpu
  }
  class ACLDeviceMemoryInfo {
    +int free
    +int total
  }
```

| Element | Evidence |
| --- | --- |
| `ACLError` | `pyacl.py:13-14` |
| `ACLDeviceUtilizationRate` | `pyacl.py:17-21` |
| `ACLDeviceMemoryInfo` | `pyacl.py:24-27` |

## Public interface

| Interface | Kind | Caller | Card | Evidence |
| --- | --- | --- | --- | --- |
| `init` | function | `monitor-app` module initialization | [init](collector.md#init) | `app.py:486` |
| `clean_up` | function | `monitor-app` direct-run cleanup | [clean_up](collector.md#clean_up) | `app.py:488-492` |
| `get_static_info` | function | `monitor-app` config, info, socket and update handlers | [get_static_info](collector.md#get_static_info) | `app.py:101`, `app.py:111`, `app.py:216`, `app.py:324` |
| `get_status` | function | `monitor-app` status handler and worker | [get_status](collector.md#get_status) | `app.py:123`, `app.py:354` |
| `get_full_status` | function | `monitor-app` full-status handler and worker | [get_full_status](collector.md#get_full_status) | `app.py:135`, `app.py:350` |

## Business rules

| # | Rule | Enforced in | Triggered by | Evidence |
| --- | --- | --- | --- | --- |
| R-01 | Skip CD-ROM and `/dev/loop` partitions; group remaining mounts by device. | `_update_psutil_static_info` | Initialization | `collector.py:143-157` |
| R-02 | Linux root and EFI mounts become system and boot; Windows `C:\` becomes system; other devices are aggregated. | `_update_psutil_static_info` | Initialization | `collector.py:163-191` |
| R-03 | Other-disk used percentage is computed only when total is positive, rounded to one decimal. | `_get_status_psutil` | Basic snapshot | `collector.py:291-301` |
| R-04 | Include GPU or NPU sections only when the corresponding initialization flag is true. | `get_status`, `get_full_status` | Snapshot request | `collector.py:80-99` |
| R-05 | Detailed top CPU and memory process lists retain at most 30 positive-percentage entries. | `_get_full_status_psutil` | Detailed snapshot | `collector.py:365-368` |
| R-06 | ACL operations wrapped with `ensure_loaded` reject calls when not initialized. | `ensure_loaded` | Wrapped ACL call | `pyacl.py:30-35` |
| R-07 | ACL numeric results must be zero; device count must also be a nonnegative integer. | `get_device_count` | ACL count request | `pyacl.py:98-108` |

## Data

| Store or file | Reads | Writes | Evidence |
| --- | --- | --- | --- |
| `_static_info` in memory | Status functions use disk categories, GPU handles and NPU device indices. | Initialization populates public and private inventory; cleanup replaces both. | `collector.py:18-23`, `collector.py:72-73`, `collector.py:279-294`, `collector.py:426`, `collector.py:504` |
| `_process_info` in memory | Detailed GPU reporting matches compute process PIDs. | Detailed host reporting clears and repopulates it. | `collector.py:348-364`, `collector.py:457-462` |
| ACL driver `version.info` | `get_driver_version` reads and strips the file if present. | No write in the function. | `pyacl.py:6`, `pyacl.py:76-84` |

## Outbound calls

| Target | Purpose | Protocol and scheme | Address from | Timeout, retry, fallback | Evidence |
| --- | --- | --- | --- | --- | --- |
| `monitor-app`: `repository.get_head` | Populate package label | In-process call; repository uses a subprocess | None | Exception is logged; package is not set by the failed call. | `collector.py:102-108`, `repository.py:4-5` |
| `monitor-app`: `loggers.get_logger` | Obtain module logger | In-process call | Not applicable | No fallback is shown at the call site (inferred: inspected `collector.py:9-14`). | `collector.py:9-14`, `loggers.py:9-10` |
| psutil, cpuinfo and distro | Read host metrics and platform information | In-process library calls | Local host | No error handling is shown in these collection paths (inferred: inspected `collector.py:111-120`, `collector.py:135-143`, `collector.py:197-202`). | `collector.py:111-120`, `collector.py:135-143`, `collector.py:197-202` |
| pynvml | Initialize and query GPU devices | In-process library calls | Device handles | Initialization catches `NVMLError`; selected detailed metrics omit unsupported values. | `collector.py:32-39`, `collector.py:471-489` |
| ACL via `pyacl` | Initialize and query NPU devices | In-process library calls | Device index | Initialization catches `ACLError`; wrapper checks return codes. | `collector.py:40-47`, `pyacl.py:140-161` |

## Configuration read

`pyacl` uses a fixed driver-directory constant to locate `version.info` (`pyacl.py:6`, `pyacl.py:76-84`). The application reads `config.json` and identifies `config_node.json` as an example; the collector functions shown do not receive that configuration (`app.py:21-29`, `collector.py:26-31`).

## Errors and resilience

Package-label failures are logged and swallowed; NVML and ACL initialization failures are logged as warnings (`collector.py:102-108`, `collector.py:32-47`). ACL wrapper functions turn several exceptions and invalid return values into `ACLError` (`pyacl.py:87-108`, `pyacl.py:140-161`). Unsupported GPU fan, temperature, performance or power calls are skipped (`collector.py:471-489`).

## Logging and monitoring

`collector` obtains its logger from `loggers`, logs successful initialization and shutdown, and logs initialization or shutdown failures (`collector.py:14`, `collector.py:32-46`, `collector.py:54-68`). `loggers` configures INFO-level logging (`loggers.py:1-3`).

## Tests

Inferred: a repository search for `test_*.py` and `*_test.py` outside `.github/` and `codebase-analysis/` returned zero files. This search does not establish whether other test formats or external tests exist.

## Surprises

- The accelerator flag is set before static accelerator collection, so an inventory error may leave the flag true (`collector.py:33-38`, `collector.py:41-46`).
- ACL shutdown iterates `_loaded_device_indices`, while `_reset_device` removes from the same set (`pyacl.py:63-66`, `pyacl.py:119-124`).
- Detailed GPU status indexes the host process cache by GPU PID; a missing PID is not handled in that lookup (`collector.py:457-462`).
- `clean_up` appears in the direct-run `finally` block, not the module-level initialization call (`app.py:486-492`).

## For the whole-system pages

- Risk: a failed package lookup is logged but later app code indexes the package label (`collector.py:102-108`, `app.py:101`, `app.py:324`).
- Risk: process and user data, including command lines, usernames and hosts, is included in detailed status (`collector.py:350-352`, `collector.py:412-418`); access is handled by the app (`app.py:132-141`).
- Glossary: NVML and ACL are the GPU and NPU integration paths, respectively (`collector.py:16-17`, `collector.py:80-99`).

<!-- cites app.py@5affa67a1401b461ab9e91048648ea5414a5bbed -->

<!-- cites collector.py@514f64300dad6e4590f02b7fe62df6de66da6cb1 -->

<!-- cites loggers.py@dbf7ff188e1d5df0aaa9e3220f979dfa63e1a687 -->

<!-- cites pyacl.py@c105d7216d4b8b2ecde03ca0a92d75b8379fa3ae -->

<!-- cites repository.py@9971e377e10a3bc25ee3dca59457f1fc16379ab6 -->

<!-- cites requirements.txt@b4e7df2fc25888bcfb53c323f59acbff1e81d638 -->

<!-- cites stubs/acl/__init__.pyi@e43b2bb31d4e7a037a7ae5e127e8fe2a49bd67f2 -->

<!-- cites stubs/acl/blas.pyi@84b955500323f60d3ff016ad969d29f0f72b5db2 -->

<!-- cites stubs/acl/fv.pyi@ab20a268a1891d81b26f8913f5b4bb981c5cce5e -->

<!-- cites stubs/acl/himpi.pyi@9078407614efb2e1c247e9e65ea7c3f3eb6b1da6 -->

<!-- cites stubs/acl/mdl.pyi@667ad8972fd56f72556ecb420fce1ce99b473938 -->

<!-- cites stubs/acl/media.pyi@d484ceb098a8cd2612b641beed52a7c263a9934f -->

<!-- cites stubs/acl/op.pyi@58b233312bffcff9aeee283f6adb6fd5a4817fb7 -->

<!-- cites stubs/acl/prof.pyi@54719f832ab840703b3925dad746c49f210a3413 -->

<!-- cites stubs/acl/rt.pyi@e26c52e9a15eea859fcc2fd04eb4c3a87c4f7bfc -->

<!-- cites stubs/acl/util.pyi@aa1056aba3b0b3726dbc2e0f577462dd810d41af -->
