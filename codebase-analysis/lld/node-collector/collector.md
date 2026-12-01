---
id: lld/node-collector/collector
kind: module
component: node-collector
source: collector.py
summary: Collect static host information and basic or detailed host and accelerator status.
uses: [symbol:get_head, symbol:acl_init, symbol:acl_shutdown]
---

# collector

Source file: `collector.py`

| | |
| --- | --- |
| Component | `node-collector` |
| Lines | 549 |
| Role | Collect host and optional accelerator inventory and status. |
| Imports that matter | `psutil`, `cpuinfo`, `distro`, `pynvml`, `pyacl`, `repository` (`collector.py:1-12`). |
| Module-level state | Initialization flags, public/private static dictionaries, process dictionary and lock (`collector.py:14-23`). |

## Summary

The module initializes host and accelerator inventory, then supplies snapshots to the application. Public static data is separate from internal disk and GPU handles (`collector.py:16-23`, `collector.py:26-99`).

## Call graph

```mermaid
flowchart LR
  init["init"]
  cleanup["clean_up"]
  static["get_static_info"]
  status["get_status"]
  full["get_full_status"]
  package[" _update_package_info"]
  platform[" _update_platform_info"]
  psstatic[" _update_psutil_static_info"]
  nvstatic[" _update_nvml_static_info"]
  aclstatic[" _update_acl_static_info"]
  psstatus[" _get_status_psutil"]
  nvstatus[" _get_status_nvml"]
  aclstatus[" _get_status_acl"]
  psfull[" _get_full_status_psutil"]
  nvfull[" _get_full_status_nvml"]
  aclfull[" _get_full_status_acl"]
  repo["repository.get_head"]
  aclinit["pyacl.acl_init"]
  aclshutdown["pyacl.acl_shutdown"]
  init -->|"collect package"| package
  init -->|"collect platform"| platform
  init -->|"collect host"| psstatic
  init -->|"collect GPU"| nvstatic
  init -->|"collect NPU"| aclstatic
  init -->|"initialize"| aclinit
  cleanup -->|"shutdown"| aclshutdown
  status -->|"host"| psstatus
  status -->|"GPU"| nvstatus
  status -->|"NPU"| aclstatus
  full -->|"host"| psfull
  full -->|"GPU"| nvfull
  full -->|"NPU"| aclfull
  package -->|"label"| repo
```

The graph follows calls in `collector.py:26-108`; the static and cleanup nodes have no same-module calls.

## Functions and methods

### `init`

Source: `collector.py:26-47` <!-- code: c8a0c3d98c3c -->

| | |
| --- | --- |
| Called by | module initialization in `app.py:486` |
| Calls | `_update_package_info`, `_update_platform_info`, `_update_psutil_static_info`, `pynvml.nvmlInit`, `_update_nvml_static_info`, `pyacl.acl_init`, `_update_acl_static_info` |

**Steps**
1. Update package, platform and psutil static information (`collector.py:29-31`).
2. Initialize NVML, set its flag and collect GPU inventory; log and swallow `NVMLError` from either operation (`collector.py:32-39`).
3. Initialize ACL, set its flag and collect NPU inventory; log and swallow `ACLError` from either operation (`collector.py:40-47`).

**Pseudo-code**
```text
update package, platform, host inventory
try initialize NVML, set flag, update GPU inventory; warn on NVMLError
try initialize ACL, set flag, update NPU inventory; warn on ACLError
```

**Branches and errors**
| Line | Branch | When | What happens |
| --- | --- | --- | --- |
| `collector.py:37` | except | NVML raises `NVMLError` | Warn and continue. |
| `collector.py:45` | except | ACL raises `ACLError` | Warn and continue. |

The flag is set before inventory collection, so an inventory error can leave it true (`collector.py:33-38`, `collector.py:41-46`).

### `clean_up`

Source: `collector.py:50-73` <!-- code: b7228b1aca4a -->

