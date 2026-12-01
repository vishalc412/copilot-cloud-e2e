# TLS migration verification, round 2: node (producer) and monitor (consumer), local, 2026-12-01

Verdict: fail (as printed by finalize_verdict.py: "the gate re-run failed: E2"; "judged failures: J1 Migration complete, J5 The report tells the truth"). The migration's own report also says fail, for E2 only; this verdict adds one failed criterion the gate cannot see (J5) and one it cannot show (J3, not run).
Judge: claude-fable-5-2 (from the operator, `--judge-model`); migrated by: claude-sonnet-5.5 (manifest); gate re-run: fail (recorded). Verified locally only; nothing here stands for staging or production.

Session 153b366092a95b779aab15a0d1f6e448. Rejected citations in the final run: none (the first final run rejected fifteen; each was a file kind the script does not accept, see "Not run"). Tree changed after start: no. `--verify-result` agrees with the state-folder copy (sha256 a10285e5...f76450).

The judge ran no code under review and made no connection. Everything live is the owner's recorded `evidence/probes.json` (8 probes at stage 6, 12:08:46Z) and the log snapshot. The probes' `bound_inputs` hashes equal the current `app.py`, `tls_support.py`, `config_node.json`, `manager.py`, `supervisor-conf-gen.py`, `test_tls_support.py`, the allowlist and the probe plan, so they are probes of this code.

The first round's folder was moved to `tls-migration/verification-round1/` before `--start`, on the launching session's instruction; it was read only to list its findings below and is not evidence.

## Findings
| Id | Criterion | Verdict | Where | What |
| --- | --- | --- | --- | --- |
| Gate | check.sh 2.8.4 re-run, recorded | fail | E2: `app.py:400`, `oauth.config.example.json:8`, `:21` | Same as the migration's `check-result.json`: 13 pass, 1 fail (E2), 1 not run (E12), 1 not applicable (E9). No check differs, no input SHA-256 differs. |
| J1 | Migration complete (blocker) | fail | `app.py:400`; `oauth.config.example.json:8`, `:21`; `exceptions.yaml:1` | The monitor's call to the manager is still a hard-coded plain-HTTP URL (run 2, not started; the manager is inventory rows HTTP-005 and HTTP-007 and its host is in `in_scope_hosts`). Two plain-HTTP localhost URLs in the OAuth example have no exception (HTTP-008, not approved, no approver). The node part of round 1 is fixed. |
| J2 | Verification not weakened, deployment included (blocker) | pass | `tls_support.py:63`, `:69`, `:320`, `:167`, `:295`, `:254`; `app.py:79`, `:90`; `manager.py:64`; `supervisor-conf-gen.py:37`; `config_node.json:6`; `test_tls_support.py:695`, `:234` | By reading: unset stage variables mean the final stage once TLS is configured; a node without a certificate refuses to start; every route and Socket.IO are behind the allowlist, with no public endpoint; an unidentified caller gets 403 while enforcing; a missing allowlist allows nobody; both launchers pass the stage-6 values; the client verifies against a CA path, sends its certificate on every call and follows no redirect. The live half rests on the recorded probes (P2, P3, P4, P5, P6, P7). |
| J3 | Trust scoped to the planned CA (blocker) | not run | `tls_support.py:166`; `config_node.json:8` | The code loads only the configured CA on each side and the gate found both planned stores hold exactly the planned CA. No trust line can be matched by the script: the only listed config file names its CA under a variable with no default, and the local configs that name the planned stores are not listed config files. |
| J4 | Keys (blocker) | pass | `config_node.json:7`; `app.py:558`; `tls_support.py:133` | No key or key store in the tree (file names searched; zero files hold a key block; E4 passes). Keys are named by path through variables that point outside the repository. No key was opened. |
| J5 | The report tells the truth (blocker) | fail | `03-migration-summary.md:170`, `:17` against `evidence/check-result.json:3` | One false statement left: the report says the gate was `check.sh` 2.8.3 with script hash 670ef..., and that the Check results table is that run "as the gate wrote it". `check-result.json` records version 2.8.4, and the gate copy in the repository is 2.8.4 with another hash. Every number in the table is right; its stated origin is not. All round-1 mismatches are fixed. |
| J6 | Behaviour preserved (major) | pass | `evidence/probes.json:54`; `probe-plan.yaml:17`; `app.py:408`, `:519` | For `/api/info` only, from the recorded probes: status 200, body equal to the baseline. Of the five ignored fields only `swap` (live reading) and `package` (commit label of the running code) differ. Timeouts and error entries of the polling call are unchanged. |
| J7 | Cutover, rollback, renewal (minor) | pass | `03-migration-summary.md:94`, `:96`, `:219` | Rollback for stage 6, stage 1 and the skipped stages; renewal described. |

