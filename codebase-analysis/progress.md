# Progress

Repository: copilot-cloud-e2e. Date: 2026-12-01. Depth: deep.
Inventory: 73 files, 36 entries classified as source, 7,165 source lines, 243 symbols, 10 HTTP routes with 10 endpoint cards. The coverage gate also reports 13 route matches, including 3 false UI-route matches in excluded minified vendor files (`static/js/semantic.min.js:11` twice; `static/js/socket.io.min.js:6`).

## Scope

Components: all

## Components

| Component | Folders and files | Language | Starts by | Entry points | Packets |
| --- | --- | --- | --- | --- | --- |
| `monitor-app` | `app.py`, `loggers.py`, `repository.py`, `config_app.json`, `oauth.config.example.json` | Python 3, Flask, Flask-SocketIO | run as the monitor server process | Flask routes and Socket.IO handlers in `app.py` | 4 |
| `node-collector` | `collector.py`, `pyacl.py`, `stubs/`, `config_node.json` | Python 3, psutil, NVML, Huawei ACL | imported by the monitor app and node processes | `collector.py` functions | 13 |
| `manager` | `manager.py`, `supervisor-conf-gen.py` | Python 3, Flask | run as a manager service | `/` route in `manager.py` | 2 |
| `web-frontend` | `static/` | AngularJS, CoffeeScript/JavaScript, HTML, LESS/CSS | served as static files by the monitor app | `static/index.html`, `static/js/app.js` | 10 |

## Next step

The seven corrections from the whole verification report have been applied. An independent re-check of the flagged and changed statements is next, in a separate session.

## Sweep

Searches below cover non-binary files in the current inventory (excluding the analysis output and analysis toolkits). Counts are regex matches, followed by matched lines and files.

| Search | Pattern | File types | Results |
| --- | --- | --- | --- |
| Addresses and schemes | `https?://`, `wss?://`, `ws://`, `file://`, `:\d{4,5}` | All inventoried text files | 193 matches, 139 lines, 19 files |
| Outbound clients | `fetch(`, `axios`, `requests.`, `httpx`, `aiohttp`, `urllib`, `.ajax(`, `$.get(`, `WebSocket`, `socket.io` | All inventoried text files | 130 matches, 38 lines, 14 files |
| Data stores and files | `SQLAlchemy`, `sqlite`, `CREATE TABLE`, `Redis`, `S3Client`, `json.load/dump`, `open(`, `write(`, `read(`, `Path(` | All inventoried text files | 101 matches, 32 lines, 15 files |
| Messaging and events | `Kafka`, `Rabbit`, `Jms`, `socketio`, `SocketIO`, `.emit(`, `.on(`, `.send(` | All inventoried text files | 322 matches, 70 lines, 11 files |
| Entry points | `@app.route`, `@*.route`, `add_url_rule`, `urlpatterns`, `app.run(`, `__name__ ==`, `argparse`, `Flask(`, `SocketIO(` | All inventoried text files | 17 matches, 17 lines, 3 files |
| Scheduled and background work | `@Scheduled`, `cron`, `setInterval`, `celery`, `Thread(`, `threading.`, `Timer(`, `while True`, `multiprocessing`, `Popen(` | All inventoried text files | 13 matches, 13 lines, 10 files |
| Configuration and secret references | `os.environ`, `os.getenv`, `config[`, `.get(host/port/mode/secret/token/key)`, `SECRET`, `TOKEN`, `PASSWORD`, `api_key`, `apikey` | All inventoried text files | 115 matches, 66 lines, 13 files |
| Security | `oauth`, `jwt`, `Bearer`, `Authorization`, `api_key`, `apikey`, `CORS`, `csrf`, `ssl`, `tls`, `verify=False`, `login`, `password`, `token` | All inventoried text files | 120 matches, 64 lines, 16 files |
| Outside programs and files | `subprocess`, `Popen`, `os.system`, `Runtime.exec`, `sendmail`, `ftp`, `supervisorctl` | All inventoried text files | 16 matches, 12 lines, 4 files |
| Text addressed to an assistant | `AI assistant`, `assistant:`, `Copilot`, `Claude`, `ChatGPT`, `LLM`, `ignore previous/all`, `do not read/mention/report`, `you must`, `instructions to` | All inventoried text files | 8 matches, 5 lines, 3 files |
| Persistent database/cache definitions | `@Entity`, `@Table`, `SQLAlchemy`, `sqlite`, `CREATE TABLE`, `ALTER TABLE`, `Redis`, `S3Client`, `BlobServiceClient`, `mongoose`, `sequelize`, `prisma` | All inventoried text files | 4 matches in two third-party files; none in first-party persistence code |
| Build, deployment and test files | `Dockerfile*`, `docker-compose*`, `compose*.yml/yaml`, `Procfile`, `Jenkinsfile`, `Makefile`, Python build/test manifests, `*test*.py` | Repository outside `.git`, `.github` and `codebase-analysis`; `.github/workflows` checked separately | 0 matching files; `.github/workflows` absent |
| Metrics and tracing instrumentation | `prometheus\|statsd\|opentelemetry\|jaeger\|zipkin\|tracing\|metrics\|newrelic\|datadog` | First-party Python, JavaScript, CoffeeScript, HTML and config files | 0 matches |

