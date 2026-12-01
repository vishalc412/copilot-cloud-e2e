# Frontends: Angular, React and other browser code

Contents: what changes · the frontend repository · the backend-to-backend hop · what the gate checks · never do this

A browser app does not do service-to-service mutual TLS. Its code runs on the user's machine: whatever it carries, every user has. Its calls go over HTTPS to a gateway or a backend-for-frontend (BFF) that authenticates the **user** (session, OAuth), and mutual TLS belongs on the hop **behind** it, from that backend to the services it calls.

```text
browser --HTTPS (server certificate, user login)--> gateway / BFF --mutual TLS (this skill)--> producer
```

## What changes

- **This skill:** the gateway's or BFF's calls to the producers, as a consumer ([consumer.md](consumer.md)), in-process or through a proxy beside it ([proxy.md](proxy.md)).
- **The frontend:** its base URLs move to `https://` on the gateway's public name, with `migrating-http-to-https`. No client certificate, no private CA in the bundle: the browser trusts the gateway's public certificate through the operating system.

## The frontend repository

When a frontend repository is in scope:

1. **Inventory every base URL** and the files that set them: Angular `src/environments/environment*.ts`, `proxy.conf.json` (the dev server's proxy), React `.env*` (`REACT_APP_*`, `VITE_*`, `NEXT_PUBLIC_*`), runtime config served as JSON (`assets/config.json`, `public/config.js`), the gateway or nginx config that serves the app, and service workers. Add them to `01-inventory.md` with Stack `frontend` and Pattern `n/a`.
2. **A browser URL that points straight at an internal producer** (bypassing the gateway) is a finding: it either goes through the gateway or the producer is browser-facing, and then not a mutual-TLS producer for this run. Ask the owners; record the decision.
3. **Move the URLs to HTTPS** with `migrating-http-to-https`, not with this skill's kits.
4. **Dev-server proxies** (`ng serve --proxy-config`, Vite `server.proxy`, CRA `proxy`) run on a developer's machine: a `target` that calls a producer is a consumer call from that machine. It stays a developer convenience on `localhost`; it never gets a client certificate checked into the repository.

## The backend-to-backend hop

The gateway or BFF is the consumer the producer's allowlist names (as with any gateway, [gateway.md](gateway.md)): one CN for all browser traffic. Whether a given user may call something is the BFF's decision, not the allowlist's; say so in the report.

## What the gate checks

- **E4** fails a private key or key store anywhere in a frontend tree: source (`environment.prod.ts`, assets), build output (`dist/`, `build/`), bundles and their source maps, minified strings with escaped line breaks, and a key split into string pieces. A browser bundle with a key in it has published the key: treat it as compromised, have the CA's owners revoke or re-issue, and remove the consumer from every allowlist until then.
- **E10** fails a `local-dev-` CA in build output, including a bundle.
- **E2** fails a plain `http://` to an in-scope host in frontend code like anywhere else.

## Never do this

- A client certificate or key in a browser bundle, an `assets/` folder, an environment file or a mobile web view's resources.
- A private CA added to a browser or the user's system to make a frontend call work.
- Mutual TLS from the browser to a producer as a substitute for user authentication.
