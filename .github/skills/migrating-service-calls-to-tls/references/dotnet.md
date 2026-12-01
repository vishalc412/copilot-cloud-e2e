# .NET (ASP.NET Core and HttpClient)

Contents: producer · consumer · files and local · never do this · tests

The gate's E12 reads this stack's stage from the variables below (`TLS_CLIENT_AUTH`, `TLS_LEGACY_HTTP_ENABLED`, `TLS_ALLOWLIST_ENFORCE`), written out in env files, Dockerfiles, compose files and deployment manifests; the service's code must name them. A value from a Secret, a ConfigMap or a template, or one no file writes out, is `not run`. E12 does not read how the code uses them: the judge does ([gate-checks.md](gate-checks.md), E12).

Written for .NET 8 and Kestrel. Record the target framework from the `.csproj` first; on .NET 9 and later, prefer `X509CertificateLoader` for loading a certificate-only file.

## Producer

Stage settings come from configuration (`appsettings.json` keys, overridable by environment variables). Suggested names, used the same way on every stack page: `TLS_CLIENT_AUTH` (`want` stages 2-4, `need` from stage 5), `TLS_LEGACY_HTTP_ENABLED` (`true` stages 2-5, `false` stage 6), `TLS_ALLOWLIST` (file path), `TLS_ALLOWLIST_ENFORCE` (`false` stages 2-3, `true` from stage 4).

```csharp
var dir = builder.Configuration["TLS_DIR"] ?? throw new InvalidOperationException("TLS_DIR is not set");
var keyDir = builder.Configuration["TLS_KEY_DIR"] ?? throw new InvalidOperationException("TLS_KEY_DIR is not set");
// EVERY CA in the trust file: during a CA rotation it holds two (certificates.md, "CA rotation").
// new X509Certificate2(path) reads only the first one, and would refuse every consumer still on the old CA.
var consumersCas = new X509Certificate2Collection();
consumersCas.ImportFromPemFile($"{dir}/consumers-ca.crt");             // the root(s) of this producer's consumer CA
// tls.crt holds the leaf, then its intermediates; Kestrel sends only what it is given.
var serverChain = new X509Certificate2Collection();
serverChain.ImportFromPemFile($"{dir}/tls.crt");
var serverCert = X509Certificate2.CreateFromPemFile($"{dir}/tls.crt", $"{keyDir}/tls.key");   // the leaf, with its key
var need = builder.Configuration["TLS_CLIENT_AUTH"] == "need";
builder.WebHost.ConfigureKestrel(k => k.ListenAnyIP(8443, listen => listen.UseHttps(https =>
{
    https.ServerCertificate = serverCert;
    https.ServerCertificateChain = new X509Certificate2Collection(serverChain.Skip(1).ToArray());   // the intermediates (.NET 7+)
    https.SslProtocols = SslProtocols.Tls12 | SslProtocols.Tls13;
    https.ClientCertificateMode = need ? ClientCertificateMode.RequireCertificate
                                      : ClientCertificateMode.AllowCertificate;   // stages 2-4
    https.ClientCertificateValidation = (cert, _, _) =>
    {
        using var chain = new X509Chain();
        chain.ChainPolicy.TrustMode = X509ChainTrustMode.CustomRootTrust;    // the consumer CA, not the machine store
        chain.ChainPolicy.CustomTrustStore.AddRange(consumersCas);          // every CA of the file
        chain.ChainPolicy.ApplicationPolicy.Add(new Oid("1.3.6.1.5.5.7.3.2"));   // client authentication only
        chain.ChainPolicy.RevocationMode = X509RevocationMode.NoCheck;       // as in the kit snippet; check your CA publishes no CRL first
        return chain.Build(cert);
    };
})));
```

- The validation callback decides from `chain.Build`. It must never return `true` on its own.
- **Two-tier PKI** ([certificates.md](certificates.md), "Trust anchors"): `CustomRootTrust` wants the root in `CustomTrustStore`; an intermediate there ends in `PartialChain` and `Build` returns false. .NET has no supported partial-chain setting: trust the root. Where the root also issues other intermediates, the middleware checks the client certificate's issuer as well as its CN. On Linux no intermediate comes from a machine store: send them (`ServerCertificateChain` above, `ClientCertificateContext` below).
- **Not compiled by the toolkit's authors** (no .NET SDK on the test machine): build and test these snippets in the client's pipeline before relying on them.
- On Windows the server key loaded from PEM may need the same re-import as the client's (below).
- **Allowlist and access line,** in one middleware registered first: the certificate is `context.Connection.ClientCertificate` (null when none was sent), the CN `cert.GetNameInfo(X509NameType.SimpleName, false)`; check it against the allowlist file (re-read when it changes; an unreadable file allows nobody); write the access line from [producer.md](producer.md), `probe=<id>` from the `X-TLS-Migration-Probe` header only when it matches `[A-Za-z0-9]{1,8}`, else `-`; answer 403 for an unlisted CN when enforcing.
- **Plain HTTP (stages 2-5):** `k.ListenAnyIP(8080)` added only when `TLS_LEGACY_HTTP_ENABLED` is `true`; at stage 6 written out as `false`. Remove `UseHttpsRedirection` for service callers: a redirect is not support.
- **Health:** `MapHealthChecks` on a separate plain management port (`RequireHost("*:8081")`), bound to the node network.
- **Renewal:** `ServerCertificateSelector` can return a renewed certificate without a restart; otherwise restart after each renewal and say so in the report.
- Tests (`WebApplicationFactory` runs no TLS: test the handshake against Kestrel on a loopback port): listed consumer served; unlisted gets 403; log-only mode serves; a removed line cuts the consumer off; a missing allowlist file allows nobody.