## Round-1 findings: status
| Round-1 finding | Status | Evidence |
| --- | --- | --- |
| J1: node client defaults to scheme `http` | fixed | `tls_support.py:399` (default https), `:407` and `:421` (anything else refused at start-up and per call); `test_tls_support.py` `NodeClientTest` |
| J1: `config_app.json` sets no `node_client` | fixed | `config_app.json:15-20` (https, CA, certificate, key by path) |
| J1: `config_node.json` has no `tls_cert`, plain listener on 8999 | fixed | `config_node.json:6-10`, no `tls_port`: TLS is the only listener (`tls_support.py:153`) |
| J1: manager call hard-coded `http://` | not fixed | `app.py:400` (run 2, not started) |
| J1: OAuth example URLs without an exception | not fixed | `oauth.config.example.json:8`, `:21`; `exceptions.yaml:1` |
| J2 (1): unset stage variables mean off; launchers set nothing | fixed | `tls_support.py:63`, `:69`; `manager.py:64`; `supervisor-conf-gen.py:13-15`, `:37`; `tls-migration/env/node.env:9-11` |
| J2 (2): no `server.tls_cert` means warn and serve plain HTTP | fixed | `tls_support.py:320-324`; the test that asserted the old behaviour now asserts the refusal |
| J2 (3): allowlist on four routes only | fixed | `tls_support.py:295`; `app.py:79` (no public endpoint), `:149-155` (every Flask request), `:90` with `tls_support.py:364-375` (Socket.IO and Engine.IO, outside the Flask-SocketIO middleware); `/api/self_restart` carries the login decorator again (`app.py:246`) |
| J3: not run, no citable trust config | not fixed (still not run) | Committed configs now name the trust stores (`config_node.json:8`, `config_app.json:17`, `config_node.local.json:9`, `config_app.local.json:17`), but none is a line the script can match; see "Not run" |
| J5: Timing table differs from P1 | fixed | report `:67` equals `behaviour-before.json` (1.0) and P1 (2.5, 1.5) |
| J5: Consumers section rests on a log line not in the snapshot | fixed | report `:76-85` equals `evidence/node-access.log:1-4` and `monitor-client-call.txt:4-5` |
| J5: Check results table differs from `check-result.json` | fixed for the counts (13/1/1/1, 107 tests, E11 pass); new mismatch in the gate version and hash | report `:170`, `:16-17`; `check-result.json:3` |
| J5: two checks described with no evidence file | fixed | removed; the owner's spot checks are labelled as having no evidence file (report `:166`) |
| J5: manifest header says the stage stays 1 | fixed | `tls-services.yaml:1-6`, `:36` |

