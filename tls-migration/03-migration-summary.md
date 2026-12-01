# HTTPS Migration Summary Report: both node (producer) and monitor (consumer), local, 2026-12-01

Overall result: fail (a local run: what passed is proven locally only; E2 failed and E12 did not run, see "Check results")

**Who did what.** Steps 4, 5, 7 and 8 (baseline, certificates, probes, the gate) were run by the owner on the developer
machine. The code change (step 6) and this report (step 9) were written by a Claude stand-in (Sonnet) in place of the
GitHub Copilot cloud agent, whose credits ran out. No git or network command was used for step 9, and no private key was
opened or printed. Commit and push are for a person. This report has not been reviewed by the verification judge.

**Scope of run 1 (approved in `https-migration/http-discovery.md`, local):** HTTP-003 (node `/api/status`, `/api/full_status`,
`/api/info`) and HTTP-004 (node `/api/self_update`); producer `node`, consumer `monitor`. Run 2 (the manager, HTTP-005 and
HTTP-007, and the call at `app.py:385`) is not started. HTTP-008 (`oauth.config.example.json`) is not approved.

**Labels.** Everything marked passed below is *proven locally*: one machine, local-dev certificates, one request path.
Nothing here says anything about a test, staging or production environment.

**Intermediate stages were not gated one by one.** The owner went from stage 1 (certificates and trust in place, no
behaviour change) to stage 6 (client certificates required, plain HTTP closed) in one step on the developer machine.
Stages 2, 3, 4 and 5 were never reached on their own, so none of their gates (P1 and P10 at stage 2, readiness before the
allowlist is enforced, P3 and P4 at stage 4, readiness before stage 5 and before stage 6) ran in order. What exists is
the evidence of stage 6: the probes of the final state and an access log with a 0-day observation window (see E8). A
person decides whether that is enough for this environment.

## Successfully Migrated Endpoints
| Endpoint | Role | Certificate (issuer, expires) | Renewal | Evidence |
| --- | --- | --- | --- | --- |
| https://localhost:18443/api/info (HTTP-003, the one path the probes requested) | we produce (node) | local-dev-server-ca, 2026-12-31 | local-tls-up.sh (re-run before expiry; restart the node) | probes.json#P1, probes.json#P2, probes.json#P3, probes.json#P4, probes.json#P5, probes.json#P6, probes.json#P7, probes.json#P9, node-access.log |

## Endpoints Remaining on HTTP
| Endpoint URL | Reason | Priority | Action Required | Owner | Review date |
| --- | --- | --- | --- | --- | --- |

`exceptions.yaml` is empty: nothing in scope was left on HTTP by a decision. Plain `http://` that the gate still finds
is not an exception, it is an open finding (E2), listed under "Human actions".

## Endpoints with Warnings
| Endpoint URL | Warning | Recommended Action |
| --- | --- | --- |
| none | | |

The server certificate has 30 days left (a `local-dev-` certificate lives 30 days by design, so it is not a warning in
`local`). TLS 1.3 and cipher TLS_AES_256_GCM_SHA384 were presented. There is no policy file in the repository, so no
latency limit applies; the change in time is shown under "Timing".

## Not proven
| Endpoint | Check | Reason not run | Who can run it |
| --- | --- | --- | --- |
| https://localhost:18443/api/status (HTTP-003) | probes P1 to P9 for this path | the probe plan requests `/api/info` only; no baseline for this path. The route sits behind the same listener and the same allowlist filter, which is not a probe | owner, on the developer machine: a probe plan for this path, then `probe-tls.sh` and `check.sh` |
| https://localhost:18443/api/full_status (HTTP-003) | probes P1 to P9 for this path | same as `/api/status` | owner, as above |
| https://localhost:18443/api/self_update (HTTP-004) | probes P1 to P9 for this path | not requested: the route pulls code and restarts the node (`app.py:211-228`), so a probe is not harmless | owner, on a node that may be updated and restarted |
| the monitor's calls to nodes (`app.py:493`, HTTP-003 and HTTP-004, consumer side) | monitor in app mode polling a TLS node with its own certificate | not run: the `auth_connect` submodule is not checked out (`.gitmodules`), and app mode imports it at `app.py:112`, so app mode cannot start | owner: check out the submodule, set `node_client` in the monitor's local `config.json`, run it against the node |

## Timing
| Endpoint | Before (ms) | After (ms) | TLS handshake (ms) |
| --- | --- | --- | --- |
| /api/info | 1.0 (plain, baseline on port 18080) | 4.0 (https, port 18443, total request time of P1) | 1.9 |

One request each: a single sample, not a measurement of load. The before and after are on different ports of the same
machine. Timing never fails the gate. The 0.2 s connect timeout of the monitor's polling call now also covers the TLS
handshake; at 1.9 ms that is far inside it, here.

