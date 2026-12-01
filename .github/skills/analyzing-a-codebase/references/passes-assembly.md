## Pass 8: HLD

Read first: "HLD pages" in [templates-overview.md](templates-overview.md) and [diagrams.md](diagrams.md). Consult the examples for [context, containers and deployment](diagram-examples-architecture.md), and [data model and lifecycle](diagram-examples-detail.md), when needed.

Only now, with every component written, write the HLD from the LLD pages. Copy names and citations from the pages; open the code again for anything new.

| File | Holds |
| --- | --- |
| `hld/01-system-context.md` | Context diagram; every person and outside system, with how and why the system talks to each |
| `hld/02-architecture.md` | Container diagram, deployment diagram, module map, technology table with versions, configuration sources per environment |
| `hld/03-integrations.md` | Every inbound interface and every outbound connection, with protocol, scheme, port, address source, authentication, timeout and retry; the dependency matrix |
| `hld/04-data-architecture.md` | Stores and ownership, data model diagrams, lifecycle diagrams, files and caches; shared stores are a finding |
| `hld/05-key-flows.md` | Source-backed end-to-end flows, each with a sequence diagram, step table and relevant failure paths. Cover the flows that exist in small projects. In large projects, prioritize critical flows and link remaining detail from LLD. |
| `hld/06-cross-cutting.md` | Authentication and authorisation, secrets, configuration, error handling, resilience, logging, metrics, tracing, build and deployment, testing, dependencies |

Where a call goes through a logical name (registry, Kubernetes service, gateway route), resolve the port and scheme from the deployment files and cite them; write "not found" only after looking.

Compare each setting that appears in more than one place: ports in Dockerfiles, compose files, charts and code; names in code and in dashboards; versions in build files. Each difference goes to `reference/risks-and-surprises.md`.

## Pass 9: mind map, front page, reference

Read first: "00-mind-map.md" and "README.md" in [templates-overview.md](templates-overview.md); "Reference pages" in [templates-records.md](templates-records.md); [mermaid-syntax.md](mermaid-syntax.md), "Mind maps".

1. `00-mind-map.md`: the whole system as a Mermaid mind map (system, components, modules, main capabilities, outside systems, stores), then one smaller mind map per component, then the same tree as a nested list for renderers without mind-map support. Each leaf names a page of the analysis.
2. `reference/glossary.md`, `reference/configuration.md` (every key, environment variable and setting: name, purpose, default, where read, never a secret value), `reference/risks-and-surprises.md` (what a new engineer must be warned about, with the lines), `reference/open-questions.md` (every `Q-001`, grouped by who could answer it).
Component mode: start from each component README's `## For the whole-system pages` section (or, where a README has none, its Surprises and risks); every item there lands on one of these pages, or in the open questions with the reason. Component sessions cannot edit `ledger/coverage-ledger.md`: bring it up to date here from the component pages (every file read, with its page).

3. `README.md`: status, the two-minute summary, the context diagram, reading paths for each kind of reader, the component table, the file list and the totals.

## Pass 10: knowledge base

Follow [knowledge.md](knowledge.md): write `knowledge/AGENT-CONTEXT.md`, run `knowledge.py`, read its report of unresolved calls and dangling nodes, fix the front matter they point at, and run it again. Copy its node, edge and chunk counts into `README.md`.

## Pass 11: quality gate

Run `coverage.py --depth <depth>` and [quality-gate.md](quality-gate.md). Fix and re-run the failed checks until every item passes. Copy the coverage figures into `README.md` and `progress.md`.

Re-run `knowledge.py` after the last fix, so the graph matches the final pages.
