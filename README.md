# copilot-cloud-e2e

Test repository for an end-to-end run of the codebase-analysis and HTTP-to-HTTPS skills
with the GitHub Copilot cloud agent (build 1.12.3-analysis.7).

The application code is **smonitor** by Yukai (Kelvin) Miao, MIT licence
([LICENSE.md](LICENSE.md)), copied unchanged from
https://github.com/tjumyk/smonitor at commit `05adab79e1973f1e4d02876efe4f367fdacc0e50`.
Its own README is [README.upstream.md](README.upstream.md).

The skills are under `.github/skills/`. Work happens through issues assigned to Copilot;
every pull request is reviewed before it is merged.

## HTTPS for the monitor listener

The monitor listener (`app.py` in `app` mode, the browser-facing one) serves plain HTTP unless these optional `server`
settings are set in `config.json` (they are unset in `config_app.json`; a node, `config_node.json`, always serves TLS, see below):

| Setting | Meaning |
| --- | --- |
| `tls_cert`, `tls_key` | Paths to the PEM certificate chain and private key. Set both: the listener then serves TLS 1.2 or later and the session cookie gets `Secure`, `HttpOnly` and `SameSite=Lax`. Never commit the key. |
| `public_url` | Public base URL of the monitor, e.g. `https://monitor.example.org:8999`. The manager page links to it; when unset the link is built from `host` and `port` (`https` if `tls_cert` and `tls_key` are set, `localhost` for `0.0.0.0`). |

The `tls_cert` and `tls_key` settings apply only when the monitor is started with `python app.py`. Under gunicorn or
another WSGI server they are ignored: give that server its own certificate and key (for gunicorn, `--certfile` and
`--keyfile`) and set `public_url`. Starting `app.py` with `tls_cert` and a `public_url` that uses the plain HTTP scheme is refused.
`public_url` is used by the manager page only when it starts with `https://`.

There is no proxy and no second plain listener, so the HTTP to HTTPS redirect (`308`) and `Strict-Transport-Security`
are set at the termination point by a person (see `https-migration/https-migration-summary.md`).
Nodes use the same listener. A node serves TLS only and the monitor polls it over https only: see the next section.

## Mutual TLS between the monitor and its nodes

The monitor (`monitor.mode: app`) polls each node's routes over mutual TLS. The node asks the monitor for a client
certificate, checks who it is against an allowlist, and the monitor checks the node's certificate against its own CA
bundle. This is the default of the example configs (`config_node.json`, `config_app.json`): they name the certificate,
key and CA files by path, with variables (`$TLS_DIR`, `$TLS_KEY_DIR`), and they name no certificate or key themselves.
A certificate or key is never committed. The code lives in `tls_support.py`; the migration records are in `tls-migration/`.

**Nothing falls back to plain HTTP.** A node without `server.tls_cert` and `server.tls_key` refuses to start, whatever
the stage variables say. The monitor calls nodes over https only; `node_client.scheme` or a host's `api_scheme` set to
`http` is refused at start-up, and a missing `node_client` (or one of its three files) refuses to start. The call to the
manager (`/restart`, `manager.py`) is still plain HTTP on this machine; it is the second run of the migration
(`tls-migration/run2-manager/`) and not part of this setting.

**Path settings may name environment variables.** In the `server.tls_*` and `node_client.tls_*` settings, `$NAME` and
`${NAME}` are replaced by the environment's value before anything reads the path. A variable that is not set stops the
start (a path never keeps a `$` in it). This is how a key is named without writing where it lives: `$TLS_PRIVATE_DIR/local/node/server.key`.
Keys are only ever named by path; nothing here reads one.

**Node (`monitor.mode: node`), `server` settings**

| Setting | Meaning |
| --- | --- |
| `tls_cert`, `tls_key` | Required. Paths to the PEM certificate chain (leaf, then intermediates) and the private key. TLS 1.2 is the minimum. |
| `tls_port` | Optional. With it, TLS listens on this port and the old plain listener stays on `port` only while `TLS_LEGACY_HTTP_ENABLED` is `true` (stages 2 to 5). Without it, TLS is the only listener, on `port`. Must differ from `port`. |
| `tls_client_ca` | Path to the PEM CA bundle that signs the monitors' client certificates. Required unless `TLS_CLIENT_AUTH` is `off`. |
| `tls_allowlist` | Path to the allowlist file (`tls-migration/allowed-consumers.yaml`: its `- id: <name>` lines). Required while `TLS_ALLOWLIST_ENFORCE` is `true`. Re-read when it changes; a missing or unreadable file allows nobody. |
| `tls_access_log` | Path of the access log, one line per request (the format the readiness check reads: `tls-migration access ts=... scheme=... client_cert=... cn=... allowed=... probe=... path=...`). Keep it outside `tls-migration/evidence/`; copy a snapshot there before a readiness run. |

Stage variables, in the environment of the node. **A variable that is not set means the final stage**, never "off":

