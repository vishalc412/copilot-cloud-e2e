# Configuration reference

Runtime configuration is loaded from `config.json` in the process working directory. `config_app.json` and `config_node.json` are examples; their example values are not runtime defaults. The OAuth JSON is an example for an external package: the inspected app initializes `auth_connect` but does not show how that package loads its settings. Secret values are intentionally omitted (`app.py:21-29`, `app.py:67-71`, `manager.py:8-10`).

| Key or variable | Purpose | Default | Read in | Set in (files, charts, pipeline) | Secret? |
| --- | --- | --- | --- | --- | --- |
| `server.host` | Bind monitor listener; also displayed in the manager's monitor link. | Example `0.0.0.0`; runtime key required. | `app.py`, `manager.py` | `config.json`; examples | No |
| `server.port` | Monitor listener and fallback remote API port. | Example `8999`; runtime key required. | `app.py`, `manager.py` | `config.json`; examples | No |
| `server.secret` | Flask session secret. | Example field present; value omitted; runtime key required. | `app.py` | `config.json`; examples | Yes |
| `server.cookie_name` | Optional Flask session cookie name. | Absent from examples; no override when falsey. | `app.py` | `config.json` | No |
| `server.cookie_path` | Optional Flask session cookie path. | Absent from examples; no override when falsey. | `app.py` | `config.json` | No |
| `server.behind_proxy` | Use `HTTP_X_REAL_IP` for the connected client's address when enabled. | Absent from examples; falsey behavior when missing. | `app.py` | `config.json` | No |
| `security.secret` | Key material used to construct the Fernet cipher. | Example field present; value omitted; runtime key required. | `app.py` | `config.json`; examples | Yes |
| `manager.host` | Manager listener address and monitor-app restart destination. | Example `localhost`; runtime key required. | `manager.py`, `app.py` | `config.json`; examples | No |
| `manager.port` | Manager listener and monitor-app restart destination port. | Example `6999`; runtime key required. | `manager.py`, `app.py` | `config.json`; examples | No |
| `manager.mode` | Select `self` process replacement or `supervisorctl` restart. | Example `self`; runtime key required. | `manager.py` | `config.json`; examples | No |
| `monitor.mode` | Select app-mode remote polling or local collection for other values. | Examples use `app` and `node`; runtime key required. | `app.py`, browser via `/api/config` | `config.json`; examples | No |
| `monitor.site_name` | Browser page title, passed through in monitor configuration. | Examples use `My Clusters` and `My Host`; not defaulted by the runtime. | Browser via `/api/config` | `config.json`; examples | No |
| `monitor.interval` | Polling and local status-worker interval. | Example `3`; runtime key required when worker starts. | `app.py` | `config.json`; examples | No |
| `monitor.host_groups` | List of configured remote host groups used in app mode. | Present in app example; absent in node example; required by app-mode iteration. | `app.py`, browser via `/api/config` | `config.json`; app example | No |
| `monitor.host_groups[].name` | Display name of a host group. | Present in app example; no code default. | `app.py`, browser via `/api/config` | `config.json`; app example | No |
| `monitor.host_groups[].hosts[].name` | Host identifier used for status maps and subscriptions. | Present in app example; no code default. | `app.py`, browser via `/api/config` | `config.json`; app example | No |
| `monitor.host_groups[].hosts[].address` | Fallback host address for remote API requests. | Present in app example; required when `api_address` is not set. | `app.py` | `config.json`; app example | No |
| `monitor.host_groups[].hosts[].api_address` | Optional preferred host address. | Absent from examples; falls back to `address`. | `app.py` | `config.json` | No |
| `monitor.host_groups[].hosts[].api_port` | Optional preferred remote API port. | Absent from examples; falls back to `port`, then `server.port`. | `app.py` | `config.json` | No |
| `monitor.host_groups[].hosts[].port` | Optional alternate remote API port. | Absent from examples; falls back to `server.port`. | `app.py` | `config.json` | No |
| `oauth.enabled` | Example OAuth enablement setting for the external package. | Example `false`; runtime consumption not established here. | External `auth_connect` behavior unknown. | `oauth.config.example.json` | No |
| `oauth.resolve_real_ip` | Example setting related to client address resolution. | Example `false`; runtime consumption not established here. | External `auth_connect` behavior unknown. | `oauth.config.example.json` | No |
| `oauth.whitelist` | Example list containing the loopback address. | Example `127.0.0.1`; runtime consumption not established here. | External `auth_connect` behavior unknown. | `oauth.config.example.json` | No |
| `oauth.server.url` | Example OAuth server base URL. | Example `http://localhost:8077`; runtime consumption not established here. | External `auth_connect` behavior unknown. | `oauth.config.example.json` | No |
| `oauth.server.connect_page` | Example OAuth connect path. | Example `/oauth/connect`; runtime consumption not established here. | External `auth_connect` behavior unknown. | `oauth.config.example.json` | No |
| `oauth.server.token_api` | Example OAuth token endpoint path. | Example field present; value omitted; runtime consumption not established here. | External `auth_connect` behavior unknown. | `oauth.config.example.json` | No |
| `oauth.server.profile_api` | Example user-profile endpoint path. | Example `/api/oauth/me`; runtime consumption not established here. | External `auth_connect` behavior unknown. | `oauth.config.example.json` | No |
| `oauth.server.admin_users_api` | Example administrator-users endpoint path. | Example `/api/admin/users`; runtime consumption not established here. | External `auth_connect` behavior unknown. | `oauth.config.example.json` | No |
| `oauth.server.admin_groups_api` | Example administrator-groups endpoint path. | Example `/api/admin/groups`; runtime consumption not established here. | External `auth_connect` behavior unknown. | `oauth.config.example.json` | No |
| `oauth.server.profile_page` | Example profile-page path. | Example `/settings/profile`; runtime consumption not established here. | External `auth_connect` behavior unknown. | `oauth.config.example.json` | No |
| `oauth.server.admin_user_page` | Example administrator-user page template. | Example path contains `{uid}`; runtime consumption not established here. | External `auth_connect` behavior unknown. | `oauth.config.example.json` | No |
| `oauth.server.admin_group_page` | Example administrator-group page template. | Example path contains `{gid}`; runtime consumption not established here. | External `auth_connect` behavior unknown. | `oauth.config.example.json` | No |
| `oauth.client.id` | Example OAuth client identifier. | Example `1`; runtime consumption not established here. | External `auth_connect` behavior unknown. | `oauth.config.example.json` | No |
| `oauth.client.secret` | Example OAuth client secret. | Example field present; value omitted; runtime consumption not established here. | External `auth_connect` behavior unknown. | `oauth.config.example.json` | Yes |
| `oauth.client.url` | Example client base URL. | Example `http://localhost:8999`; runtime consumption not established here. | External `auth_connect` behavior unknown. | `oauth.config.example.json` | No |
| `oauth.client.callback_path` | Example OAuth callback path. | Example `/oauth-callback`; runtime consumption not established here. | External `auth_connect` behavior unknown. | `oauth.config.example.json` | No |
| `oauth.client.profile_path` | Example profile path. | Example `/account/profile`; runtime consumption not established here. | External `auth_connect` behavior unknown. | `oauth.config.example.json` | No |
| `oauth.client.admin_user_path` | Example administrator-user route pattern. | Example path contains `<int:uid>`; runtime consumption not established here. | External `auth_connect` behavior unknown. | `oauth.config.example.json` | No |
| `oauth.client.admin_group_path` | Example administrator-group route pattern. | Example path contains `<int:gid>`; runtime consumption not established here. | External `auth_connect` behavior unknown. | `oauth.config.example.json` | No |
| `ProgramFiles` | Windows environment variable used by vendored NVML bindings to locate `nvml.dll`. | `C:/Program Files` when unset. | Vendored `pynvml.py` | Process environment; not configured by this repository. | No |

`server.secret`, `security.secret`, and `oauth.client.secret` are sensitive fields; supply values through a protected runtime configuration, never copy example values into analysis or logs. The inspected first-party Python and browser code does not read environment variables; `ProgramFiles` is read by vendored `pynvml.py` (`pynvml.py:651`).

The complete example-file structures are in [`config_app.json`](../lld/data-dictionary.md#configuration-files), [`config_node.json`](../lld/data-dictionary.md#configuration-files) and [`oauth.config.example.json`](../lld/data-dictionary.md#configuration-files); those files are documented without reproducing secret values. Runtime reads and fallback selection are described in the [data dictionary](../lld/data-dictionary.md#configuration-files) (`app.py:21-39`, `app.py:51-75`, `app.py:372-375`, `app.py:433-438`, `manager.py:8-10`).

<!-- cites app.py@5affa67a1401b461ab9e91048648ea5414a5bbed -->

<!-- cites manager.py@7347ce3df1490ae0cbd23ab9eee90612272f7fed -->

<!-- cites pynvml.py@3f04521c299fca37c105f19a4dbf41ff78458d16 -->