| | |
| --- | --- |
| Called by | `app.py:488-492` in the direct-run cleanup path |
| Calls | `pynvml.nvmlShutdown`, `pyacl.acl_shutdown` |

**Steps**
1. Shut down each initialized library, logging its specific error if shutdown fails; reset each flag (`collector.py:54-70`).
2. Replace both static dictionaries with empty dictionaries (`collector.py:72-73`).

**Pseudo-code**
```text
if NVML flag: shut down, log NVMLError
clear NVML flag
if ACL flag: shut down, log ACLError
clear ACL flag and public/private inventory
```

**Branches and errors**
| Line | Branch | When | What happens |
| --- | --- | --- | --- |
| `collector.py:54` | if | NVML initialized | Attempt shutdown; otherwise skip. |
| `collector.py:58` | except | NVML shutdown fails | Log error. |
| `collector.py:63` | if | ACL initialized | Attempt shutdown; otherwise skip. |
| `collector.py:67` | except | ACL shutdown fails | Log error. |

### `get_static_info`

Source: `collector.py:76-77` <!-- code: 3d7d633c7e25 -->

| | |
| --- | --- |
| Called by | `app.py:101`, `app.py:111`, `app.py:216`, `app.py:324` |
| Calls | `dict.copy` |

**Steps**
1. Return a shallow copy of the public inventory (`collector.py:77`).

**Pseudo-code**
```text
return shallow copy of public inventory
```

### `get_status`

Source: `collector.py:80-86` <!-- code: 9c1fcb45063a -->

| | |
| --- | --- |
| Called by | `app.py:123`, `app.py:354` |
| Calls | `_get_status_psutil`, `_get_status_nvml`, `_get_status_acl` |

**Steps**
1. Collect host status and add GPU and NPU status when their initialization flags are true; return it (`collector.py:81-86`).

**Pseudo-code**
```text
status = host status
if NVML initialized: status.gpu = GPU status
if ACL initialized: status.npu = NPU status
return status
```

**Branches and errors**
| Line | Branch | When | What happens |
| --- | --- | --- | --- |
| `collector.py:82` | if | NVML flag set | Add GPU data; otherwise omit it. |
| `collector.py:84` | if | ACL flag set | Add NPU data; otherwise omit it. |

### `get_full_status`

Source: `collector.py:89-99` <!-- code: d03e7dbe2f62 -->

| | |
| --- | --- |
| Called by | `app.py:135`, `app.py:350` |
| Calls | `_get_full_status_psutil`, `_get_full_status_nvml`, `_get_full_status_acl` |

**Steps**
1. Collect host basic and full status; for each initialized accelerator, insert its basic and full sections into the corresponding host sections (`collector.py:90-99`).

**Pseudo-code**
```text
status = detailed host status
if NVML initialized: merge GPU basic and full sections
if ACL initialized: merge NPU basic and full sections
return status
```

**Branches and errors**
| Line | Branch | When | What happens |
| --- | --- | --- | --- |
| `collector.py:91` | if | NVML flag set | Add GPU sections. |
| `collector.py:95` | if | ACL flag set | Add NPU sections. |

### `_update_package_info`

Source: `collector.py:102-108` <!-- code: e924abaac3d2 -->

| | |
| --- | --- |
| Called by | `init` (`collector.py:29`) |
| Calls | `repository.get_head` (`collector.py:105`) |

**Steps**
1. Store the repository head label in public `package`; catch and log any `Exception` (`collector.py:103-108`). The called function runs a Git describe command (`repository.py:4-5`).

**Pseudo-code**
```text
try public.package.label = repository.get_head()
except Exception: log error
```

**Branches and errors**
| Line | Branch | When | What happens |
| --- | --- | --- | --- |
| `collector.py:107` | except | Label lookup raises | Log error without setting package. |

### `_update_platform_info`

Source: `collector.py:111-132` <!-- code: 9a96428fc9f6 -->

| | |
| --- | --- |
| Called by | `init` (`collector.py:30`) |
| Calls | `platform.system`, `distro.name`, `distro.version`, `distro.os_release_attr`, `sys.getwindowsversion` |

