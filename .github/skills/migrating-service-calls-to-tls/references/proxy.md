# The proxy pattern: mutual TLS beside the service, for any language

Contents: when · the shape · the plan · the app on loopback · producer side (inbound) · the access-log line · identity for the app · consumer side (outbound) · stages with a proxy · health checks · Kubernetes sidecar · VM and systemd · rotation · what the gate reads · limits

The service keeps plain HTTP, but only on `127.0.0.1` (or `::1`, or a Unix socket). A proxy beside it, on the same host or in the same pod, does the TLS:

- **producer side (inbound):** the proxy terminates mutual TLS, checks the caller's certificate against the producer's consumer CA, enforces the allowlist, writes the access-log line and passes the request to the app on loopback;
- **consumer side (outbound):** the app calls the proxy on loopback in plain HTTP; the proxy originates mutual TLS to the producer with the consumer's certificate, verifying the producer's certificate and host name.

It needs no TLS code in the app, so it works for every language: an in-house one, a legacy runtime, a service whose code cannot change. Everything else in the skill is unchanged: certificates, kits, the allowlist, the six stages, the probes (they reach the proxy's port from the network side, as before), readiness and the gate.

## When

Choose it, and record it, when any of these holds (the decision rule is in [generic-stack.md](generic-stack.md)):

- the stack has no page in this skill, or is in-house (its runtime's TLS API is unknown);
- the runtime has no usable TLS 1.2 server with client-certificate checking (old .NET Framework on IIS you cannot reconfigure, old JVMs, embedded servers);
- the service's code cannot change, or its TLS settings live outside the repository (IIS bindings, WebLogic's `config.xml`): E12 cannot read those and stays `not run`;
- the server hides the client certificate from the app (uvicorn, gunicorn and most PaaS front ends).

Supported proxies: **nginx** (recommended where nothing else is decided: it writes the access-log line, answers 403 and sets the identity header itself), **Envoy** (static YAML or JSON), **stunnel** (consumer side; on the producer side only up to stage 3, see below). HAProxy works the same way, but the gate has no reader for it: its stage settings are `not run`.

The proxy beside the service is not the "TLS-terminating proxy" of [kubernetes.md](kubernetes.md), "Service mesh": that one sits in front of many services and hides the caller. This one is part of the service, sees the caller's certificate, and is where the allowlist lives. A shared ingress or load balancer that terminates TLS in front of it is still a stop.

## The shape

```text
producer host or pod                              consumer host or pod
+-------------------------------------+           +----------------------------------+
| proxy :8443  mutual TLS, allowlist  |<==mTLS====| proxy 127.0.0.1:15001            |
|   |  (and :8080 plain, stages 2-5)  |           |   ^  client cert, server CA,     |
|   v                                 |           |   |  host name checked           |
| app 127.0.0.1:9080  plain HTTP      |           | app: http://127.0.0.1:15001/...  |
+-------------------------------------+           +----------------------------------+
```

## The plan

In `tls-services.yaml`, per side, the pattern, the proxy's kind and its config file (in the repository):

```yaml
producer:
  name: inventory
  stage: 1
  pattern: proxy                       # in-process (default) | proxy
  proxy:
    kind: nginx                        # nginx | envoy | stunnel  (haproxy: not read by the gate)
    config: deploy/proxy/nginx.conf    # every file it includes must be in the repository too
    app_listen: 127.0.0.1:9080         # where the app listens: loopback or unix:/run/inventory.sock; never the old plain port
    identity_header: X-Client-CN       # optional: the header that carries the verified CN to the app
    health_port: 8081                  # optional: a plain listener that serves health only
  config_files: [inventory/app.env]    # the app's own settings, where its listen address is written
  legacy_http_port: 8080               # now served by the proxy's plain listener (stages 2-5)
consumer:
  pattern: proxy
  proxy:
    kind: envoy
    config: deploy/proxy/envoy-egress.yaml
    loopback_listen: [127.0.0.1:15001] # where the app sends its plain-HTTP calls
```

Record the choice and why in `01-inventory.md` (columns Stack and Pattern, [analyse-and-plan.md](analyse-and-plan.md)) and in `02-certificate-plan.md`: the certificate and key are the **proxy's** now. They live where the proxy runs (a Secret mounted into the proxy container, a folder only the proxy's user can read), never in the app's image, never in the repository.

