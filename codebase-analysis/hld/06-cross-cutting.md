---
id: hld/06-cross-cutting
kind: hld
summary: Authentication, configuration, transport, resilience and operations are split across the monitor, manager and browser.
---
# Cross-cutting concerns

## Authentication and authorization

`monitor-app` imports and initializes `auth_connect` in app mode and applies `requires_login` to most HTTP routes. In other modes the local decorator is a pass-through; the restart endpoint has no login decorator. The manager's two handlers have no authentication checks in their source.

| Component | How | Evidence |
| --- | --- | --- |
| `monitor-app` | App mode initializes OAuth and uses `requires_login`; non-app mode uses a pass-through decorator. `/api/self_restart` is not decorated. | `app.py:59-75`, `app.py:90-181` |
| `monitor-app` telemetry routes | Unencrypted info/status responses are restricted to loopback; a truthy `encrypted` query selects encrypted output. | `app.py:108-141` |
| `manager` | `GET /` and `GET /restart` have no handler-level authorization check. | `manager.py:15-42` |
| `web-frontend` | Update and restart controls ask for browser confirmation; this is not server-side authorization. | `static/js/app.js:390-451` |

The OAuth package's provider policy and configuration loading are external to this repository; the tracked OAuth JSON is an example, not evidence that the monitor loads it (`app.py:67-71`, `oauth.config.example.json:2-25`).

Consistency: varies (OAuth-backed monitor routes, local pass-through mode, and unauthenticated manager/restart handlers).

## Secrets and configuration

The monitor and manager read `config.json` from the process working directory. The repository has example configs, and the source indexes `server.secret` and `security.secret`; no secret values are reproduced. The monitor builds a Fernet cipher from the security key and sets Flask's session secret from the server key (`app.py:21-32`, `app.py:51-56`, `manager.py:8-10`).

| Component | How | Evidence |
| --- | --- | --- |
| `monitor-app` | Runtime server, monitor, security and manager settings come from `config.json`; `config_app.json` is named as an example. | `app.py:21-29`, `app.py:31-39`, `app.py:51-75` |
| `node-collector` | No direct config load is present in its public initialization functions; monitor configuration selects app/local behavior. | `collector.py:26-47`, `app.py:336-353` |
| `manager` | Reads manager and server listener settings from `config.json`; example files set manager host, port and mode. | `manager.py:8-10`, `manager.py:31-39`, `config_app.json:7-11`, `config_node.json:7-11` |
| `web-frontend` | Receives monitor settings and package label through `/api/config`. | `app.py:96-105`, `static/js/app.js:690-702` |

Consistency: varies (runtime `config.json`, example files and browser-delivered configuration).

## Network transport and security settings

Remote monitor and manager requests use hard-coded HTTP URLs. The browser uses relative API paths and Socket.IO from the current page; server-side TLS termination or proxy configuration is not defined here. Socket.IO is configured with wildcard allowed origins.

| Component | How | Evidence |
| --- | --- | --- |
| `monitor-app` remote calls | Builds `http://` URLs from host configuration and port fallbacks. | `app.py:433-442` |
| `monitor-app` manager call | Builds an `http://` URL from `manager.host` and `manager.port`. | `app.py:328-331` |
| `monitor-app` Socket.IO | Sets `cors_allowed_origins='*'`. | `app.py:41` |
| `web-frontend` | Uses page-relative requests and opens Socket.IO at current pathname plus `socket.io`. | `static/js/app.js:469-475`, `static/js/app.js:390-451` |
| Git transport | Transport scheme and remote address are not specified by the `git` subprocess calls. | `repository.py:4-15` |

Consistency: varies (hard-coded HTTP for service calls, page-relative browser calls, and unspecified Git transport).

## Errors and resilience

The monitor translates remote transport, status, decryption and parse failures into typed error objects. The app-mode worker increases retry wait up to 20; the manager catches restart exceptions and returns a framework-dependent error tuple.