**Steps**
1. Start with the system name. On Linux, add distro name, version and release codename (`collector.py:112-120`).
2. On Windows, add a Windows name and version; include the minor version only if nonzero. Other systems retain the system name alone (`collector.py:122-132`).

**Pseudo-code**
```text
info = system name
if Linux: add distribution name, version, codename
else if Windows: add Windows name and major[.minor] version
save public.platform = info
```

**Branches and errors**
| Line | Branch | When | What happens |
| --- | --- | --- | --- |
| `collector.py:116` | if | Linux | Collect distro attributes. |
| `collector.py:122` | elif | Windows | Build Windows distribution. |
| `collector.py:124` | if | Minor version nonzero | Include minor; otherwise use major only. |

### `_update_psutil_static_info`

Source: `collector.py:135-217` <!-- code: 5dc2e82bb127 -->

| | |
| --- | --- |
| Called by | `init` (`collector.py:31`) |
| Calls | `psutil.virtual_memory`, `psutil.swap_memory`, `psutil.disk_partitions`, `psutil.disk_usage`, `cpuinfo.get_cpu_info`, `psutil.cpu_count`, `psutil.boot_time` |

**Steps**
1. Read memory and swap, enumerate disks, skip CD-ROM and loop devices, group mount points by device and retain name and filesystem type (`collector.py:136-157`).
2. Create private disk state. For each device read usage at its first mount point; classify Linux `/` as system and `/boot/efi` as boot, Windows `C:\` as system, and remaining devices as others. Sum other-device totals (`collector.py:158-192`).
3. Represent others as a total only when the sum is positive; otherwise leave it `None` (`collector.py:140-141`, `collector.py:193-196`). Save CPU counts and brand, memory/swap totals, classified disk totals, sorted devices and boot time in public inventory (`collector.py:197-217`).

**Pseudo-code**
```text
read memory and swap
for each disk partition:
  skip cdrom and /dev/loop
  group mount points by device
for each device:
  read first mount usage
  categorize by platform and mount point, accumulate other total
  retain total