## The app on loopback

Move the app off its old address: from `0.0.0.0:8080` to `127.0.0.1:9080` (a new port: the old one becomes the proxy's plain listener, and at stage 6 nothing answers there). Write the address out where the gate can read it:

- `producer.proxy.app_listen` in the manifest; and
- the app's own setting, written in an env file, a Dockerfile `ENV`, a compose file or a Kubernetes manifest: `TLS_APP_LISTEN=127.0.0.1:9080` (the generic contract's name, [generic-stack.md](generic-stack.md)), or the runtime's own (`BIND_ADDRESS`, `LISTEN_ADDRESS`, `SERVER_ADDRESS`, `server.address`, `ASPNETCORE_URLS`).

E12 fails any of these that is not loopback, and is `not run` when none is written (a port alone, `PORT=9080`, usually means every interface). A Unix socket (`unix:/run/inventory.sock`, owned by the app's and the proxy's group, mode `0660`) is even better: nothing on the network can reach it.

## Producer side (inbound)

The proxy's TLS listener:

- the server certificate **chain** (leaf, then intermediates) and its key;
- client certificates **requested** at stages 2-4 and **required** from stage 5, verified against the **producer's consumer CA** (the root, [certificates.md](certificates.md), "Trust anchors"), never the system store;
- TLS 1.2 and 1.3 only, written out (defaults differ between versions);
- the allowlist from `allowed-consumers.yaml`: log-only at stages 2-3, a caller whose CN is not listed gets **403** from stage 4;
- requests passed to `app_listen` only.

### nginx

```nginx
# The CN of a verified client certificate, "-" without one. Anchor it at the start of the RFC 2253 subject (^CN=):
# (^|,)CN= also matches after an escaped comma ("\,") inside another attribute. The value class has no comma or
# backslash. The certificate's CN must be its last RDN (nginx prints it first); $ssl_client_s_dn_legacy is refused.
map $ssl_client_s_dn $tls_cn { default "-"; "~^CN=(?<cn>[A-Za-z0-9_.-]+)(,|$)" $cn; }
# The allowlist: one line per id in allowed-consumers.yaml (tls-probe-allowed included). Rebuild it when the file changes.
map $tls_cn $tls_listed { default 0; orders 1; tls-probe-allowed 1; }
map "$scheme:$ssl_client_verify:$tls_listed" $tls_allowed { "~^https:SUCCESS:1$" yes; "~^https:SUCCESS:0$" no; default n/a; }
map $ssl_client_verify $tls_client_cert { SUCCESS yes; default no; }
map $http_x_tls_migration_probe $tls_probe { "~^[A-Za-z0-9]{1,8}$" $http_x_tls_migration_probe; default "-"; }
log_format tls_migration 'tls-migration access ts=$time_iso8601 scheme=$scheme client_cert=$tls_client_cert '
                         'cn=$tls_cn allowed=$tls_allowed probe=$tls_probe path=$request_uri';
upstream inventory_app { server 127.0.0.1:9080; }          # app_listen; or server unix:/run/inventory.sock;

server {
    listen 8443 ssl;
    ssl_certificate         /etc/tls/tls.crt;               # leaf, then intermediates
    ssl_certificate_key     /etc/tls/tls.key;
    ssl_client_certificate  /etc/tls/consumers-ca.crt;      # the producer's consumer CA (root)
    ssl_verify_client       optional;                       # stages 2-4; "on" from stage 5
    ssl_verify_depth        3;
    ssl_protocols           TLSv1.2 TLSv1.3;
    access_log /var/log/inventory/access.log tls_migration;
    location / {
        if ($tls_allowed = no) { return 403; }              # from stage 4; leave the line out before it
        proxy_set_header X-Client-CN $tls_cn;               # identity for the app, set by the proxy, never passed through
        proxy_pass http://inventory_app;
    }
}
server {                                                    # the old plain port, stages 2-5 only; delete at stage 6
    listen 8080;
    access_log /var/log/inventory/access.log tls_migration;
    location / {
        proxy_set_header X-Client-CN "";                    # a plain caller has no identity, whatever it sends
        proxy_pass http://inventory_app;
    }
}
```

