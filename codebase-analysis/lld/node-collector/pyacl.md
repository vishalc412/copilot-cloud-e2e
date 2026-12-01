---
id: lld/node-collector/pyacl
kind: module
component: node-collector
source: pyacl.py
summary: Wrap ACL initialization, device information and shutdown with validation.
---

# pyacl

Source file: `pyacl.py`

| | |
| --- | --- |
| Component | `node-collector` |
| Lines | 172 |
| Role | Adapt ACL device operations and translate failures to `ACLError`. |
| State | Driver path, load lock, loaded device indices, load flag and ACL module reference (`pyacl.py:6-11`). |

## Summary

The wrapper loads ACL on demand, tracks selected devices and exposes version, count, name, memory and utilization operations. Most device functions require initialized state (`pyacl.py:30-37`, `pyacl.py:40-172`).

## Call graph

```mermaid
flowchart LR
  err["ACLError"]
  util["ACLDeviceUtilizationRate.__init__"]
  mem["ACLDeviceMemoryInfo.__init__"]
  guard["ensure_loaded"]
  init["acl_init"]
  shutdown["acl_shutdown"]
  driver["get_driver_version"]
  version["get_acl_version"]
  count["get_device_count"]
  setdev["_set_device"]
  reset["_reset_device"]
  name["get_device_name"]
  memory["get_device_memory_info"]
  rates["get_device_utilization_rates"]
  processes["get_running_processes"]
  shutdown -->|"reset devices"| reset
  memory -->|"select device"| setdev
  memory -->|"construct result"| mem
  rates -->|"construct result"| util
  version -->|"guard"| guard
  count -->|"guard"| guard
  name -->|"guard"| guard
  memory -->|"guard"| guard
  rates -->|"guard"| guard
  processes -->|"guard"| guard
```

Edges reflect the calls and decorators in `pyacl.py:60-172`. The guard and error class are defined at `pyacl.py:13-14`, `pyacl.py:30-37`.

## Classes

### `ACLError`

Source: `pyacl.py:13-14` <!-- code: 16bb245656eb -->

An `Exception` subclass used for wrapper errors (`pyacl.py:13-14`).

### `ACLDeviceUtilizationRate`

Source: `pyacl.py:17-21` <!-- code: d19551eeb200 -->

Holds cube, vector and AICPU rates; constructed by `get_device_utilization_rates` (`pyacl.py:18-21`, `pyacl.py:162-166`).

#### `ACLDeviceUtilizationRate.__init__`

Source: `pyacl.py:18-21` <!-- code: 89ed45100d7b -->

| | |
| --- | --- |
| Called by | `get_device_utilization_rates` (`pyacl.py:162-166`) |

**Steps**
1. Assign the `cube`, `vector` and `aicpu` float arguments to fields (`pyacl.py:18-21`).

**Pseudo-code**
```text
store cube, vector and aicpu
```

### `ACLDeviceMemoryInfo`

Source: `pyacl.py:24-27` <!-- code: a1c369dd0d62 -->

Holds free and total memory; constructed by `get_device_memory_info` (`pyacl.py:25-27`, `pyacl.py:150`).

#### `ACLDeviceMemoryInfo.__init__`

Source: `pyacl.py:25-27` <!-- code: 573a8568f752 -->

| | |
| --- | --- |
| Called by | `get_device_memory_info` (`pyacl.py:150`) |

**Steps**
1. Assign the `free` and `total` integer arguments to fields (`pyacl.py:25-27`).

**Pseudo-code**
```text
store free and total
```

## Functions and methods

### `ensure_loaded`

Source: `pyacl.py:30-37` <!-- code: a89782d19fdf -->

| | |
| --- | --- |
| Called by | Decorators on `get_acl_version`, `get_device_count`, `get_device_name`, `get_device_memory_info`, `get_device_utilization_rates`, `get_running_processes` (`pyacl.py:87-88`, `pyacl.py:98-99`, `pyacl.py:131-132`, `pyacl.py:140-141`, `pyacl.py:154-155`, `pyacl.py:170-171`) |
| Calls | `wraps`, wrapped function `f`, `ACLError` |

**Steps**
1. Return a metadata-preserving wrapper that raises `ACLError` when `_is_loaded` is false and otherwise forwards arguments and result to `f` (`pyacl.py:30-37`).

