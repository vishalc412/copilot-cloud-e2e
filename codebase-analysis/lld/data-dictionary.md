---
id: lld/data-dictionary
kind: data-dictionary
---
# Data dictionary

## Stores

| Store | Technology | Location or connection from | Owned by | Evidence |
| --- | --- | --- | --- | --- |
| Runtime configuration | JSON file `config.json` in the process working directory | Opened by `app.py` and `manager.py` | `monitor-app` and `manager` | `app.py:21-29`, `manager.py:8-10` |
| Process state | Python globals and worker-local dictionaries | Process memory | Each Python process | `app.py:44-49`, `app.py:334-430`, `collector.py:18-23`, `manager.py:7-12` |
| Supervisor program definitions | UTF-8 text files | `supervisor-conf/smonitor.conf` and `supervisor-conf/smonitor-manager.conf` | `supervisor-conf-gen.py` | `supervisor-conf-gen.py:35-42` |
| Persistent database or shared cache | Not found (inferred: the repository-wide search for `@Entity`, `@Table`, `SQLAlchemy`, `sqlite`, `CREATE TABLE`, `ALTER TABLE`, `Redis`, `S3Client`, `BlobServiceClient`, `mongoose`, `sequelize` and `prisma` had 4 matches, all in third-party files) | — | — | The search result is recorded in [progress](../progress.md#sweep) |

## Configuration files

| File | Contents | Read by runtime? | Evidence |
| --- | --- | --- | --- |
| `config.json` | Server, manager, security and monitor settings | Yes. `app.py` loads it when present; `manager.py` opens it at import. | `app.py:21-29`, `manager.py:8-10` |
| `config_app.json` | Example application-server configuration, including `server`, `manager`, `security` and `monitor` keys | Not by the shown runtime code; `app.py` names it as an example when `config.json` is missing. | `app.py:25-29`, `config_app.json:2-63` |
| `config_node.json` | Example node-server configuration with `server`, `manager`, `security` and `monitor` keys | Not by the shown runtime code; `app.py` names it as an example when `config.json` is missing. | `app.py:25-29`, `config_node.json:2-20` |
| `oauth.config.example.json` | Example OAuth enablement, whitelist, server endpoint paths, and client settings | Not read by `app.py`; its imported `auth_connect` package is external to this repository. | `app.py:67-71`, `oauth.config.example.json:2-25` |

No secret values are included here. The runtime keys read from `config.json` are:

| Key | Purpose and use | Evidence |
| --- | --- | --- |
| `server.host`, `server.port` | Bind the monitor listener; the manager also builds its monitor link from these values. | `app.py:490`, `manager.py:21-24`, `manager.py:56-57` |
| `server.secret` | Flask session secret. | `app.py:31-32` |
| `server.cookie_name`, `server.cookie_path`, `server.behind_proxy` | Optional cookie and client-address settings. | `app.py:34-39`, `app.py:195-198` |
| `security.secret` | Key material used to construct the Fernet cipher. | `app.py:51-56` |
| `monitor.mode`, `monitor.interval`, `monitor.host_groups` | Select authentication and local-versus-remote collection behavior, polling interval, and configured hosts. | `app.py:67-75`, `app.py:336-340`, `app.py:372-375` |
| `monitor.site_name` and remaining `monitor` entries | The `/api/config` response copies the monitor object and adds the listener port and package label. | `app.py:96-105` |
| `manager.host`, `manager.port` | Destination for the monitor restart request. | `app.py:328-331` |
| `manager.mode` | Select self-process or Supervisor restart behavior. | `manager.py:31-39`, `manager.py:53-54` |
| `monitor.host_groups[].hosts[]` | `name` identifies a host; `address` is its fallback address. Optional `api_address`, `api_port` and `port` override address or port selection. | `config_app.json:19-25`, `app.py:372-375`, `app.py:433-438` |

The two shipped examples use manager host `localhost`, port `6999` and mode `self` (`config_app.json:7-11`, `config_node.json:7-11`). The example OAuth file contains a client-secret field; no value is reproduced here (`oauth.config.example.json:18-25`).

## Files read and written

| File or path | Operation | Data | Evidence |
| --- | --- | --- | --- |
| `config.json` | Read at startup/import | Runtime JSON configuration | `app.py:21-24`, `manager.py:8-10` |
| `config_app.json`, `config_node.json` | Shipped as examples | Example configuration; not opened by the shown runtime path | `app.py:25-29`, `config_app.json:2-63`, `config_node.json:2-20` |
| `oauth.config.example.json` | Shipped as an example | OAuth endpoint and client configuration names | `app.py:67-71`, `oauth.config.example.json:2-25` |
| `/usr/local/Ascend/version.info` | Optional read | Driver version text; `get_driver_version` returns the value after `version=` or `None`. | `pyacl.py:6`, `pyacl.py:76-84` |
| `supervisor-conf/smonitor.conf` | Written by the generator | Main program, user, command, working directory and start/restart flags | `supervisor-conf-gen.py:6-14`, `supervisor-conf-gen.py:17-23`, `supervisor-conf-gen.py:35-40` |
| `supervisor-conf/smonitor-manager.conf` | Written by the generator | Manager program, user, command, working directory and start/restart flags | `supervisor-conf-gen.py:6-14`, `supervisor-conf-gen.py:26-32`, `supervisor-conf-gen.py:41-42` |
| Git working tree and refs | Read by `describe`/`fetch`; changed by `pull` | Current and fetched labels; update contents | `repository.py:4-15` |
| Browser static files | Served or loaded | `static/index.html`, scripts, stylesheets and UI templates | `app.py:90-93`, `static/index.html:12-25`, `static/js/app.js:13-29` |

## In-memory data and payloads

| Data | Fields or meaning | Produced, read or updated by | Evidence |
| --- | --- | --- | --- |
| Monitor client and host state | Socket clients, host information cache and connection worker state; host retry counters are local to the status worker. | `monitor-app` Socket.IO handlers and polling worker | `app.py:44-49`, `app.py:334-430` |
| Collector static information | Public package/platform/CPU/memory/swap/disk inventory and optional GPU/NPU device information; private disk mounts and device handles support collection. | `collector.init`, `get_static_info`, status functions | `collector.py:18-23`, `collector.py:72-99`, `collector.py:102-108`, `collector.py:112-136`, `collector.py:143-217`, `collector.py:426-450`, `collector.py:496-526` |
| Collector detailed process cache | Process records keyed by PID, with CPU, memory, process identity and optional GPU-memory fields. | Detailed host and GPU status collection | `collector.py:348-364`, `collector.py:457-462` |
| Basic status payload | CPU and memory percentages, system/boot/other disk percentages, and optional GPU/NPU device summaries. | `get_status` and remote status polling | `collector.py:80-86`, `collector.py:279-310`, `collector.py:426-441`, `collector.py:493-520` |
| Full status payload | `basic` plus detailed CPU/processes, memory, swap, disk partitions, users and optional GPU/NPU details. | `get_full_status`; sent to subscribed socket rooms | `collector.py:88-99`, `collector.py:310-425`, `collector.py:443-490`, `app.py:350-354`, `app.py:376-390` |
| Remote error object | `error.type`, `error.message`, and, for connection/decryption/parsing failures, `error.exception`. Types distinguish connection, non-200 response, decrypt and parse failures. | `_get_remote_data` | `app.py:433-483` |
| Manager restart response | Success is `{"success": true}`; caught errors are returned through an error response tuple. | `GET /restart` | `manager.py:29-42` |
| Browser view state | Configuration, host telemetry, connection flags and update state held in Angular scopes; not described as durable browser storage. | Frontend controllers and templates | `static/js/app.js:582-615`, `static/js/app.js:660-661`, `static/js/app.js:791-798` |

## Status and enum values

| Field | Values | Set or selected by | Meaning | Evidence |
| --- | --- | --- | --- | --- |
| `manager.mode` | `self`, `supervisor`; other values raise `RuntimeError` | `manager.py` startup and restart route | Process spawning versus `supervisorctl` restart | `manager.py:29-39`, `manager.py:53-54` |
| `monitor.mode` | `app` selects the app/auth and remote-host path; a non-`app` value selects the local path | Monitor initialization and status worker | Application-server versus node behavior | `app.py:67-75`, `app.py:336-353` |
| Frontend severity class | `N/A`, empty string, `warning`, `danger` | `percent_level` | Missing percentage and thresholds below 80, 80–under 90, and 90 or above | `static/js/app.js:68-79` |
| Remote `error.type` | `remote_connection`, `remote_status_request`, `remote_status_decryption`, `remote_status_parsing` | `_get_remote_data` | Distinguishes connection, HTTP status, decrypt and parse failure paths | `app.py:443-483` |

<!-- cites app.py@5affa67a1401b461ab9e91048648ea5414a5bbed -->

<!-- cites collector.py@514f64300dad6e4590f02b7fe62df6de66da6cb1 -->

<!-- cites config_app.json@b824f45db61b467e0338d253d9f126fd879762ac -->

<!-- cites config_node.json@1c791d40f8ef227fa13bfa143689be9acc41b07f -->

<!-- cites manager.py@7347ce3df1490ae0cbd23ab9eee90612272f7fed -->

<!-- cites oauth.config.example.json@22944075a02cdb87a18359ddd7828126c433f87e -->

<!-- cites pyacl.py@c105d7216d4b8b2ecde03ca0a92d75b8379fa3ae -->

<!-- cites repository.py@9971e377e10a3bc25ee3dca59457f1fc16379ab6 -->

<!-- cites static/index.html@9aa2ad762e0f95e4083b9e16da838e5003e0f965 -->

<!-- cites static/js/app.js@8eda678b61802d475d69d150b02c62d2b9b7447f -->

<!-- cites supervisor-conf-gen.py@edbf617e3af22b5520a74a12fe1c357c3be68d65 -->
