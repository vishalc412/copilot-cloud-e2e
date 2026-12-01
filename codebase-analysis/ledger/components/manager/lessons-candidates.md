| Date | Skill | Source | Kind of slip | What was wrong | How it was caught | Lesson |
| --- | --- | --- | --- | --- | --- | --- |
| 2026-12-01 | analyzing-a-codebase | component coverage report | call graph labels not recognized | Same-file callee labels in `lld/manager/manager.md` and `lld/manager/supervisor-conf-gen.md` were qualified with module names. | Component check reported three missing edges. | Use the local function names as labels for same-file calls. |