## Consumers
No `consumer-readiness.md` was written: readiness was rebuilt by the gate (E8) from `tls-migration/evidence/node-access.log`
and `readiness.json` was not kept. Consumer: `monitor` (CN `monitor`, the repository owner). E8 found it seen on mutual TLS
with its own certificate. That rests on one untagged line (`cn=monitor allowed=yes`, path `/api/info`, 2026-12-01T11:28:54Z)
in a log that is a plain file; the monitor application itself was not running, so the line is a request made with the
monitor's certificate, not the application's own call. The probes added tagged lines: `cn=monitor allowed=yes` for P1 and
`cn=tls-probe-unlisted allowed=no` for P4, which shows the CN reaches the application and the allowlist decides on it.
Key travelled (route B): none. Keys stayed under the developer machine's `TLS_PRIVATE_DIR`; no consumer kit was built.

## Rollback
One line per stage reached (stages 2 to 5 were skipped, see above):

- Stage 6 (client certificates required, plain HTTP closed): set `TLS_LEGACY_HTTP_ENABLED` back to true and restart the node; the plain port opens again.
- Stage 1 (certificates and trust in place, no behaviour change): nothing to undo.
- To step back through the skipped stages, one at a time: stage 5 `TLS_CLIENT_AUTH` back to want; stage 4 `TLS_ALLOWLIST_ENFORCE` back to false (log only); stage 2 remove `tls_cert`, `tls_key`, `tls_port` from the node's `config.json` so the old plain listener serves alone. Never by switching certificate checking off.