Never `ssl_verify_client optional_no_ca` (E3 fails it): it asks for a certificate and trusts any. Before stage 4 the allowlist line is left out, and `$tls_allowed` still shows who would be refused.

### Envoy

The TLS listener's `DownstreamTlsContext` and an RBAC filter:

```yaml
transport_socket:
  name: envoy.transport_sockets.tls
  typed_config:
    "@type": type.googleapis.com/envoy.extensions.transport_sockets.tls.v3.DownstreamTlsContext
    require_client_certificate: true          # from stage 5; leave it out (false) at stages 2-4
    common_tls_context:
      tls_params:
        tls_minimum_protocol_version: TLSv1_2
      tls_certificates:
        - certificate_chain: {filename: /etc/tls/tls.crt}
          private_key: {filename: /etc/tls/tls.key}
      validation_context:
        trusted_ca: {filename: /etc/tls/consumers-ca.crt}
# in the http_connection_manager:
forward_client_cert_details: SANITIZE_SET     # the app gets x-forwarded-client-cert from Envoy only
http_filters:
  - name: envoy.filters.http.rbac
    typed_config:
      "@type": type.googleapis.com/envoy.extensions.filters.http.rbac.v3.RBAC
      rules:                                  # stages 2-3: shadow_rules (log-only); from stage 4: rules (403)
        action: ALLOW
        policies:
          allowed-consumers:
            permissions: [{any: true}]
            principals:
              - authenticated: {principal_name: {exact: orders}}
              - authenticated: {principal_name: {exact: tls-probe-allowed}}
```

Write the YAML in block style for the gate's reader (shown in flow style here for space; without PyYAML the gate refuses flow maps and is then `not run`). `principal_name` is matched against the certificate's URI SAN, DNS SAN, then subject: with CN-only client certificates write `safe_regex: {regex: "^CN=orders(,|$)"}`. Envoy cannot write the access-log line with the CN alone: the app writes it from `x-forwarded-proto` and `x-forwarded-client-cert`, or put nginx in front instead.

### stunnel

stunnel works on TCP. It can require and verify client certificates (`verifyChain = yes`; `requireCert = no` for stages 2-4) and refuse callers by name (`checkHost = orders`, one line each), but it refuses them in the handshake, never with 403, and passes no identity and no access-log line to the app. P4 (403 for an unlisted CN) and readiness cannot pass behind it from stage 4: E12 fails there. Use it on the consumer side, or on the producer side up to stage 3 while nginx or Envoy is prepared.

## The access-log line

Readiness reads the line in [producer.md](producer.md), "The access-log line", exactly. nginx writes it with the `log_format` above, for both listeners, into one file (`$time_iso8601` gives an offset such as `+00:00`, which readiness accepts). Point `producer.access_log` at the snapshot as usual. A plain-HTTP caller that reaches the app directly (an app still bound to `0.0.0.0`) is in no proxy log: one more reason for loopback.

## Identity for the app

With the allowlist in the proxy, most apps need no identity at all. When the app does need the caller (auditing, per-consumer limits):

