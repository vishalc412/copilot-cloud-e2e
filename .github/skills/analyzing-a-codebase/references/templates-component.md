## lld/<component>/README.md

```markdown
# <component>

| | |
| --- | --- |
| Kind | service / web app / job / library / tool / area of a larger unit |
| Folders and files | |
| Technology | language, framework and versions |
| Starts by | |
| Size | <files>, <lines>, <functions>, <routes> |
| Depth | |

## Responsibility
Three to six sentences: what it does, what it does not do, who calls it.

## Structure
<component diagram: its modules and how a request moves through them; evidence table>

## Modules
| Module page | Source file | Lines | Role | Main functions |

## Main types
<class diagram for object-oriented code: classes, key fields, key methods, relations; evidence table>

## Public interface
| Interface | Kind (route, function, event, job, command) | Card or page | Evidence |

## Business rules
| # | Rule, in plain words | Enforced in | Triggered by | Evidence |
| R-01 | A loan cannot be issued to a member with fees over 20.00 | `LoanService.issue` | `POST /loans` | `loans-service/src/main/java/lend/loans/LoanService.java:44-51` |

## Data
| Store or file | Reads | Writes | Data dictionary entry |

## Outbound calls
| Target | Purpose | Protocol and scheme | Address from | Timeout, retry, fallback | Evidence |

## Configuration read
| Key | Purpose | Default | Source | Evidence |

## Errors and resilience
## Logging and monitoring
## Tests
What is tested, how, and what is not.
## Surprises
## For the whole-system pages
Component mode only: risks, surprises, open questions and glossary terms for `reference/` and `hld/`,
each with its citation, and any shared file a revision could not fix. The assemble run copies them in.
```

## lld/<component>/<module>.md

```markdown
# <module>

Source file: `<path from the repository root>`

| | |
| --- | --- |
| Component | `<component>` (its design page is `README.md` in this folder) |
| Lines | <n> |
| Role | one sentence |
| Imports that matter | frameworks, clients, other modules of the system |
| Module-level state | globals, singletons, clients built at import time, with lines |

## Summary
What this file is for, how it is organised, and the order to read it in.

## Index
| Symbol | Kind | Lines | Card |
| `issue` | method | 40-88 | [card](#loanserviceissue) |

## Call graph
One node per function of the file, one edge per call between them; calls into other files
as nodes named `<module>.<function>`. Labels follow mermaid-syntax.md.

```mermaid
flowchart LR
  create["LoanController.create"]
  issue["LoanService.issue"]
  outstanding["FeeCalculator.outstanding"]
  create -->|"issue"| issue
  issue -->|"fees check"| outstanding
```

## Classes
### `LoanService`
Source: `<path>:12-210`. Role, fields with types and meaning, how it is built and by whom,
then its method cards below.

## Functions and methods
<one function card per function or method: every one at deep; at or over 40 lines at standard>

## Helpers
<at standard only: helper table for the rest>

## Module-level code
What runs when the file is loaded: app creation, route registration, clients, configuration
reads, with lines.

## Surprises
```

A file with more than one class has one `###` heading per class, each followed by its method cards at `####`.

## Function card

Write one card per declaration, including overloads and repeated definitions. Use its
qualified name or signature in the heading and a separate `Source:` line with the
exact repository-relative file and inclusive start and end lines printed by
`next.py`. For declarations with the same qualified name, that range identifies
the card even when headings or code stamps are identical. Use `line-line` for a
one-line declaration. Put this line before any nested headings.

In a call diagram, qualify names that collide. If qualified names also collide,
label the nodes `Qualified.name:start-line` and use a distinct Mermaid ID for
each. Show unresolved calls as such when the source does not identify a target.

The heading names the function so `coverage.py` can find it. The Steps part is required. The stamp after the Source citation is the fingerprint of the lines the card was written from; `next.py` prints it with each card to write. It does not render, and `coverage.py` fails the card when the code no longer matches it.

