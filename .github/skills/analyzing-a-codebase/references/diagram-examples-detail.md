## Example: components inside one unit

```mermaid
flowchart TB
  gw["edge-gateway"]
  subgraph loans["loans-service"]
    ctl["LoanController<br/>REST endpoints"]
    svc["LoanService<br/>issue and return rules"]
    repo["LoanRepository<br/>Spring Data JPA"]
    cat["CatalogueClient<br/>RestClient wrapper"]
    pub["LoanEventPublisher<br/>KafkaTemplate"]
  end
  db[("loans DB")]
  catsvc["catalogue-service"]
  topic[["loans.events"]]
  gw -->|"HTTP /loans/**"| ctl
  ctl -->|"issue, giveBack"| svc
  svc -->|"save, findOpenByMember"| repo
  svc -->|"copyStatus"| cat
  svc -->|"LoanReturned"| pub
  repo -->|"SQL"| db
  cat -->|"GET /copies/{id}, HTTP"| catsvc
  pub -->|"publishes"| topic
```

## Example: main types

```mermaid
classDiagram
  class LoanService {
    +issue(memberId, copyId) Loan
    +giveBack(loanId) Loan
  }
  class Loan {
    +Long id
    +Long memberId
    +Long copyId
    +LocalDate dueOn
    +LoanStatus status
  }
  class FeeCalculator {
    +outstanding(memberId) BigDecimal
  }
  class LoanRepository {
    +findOpenByMember(memberId) List~Loan~
  }
  LoanService --> LoanRepository : saves and reads
  LoanService --> FeeCalculator : checks fees
  LoanRepository "1" --> "*" Loan : stores
```

## Example: sequence

```mermaid
sequenceDiagram
  autonumber
  actor Staff as Branch staff
  participant GW as edge-gateway
  participant LS as loans-service
  participant CS as catalogue-service
  participant DB as loans DB
  Staff->>GW: POST /api/loans with memberId and copyId
  GW->>LS: POST /loans
  LS->>CS: GET /copies/{copyId}
  alt copy is on loan
    CS-->>LS: 200 with status ON_LOAN
    LS-->>GW: 409 Conflict
    GW-->>Staff: 409 Copy already on loan
  else copy available
    CS-->>LS: 200 with status AVAILABLE
    LS->>DB: INSERT into loan
    LS-->>GW: 201 Created with loan id
    GW-->>Staff: 201 Created
  end
```

Use `autonumber`, real participant names, the real operation on each message, and an `alt` block for each failure path the code handles. Name people by their role in this system (`Clinic staff`, `Operator`), never only `User` or `Browser`. Replies are dashed (`-->>`); calls are solid.

## Example: data model

```mermaid
erDiagram
  MEMBER ||--o{ LOAN : "borrows"
  COPY ||--o{ LOAN : "is lent in"
  LOAN ||--o| FEE : "may incur"
  MEMBER {
    bigint id PK
    string card_number "unique"
    string email
  }
  LOAN {
    bigint id PK
    bigint member_id FK
    bigint copy_id FK
    date due_on
    string status "OPEN, RETURNED, LOST"
  }
  COPY {
    bigint id PK
    string isbn
  }
  FEE {
    bigint id PK
    bigint loan_id FK
    decimal amount
  }
```

Entity names are the table or collection names. Attribute types are one word; put lengths, constraints and allowed values in the quoted comment.

## Example: lifecycle

```mermaid
stateDiagram-v2
  [*] --> OPEN : LoanService.issue
  OPEN --> RETURNED : LoanService.giveBack
  OPEN --> OVERDUE : fees-job, due_on passed
  OVERDUE --> RETURNED : LoanService.giveBack
  OVERDUE --> LOST : 60 days overdue
  RETURNED --> [*]
  LOST --> [*]
```

States are the values the code uses; each transition names the method, job or rule that makes it.