- the proxy **sets** the header from the verified certificate on the TLS listener (`proxy_set_header X-Client-CN $tls_cn;`; Envoy `forward_client_cert_details: SANITIZE_SET` for `x-forwarded-client-cert`);
- every other listener **clears** it (`proxy_set_header X-Client-CN "";`; Envoy's default `SANITIZE` removes XFCC). Never `FORWARD_ONLY`, `APPEND_FORWARD` or `ALWAYS_FORWARD_ONLY`;
- the app trusts the header only because nothing but the proxy can reach it: loopback, again.

Name it in `producer.proxy.identity_header`; E12 then checks both rules on every listener.

## Consumer side (outbound)

The app's base URL becomes the proxy's loopback listener, `http://127.0.0.1:15001`; the proxy calls `https://inventory:8443` with:

- the consumer's certificate chain and key (made where the proxy runs: [certificates.md](certificates.md), "Where a key is made");
- trust: the kit's `ca-bundle.pem` only;
- the certificate **and the host name** checked;
- TLS 1.2 or later, written out.

```nginx
server {
    listen 127.0.0.1:15001;                                 # loopback only: anyone who reaches it uses the consumer's certificate
    location / {
        proxy_pass https://inventory:8443;
        proxy_ssl_certificate         /etc/tls/client.crt;  # leaf, then intermediates
        proxy_ssl_certificate_key     /etc/tls/client.key;
        proxy_ssl_trusted_certificate /etc/tls/ca-bundle.pem;
        proxy_ssl_verify              on;                   # OFF by default in nginx: E12 fails it missing
        proxy_ssl_verify_depth        3;
        proxy_ssl_name                inventory;            # checked against the certificate (defaults to the proxy_pass host)
        proxy_ssl_server_name         on;
        proxy_ssl_protocols           TLSv1.2 TLSv1.3;
    }
}
```

```ini
; stunnel
[inventory-out]
client = yes
accept = 127.0.0.1:15001
connect = inventory:8443
cert = /etc/tls/client.crt
key = /etc/tls/client.key
CAfile = /etc/tls/ca-bundle.pem
verifyChain = yes
checkHost = inventory
sslVersionMin = TLSv1.2
```

Envoy: an `UpstreamTlsContext` on the cluster with `tls_certificates`, `validation_context.trusted_ca` and `match_typed_subject_alt_names` (Envoy checks no host name without it), `sni: inventory`.

The consumer's rules still hold for the app: no retry over another address, no "try the proxy, then the producer directly", and redirects refused (a `Location:` the proxy passes back is followed by the app's own client: refuse it there, [consumer.md](consumer.md), step 7). `verify.sh` from the kit is run where the proxy runs, with the proxy's certificate.

## Stages with a proxy

| Stage | Producer's proxy | Rollback |
| --- | --- | --- |
| 1 | certificates and trust in place where the proxy runs; app still on its old address | nothing |
| 2 | app moved to `app_listen`; proxy TLS listener (`optional` / no `require_client_certificate`) **and** plain listener on the old port, both to the app; health moved (below) | restore the app's old address, remove the proxy |
| 3 | consumers move | nothing on the producer |
| 4 | allowlist enforced: `return 403` (nginx), `rules` instead of `shadow_rules` (Envoy) | the line out / `shadow_rules` |
| 5 | `ssl_verify_client on` / `require_client_certificate: true` | `optional` / `false` |
| 6 | the plain listener deleted, written out of every config the deployment uses | add the plain `server` block back |

The proxy's plain listener is the "legacy connector" of the other stacks; the allowlist in the proxy is the "allowlist filter". Readiness, sign-offs and P7 are unchanged: P7 probes the old port on the host, where nothing answers at stage 6 because the app is on loopback.

## Health checks

A platform probe has no client certificate. Give the proxy a plain listener that serves the health path only (`location = /healthz { proxy_pass http://inventory_app/health; }` and nothing else), name its port `producer.proxy.health_port` and in the probe plan (P10), and limit it to the node network. The app's own port is never the health port: the platform cannot reach loopback.

## Kubernetes sidecar

App and proxy are two containers of one pod: they share `127.0.0.1`.

```yaml
containers:
  - name: inventory                     # the app
    env: [{name: TLS_APP_LISTEN, value: "127.0.0.1:9080"}]
    # no containerPort for 9080: nothing outside the pod reaches it
  - name: tls-proxy
    image: <the approved nginx image, pinned by digest>
    ports: [{name: https, containerPort: 8443}, {name: health, containerPort: 8081}]
    volumeMounts:
      - {name: proxy-config, mountPath: /etc/nginx/nginx.conf, subPath: nginx.conf, readOnly: true}
      - {name: tls, mountPath: /etc/tls, readOnly: true}      # the server Secret and the consumer CA (kubernetes.md, "Mounting")
```

