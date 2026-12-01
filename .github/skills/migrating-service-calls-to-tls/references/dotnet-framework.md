# .NET Framework 4.x: IIS, System.Net, WCF

Contents: first, decide · TLS 1.2 on .NET 4.x · certificate store or files · producer on IIS · consumer: HttpWebRequest, WebClient, HttpClient · WCF · what the gate reads · never do this

For services on .NET Framework (`TargetFrameworkVersion v4.x`, `packages.config`, `Web.config` with `system.web`), usually hosted in IIS. .NET 6 and later: [dotnet.md](dotnet.md). Written from Microsoft's documentation; not compiled or run by the toolkit's authors. Record the target framework, the Windows Server version and the IIS version first.

## First, decide

An IIS producer keeps its HTTPS bindings and client-certificate settings in IIS (`applicationHost.config`, HTTP.sys), and its protocol settings in the machine's SCHANNEL registry. None of that is in the repository, so **the gate cannot read it: E12 is `not run`** for an IIS / .NET Framework producer, whatever you change. Two ways on:

- **Recommended: the proxy pattern** ([proxy.md](proxy.md)). The IIS site keeps plain HTTP on `127.0.0.1` (a binding `127.0.0.1:9080:`), and nginx (or another proxy the owners run on Windows or in front on the same host) does mutual TLS, the allowlist and the access line. E12 then reads the proxy's config. Trust stays scoped to the producer's consumer CA, which IIS itself cannot do per site.
- **In IIS itself**, when the owners insist: the settings below, written as a request for the server's owners (`tls-migration/requests/<name>.md`). E12 stays `not run`; each setting is a named person's confirmation in the report.

A consumer on .NET Framework can do mutual TLS in-process (below), or call a loopback proxy.

## TLS 1.2 on .NET 4.x

- **Target 4.7.2 or later** where you can: `ServicePointManager.SecurityProtocol` then defaults to `SystemDefault`, and the OS picks TLS 1.2 or 1.3. On 4.6.x and older, the default may include TLS 1.0, and 4.5 does not offer TLS 1.2 unless told.
- Without retargeting, the owners set on each host (registry, outside the repository): `SchUseStrongCrypto=1` and `SystemDefaultTlsVersions=1` under the `.NETFramework\v4.0.30319` key (both the 64-bit and the `Wow6432Node` one). Write it into the request; you never change a registry.
- In code, at start-up only if retargeting and the registry are impossible: `ServicePointManager.SecurityProtocol = SecurityProtocolType.Tls12;` (add `Tls13` on 4.8 where the OS supports it). Never `|=` onto the old value, which keeps TLS 1.0 (E3 lists `SecurityProtocol |=` for review); E3 fails `Ssl3`, `Tls` and `Tls11` named in that assignment.
- **The server side** (IIS, HTTP.sys) follows SCHANNEL: the owners disable TLS 1.0 and 1.1 there (`...\SCHANNEL\Protocols\TLS 1.0\Server`, `Enabled=0`). It is machine-wide; P5 proves it from the network.

## Certificate store or files

.NET Framework has no PEM key reader (`CreateFromPemFile` is .NET 5+). Two choices, both keeping the key where it lives:

- **The Windows certificate store** (`LocalMachine\My`), the usual one: the key is made on the host by its owners (`certreq -new` with an `.inf`, which writes the CSR and keeps the key in the store), the signed certificate is accepted onto it (`certreq -accept`), and only the app pool identity gets read access to the private key. The app finds it by thumbprint. The kit's `make-csr.ps1` needs PowerShell 7; on Windows PowerShell 5.1 use `certreq`, and send only the `.csr`.
- **A PKCS#12 file** under `$TLS_PRIVATE_DIR` with its password in a separate file the platform provides: `new X509Certificate2(path, password, X509KeyStorageFlags.MachineKeySet | X509KeyStorageFlags.PersistKeySet)`. Route B in the kit; "key travelled" applies if it was made elsewhere.

**Trust** is the hard part on .NET Framework: there is no `CustomRootTrust` (that is .NET 5+). Never install the producer's or consumer's CA into `LocalMachine\Root` to make a call work: every program on that machine would then trust it. Check the chain against the planned CA in code (below), or use the proxy.

## Producer on IIS

When the owners keep TLS in IIS (E12 `not run`):

| Setting | Where | Stage |
| --- | --- | --- |
| HTTPS binding on the new port, the server certificate by thumbprint, the intermediates in `LocalMachine\CA` | IIS Manager, Bindings (`applicationHost.config`, `<binding protocol="https" bindingInformation="*:8443:" />`) | 2 |
| Client certificates **Accept** | SSL Settings (`<access sslFlags="Ssl, SslNegotiateCert" />`) | 2-4 |
| Client certificates **Require** | `<access sslFlags="Ssl, SslNegotiateCert, SslRequireCert" />` | 5-6 |
| Which CAs may issue client certificates: a Certificate Trust List with the producer's consumer CA only, in its own store (`netsh http add sslcert ... sslctlstorename=ClientAuthIssuer`), and `clientcertnegotiation=enable` | HTTP.sys, by the owners | 2 |
| The plain `http` binding | IIS Manager, Bindings | removed at 6 |

