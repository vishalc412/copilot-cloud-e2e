# Lessons from earlier runs

Read once at the start of a run: the slips this skill's earlier runs made, and what now stops each one. Ids are never reused. `Enforced by` names the check and the test in `tests/` that fails without it, or `rule` when only this text stands between you and the slip.

| Id | Seen | The slip | Do this instead | Enforced by |
| --- | --- | --- | --- | --- |
| VT-L01 | live TLS run, both judge rounds | The judge's script wrote absolute machine paths (the findings file, the toolkit's gate) into the committed result | Nothing to do by hand: the script writes paths relative to the repository and toolkit files as skill and script name; report any absolute path you still see | check: finalize_verdict.py result paths; test: test_tls_judge_paths.py "the gate script is named <skill>/scripts/<name>" |
| VT-L02 | live TLS run, judge round 1 | The live access log inside the evidence changed while the judge ran | Judge a snapshot the migrator took before the judge started, never a log that is still being written; say so if there is none | rule |
| VT-L03 | live TLS run, judge round 2 (review R16) | A second judge round stopped at the start because the first round's folder existed; the operator renamed it by hand | Stop and ask: only the user moves an earlier round's folder away, and that folder is never your evidence | rule |
| VT-L04 | live run, transcript (8 times across skills) | Agents ran git although the guardrails forbid it, mostly as a reflex | No git and no gh, not even to look; ask the person | rule |
| VT-L05 | language independence, gate 2.8.0 | A proxy-fronted service had no trust line the script could resolve: an nginx directive and a proxy config outside the deploy folders were not read | Cite the proxy's trust directive in the config the plan names under pattern proxy; the script reads it as config | check: finalize_verdict.py proxy config kind and nginx directive; test: test_tls_legacy_stacks.py "the judge reads the trust store an nginx directive names" |
