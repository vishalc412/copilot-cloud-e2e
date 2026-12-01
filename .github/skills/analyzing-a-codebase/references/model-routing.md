# Model routing

Choose by the work in the current packet. A deep run uses the same source, cards, citations and gates at every tier.

| Tier | Work |
| --- | --- |
| Low | Bounded local packets with few branches or calls, no endpoint, and recognized declarations. Also use scripts directly for inventory, fingerprints, coverage and graph generation. |
| Mid | Default for new projects, ordinary deep cards, endpoints and delta rechecks. Trace paths across files and consult the exact template. |
| High | Large declarations, dense branching, unresolved behavior spanning components or languages, and disputed high-impact findings. Use for the affected work only. |

The scheduler prints a recommendation for packet work and delta card work. Raise it when source reveals reflection, generated bindings, concurrency, unclear runtime wiring, or conflicting evidence. Read large declarations in slices and preserve one complete card and stamp. If a lower-tier draft misses evidence, reopen the cited source and use the next tier for that packet if needed.

In hosts that expose per-worker model selection, assign the available model for that tier to the scoped worker. Otherwise use the host's model picker for the current or next chat. Preserve component, exclusions, depth and budgets. If the model cannot be changed, use smaller source slices and leave unresolved points open for verification. Record the actual model if known, along with any escalation reason, in the current scope's run notes or verification report. Never infer which model ran.

- [VS Code](https://code.visualstudio.com/docs/agents/reference/custom-agent-file-reference) supports model preferences on custom agent profiles. Map tiers to models available to your team if you use custom workers.
- [Copilot Cloud](https://docs.github.com/en/copilot/how-tos/use-copilot-agents/cloud-agent/changing-the-ai-model) exposes model selection on supported task entry points. Use the recommendation to select the next task's model when available.

Verify in a fresh session. Use a stronger or different model for uncertain semantics, contested findings and changed critical behavior when available. A passing coverage gate checks measurable requirements. The verifier still determines whether each sampled claim matches the source.