- The Service's `targetPort` is the proxy's `8443` (and `8080` during stages 2-5); never `9080`. Name the port `https` or `tcp` under a mesh sidecar ([kubernetes.md](kubernetes.md)).
- The proxy config in a ConfigMap is public; the key only in the Secret, mounted into the proxy container alone. Mount the Secret as a folder, not with `subPath`, or renewals never arrive.
- A `NetworkPolicy` admits callers to `8443` only.
- An injected mesh sidecar as well is a platform decision ([kubernetes.md](kubernetes.md), "Service mesh"): record it.

## VM and systemd

The proxy is its own unit on the same host, started after the app and stopped with it:

```ini
# inventory-tls-proxy.service
[Unit]
Description=mutual TLS for inventory
After=network-online.target inventory.service
BindsTo=inventory.service
[Service]
ExecStart=/usr/sbin/nginx -c /etc/inventory/proxy/nginx.conf -g 'daemon off;'
ExecReload=/bin/kill -HUP $MAINPID
User=inventory-proxy
ProtectSystem=strict
ReadOnlyPaths=/etc/inventory/proxy /etc/inventory/tls
[Install]
WantedBy=multi-user.target
```

The key file belongs to the proxy's user, mode `0600`; the app's user cannot read it. The firewall opens `8443` (and the old port during stages 2-5), never the app's port. You write these files; a person installs and starts them ("never start services").

## Rotation

- **Server certificate:** the proxy reads its files at start and on reload: nginx `nginx -s reload` (or `systemctl reload`), Envoy SDS or a hot restart, stunnel `SIGHUP`. Put the reload into the renewal steps ([cutover.md](cutover.md)); in Kubernetes, a reloader or a rollout after the Secret changes.
- **Client certificate (consumer side):** the same: the proxy, not the app, must reload.
- **Consumer CA rotation:** the trust file holds both CAs during the overlap ([certificates.md](certificates.md), "CA rotation"); reload.
- **Allowlist:** the proxy's map (nginx) or RBAC policy (Envoy) is generated from `allowed-consumers.yaml`; E12 fails a proxy allowlist that differs from it. Revoking a consumer is deleting its line in both, then a reload.

## What the gate reads

Gate 2.8.3, for a side with `pattern: proxy`:

- **E12** reads the proxy's config (nginx with its includes, Envoy's static YAML or JSON, stunnel): per TLS listener the client-certificate mode (want/need), the trust store, the chain and key, the protocol floor (it must be written), weak ciphers, the allowlist (enforced with 403 from stage 4 on every nginx location and every Envoy route that reaches the app, nested locations included; in nginx every `*_pass` handler reaches the app — `proxy_pass`, `fastcgi_pass`, `uwsgi_pass`, `scgi_pass`, `grpc_pass`, `memcached_pass` — and its target must be `app_listen` on loopback; a `map` alone is never enforcement, each such location needs its own or the server's `if (…) { return 403; }`; a `set` of a variable the maps use anywhere in the server, an `if` block included, counts as not guarded; the check must refuse not only an unlisted CN but also CNs made from each listed name (`<name>x`, `x<name>`, `<name>.evil`, the name inside another attribute, before or after the CN), and a comma escaped inside another attribute (`O=x\,CN=<name>,CN=…`), so every map pattern, the one that extracts the CN included, must be anchored to the whole CN at the start of the subject, `~^CN=<name>(,|$)` or `~^CN=(?<cn>[A-Za-z0-9_.-]+)(,|$)` (the `(^|,)CN=` form is refused); a map on `$ssl_client_s_dn_legacy` is refused, as its values are not escaped; a `geo`, `split_clients`, `js_set`, `perl_set`, `set_by_lua*` or second `map` that defines the allowlist's variable, or a variable it is computed from, counts as not guarded; a `map` or `if` regular expression that could backtrack without bound is not evaluated and E12 is `not run`; in Envoy an HTTP filter before RBAC that runs code or calls out (`lua`, `wasm`, `golang`, `ext_authz`, `ext_proc`) or that the gate does not know leaves the allowlist not enforced; the CNs it lets through equal `allowed-consumers.yaml`); the plain listener (present at stages 2-5, gone at 6); every upstream on loopback and equal to `app_listen`; the app's written listen address on loopback; the identity header set and cleared in every location (nginx inherits `proxy_set_header` only into a level that sets none); an nginx `stream` server and an Envoy `tcp_proxy` chain as listeners. Consumer side: each outbound listener on loopback, with a certificate and key, a trust store that is not a system store, the certificate and host name checked, TLS 1.2+. A file it cannot read (an include outside the repository or past the include budget, a stunnel `include =`, a `mail` block, a content handler it does not read such as `content_by_lua*`, `js_content` or `perl`, `dynamic_resources`, a flow-style Envoy file without PyYAML) is `not run`.
- **E7** holds the trust store the proxy's config names against the plan, as it does for Spring.
- **E2** lets a plain-HTTP address through only when the plan says `pattern: proxy`, the host is loopback (or the declared Unix socket), and the port is `app_listen` or a `loopback_listen` port that plain HTTP was never served on. It is listed for review. Anything else still fails.
- **E6** binds recorded probes to the proxy's config and its includes: change it, probe again. The probes themselves are unchanged and network-side.

