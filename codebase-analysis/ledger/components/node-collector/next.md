```text
NEXT PACKET 3 of 13 (2 done, 15%; 2 in this chat, budget 6)
Component: node-collector
Read:      pyacl.py lines 1-172 (of 172), in full
Model tier: high (large or dense source; read in slices)
Write:     codebase-analysis/lld/node-collector/pyacl.md (create; right under its title: Source file: `pyacl.py`)
Templates: references/templates-common.md (Front matter); references/templates-component.md (module and function cards)

To do in this packet (18):
  - no page declares this file
  - card `ACLError` (class, lines 13-14) - branch lines to cite: none; calls: none; stamp `<!-- code: 16bb245656eb -->`: not named on the page
  - card `ACLDeviceUtilizationRate` (class, lines 17-21) - branch lines to cite: none; calls: none; stamp `<!-- code: d19551eeb200 -->`: not named on the page
  - card `ACLDeviceUtilizationRate.__init__` (method, lines 18-21) - branch lines to cite: none; calls: none; stamp `<!-- code: 89ed45100d7b -->`: not named on the page
  - card `ACLDeviceMemoryInfo` (class, lines 24-27) - branch lines to cite: none; calls: none; stamp `<!-- code: a1c369dd0d62 -->`: not named on the page
  - card `ACLDeviceMemoryInfo.__init__` (method, lines 25-27) - branch lines to cite: none; calls: none; stamp `<!-- code: 573a8568f752 -->`: not named on the page
  - card `ensure_loaded` (function, lines 30-37) - branch lines to cite: 33, 34; calls: `wraps`, `f`, `ACLError`; stamp `<!-- code: a89782d19fdf -->`: not named on the page
  - card `acl_init` (function, lines 40-57) - branch lines to cite: 46, 47, 50, 53, 54, 55, 56; calls: `ACLError`, `acl.init`, `isinstance`; stamp `<!-- code: f086a47b148b -->`: not named on the page
  - card `acl_shutdown` (function, lines 60-73) - branch lines to cite: 64, 65, 69, 70, 71, 72; calls: `_reset_device`, `acl.finalize`, `ACLError`, `isinstance`; stamp `<!-- code: 54a8f089250f -->`: not named on the page
  - card `get_driver_version` (function, lines 76-84) - branch lines to cite: 78, 82; calls: `os.path.join`, `os.path.exists`, `open`, `().strip`, `f_in.read`, `version_info.startswith`, `version_info.split`; stamp `<!-- code: 2cdda2e4919a -->`: not named on the page
  - card `get_acl_version` (function, lines 87-95) - branch lines to cite: 91, 92, 93, 94; calls: `acl.get_version`, `ACLError`, `str`, `isinstance`, `join`; stamp `<!-- code: c961d54bf641 -->`: not named on the page
  - card `get_device_count` (function, lines 98-108) - branch lines to cite: 102, 103, 104, 105, 106, 107; calls: `acl.rt.get_device_count`, `ACLError`, `str`, `isinstance`; stamp `<!-- code: 84dd9f2d4ed9 -->`: not named on the page
  - card `_set_device` (function, lines 110-117) - branch lines to cite: 114, 115, 116, 117; calls: `acl.rt.set_device`, `_loaded_device_indices.add`, `ACLError`, `str`, `isinstance`; stamp `<!-- code: 7882161e2b56 -->`: not named on the page
  - card `_reset_device` (function, lines 119-128) - branch lines to cite: 120, 125, 126, 127, 128; calls: `acl.rt.reset_device`, `_loaded_device_indices.remove`, `ACLError`, `str`, `isinstance`; stamp `<!-- code: bf1ce3155c79 -->`: not named on the page
  - card `get_device_name` (function, lines 131-137) - branch lines to cite: 135, 136; calls: `acl.get_soc_name`, `ACLError`, `str`; stamp `<!-- code: 8aa46410ca9d -->`: not named on the page
  - card `get_device_memory_info` (function, lines 140-151) - branch lines to cite: 145, 146, 147, 148; calls: `_set_device`, `acl.rt.get_mem_info`, `ACLError`, `str`, `isinstance`, `ACLDeviceMemoryInfo`; stamp `<!-- code: 33ca5b730fee -->`: not named on the page
  - card `get_device_utilization_rates` (function, lines 154-167) - branch lines to cite: 158, 159, 160, 161; calls: `acl.rt.get_device_utilization_rate`, `ACLError`, `str`, `isinstance`, `ACLDeviceUtilizationRate`; stamp `<!-- code: 196c2eb808a5 -->`: not named on the page
  - card `get_running_processes` (function, lines 170-172) - branch lines to cite: 172; calls: `NotImplementedError`; stamp `<!-- code: 0557a7f813f1 -->`: not named on the page

When every item is written, write one line to the user, and run next.py again.
Write only under lld/node-collector/, lld/api/node-collector/ and ledger/components/node-collector/: other components run in parallel.
Keep going: run next.py after every packet until it prints NEW CHAT or COMPONENT DONE. Do not end your turn in between.
Command: python3 -I .github/skills/analyzing-a-codebase/scripts/next.py --repo . --analysis codebase-analysis --depth deep --component node-collector
NOT COMPLETE: 0 of 4 components done, 1 of 20 source files have a page, 36 inventoried source files including 16 unreadable, markup/style or deliberately skipped, assembly not run (13 whole-system pages missing), gate not passed yet. Continue with next.py (in a new session when this one ends); do not report the analysis as complete.
```
