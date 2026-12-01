# Legacy Java: Java 8, standalone Tomcat, WildFly/JBoss, WebLogic, HttpURLConnection, HttpClient 4

Contents: first, decide · Java 8 · key and trust stores · standalone Tomcat (server.xml) · WildFly / JBoss EAP · WebLogic · clients: HttpURLConnection, Apache HttpClient 4 · what the gate reads · never do this

Written from the vendors' documentation; not compiled or run by the toolkit's authors. Record the Java version (`java -version` output the owners give you, or the build's `source`/`target`/`release`) and the container and its version before you choose.

## First, decide

| Runtime | In-process | Gate (E12) |
| --- | --- | --- |
| Spring Boot (any version this skill covers) | [java-spring.md](java-spring.md) | reads the Spring config |
| plain JDK server or client (Java 8+) | this page and [jdk-client.md](jdk-client.md) | the stage variables, named in the `.java` code |
| standalone Tomcat 8.5, 9, 10 | this page, "standalone Tomcat" | reads `server.xml` when `config_files` lists it |
| Tomcat 7 or 8.0, Java 7 or older | no: use the proxy pattern | `not run` unless `pattern: proxy` |
| WildFly / JBoss EAP | this page; settings live in `standalone.xml` or the CLI | `not run`: use the proxy pattern, or the owners confirm by hand |
| WebLogic | this page; settings live in the domain's `config.xml` and the console | `not run`: use the proxy pattern, or the owners confirm by hand |

Where the gate cannot read the container's TLS settings, **recommend the proxy pattern** ([proxy.md](proxy.md)) and say why in the plan: the gate then reads the proxy's config and the result can be proven. If the owners keep TLS in the container, the run is at best `not proven` for E12, and each setting below is a human confirmation, named in the report.

## Java 8

- **Protocols.** Java 8 clients use TLS 1.2 by default; TLS 1.3 exists from 8u261. TLS 1.0 and 1.1 are in `jdk.tls.disabledAlgorithms` from 8u291: check the update the service runs. Set the protocols explicitly anyway: `-Djdk.tls.client.protocols=TLSv1.2,TLSv1.3` (clients built on `SSLContext.getDefault()`) and `-Dhttps.protocols=TLSv1.2,TLSv1.3` (`HttpsURLConnection`); on a server, on the connector or the `SSLParameters`.
- **Older than Java 8** (Java 7 and earlier): TLS 1.2 is off by default in clients and the TLS stack is out of support. Use the proxy pattern.
- **Reading files.** The [jdk-client.md](jdk-client.md) `SSLContext` code uses Java 11 APIs (`Files.readString`). On Java 8 read the key with `new String(Files.readAllBytes(key), StandardCharsets.US_ASCII)`; `java.util.Base64` and `PKCS8EncodedKeySpec` are there. EC keys need the SunEC provider, present in standard Java 8 builds.

## Key and trust stores

- **Formats.** Java 8 reads JKS and PKCS12; its default `keystore.type` is `jks`, so always name the type (`-Djavax.net.ssl.keyStoreType=PKCS12`, `truststoreType="PKCS12"`). PEM files work in Tomcat 8.5+ (`certificateFile`, `certificateKeyFile`) and in your own code; key stores everywhere.
- **Where the key is made.** On the host that will use it (the kit's `make-csr.sh`, or `keytool -genkeypair` there by its owners, [certificates.md](certificates.md), "Where a key is made"). A key store's password is a secret: read from a file or an environment variable set by the platform, never written in `server.xml` committed to the repository (use `${...}` from a file outside it; the gate is then `not run` for that value, which is honest).
- **Trust.** A trust store of its own holding the root of the planned CA (and the previous one during a rotation). Never import the CA into the JDK's `cacerts` (that is the system store, and every Java program on the host would trust it).

## Standalone Tomcat (server.xml)

Tomcat 8.5 and later, one `SSLHostConfig` per TLS connector:

```xml
<!-- stages 2-5 only: the old plain connector. Delete it at stage 6. -->
<Connector port="8080" protocol="HTTP/1.1" connectionTimeout="20000"/>

<Connector port="8443" protocol="org.apache.coyote.http11.Http11NioProtocol" SSLEnabled="true" scheme="https" secure="true">
  <!-- optional at stages 2-4, required from stage 5 -->
  <SSLHostConfig certificateVerification="optional" protocols="TLSv1.2+TLSv1.3"
                 caCertificateFile="${catalina.base}/conf/tls/consumers-ca.crt" certificateVerificationDepth="3">
    <Certificate certificateFile="${catalina.base}/conf/tls/tls.crt"
                 certificateKeyFile="/etc/tls-private/tls.key" type="EC"/>
  </SSLHostConfig>
</Connector>
```

- `tls.crt` holds the leaf, then its intermediates (or name the intermediates in `certificateChainFile`).
- Tomcat 8.0 and 7 spell it on the `Connector`: `clientAuth="want"` / `clientAuth="true"`, `sslEnabledProtocols="TLSv1.2"`, `keystoreFile`, `truststoreFile`. The gate reads both spellings.
- **An AJP connector** (`protocol="AJP/1.3"`, usually 8009) is plain and unauthenticated by TLS: remove it, or keep it bound to loopback for a local web server; at stage 6 the gate fails one that is still in `server.xml`.
- **`optionalNoCA`** asks for a certificate and trusts any: never (E12 and the judge fail it).
- **The allowlist and the access line** are the app's: a servlet `Filter` reads the verified chain from the request attribute `javax.servlet.request.X509Certificate` (`jakarta.servlet.request.X509Certificate` on Tomcat 10), takes the CN, answers 403 for an unlisted one when `TLS_ALLOWLIST_ENFORCE` is `true`, and writes the access-log line ([producer.md](producer.md)). Read `TLS_ALLOWLIST_ENFORCE` and `TLS_ALLOWLIST` from the environment, and write them out in the deploy files, as on the other stack pages.
- **Placeholders** (`${tls.client.auth}` from `catalina.properties` or `-D`) make the gate's reading `not run` for that attribute: write the stage value into `server.xml` itself.
- **Reload.** Tomcat 8.5+ reloads a connector's certificate through JMX (`reloadSslHostConfigs`) or a restart: put it in the renewal steps.

## WildFly / JBoss EAP

Elytron, in `standalone.xml` (or `domain.xml`), usually changed with the CLI by the owners:

```text
/subsystem=elytron/key-store=inventory-ks:add(path=tls/inventory.p12, relative-to=jboss.server.config.dir, type=PKCS12, credential-reference={store=..., alias=...})
/subsystem=elytron/key-store=consumers-ts:add(path=tls/consumers-ca.p12, relative-to=jboss.server.config.dir, type=PKCS12, credential-reference={...})
/subsystem=elytron/key-manager=inventory-km:add(key-store=inventory-ks, credential-reference={...})
/subsystem=elytron/trust-manager=consumers-tm:add(key-store=consumers-ts)
/subsystem=elytron/server-ssl-context=inventory-ssl:add(key-manager=inventory-km, trust-manager=consumers-tm, protocols=[TLSv1.2, TLSv1.3], want-client-auth=true)
/subsystem=undertow/server=default-server/https-listener=https:write-attribute(name=ssl-context, value=inventory-ssl)
```

`want-client-auth=true` at stages 2-4, `need-client-auth=true` from stage 5; the plain `http-listener` stays until stage 6. You write these commands into `tls-migration/requests/<name>.md`; the owners run them. The gate does not read `standalone.xml`: E12 is `not run`; prefer the proxy pattern.

## WebLogic

Per server, in the console (Environment, Servers, the server): **Keystores** "Custom Identity and Custom Trust" (the identity key store with the server chain, a trust key store with the consumer CA only, never the demo stores), **SSL** "Two Way Client Cert Behavior": "Client Certs Requested But Not Enforced" (stages 2-4), "Client Certs Requested and Enforced" (from stage 5), minimum protocol `-Dweblogic.security.SSL.minimumProtocolVersion=TLSv1.2`, and the plain listen port disabled at stage 6. These live in the domain's `config.xml`, outside what the gate reads: E12 is `not run`. Write the change as a request for the domain's owners, or use the proxy pattern.

## Clients: HttpURLConnection, Apache HttpClient 4

Build one `SSLContext` from the files ([jdk-client.md](jdk-client.md), "One SSLContext"; Java 8 changes above) and use it on every call.

```java
// HttpsURLConnection: host-name checking stays the default; never setHostnameVerifier(...)
HttpsURLConnection c = (HttpsURLConnection) new URL(baseUrl + "/stock/" + sku).openConnection();
c.setSSLSocketFactory(tls.getSocketFactory());
c.setInstanceFollowRedirects(false);                 // refuse redirects (consumer.md, step 7)
c.setConnectTimeout(5000);
c.setReadTimeout(10000);
```

```java
// Apache HttpClient 4.5
SSLConnectionSocketFactory sockets = new SSLConnectionSocketFactory(tls, new String[] {"TLSv1.2", "TLSv1.3"}, null,
        SSLConnectionSocketFactory.getDefaultHostnameVerifier());
CloseableHttpClient client = HttpClients.custom()
        .setSSLSocketFactory(sockets)
        .disableRedirectHandling()
        .build();
```

`SSLContexts.custom().loadKeyMaterial(keyStore, password).loadTrustMaterial(trustStore, null)` builds the same context from key stores; the `null` is the trust strategy, and only `null` is right (E3 fails `TrustSelfSignedStrategy`, `TrustAllStrategy` and a lambda). HttpClient 3.x (`commons-httpclient`) is out of support: replace it, or use the proxy pattern.

## What the gate reads

- `server.xml` (`config_files` lists it): every `Connector`; per TLS connector `certificateVerification` or `clientAuth`, `protocols` or `sslEnabledProtocols` (the floor must be written), the trust file, the certificate; plain and AJP connectors (present at stages 2-5, gone at 6). The allowlist filter's `TLS_ALLOWLIST_ENFORCE` from the deploy files, and the `.java` code must name it.
- A plain-JDK service: the stage variables written out in env and deploy files, and named in its `.java` code.
- WildFly, JBoss EAP, WebLogic: `not run`, with the reason, and the proxy pattern recommended.
- What the gate does not see: a connector added in code (embedded Tomcat outside Spring), a second `server.xml` the deployment uses, `catalina.properties` values, the JVM flags the host passes. The judge checks them.

## Never do this

- Import the CA into `cacerts`, or point `javax.net.ssl.trustStore` at it.
- A `TrustManager` or `HostnameVerifier` that accepts everything, also "only for the test environment".
- `certificateVerification="optionalNoCA"`, or `clientAuth="false"` on the TLS connector after stage 1.
- A key store with its password committed beside it.
