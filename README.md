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

The monitor listener (`app.py`) serves plain HTTP unless these optional `server` settings are set in `config.json`
(they are unset in `config_app.json` and `config_node.json`):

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
Nodes use the same listener. To move a node and the monitor that polls it to mutual TLS, see the next section; until a
node's `tls_cert` is set together with `tls_port`, the monitor polls it over plain HTTP as before.

## Mutual TLS between the monitor and its nodes

The monitor (`monitor.mode: app`) polls each node's `/api/*` routes; with these settings the node asks the monitor
for a client certificate, checks who it is against an allowlist, and the monitor checks the node's certificate against
its own CA bundle. Everything below is off while its settings are unset: the example configs
(`config_app.json`, `config_node.json`) hold none of them and name no certificate or key, and a certificate or key is
never committed. The code lives in `tls_support.py`; the migration records are in `tls-migration/`.

**Node (`monitor.mode: node`), `server` settings in `config.json`**

| Setting | Meaning |
| --- | --- |
| `tls_cert`, `tls_key` | As above. |
| `tls_port` | Optional. With it, TLS listens on this port and the old plain listener stays on `port` while `TLS_LEGACY_HTTP_ENABLED` is true. Without it, TLS replaces plain HTTP on `port`. Must differ from `port`. |
| `tls_client_ca` | Path to the PEM CA bundle that signs the monitors' client certificates. Required when `TLS_CLIENT_AUTH` is `want` or `need`. |
| `tls_allowlist` | Path to the allowlist file (`tls-migration/allowed-consumers.yaml`: its `- id: <name>` lines). Required when `TLS_ALLOWLIST_ENFORCE` is `true`. Re-read when it changes; a missing or unreadable file allows nobody. |
| `tls_access_log` | Path of the access log, one line per request (the format the readiness check reads: `tls-migration access ts=... scheme=... client_cert=... cn=... allowed=... probe=... path=...`). Keep it outside `tls-migration/evidence/`; copy a snapshot there before a readiness run. |

Stage variables, in the environment of the node (`tls-migration/env/node.env` holds the values of the current stage):

| Variable | Values | Meaning |
| --- | --- | --- |
| `TLS_CLIENT_AUTH` | `off`, `want`, `need` (`optional` and `required` are the same as `want` and `need`) | Client certificate on the TLS listener: not asked, verified when sent, required. Unset means `off`. The migration records write `want` and `need`, the words the gate reads. |
| `TLS_LEGACY_HTTP_ENABLED` | `true`, `false` | Whether the plain listener on `port` stays open beside the TLS listener on `tls_port`. Unset means `true`. |
| `TLS_ALLOWLIST_ENFORCE` | `true`, `false` | `true`: a caller on TLS whose certificate CN is not on the allowlist gets 403 on the routes the monitor calls (`/api/info`, `/api/status`, `/api/full_status`, `/api/self_update`). `false`: the access line says `allowed=no` and the request is served. Unset means `false`. |

Plain-HTTP callers are not judged while the plain listener is open. `/api/config`, `/api/check_update`,
`/api/self_restart` and the Socket.IO endpoints on a node are not covered by the allowlist. A start-up with a setting
that would leave the listener less protected than configured (client certificates wanted but no CA bundle, enforcing
with no allowlist) refuses to start.

The node reads the caller's certificate from the accepted TLS connection: with the Werkzeug threading server through a
request handler, with eventlet through the protocol class of `eventlet.wsgi`. Under gunicorn or another WSGI server
the certificate does not reach the app: do not enforce there (the request is answered 403 because the caller cannot
be identified); give that server its own client-certificate settings or put a proxy in front of the node.

**Monitor (`monitor.mode: app`), `node_client` in `config.json`**

| Setting | Meaning |
| --- | --- |
| `scheme` | `http` (default) or `https`: how the monitor calls its nodes. A host in `host_groups` may set `api_scheme` to move one node at a time. |
| `tls_ca` | Path to the CA bundle that signs the nodes' server certificates. Every `https` call verifies the node against it; host names are checked. |
| `tls_cert`, `tls_key` | Paths to the monitor's client certificate (the leaf, then its intermediates) and its private key. |

`tls_ca`, `tls_cert` and `tls_key` are required as soon as any node uses `https`; the monitor refuses to start without
them. A call never falls back to HTTP, never follows a redirect, and keeps its timeouts (the connect timeout of 0.2 s
now also covers the TLS handshake). Restart the monitor after a renewed client certificate. The call to the manager
(`/restart`) is not part of this setting.

The unit tests of this logic run with the standard library only: `python3 -m unittest discover -s . -p "test_*.py"`.
