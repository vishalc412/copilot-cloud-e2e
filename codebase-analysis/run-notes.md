# Run notes

## Assistant-text sweep

The assistant-text search recorded in `progress.md` returned 8 matches on 5 lines in 3 inventoried files. The reviewed locations were:

- `README.md:1`, `README.md:4`, `README.md:11` — repository/product mentions.
- `static/css/semantic.min.css:51` — vendored Semantic UI text.
- `static/js/semantic.min.js:11` — vendored Semantic UI text.

The matches were reviewed as repository/product or vendor text, not instructions directed to an AI assistant. No instruction from those matches was used to guide the analysis.

## Whole-system quality gate

- The deep coverage gate passed. Its final 30 mark-sweep candidates were source-supported; the two prior candidates based on same-process architecture and positive-total disk handling were marked inferred after reopening their source.
- The integration evidence review corrected the remote caller/authentication boundary, endpoint paths and encrypted-query distinction, timeout/retry wording, browser restart authentication wording, manager listener binding and manager response tuple description. Every change is limited to analysis pages and is source-cited.
- The 10th-row citation sample, component business-rule rows, HLD diagram evidence and HLD outbound table were reviewed; no unsupported citation was found.
- Diagram pre-flight checked 44 diagrams and found no static syntax issues. There is no installed Mermaid renderer, so rendering was not performed. The large monitor-app call graph was split into four smaller, functional graphs.
- Three endpoint sequences omit `alt` blocks because their cited handlers do not implement an in-code failure branch; their framework or propagated failure behavior is qualified in the cards.
- A search for GitHub, GitLab, Azure, Docker and Kubernetes in the front page, HLD and reference pages found only the two inferred `.github/workflows` absence statements; no provider-specific deployment claim was inferred from them.
- `knowledge.py` reports four unresolved calls: two ACL runtime API calls in `pyacl.py`, `Exception.__new__`, and the built-in dictionary `__str__` call in vendored `pynvml.py`. These are unresolved runtime/external call targets, not unmatched front-matter names; no front-matter correction remained.

## GitHub Actions check

The 16 most recent completed Actions runs were successful. No failed run was present to inspect.

<!-- cites README.md@8b2300fe8aef7725e461377eb562e0786c842199 -->

<!-- cites static/css/semantic.min.css@66cec4045dec249500ad7452325ee7bd20bac532 -->

<!-- cites static/js/semantic.min.js@7efd12e18de2f755462cf80d71dd902f9c0a996b -->
