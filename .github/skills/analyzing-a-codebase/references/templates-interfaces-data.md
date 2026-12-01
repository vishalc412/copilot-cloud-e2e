## lld/api/<group>.md

`lld/api/README.md` is the index of every endpoint: `| Method | Path | Handler | Auth | Card |`, in the order of the inventory. Like every `lld/` page it starts with front matter (`id: lld/api/README`, `kind: endpoint-group`).

```markdown
---
id: lld/api/loans
kind: endpoint-group
component: loans-service
exposes: [route:POST /loans, route:GET /loans/{id}]
---
# Endpoints: /loans

| Method | Path | Handler | Auth | Card |

## POST `/loans`

Handler: [`LoanController.create`](../loans-service/LoanController.md#loancontrollercreate). Source: `loans-service/src/main/java/lend/loans/LoanController.java:28-36` <!-- code: 9b0e4d27c1a5 -->

| | |
| --- | --- |
| Who may call | role `STAFF`, checked by `@PreAuthorize` (`LoanController.java:27`) |
| Called by | `web-ui` `IssueLoanForm` (`web-ui/src/pages/IssueLoan.tsx:61`) |

**Request**

| Part | Name | Type | Required | Validation | Evidence |
| --- | --- | --- | --- | --- | --- |
| body | `memberId` | long | yes | `@NotNull` | `CreateLoanRequest.java:8` |

**Processing**: see [`LoanService.issue`](../loans-service/LoanService.md#loanserviceissue), steps 1 to 6.

**Data**: writes `loan`; reads `member`, `fee`.

**Outbound**: catalogue-service `GET /copies/{id}`.

**Response**

| Status | When | Body | Evidence |
| --- | --- | --- | --- |
| 201 | loan issued | `LoanDto` | `LoanController.java:35` |
| 409 | fees outstanding or copy unavailable | `{error, message}` | `ApiErrors.java:30-36` |

<sequence diagram: required for every card at deep, with an alt block per error response>
```

Use the method and path from the inventory in the heading. Cite the decorator and any literal router prefix that contributes to the path.
Add one cited evidence row per sequence message, including error responses. Cite the source that sets each response status.

## lld/data-dictionary.md

```markdown
---
id: lld/data-dictionary
kind: data-dictionary
---
# Data dictionary

## Stores
| Store | Technology | Location or connection from | Owned by | Evidence |

## <store>: tables
### `loan`
Defined in `db/V1__init.sql:10-24`. Written by `LoanService.issue`, `LoanService.giveBack`. Read by ...

| Column | Type | Null | Key | Default | Meaning | Set by | Evidence |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `status` | varchar(10) | no | | `OPEN` | `OPEN`, `RETURNED`, `LOST` | `LoanService.issue` (`LoanService.java:70`) | `V1__init.sql:18` |

## Files read and written
### `input.xlsx`
Read by `load_input` (`app/loader.py:12-48`). Sheets and the columns the code uses:

| Sheet | Column | Used as | Required | Evidence |

## Status and enum values
| Field | Value | Set by | Meaning |
```