```markdown
### `LoanService.issue(member_id, copy_id) -> Loan`

Source: `loans-service/src/main/java/lend/loans/LoanService.java:40-88` <!-- code: 3f9a1c2b7d4e -->

| | |
| --- | --- |
| Kind | public method, transactional |
| Called by | `LoanController.create` (`loans-service/src/main/java/lend/loans/LoanController.java:31`), `ImportJob.run` (`loans-service/src/main/java/lend/loans/ImportJob.java:77`) |
| Calls | `MemberRepository.findById`, `FeeCalculator.outstanding`, `CatalogueClient.copyStatus`, `LoanRepository.save`, `LoanEventPublisher.issued` |
| Purpose | Lends one copy to one member after the fee and availability checks |

**Inputs**

| Name | Type | Meaning | Checked how |
| --- | --- | --- | --- |
| `member_id` | long | Member to lend to | must exist, else `MemberNotFound` (`LoanService.java:42-44`) |
| `copy_id` | long | Copy to lend | must be `AVAILABLE` in catalogue-service (`LoanService.java:55-61`) |

**Steps**

1. Loads the member; throws `MemberNotFound` when absent (`LoanService.java:42-44`).
2. Sums unpaid fees with `FeeCalculator.outstanding`; above `loans.max-fees` (default 20.00) throws `FeesOutstanding` - rule R-01 (`LoanService.java:46-51`).
3. Calls catalogue-service `GET /copies/{id}`; any status other than `AVAILABLE` throws `CopyUnavailable`; a `RestClientException` is caught and re-thrown as `CatalogueDown` (`LoanService.java:55-66`).
4. Builds a `Loan` with `status = OPEN` and `due_on = today + loans.period-days` (default 21) (`LoanService.java:68-74`).
5. Saves it; the unique index on `copy_id` where `status = OPEN` turns a race into `DataIntegrityViolationException`, which is not caught here (`LoanService.java:76`, `db/V3__loan_index.sql:1-3`).
6. Publishes `LoanIssued` after commit (`LoanService.java:78-85`).

**Pseudo-code**

```text
member = members.find(member_id) or raise MemberNotFound          -> 404
if fees.outstanding(member) > config loans.max-fees (20.00):
    raise FeesOutstanding                                           -> 409
status = catalogue GET /copies/{copy_id}
    on RestClientException: raise CatalogueDown                     -> 503
if status != AVAILABLE: raise CopyUnavailable                       -> 409
loan = Loan(member, copy, status OPEN, due today + loans.period-days (21))
save loan            (unique open loan per copy enforced by the database)
after commit: publish LoanIssued
return loan
```

**Branches and errors**

| Line | Branch | When | What happens |
| --- | --- | --- | --- |
| `LoanService.java:43` | if | member not found | throws `MemberNotFound` (404) |
| `LoanService.java:48` | if | fees over limit | throws `FeesOutstanding` (409) |
| `LoanService.java:57` | catch | `RestClientException` from catalogue | re-thrown as `CatalogueDown` (503) |
| `LoanService.java:60` | if | copy status not `AVAILABLE` | throws `CopyUnavailable` (409) |

One row for every line `ledger/symbol-checklist.md` lists as a branch line for this function, each cited to its own line or a range of 3 lines or fewer. `coverage.py` reads only this table for branch coverage.

**Output and side effects**: returns the saved `Loan`; one row in `loan`; one `LoanIssued` event on `loans.events`.

**Errors**: `MemberNotFound` -> 404, `FeesOutstanding` -> 409, `CopyUnavailable` -> 409, `CatalogueDown` -> 503 (mapped in `ApiErrors.java:20-41`). Database errors propagate as 500.

**Notes**: No timeout on the catalogue call (`CatalogueClient.java:14-20`). The fee limit is read once at start-up.
```

A short function gets a short card: Source, one or two steps, one or two lines of pseudo-code, and the branch table only if it branches.

What makes a card good: a reader can predict what the function does for any input without opening it. Name the values compared, the fields read and written, every branch and every error. Cite each step.

## Helper table

```markdown
## Helpers

| Function | Lines | What it does | Called by |
| --- | --- | --- | --- |
| `_to_dto(loan)` | `loans-service/src/main/java/lend/loans/LoanMapper.java:12-20` | Copies id, member, copy, due date and status into `LoanDto`; drops audit fields | `LoanController.get`, `LoanController.list` |
```

## UI screen card

```markdown
### `LoanList` screen, route `/loans`

Source: `web-ui/src/pages/LoanList.tsx:1-140`

| | |
| --- | --- |
| Reached from | side menu "Loans" (`web-ui/src/Menu.tsx:22`) |
| State | `loans`, `filter`, `page` (`LoanList.tsx:14-19`) |
| Calls | `GET /api/loans?status=` on load and on filter change -> [card](../api/loans.md#get-apiloans) |

**What the user can do**, step by step, with lines: filter, open a loan, return a copy (which call, what is shown on success and on each error).
```