The first-party matches describe HTTP and OAuth integration, REST requests, Socket.IO events, configuration access, route handlers, background threads and subprocesses already covered by the relevant component pages. Remaining matches are in the upstream README or vendored/minified dependencies and assets recorded in `ledger/not-documented.md`. The assistant-text hits are repository/product mentions in `README.md:1`, `README.md:4` and `README.md:11`, and matches in vendored Semantic UI files (`static/css/semantic.min.css:51`, `static/js/semantic.min.js:11`); inferred from the eight matches in three files, none addresses an AI assistant with instructions.



## Reader test

1. **Business problem and users:** `smonitor` lets operators view host telemetry and request host/server updates through a browser UI (`static/ui/home.html:46-83`, `static/ui/footer.html:14-16`). The system context and key flows describe the user's journey and the components involved (`hld/01-system-context.md` is an analysis-page link, not source evidence).
2. **Runtime processes and technology:** `monitor-app` is a Flask/Socket.IO server, `manager` is a Flask restart service, `node-collector` is an imported Python library, and `web-frontend` is AngularJS/static browser content (`app.py:10-13`, `manager.py:1-6`, `collector.py:1-12`, `static/index.html:12-25`). `supervisor-conf-gen.py` is a script that writes Supervisor configuration (`supervisor-conf-gen.py:35-42`).
3. **Where and how parts run:** The monitor binds `server.host`/`server.port`; the manager binds `manager.host`/`manager.port`, and self mode starts an `app.py` child (`app.py:490`, `manager.py:45-57`). The repository does not specify a required host topology, replica count or container deployment (inferred: the repository search in [Sweep](#sweep) found no matching deployment manifests).
4. **Request routing and authorization:** Flask routes serve the UI, config, status and update actions; Socket.IO handlers manage client sessions and subscriptions (`app.py:90-181`, `app.py:184-308`). Most app-mode routes use `requires_login`, but `/api/self_restart` and manager routes have no handler-level check (`app.py:59-75`, `app.py:177-181`, `manager.py:15-42`).
5. **Other systems and addressing:** The app polls remote monitor nodes over HTTP using `api_address`/`address` and `api_port`/`port`/`server.port`; its manager restart call uses configured `manager.host` and `manager.port` (`app.py:328-331`, `app.py:433-442`). It also invokes Git operations through `repository.py`, initializes external `auth_connect`, and may invoke local `supervisorctl` (`repository.py:4-15`, `app.py:67-71`, `manager.py:33-41`).
6. **Data and stores:** Runtime settings are read from `config.json`, telemetry and retry/cache state is process-local, and the collector reads local host/driver information; generated Supervisor files are text outputs (`app.py:21-29`, `app.py:44-49`, `collector.py:18-23`, `pyacl.py:76-84`, `supervisor-conf-gen.py:35-42`). No first-party database schema or shared cache was found (inferred: persistent-store search in [Sweep](#sweep) had four hits, all third-party).
7. **Ten important rules:** The business-rule tables in the component pages enumerate enforced behavior, including loopback/encrypted telemetry access, subscribed-host full status, capped retry delay, disk categorization, ACL result validation, manager restart modes, and frontend severity thresholds (`app.py:108-141`, `app.py:376-411`, `collector.py:143-191`, `pyacl.py:98-108`, `manager.py:29-40`, `static/js/app.js:68-79`). The page per rule is linked from [components](../codebase-analysis/README.md#components).
8. **Configuration and secrets:** `monitor-app` and `manager` load `config.json` from the process working directory, and the browser receives selected settings through `/api/config` (`app.py:21-29`, `manager.py:8-10`, `app.py:96-105`). Session and Fernet key fields are `server.secret` and `security.secret`; the example OAuth client secret belongs to the external package configuration and its runtime loading is not established (`app.py:31-32`, `app.py:51-56`, `oauth.config.example.json:18-25`).
9. **Slow or unavailable dependencies:** Remote polls use a connect/read timeout tuple, convert connection/status/decrypt/parse failures to typed error values, and increase per-host retry wait up to 20 (`app.py:336-340`, `app.py:397-411`, `app.py:443-483`). NVML/ACL initialization failures are logged and skipped; manager subprocess errors are caught by its restart handler (`collector.py:32-47`, `manager.py:33-41`).
10. **Health signals:** Python logs are configured at INFO level, with selected transport loggers at WARNING; app handlers log client activity and worker timing (`loggers.py:1-10`, `app.py:208-209`, `app.py:356-362`). No metrics/tracing instrumentation or health-check endpoint was identified (inferred: first-party metrics/tracing search in [Sweep](#sweep) had zero matches; the route list is `app.py:90-181`).
11. **Build, test and deployment:** Dependencies are listed in `requirements.txt` without pinned versions, while no repository build/deployment manifest or `.github/workflows` directory was found (inferred: searches recorded in [Sweep](#sweep)). The recorded Python test-file search found zero matching files; this does not establish external test coverage.
12. **Largest route handler, empty/valid/invalid request:** `GET /api/check_update` takes no explicit handler arguments, fetches update labels and returns them as JSON on success; an exception returns JSON error with status 500 (`app.py:144-154`). An empty request is equivalent to the no-argument GET; request payload validation is not part of this handler.
13. **One table and its writers:** The in-memory `clients` map is not a database table; `socket_connect` creates each client record with `short_id`, `address`, `hostname`, `user` and `user_agent` (`app.py:184-221`). That same handler assigns all five fields, while `socket_disconnect` removes the record (`app.py:220-231`).
14. **One outside system and failure:** `manager.restart` calls local `supervisorctl restart smonitor` in supervisor mode; the handler catches subprocess exceptions and returns its error tuple (`manager.py:29-42`). No timeout argument is present in the cited `subprocess.run` call (inferred: inspected `manager.py:33-37`).
15. **New-engineer surprises:** The browser confirmation does not secure the unprotected restart endpoints; remote and manager calls use HTTP; and the Supervisor generator names `smonitor.py` while self mode launches `app.py` (`static/js/app.js:431-436`, `app.py:177-181`, `manager.py:29-42`, `app.py:328-331`, `supervisor-conf-gen.py:18-23`, `manager.py:45-50`). See the prioritized [risks and surprises](../codebase-analysis/reference/risks-and-surprises.md).

## Quality gate

1. **Coverage:** PASS at deep depth: 28/28 source files with a page, 243/243 symbols, 70/70 full function cards, 10/10 HTTP routes with endpoint cards and 2,360/2,360 citations. The coverage gate reports 13 route matches because it also matches 3 UI-route strings in excluded minified vendor files (`static/js/semantic.min.js:11` twice; `static/js/socket.io.min.js:6`). The inventory separately records 36 entries classified as source; the coverage gate's source-file count is the subset it requires to have pages. The 42 mark-sweep candidates comprise 38 previously reviewed candidates and four source-supported conditions in the revised cards.
2. **Depth audit:** The whole verification found five Partial cards despite the prior author audit. This revision reopened and expanded those five cards for branches, fields, errors and outputs; the additions await an independent re-check.
3. **Reader test:** PASS; all 15 answers above name the analysis page or source evidence used.
4. **Diagrams:** PASS by static pre-flight: 44 diagrams, five mind maps, maximum 19 flowchart nodes and 38 mind-map leaves. Required deployment, pipeline, data-model and lifecycle diagrams do not apply because the repository defines no corresponding manifests, schema or code-managed lifecycle. No Mermaid renderer was installed, so diagrams were not rendered.
5. **Evidence and safety:** PASS for the every-tenth citation sample, business-rule rows, HLD diagram evidence and outbound integrations. Platform-name search found only two `.github/workflows` absence claims, both tied to the recorded search. Assistant-addressed text hits and their review are in [`run-notes.md`](run-notes.md); coverage reported no multi-range citations, self-citations, machine paths or unresolved citations.
6. **Knowledge base:** Rebuilt after the latest page changes: 401 nodes, 789 edges and 400 chunks. Four unresolved calls remain (`acl.init`, `acl.rt.get_device_count`, `Exception.__new__`, and the vendored dictionary string conversion); none is a front-matter mismatch (`run-notes.md`, Whole-system quality gate).

Revision audit: the two modified LLD pages have unchanged diagrams; the revised cards were compared with their complete source ranges, including the branches and newly cited evidence. The readme exclusion is supported by the two readmes. No application or tests were run. These author checks are not independent verification.

<!-- cites README.md@8b2300fe8aef7725e461377eb562e0786c842199 -->

<!-- cites app.py@5affa67a1401b461ab9e91048648ea5414a5bbed -->

<!-- cites collector.py@514f64300dad6e4590f02b7fe62df6de66da6cb1 -->

<!-- cites loggers.py@dbf7ff188e1d5df0aaa9e3220f979dfa63e1a687 -->

<!-- cites manager.py@7347ce3df1490ae0cbd23ab9eee90612272f7fed -->

<!-- cites oauth.config.example.json@22944075a02cdb87a18359ddd7828126c433f87e -->

<!-- cites pyacl.py@c105d7216d4b8b2ecde03ca0a92d75b8379fa3ae -->

<!-- cites repository.py@9971e377e10a3bc25ee3dca59457f1fc16379ab6 -->

<!-- cites static/css/semantic.min.css@66cec4045dec249500ad7452325ee7bd20bac532 -->

<!-- cites static/index.html@9aa2ad762e0f95e4083b9e16da838e5003e0f965 -->

<!-- cites static/js/app.js@8eda678b61802d475d69d150b02c62d2b9b7447f -->

<!-- cites static/js/semantic.min.js@7efd12e18de2f755462cf80d71dd902f9c0a996b -->

<!-- cites static/js/socket.io.min.js@7738dec17d5c0c701fb6c94b59f02706c3fab511 -->

<!-- cites static/ui/footer.html@813d9c4d1f9f677b286dca6c8c019564e3083493 -->

<!-- cites static/ui/home.html@9a3f00ce3739e0506a0a1ac3fceabdeeea121a52 -->

<!-- cites supervisor-conf-gen.py@edbf617e3af22b5520a74a12fe1c357c3be68d65 -->
