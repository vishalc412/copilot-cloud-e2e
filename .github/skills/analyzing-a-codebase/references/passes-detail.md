## Pass 3: LLD, one page per source file

Read first: "Front matter" in [templates-common.md](templates-common.md); "lld/<component>/<module>.md", "Function card", "Helper table" and "UI screen card" in [templates-component.md](templates-component.md); [mermaid-syntax.md](mermaid-syntax.md), "Every diagram", "Flowcharts" and "Pre-flight check", before the first call graph.

For each file in the plan, packet by packet, write `lld/<component>/<module>.md` from the module-page template. The page opens with front matter and a `Source file: \`<path>\`` line so the scripts can find it.

- Start at the entry points, then follow calls inward to the logic and outward to data access and other systems.
- Each function card says what the code does, step by step, in plain words, with the lines of each step: the branches, the loops, the values compared, the fields read and written, the calls made, the errors raised or swallowed. A card that restates the function name ("`get_user` gets the user") is a defect.
- The pseudo-code is the function's logic in ten to thirty lines of plain structured text, keeping the real names and values; it is not the code copied.
- The Branches and errors table has one row per `if`, `elif`, conditional expression (`a if c else b`, `c ? a : b`), loop, `case`, `except`, `catch` and `raise` or `throw`: the line, the condition in plain words, and what happens on each side.
- The page's call graph is a Mermaid flowchart with one node per function of the file and one edge per call between them; calls to other files' functions are drawn as nodes named `<module>.<function>`.
- Fill the front matter's `reads`, `writes`, `calls`, `uses`, `config`, `exposes`, `publishes` and `consumes` lists as you read: they become the knowledge graph's data and integration edges.
- Write each business rule as you meet it, numbered `R-01`, `R-02` within the component: validations, calculations, limits, state changes, permission checks. Name where it is enforced and what triggers it; a validation, schema constraint or policy file enforces nothing unless the code applies it.
- Where a prompt, tool description, API document, comment or message states a rule, compare it with the code that enforces it. A difference goes under "Surprises" on the page and in `reference/risks-and-surprises.md`.
- For UI files: one card per screen or component, with its route, the state it keeps, the API calls it makes (method, path, which endpoint card), and what the user can do on it.
- For pipeline, container and infrastructure files (Jenkinsfile, Dockerfile, Helm charts, Terraform, Kubernetes manifests): a page per file or chart, with each stage, each value that matters (ports, replicas, mounts, ingress, secrets referenced by name) and its lines.
- For SQL and schema files: a page per file, feeding the data dictionary.
- When a caller lies outside the file, open the calling function and cite it.
- A call into another component's function goes on the calling card like any call: name the called function (`catalog.price_of`) and cite the line of the call, in the Steps or the Branches and errors table. Once `components.json` exists, `coverage.py` checks every such call.
- Update the ledger and `progress.md` after each file: `done`, files opened, symbols covered.

## Pass 4: LLD, endpoint cards

Read first: "lld/api/<group>.md" in [templates-interfaces-data.md](templates-interfaces-data.md); [mermaid-syntax.md](mermaid-syntax.md), "Sequence diagrams".

Every route in the checklist gets a card in `lld/api/<group>.md` (in component mode, or once `components.json` exists: `lld/api/<component>/<group>.md`, so components never share a page), grouped by URL prefix or blueprint, with an index table at the top of each group. Use the method and path from the inventory in the card heading. For a FastAPI router with a literal prefix, the inventory includes that prefix.

Each card holds: the handler and its lines; who may call it and how that is checked; every request input (path, query, header, body field, file upload) with type, whether required and the validation applied; the processing steps (link to the handler's function card rather than repeating it); data read and written; outbound calls; every response, with status code and shape; every error path; and which screen or client calls it, when the repository shows that. At `deep` every card has a sequence diagram, with an `alt` block for each error response; at `standard`, a route with three or more participants.

## Pass 5: LLD, component design

Read first: "lld/<component>/README.md" in [templates-component.md](templates-component.md); [diagrams.md](diagrams.md) before the first component diagram. Consult [component and type examples](diagram-examples-detail.md) when needed.

After a component's files are done, write `lld/<component>/README.md`: its responsibility, its module list with one line each, a structure diagram and, for object-oriented code, a class diagram of its main types, its public interface (routes, functions other components call, events) with the components that call it by name, the business rules table, the data it owns, its outbound calls (to other components by name, with the call lines), its configuration, its error handling and its surprises. In component mode, end it with a `## For the whole-system pages` section: the risks, surprises, open questions and glossary terms that belong in `reference/` and `hld/`, each with its citation; this component may not write there, and the assemble run copies them in. This page is the bridge between HLD and LLD: a reader arriving from the architecture should know which module page to open next.

Then run `next.py` again.

On each calling function's card, name its cross-component calls. Cite each call's line or a range of at most four lines that includes it.

## Pass 6: sweep

Run the searches in [search-sweep.md](search-sweep.md) that fit the languages in the checklist. Read every hit not already on a page and add it there, or dismiss it with the reason. Record each search with its hit count under a `## Sweep` heading in `progress.md` (`next.py` waits for that heading).

## Pass 7: data dictionary

Read first: "lld/data-dictionary.md" in [templates-interfaces-data.md](templates-interfaces-data.md).

Write `lld/data-dictionary.md`: every store (database, schema, SQLite file, cache, bucket, share), every table or collection, every column or field (name, type, null, key, default, meaning, written by, read by), every input or output file the code reads or writes (Excel workbooks with each sheet and the columns the code uses, CSV, JSON, templates), and every status or enum value with the code that sets it. Read the schema files, migrations, `CREATE TABLE` statements and entity classes themselves, and the code that reads each spreadsheet column.