**Pseudo-code**
```text
wrap f:
  if not loaded: raise ACLError
  return f(args, kwargs)
return wrapper
```

**Branches and errors**
| Line | Branch | When | What happens |
| --- | --- | --- | --- |
| `pyacl.py:33` | if | ACL not loaded | Raise instead of calling function. |
| `pyacl.py:34` | raise | ACL not loaded | Raise `ACLError`. |

### `acl_init`

Source: `pyacl.py:40-57` <!-- code: f086a47b148b -->

| | |
| --- | --- |
| Called by | `collector.init` (`collector.py:41`) |
| Calls | `acl.init`, `ACLError` |

**Steps**
1. Import `acl`, wrapping `ImportError` as `ACLError` (`pyacl.py:44-47`).
2. Under the load lock, initialize if not already loaded; wrap exceptions, require a numeric zero return and set `_is_loaded` (`pyacl.py:49-57`).

**Pseudo-code**
```text
import acl or raise ACLError
under lock if not loaded:
  call acl.init or raise ACLError
  reject nonnumeric or nonzero return
  mark loaded
```

**Branches and errors**
| Line | Branch | When | What happens |
| --- | --- | --- | --- |
| `pyacl.py:46` | except | Import fails | Translate failure. |
| `pyacl.py:47` | raise | Import fails | Raise chained `ACLError`. |
| `pyacl.py:50` | if | Not loaded | Initialize; otherwise skip. |
| `pyacl.py:53` | except | Initialization raises | Translate failure. |
| `pyacl.py:54` | raise | Initialization raises | Raise chained `ACLError`. |
| `pyacl.py:55` | if | Return nonnumeric or nonzero | Reject return. |
| `pyacl.py:56` | raise | Invalid return | Raise `ACLError`. |

### `acl_shutdown`

Source: `pyacl.py:60-73` <!-- code: 54a8f089250f -->

| | |
| --- | --- |
| Called by | `collector.clean_up` (`collector.py:65`) |
| Calls | `_reset_device`, `acl.finalize`, `ACLError` |

**Steps**
1. Under the load lock, if loaded, reset each index in the tracked set and finalize ACL (`pyacl.py:63-68`).
2. Wrap finalize exceptions, reject nonnumeric or nonzero returns, and clear the loaded flag on success (`pyacl.py:69-73`).

**Pseudo-code**
```text
under lock if loaded:
  reset each tracked device
  finalize ACL or raise ACLError
  reject nonnumeric or nonzero return
  mark not loaded
```

**Branches and errors**
| Line | Branch | When | What happens |
| --- | --- | --- | --- |
| `pyacl.py:64` | if | Loaded | Reset and finalize; otherwise skip. |
| `pyacl.py:65` | loop | Each tracked index | Call `_reset_device`. |
| `pyacl.py:69` | except | Finalize raises | Translate failure. |
| `pyacl.py:70` | raise | Finalize raises | Raise chained `ACLError`. |
| `pyacl.py:71` | if | Return nonnumeric or nonzero | Reject return. |
| `pyacl.py:72` | raise | Invalid return | Raise `ACLError`. |

`_reset_device` removes an element from the same set iterated here (`pyacl.py:65-66`, `pyacl.py:123-124`).

### `get_driver_version`

Source: `pyacl.py:76-84` <!-- code: 2cdda2e4919a -->

| | |
| --- | --- |
| Called by | `collector._update_acl_static_info` (`collector.py:253`) |
| Calls | `os.path.join`, `os.path.exists`, `open` |

**Steps**
1. Return `None` if the version file beneath the configured driver path does not exist (`pyacl.py:6`, `pyacl.py:77-79`).
2. Read and strip its contents; if prefixed `version=`, return text after the first equals sign, otherwise `None` (`pyacl.py:80-84`).

**Pseudo-code**
```text
if driver version.info missing: return None
read and strip contents
if starts with version=: return suffix
return None
```

**Branches and errors**
| Line | Branch | When | What happens |
| --- | --- | --- | --- |
| `pyacl.py:78` | if | File missing | Return `None`. |
| `pyacl.py:82` | if | Prefix matches | Return version suffix; otherwise `None`. |

### `get_acl_version`

Source: `pyacl.py:87-95` <!-- code: c961d54bf641 -->

