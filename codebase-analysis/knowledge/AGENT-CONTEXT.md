# smonitor: agent context

Generated from the analysis of 2026-12-01, depth deep. The code is the source of truth:
open the cited lines before acting on any statement here.

Limits: Calls through dynamic dispatch, callbacks, reflection, string-built names or another language are not represented fully in the graph; an absent `CALLS` edge is not proof of no call. `name-unique` and `analysis` edges are leads whose resolution and content must be checked. The graph and chunks describe the snapshot in the analysis front page; after code changes, refresh the inventory, revise pages, and rebuild the knowledge outputs.

## What the system is

`smonitor` is a host-monitoring application whose browser interface displays host telemetry and offers host and server update controls (`app.py:90-181`, `static/ui/home.html:46-83`). Its users are operators who open the monitor UI and interact with host and server views (`static/ui/home.html:46-83`, `static/ui/footer.html:14-16`). The four documented components are the Flask/Socket.IO `monitor-app`, the in-process `node-collector`, the Flask `manager`, and the browser-side `web-frontend` (`app.py:90-105`, `collector.py:26-47`, `manager.py:15-42`, `static/index.html:12-25`). The monitor serves HTTP and Socket.IO, can collect on its own host or poll configured remote nodes, and delegates restart operations to a manager process (`app.py:334-353`, `app.py:376-411`, `app.py:328-331`). Runtime configuration and generated Supervisor definitions are files; host, client, retry and collector process state is held in each process's memory, and no first-party database schema is defined in the inspected code (`app.py:21-29`, `app.py:44-49`, `collector.py:18-23`, `supervisor-conf-gen.py:35-42`).

## Components

| Component | Responsibility | Entry points | Key files | Page |
| --- | --- | --- | --- | --- |
| `monitor-app` | Serves UI, configuration, telemetry and update routes; coordinates Socket.IO clients and local/remote polling. | Flask routes, Socket.IO handlers, direct `app.py` startup. | `app.py`, `repository.py`, `loggers.py` | `lld/monitor-app/README.md` |
| `node-collector` | Gathers static host inventory and basic/detailed CPU, memory, disk, process, GPU and NPU information. | Imported functions; `app.py` calls `collector.init()`. | `collector.py`, `pyacl.py`, `stubs/acl/` | `lld/node-collector/README.md` |
| `manager` | Serves a status page and restart route; starts the monitor child or invokes Supervisor and generates Supervisor configuration. | Flask `/` and `/restart`; `supervisor-conf-gen.py`. | `manager.py`, `supervisor-conf-gen.py` | `lld/manager/README.md` |
| `web-frontend` | Renders host telemetry and triggers server/host actions in the browser. | `static/index.html`, AngularJS routes and controllers. | `static/index.html`, `static/js/app.js`, `static/js/app.coffee`, `static/ui/` | `lld/web-frontend/README.md` |

## Where to look

| To find | Look in |
| --- | --- |
| A route's behavior | `lld/api/<component>/routes.md`, then the handler card in its module page. |
| A function | `knowledge/symbol-index.json` for its card and chunk; open its cited source lines before acting. |
| What telemetry/configuration contains and who reads it | `lld/data-dictionary.md`, then the corresponding component page. |
| What calls what | `knowledge/graph.json` for `CALLS`, `HANDLED_BY`, `READS` and `WRITES`; follow up in source because dynamic and cross-language calls can be missing. |
| Settings and environment variables | `reference/configuration.md`; runtime reads are in `app.py` and `manager.py`, and OAuth example consumption is external/unconfirmed. |
| Browser behavior or host views | `lld/web-frontend/README.md` and its linked JavaScript, CoffeeScript and template pages. |
| Local metrics, accelerator behavior and process payloads | `lld/node-collector/README.md`, `collector.py` and `pyacl.py` pages. |
| Deployment and service interactions | `hld/02-architecture.md`, `hld/03-integrations.md` and `hld/06-cross-cutting.md`. |

## Domain vocabulary

