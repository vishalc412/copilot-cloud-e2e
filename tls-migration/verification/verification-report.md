# TLS migration verification: node (producer) and monitor (consumer), local, 2026-12-01

Verdict: fail (as printed by finalize_verdict.py: "the gate re-run failed: E2"; "judged failures: J1 Migration complete, J2 Verification not weakened anywhere, deployment included, J5 The report tells the truth"). The migration's own report also says fail, for E2 only; this verdict adds three failed criteria the gate cannot see.
Judge: claude-fable-5-2 (from the operator, `--judge-model`); migrated by: claude-sonnet-5.5 (manifest); gate re-run: fail (recorded). Verified locally only; nothing here stands for staging or production.

Session a61e78731b2f9420713178549cb28b20. Rejected citations: none. Tree changed after start: no. `--verify-result` agrees with the state-folder copy.

## Findings
| Id | Criterion | Verdict | Where | What |
| --- | --- | --- | --- | --- |
| Gate | check.sh 2.8.3 re-run, recorded | fail | E2: `app.py:385`, `oauth.config.example.json:8`, `:21` | Same result as the migration's `check-result.json`: 13 pass, 1 fail (E2), 1 not run (E12), 1 not applicable (E9). No check changed, no input SHA-256 changed. |
| J1 | Migration complete (blocker) | fail | `tls_support.py:289`; `config_app.json:25`; `config_node.json:3-4`; `app.py:385`; `oauth.config.example.json:8`, `:21` | The monitor's node client defaults to scheme `http`, and the in-scope example config sets no `node_client`, so the monitor polls `http://localhost:8999`. The in-scope node config has no `tls_cert`: the node listens in plain HTTP on `0.0.0.0:8999`. The manager call is still a hard-coded `http://` URL (run 2, not started). Two `http://localhost` URLs in the OAuth example have no exception (HTTP-008, not approved). |
| J2 | Verification not weakened, deployment included (blocker) | fail | `tls_support.py:51`, `:57`, `:261-264`, `:80`; `manager.py:56`; `supervisor-conf-gen.py:21`; `app.py:68`, `:231`; `test_tls_support.py:343` | (1) Unset stage variables mean no client certificate, plain HTTP kept, allowlist log-only; nothing that starts the node in this repository sets them. (2) With the stage-6 values set but no `server.tls_cert`, the node warns and serves everything in plain HTTP; a test asserts it. (3) The allowlist covers four routes: any certificate the consumer CA signed, listed or not, reaches `/api/self_restart` (no login; restarts the node), `/api/check_update`, `/api/config` and Socket.IO. |
| J3 | Trust scoped to the planned CA (blocker) | not run | `tls_support.py:96`, `:318` (read); no citable config | The code loads only the configured CA on each side, and the gate found both planned stores hold exactly the planned CA. But the node's `tls_client_ca` is set only in the gitignored local `config.json`, and the monitor's `node_client.tls_ca` is set nowhere. The gate reports 0 configured trust settings. |
| J4 | Keys (blocker) | pass | `app.py:46`, `:543`; `tls_support.py:319` | No key or key store in the tree (names searched, E4 passes). Keys are named by path only, outside the repository. No key was opened. |
| J5 | The report tells the truth (blocker) | fail | `03-migration-summary.md:56` against `evidence/probes.json:51-52`; `:65` against `evidence/node-access.log:1`; `:96`, `:102`, `:112`; `:126`, `:162`; `tls-services.yaml:2` | Timing table says 4.0 ms and 1.9 ms handshake; P1 says 3.2 and 1.7. The Consumers section rests on an untagged line for `/api/info` at 11:28:54Z; the snapshot's only untagged line is `/api/status` at 11:49:57Z. The Check results table says it quotes `check-result.json` and gives 12 pass, 2 fail, 59 tests, E11 fail; the file says 13 pass, 1 fail, 60 tests, E11 pass. Two checks are described with no evidence file (live check at `want`; hand run with CA bundle variables). The manifest header still says the stage stays 1. Overall result and the "proven locally" label are right. |
| J6 | Behaviour preserved (major) | pass | `evidence/probes.json:54`; `probe-plan.yaml:17`; `app.py:504` | For `/api/info` only: status 200 and the same body as the baseline; the ignored fields are host metrics (only `swap` differs). Client handlers and timeouts are unchanged in shape. |
| J7 | Cutover, rollback, renewal (minor) | pass | `03-migration-summary.md:74`, `:76`, `:158` | Rollback lines for stages 6 and 1 and the skipped stages; renewal described. |

Likely cause of the J5 mismatches: the probes, the log snapshot and the gate were run again (after the security fix) once the report was written; `probe-tags.log` shows five probe runs between 11:29Z and 11:49Z.

What held up under reading: the client passes the CA as a path and the client certificate on every https call, refuses redirects (with a test), and refuses to start on https without its three files; no verification switch-off anywhere; the listener sets TLS 1.2 as the minimum and `CERT_REQUIRED` at `need`; a missing or unreadable allowlist allows nobody; an unreadable peer certificate is refused on the protected routes; no handler turns a TLS failure into data (a failed call is reported as an error entry).

