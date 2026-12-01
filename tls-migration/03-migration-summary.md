# Migration summary

**Confirmed by: vishalc412, in a comment on this pull request on 2026-12-01**

The plan (steps 1 to 3) is confirmed, including the known effect that the manager's browser page stops working once client certificates are required (only the `operator` command-line client reaches it). No code change in this pull request: step 6 runs as a separate task after the HTTPS listener change is merged, because both touch `app.py:490`.

**Phase reached:** step 3, plan written. Plan confirmed by the owner; stopped. No certificate, key or code was made or changed.

**Scope (approved in `https-migration/http-discovery.md`, local):** HTTP-003, HTTP-004 (monitor to node), HTTP-005, HTTP-007 (monitor to manager, manager listener). Side both.

**Files written:** `tls-migration/01-inventory.md`, `tls-migration/tls-services.yaml`, `tls-migration/tls-services-manager.yaml` (draft for run 2), `tls-migration/02-certificate-plan.md`, `tls-migration/allowed-consumers.yaml`, `tls-migration/allowed-consumers-manager.yaml`, `tls-migration/exceptions.yaml`, `tls-migration/evidence/inventory.json`, `tls-migration/lessons-candidates.md`, this file.

**Checks:** tests, probes and `check.sh`: not run (steps 4 to 8 run on the developer machine). `status.py --check` on `codebase-analysis/`: pass (exit 0). `assessing-change-impact`: not installed, not run. Python build command: not run.

**Human actions:** on the developer machine run `local-tls-up.sh` for each producer, the baseline, then the code change after confirmation.

**Limits:** HTTP/1.1 only; WebSocket/Socket.IO listed as out of scope; results are proven locally only, once the gate runs.
