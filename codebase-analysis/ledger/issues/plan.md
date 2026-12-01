Title: Codebase analysis - plan the components

Use the analyzing-a-codebase skill for passes 1 and 2 only.
  python3 -I .github/skills/analyzing-a-codebase/scripts/next.py --repo . --analysis codebase-analysis --depth deep --budget 6 --new-session
Follow what it prints for pass 1 (inventory) and pass 2 (write the `## Components` table in codebase-analysis/progress.md).
Then run:
  python3 -I .github/skills/analyzing-a-codebase/scripts/discover.py --repo . --analysis codebase-analysis --depth deep --budget 6
and fix the plan until it exits 0. It writes components.json, components.md and the issue texts.
Do not start on any component. Show the table from components.md to the person in the pull request description:
Record their choice under '## Scope' in progress.md as 'Components: all' or a comma-separated list of names.
Do not edit anything outside codebase-analysis/.
