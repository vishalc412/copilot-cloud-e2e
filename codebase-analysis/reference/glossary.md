# Glossary

| Term | Meaning in this system | Where it appears |
| --- | --- | --- |
| `ACL` | The accelerator API wrapped by `pyacl.py` for NPU collection; its runtime is external to this repository. | [node-collector](../lld/node-collector/pyacl.md) |
| `app mode` | Monitor mode that enables the OAuth-backed app path and polls configured remote hosts. | [monitor-app](../lld/monitor-app/app.md), [configuration](configuration.md) |
| `basic status` | The compact CPU, memory, disk and available accelerator snapshot. | [data dictionary](../lld/data-dictionary.md) |
| `full_status` | Detailed status sent to subscribers of a selected host, including process and hardware details. | [web-frontend](../lld/web-frontend/README.md), [key flows](../hld/05-key-flows.md) |
| `Fernet` | The cryptography primitive used to encrypt or decrypt remote telemetry with configured key material. | [monitor-app](../lld/monitor-app/app.md) |
| `host_groups` | Monitor configuration grouping remote host names and addresses for the app-mode UI and polling worker. | [configuration](configuration.md), [data dictionary](../lld/data-dictionary.md) |
| `host_info` | In-memory cache of static information fetched from remote hosts. | [monitor-app](../lld/monitor-app/app.md), [data architecture](../hld/04-data-architecture.md) |
| `manager` | Flask service that restarts the monitor process itself or invokes Supervisor. | [manager](../lld/manager/README.md) |
| `monitor-app` | Flask and Socket.IO application serving the browser UI, telemetry APIs and update actions. | [monitor-app](../lld/monitor-app/README.md) |
| `node mode` | Any `monitor.mode` value other than `app`; status collection uses the local collector path. | [monitor-app](../lld/monitor-app/app.md), [configuration](configuration.md) |
| `NVML` | NVIDIA library used for optional GPU discovery and status queries. | [node-collector](../lld/node-collector/README.md) |
| `OAuth` | Login integration delegated to the external `auth_connect` package; provider details are not defined here. | [integrations](../hld/03-integrations.md) |
| `package label` | Git-derived revision description included in static monitor information. | [repository](../lld/monitor-app/repository.md), [data dictionary](../lld/data-dictionary.md) |
| `self` mode | Manager strategy that kills an existing monitor child and starts `app.py`. | [manager](../lld/manager/manager.md) |
| `Socket.IO` | Browser/server event channel used for client state, telemetry and host-update events. | [integrations](../hld/03-integrations.md) |
| `supervisor` mode | Manager strategy that executes `supervisorctl restart smonitor`. | [manager](../lld/manager/manager.md) |
| `supervisor-conf-gen` | Script that writes the monitor and manager Supervisor program files. | [generator](../lld/manager/supervisor-conf-gen.md) |
| `web-frontend` | AngularJS browser UI that displays telemetry and issues relative HTTP and Socket.IO requests. | [web-frontend](../lld/web-frontend/README.md) |
