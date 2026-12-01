# The inventory

`https-migration/https-inventory.md` has these sections:

- **Inbound:** listeners, ports, virtual hosts, health-check paths.
- **Hard-coded URLs:** every `http://` in code, templates, config, SQL seed data, email templates, WSDL and API specs, scripts and cron entries. Mark each as *own host*, *third party* or *non-network* (XML namespaces, DTDs and documentation are not network calls; leave them alone).
- **Outbound clients:** every HTTP client call site, with the library used and whether certificate verification is enabled.
- **Cookies:** every place a cookie is set, with its current flags.
- **Scheme-dependent logic:** code that builds absolute URLs or branches on the request scheme.
- **Runtime:** language version and TLS library version, and the highest TLS version they support.
- **Built-in support:** settings or code the application already has for HTTPS (redirect switches, secure-cookie flags, HSTS options, base-URL settings) and their current values. Legacy products often support HTTPS and ship with it off; the migration is then mostly configuration. Look for this first.
- **Other plaintext protocols:** LDAP, SMTP and FTP use. Report only; they are out of scope.
- **Tests:** whether any existing test checks redirects, cookies or headers. If none does, say so and recommend recording a behaviour baseline before code changes.

## Using a discovery handoff

Read `https-migration/http-discovery.md` or the user-provided copy. Confirm each row ID and environment pair is explicitly approved for this run. At the discovery root, check the analysis with the installed `status.py --check` and compare `--fingerprint` with the recorded fingerprint. Confirm the cited callers, effective configuration and listeners still match. Use only approved rows marked **HTTPS**. If the report is draft, its evidence drifted, or the scope is unclear, return the affected rows for refresh and confirmation before changing them.

Carry the selected row IDs into `https-inventory.md` and the migration summary. Keep Phase 1's baseline and inventory approval, and run the full HTTPS verification. Classify new findings and send any proposed scope expansion back for approval.

## Using the scanner

`scripts/find-http-urls.sh <repo>` lists every plain-http line; with the allowlist as a second argument (`https-migration/https-allowlist.txt`), it leaves out the lines whose every plain-http URL the allowlist covers. The allowlist file must exist before you pass it. Expect noise: licence headers, XML namespaces, documentation and vendored libraries can be most of the raw hits. Use the "hosts by frequency" section to spot them, add each to the allowlist (one entry per line, starting with a host: `www.w3.org/2001/` or `http://www.w3.org/2001/`), and re-run.

The allowlist works URL by URL, in the plain-http section only: a line is left out when every `http://` URL on it is covered by an entry, so an allowlisted URL never hides another URL on the same line. An entry is compared with the URL alone, never with the file path: a folder named like a host hides nothing. An entry covers a URL that starts with it at a boundary: after the entry the URL ends or goes on with `/`, `?`, `#`, or a colon and a port, so `http://example.org` never covers `http://example.org.evil.test/`. An entry that ends in `/` needs no boundary. Installed skills (`.github/skills`, `.agents/skills`, `.claude/skills`, `.cursor/skills` and the other assistants' folders), the records `codebase-analysis/`, `tls-migration/` and `https-migration/`, and `node_modules/` are not scanned; `vendor/`, `local/` and `blib/` are skipped only at the repository root. The script refuses an entry shorter than 8 characters or one that does not start with a host, and prints how many URLs each entry covered. The redirect and verification sections, and `--strict`, never use the allowlist. Keep entries specific, and show the user each one you add.

## Third-party endpoints

For each third party, record whether it offers HTTPS. Checking that means a connection to the third party's host: show the user the host and port list and wait for a yes. One with no HTTPS equivalent stays on HTTP: record it in the summary under "Endpoints Remaining on HTTP" ([summary-format.md](summary-format.md)) and add, where the file format allows comments, the line:

`TODO: HTTPS not supported - requires infrastructure update`

If the marker cannot be added (the format has no comments, or the owner said not to change the file), write `marker: not added (<reason>)` in that row of the summary. `check-records.py` fails a remaining URL that has neither.