| | |
| --- | --- |
| Called by | `collector._update_acl_static_info` (`collector.py:254`) |
| Calls | `acl.get_version`, `ACLError` |

**Steps**
1. The decorator requires loaded state. Call `acl.get_version`, convert exceptions to `ACLError`, reject nonnumeric or nonzero return, and join major, minor and patch with dots (`pyacl.py:87-95`).

**Pseudo-code**
```text
require loaded; call get_version or raise ACLError
reject nonnumeric or nonzero return
return dot-joined version
```

**Branches and errors**
| Line | Branch | When | What happens |
| --- | --- | --- | --- |
| `pyacl.py:91` | except | Call raises | Translate failure. |
| `pyacl.py:92` | raise | Call raises | Raise `ACLError`. |
| `pyacl.py:93` | if | Return nonnumeric or nonzero | Reject it. |
| `pyacl.py:94` | raise | Invalid return | Raise `ACLError`. |

### `get_device_count`

Source: `pyacl.py:98-108` <!-- code: 84dd9f2d4ed9 -->

| | |
| --- | --- |
| Called by | `collector._update_acl_static_info` (`collector.py:255`) |
| Calls | `acl.rt.get_device_count`, `ACLError` |

**Steps**
1. Require loaded state, call ACL and translate exceptions; reject nonnumeric or nonzero return and counts that are not integers or are negative (`pyacl.py:98-107`).
2. Return count (`pyacl.py:108`).

**Pseudo-code**
```text
require loaded; get count or raise ACLError
reject invalid return or noninteger/negative count
return count
```

**Branches and errors**
| Line | Branch | When | What happens |
| --- | --- | --- | --- |
| `pyacl.py:102` | except | Call raises | Translate failure. |
| `pyacl.py:103` | raise | Call raises | Raise `ACLError`. |
| `pyacl.py:104` | if | Return invalid | Reject it. |
| `pyacl.py:105` | raise | Return invalid | Raise `ACLError`. |
| `pyacl.py:106` | if | Count noninteger or negative | Reject it. |
| `pyacl.py:107` | raise | Count invalid | Raise `ACLError`. |

### `_set_device`

Source: `pyacl.py:110-117` <!-- code: 7882161e2b56 -->

| | |
| --- | --- |
| Called by | `get_device_memory_info` (`pyacl.py:142`) |
| Calls | `acl.rt.set_device`, `ACLError` |

**Steps**
1. Select the provided index and add it to the tracked set; wrap exceptions (`pyacl.py:111-115`).
2. Reject a nonnumeric or nonzero result, after adding the index (`pyacl.py:113-117`).

**Pseudo-code**
```text
set device and track index or raise ACLError
if return nonnumeric or nonzero: raise ACLError
```

**Branches and errors**
| Line | Branch | When | What happens |
| --- | --- | --- | --- |
| `pyacl.py:114` | except | Selection or tracking raises | Translate failure. |
| `pyacl.py:115` | raise | Exception | Raise `ACLError`. |
| `pyacl.py:116` | if | Return invalid | Reject it. |
| `pyacl.py:117` | raise | Invalid return | Raise `ACLError`. |

### `_reset_device`

Source: `pyacl.py:119-128` <!-- code: bf1ce3155c79 -->

| | |
| --- | --- |
| Called by | `acl_shutdown` (`pyacl.py:66`) |
| Calls | `acl.rt.reset_device`, `ACLError` |

**Steps**
1. Return if index is not tracked; otherwise reset and remove it, translating exceptions (`pyacl.py:120-126`).
2. Reject a nonnumeric or nonzero return after removing the index (`pyacl.py:124-128`).

**Pseudo-code**
```text
if index not tracked: return
reset and remove index or raise ACLError
if return invalid: raise ACLError
```

**Branches and errors**
| Line | Branch | When | What happens |
| --- | --- | --- | --- |
| `pyacl.py:120` | if | Index untracked | Return. |
| `pyacl.py:125` | except | Reset or removal raises | Translate failure. |
| `pyacl.py:126` | raise | Exception | Raise `ACLError`. |
| `pyacl.py:127` | if | Return invalid | Reject it. |
| `pyacl.py:128` | raise | Invalid return | Raise `ACLError`. |

### `get_device_name`