| Component | How | Evidence |
| --- | --- | --- |
| `monitor-app` | Update handlers catch exceptions and return 500 JSON; remote polling uses a timeout tuple and capped retry state. | `app.py:147-172`, `app.py:336-340`, `app.py:397-411`, `app.py:443-483` |
| `manager` | Catches exceptions from restart operations; configuration lookup before the try is not caught in the handler. | `manager.py:31-42` |
| `node-collector` | Logs and skips NVML/ACL initialization failures; ACL wrapper validates return values. | `collector.py:26-47`, `pyacl.py:87-108` |
| `web-frontend` | Socket client allows ten reconnection attempts; UI callbacks handle connection errors and timeouts. | `static/js/app.js:469-504` |

Consistency: varies (typed remote errors, endpoint exception handling, and optional hardware initialization).

## Logging, metrics and tracing

Python logging is configured at INFO level and transport loggers are raised to WARNING; the application logs client counts, polling duration and update errors. Frontend error paths use `console.error`. No metrics or tracing exporter is configured in the inspected source (inferred: searched first-party Python, JavaScript, CoffeeScript, HTML and config files for `prometheus|statsd|opentelemetry|jaeger|zipkin|tracing|metrics|newrelic|datadog`, 0 hits).

| Component | How | Evidence |
| --- | --- | --- |
| Python processes | `logging.basicConfig` sets the record format and INFO level; selected Socket.IO loggers use WARNING. No file handler is configured in this module. | `loggers.py:1-10` |
| `monitor-app` | Logs client events, worker timing and update failures. | `app.py:208-209`, `app.py:356-362`, `app.py:147-172` |
| `web-frontend` | Logs selected server update/restart failures to the browser console. | `static/js/app.js:408-415`, `static/js/app.js:441-449` |

Consistency: varies (Python loggers and browser console; metrics and tracing are not present in the searched source).

## Build, deployment, testing and dependencies

The repository contains a nine-line unpinned Python requirements list but no in-repository test files, build manifest, container manifest or `.github/workflows` directory (inferred: file search recorded in [progress](../progress.md#sweep)). The exact production host topology, replica limits and TLS termination are not specified.

| Component | How | Evidence |
| --- | --- | --- |
| Python application | Source checkout and dependencies listed in `requirements.txt`; run entry points are `app.py`, `manager.py` and `supervisor-conf-gen.py`. | `requirements.txt:1-9`, `app.py:486-492`, `manager.py:53-57`, `supervisor-conf-gen.py:35-42` |
| Browser application | Static HTML, JavaScript/CoffeeScript and CSS assets are served by the monitor app. | `app.py:90-93`, `static/index.html:12-25` |
| Build and deployment automation | No matching manifest or workflow file found in the repository search. | [Search record](../progress.md#sweep) |
| Tests | No in-repository test files were found by the recorded `*test*.py` search; this does not establish the absence of external tests. | [Search record](../progress.md#sweep) |

Consistency: absent (build, deployment and test automation are not defined by the repository files found).

<!-- cites app.py@5affa67a1401b461ab9e91048648ea5414a5bbed -->

<!-- cites collector.py@514f64300dad6e4590f02b7fe62df6de66da6cb1 -->

<!-- cites config_app.json@b824f45db61b467e0338d253d9f126fd879762ac -->

<!-- cites config_node.json@1c791d40f8ef227fa13bfa143689be9acc41b07f -->

<!-- cites loggers.py@dbf7ff188e1d5df0aaa9e3220f979dfa63e1a687 -->

<!-- cites manager.py@7347ce3df1490ae0cbd23ab9eee90612272f7fed -->

<!-- cites oauth.config.example.json@22944075a02cdb87a18359ddd7828126c433f87e -->

<!-- cites pyacl.py@c105d7216d4b8b2ecde03ca0a92d75b8379fa3ae -->

<!-- cites repository.py@9971e377e10a3bc25ee3dca59457f1fc16379ab6 -->

<!-- cites requirements.txt@b4e7df2fc25888bcfb53c323f59acbff1e81d638 -->

<!-- cites static/index.html@9aa2ad762e0f95e4083b9e16da838e5003e0f965 -->

<!-- cites static/js/app.js@8eda678b61802d475d69d150b02c62d2b9b7447f -->

<!-- cites supervisor-conf-gen.py@edbf617e3af22b5520a74a12fe1c357c3be68d65 -->
