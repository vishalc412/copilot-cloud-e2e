## Pass 1: inventory

Read first: "Folder layout" in [templates-common.md](templates-common.md) and "Ledger pages" in [templates-records.md](templates-records.md).

1. Run `python3 -I <skill folder>/scripts/inventory.py --repo . --analysis <output folder>`. It writes `ledger/inventory.json` and `ledger/symbol-checklist.md`. Add `--exclude <folder>` for anything the user rules out.
2. Check totals and exclusions. If first-party source lives in a folder auto-excluded by name (`bin`, `build`, `dist`, `target`, `out`, `obj`, `vendor` or `third_party`), list the exact first-party directories in `ledger/include-paths.txt`, one repository-relative path per line, then rerun inventory. Explicit exclusions, sensitive paths and symlinks still take precedence. Keep the include file with the analysis so verifier and delta use the same scope.
3. Write `ledger/coverage-ledger.md` from the template: every top-level folder and its sub-folders that hold distinct things, files by kind, and status `not read`.
4. Record in `progress.md`: the date, file count, source lines, symbol and route totals, and any version the user gave. Never run a command to find a version.

For a local run, keep the draft in the output folder. For a GitHub handoff, the operator reviews and commits the plan and approved analysis artifacts on the relevant branches. Do not edit ignore files.

Inventory leaves recognized credential files unopened, including dotenv files and private-key containers. Record the exclusion by path and reason.

## Pass 2: components and the work plan

Read first: "Depth" and "Packets" in [passes.md](passes.md), and "progress.md" in [templates-records.md](templates-records.md).

A component is a cohesive responsibility evidenced by entrypoints, calls, data ownership or deployment. A small cohesive library, CLI or script can be one component. Split a larger unit when the code reveals distinct responsibilities. Use source paths as they exist, including root-level files and responsibilities spanning several directories.

For each component, note in `progress.md`: its name in the code, its files and folders, language and framework, how it starts, its entry points, and its packets.

Write the plan in `progress.md` under a `## Components` heading (`next.py` waits for that heading) as a table the scripts can read: a column headed `Component` with the name in backticks, and a column headed `Folders and files` with every folder or file in backticks. Further columns (language, how it starts, entry points, packets) are for people.

```text
| Component | Folders and files | Language | Starts by | Entry points | Packets |
| --- | --- | --- | --- | --- | --- |
| `orders` | `services/orders/`, `shared/pricing.py` | Python 3 | imported as a library | `order_total`, `settle` | 12 |
```

Every source file with content must belong to exactly one component (empty files, such as an empty `__init__.py`, need none); the longest matching path wins, so `services/` and `services/orders/` can both be components. A name becomes a folder name: letters, digits, dot, dash or underscore. Then run `discover.py`: it refuses a file claimed twice or not placed (fix the table, or list the file in `ledger/not-documented.md` with a reason), and writes `components.json`, `components.md` (packets, sessions, calls between components, as a table and a graph) and the issue texts in `ledger/issues/`.

Show the component table to the user and record their choice in progress.md.

```markdown
## Scope

Components: orders, catalog
```

Use `Components: all` for the whole repository and continue with `next.py` without `--component`. For selected names, the whole-repository loop prints the commands for the new chats. Start each component in a new chat with `next.py --component <name> --new-session`.

Place files classified as `other` before final discovery. Describe each on a page with a `Source file:` declaration or add a whole-file row with a reason to `ledger/not-documented.md`. For an editor backup, name its active source file in that reason. For unsupported syntax, identify declarations and behavior manually and record what the scanner could not count.

