# Any stack: the contract, in-process or proxy, and when to stop

Contents: classify each service · the decision rule · what a runtime must provide (in-process) · stop and ask · tests and evidence · what the gate reads

The skill has pages for Spring Boot, the plain JDK, legacy Java, Node, Python, Go, .NET and .NET Framework, and for browser frontends. A service in any other language (a client's in-house language, a 4GL, a scripting runtime, an appliance) is migrated the same way, through one of two patterns. This page says which, and what each needs.

## Classify each service

At step 2 (discover) give every service in scope a **Stack** and a **Pattern** in `01-inventory.md` ([analyse-and-plan.md](analyse-and-plan.md)):

| Class | How you know | Page |
| --- | --- | --- |
| known | a build file the skill knows (`pom.xml` or Gradle with Spring Boot; `package.json`; `go.mod`; `pyproject.toml`, `requirements.txt`; `.csproj` on .NET 6+) | its stack page (SKILL.md, "Stack") |
| legacy | Java 8 or a standalone Tomcat, WildFly/JBoss or WebLogic; .NET Framework 4.x on IIS (`TargetFrameworkVersion v4.x`, `Web.config` with `system.web`) | [java-legacy.md](java-legacy.md), [dotnet-framework.md](dotnet-framework.md) |
| unknown or in-house | no build file the skill knows, a language no page covers, a runtime whose TLS API nobody has shown you | this page; usually [proxy.md](proxy.md) |
| frontend | Angular, React, Vue or any code that runs in a browser | [frontend.md](frontend.md) |

Write the evidence for the class (the file and line that show it), never a guess from a folder name. A service the inventory cannot classify is `unknown`.

## The decision rule

Per service and per side, record `pattern: in-process` or `pattern: proxy` in the manifest ([proxy.md](proxy.md), "The plan") and the reason in the inventory:

- **proxy** when any of these holds:
  - the stack is unknown or in-house;
  - the runtime has no TLS library that can do everything in the contract below (TLS 1.2, verified client certificates, a private trust store);
  - the runtime is legacy and its TLS settings live outside the repository (IIS bindings, WebLogic's `config.xml`), so the gate cannot read them;
  - the code cannot change (vendor code, a frozen release, no build);
  - the server hides the client certificate from the app (uvicorn, gunicorn, a PaaS front end);
- **in-process** when the stack has a page, or when the owners give you the runtime's TLS API and every item of the contract below is met by it;
- **frontend:** neither; the browser never holds a client certificate ([frontend.md](frontend.md)).

When the user or the owners prefer one, ask them; never pick a pattern that weakens the result to save work. Both sides of a call may differ: an in-house producer behind nginx can serve a Spring consumer that does TLS in-process.

## What a runtime must provide (in-process)

A service does mutual TLS itself only when its runtime can do all of this, in its own code or configuration, and you can show where:

1. **Load the certificate chain and the key from files**: the leaf, then its intermediates, from one file; the key from a separate file under `$TLS_PRIVATE_DIR` or a mounted Secret, never compiled in, never in the repository.
2. **A private trust store holding the root**: the producer's consumer CA (producer) or the kit's `ca-bundle.pem` (consumer), loaded from a file, **every** certificate of it (a CA rotation puts two there), and nothing else: not the system store plus extras.
3. **Client certificates** (producer): request them (`want`) and require them (`need`), and verify them against that trust store, with the chain checked.
4. **Present a client certificate** (consumer): the chain and key above on every call to the producer.
5. **Host-name verification** (consumer): the server certificate's names checked against the host called. A runtime that checks the chain but not the name does not qualify.
6. **TLS 1.2 or later only**, set in code or configuration, not left to the runtime's default.
7. **The stage variables, read from the environment**, with exactly these names and values (the gate's E12 reads them where they are written out, [gate-checks.md](gate-checks.md), E12):
   - `TLS_CLIENT_AUTH`: `want` (stages 2-4), `need` (5-6);
   - `TLS_LEGACY_HTTP_ENABLED`: `true` (2-5), `false` (6), written out at stage 6;
   - `TLS_ALLOWLIST_ENFORCE`: `false` (2-3), `true` from 4;
   - `TLS_ALLOWLIST`: the path of the allowlist file, reloaded when it changes;
   - `TLS_APP_LISTEN`: the listen address, where the service has one (the proxy pattern requires it on loopback).
8. **The CN of the verified client certificate** available to the code, for the allowlist filter (403 for an unlisted CN) and the access-log line ([producer.md](producer.md)).
9. **Refuse redirects** in its HTTP client, or follow one only to `https://` on an in-scope host ([consumer.md](consumer.md), step 7).
10. **Test reports as JUnit-style XML** that the gate can read (E1), or a runner that writes them; else list the report folder under `evidence.tests` from a reporter the project already has. Install nothing.

Any item missing: use the proxy pattern for that side. Write in the plan which item the runtime does not meet.

## Stop and ask

**You never invent TLS code for a language you have no page for.** Not from memory, not by analogy with a language that looks similar, not from a search result. When the stack is unknown or in-house:

1. Say so in the inventory (class `unknown or in-house`, with the evidence).
2. Propose the proxy pattern ([proxy.md](proxy.md)): it needs no code in that language, and the gate reads its config.
3. If the owners want TLS in the service itself, **stop and ask** for the runtime's TLS API: its documentation, or a working example from the owners, showing each item of the contract above. Record who gave it and where it is. Without it, the item stays paused.
4. Until one of them is decided, E12 for that producer is `not run` ("not one the skill has a page for"): it is not a pass, and you do not work around it.

The same holds for a known language on a runtime or library the page does not cover (a TLS library nobody has named, a framework that wraps the server): ask, or use the proxy.

## Tests and evidence

- The gate reads test results only as JUnit-style XML (E1). Most runners write it or have a reporter that does; for an in-house language ask which. With none, the module's tests are `not run`: never write the XML yourself.
- Under the proxy pattern the app's own tests run as before (plain HTTP on loopback). Add a test where the runtime allows it that the app refuses to start on a non-loopback address, and keep the proxy's config under review like code.
- `verify.sh` from the kit checks the endpoint with OpenSSL whatever the language; it is the consumer's evidence that the certificate works, not that the app's client is right.

## What the gate reads

| The producer is | E12 reads |
| --- | --- |
| `pattern: proxy`, any language | the proxy's config ([proxy.md](proxy.md), "What the gate reads") |
| Spring Boot | the Spring configuration ([java-spring.md](java-spring.md)) |
| Node, Python, Go, .NET, plain JDK | the stage variables written out in env files and deploy files, and that the code names them |
| standalone Tomcat (`server.xml` in `config_files`) | its Connectors ([java-legacy.md](java-legacy.md)) |
| IIS / .NET Framework, WebLogic, WildFly | nothing: `not run`, with the proxy pattern recommended |
| unknown or in-house, no proxy | nothing: `not run` (stop and ask) |

A consumer behind a proxy is read the same way; a consumer in another stack that calls an in-scope host over HTTPS itself is `not run: stack not read`, and checked by hand with its page.
