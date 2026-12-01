# Certificate plan (step 3)

Environment **local**, side **both**. Mode: the local test CA from `local-tls-up.sh`, run by the owner on the developer machine, not in this session. No operator policy file (not needed in `local`). No certificate, key or code is made or changed by this plan. Keys stay in `$TLS_PRIVATE_DIR`; no one opens, prints or commits them.

**Confirmed by: vishalc412, in a comment on this pull request on 2026-12-01**

Confirmed answers: (1) two runs, node first (`tls-services.yaml`), then manager (`tls-services-manager.yaml`); (2) manager: command-line client `operator` only once client certificates are required; (3) pattern in-process on the Werkzeug threading server (eventlet is not used locally): the client certificate's CN must reach the app through the server's request handler, the developer-machine probe decides, the proxy pattern is the fallback; (4) allowlist contact `repository owner`, cadence `per release` (recorded as `quarterly`, the nearest value the gate accepts), `migrator_model` = `claude-sonnet-5.5`, the `*.internal.com` example nodes are out of local scope (localhost only).

**Known effect:** once the manager requires client certificates, its browser page stops working; only the `operator` command-line client reaches it.

Step 6 (code change) is not part of this pull request: it runs as a separate task after the HTTPS listener change is merged, because both touch `app.py:490`.

## Patterns

| Service | Side | Pattern | Stack page | Run |
| --- | --- | --- | --- | --- |
| `node` (`app.py`, node mode) | producer | in-process (Python `ssl` context on the listener started at `app.py:490`) | python.md | 1 |
| `monitor` (`app.py`, app mode) | consumer of node (`app.py:439`) and manager (`app.py:331`) | in-process (`requests`, `verify=<ca path>` and `cert=(crt, key)` on every call, `allow_redirects=False`) | python.md | 1 and 2 |
| `manager` (`manager.py`) | producer | in-process (ssl context given to `app.run` at `manager.py:57`) | python.md | 2 |

## Certificates

Local names: `localhost`, `127.0.0.1`, `::1` (live probes bind 127.0.0.1, node 8999, manager 6999).

| Service | Presents | Names | Issuer | Mode | Key made by | Delivered how | Renewal |
| --- | --- | --- | --- | --- | --- | --- | --- |
| node | server certificate `node-server.crt` | localhost, 127.0.0.1, ::1 | `local-dev-server-ca` | local test CA | `local-tls-up.sh --producer node` on the developer machine | `tls-migration/local/certs/node-server.crt`; key `$TLS_PRIVATE_DIR/local/node/server.key` named in a local-only config | 30 days (CA 90); restart the node after each re-issue |
| monitor (for node) | client certificate, CN=`monitor` | CN only | `local-dev-node-consumers-ca` | local test CA | same script | `tls-migration/local/certs/node-monitor.crt`; key `$TLS_PRIVATE_DIR/local/node/monitor/client.key` | 30 days; restart the monitor after each re-issue |
| manager | server certificate `manager-server.crt` | localhost, 127.0.0.1, ::1 | `local-dev-server-ca` | local test CA | `local-tls-up.sh --producer manager` | `tls-migration/local/certs/manager-server.crt`; key `$TLS_PRIVATE_DIR/local/manager/server.key` | 30 days; restart the manager (it also restarts the monitor in mode `self`) |
| monitor (for manager) | client certificate, CN=`monitor` | CN only | `local-dev-manager-consumers-ca` | local test CA | same script | `tls-migration/local/certs/manager-monitor.crt`; key `$TLS_PRIVATE_DIR/local/manager/monitor/client.key` | 30 days |
| operator (for manager) | client certificate, CN=`operator` | CN only | `local-dev-manager-consumers-ca` | local test CA | same script | `tls-migration/local/certs/manager-operator.crt`; key `$TLS_PRIVATE_DIR/local/manager/operator/client.key`; used with the consumer kit's command-line client, never installed in a browser | 30 days |

Trust: the monitor's `ca-bundle.pem` is `server-ca.crt` (the root); each producer trusts only its own `<producer>-consumers-ca.crt` (root). Single-tier local CAs, so `partial_chain` is not needed. Refusal-probe certificates are made by the same script. Run the script once per producer: `--producer node --allowlist tls-migration/allowed-consumers.yaml`, then `--producer manager --allowlist tls-migration/run2-manager/allowed-consumers-manager.yaml`, both with `--names "localhost,127.0.0.1,::1"`; export the `TLS_PRIVATE_DIR` it prints. `local-dev-` names and the key folder stay out of every shared file (E10); the local paths go only in `tls-migration/local/` or `.env.local`.

## Allowlists (proposed)

| Producer | Consumer id | Owner | Cadence |
| --- | --- | --- | --- |
| node | `monitor` | repository owner | per release (recorded `quarterly`) |
| manager | `monitor` | repository owner | per release (recorded `quarterly`) |
| manager | `operator` | repository owner | monthly (to confirm; open item 2 of `01-inventory.md`) |

Files: `tls-migration/allowed-consumers.yaml` (node), `tls-migration/run2-manager/allowed-consumers-manager.yaml` (manager).

## Plain HTTP that stays

None. No exception approver was named, so nothing in scope may stay on HTTP (`tls-migration/exceptions.yaml` is empty). The old plain listeners on 8999 (node) and 6999 (manager) close at stage 6 of each run; every in-scope `http://` in `app.py:331` and `app.py:439` becomes `https://` or a configured scheme.

## Stages (summary; details in `producer.md`)

Both runs use the six producer stages with `TLS_CLIENT_AUTH`, `TLS_LEGACY_HTTP_ENABLED`, `TLS_ALLOWLIST_ENFORCE` written out in a local-only env file. The legacy plain listener is a second listener only while `TLS_LEGACY_HTTP_ENABLED=true`. Client certificates are required only when the listener is a node's (`monitor.mode: node`) or the manager's; the app-mode listener (HTTP-001) never asks for one.

## Impact assessment

`assessing-change-impact` is **not installed** in this environment (not among the installed skills), so it was not run. `codebase-analysis/` is VERIFIED (`status.py --check` exit 0), so its graph was used as leads only. Files to change in step 6, found by reading the code: `app.py` (lines 41-42 session, 261-275, 328-331, 433-442, 490 and the listener start), `manager.py` (listener at line 57 and the allowlist check). Coupled, not changed here: `static/js/app.coffee`/`app.js` (browser URLs, HTTP-001/002), `config_app.json`, `config_node.json` (new TLS settings), `collector.py` and `pyacl.py` (no HTTP path). Please run the impact assessment where the skill is installed before step 6 if wanted.

## Not proven by this plan (limits)

HTTP/1.1 calls only: Socket.IO/WebSocket on the node, manager and monitor listeners is not migrated or judged. Python ran end to end once only (on a laptop). E12 reads written-out stage variables, not how the code uses them. Proven locally only; no CRL or OCSP; one host (127.0.0.1) is probed.

## Owner confirmation (done; see the top of this file)

1. Pattern in-process for node, monitor and manager, subject to open item 3 (can the server expose the client certificate's CN?).
2. Two runs (node first, manager second) instead of one.
3. Operator access to the manager by command-line client; browser access not available locally.
4. Allowlist cadence and contacts; `migrator_model` value.
5. Example `*.internal.com` nodes stay out of local scope.