## Limits

- Keep the proxy's config as its own file in the repository (generate the ConfigMap from it, with Kustomize's `configMapGenerator` or Helm's `.Files.Get`): a config written inline in a ConfigMap's YAML is not read as a proxy config.
- The gate reads the proxy's config **as written**: not that the deployment runs it, not a config generated at start-up, not HAProxy, not an Envoy fed by a control plane (xDS).
- It evaluates the nginx allowlist from `map` blocks and `if` tests for a caller with a verified certificate whose CN is not listed and for callers whose CN is made from a listed name (longer, prefixed, with a suffix, the name inside another attribute of the subject before or after the CN, or after an escaped comma, `O=x\,CN=<name>,CN=…`); only patterns anchored at the start of the RFC 2253 subject (`^CN=`) pass, so a certificate whose CN is not its last RDN is refused, and `$ssl_client_s_dn_legacy` (values not escaped) is refused; `geo`, `split_clients`, njs, Lua or `auth_request` are not read, and such an allowlist counts as not enforced. A `geo`, `split_clients`, `js_set`, `perl_set` or `set_by_lua*` that defines a variable of the allowlist (the variable the `if` tests, or one a map computes it from), a second `map` of the same variable, or a `map` of a variable nginx sets from the certificate (`$ssl_client_s_dn`) makes every location not guarded. A `map` or `if` regular expression is evaluated only within bounds, as nginx's PCRE backtracks too: at most 256 characters, no backreference, no repeated group that holds a quantifier or an alternation (`(a+)+`, `(a|ab)*`), at most two unbounded quantifiers and eight optional parts or alternatives, matched against at most 1,024 characters; a pattern outside these bounds is not evaluated and E12 is `not run` (rewrite it, for example `~^CN=<name>$`). A `set` (or `auth_request_set`, `js_set`, `perl_set`) of a variable the maps use anywhere in a server makes every location of that server not guarded, even one where it could not run first. A TLS server in which no `*_pass` handler is found and no check refuses every caller has no allowlist, whatever `map` blocks exist. The CNs it compares with `allowed-consumers.yaml` are read by convention (a map keyed on the CN, value `1`, or `CN=<name>` in a regex). For Envoy only `exact` principals and the `^CN=<name>(,|$)` regex count as names; `(^|,)CN=<name>(,|$)` is refused, as it matches after an escaped comma (`\,`) inside another attribute. An Envoy RBAC filter proves the allowlist only when every HTTP filter before it is one the gate knows sends nothing on (`health_check`, `cors`, `buffer`, `compressor`, `decompressor`, `gzip`, `grpc_web`, `grpc_stats`, `fault`, `local_ratelimit`, `cdn_loop`, judged by `typed_config` `@type`, else the name); put `lua`, `wasm`, `golang`, `ext_authz`, `ext_proc` and any other filter after RBAC.
- That nothing but the proxy can reach the app rests on the written listen address; a second process or port is the judge's to look for.
- A shared ingress, load balancer or mesh that terminates TLS in front of the proxy still hides the caller: the stop in SKILL.md holds.
