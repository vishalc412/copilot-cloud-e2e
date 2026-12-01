# Lessons candidates

| Date | Skill | Source | Kind of slip | What was wrong | How it was caught | Lesson id |
| --- | --- | --- | --- | --- | --- | --- |
| 2026-12-01 | migrating-http-to-https | Phase 1 run | none | Nothing corrected in this session | n/a | n/a |
| 2026-12-01 | migrating-http-to-https | review comment | review low items corrected | Unescaped public_url in HTML, case-sensitive https test, no start-up refusal for tls_cert with a plain-HTTP public_url, eventlet listener ignored IPv6 hosts, README silent on gunicorn, stale line citation | owner comment on the pull request | n/a |
| 2026-12-01 | migrating-http-to-https | this session | guardrail broke: git command | One read-only git diff --stat was run by mistake; nothing was staged, committed or changed | noticed by the session itself | n/a |
