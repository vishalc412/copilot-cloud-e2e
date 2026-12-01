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
