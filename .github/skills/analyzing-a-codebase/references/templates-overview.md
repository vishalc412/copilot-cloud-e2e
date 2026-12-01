## README.md

The `Status:` line says complete, done, finished or verified only after `next.py` printed `DONE` (and `verified` only after a verification passed); the gate fails "front page claims completion" otherwise. Until then, copy `next.py`'s `NOT COMPLETE:` line into it.

```markdown
# <System name>: system reference

Status: DRAFT, NOT COMPLETE: <next.py's NOT COMPLETE line, copied>. Not yet verified.

| | |
| --- | --- |
| Depth | deep for all components / deep for X, standard for Y |
| Version given by the user | |
| Snapshot | <files in scope> files, <source lines> source lines, <date> |
| Coverage | <files>% files, <symbols>% functions, <routes>% routes, <citations>% citations resolve (coverage.py, <date>) |
| Produced with | <assistant and model> |
| Diagrams | rendered with <tool> / checked by reading only |

## In two minutes
Eight to twelve sentences a manager can read: what the system does and for whom, the main
capabilities, what it is made of, where it runs, what it depends on, where its data lives,
and the three things that matter most for whoever works on it next. Cited.

## At a glance
<system context diagram, evidence table, key line>

## Components
| Component | Kind | Technology | Responsibility | Pages | Size (files, lines, functions, routes) |

## Reading paths
| You are | Read, in order |
| --- | --- |
| Manager or new joiner | this page, 00-mind-map.md, hld/01, hld/05 |
| Architect | hld/01 to hld/06, then each lld/<component>/README.md |
| Engineer changing component X | lld/X/README.md, its module pages, the endpoint cards it serves, lld/data-dictionary.md |
| Operator | hld/02 (deployment), hld/06, reference/configuration.md |

## Files
One line per file of the analysis, in reading order.

## Totals
| Measure | Count |
| --- | --- |
| Components / source files / source lines | |
| Classes and functions documented / full cards | |
| Routes documented | |
| Outside systems / data stores / tables / input files | |
| Flows traced / diagrams | |
| Business rules | |
| Statements marked inferred / assumed | |
| Risks and surprises / open questions | |
```

## 00-mind-map.md

````markdown
# Mind map

The whole system on one page. Each leaf names the page that documents it.

```mermaid
mindmap
  root((Lending platform))
    Channels
      Branch staff web UI
      Member mobile app
    Components
      loans-service
        LoanController
        LoanService
        FeeCalculator
      catalogue-service
    Data
      loans DB, PostgreSQL
      loans.events topic
    Outside systems
      PayCo payments
      Corporate identity provider
```

## loans-service
<one mind map per component: modules, main functions, endpoints, data, outbound calls>

## As a list
- Lending platform
  - Components
    - loans-service ([lld/loans-service/README.md](lld/loans-service/README.md))
      - LoanController ([lld/loans-service/LoanController.md](lld/loans-service/LoanController.md))
````

## HLD pages

Each HLD page: summary, diagrams with evidence tables, then the tables below, then detail. Every row cites lines, usually copied from the LLD page that first established it.

- `hld/01-system-context.md`: context diagram; `| Person or outside system | What the system uses it for | Protocol, scheme, port | Address from | Authentication | Evidence |`.
- `hld/02-architecture.md`: summary of the style; container diagram; deployment diagram and `| Component | Packaged as | Built by | Started by | Port | Replicas, limits | Mounts and volumes | Evidence |`; module map for any component with more than about ten modules; `| Layer | Technology | Version | Declared in | Evidence |`; `| Component | Configuration source | Environments or profiles | Evidence |`.
- `hld/03-integrations.md`: `| Component | Interface | Kind | Exposed to | Authentication | Card |` for every inbound interface (link the endpoint card), `| From | To | Purpose | Protocol | Scheme | Port | Address from | Authentication | Timeout, retry | Evidence |` for every outbound connection, and the dependency matrix.
- `hld/04-data-architecture.md`: `| Store | Technology | Owned by | Read by | Schema in | Evidence |`; a data model diagram per store; a lifecycle diagram per record whose status the code changes; files, caches and other state. Detail lives in the data dictionary; link to it.
- `hld/05-key-flows.md`: index `| # | Flow | Trigger | Components | Endpoint cards |`, then per flow: trigger, outcome, sequence diagram, `| Step | What happens | Evidence |` (step numbers match `autonumber`, including inside `alt`), failure paths.
- `hld/06-cross-cutting.md`: one section per concern, each opening with what the system does in plain words and ending `Consistency: same everywhere | varies (n variants) | absent`, with `| Component | How | Evidence |` when components differ.