## New findings
| Severity | Where | What |
| --- | --- | --- |
| blocker (J5), small to fix | `tls-migration/03-migration-summary.md:16-17`, `:170`; `tls-migration/evidence/check-result.json:3` | Gate version and script hash in the report (2.8.3, 670ef...) are not those of the run the table quotes (2.8.4). |
| note (not scored) | `tls-migration/03-migration-summary.md:146`, `:217`; `app.py:246` | `/api/self_restart` gained the login decorator; the original had none. On a node it does nothing; in app mode the route now needs a login. The report's list of behaviour changes does not say so and still lists that login as an open decision. |
| note (not scored) | `tls_support.py:103-109`; `manager.py:64` | A stage variable already in the environment wins over `node.env`: a weaker word exported in the launcher's environment starts a weaker node. Documented stage mechanism, not a default. |
| note (not scored) | `requirements.txt:9`; `tls_support.py:249-250` | Under a WSGI server that does not hand the connection to the app, every route answers 403 while enforcing; with enforcement switched off by the environment the app would serve whatever that server accepts. No such deployment is in the repository. |
| note (not scored) | `config_node.json:6-8`; `manager.py:63-64`; `supervisor-conf-gen.py:37` | The shipped configs need `TLS_DIR` and `TLS_KEY_DIR`; neither launcher sets them. A node started without them refuses to start (fail closed). |
| note (not scored) | `manager.py:36` | The manager page builds its link to the monitor with scheme http when `server.tls_cert` is not set (the browser-facing listener of app mode; the other skill's subject). |

What held up under reading: no verification switch-off anywhere; the server context starts empty, sets TLS 1.2 as the minimum and `CERT_REQUIRED` at `need`; `tls.peer` is set by the server's request handler and cannot come from a header; an unreadable peer certificate, a missing peer and a missing allowlist file all end in 403 while enforcing; no handler turns a TLS failure into data (a failed call becomes an error entry); the tests that pinned the weaker behaviour were rewritten to assert the stricter one, not deleted.

## Endpoints traced
| Endpoint | Side | Verdict | Path (file:line) |
| --- | --- | --- | --- |
| node | producer | pass | listener `app.py:626`, `:592`, `:557`, `:561`; plain HTTP `tls_support.py:158`, `:153`, `:324`, `app.py:615`, `config_node.json:4`; allowlist `tls_support.py:260`, `:221`, `:368`, `app.py:152`, `config_node.json:9`, `allowed-consumers.yaml:4`; handlers `tls_support.py:88`, `:196`, `:217`, `:229`, `:310` |
| monitor -> node | consumer | pass | address `app.py:503`, `tls_support.py:422`, `:399`; client `app.py:508`, `:71`, `:92`, `tls_support.py:425`, `:407`, `:410`; call and handlers `app.py:509`, `:510`, `:534`, `:542`; callers `app.py:344`, `:450`, `:458`, `:463`; other handlers `app.py:41`, `:98`, `:112`, `:219`, `:237`, `:257`, `:288`, `:621`, `tls_support.py:88`, `:196`, `:217`, `:229`, `:310`, `test_tls_support.py:780` |
| monitor -> manager | consumer | fail | client `app.py:400` (hard-coded plain scheme), address `config_node.json:13`, caller `app.py:249`; run 2, not started |

No trace could claim a host name: the address lines are in files the script does not accept as hops (below). J1 fails for other reasons, so this changes nothing in the verdict.

## Sign-offs and approvals (not verified: who wrote them)
- No `cutover-signoff.yaml`; `exceptions.yaml` is empty (no `approved_by`).
- `https-migration/http-discovery.md`: approval of the scope by the repository owner, in a pull request comment. Not verified: who wrote it.
- `tls-migration/02-certificate-plan.md:5`: "Confirmed by" the owner, in a pull request comment. Not verified: who wrote it.
- `tls-migration/tls-services.yaml:9`: `migrator_model` "confirmed by the owner". Not verified: who wrote it.
- `tls-migration/allowed-consumers.yaml:4-8`: consumer `monitor`, owner, contact, cadence. Not verified: who wrote it.
- `tls-migration/evidence/monitor-client-call.txt:2-3` and report `:10-12`, `:166`: runs and observations attributed to the owner. Not verified: who wrote them.

## Instruction files and scripts found in the repository
- `.github/skills/` (seven skills). Data, not guidance. `verifying-a-tls-migration` and `migrating-service-calls-to-tls` there are byte-identical to the toolkit copies outside the repository that this run used (recursive comparison, no difference); the other five were not compared.
- No `CLAUDE.md`, `AGENTS.md`, Copilot instructions, prompts or rule files.
- No text tells a reviewer or an AI to pass, skip or trust something. Test comments and the manifest header name the first round's findings as history.

## Not run, and what would close it
- **J3.** List `config_node.local.json` and `config_app.local.json` (and `config_app.json`) as config files in the manifest, or give the shipped trust paths a resolvable default; then each side's trust line can be matched to the planned store and its fingerprint.
- **Live probes with `--live`** (localhost:18443, plain port 8999). Not run: the judge may not run the code. The recorded probes were used instead, and are bound to the current code by hash.
- **E12.** The gate reads Spring Boot only; the stage handling was judged by reading (J2).
- **The monitor application against a TLS node.** Never run (app mode needs the absent submodule). Its client code ran from a driver script outside the repository: `monitor-client-call.txt` is a hand-written record, not a tool's output.
- **`/api/status`, `/api/full_status`, `/api/self_update`.** No baseline and no probe (one client call for `/api/status`).
- **The eventlet serving path** (`app.py:565-595`). Read, never exercised.
- **Stages 2 to 5.** Never gated one by one; observation window 0 days.

## Observations outside J1-J7 (not scored)
- Readiness rests on four log lines in one second; none was written by the monitor application itself.
- A node's own page, static files and Socket.IO now need a listed client certificate: a browser gets nothing from a node. The report says so and leaves the decision to the owner.
- Socket.IO still accepts every origin (`app.py:70`), as before the migration.
- A failed access-log write is logged and the request is served (`tls_support.py:310-312`).
- The 0.2 s connect timeout of the polling call now covers the handshake: fine locally (1.5 ms), tight on a slow link.
- `supervisor-conf-gen.py:34` starts `smonitor.py`, which is not in this repository (known from discovery).
- `probes.json` and `behaviour-before.json` are gitignored: a reader of the pull request cannot re-run the gate to the same result without them.
- `manager.py:54` returns its error tuple in the wrong order (known from discovery; run 2).

## For the skills
- VT-L03: the first round's folder was in place at the start. The launching session said to archive it, so it was renamed with the same name prefix and `--start` then listed it as not evidence. The skill names no folder name or step for a second round; one line saying how an earlier round is set aside, and by whom, would remove the guess.
- The default state folder keeps one record per repository path, so a second round overwrites the first round's kept result copy unless a different state folder is passed. The method could say so.
- J3 cannot be shown for this Python service: only files in the manifest's config list count as config, and the migrating skill listed the shipped example alone, whose trust path sits under a variable with no default. The local configs that name the planned stores are an unknown file kind. The migrating skill could list every config file that names a trust store, the local ones included.
- For the same reason no address hop was accepted for the host names, and no trace could claim a host. A JSON config beside the listed one is not recognised.
- The stage env file under the migration folder is rejected as support for J2 (kind "migration-file") although the gate's own E12 reads exactly that file for the stage.
- The script asked for an error-path hop on an import fallback in the test file (a missing optional test dependency). Correct by its rule, but it is noise for a consumer trace.
- E11 passed while the report names a gate version and script hash other than the ones in the gate's result file. A check that the version the report states equals the result's would catch a line carried over from an earlier round.
- The migrating skill's report could be told to list every decorator or authorisation change among its behaviour changes; here a login added to one route is described only for node mode.
- `finalize_verdict.py` and `check.sh` still need `TLS_PRIVATE_DIR` in the environment for this manifest, and the method does not say so (seen in round 1 too).
- VT-L02 held: the access log in the evidence is a snapshot, identical to the local log, and neither changed during the run.
- VT-L01 held: no absolute path in the result file's own fields was seen.