if other total positive: create other total record; otherwise retain None
save CPU, memory, swap, disk and boot time inventory
```

**Branches and errors**
| Line | Branch | When | What happens |
| --- | --- | --- | --- |
| `collector.py:143` | loop | Each partition | Process device and mount. |
| `collector.py:144` | if | `cdrom` option | Skip partition. |
| `collector.py:146` | if | Device starts `/dev/loop` | Skip partition. |
| `collector.py:149` | if | Device not yet grouped | Create record. |
| `collector.py:163` | loop | Each grouped device | Read usage and categorize. |
| `collector.py:166` | if | Linux | Use Linux mount classification. |
| `collector.py:167` | if | Mounts contain `/` | Mark system. |
| `collector.py:171` | elif | Mounts contain `/boot/efi` | Mark boot; otherwise mark other. |
| `collector.py:179` | elif | Windows | Use Windows mount classification; other platforms mark others. |
| `collector.py:180` | if | Mounts contain `C:\` | Mark system; otherwise other. |
| `collector.py:193` | if | Other total positive | Produce aggregate, otherwise retain `None`. |
| `collector.py:202` | or | CPU brand is falsy | Use `brand_raw`; otherwise use `brand`. |

**Output and side effects**: Returns `None` implicitly. Private disk state contains `partitions`, `others`, and any classified `system` and `boot` devices; each device has `name`, `fstype`, `mount_points`, `category` and `total`. Public inventory receives CPU `count`, `cores`, `brand`, memory and swap `total`, disk category totals and name-sorted `partitions`, and `boot_time` (`collector.py:148-161`, `collector.py:163-217`).

**Errors**: There is no local exception handler; errors from the psutil, platform or CPU-info calls propagate (`collector.py:135-217`).

### `_update_nvml_static_info`

Source: `collector.py:220-249` <!-- code: e7a5cc1b8743 -->

| | |
| --- | --- |
| Called by | `init` (`collector.py:36`) |
| Calls | NVML system version, device count, handle, name and memory functions |

**Steps**
1. Decode driver and NVML versions; for each device collect index, decoded name, memory total and handle (`collector.py:221-237`).
2. Publish GPU versions and devices; keep handles in private state (`collector.py:238-249`).

**Pseudo-code**
```text
read driver and NVML versions
for each device index: collect name, total memory and handle
save public GPU inventory and private handles
```

**Branches and errors**
| Line | Branch | When | What happens |
| --- | --- | --- | --- |
| `collector.py:226` | loop | Each device index | Append inventory and handle. |

### `_update_acl_static_info`

Source: `collector.py:252-276` <!-- code: cf67ad0e9bee -->

| | |
| --- | --- |
| Called by | `init` (`collector.py:44`) |
| Calls | `pyacl.get_driver_version`, `pyacl.get_acl_version`, `pyacl.get_device_count`, `pyacl.get_device_name`, `pyacl.get_device_memory_info` |

**Steps**
1. Read driver and ACL versions and count, then build each device's index, name and total memory (`collector.py:253-266`).
2. Store NPU inventory publicly and initialize an empty private NPU dictionary (`collector.py:267-276`).

**Pseudo-code**
```text
read driver and ACL versions and device count
for each device index: collect name and total memory
save public NPU inventory and empty private NPU state
```

**Branches and errors**
| Line | Branch | When | What happens |
| --- | --- | --- | --- |
| `collector.py:257` | loop | Each device index | Append inventory. |

### `_get_status_psutil`

Source: `collector.py:279-315` <!-- code: b34100b1b9b1 -->

| | |
| --- | --- |
| Called by | `get_status` (`collector.py:81`) |
| Calls | `psutil.virtual_memory`, `psutil.disk_usage`, `psutil.cpu_percent` |

**Steps**
1. Get current memory and, for configured system and boot devices, disk usage at the first mount (`collector.py:280-290`).
2. Sum total and free space for other devices; when total is positive calculate aggregate used percentage rounded to one decimal (`collector.py:291-301`).
3. Return CPU and memory percentages plus the three disk categories, using `None` for unavailable categories (`collector.py:302-315`).

**Pseudo-code**
```text
read memory
if system or boot device exists: collect its percentage
sum total and free for other devices
if total > 0: others percent = round(1000 * (1 - free / total)) / 10
return cpu, memory and disk percentages
```

**Branches and errors**
| Line | Branch | When | What happens |
| --- | --- | --- | --- |
| `collector.py:283` | if | System device exists | Read system percentage. |
| `collector.py:288` | if | Boot device exists | Read boot percentage. |
| `collector.py:294` | loop | Each other device | Accumulate usage. |
| `collector.py:298` | if | Total positive | Calculate other percentage; otherwise `None`. |

### `_get_full_status_psutil`

Source: `collector.py:318-421` <!-- code: bb1f428a8465 -->

| | |
| --- | --- |
| Called by | `get_full_status` (`collector.py:90`) |
| Calls | `psutil.virtual_memory`, `psutil.swap_memory`, `psutil.disk_usage`, `psutil.process_iter`, `psutil.cpu_percent`, `psutil.users` |

**Steps**
1. Collect each partition's free, used and percent values, and derive system, boot and aggregate other percentages (`collector.py:319-346`).
2. Under the process lock, clear and repopulate the process cache by PID with `pid`, `name`, `username`, `cmdline`, `ppid`, `status`, `cpu_times`, `cpu_percent`, `memory_info` and `memory_percent`. Replace CPU times with a rounded user-plus-system `total`, memory info with `rss`, `vms` and optional `shared`, and round memory percent to one decimal (`collector.py:348-364`).
3. Select up to 30 processes with positive CPU or memory percentage, sorted descending; construct memory usage and, on Linux, buffers and cached values and percentages (`collector.py:365-383`).
4. Return basic CPU, memory and disk values and full per-CPU, memory, swap, partition and logged-in user data (`collector.py:385-421`).

**Pseudo-code**
```text
read memory and swap
for each partition: record usage, categorize system, boot or other
if other total > 0: calculate aggregate percentage
under lock: clear cache; for each process normalize CPU times, rss/vms,
  optional shared and memory percent, then store by pid
