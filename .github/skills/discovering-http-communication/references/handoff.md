# HTTP discovery handoff

Use `https-migration/http-discovery.md`. Record the repository-relative analysis folder, requested scope, reviewed environments, and the analysis status and fingerprint from the installed analysis skill. Get the fingerprint with `status.py --repo . --analysis <analysis-folder> --fingerprint`. Record a timestamp and the limits of the source and deployment evidence.

Use stable row IDs, for example `HTTP-001`. Cite locations as `path:line` relative to the analyzed repository. Preserve file names with spaces. Keep endpoint identities to scheme, safe host or service name, port, and a route template. Omit credentials, query values, and private identifiers embedded in paths.

## Component coverage

| Component | Environment | Files or evidence checked | HTTP row IDs or reason none found | Gaps |
| --- | --- | --- | --- | --- |

## HTTP paths

| ID | Environment | Caller and purpose | Configuration and precedence | Listener or upstream | Proxy hops and TLS termination | Impacted components | Evidence | Disposition |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |

Use a row per effective route and environment. Use one disposition per row: **HTTPS**, **mTLS**, **retain**, **out of scope**, or **unresolved**. For retain and out-of-scope rows include the reason. For unresolved rows include the evidence needed and its owner when known. State which hops are confirmed and which are unknown. Name any route or caller whose availability the migration must protect.

Example: `HTTP-001` links the Orders client at `orders/client.py:24` to `INVENTORY_BASE_URL` at `deploy/orders.yaml:31`, then to the Inventory listener at `inventory/server.py:19`. If ingress termination is set outside the supplied manifests, record that gap before approving any change that depends on it.

## User approval

Use the status **Draft** until the user confirms the exact row IDs and reviewed environments for the migration. Then set status to **Approved**. Record `Approved by`, where the person confirmed it, and the exact row ID and environment pairs approved, such as `HTTP-001 / staging`. Approval applies only to those pairs. Reconfirm a changed row, scope, or effective route.

The migrator rechecks the analysis status and fingerprint at the discovery root before using the report. It confirms the cited caller, configuration, and target still match, then maps approved IDs into its native inventory and plan. If the analysis or evidence drifted, refresh the relevant discovery rows and reconfirm them. Add new findings to discovery for review before including them in the migration. Each migration skill still runs its normal baseline, approvals, and verification.
