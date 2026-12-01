# HTTPS Migration Summary Report: both node (producer) and monitor (consumer), local, 2026-12-01

Overall result: fail (a local run: what passed is proven locally only; E2 failed and E12 did not run, see "Check results")

**Who did what.**
- **Claude stand-in (Sonnet)**, in place of the GitHub Copilot cloud agent whose credits ran out: the code of run 1 and of
  the corrections after the judge's first verification (`tls_support.py`, `app.py`, `manager.py`, `supervisor-conf-gen.py`,
  the configs, `README.md`, `test_tls_support.py`, `tls-migration/env/node.env`), the lessons rows, and this report. No git or network
  command was used for the report, and no private key was opened or printed. Commit and push are for a person.
- **The owner, on the developer machine**: steps 4, 5, 7 and 8 (baseline, certificates, probes, the gate) and the final re-runs
  after the corrections: the probes (`evidence/probes.json`), the access-log snapshot, the monitor-client call, and the
  `baseline_ignore` entry for `package` in the probe plan.
- **The judge** (verifying-a-tls-migration, model claude-fable-5-2) failed run 1 on J1 (migration complete), J2 (verification
  not weakened) and J5 (the report tells the truth). This report was rebuilt for the second verification and has not been
  judged yet.
- **The gate** was run in this step from the skill copy in this repository (`check.sh` 2.8.4; `check_gate.py`
  sha256 f2dc94c7b115fcbdb9632ca9c045804688256a640a1fae96045c40048e9a74c0; 2.8.4 differs from the judge's first-round copy only in its version string), first
  before this report was written and once more after it. Every number below is copied from `tls-migration/evidence/check-result.json`,
  `tls-migration/evidence/probes.json`, `tls-migration/evidence/behaviour-before.json` or `build/test-results/unittest/TEST-unittest.xml`.

**Scope of run 1 (approved in `https-migration/http-discovery.md`, local):** HTTP-003 (node `/api/status`, `/api/full_status`,
`/api/info`) and HTTP-004 (node `/api/self_update`); producer `node`, consumer `monitor`. Run 2 (the manager, HTTP-005 and
HTTP-007, and the call made by `_restart` in `app.py`) is not started. HTTP-008 (`oauth.config.example.json`) is not approved.

**Labels.** Everything marked passed below is *proven locally*: one machine, local-dev certificates, the paths named. Nothing
here says anything about a test, staging or production environment.

**Intermediate stages were not gated one by one.** The owner went from stage 1 (certificates and trust in place, no behaviour
change) to stage 6 (client certificates required, plain HTTP closed) in one step. Stages 2, 3, 4 and 5 were never reached on
their own, so none of their gates (P1 and P10 at stage 2, readiness before the allowlist is enforced, P3 and P4 at stage 4,
readiness before stage 5 and before stage 6) ran in order. What exists is the evidence of stage 6: the probes of the final
state and an access log with a 0-day observation window (see E8). A person decides whether that is enough for this
environment.

## Successfully Migrated Endpoints
| Endpoint | Role | Certificate (issuer, expires) | Renewal | Evidence |
| --- | --- | --- | --- | --- |
| https://localhost:18443/api/info (HTTP-003, the one path the probes requested) | we produce (node) | local-dev-server-ca, 2026-12-31 | local-tls-up.sh (re-run before expiry; restart the node) | probes.json#P1, probes.json#P2, probes.json#P3, probes.json#P4, probes.json#P5, probes.json#P6, probes.json#P7, probes.json#P9, node-access.log, monitor-client-call.txt |

## Endpoints Remaining on HTTP
| Endpoint URL | Reason | Priority | Action Required | Owner | Review date |
| --- | --- | --- | --- | --- | --- |

`exceptions.yaml` is empty: nothing in scope was left on HTTP by a decision. Plain `http://` that the gate still finds is
not an exception, it is an open finding (E2), listed under "Human actions".

## Endpoints with Warnings
| Endpoint URL | Warning | Recommended Action |
| --- | --- | --- |
| none | | |

The server certificate has 30.0 days left in P9 (a `local-dev-` certificate lives 30 days by design, so it is not a warning in
`local`). TLS 1.3 and cipher TLS_AES_256_GCM_SHA384 were presented. There is no policy file in the repository, so no
latency limit applies; the change in time is shown under "Timing".

## Not proven
| Endpoint | Check | Reason not run | Who can run it |
| --- | --- | --- | --- |
| https://localhost:18443/api/status (HTTP-003) | probes P1 to P9 for this path, and a baseline | live evidence exists but is not a probe: the monitor's own client called it over mutual TLS and got 200 (`monitor-client-call.txt`), and the node logged `cn=monitor allowed=yes` for it (`node-access.log`). The probe plan requests `/api/info` only and there is no baseline for this path, so P1's comparison with the old answer was not made | owner, on the developer machine: a baseline and a probe plan for this path, then `probe-tls.sh` and `check.sh` |
| https://localhost:18443/api/full_status (HTTP-003) | probes P1 to P9 for this path | no call and no baseline for this path. It sits behind the same listener and the same allowlist filter, which is not a probe | owner, as above |
| https://localhost:18443/api/self_update (HTTP-004) | probes P1 to P9 for this path | not requested: the route pulls code and restarts the node, so a probe is not harmless | owner, on a node that may be updated and restarted |
| the monitor application's calls to nodes (`_get_remote_data` in `app.py`, HTTP-003 and HTTP-004, consumer side) | the monitor in app mode polling a TLS node with its own certificate | the full monitor application was not run: the `auth_connect` submodule is not checked out (`.gitmodules`), and app mode imports it, so app mode cannot start. Its client code was run: a script outside the repository imported `tls_support` and made the call the way `_get_remote_data` makes it (see "Consumers") | owner: check out the submodule, set `node_client` in the monitor's local `config.json`, run it against the node |

## Timing
| Endpoint | Before (ms) | After (ms) | TLS handshake (ms) |
| --- | --- | --- | --- |
| /api/info | 1.0 (plain, baseline on port 18080) | 3.1 (https, port 18443, total request time of P1) | 2.0 |

One request each: a single sample, not a measurement of load. The before and after are on different ports of the same
machine. Timing never fails the gate. The 0.2 s connect timeout of the monitor's polling call now also covers the TLS
handshake; at 2.0 ms that is far inside it, here, and tighter on a slow link.

## Consumers
No `consumer-readiness.md` was written: readiness was rebuilt by the gate (E8) from `tls-migration/evidence/node-access.log`.
Consumer: `monitor` (CN `monitor`, the repository owner). E8 found it seen on mutual TLS with its own certificate. The log
snapshot of the stage-6 window has four lines, all at 2026-12-01T12:24:16Z (the last re-run, after the manifest listed the local configs):

- two untagged lines, `cn=monitor allowed=yes`, for `/api/status` and `/api/info`. They come from `tls_support.NodeClient`,
  the monitor's own client code, which a driver script outside the repository ran the way `_get_remote_data` in `app.py`
  calls (`session.get(url, timeout, **options)`), with `config_app.local.json`: `monitor-client-call.txt` records 200 on both
  paths with the options `allow_redirects`, `cert`, `verify`. They are not lines written by the monitor application: it was
  not running (see "Not proven"). The driver script is not in the repository.
- two tagged probe lines: `cn=monitor allowed=yes` for P1 and `cn=tls-probe-unlisted allowed=no` for P4, which shows the CN
  reaches the application and the allowlist decides on it. P2, P3 and P5 to P7 leave no line: the handshake is refused or the
  port is closed.

The observation window is 0 days, so for any other consumer this would not be a readiness proof; there is one consumer here.
Key travelled (route B): none. Keys stayed under the developer machine's `TLS_PRIVATE_DIR`; no consumer kit was built.

## Rollback
One line per stage reached (stages 2 to 5 were skipped, see above). The stage variables are in `tls-migration/env/node.env`;
the values of each stage are in the stage table below.

- Stage 6 (client certificates required, plain HTTP closed): set `TLS_LEGACY_HTTP_ENABLED=true` in `tls-migration/env/node.env` (or the node's environment; it wins over the file) and restart the node; the plain listener opens again on `server.port`, beside the TLS listener on `server.tls_port`. The node needs `server.tls_port` in its config for that: without it TLS is the only listener.
- Stage 1 (certificates and trust in place, no behaviour change): nothing to undo; the local certificates live under `tls-migration/local/` and the key folder.
- To step back through the skipped stages, one at a time, change one variable and restart: stage 5 `TLS_LEGACY_HTTP_ENABLED=true`; stage 4 `TLS_CLIENT_AUTH=want`; stage 3 `TLS_ALLOWLIST_ENFORCE=false` (log only); stage 2 `TLS_CLIENT_AUTH=off`. Never by switching certificate checking off.
- Back to a node that serves plain HTTP only: the stage variables cannot do it, because a node without `server.tls_cert` now refuses to start. It needs the code from before this migration, on the node and on the monitor together (the monitor now calls nodes over https only). A person with git reverts the migration's commits.

Stage table (the values `tls-migration/env/node.env` and the gate read; `node.env` holds stage 6):

| Stage | `TLS_CLIENT_AUTH` | `TLS_LEGACY_HTTP_ENABLED` | `TLS_ALLOWLIST_ENFORCE` | Meaning |
| --- | --- | --- | --- | --- |
| 2 | off | true | false | TLS listener beside the old plain one; no client certificate asked |
| 3 | want | true | false | client certificate verified when sent; unlisted callers only logged |
| 4 | want | true | true | unlisted callers, and TLS callers with no certificate, get 403 |
| 5 | need | true | true | client certificate required on the TLS listener |
| 6 | need | false | true | plain listener closed |

## Tests
- `test_tls_support.py`: 107 tests in 18 classes, run by `junit_unittest.py` into `build/test-results/unittest/TEST-unittest.xml`: 107 run, 0 failures, 0 errors, 0 skipped. The first report counted 60; the 47 added since cover the changes listed below: the allowlist on every route and the Socket.IO gate (`NodeTlsTest`, `SocketIoGateTest`, and `SocketIoGateWithFlaskSocketIoTest`, which uses Flask-SocketIO and ran), the node that refuses to start without a certificate or with a weaker setting (`NodeConfigTest`), the stage variables with the final stage as the default (`StageSettingsTest`, `StageEnvFileTest`), path variables in the configs (`ExpandPathsTest`), the launchers (`LauncherTest`), the committed and local config files (`ConfigFilesTest`), and the client that refuses plain HTTP (`NodeClientTest`).
- Rewritten, not deleted: the assertions that matched the behaviour the judge failed now assert the opposite and stricter one. A node without a certificate used to be asserted to serve plain HTTP; it is now asserted to refuse to start. Unset stage variables used to mean the behaviour before the migration; with TLS configured they now mean stage 6 (`test_unset_with_tls_configured_is_the_final_stage_not_off`). A route outside the monitor's four used to be unprotected; every route is now protected (`test_a_public_route_is_not_enforced` now covers only a route explicitly marked public, and `test_the_allowlist_covers_every_route_not_only_the_ones_the_monitor_calls` asserts 403 for the others). The client's default scheme used to be plain http; it is now https and `http` is refused (`test_the_default_is_https_not_plain_http`, `test_plain_http_to_a_node_is_refused_by_default_and_per_host`). Nothing was weakened to pass; no diff was available in this step (no git), so this list is from the judge's findings and the comments in the test file, and the count rose from 60 to 107.
- Unchanged in kind: the access line, the allowlist file, the peer identity and client-auth tests, and the test that enforcing refuses TLS without a certificate on a protected route (the owner's security review, fail closed).
- No test of a legacy plain-HTTP listener existed before. The plain listener is tested for the stages that keep it (`test_tls_beside_the_old_plain_port_until_stage_6`, `test_legacy_plain_http_still_answers_and_is_logged_as_http`).
- Not exercised by any test or evidence file: the eventlet serving path (`_serve_eventlet` in `app.py`); the live runs' evidence does not record which serving path the node used. The listener hooks that carry the client certificate to the application were exercised by the live probes only.

## Statistics
- Total: 5 endpoints
- Successfully migrated: 1 (20%)
- Remaining on HTTP: 0 (0%)
- Blocked by infrastructure: 0
- Not proven: 4

The four not-proven rows are `/api/status` (live evidence through the monitor client, no probe, no baseline), the two other node
routes, and the monitor application's side of the calls, listed above with the reason each was not run. The manager call and
HTTP-008 belong to a later run or to a decision, and are not counted here.

## What changed since the judge's run 1

**J1, migration complete.** The judge found plain HTTP still reached by default.
- The monitor's node client defaults to https; `http` as `node_client.scheme` or as a host's `api_scheme` is refused at start-up, and so is a missing CA bundle, client certificate or key.
- The committed example config `config_app.json` now carries a `node_client` block (https, CA, certificate and key named by path with `$TLS_DIR` and `$TLS_KEY_DIR`); `config_node.json` carries `tls_cert`, `tls_key`, `tls_client_ca`, `tls_allowlist` and `tls_access_log` the same way. Without `tls_port` the node serves TLS on `server.port` and nothing else. A path variable that is not set refuses the start. `config_app.local.json` and `config_node.local.json` hold this machine's paths (TLS port 18443, keys under `$TLS_PRIVATE_DIR`, no key in the file).
- Not fixed, and still failing E2: the manager call in `_restart` (`app.py:400`, run 2) and the two `http://localhost` URLs in `oauth.config.example.json` (HTTP-008).

**J2, verification not weakened.**
- A node without `server.tls_cert` refuses to start, whatever the stage variables say. It used to warn and serve everything in plain HTTP.
- A stage variable that is not set means stage 6 once TLS is configured (client certificate needed, plain listener closed, allowlist enforced). It used to mean off. `tls-migration/env/node.env` writes the same values out, `manager.py` loads it when it starts the node and `supervisor-conf-gen.py` writes it into the node's supervisor environment line; a variable already in the environment wins.
- The allowlist covers every route of the node, not four: `/`, the static files, `/api/config`, `/api/check_update`, `/api/self_restart`, the four routes the monitor calls, any path that does not exist, and Socket.IO and Engine.IO. Flask-SocketIO answers `/socket.io/` before Flask's `before_request` runs, so a new WSGI wrapper (`tls_support.SocketIoGate`) holds those requests to the same check, outside that middleware; a refused request opens no session. The list of public routes (`_NODE_PUBLIC_ENDPOINTS` in `app.py`) is empty.
- Fail closed while enforcing: a TLS caller with no certificate gets 403 on a protected route (the owner's security-review fix, covered by a test); a caller the server cannot identify (no peer, an unreadable certificate, or a WSGI server such as gunicorn that does not hand the connection to the app) also gets 403. A missing or unreadable allowlist allows nobody.

**J5, the report tells the truth.** This report was rebuilt from a fresh gate run and the final evidence: timing from the final `probes.json`, the log lines from the final snapshot, the counts from `check-result.json`, the test count from the XML. The manifest's header comment was updated (it still said the probes and the gate had to be run again). `probe-plan.yaml` lists `package` in `baseline_ignore`, with its reason: it is the git commit label of the running code (`collector.py`), which changes with every commit.

**Behaviour changes a person should know before merging.**
- The monitor polls nodes over https only, verifies the node against the configured CA, sends its certificate on every call, follows no redirect, and refuses to start without the three files. The repository's own `config_app.json` now needs `TLS_DIR` and `TLS_KEY_DIR` set, or the monitor does not start.
- A node serves TLS only. The plain listener exists only while `TLS_LEGACY_HTTP_ENABLED` is true and `server.tls_port` is set (stages 2 to 5).
- Everything on the node, including its own page `/` and the static files, now needs a client certificate whose CN is on `tls-migration/allowed-consumers.yaml` (only `monitor` today). A browser with no such certificate gets no page.
- `/api/self_restart` has no login (it had none before) and now sits behind the allowlist like every route; the `requires_login` wrapper is a no-op on a node, where the certificate is the identity.
- A failed access-log write is logged and the request is served (`NodeTls._write`).
- The answer of `/api/info` is the same as before (P1 compared with the baseline: `body_matches_baseline` true; the fields `boot_time`, `memory`, `swap`, `disk` and `package` are ignored as live readings).

## What is proven locally and what is not

Proven locally (one machine, local-dev certificates, node started with `SMONITOR_CONFIG=config_node.local.json` and the values of `tls-migration/env/node.env`; `probes.json`, 8 probes, summary pass 8, fail 0, all at stage 6, TLS port 18443, plain port 8999 closed):
- P1 an allowed consumer's certificate got 200 and the baseline's answer; P2 no certificate refused by TLS; P3 a certificate from an untrusted CA refused; P4 a valid certificate with an unlisted CN got 403; P5 TLS 1.0 and 1.1 refused; P6 weak ciphers refused; P7 the plain port closed (8077, 8080 and 8999 tried); P9 TLSv1.3, issuer local-dev-server-ca, every planned name present.
- The monitor's own client code (`NodeClient`, as `_get_remote_data` calls it) got 200 on `/api/status` and `/api/info` over mutual TLS.

Not proven:
- **Run 2, the manager.** The call in `_restart` is still plain `http://` (E2). It has its own manifest and allowlist in `tls-migration/run2-manager/` and has not been started.
- **HTTP-008.** `oauth.config.example.json` (two `http://localhost` URLs, E2) is not approved into a run and no exception approver is named. It needs a second person in a policy role to approve an exception (with an owner, a reason and a review date), or a decision to bring it into a run.
- **E12 did not run.** The gate reads Spring Boot only; for this Python stack it read the three stage assignments in `node.env` and nothing else. The code that uses them is for the judge.
- **E7 cannot read the trust settings of a Python service.** It reports 0 configured trust settings pointing at the planned store; the settings are in the committed JSON configs (`tls_client_ca` in `config_node.json`, `node_client.tls_ca` in `config_app.json`, and the local copies) and are read here by hand only.
- **The monitor application was not run** (submodule absent); its client code was.
- **`/api/status`** has live evidence through the monitor client but no baseline and no probe; `/api/full_status` and `/api/self_update` have neither.
- **Stages 2 to 5** were not gated one by one.
- The eventlet serving path, other instances, other machines and any environment other than `local`.

**Owner observations without an evidence file.** Before the formal probes, in the same session, the owner reports: an unlisted CN got 403 on `/api/config` and on the `/socket.io` polling path; the `monitor` certificate got 200 on `/socket.io` polling and on `/api/check_update`; the plain port 8999 was closed. These are the owner's word: no file in `tls-migration/evidence/` records them, the gate and the judge cannot check them, and nothing above counts on them. The unit tests assert the same logic, and P7 covers the closed port.

## Check results

From `tls-migration/evidence/check-result.json` of the last gate run (`check.sh` 2.8.4, environment local, stage 6, mode recorded). Result: **fail**. Counts: 13 pass, 1 fail, 1 not run, 1 not applicable; 0 exceptions, 0 signed off. Quoted as the gate wrote it; nothing was edited.

| Check | Result | Evidence |
| --- | --- | --- |
| E0 manifest | pass | role both, environment local |
| E1 tests | pass | 107 tests ran and passed (0 skipped, not counted); the reports' counts are read as written, the XML itself is not verified by the gate |
| E2 no plain http:// | **fail** | "3 plain http:// finding(s) for in-scope endpoints outside exceptions.yaml": `app.py:400` (the manager's `/restart` call, `http://%s:%d/restart`, host filled in at run time: run 2, not started); `oauth.config.example.json:8` (`http://localhost:8077`) and `:21` (`http://localhost:8999`): HTTP-008, not approved by the owner, and no exception approver is named. The gate's evidence also lists vendored comment lines under `static/` for hosts the manifest puts out of scope; they are not among the 3. HTTP calls only: gRPC, Kafka, JDBC, AMQP, Redis, WebSocket, MongoDB and MQTT are not covered |
| E3 no way of switching checking off | pass | none of the known patterns found. Pattern matching: it cannot prove certificate checking is on; the verification judge reads the code. The reading below found none either |
| E4 no private key in the tree | pass | no key files, key stores or encoded PRIVATE KEY blocks anywhere but `.git`, `tls-migration/` included |
| E5 certificates | pass | 2 certificate(s) re-checked: usage, names (every in-scope name), chain, validity, key |
| E6 probes | pass | recorded `probes.json`, 8 probes for stage 6, all as required: P1 HTTP 200; P2 refused by TLS (curl exit 56); P3 refused by TLS (curl exit 55); P4 HTTP 403; P5 server refused the handshake; P6 server refused the handshake; P7 plain HTTP port closed (ports tried 8077, 8080, 8999); P9 TLSv1.3, issuer local-dev-server-ca. P10 (health probes) is not in the plan and was not run |
| E7 trust stores | pass | 2 trust store(s) hold exactly the planned CA, by name and fingerprint; every planned certificate they vouch for verifies against them. "0 configured trust setting(s) point at the planned store for their side": the gate does not read this stack's JSON settings, so that half rests on the reading below |
| E8 readiness | pass | every consumer seen on mutual TLS: monitor ready. Plain-HTTP calls in window 0; HTTPS calls without a client certificate in window 0; observation window 0 days; 0 rejected log lines |
| E9 consumer kits | not applicable | local run: consumers took their certificates from `local-tls-up.sh` |
| E10 no local-dev CA outside local files | pass | local-dev CAs appear only in local-only files |
| E11 report matches evidence | pass | 1 migrated row cites passing evidence from the recorded probes as E6 re-derived them, for the endpoint it names; statistics, percentages and warnings add up |
| E12 configuration matches the stage | **not run** | stack python, stage 6: `TLS_ALLOWLIST_ENFORCE=true`, `TLS_CLIENT_AUTH=need`, `TLS_LEGACY_HTTP_ENABLED=false` in every file that sets them (3 assignments, `tls-migration/env/node.env`). The Python consumer is not read by E12 ("check its client certificate and trust by hand"); done below. The code is held only to naming the variables; how it reads them is for the verification judge |
| E13 exceptions | pass | 0 exceptions, all complete |
| E14 producer cutover | pass | stage 6: client certificates required and plain HTTP closed |
| E15 every file read | pass | nothing unreadable; 5 folders left out on purpose, each listed (`.github/skills/`, `__pycache__/`, `codebase-analysis/`, `https-migration/`, `tls-migration/` as the run's own records) |

## Python consumer, read by hand (E12 and E7, `references/python.md`)

E12 does not read this stack's consumer and E7 does not read its trust settings, so the code was read: `app.py` (the polling call `_get_remote_data`, the start-up block that builds the client or the node filter, `_build_tls_context`) and `tls_support.py` (`NodeClient`, `NodeTls`, `SocketIoGate`, `decide`, `apply_client_auth`). This is a reading and the unit tests it points at; no hand run is claimed.

- **No hard-coded scheme.** `_get_remote_data` builds its URL and options through `node_client.request_for` and passes `**options` to `session.get`. The only `http://` left in `app.py` is the manager call in `_restart` (run 2). `AppWiringTest` reads the function source for this.
- **Verification is on, with a path.** An https call carries `verify=<path to the CA bundle>` (a string, never a boolean) and `cert=(certificate, key)` on every call, plus `allow_redirects=False`; the timeouts are unchanged (`(0.2, interval)`). Searched `app.py`, `tls_support.py`, `manager.py` and `collector.py` for `verify=False`, `CERT_NONE`, `check_hostname`, `PYTHONHTTPSVERIFY`, `disable_warnings`, `_create_unverified_context`, `trust_env` and `.verify =`: none. The server context sets `minimum_version = TLSv1_2` in `_build_tls_context`.
- **Trust is scoped to the planned CA by configuration.** The node loads only `server.tls_client_ca` for client certificates (`apply_client_auth`); the monitor verifies nodes only against `node_client.tls_ca`. Both are named in the committed configs and are read from the planned stores by the gate's E7 (exact CA by name and fingerprint). That the running processes used those settings is shown for the node by P3 (an untrusted CA refused) and for the monitor's client only by the 200 in `monitor-client-call.txt`.
- **Start-up refusals.** A scheme other than https, https with a missing `tls_ca`, `tls_cert` or `tls_key` (or a file that does not exist) refuses to start the monitor; a node refuses to start without `tls_cert` and `tls_key`, with client certificates wanted and no CA, or enforcing with no allowlist or no client certificates. Covered by `NodeClientTest` and `NodeConfigTest`.
- **Producer side.** `apply_client_auth` sets `CERT_OPTIONAL` (want) or `CERT_REQUIRED` (need); `decide` answers 400 or 403 as the stage table says; the access line has exactly the seven fields the readiness check reads.

## Evidence kept off git

`tls-migration/evidence/behaviour-before.json` and `tls-migration/evidence/probes.json` embed the developer machine's hardware
details (the body of `/api/info`: processor, memory, disks). They are listed in `.gitignore` and stay on the developer machine.
A reviewer or the verification judge must get them from there; a reader of a pull request cannot re-run the gate to the same
result without them (E6 reads `probes.json`). This report quotes only their verdicts and figures. The other evidence files
(`check-result.json`, `inventory.json`, `node-access.log`, `probe-tags.log`, `monitor-client-call.txt`) are not ignored.

## Human actions

1. **Run 2, the manager (HTTP-005 and HTTP-007, `_restart` in `app.py`).** Not started. It has its own manifest and allowlist in `tls-migration/run2-manager/` (`tls-services-manager.yaml`, `allowed-consumers-manager.yaml`). The skill allows one producer per manifest: copy that manifest over `tls-services.yaml` only after this run is reviewed, and keep a copy of this report and its evidence first. Until it runs, E2 keeps failing on that call.
2. **HTTP-008 (`oauth.config.example.json:8` and `:21`): an exception approver or a decision.** The owner has not approved it into scope and no exception approver is named, so `exceptions.yaml` stays empty and E2 fails on both lines. The manifest's `out_of_scope` entry for that file does not silence the gate (the host is `localhost`, an in-scope host). Either approve HTTP-008 into a run, or name a second person in a policy role who approves an exception with an owner, a reason and a review date.
3. **The monitor in app mode was not run.** The `auth_connect` submodule is absent (`.gitmodules`; app mode imports it). Check it out, set `node_client` in the monitor's local `config.json`, run it against the TLS node, and confirm an untagged `cn=monitor allowed=yes` line written by the application itself.
4. **The other node routes.** Take a baseline and probe `/api/status` (it already has live evidence through the monitor client), probe `/api/full_status`, and decide how to test `/api/self_update` safely.
5. **Intermediate stages 2 to 5 were not gated one by one.** Decide whether the stage-6 evidence is enough, or replay the stage gates on a non-production setup.
6. **Evidence kept off git.** Hand the two ignored evidence files to the verification judge from the developer machine, or decide to publish a reduced copy.
7. **Open owner decisions, not decided here:** whether the node's own page and the static files should stay behind the allowlist or be made public (`_NODE_PUBLIC_ENDPOINTS`, a reviewed change that also names the route in the README); whether `/api/self_restart` needs a login of its own; the manager's `/restart` has no authorisation (run 2).
8. **Review and commit** (no git was used), then run `verifying-a-tls-migration` in a new session on a different model line. This run is finished only after that verification.
9. **Certificates** expire on 2026-12-31 (local-dev, 30 days): re-run `local-tls-up.sh` and restart the node to renew.

## Behaviour change added after the second judge round

- `/api/self_restart` now requires a login (`@requires_login`, `app.py:246`), like every other `/api/*` route. In app mode this changes behaviour for anyone who called it without a login; on a node the login decorator is a pass-through and the client-certificate allowlist protects the route. This closes the open decision about that route.
