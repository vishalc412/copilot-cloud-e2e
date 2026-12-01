# Risks and surprises

Ordered by security, data exposure, availability, correctness and maintainability.

| # | What | Why it matters | Evidence | Page |
| --- | --- | --- | --- | --- |
| 1 | `GET /api/self_restart` has no `requires_login` decorator; the browser's confirmation prompt does not authorize the server request. | A request can schedule a monitor restart without the route's own authentication check. | `app.py:177-181`, `static/js/app.js:431-436` | [Monitor API](../lld/api/monitor-app/routes.md#get-apiself_restart) |
| 2 | Manager `GET /restart` also has no handler-level authentication check. | A caller reaching the manager listener can request a process restart or Supervisor command. | `manager.py:29-42` | [Manager routes](../lld/api/manager/routes.md#get-restart) |
| 3 | Socket.IO is configured with `cors_allowed_origins='*'`. | The server accepts browser origins broadly; this setting is not a substitute for authorization. | `app.py:41` | [Monitor app](../lld/monitor-app/app.md) |
| 4 | Remote monitor requests and the manager restart request construct `http://` URLs. | These service calls do not provide transport encryption at the application layer; any TLS termination is outside the inspected code. | `app.py:328-331`, `app.py:433-442` | [Integrations](../hld/03-integrations.md) |
| 5 | Detailed status includes process command lines, usernames and host data. | Treat full telemetry as sensitive and restrict who can access it; the collector itself does not enforce the HTTP policy. | `collector.py:350-352`, `collector.py:412-418`, `app.py:132-141` | [Data dictionary](../lld/data-dictionary.md#in-memory-data-and-payloads) |
| 6 | OAuth implementation and provider policy are in external `auth_connect`; the checked-in OAuth JSON is an example, not read by `app.py` (inferred: the app initializes `auth_connect` but does not open this file). | Do not infer the provider endpoints, configuration loading or authorization policy from this example. | `app.py:67-71`, `oauth.config.example.json:2-25` | [Integrations](../hld/03-integrations.md) |
| 7 | A package-label lookup failure is logged and swallowed, but later callers index the missing `package` key. | A repository problem can surface later as a failure while building monitor configuration or static information. | `collector.py:102-108`, `app.py:101`, `app.py:324` | [Collector](../lld/node-collector/collector.md#get_static_info) |
| 8 | `supervisor-conf-gen.py` writes a command for `smonitor.py`, while self mode starts `app.py`. | The two restart arrangements use different entry-point names; confirm the intended file exists in the deployed checkout. | `supervisor-conf-gen.py:18-23`, `manager.py:45-50` | [Manager](../lld/manager/README.md) |
| 9 | Manager restart errors return `(500, response)` while monitor-app handlers return `(response, 500)`. | Framework tuple interpretation differs by ordering; manager error response behavior is not established by the handler alone. | `manager.py:38-42`, `app.py:151-154` | [Manager](../lld/manager/manager.md#restart) |
| 10 | Remote polling begins retry wait at one and decrements it in the same worker pass. | The effective first retry delay follows the worker loop, not an intuitive full one-interval wait. | `app.py:397-411` | [Monitor app](../lld/monitor-app/app.md#_collect_remote_status) |
| 11 | Frontend size formatting advances units at 1000 but divides by 1024. | Displayed size labels can differ from conventional decimal or binary unit conversion. | `static/js/app.js:49-65` | [Frontend](../lld/web-frontend/static__js__app.js.md#human_sizesize) |
| 12 | OAuth, manager, server and monitor settings are read from a runtime `config.json`; shipped JSON files are examples. | Runtime behavior depends on an external file in the process working directory, and example values are not authoritative deployment values. | `app.py:21-29`, `manager.py:8-10` | [Configuration](configuration.md) |
| 13 | Monitor caches, host retry maps and collector process details are held in process memory. | Restarting a process discards these transient caches; no first-party shared database or cache is defined. | `app.py:44-49`, `app.py:334-430`, `collector.py:18-23`, [database search](../progress.md#sweep) | [Data architecture](../hld/04-data-architecture.md) |
| 14 | The repository search found no first-party build/deployment manifest, test file matching `*test*.py`, or `.github/workflows` directory; dependency requirements are unpinned. | Local evidence does not establish a repeatable build/test/deployment pipeline or external test coverage. | [`progress.md` search record](../progress.md#sweep), `requirements.txt:1-9` | [Cross-cutting concerns](../hld/06-cross-cutting.md) |

<!-- cites app.py@5affa67a1401b461ab9e91048648ea5414a5bbed -->

<!-- cites collector.py@514f64300dad6e4590f02b7fe62df6de66da6cb1 -->

<!-- cites manager.py@7347ce3df1490ae0cbd23ab9eee90612272f7fed -->

<!-- cites oauth.config.example.json@22944075a02cdb87a18359ddd7828126c433f87e -->

<!-- cites requirements.txt@b4e7df2fc25888bcfb53c323f59acbff1e81d638 -->

<!-- cites static/js/app.js@8eda678b61802d475d69d150b02c62d2b9b7447f -->

<!-- cites supervisor-conf-gen.py@edbf617e3af22b5520a74a12fe1c357c3be68d65 -->
