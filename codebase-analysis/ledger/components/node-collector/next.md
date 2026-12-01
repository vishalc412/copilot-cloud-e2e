```text
NEXT PACKET 1 of 13 (0 done, 0%; 0 in this chat, budget 6)
Component: node-collector
Read:      collector.py lines 1-423 (of 549), in full
Large packet: read and take notes in roughly 400-line slices. Keep one complete card and stamp per declaration. Rerun after all slices are covered.
Model tier: high (large or dense source; read in slices)
Write:     codebase-analysis/lld/node-collector/collector.md (create; right under its title: Source file: `collector.py`)
Templates: references/templates-common.md (Front matter); references/templates-component.md (module and function cards)

To do in this packet (13):
  - no page declares this file
  - card `init` (function, lines 26-47) - branch lines to cite: 37, 45; calls: `_update_package_info`, `_update_platform_info`, `_update_psutil_static_info`, `pynvml.nvmlInit`, `logger.info`, `_update_nvml_static_info`, `logger.warning`, `str`, `pyacl.acl_init`, `_update_acl_static_info`; stamp `<!-- code: c8a0c3d98c3c -->`: not named on the page
  - card `clean_up` (function, lines 50-73) - branch lines to cite: 54, 58, 63, 67; calls: `pynvml.nvmlShutdown`, `logger.info`, `logger.error`, `str`, `pyacl.acl_shutdown`; stamp `<!-- code: b7228b1aca4a -->`: not named on the page
  - card `get_static_info` (function, lines 76-77) - branch lines to cite: none; calls: `copy`; stamp `<!-- code: 3d7d633c7e25 -->`: not named on the page
  - card `get_status` (function, lines 80-86) - branch lines to cite: 82, 84; calls: `_get_status_psutil`, `_get_status_nvml`, `_get_status_acl`; stamp `<!-- code: 9c1fcb45063a -->`: not named on the page
  - card `get_full_status` (function, lines 89-99) - branch lines to cite: 91, 95; calls: `_get_full_status_psutil`, `_get_full_status_nvml`, `_get_full_status_acl`; stamp `<!-- code: d03e7dbe2f62 -->`: not named on the page
  - card `_update_package_info` (function, lines 102-108) - branch lines to cite: 107; calls: `repository.get_head`, `logger.error`, `str`; stamp `<!-- code: e924abaac3d2 -->`: not named on the page
  - card `_update_platform_info` (function, lines 111-132) - branch lines to cite: 116, 122, 124; calls: `platform.system`, `distro.name`, `distro.version`, `distro.os_release_attr`, `sys.getwindowsversion`, `str`; stamp `<!-- code: 9a96428fc9f6 -->`: not named on the page
  - card `_update_psutil_static_info` (function, lines 135-217) - branch lines to cite: 143, 144, 146, 149, 163, 166, 167, 171, 179, 180, 193; calls: `psutil.virtual_memory`, `psutil.swap_memory`, `psutil.disk_partitions`, `part.device.startswith`, `partitions.get`, `append`, `part.opts.split`, `platform.system`, `partitions.items`, `psutil.disk_usage`, `cpuinfo.get_cpu_info`, `update`, `psutil.boot_time`, `psutil.cpu_count`, `sorted`, `cpu_info.get`, `partitions.values`; stamp `<!-- code: 5dc2e82bb127 -->`: not named on the page
  - card `_update_nvml_static_info` (function, lines 220-249) - branch lines to cite: 226; calls: `().decode`, `pynvml.nvmlSystemGetDriverVersion`, `pynvml.nvmlSystemGetNVMLVersion`, `pynvml.nvmlDeviceGetCount`, `range`, `pynvml.nvmlDeviceGetHandleByIndex`, `pynvml.nvmlDeviceGetMemoryInfo`, `devices.append`, `devices_handles.append`, `pynvml.nvmlDeviceGetName`, `update`; stamp `<!-- code: e7a5cc1b8743 -->`: not named on the page
  - card `_update_acl_static_info` (function, lines 252-276) - branch lines to cite: 257; calls: `pyacl.get_driver_version`, `pyacl.get_acl_version`, `pyacl.get_device_count`, `range`, `pyacl.get_device_name`, `pyacl.get_device_memory_info`, `devices.append`, `update`; stamp `<!-- code: cf67ad0e9bee -->`: not named on the page
  - card `_get_status_psutil` (function, lines 279-315) - branch lines to cite: 283, 288, 294, 298; calls: `psutil.virtual_memory`, `get`, `psutil.disk_usage`, `round`, `psutil.cpu_percent`; stamp `<!-- code: b34100b1b9b1 -->`: not named on the page
  - card `_get_full_status_psutil` (function, lines 318-421) - branch lines to cite: 329, 336, 338, 343, 350, 360, 379; calls: `psutil.virtual_memory`, `psutil.swap_memory`, `get`, `items`, `psutil.disk_usage`, `round`, `_process_info.clear`, `psutil.process_iter`, `hasattr`, `sorted`, `filter`, `_process_info.values`, `platform.system`, `psutil.cpu_percent`, `psutil.users`; stamp `<!-- code: bb1f428a8465 -->`: not named on the page

When every item is written, write one line to the user, and run next.py again.
Write only under lld/node-collector/, lld/api/node-collector/ and ledger/components/node-collector/: other components run in parallel.
Keep going: run next.py after every packet until it prints NEW CHAT or COMPONENT DONE. Do not end your turn in between.
Command: python3 -I .github/skills/analyzing-a-codebase/scripts/next.py --repo . --analysis codebase-analysis --depth deep --component node-collector
NOT COMPLETE: 0 of 4 components done, 0 of 20 source files have a page, 36 inventoried source files including 16 unreadable, markup/style or deliberately skipped, assembly not run (13 whole-system pages missing), gate not passed yet. Continue with next.py (in a new session when this one ends); do not report the analysis as complete.
```