## Consumer

```csharp
var clientCert = X509Certificate2.CreateFromPemFile($"{dir}/client.crt", $"{keyDir}/client.key");   // the leaf, with its key
var clientChain = new X509Certificate2Collection();
clientChain.ImportFromPemFile($"{dir}/client.crt");                // the leaf, then its intermediate
// EVERY CA of ca-bundle.pem: during a server CA rotation it holds the new and the previous CA.
var producerCas = new X509Certificate2Collection();
producerCas.ImportFromPemFile($"{dir}/ca-bundle.pem");
var policy = new X509ChainPolicy { TrustMode = X509ChainTrustMode.CustomRootTrust, RevocationMode = X509RevocationMode.NoCheck };
policy.CustomTrustStore.AddRange(producerCas);
services.AddHttpClient("inventory", c => c.BaseAddress = new Uri(baseUrl))  // baseUrl checked to start with https:// first
    .ConfigurePrimaryHttpMessageHandler(() => new SocketsHttpHandler { AllowAutoRedirect = false, SslOptions = {
        // The certificate and its intermediate, sent as they are (.NET 8+):
        ClientCertificateContext = SslStreamCertificateContext.Create(clientCert,
            new X509Certificate2Collection(clientChain.Skip(1).ToArray()), offline: true),
        EnabledSslProtocols = SslProtocols.Tls12 | SslProtocols.Tls13,
        CertificateChainPolicy = policy } });
```

- Throw at start-up when the base address is missing or not `https://`.
- Host name checking stays on: set no `RemoteCertificateValidationCallback`.
- On Windows a key loaded from PEM may need re-importing before TLS can use it: `new X509Certificate2(clientCert.Export(X509ContentType.Pfx))`. Check the version you use.
- A client reads its certificate once: restart after a renewal.
- **Redirects:** refuse every redirect, or follow one only to `https://` on an in-scope host ([consumer.md](consumer.md), step 7): `AllowAutoRedirect = false` on the handler (`HttpClientHandler` or `SocketsHttpHandler`), and follow an `https://` Location to an in-scope host yourself if the call needs it.
- Tests: the client is built from these files; a blank or `http://` address is refused; a server certificate for another name is refused; a redirect to `http://`, to another scheme or to a host out of scope is refused.

## Files and local

- Paths come from configuration (`TLS_DIR`, `TLS_KEY_DIR`). Keys never live in the repository, in `appsettings*.json` or in user secrets that get committed.
- Local: certificates from `tls-migration/local/certs/` (`<producer>-server.crt`, `<producer>-consumers-ca.crt`, `server-ca.crt` as the consumer's `ca-bundle.pem`, `<producer>-<consumer>.crt`); keys `$TLS_PRIVATE_DIR/local/<producer>/server.key` and `$TLS_PRIVATE_DIR/local/<producer>/<consumer>/client.key`. Put these paths only in local-only files (`.env.local`, `docker-compose.local.yml`): E10 fails `local-dev-` references anywhere else, `appsettings.Development.json` included.
- A call that must stay on plain HTTP gets exactly `// TODO: HTTPS not supported - requires infrastructure update` beside it ([analyse-and-plan.md](analyse-and-plan.md)).

## Never do this

None of these may appear, not even in tests. The gate's scanner looks for most of them; a person or the judge checks the rest:

- `HttpClientHandler.DangerousAcceptAnyServerCertificateValidator`;
- a `ServerCertificateCustomValidationCallback`, `RemoteCertificateValidationCallback` or `ServicePointManager.ServerCertificateValidationCallback` that returns `true` (as a lambda, a block or a method);
- `SslProtocols.Tls`, `SslProtocols.Tls11`, `SslProtocols.Ssl3`;
- on a producer: `AllowAnyClientCertificate()`, and from stage 5 `ClientCertificateMode.NoCertificate` or `AllowCertificate`;
- `curl -k` / `--insecure` in scripts.

## Tests and JUnit XML

E1 reads JUnit-style XML only. `dotnet test` writes TRX by itself, which E1 does not read. The JUnit logger is the `JunitXml.TestLogger` package: if the test project does not already reference it, it is an extra package a person must approve and add; you never install it. Then:

```bash
dotnet test --logger "junit;LogFilePath=build/test-results/{assembly}.xml"
```

Write to `<service>/build/test-results/` and list that folder under `evidence.tests` in the manifest. Check the logger's documentation for the version you use.