select top 30 positive CPU and memory processes
build memory status; on Linux include buffers and cache
return basic status and full CPU, memory, swap, disks and users
```

**Branches and errors**
| Line | Branch | When | What happens |
| --- | --- | --- | --- |
| `collector.py:329` | loop | Each partition | Record and categorize usage. |
| `collector.py:336` | if | Matches system device | Set system percentage. |
| `collector.py:338` | elif | Matches boot device | Set boot percentage; otherwise aggregate as other. |
| `collector.py:343` | if | Other total positive | Calculate percentage, else leave `None`. |
| `collector.py:350` | loop | Each process | Normalize and cache attributes. |
| `collector.py:360` | if | Memory info has `shared` | Include shared bytes. |
| `collector.py:365-366` | filter | CPU percent positive | Include in descending CPU list, capped at 30; exclude otherwise. |
| `collector.py:367-368` | filter | Memory percent positive | Include in descending memory list, capped at 30; exclude otherwise. |
| `collector.py:379` | if | Linux | Include buffers and cached values. |

**Output and side effects**: Returns `basic` CPU and memory percentages and disk category percentages, and `full` per-CPU percentages and top CPU processes, memory `available`, `used`, `free`, `used_percent`, `free_percent` and top processes, swap `free` and `percent`, partition `free`, `used`, `percent`, and user `name`, `terminal`, `host`, `started`, `pid`. Linux adds memory `buffers`, `cached` and their percentages. It replaces the shared process cache (`collector.py:329-364`, `collector.py:370-421`).

**Errors**: No exception is caught here; lookup, library and arithmetic errors propagate, including division by zero if `vm.total` is zero (`collector.py:329-421`).

### `_get_status_nvml`

Source: `collector.py:424-440` <!-- code: af51087bbe93 -->

| | |
| --- | --- |
| Called by | `get_status` (`collector.py:83`) |
| Calls | `pynvml.nvmlDeviceGetUtilizationRates`, `pynvml.nvmlDeviceGetMemoryInfo`, `pynvml.nvmlDeviceGetComputeRunningProcesses` |

**Steps**
1. For each stored GPU handle, read utilization, memory and compute processes; append GPU and memory utilization, used-memory percentage truncated to one decimal, and process count (`collector.py:425-436`).
2. Return the devices list (`collector.py:437-440`).

**Pseudo-code**
```text
for each GPU handle:
  read utilization, memory and compute processes
  append utilization, int(1000 * used / total) / 10 and process count
return devices
```

**Branches and errors**
| Line | Branch | When | What happens |
| --- | --- | --- | --- |
| `collector.py:426` | loop | Each stored GPU handle | Collect one status entry. |

### `_get_full_status_nvml`

Source: `collector.py:443-499` <!-- code: 85a95d74b994 -->

| | |
| --- | --- |
| Called by | `get_full_status` (`collector.py:92`) |
| Calls | NVML utilization, memory, processes, fan, temperature, performance and power functions |

**Steps**
1. For each GPU handle, collect GPU and memory utilization, memory and compute process data; the basic entry's memory percentage is `int(1000.0 * used / total) / 10.0` and its `processes` is the count (`collector.py:444-456`).
2. Under the process lock, retrieve each process by PID from the host cache without a guard, attach GPU memory, and sort descending by GPU memory with falsy values treated as zero; a missing PID raises `KeyError` (`collector.py:457-463`).
3. Build the full entry with free and used memory and processes. Try fan speed, temperature, performance state and power usage/limit separately, omitting a field when its call raises `NVMLError_NotSupported` (`collector.py:464-490`).
4. Return basic and full device lists (`collector.py:491-499`).

**Pseudo-code**
```text
for each GPU handle:
  collect utilization, memory and processes
  append basic utilization, int(1000.0 * used / total) / 10.0 and process count
  under lock: for each process look up PID (missing raises KeyError)
    attach gpu_memory and append cached process
  sort processes by GPU memory descending
  build full entry with memory and processes
  independently try fan, temperature, performance and power
  ignore NotSupported for each optional metric
