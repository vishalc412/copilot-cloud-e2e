# Output templates

Copy the structure. Leave a section out only if it does not apply, and say so in one line ("No scheduled jobs: search `@Scheduled`, `cron`, `celery` found nothing."). Each page opens with a short plain-words summary, then diagrams and tables, then detail. Prefer a table to a list and a list to a paragraph when the content is a set of like things.

Examples use an invented lending system; copy their shape and depth, never their names.

Words in angle brackets (`<module>`, `<component>`) are slots: replace each with the real name. `coverage.py` fails a page that still has one outside backticks.

## Choose a template

Read only the sections needed for the current job. Every example is illustrative,
not a requirement that the analyzed project use its names or architecture.

- **Folder layout and Front matter**: [templates-common.md](templates-common.md).
- **README.md, 00-mind-map.md and HLD pages**: [templates-overview.md](templates-overview.md).
- **lld/<component>/README.md, lld/<component>/<module>.md, Function card, Helper table and UI screen card**: [templates-component.md](templates-component.md).
- **lld/api/<group>.md and lld/data-dictionary.md**: [templates-interfaces-data.md](templates-interfaces-data.md). Add one cited evidence row per sequence message.
- **Reference pages, Ledger pages, knowledge/AGENT-CONTEXT.md, progress.md and revision-log.md**: [templates-records.md](templates-records.md).

## Folder layout

See [templates-common.md](templates-common.md#folder-layout).

## Front matter

See [templates-common.md](templates-common.md#front-matter).

## README.md

See [templates-overview.md](templates-overview.md).

## 00-mind-map.md

See [templates-overview.md](templates-overview.md).

## HLD pages

See [templates-overview.md](templates-overview.md#hld-pages).

## lld/<component>/README.md

See [templates-component.md](templates-component.md).

## lld/<component>/<module>.md

See [templates-component.md](templates-component.md).

## Function card

See [templates-component.md](templates-component.md#function-card).

## Helper table

See [templates-component.md](templates-component.md#helper-table).

## UI screen card

See [templates-component.md](templates-component.md#ui-screen-card).

## lld/api/<group>.md

See [templates-interfaces-data.md](templates-interfaces-data.md).

## lld/data-dictionary.md

See [templates-interfaces-data.md](templates-interfaces-data.md).

## Reference pages

See [templates-records.md](templates-records.md#reference-pages).

## Ledger pages

See [templates-records.md](templates-records.md#ledger-pages).

## knowledge/AGENT-CONTEXT.md

See [templates-records.md](templates-records.md).

## progress.md

See [templates-records.md](templates-records.md#progressmd).

## revision-log.md

See [templates-records.md](templates-records.md#revision-logmd).
