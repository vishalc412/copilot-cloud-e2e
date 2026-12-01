# Details for the change steps

Read before Phase 2, step 1.

- **The application's own redirect.** It usually covers only dynamic pages, so static files stay on plain HTTP. Some applications build the redirect URL from the request parameters; for a form POST that copies passwords and API keys into the URL, and from there into access logs and browser history. If the application has its own redirect, the Form POST check in [verification.md](verification.md) shows whether it leaks.
- **`308`** keeps the method and body; `301` turns a POST into a GET for many clients.
- **HSTS in the application** only when the application itself terminates TLS.
- **Health checks.** A plain-HTTP health check receives the redirect once it is on; make the check send the forwarded-scheme header or accept the redirect.
- **Public base URL.** It replaces both hard-coded `http://` own-host URLs and URLs derived from the request environment.
- **Outbound redirects.** Most HTTP clients follow redirects on their own, including one from `https://` to `http://`, which silently undoes the change. For every outbound call you switch, refuse a redirect to anything but `https://`: an allow-list of the one scheme, never a refusal of `http://` alone, so `ftp://`, `file://`, `data:` and any other scheme are refused too (Python `urllib`: a `HTTPRedirectHandler` subclass whose `redirect_request` raises unless the target starts with `https://`; `requests`: `allow_redirects=False`, then follow only an `https://` Location yourself; `httpx`: `follow_redirects=False`; curl: `--proto-redir =https`; Java `HttpClient`: `Redirect.NEVER`; Node: `maxRedirects: 0`; Go: a `CheckRedirect` that refuses a non-`https` URL; Perl: see [perl-tls.md](perl-tls.md)). Add a test that a redirect to `http://` fails and one that a redirect to another non-HTTPS scheme (for example `ftp://`) fails. `scripts/find-http-urls.sh --strict` lists every client that still follows redirects.