The `system.webServer/security/access` section is locked at the server level by default, so `sslFlags` in the site's `Web.config` is often ignored: the owners set it in `applicationHost.config`. The allowlist and the access-log line are the app's: an `IHttpModule` (or Global.asax `Application_AuthenticateRequest`) reads `HttpContext.Current.Request.ClientCertificate`, checks `IsPresent` and the chain against the consumer CA (below), takes the CN, answers 403 for an unlisted one when `TLS_ALLOWLIST_ENFORCE` is `true`, and writes the line ([producer.md](producer.md)). IIS's own log format cannot write it.

## Consumer: HttpWebRequest, WebClient, HttpClient

```csharp
// The planned server CA (ca-bundle.pem from the kit, converted to .cer files by the owners, or read from the PEM).
static readonly X509Certificate2 ServerCa = new X509Certificate2(@"C:\tls\inventory-server-ca.cer");

static bool CheckServer(object sender, X509Certificate cert, X509Chain chain, SslPolicyErrors errors)
{
    // Name mismatch or no certificate: refuse. Only "untrusted root" may be left, and only for the planned CA.
    if ((errors & ~SslPolicyErrors.RemoteCertificateChainErrors) != SslPolicyErrors.None) return false;
    using (var own = new X509Chain())
    {
        own.ChainPolicy.ExtraStore.Add(ServerCa);
        own.ChainPolicy.RevocationMode = X509RevocationMode.NoCheck;   // no CRL in this version (cutover.md)
        own.ChainPolicy.VerificationFlags = X509VerificationFlags.AllowUnknownCertificateAuthority;
        if (!own.Build(new X509Certificate2(cert))) return false;
        var root = own.ChainElements[own.ChainElements.Count - 1].Certificate;
        if (root.Thumbprint != ServerCa.Thumbprint) return false;      // the chain must end in the planned CA, not any root
        return own.ChainStatus.All(s => s.Status == X509ChainStatusFlags.UntrustedRoot || s.Status == X509ChainStatusFlags.NoError);
    }
}

var request = (HttpWebRequest)WebRequest.Create(baseUrl + "/stock/" + sku);
request.ClientCertificates.Add(clientCert);            // from the store, by thumbprint, with its private key
request.ServerCertificateValidationCallback = CheckServer;   // per request (4.5+), never the global ServicePointManager one
request.AllowAutoRedirect = false;                     // refuse redirects (consumer.md, step 7)
request.Timeout = 10000;
```

- `HttpClient` on 4.x: `WebRequestHandler` (System.Net.Http.WebRequestHandler) has `ClientCertificates`, `ServerCertificateValidationCallback` and `AllowAutoRedirect`; `HttpClientHandler.ClientCertificates` exists from 4.7.1. One handler, built once.
- `WebClient`: subclass it and set the same three on the request in `GetWebRequest`.
- E3 fails a callback that only returns `true`; a callback like the one above is listed for review, and the judge reads it. Keep it in one place and test it: one test that the planned CA's server is accepted, one that another CA's is refused, one that a certificate for another name is refused.

## WCF

A `basicHttpBinding` or `wsHttpBinding` over HTTPS is an HTTP call: in scope. Transport security with a client certificate:

```xml
<binding name="mtls">
  <security mode="Transport">
    <transport clientCredentialType="Certificate" />
  </security>
</binding>
<!-- client -->
<behavior name="inventoryClient">
  <clientCredentials>
    <clientCertificate storeLocation="LocalMachine" storeName="My" x509FindType="FindByThumbprint" findValue="..." />
    <serviceCertificate>
      <authentication certificateValidationMode="Custom" customCertificateValidatorType="Orders.InventoryCaValidator, Orders" />
    </serviceCertificate>
  </clientCredentials>
</behavior>
```

The endpoint `address` moves to `https://`; E2 reads it in `Web.config` and `App.config`. `certificateValidationMode="None"` fails E3. A WCF service hosted in IIS takes its client-certificate setting from IIS (above): not read by the gate. `netTcpBinding` is not HTTP: list it as out of scope.

## What the gate reads

- An IIS / .NET Framework producer: nothing; E12 is `not run`, saying so, and recommending the proxy pattern.
- A .NET Framework consumer: E2 (addresses in `Web.config`, `App.config` and code), E3 (callbacks that accept everything, `Ssl3`, `Tls` or `Tls11` in `SecurityProtocol`, WCF `certificateValidationMode="None"`), E4 (`.pfx` and keys anywhere). Its client certificate and trust are `not run: stack not read`, checked by hand with this page.

## Never do this

- `ServicePointManager.ServerCertificateValidationCallback = (s, c, ch, e) => true;`, also "temporarily".
- Install a private CA into `LocalMachine\Root` (or `CurrentUser\Root`) for a call to work.
- `SecurityProtocol |= SecurityProtocolType.Tls12` keeping TLS 1.0 on, or setting `Ssl3`, `Tls` or `Tls11`.
- A `.pfx` with its password in `Web.config` committed to the repository.