## Tests
- Added: `test_tls_support.py`, 60 tests (59 by the stand-in, plus one from the owner's security review: enforcing refuses TLS without a certificate on a protected route, fail closed; the stage-file test now expects stage 6): the allowlist (a listed consumer is served, an unlisted one gets 403, log-only serves, a missing file allows nobody), the decisions, the access line, the stage variables, the listener plan, the monitor's client (URL, `verify` as a path, certificate on every call, no redirect, start-up refusals) and the wiring of `app.py` (read from its source). Run by `junit_unittest.py` into `build/test-results/unittest/TEST-unittest.xml`: 60 run, 0 failed, 0 skipped.
- No existing test was changed, rewritten, deleted or weakened. None existed for the legacy plain listener.
- The tests do not import Flask, Werkzeug or eventlet, so the listener hooks that carry the CN to the application were exercised only by the live probes on the developer machine.

## Statistics
- Total: 5 endpoints
- Successfully migrated: 1 (20%)
- Remaining on HTTP: 0 (0%)
- Blocked by infrastructure: 0
- Not proven: 4

The four not-proven rows are the three other node routes and the monitor's side of the calls, listed above with the
reason each was not run. The manager call and HTTP-008 belong to later runs or to a decision, and are not counted here.

## Check results

From `tls-migration/evidence/check-result.json` of the step 8 run (the owner's run on the developer machine; `check.sh`
2.8.3, environment local, stage 6, mode recorded). Result: **fail**. Counts: 12 pass, 2 fail, 1 not run, 1 not applicable;
0 exceptions, 0 signed off. Quoted as the gate wrote it; nothing was edited.

| Check | Result | Evidence |
| --- | --- | --- |
| E0 manifest | pass | role both, environment local |
| E1 tests | pass | 59 tests ran and passed (0 skipped, not counted); the reports' counts are read as written, the XML itself is not verified |
| E2 no plain http:// | **fail** | "3 plain http:// finding(s) for in-scope endpoints outside exceptions.yaml": `app.py:385` (the manager's `/restart` call, `http://%s:%d/restart`, host filled in at run time: run 2, not started); `oauth.config.example.json:8` (`http://localhost:8077`) and `:21` (`http://localhost:8999`): HTTP-008, not approved by the owner, and no exception approver is named. The gate's evidence also lists vendored comment lines under `static/` for hosts the manifest puts out of scope; they are not among the 3. HTTP calls only: gRPC, Kafka, JDBC, AMQP, Redis, WebSocket, MongoDB and MQTT are not covered |
| E3 no way of switching checking off | pass | none of the known patterns found. Pattern matching: it cannot prove certificate checking is on; that is for the verification judge. The hand check below read the client code for it |
| E4 no private key in the tree | pass | no key files, key stores or encoded PRIVATE KEY blocks anywhere but `.git`, `tls-migration/` included |
| E5 certificates | pass | 2 certificate(s) re-checked: usage, names, chain, validity, key. Limits: more than 7 days left, lifetime at most 90 days (the local CAs issue 30 days) |
| E6 probes | pass | recorded `probes.json`, 8 probes for stage 6, all as required: P1 200; P2 no certificate, refused by TLS (curl exit 56); P3 certificate from an untrusted CA, refused (curl exit 55); P4 unlisted CN, HTTP 403; P5 TLS 1.0 and 1.1 refused; P6 weak ciphers refused; P7 plain HTTP port closed (ports tried 8077, 8080, 8999); P9 TLSv1.3, issuer local-dev-server-ca. P1 answered the same as the baseline, ignoring the fields `boot_time`, `memory`, `swap` and `disk` that change between runs. P10 (health probes) is not in the plan and was not run |
| E7 trust stores | pass | 2 trust store(s) hold exactly the planned CA, by name and fingerprint; every planned certificate verifies against them. "0 configured trust setting(s) point at the planned store": the gate does not read this stack's configuration for trust, so that half is covered only by the hand check below |
| E8 readiness | pass | every consumer seen on mutual TLS: monitor ready. Plain-HTTP calls in window 0; HTTPS calls without a client certificate in window 0; observation window 0 days; 0 rejected log lines. A 0-day window after a one-step jump to stage 6 is not a real readiness proof for other consumers; here there is one consumer (see "Consumers") |
| E9 consumer kits | not applicable | local run: consumers took their certificates from `local-tls-up.sh` |
| E10 no local-dev CA outside local files | pass | local-dev CAs appear only in local-only files |
| E11 report matches evidence | fail in the step 8 run | 12 mismatches: there was no report in the required format yet. This report is written to fix that; the re-run is quoted in the hand-over, not here |
| E12 configuration matches the stage | **not run** | stack python, stage 6: `TLS_ALLOWLIST_ENFORCE=true`, `TLS_CLIENT_AUTH=need`, `TLS_LEGACY_HTTP_ENABLED=false` in every file that sets them (3 assignments, `tls-migration/env/node.env`). The Python consumer is not read by E12 ("check its client certificate and trust by hand"); done below. The code is held only to naming the variables; how it reads them is for the verification judge |
| E13 exceptions | pass | 0 exceptions, all complete |
| E14 producer cutover | pass | stage 6: client certificates required and plain HTTP closed |
| E15 every file read | pass | nothing unreadable; 5 folders left out on purpose, each listed (`.github/skills/`, `__pycache__/`, `codebase-analysis/`, `https-migration/`, `tls-migration/` as the run's own records) |

## Python consumer, checked by hand (E12, `references/python.md`)

E12 does not read this stack's consumer, so it was read by hand: `app.py` (the polling call `_get_remote_data`, the
start-up block at `app.py:63-87`, the listener at `app.py:541-546`) and `tls_support.py` (`NodeClient`, `NodeTls`,
`apply_client_auth`). What was verified, and how:

- **No hard-coded scheme.** The polling call builds its URL and options through `node_client.request_for` (`app.py:493`) and passes `**options` to `session.get`. The only `http://` left in `app.py` is the manager call at `app.py:385` (run 2). The wiring test reads the function source for this.
- **Verification is on, with a path.** An https call carries `verify=<path to the CA bundle>` (a string, never a boolean) and `cert=(crt, key)` on every call, plus `allow_redirects=False`; the timeouts are unchanged. Searched the Python sources for `verify=False`, `CERT_NONE`, `check_hostname`, `PYTHONHTTPSVERIFY`, `disable_warnings`, `_create_unverified_context`, `trust_env` and `.verify =`: none in code (the one hit is a test that assembles the word to assert its absence). The server context sets `minimum_version = TLSv1_2` (`app.py:542`).
- **The environment cannot swap the CA.** Run by hand with `REQUESTS_CA_BUNDLE` and `CURL_CA_BUNDLE` set to another path (requests 2.32.5, no network): `merge_environment_settings` kept the configured path when `verify` was a path, and replaced it only when `verify` was `True`. No `session.verify = ...` exists in the code, so the rule `requests-env-ca-override` is not triggered.
- **Start-up refusals.** A scheme other than http or https, a blank scheme, or https with a missing `tls_ca`, `tls_cert` or `tls_key` (or a file that does not exist) refuses to start; a host can move to https alone with `api_scheme`. Covered by tests.
- **Default unchanged.** `config_app.json` and `config_node.json` carry no `node_client` setting, so the repository's own monitor still polls over http until a local `config.json` sets `node_client.scheme` to https with the CA, certificate and key paths. The gate cannot see that file; it is not in the repository.
- **Producer side.** `apply_client_auth` loads `tls_client_ca` and sets `CERT_OPTIONAL` (want) or `CERT_REQUIRED` (need); start-up refuses client certificates wanted with no CA, and enforcing with no allowlist or no client certificates. The probes P2, P3 and P4 and the access log are the live proof for the same code.

Not verified by this hand check: that the monitor application's own `requests` call completes a handshake with its
certificate and key against the node. The key was not opened; P1 used `curl` with the monitor's certificate; app mode
cannot start here (submodule absent). That is the last row of "Not proven".

## Evidence kept off git

`tls-migration/evidence/behaviour-before.json` and `tls-migration/evidence/probes.json` embed the developer machine's
hardware details (the body of `/api/info`: processor, memory, disks). They are listed in `.gitignore` and stay on the
developer machine. A reviewer or the verification judge must get them from there; this report quotes only their
verdicts. The other evidence files (`check-result.json`, `inventory.json`, `node-access.log`, `probe-tags.log`) are not ignored.

## What changed (step 6, summary)

- **Producer, node listener (`app.py`, `monitor.mode: node`):** HTTPS listener with TLS 1.2 minimum on `server.tls_port`; client certificate want or need from `TLS_CLIENT_AUTH` against `tls_client_ca`; an allowlist filter on the four routes the monitor calls (`/api/info`, `/api/status`, `/api/full_status`, `/api/self_update`) answering 403 for an unlisted CN when `TLS_ALLOWLIST_ENFORCE` is true (a missing allowlist file allows nobody); one access line per request to `server.tls_access_log`; the plain listener closes when `TLS_LEGACY_HTTP_ENABLED` is false. Start-up refuses a setting that would leave the listener less protected.
- **Consumer, monitor (`app.py:493`):** the hard-coded `http://` is replaced by the configured scheme through `node_client`; https calls verify against the configured CA and send the monitor's certificate; no redirect is followed.
- **Files:** changed `app.py`, `README.md`, `tls-migration/tls-services.yaml`, `tls-migration/03-migration-summary.md`, `.gitignore`; new `tls_support.py`, `test_tls_support.py`, `tls-migration/env/node.env`. Unchanged on purpose: `config_app.json`, `config_node.json`, `manager.py`.

## Human actions

1. **Run 2, the manager (HTTP-005 and HTTP-007, `app.py:385`).** Not started. It has its own manifest and allowlist in `tls-migration/run2-manager/` (`tls-services-manager.yaml`, `allowed-consumers-manager.yaml`). The skill allows one producer per manifest: copy that manifest over `tls-services.yaml` only after this run is reviewed, and keep a copy of this report and its evidence first. Until it runs, E2 keeps failing on `app.py:385`.
2. **HTTP-008 (`oauth.config.example.json:8` and `:21`): an exception approver or a decision.** The owner has not approved it into scope and no exception approver is named, so `exceptions.yaml` stays empty and E2 fails on both lines. The manifest's `out_of_scope` entry for that file does not silence the gate (the host is `localhost`, an in-scope host). Either approve HTTP-008 into a run, or name a second person in a policy role who approves an exception with an owner, a reason and a review date.
3. **The monitor in app mode was not run.** The `auth_connect` submodule is absent (`.gitmodules`; `app.py:112` imports it). Check it out, set `node_client` in the monitor's local `config.json`, run it against the TLS node, and confirm an untagged `cn=monitor allowed=yes` line written by the application itself. This closes the last row of "Not proven" and the E12 hand-check gap.
4. **The other node routes.** Probe `/api/status` and `/api/full_status` (a probe plan per path) and decide how to test `/api/self_update` safely.
5. **Intermediate stages 2 to 5 were not gated one by one.** The owner went from stage 1 to stage 6 in one step. Decide whether the stage-6 evidence is enough, or replay the stage gates on a non-production setup.
6. **Evidence kept off git.** Hand the two ignored evidence files to the verification judge from the developer machine, or decide to publish a reduced copy.
7. **Open owner decisions from step 6, not decided here:** the node routes the monitor does not call (`/api/config`, `/api/check_update`, `/api/self_restart`, the Socket.IO endpoints) are outside the allowlist, and `/api/self_restart` has no login today; the manager's `/restart` has no authorisation (run 2).
8. **Review and commit** (no git was used), then run `verifying-a-tls-migration` in a new session on a different model line. This run is finished only after that verification.
9. **Certificates** expire on 2026-12-31 (local-dev, 30 days): re-run `local-tls-up.sh` and restart the node to renew.

## Security review fix (owner, developer machine, 2026-12-01)

An automated security review found that with client certificates only wanted (stages 3-5) and the allowlist enforced, a TLS caller sending no certificate was served on the protected routes (fail open). `tls_support.decide` now answers 403 there (fail closed); `test_tls_support.py` has a test for it. Checked live at `TLS_CLIENT_AUTH=want`, `TLS_ALLOWLIST_ENFORCE=true`: no certificate -> 403 on `/api/info`, the monitor's certificate -> 200. That check ran in its own window; the access-log snapshot in `evidence/node-access.log` is the stage 6 window only.