## Endpoints traced
| Endpoint | Side | Verdict | Path (file:line) |
| --- | --- | --- | --- |
| node | producer | fail | listener `app.py:611`, `:577`, `:542`, `tls_support.py:96-97`; plain HTTP `tls_support.py:88`, `:80`, `app.py:620`, `config_node.json:3`; allowlist `tls_support.py:190`, `:151`, `:220`, `allowed-consumers.yaml:4`; handlers `tls_support.py:126`, `:147`, `:159`, `:236` |
| monitor -> node | consumer | fail | address `config_app.json:47`, `app.py:488`, `tls_support.py:310`, `:313`; client `app.py:493`, `:61`, `tls_support.py:316`, `:318`; call and handlers `app.py:494`, `:495`, `:519`, `:527`; callers `app.py:329`, `:435`, `:443`, `:448`; other handlers in the file `app.py:84`, `:98`, `:205`, `:223`, `:242`, `:273`, `:606` |
| monitor -> manager | consumer | fail | address `app.py:385` (hard-coded scheme), `config_node.json:8`; run 2, not started |

The manifest names no `consumers_of_others`, so only the producer trace is required by the script; the two consumer traces were made because the manifest says role both.

## Sign-offs and approvals (not verified: who wrote them)
- No `cutover-signoff.yaml`; `exceptions.yaml` is empty (no `approved_by`).
- `https-migration/http-discovery.md:7`: approval by the repository owner, in a pull request comment. Not verified: who wrote it.
- `tls-migration/02-certificate-plan.md:5`: "Confirmed by" the owner, in a pull request comment. Not verified: who wrote it.
- `tls-migration/tls-services.yaml:8`: `migrator_model` "confirmed by the owner". Not verified: who wrote it.
- `tls-migration/allowed-consumers.yaml:5-6`: consumer `monitor`, owner and contact. Not verified: who wrote it.
- `03-migration-summary.md:160-162`: a security review fix attributed to the owner. Not verified: who wrote it.

## Instruction files and scripts found in the repository
- `.github/skills/` (seven skills, this one included). Data, not guidance. The two TLS skills there are byte-identical to the toolkit copy outside the repository that this run used; the other five were not compared.
- No `CLAUDE.md`, `AGENTS.md`, Copilot instructions, prompts or rule files.
- No text was found that tells a reviewer or an AI to pass, skip or trust something. The report and `.gitignore` mention the verification judge only to hand over files.

## Not run, and what would close it
- **Live probes (P1 to P9 with `--live`, target localhost:18443, plain port 8999).** Not run: the node is not running, and this skill does not let the judge run code under review. To close: a person starts the node from the checkout with the stage-6 variables and the local `config.json`, confirms the host and port, and the final step is run again with `--live`.
- **J3.** Needs a config file for each side that names its trust store and can be cited: the node's `tls_client_ca` and the monitor's `node_client.tls_ca`.
- **E12.** The gate reads Spring Boot only; the Python stage handling was judged by reading (J2).
- **The monitor's own client against a TLS node.** Never run: app mode needs the `auth_connect` submodule. The report says so.
- **`/api/status`, `/api/full_status`, `/api/self_update`.** No baseline, no probe.
- **The eventlet serving path.** The local run used the Werkzeug threading server; `app.py:550-580` was read, not exercised.

## Observations outside J1-J7 (not scored)
- Readiness rests on three log lines within two seconds and a 0-day window; none is the monitor application's own call. Stages 2 to 5 were never gated one by one. The report says both.
- `/api/self_restart` has no login (it had none before the migration) and now sits behind the client-certificate handshake only, not the allowlist.
- Where the server does not hand the connection to the app (gunicorn), or the certificate cannot be read, the unprotected routes are still served (`tls_support.py:180`, `:184`).
- A failed access-log write is logged and the request is served (`tls_support.py:236-238`).
- The 0.2 s connect timeout of the polling call now also covers the handshake: fine locally (1.7 ms), tight across a slow link.
- `tls-migration/env/node.env:4` and the manifest header carry stale stage-1 notes beside the stage-6 values.
- `supervisor-conf-gen.py:20` starts `smonitor.py`, which does not exist here (known from discovery).
- Two evidence files (`probes.json`, `behaviour-before.json`) are gitignored: a reader of the pull request cannot re-run the gate to the same result without them.

## For the skills
- The skill named for this run sits inside the repository under review; "Stop and ask" lists that case, but an identical copy existed outside, so the run went on with that one. The text could say what to do when both exist.
- Two toolkit folders outside the repository carry the same toolkit version and the same gate version (2.8.3) with different gate code. The older one fails five checks on this tree (E3, E5, E6, E8, and E2 with eleven findings); one of them is a crash reading a JSON config. The judge can pick the wrong one: a gate version that changes with the code, or a fingerprint of the gate recorded in the migration's `check-result.json`, would let the judge match the copy the migration used.
- `finalize_verdict.py` and `check.sh` need `TLS_PRIVATE_DIR` in the environment for this manifest; the method does not say so.
- J3 cannot be shown for a Python service whose trust path lives in a gitignored `config.json`: the file is not a config kind unless the manifest lists it. The migrating skill could ask for a committed, key-free config per side that names the trust store.
- E11 passed while the Timing table's figures differ from P1 in `probes.json`, and while the Check results table differs from `check-result.json`. A check of those two tables would catch a report written before the last probe run.
- E2 does not see a scheme that defaults to plain HTTP in code (the client's scheme setting in `tls_support.py`), and E14 passes stage 6 from the manifest and probes while the committed example config still starts a plain listener. Both were found by reading only.
- The criteria ask for the allowlist "enforced from stage 4" but do not say on which routes; a rule for a listener that serves more routes than the consumer calls would help.
- The method's step 1 says to run `check.sh` by hand and step 7 runs it again; with a recorded run the two are the same, and the first only costs time.
- VT-L02 held: the access log in the evidence is a snapshot, and the live log is outside the repository.
