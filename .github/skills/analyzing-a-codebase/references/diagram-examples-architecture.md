## Example: mind map

```mermaid
mindmap
  root((Lending platform))
    Channels
      Branch staff web UI
      Member mobile app
    loans-service
      LoanController, 9 routes
      LoanService, issue and return rules
      FeeCalculator
      CatalogueClient
    catalogue-service
      BookRouter, 6 routes
      CopyStore
    Data
      loans DB, PostgreSQL 15
      catalogue DB, MongoDB 6
      loans.events, Kafka
    Outside systems
      PayCo payments
      Corporate identity provider
      Mail relay
```

Branch by what a reader looks for: channels, components, data, outside systems; under each component, its modules with a few words each. Keep to about 60 leaves; the per-component mind maps carry the rest.

## Example: system context

```mermaid
flowchart LR
  staff(["Branch staff<br/>web browser"])
  member(["Library member<br/>mobile app"])
  subgraph lending["Lending platform"]
    platform["Lending platform<br/>5 services<br/>Lends books and collects fees"]
  end
  idp{{"Corporate identity provider<br/>OpenID Connect"}}
  pay{{"PayCo payments API<br/>external"}}
  smtp{{"Mail relay<br/>SMTP"}}
  staff -->|"HTTPS :443"| platform
  member -->|"HTTPS :443"| platform
  platform -->|"verifies tokens, HTTPS"| idp
  platform -->|"charges late fees, REST over HTTPS"| pay
  platform -.->|"sends reminders, SMTP :25"| smtp
```

## Example: containers

```mermaid
flowchart LR
  staff(["Branch staff<br/>web browser"])
  subgraph lending["Lending platform"]
    gw["edge-gateway<br/>Spring Cloud Gateway 4<br/>Routes and authenticates requests"]
    ui["web-ui<br/>React 18, served by gateway<br/>Staff screens"]
    loans["loans-service<br/>Spring Boot 3.2, Java 17<br/>Issues and returns loans"]
    cat["catalogue-service<br/>Node 20, Express<br/>Books and copies"]
    fees["fees-job<br/>Spring Batch, nightly<br/>Charges late fees"]
    loansdb[("loans DB<br/>PostgreSQL 15")]
    catdb[("catalogue DB<br/>MongoDB 6")]
    events[["loans.events<br/>Kafka topic"]]
  end
  pay{{"PayCo payments API<br/>external"}}
  staff -->|"HTTPS :443"| gw
  gw -->|"serves static files"| ui
  gw -->|"/api/loans/**, HTTP :8081"| loans
  gw -->|"/api/books/**, HTTP :8082"| cat
  loans -->|"GET /copies/{id}, REST, HTTP :8082"| cat
  loans -->|"SQL over JDBC"| loansdb
  cat -->|"MongoDB driver"| catdb
  loans -->|"publishes LoanReturned"| events
  fees -->|"consumes LoanReturned"| events
  fees -->|"POST /charges, REST over HTTPS"| pay
```

Shapes: rounded = people, rectangle = this system's units, cylinder = data store, double-sided = queue or topic, hexagon = outside system. Dashed line = inferred.

## Example: deployment

```mermaid
flowchart TB
  subgraph cluster["Kubernetes cluster, namespace lending"]
    subgraph gwpod["Deployment edge-gateway, 2 replicas"]
      gw["edge-gateway :8080"]
    end
    subgraph loanspod["Deployment loans-service, 3 replicas"]
      loans["loans-service :8081"]
    end
    cron["CronJob fees-job<br/>schedule 0 2 * * *"]
    cfg[("ConfigMap loans-config")]
  end
  ing["Ingress lending.example<br/>TLS terminated here"]
  pg[("PostgreSQL 15<br/>managed, outside the cluster")]
  ing -->|"HTTP :8080"| gw
  gw -->|"HTTP :8081"| loans
  cfg -->|"environment variables"| loans
  loans -->|"JDBC :5432"| pg
  cron -->|"JDBC :5432"| pg
```

