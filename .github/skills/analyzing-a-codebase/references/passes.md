# Passes

## Contents

- Depth
- Packets
- [Passes 1-2: inventory and planning](passes-planning.md)
- [Passes 3-7: detailed analysis and sweep](passes-detail.md)
- [Passes 8-11: assembly and validation](passes-assembly.md)

## Depth

| Depth | Every source file | Full card for | Each card also has | Each module page has | Each endpoint card has | Use when |
| --- | --- | --- | --- | --- | --- | --- |
| `deep` (default) | Read in full, own page | Every function and method, however short | Pseudo-code; every branch, loop, `except` and `raise` cited on its own line | A call graph | A sequence diagram | The normal case: the bible |
| `standard` | Read in full, own page | Every function of 40 lines or more; a helper row for the rest | - | - | - | A very large repository, or the rest after `deep` areas |
| `survey` | Own page or a row | Nothing | - | - | - | A first look only. Never call a survey the bible |

Every LLD page at `deep` and `standard` starts with front matter ([output-templates.md](output-templates.md), "Front matter"): it is what turns the pages into a knowledge graph.

- State the depth at the top of `README.md`. Mixed depth is normal: say which components got which, and run `coverage.py` per depth with `--exclude` for the others.
- Test files get a page listing every test (name, what it checks, lines), not cards; HTML templates and stylesheets are covered on the pages of the code that uses them. `coverage.py` applies these rules.
- At `standard`, a function under the card threshold still gets a row in its page's helper table. At `deep` there is no threshold: a three-line helper gets a short card (Source, one step, one line of pseudo-code).
- `ledger/symbol-checklist.md` lists, for each function, the branch lines to cite and the calls it makes. Use them: the Branches and errors table needs one row per listed line, and the call graph one edge per call to a function of the same file.
- A file that is an exact copy of one already documented gets a page with one line: `Identical to <path>` and the evidence (both line counts and a compared listing).
- Generated code inside the source tree (protobuf stubs, ORM migrations written by a tool) gets one page per folder saying what generates it, and is listed in `ledger/not-documented.md` with that reason.

## Packets

A packet covers a source file or a slice of it. The runner targets about 400 lines or 25 declarations and tries to keep declaration boundaries intact. The script reports the actual count. A large repository at `deep` can take many chats. Show the user the planned count and offer `standard` for low-priority components.

For an oversized packet, read consecutive slices of roughly 400 lines. Keep cited steps, branch evidence and outbound effects together as you read. Combine the slices into one complete card per declaration, using its full source range and printed stamp. Advance the packet only after the whole range is covered. A route registered dynamically or inside an enclosing function may be missing from the inventory. Trace such registrations from source during the sweep and document any resolved routes and unresolved cases.

For each packet:

1. Open the lines. Read them in full.
2. Write or extend the module page: one function card per function (with steps, pseudo-code and a branch table at `deep`), every route the slice declares linked to its endpoint card, and the edges for the slice's calls in the page's call graph.
3. Write the endpoint cards for routes declared in the slice.
4. Add every business rule, outbound call, data access, configuration key and error path you met to the page, with its lines.
5. Save, tick the slice in `progress.md`, write one line to the user, and run `next.py` again.

Never write a card for a function you have not opened. Never compress a slice into one paragraph to save time; start a new chat instead.

## Pass 1: inventory

Read [Pass 1](passes-planning.md#pass-1-inventory).

## Pass 2: components and the work plan

Read [Pass 2](passes-planning.md#pass-2-components-and-the-work-plan).

## Pass 3: LLD, one page per source file

Read [Pass 3](passes-detail.md#pass-3-lld-one-page-per-source-file).

## Pass 4: LLD, endpoint cards

Read [Pass 4](passes-detail.md#pass-4-lld-endpoint-cards).

## Pass 5: LLD, component design

Read [Pass 5](passes-detail.md#pass-5-lld-component-design).

## Pass 6: sweep

Read [Pass 6](passes-detail.md#pass-6-sweep).

## Pass 7: data dictionary

Read [Pass 7](passes-detail.md#pass-7-data-dictionary).

## Pass 8: HLD

Read [Pass 8](passes-assembly.md#pass-8-hld).

## Pass 9: mind map, front page, reference

Read [Pass 9](passes-assembly.md#pass-9-mind-map-front-page-reference).

## Pass 10: knowledge base

Read [Pass 10](passes-assembly.md#pass-10-knowledge-base).

## Pass 11: quality gate

Read [Pass 11](passes-assembly.md#pass-11-quality-gate).