return basic and full devices
```

**Branches and errors**
| Line | Branch | When | What happens |
| --- | --- | --- | --- |
| `collector.py:446` | loop | Each GPU handle | Build basic and full entries. |
| `collector.py:459` | loop | Each GPU process | Attach GPU memory to cached PID. |
| `collector.py:460` | error | PID absent from process cache | Unguarded lookup raises `KeyError`. |
| `collector.py:463` | or | GPU memory is falsy | Sort using zero; otherwise use GPU memory. |
| `collector.py:473` | except | Fan speed unsupported | Omit fan speed. |
| `collector.py:477` | except | Temperature unsupported | Omit temperature. |
| `collector.py:481` | except | Performance state unsupported | Omit performance. |
| `collector.py:488` | except | Power unsupported | Omit power. |

**Output and side effects**: Returns `basic.devices` with utilization, memory percentage and process count, and `full.devices` with memory free/used, sorted process list and supported optional metrics; cached process records are mutated with `gpu_memory` (`collector.py:450-499`).

**Errors**: `NVMLError_NotSupported` is swallowed separately for each optional metric; missing cached PIDs raise `KeyError`, zero memory total can raise `ZeroDivisionError`, and other errors are not caught here (`collector.py:450-488`).

### `_get_status_acl`

Source: `collector.py:502-517` <!-- code: 5e38b664e355 -->

| | |
| --- | --- |
| Called by | `get_status` (`collector.py:85`) |
| Calls | `pyacl.get_device_utilization_rates`, `pyacl.get_device_memory_info` |

**Steps**
1. For every public NPU device, read utilization and memory by index and append cube, vector, AICPU and truncated used-memory percentage (`collector.py:503-513`).
2. Return the device list (`collector.py:514-517`).

**Pseudo-code**
```text
for each NPU device:
  read utilization and memory by index
  append utilization and int(1000 * (1 - free / total)) / 10
return devices
```

**Branches and errors**
| Line | Branch | When | What happens |
| --- | --- | --- | --- |
| `collector.py:504` | loop | Each NPU device | Collect one entry. |

### `_get_full_status_acl`

Source: `collector.py:520-549` <!-- code: e541d6cbe5ac -->

| | |
| --- | --- |
| Called by | `get_full_status` (`collector.py:96`) |
| Calls | `pyacl.get_device_utilization_rates`, `pyacl.get_device_memory_info` |

**Steps**
1. For each NPU read utilization and memory, append a basic entry with utilization and truncated used percentage, and a full entry with free and used memory (`collector.py:521-540`).
2. Return both device lists (`collector.py:541-549`).

**Pseudo-code**
```text
for each NPU device:
  read utilization and memory
  append basic utilization and used percentage
  append full free and total minus free memory
return basic and full devices
```

**Branches and errors**
| Line | Branch | When | What happens |
| --- | --- | --- | --- |
| `collector.py:523` | loop | Each NPU device | Collect basic and full entries. |

## Module-level code

A logger, flags, dictionaries and lock are constructed at import (`collector.py:14-23`).

## Surprises

The detailed GPU status looks up each GPU process in the previously populated process dictionary (`collector.py:457-462`); an absent PID raises a lookup error.

<!-- cites app.py@5affa67a1401b461ab9e91048648ea5414a5bbed -->

<!-- cites collector.py@514f64300dad6e4590f02b7fe62df6de66da6cb1 -->

<!-- cites repository.py@9971e377e10a3bc25ee3dca59457f1fc16379ab6 -->
