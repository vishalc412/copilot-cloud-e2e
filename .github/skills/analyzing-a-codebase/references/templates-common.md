## Folder layout

```
<output folder>/
  README.md                    front page: status, summary, context diagram, reading paths, totals
  00-mind-map.md               the system as a mind map, then one per component
  hld/
    01-system-context.md       people and outside systems
    02-architecture.md         containers, deployment, modules, technology, configuration sources
    03-integrations.md         every way in and out, dependency matrix
    04-data-architecture.md    stores, data models, lifecycles, files
    05-key-flows.md            end-to-end flows with sequence diagrams
    06-cross-cutting.md        security, errors, resilience, observability, build, tests
  lld/
    <component>/
      README.md                component design
      <module>.md              one page per source file: every class and function
    api/
      README.md                index of every endpoint
      <group>.md               endpoint cards, grouped by prefix or blueprint
      <component>/<group>.md   the same, once components.json exists (component mode)
    data-dictionary.md         every table, column, file, sheet and status value
  reference/
    glossary.md
    configuration.md           every configuration key and environment variable
    risks-and-surprises.md
    open-questions.md
  ledger/
    inventory.json             from scripts/inventory.py, not edited
    symbol-checklist.md        from scripts/inventory.py, not edited
    coverage-ledger.md         folders and files read
    coverage-report.md         from scripts/coverage.py
    not-documented.md          deliberate exclusions, each with a reason
    include-paths.txt          optional first-party directory overrides from the approved scope
    baseline.json              from scripts/delta.py: fingerprint of the code the bible describes, open delta work
    delta.md                   from scripts/delta.py: the last delta report
    components/<name>/         component mode: next.md, session.json, status.json, coverage-report.md,
                               citations.tsv from the scripts; questions.md (open: "- [ ]", answered: "- [x]")
    issues/                    from scripts/discover.py: plan.md, <component>.md, assemble.md, ready to paste
  knowledge/
    AGENT-CONTEXT.md           the primer an agent loads first (written by you)
    graph.json, nodes.csv, edges.csv, chunks.jsonl, symbol-index.json, README.md
                               from scripts/knowledge.py, not edited
  progress.md                  work plan, packets, searches, reader test; for the next session
  components.json              from scripts/discover.py: the component catalog, not edited
  components.md                from scripts/discover.py: the catalog as a table and a call graph
  run-notes.md                 only when the user was not available
  revision-log.md              only after a verification report has been applied
  delta-log.md                 from scripts/delta.py --apply: one row per code change brought in
  CHANGELOG.md                 from tracking-codebase-changes: commits brought in, functions they changed
  .gitattributes               from scripts/delta.py: how Git merges this folder when several people update it
```

Once the baseline exists (`discover.py` records it with the plan; without components, `next.py` with the first packet), every page ends with one `<!-- cites <path>@<version> -->` line per cited file, written by the scripts (never by hand): the version of that file its line numbers count in. Without a baseline, these records are what an update measures the page against.

Use the filename stem when it is unique in the component (`upload_service.md`). When files in a component share a stem, keep the extension and replace each slash in the repository-relative path with two underscores. For example, `app/a/index.py` becomes `lld/<component>/app__a__index.py.md`.

## Front matter

Every page under `lld/` starts with this block, and HLD and reference pages may. Keys are fixed; values are plain words, lists in square brackets, no nested structure. `knowledge.py` turns each list item into a graph edge from the page's subject (the source file for a module page, the component for a component page).

```markdown
---
id: lld/<component>/<page-name>
kind: <page-kind>
component: <component-name>
source: <repository-relative-source-file>
summary: <one-line purpose discovered from source>
reads: [file:<repository-relative-input-file>, table:<table>, config:<config-key>]
writes: [table:<table>, file:<repository-relative-output-file>]
calls: [external:<system>, route:<method-and-path>]
uses: [symbol:<symbol>]
config: [config:<config-key>]
exposes: [route:<method-and-path>]
---
```

Every angle-bracketed value above is a placeholder, and no repository must
contain every key. Replace applicable values with evidence from the current
repository and remove inapplicable keys. Do not create or assume matching files,
routes, services, tables, APIs or folders merely to satisfy the template.

| Key | Values |
| --- | --- |
| `id` | The page path without `.md` |
| `kind` | `module`, `component`, `endpoint-group`, `data-dictionary`, `hld`, `reference` |
| `component` | The component name, exactly as in `README.md` |
| `source` | The source file (module page), or a list of them |
| `summary` | One line |
| `reads`, `writes` | `table:<name>`, `store:<name>`, `file:<repo path>`, `cache:<name>`, `config:<key>` |
| `calls`, `uses`, `depends_on` | `external:<system name as in hld/01>`, `route:<METHOD> <path>`, `symbol:<Class or Class.method>`, `component:<name>` |
| `config` | Configuration keys and environment variables, names only |
| `exposes`, `publishes`, `consumes` | `route:<METHOD> <path>`, `topic:<name>`, `queue:<name>`, `job:<name>` |

Use one name per thing everywhere: the table name from the schema, the outside system's name from `hld/01-system-context.md`. Two spellings make two nodes.

