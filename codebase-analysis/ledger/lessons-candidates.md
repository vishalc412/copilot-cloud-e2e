# Lessons candidates

| Date | Skill | Source | Kind of slip | What was wrong | How it was caught | Lesson |
| --- | --- | --- | --- | --- | --- | --- |
| 2026-12-01 | analyzing-a-codebase | HLD evidence review | remote authentication boundary was overstated | The integration summary treated route decorators as proof that remote poll requests authenticate; the caller sends no explicit OAuth cookie or token. | Compared remote request construction and endpoint decorators with the external-package boundary. | AC-L01 |
| 2026-12-01 | analyzing-a-codebase | HLD integration review | remote timeout paths retry omitted | The HLD omitted exact remote paths, encrypted-query behavior and the distinction between request timeouts and worker-level backoff. | Read the remote helper, polling loop and update call sites beside the outbound table. | rule |
| 2026-12-01 | analyzing-a-codebase | manager integration review | manager binding error behavior underspecified | The HLD omitted listener host/port binding and left the handler's `(500, jsonify(...))` framework interpretation unclear. | Compared manager route and application startup lines with the integration table. | rule |
| 2026-12-01 | analyzing-a-codebase | quality gate diagram audit | large module graph exceeded limit | The monitor-app call graph exceeded the 20-node guidance and several context/container edges omitted configured listener details and dependencies. | Static diagram size and evidence audit. | rule |
