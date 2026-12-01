# Progress

Repository: copilot-cloud-e2e. Date: 2026-12-01. Depth: deep.
Inventory: 73 files, 36 source files, 7165 source lines, 243 symbols, 13 routes.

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

Run discover.py, then start each component in its own chat. No component started.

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

The first-party matches describe HTTP and OAuth integration, REST requests, Socket.IO events, configuration access, route handlers, background threads and subprocesses already covered by the relevant component pages. Remaining matches are in the upstream README or vendored/minified dependencies and assets recorded in `ledger/not-documented.md`. The assistant-text hits are repository/product mentions in `README.md:1,4,11` and matches in vendored Semantic UI files (`static/css/semantic.min.css:51`, `static/js/semantic.min.js:11`); none addresses an AI assistant with instructions.

<!-- cites static/css/semantic.min.css@66cec4045dec249500ad7452325ee7bd20bac532 -->

<!-- cites static/js/semantic.min.js@7efd12e18de2f755462cf80d71dd902f9c0a996b -->