Source: `pyacl.py:131-137` <!-- code: 8aa46410ca9d -->

| | |
| --- | --- |
| Called by | `collector._update_acl_static_info` (`collector.py:258`) |
| Calls | `acl.get_soc_name`, `ACLError` |

**Steps**
1. Require loaded state, call `acl.get_soc_name` with index, translate exceptions and return the name (`pyacl.py:131-137`).

**Pseudo-code**
```text
require loaded; get name or raise ACLError
return name
```

**Branches and errors**
| Line | Branch | When | What happens |
| --- | --- | --- | --- |
| `pyacl.py:135` | except | Call raises | Translate failure. |
| `pyacl.py:136` | raise | Call raises | Raise `ACLError`. |

### `get_device_memory_info`

Source: `pyacl.py:140-151` <!-- code: 33ca5b730fee -->

| | |
| --- | --- |
| Called by | `collector._update_acl_static_info`, `collector._get_status_acl`, `collector._get_full_status_acl` (`collector.py:259`, `collector.py:507`, `collector.py:526`) |
| Calls | `_set_device`, `acl.rt.get_mem_info`, `ACLDeviceMemoryInfo`, `ACLError` |

**Steps**
1. Require loaded state, select the index and call `get_mem_info(0)`; translate its exceptions and reject nonnumeric or nonzero return (`pyacl.py:140-148`).
2. Return a memory-info object containing free and total (`pyacl.py:150-151`).

**Pseudo-code**
```text
require loaded; set device
get memory info with argument 0 or raise ACLError
reject invalid return
return memory info with free and total
```

**Branches and errors**
| Line | Branch | When | What happens |
| --- | --- | --- | --- |
| `pyacl.py:145` | except | Memory call raises | Translate failure. |
| `pyacl.py:146` | raise | Call raises | Raise `ACLError`. |
| `pyacl.py:147` | if | Return invalid | Reject it. |
| `pyacl.py:148` | raise | Invalid return | Raise `ACLError`. |

### `get_device_utilization_rates`

Source: `pyacl.py:154-167` <!-- code: 196c2eb808a5 -->

| | |
| --- | --- |
| Called by | `collector._get_status_acl`, `collector._get_full_status_acl` (`collector.py:506`, `collector.py:525`) |
| Calls | `acl.rt.get_device_utilization_rate`, `ACLDeviceUtilizationRate`, `ACLError` |

**Steps**
1. Require loaded state and request utilization for the index, translating exceptions and rejecting nonnumeric or nonzero return (`pyacl.py:154-161`).
2. Return a rate object mapped from the cube, vector and AICPU utilization keys (`pyacl.py:162-167`).

**Pseudo-code**
```text
require loaded; get utilization or raise ACLError
reject invalid return
return cube, vector and aicpu rates
```

**Branches and errors**
| Line | Branch | When | What happens |
| --- | --- | --- | --- |
| `pyacl.py:158` | except | Call raises | Translate failure. |
| `pyacl.py:159` | raise | Call raises | Raise `ACLError`. |
| `pyacl.py:160` | if | Return invalid | Reject it. |
| `pyacl.py:161` | raise | Invalid return | Raise `ACLError`. |

### `get_running_processes`

Source: `pyacl.py:170-172` <!-- code: 0557a7f813f1 -->

| | |
| --- | --- |
| Called by | (inferred: searched `get_running_processes` in `*.py`, 1 hit, the declaration in `pyacl.py:171`) |
| Calls | `NotImplementedError` |

**Steps**
1. Require loaded state, then raise `NotImplementedError` (`pyacl.py:170-172`).

**Pseudo-code**
```text
require loaded
raise NotImplementedError
```

**Branches and errors**
| Line | Branch | When | What happens |
| --- | --- | --- | --- |
| `pyacl.py:172` | raise | Function called after initialization | Raise `NotImplementedError`. |

## Module-level code

The driver directory and load state are initialized at import (`pyacl.py:6-11`).

## Surprises

Shutdown iterates the set while `_reset_device` removes from it (`pyacl.py:65-66`, `pyacl.py:119-124`).

<!-- cites collector.py@514f64300dad6e4590f02b7fe62df6de66da6cb1 -->

<!-- cites pyacl.py@c105d7216d4b8b2ecde03ca0a92d75b8379fa3ae -->