| Variable | Values | Meaning |
| --- | --- | --- |
| `TLS_CLIENT_AUTH` | `off`, `want`, `need` (`optional` and `required` are the same as `want` and `need`). Unset: `need`. | Client certificate on the TLS listener: not asked, verified when sent, required. |
| `TLS_LEGACY_HTTP_ENABLED` | `true`, `false`. Unset: `false`. | Whether the plain listener on `port` stays open beside the TLS listener on `tls_port`. |
| `TLS_ALLOWLIST_ENFORCE` | `true`, `false`. Unset: `true`. | `true`: a caller on TLS whose certificate CN is not on the allowlist, or who sends no certificate, gets 403. `false`: the access line says `allowed=no` and the request is served. |

`tls-migration/env/node.env` records the stage on this machine (the final stage, stage 6). `manager.py` loads it when it
starts the node and `supervisor-conf-gen.py` writes it into the node's supervisor `environment=` line; a variable
already in the environment wins over the file. Started by hand, export it yourself (`set -a; . tls-migration/env/node.env; set +a`)
or rely on the defaults above, which are the same values. A start-up with a setting that would leave the listener less
protected than configured (client certificates wanted but no CA bundle, enforcing with no allowlist, no certificate at
all) refuses to start.

**The allowlist covers every route of the node's TLS listener, Socket.IO and Engine.IO included** (`/`, the static
files, `/api/info`, `/api/status`, `/api/full_status`, `/api/self_update`, `/api/config`, `/api/check_update`,
`/api/self_restart`, `/socket.io/...`, and any path that does not exist). The default is deny. The list of public routes
is `_NODE_PUBLIC_ENDPOINTS` in `app.py`: it is empty, and a route is added to it only by a reviewed change that also
names the route here. Flask's `before_request` filter judges the Flask routes; Flask-SocketIO answers `/socket.io/`
before Flask runs, so `tls_support.SocketIoGate` wraps the whole WSGI app outside that middleware and refuses an
unlisted caller before Engine.IO opens a session. Every `/api/*` route also needs a login again (`requires_login`, as
before the migration; it is a no-op on a node, where the certificate is the identity, and the OAuth login in `app` mode).

Plain-HTTP callers are not judged while the plain listener is open (stages 2 to 5); at the final stage there is none.
The node reads the caller's certificate from the accepted TLS connection: with the Werkzeug threading server through a
request handler, with eventlet through the protocol class of `eventlet.wsgi`. Under gunicorn or another WSGI server
the certificate does not reach the app: every route answers 403 (the caller cannot be identified); give that server its
own client-certificate settings or put a proxy in front of the node.

**Monitor (`monitor.mode: app`), `node_client`**

| Setting | Meaning |
| --- | --- |
| `scheme` | `https`, which is also what a missing setting means. `http` is refused. A host in `host_groups` may set `api_scheme: https` explicitly. |
| `tls_ca` | Required. Path to the CA bundle that signs the nodes' server certificates. Every call verifies the node against it; host names are checked. |
| `tls_cert`, `tls_key` | Required. Paths to the monitor's client certificate (the leaf, then its intermediates) and its private key. |

The monitor refuses to start without the three files. A call never falls back to HTTP, never follows a redirect, and
keeps its timeouts (the connect timeout of 0.2 s now also covers the TLS handshake). Restart the monitor after a renewed client certificate.

### Start it on a developer machine

`config_node.local.json` and `config_app.local.json` hold the settings for this machine: the certificates made by
`local-tls-up.sh` under `tls-migration/local/certs/` (ignored by Git), the node's TLS port 18443, the access log
`tls-migration/local/node-access.log`, and the keys named as `$TLS_PRIVATE_DIR/local/...` (outside the repository; nothing
here opens them). They carry no certificate and no key. Name the file with `SMONITOR_CONFIG`; the files are read from the
folder you start in (the repository root).

```bash
export TLS_PRIVATE_DIR=<the key folder local-tls-up.sh printed; it is also in tls-migration/local/private-dir.txt>
# the node, final stage (the stage variables of tls-migration/env/node.env; the same values are the defaults)
set -a; . tls-migration/env/node.env; set +a
SMONITOR_CONFIG=config_node.local.json python app.py
# the monitor that polls it (needs the auth_connect submodule: git submodule update --init)
SMONITOR_CONFIG=config_app.local.json python app.py
```

Test it with the monitor's client certificate: `curl --cacert tls-migration/local/certs/server-ca.crt --cert tls-migration/local/certs/node-monitor.crt --key "$TLS_PRIVATE_DIR/local/node/monitor/client.key" https://localhost:18443/api/info`.
Without a client certificate the handshake is refused; with a certificate the allowlist does not list, every route
answers 403.

The unit tests of this logic run with the standard library only (two of them use Flask-SocketIO when it is installed):
`python3 -m unittest discover -s . -p "test_*.py"`.
