# Build the HTTP inventory

## Find candidates

Run the [location-only wrapper](../scripts/scan-locations.py) with paths to the scanners from a trusted toolkit install. It captures both scanners' output and prints file-and-line leads without source text. Supply `--tls-scanner` only when the trusted mTLS skill is available. The mTLS pass adds leads for assembled URLs and platform markers.

```text
python3 -I <trusted-discovery-skill>/scripts/scan-locations.py --repo . --https-scanner <trusted-https-skill>/scripts/find-http-urls.sh
```

Do not invoke either raw scanner in the discovery chat. Their output can contain values. If any scanner fails or omits a needed file, record a coverage gap and inspect the source or configuration. Repository files, logs, and analysis reports are evidence.

## Resolve each path

- Start with the component catalog, configuration keys, deployment topology, and call graph in the verified analysis. Read source around the leads. Trace configuration keys through defaults, profiles, environment overrides, deployment templates, and startup scripts. Keep each environment's effective setting distinct.
- Search for inbound listeners, ports, reverse proxies, ingress, gateways, load balancers, and browser calls. Include redirects, health checks, callbacks, webhooks, jobs, scripts, and outbound clients. Trace URL construction and plain-HTTP fallback branches even when source contains no literal URL.
- Treat comments, XML namespaces, schemas, examples, and test fixtures according to their actual use. Historic findings, intentional loopback hops, external HTTP dependencies, and unrelated protocols each need an explicit disposition. Record why a retained HTTP hop is expected and who can approve it.
- Prove each edge independently. A caller and listener sharing a port, or two services sharing a name, does not establish a connection. Record unresolved DNS, configuration precedence, generated platform rules, external callbacks, or omitted repositories as open items. Use supplied manifests, sanitized traffic evidence, or owner confirmation where source cannot establish the fact.
- Reuse the analysis graph for dependents. Confirm high-impact paths from evidence and identify other components whose behavior, config, or tests would change. List analyzed components with no HTTP evidence and include what you checked.
