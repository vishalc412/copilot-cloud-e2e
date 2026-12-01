// .NET 8: calling {{PRODUCER}} with your client certificate, trusting only the producer's CA.
// Not compiled by the toolkit's authors: build and test it in your pipeline first.
using System.Linq;
using System.Net.Http;
using System.Net.Security;
using System.Security.Cryptography.X509Certificates;

// client.crt holds your certificate, then its intermediate: the key goes with the first, the rest are sent with it.
var clientCert = X509Certificate2.CreateFromPemFile(
    "/etc/tls/{{PRODUCER}}/client.crt", "/etc/tls/{{PRODUCER}}/client.key");
var clientChain = new X509Certificate2Collection();
clientChain.ImportFromPemFile("/etc/tls/{{PRODUCER}}/client.crt");
// EVERY CA of ca-bundle.pem: during a server CA rotation it holds two (the new and the previous one).
// new X509Certificate2(path) would read only the first, and refuse the producer's other certificate.
var producerCas = new X509Certificate2Collection();
producerCas.ImportFromPemFile("/etc/tls/{{PRODUCER}}/ca-bundle.pem");

var policy = new X509ChainPolicy
{
    TrustMode = X509ChainTrustMode.CustomRootTrust,   // only the producer's CA (a root), not the machine store
    RevocationMode = X509RevocationMode.NoCheck,
};
policy.CustomTrustStore.AddRange(producerCas);
var handler = new SocketsHttpHandler();
handler.SslOptions.ClientCertificateContext = SslStreamCertificateContext.Create(
    clientCert, new X509Certificate2Collection(clientChain.Skip(1).ToArray()), offline: true);
handler.SslOptions.CertificateChainPolicy = policy;
// Never add a callback that returns true.
// On Windows, a key loaded from PEM may need: clientCert = new X509Certificate2(clientCert.Export(X509ContentType.Pfx));

using var http = new HttpClient(handler);
var response = await http.GetAsync("{{ENDPOINT}}");
Console.WriteLine((int)response.StatusCode);
