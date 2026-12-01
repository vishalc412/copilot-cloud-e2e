# copilot-cloud-e2e

Test repository for an end-to-end run of the codebase-analysis and HTTP-to-HTTPS skills
with the GitHub Copilot cloud agent (build 1.12.3-analysis.7).

The application code is **smonitor** by Yukai (Kelvin) Miao, MIT licence
([LICENSE.md](LICENSE.md)), copied unchanged from
https://github.com/tjumyk/smonitor at commit `05adab79e1973f1e4d02876efe4f367fdacc0e50`.
Its own README is [README.upstream.md](README.upstream.md).

The skills are under `.github/skills/`. Work happens through issues assigned to Copilot;
every pull request is reviewed before it is merged.

## HTTPS for the monitor listener

The monitor listener (`app.py`) serves plain HTTP unless these optional `server` settings are set in `config.json`
(they are unset in `config_app.json` and `config_node.json`):

| Setting | Meaning |
| --- | --- |
| `tls_cert`, `tls_key` | Paths to the PEM certificate chain and private key. Set both: the listener then serves TLS 1.2 or later and the session cookie gets `Secure`, `HttpOnly` and `SameSite=Lax`. Never commit the key. |
| `public_url` | Public base URL of the monitor, e.g. `https://monitor.example.org:8999`. The manager page links to it; when unset the link is built from `host` and `port` (`https` if `tls_cert` and `tls_key` are set, `localhost` for `0.0.0.0`). |

The `tls_cert` and `tls_key` settings apply only when the monitor is started with `python app.py`. Under gunicorn or
another WSGI server they are ignored: give that server its own certificate and key (for gunicorn, `--certfile` and
`--keyfile`) and set `public_url`. Starting `app.py` with `tls_cert` and a `public_url` that uses the plain HTTP scheme is refused.
`public_url` is used by the manager page only when it starts with `https://`.

There is no proxy and no second plain listener, so the HTTP to HTTPS redirect (`308`) and `Strict-Transport-Security`
are set at the termination point by a person (see `https-migration/https-migration-summary.md`).
Nodes use the same listener; the monitor still polls them over plain HTTP until the mutual-TLS migration, so do not set
`tls_cert` on a node before then.
