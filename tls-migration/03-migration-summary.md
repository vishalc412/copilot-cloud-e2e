# Migration summary

**Phase reached:** step 3, plan written. Stopped for the owner's confirmation. No certificate, key or code was made or changed.

**Scope (approved in `https-migration/http-discovery.md`, local):** HTTP-003, HTTP-004 (monitor to node), HTTP-005, HTTP-007 (monitor to manager, manager listener). Side both.

**Files written:** `tls-migration/01-inventory.md`, `tls-migration/tls-services.yaml`, `tls-migration/tls-services-manager.yaml` (draft for run 2), `tls-migration/02-certificate-plan.md`, `tls-migration/allowed-consumers.yaml`, `tls-migration/allowed-consumers-manager.yaml`, `tls-migration/exceptions.yaml`, `tls-migration/evidence/inventory.json`, `tls-migration/lessons-candidates.md`, this file.

**Checks:** tests, probes and `check.sh`: not run (steps 4 to 8 run on the developer machine). `status.py --check` on `codebase-analysis/`: pass (exit 0). `assessing-change-impact`: not installed, not run. Python build command: not run.

**Human actions:** confirm the plan and the open items in `tls-migration/01-inventory.md` and `tls-migration/02-certificate-plan.md`; on the developer machine run `local-tls-up.sh` for each producer, the baseline, then the code change after confirmation.

**Limits:** HTTP/1.1 only; WebSocket/Socket.IO listed as out of scope; results are proven locally only, once the gate runs.