- **Basic status:** Compact CPU, memory, disk and available accelerator snapshot from `get_status` (`collector.py:80-86`).
- **Full status:** Detailed CPU/process, memory, swap, partition, user and optional accelerator data (`collector.py:88-99`).
- **Host group:** A configured group of remote host names and addresses used in app mode (`config_app.json:19-25`, `app.py:372-375`).
- **`host_info`:** In-memory map of static information for remote hosts (`app.py:44-49`, `app.py:392-396`).
- **`monitor-app`:** Flask and Socket.IO coordinator serving browser and telemetry interfaces (`app.py:90-105`, `app.py:184-185`).
- **App mode:** `monitor.mode == 'app'`; enables OAuth setup and remote-host collection (`app.py:67-75`, `app.py:336-340`).
- **Node/local mode:** Any non-`app` monitor mode selects local collector status in the worker (`app.py:336-353`).
- **`node-collector`:** In-process library for platform, host and accelerator collection (`collector.py:26-47`, `collector.py:80-99`).
- **NVML:** NVIDIA library path used for optional GPU initialization and status (`collector.py:32-39`, `collector.py:424-429`).
- **ACL:** Accelerator runtime wrapper for optional NPU operations (`collector.py:40-47`, `pyacl.py:40-57`).
- **Package label:** Git-derived revision description included in static collector information (`collector.py:102-108`, `repository.py:4-5`).
- **`manager`:** Flask service controlling monitor restart behavior (`manager.py:15-42`).
- **Self mode:** Manager kills an existing child if present and starts `app.py` (`manager.py:45-50`).
- **Supervisor mode:** Manager runs `supervisorctl restart smonitor` (`manager.py:33-37`).
- **`full_status` subscription:** Browser request for a selected host's detailed event stream (`static/js/app.js:738-748`, `static/js/app.js:786-796`).
- **`auth_connect`:** External package imported to initialize OAuth and provide login behavior (`app.py:67-71`).
- **`web-frontend`:** AngularJS browser UI that uses HTTP and Socket.IO to communicate with `monitor-app` (`static/index.html:12-25`, `static/js/app.js:390-475`).

## Rules the code enforces

1. The monitor app initializes its collector before serving requests (`app.py:486-492`).
2. In app mode, OAuth is initialized and provides `requires_login`; other monitor modes use a pass-through decorator (`app.py:59-75`).
3. Monitor information/status routes return unencrypted data only for loopback requests; a truthy `encrypted` query selects encrypted output (`app.py:108-141`).
4. The monitor update path avoids a pull when the current runtime label already matches latest; it schedules a restart after a successful pull (`app.py:157-174`).
5. In app mode, remote full status is requested only for hosts with a full-status room subscriber (`app.py:376-390`).
6. Remote polling represents connection, status, decryption and parsing failures as typed error objects (`app.py:433-483`).
7. Remote poll retry wait doubles up to a cap of 20; the retry counter is decremented within the worker loop (`app.py:397-411`).
8. In non-app mode, the status worker obtains local basic status, and obtains full status when the local room has a subscriber (`app.py:336-353`).
9. A host update waits up to five polling intervals for the updated latest label (`app.py:274-296`).
10. Collector initialization marks accelerator availability based on its NVML/ACL initialization path (`collector.py:26-47`).
11. CD-ROM and `/dev/loop` partitions are skipped and remaining mounts are grouped by device (`collector.py:143-157`).
12. Linux root/EFI and Windows `C:\` mounts are assigned system/boot categories; remaining devices are aggregated (`collector.py:163-191`).
13. Other-disk used percentage is calculated only for positive total capacity and rounded to one decimal (`collector.py:291-301`).
14. GPU or NPU status sections are included only when their corresponding initialization flag is true (`collector.py:80-99`).
15. Detailed top CPU and memory process lists keep at most 30 entries with positive percentages (`collector.py:365-368`).
16. ACL calls protected by `ensure_loaded` reject calls unless the ACL wrapper has initialized (`pyacl.py:30-35`).
17. ACL numeric operations require a zero return code; device count must also be a nonnegative integer (`pyacl.py:98-108`).
18. Manager self mode kills a previous child before launching `app.py` (`manager.py:45-50`).
19. Manager supervisor mode runs `supervisorctl restart smonitor`; unsupported modes raise an error (`manager.py:29-40`).
20. The frontend maps absent percentages to `N/A`, then applies `warning` at 80 and `danger` at 90 (`static/js/app.js:68-79`).

## Conventions

The service is split into plain Python modules: `app.py` owns HTTP and Socket.IO coordination, `collector.py` owns host collection, `manager.py` owns process restart, and smaller modules isolate Git operations, logging and ACL wrapper behavior (`app.py:1-19`, `collector.py:1-17`, `manager.py:1-10`, `repository.py:1-15`, `loggers.py:1-10`, `pyacl.py:1-14`). Preserve those responsibilities when changing behavior: keep web policy and transport in the app, collection details in the collector, and restart choices in the manager.

The app and manager load a runtime `config.json` from their working directory; shipped app/node/OAuth JSON files are examples, not proof of live runtime defaults (`app.py:21-29`, `manager.py:8-10`, `oauth.config.example.json:2-25`). Do not copy secret values into analysis, logs or examples; the app reads `server.secret` and `security.secret` as sensitive configuration (`app.py:31-32`, `app.py:51-56`). Browser settings arrive through `/api/config` (`app.py:96-105`, `static/js/app.js:690-702`).

HTTP routes are registered with Flask decorators; Socket.IO event handlers are registered with `@socket_io.on(...)` and emit room/event updates (`app.py:90-181`, `app.py:184-308`). When extending these paths, check authentication at the server handler, not only in a browser confirmation. Keep status payloads compatible with both local collection and remote polling, and update the data dictionary when fields or types change (`app.py:336-411`, `collector.py:80-99`).

Logging uses Python's `logging` configuration through `loggers.py`; selected Socket.IO loggers are raised to WARNING. The app records client events, worker timings and update failures; browser failures use `console.error` (`loggers.py:1-10`, `app.py:208-209`, `app.py:356-362`, `static/js/app.js:408-415`). Remote polling uses a connect/read timeout tuple and retry state, while the manager restart HTTP call has no explicit timeout in its call site (`app.py:336-340`, `app.py:397-411`, `app.py:328-331`). Preserve typed error distinctions and avoid assuming external framework behavior not shown by source (`app.py:443-483`, `manager.py:38-42`).

No in-repository test files matching the recorded Python test patterns, build manifest, deployment manifest or `.github/workflows` directory were found (inferred: repository search recorded in `progress.md` under Sweep). Dependency versions are unpinned in `requirements.txt`; do not assume a tested production runtime version (`requirements.txt:1-9`).

## Hazards

- The monitor's `/api/self_restart` and manager's `/restart` handlers have no `requires_login` or handler-level authorization check. Browser confirmation is not server-side authorization (`app.py:177-181`, `manager.py:29-42`, `static/js/app.js:431-436`).
- `Socket.IO` is configured with wildcard allowed origins (`app.py:41`). Review origin policy and event authorization together when changing realtime interfaces.
- Remote monitor requests and the manager restart call use `http://` URLs; the source does not establish TLS termination elsewhere (`app.py:328-331`, `app.py:433-442`).
- Detailed telemetry includes process identity, command lines, usernames and host data. Keep access controls and payload exposure in view (`collector.py:350-352`, `collector.py:412-418`, `app.py:132-141`).
- `auth_connect` implementation and provider policy are external. The checked-in OAuth configuration is an example and the app does not show that it reads the file (`app.py:67-71`, `oauth.config.example.json:2-25`).
- A package-label lookup failure is logged and swallowed, but later app code indexes the `package` key (`collector.py:102-108`, `app.py:101`, `app.py:324`).
- Manager error handling returns `(500, response)`, unlike monitor handlers that return `(response, 500)`; do not infer framework conversion from these tuples without verifying it (`manager.py:38-42`, `app.py:151-154`).
- The Supervisor generator names `smonitor.py`, while the self-mode manager starts `app.py` (`supervisor-conf-gen.py:18-23`, `manager.py:45-50`).
- Collector caches, client state and host retry state are process-local. A process restart discards these transient values (`app.py:44-49`, `app.py:334-430`, `collector.py:18-23`).
- Frontend size formatting advances a unit at 1000 but divides by 1024; changes should preserve or intentionally reconcile this behavior (`static/js/app.js:49-65`).
- The repository does not define a first-party database, shared cache or deployment topology; do not assume persistence or replicas (`app.py:44-49`, `collector.py:18-23`, `progress.md` records the repository search).

## Open questions

No person-only questions were identified in the component handoffs. Do not infer the external OAuth package's configuration loading or provider policy from its example file; those details are not established in this repository (`app.py:67-71`, `oauth.config.example.json:2-25`). See the [open-question register](../reference/open-questions.md).

<!-- cites app.py@5affa67a1401b461ab9e91048648ea5414a5bbed -->

<!-- cites collector.py@514f64300dad6e4590f02b7fe62df6de66da6cb1 -->

<!-- cites config_app.json@b824f45db61b467e0338d253d9f126fd879762ac -->

<!-- cites loggers.py@dbf7ff188e1d5df0aaa9e3220f979dfa63e1a687 -->

<!-- cites manager.py@7347ce3df1490ae0cbd23ab9eee90612272f7fed -->

<!-- cites oauth.config.example.json@22944075a02cdb87a18359ddd7828126c433f87e -->

<!-- cites pyacl.py@c105d7216d4b8b2ecde03ca0a92d75b8379fa3ae -->

<!-- cites repository.py@9971e377e10a3bc25ee3dca59457f1fc16379ab6 -->

<!-- cites requirements.txt@b4e7df2fc25888bcfb53c323f59acbff1e81d638 -->

<!-- cites static/index.html@9aa2ad762e0f95e4083b9e16da838e5003e0f965 -->

<!-- cites static/js/app.js@8eda678b61802d475d69d150b02c62d2b9b7447f -->

<!-- cites static/ui/footer.html@813d9c4d1f9f677b286dca6c8c019564e3083493 -->

<!-- cites static/ui/home.html@9a3f00ce3739e0506a0a1ac3fceabdeeea121a52 -->

<!-- cites supervisor-conf-gen.py@edbf617e3af22b5520a74a12fe1c357c3be68d65 -->
