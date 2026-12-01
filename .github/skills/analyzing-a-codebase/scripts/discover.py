#!/usr/bin/env python3
"""Discovery: the component catalog a person picks from, before any component is analysed.

Reads the code (a fresh scan) and the plan under `## Components` in `<analysis>/progress.md`,
checks the plan, and writes:

  <analysis>/components.json         the catalog next.py --component and coverage.py --component read
  <analysis>/components.md           the same as a table, plus a Mermaid graph of calls between components
  <analysis>/ledger/issues/*.md      ready-to-paste issue texts: plan.md, one per component, assemble.md
  <analysis>/ledger/baseline.json    the code the plan was made from (label `start`), with <analysis>/.gitattributes,
                                     when there is none yet and no page cites changed code (re-check QREG-1: the plan
                                     records it, never a component session, so every component branch starts with the
                                     same file and no component pull request writes it)

With no `## Components` section yet, it proposes one component per top folder and marks the
catalog `proposed`; write the plan in progress.md (references/passes.md, Pass 2) and run it again.

  python3 -I <skill>/scripts/discover.py --repo . --analysis codebase-analysis [--budget 6] [--depth deep]
  python3 -I <skill>/scripts/discover.py --repo . --analysis codebase-analysis --migrate-layout [--undo]

`--migrate-layout` moves endpoint-card pages from lld/api/<group>.md to lld/api/<component>/<group>.md
(the layout component mode needs) and rewrites the links to them; `--undo` moves them back.

Exit 0 when the catalog is written, 1 when the plan has problems (listed), 2 on a usage error.
Read-only on the repository; writes only inside the analysis folder. Standard library only.
"""

from __future__ import annotations

import argparse
import datetime
import json
import math
import os
import re
import shlex
import shutil
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import inventory  # noqa: E402
import coverage  # noqa: E402
import components  # noqa: E402
import delta  # noqa: E402
import next as work_loop  # noqa: E402  (next.py: packets_for, component_of)

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = "analyzing-a-codebase/scripts/discover.py 1.12.3"


def run_line(repo: str, name: str, args: str) -> str:
    """Print a runnable relative command, or direct the reader to their external installation."""
    full = os.path.realpath(os.path.join(HERE, name))
    base = os.path.realpath(repo)
    try:
        relative = os.path.relpath(full, base) if os.path.commonpath((base, full)) == base else None
    except ValueError:  # Windows: the repository and the skill can be on different drives.
        relative = None
    if relative is None:
        return "Run scripts/%s from the installed analyzing-a-codebase skill with %s" % (name, args)
    return "python3 -I %s %s" % (shlex.quote(relative.replace(os.sep, "/")), args)


def node_id(name: str) -> str:
    return re.sub(r"\W", "_", name) if re.match(r"^[A-Za-z]", name) else "c_" + re.sub(r"\W", "_", name)


def write(repo: str, path: str, text: str) -> None:
    target = inventory.safe_target(repo, path)
    os.makedirs(os.path.dirname(target), exist_ok=True)
    with open(target, "w", encoding="utf-8") as handle:
        handle.write(text)


def build(repo, analysis, files, rows, budget, depth, proposed, excludes=()):
    comp_of = components.component_map(files, rows)
    edges = [] if proposed else components.cross_calls(repo, files, comp_of, coverage.is_test_file)
    out = []
    for name, paths in rows:
        mine = [f for f in components.planned_files(files) if comp_of.get(f["path"]) == name]
        packets = sum(len(work_loop.packets_for(f)) for f in mine)
        out.append({
            "name": name,
            "paths": paths,
            "files": len(mine),
            "lines": sum(f["lines"] for f in mine),
            "packets": packets,
            "est_sessions": math.ceil(packets / max(budget, 1)) + 1,
            "routes": sum(len([r for r in f["routes"] if r["methods"] != ["UI"]]) for f in mine),
            "calls_into": sorted({e["target_component"] for e in edges if e["component"] == name}),
            "calls_detail": {t: sorted({e["name"] for e in edges if e["component"] == name and e["target_component"] == t})
                             for t in sorted({e["target_component"] for e in edges if e["component"] == name})},
            "called_by": sorted({e["component"] for e in edges if e["target_component"] == name}),
        })
    return {"schema": 1, "tool": TOOL, "generated": datetime.datetime.now().isoformat(timespec="seconds"),
            "proposed": proposed, "analysis": analysis, "budget": budget, "depth": depth, "excludes": list(excludes),
            "components": out, "cross_calls": len(edges)}


def catalog_scope_args(catalog):
    return "--repo . --analysis %s --depth %s --budget %d%s" % (
        work_loop.analysis_arg(catalog["analysis"]), catalog["depth"], catalog["budget"],
        work_loop.path_flags("exclude", catalog.get("excludes", [])))


def catalog_markdown(repo, catalog):
    comps = catalog["components"]
    args = catalog_scope_args(catalog)
    lines = ["# Components", "",
             "Written by `discover.py` on %s from the plan under `## Components` in `progress.md`%s. "
             "%d components, %d packets; about %d sessions in all at %d packets per session (each component's packets in sessions, plus one for its page and check; depth `%s`)." % (
                 catalog["generated"][:10], " (proposed: no plan written yet)" if catalog["proposed"] else "",
                 len(comps), sum(c["packets"] for c in comps), sum(c["est_sessions"] for c in comps),
                 catalog["budget"], catalog["depth"]), "",
             "| Component | Paths | Source files | Lines | Packets | Sessions (est.) | Routes | Calls into | Called by |",
             "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for c in comps:
        lines.append("| `%s` | %s | %d | %d | %d | %d | %d | %s | %s |" % (
            c["name"], ", ".join("`%s`" % p for p in c["paths"]), c["files"], c["lines"], c["packets"], c["est_sessions"],
            c["routes"], ", ".join("`%s`" % x for x in c["calls_into"]) or "none",
            ", ".join("`%s`" % x for x in c["called_by"]) or "none"))
    lines += ["", "Sessions (est.) is the packets divided by the packets per session, rounded up, plus one for the component page "
              "and its check. Verification is one more session per component.", "", "## Calls between components", "",
              "```mermaid", "flowchart LR"]
    for c in comps:
        lines.append('  %s["%s"]' % (node_id(c["name"]), c["name"]))
    for c in comps:
        for target in c["calls_into"]:
            names = c.get("calls_detail", {}).get(target, [])
            label = ", ".join(names[:3]) + (" +%d more" % (len(names) - 3) if len(names) > 3 else "") or "calls"
            lines.append('  %s -->|"%s"| %s' % (node_id(c["name"]), label.replace('"', "'"), node_id(target)))
    lines += ["```", "", "## How to run", "",
              "Start each scoped component in a new chat. Replace NAME with its component name.", "",
              "    " + run_line(repo, "next.py", args + " --component NAME --new-session"), "",
              "Show component status.", "",
              "    " + run_line(repo, "next.py", args + " --board"), "",
              "- On GitHub, merge the approved plan and project skills into the starting branch, then use one draft "
              "from `ledger/issues/` per selected component as a separate Copilot task. Review its pull request.",
              "- When every component is done: the assemble step (`ledger/issues/assemble.md`).", ""]
    return "\n".join(lines)


STOP_RULES = """Stop and end the session when next.py prints NEW CHAT, COMPONENT DONE, WAITING FOR ANSWERS,
STOP or DONE. Before you stop, write in the pull request description (in a later session on the same pull
request, where the description cannot be edited, write it as a new pull request comment instead):
  - what you finished in this session,
  - the first line next.py printed last (for example "NEW CHAT" or "COMPONENT DONE {name}") and its last line verbatim,
  - any questions for the person, numbered.
If you hit a question only a person can answer, add it to {questions} as a line "- [ ] Q1. ...",
then run next.py: it prints WAITING FOR ANSWERS and you stop.
When this pull request already has answers from the person, write each under its question,
change "- [ ]" to "- [x]", then run next.py again.
A failed call is a stop, not a restart: if a command or model request fails twice, stop and say what failed."""


def issue_texts(repo, catalog):
    analysis = catalog["analysis"]
    args = catalog_scope_args(catalog)
    texts = {"plan.md": "\n".join([
        "Title: Codebase analysis - plan the components", "",
        "Use the analyzing-a-codebase skill for passes 1 and 2 only.",
        "  " + run_line(repo, "next.py", args + " --new-session"),
        "Follow what it prints for pass 1 (inventory) and pass 2 (write the `## Components` table in %s/progress.md)." % analysis,
        "Then run:",
        "  " + run_line(repo, "discover.py", args),
        "and fix the plan until it exits 0. It writes components.json, components.md and the issue texts.",
        "Do not start on any component. Show the table from components.md to the person in the pull request description:",
        "Record their choice under '## Scope' in progress.md as 'Components: all' or a comma-separated list of names.",
        "Do not edit anything outside %s/." % analysis, ""])}
    for c in catalog["components"]:
        name = c["name"]
        questions = "%s/ledger/components/%s/questions.md" % (analysis, name)
        texts["%s.md" % name] = "\n".join([
            "Title: Codebase analysis - component %s" % name, "",
            "Use the analyzing-a-codebase skill in component mode for `%s` only." % name,
            "Size: %d source files, %d packets, about %d sessions. Calls into: %s. Called by: %s." % (
                c["files"], c["packets"], c["est_sessions"], ", ".join(c["calls_into"]) or "none", ", ".join(c["called_by"]) or "none"),
            "", "Start every session with:",
            "  " + run_line(repo, "next.py", "%s --component %s --new-session" %
                           (args, shlex.quote(name))),
            "and do exactly what it prints, running it again after each job, until it tells you to stop.", "",
            "Write only inside these folders (other components work in parallel on other pull requests):",
            "  %s" % "\n  ".join("%s/%s" % (analysis, p) for p in components.owned_prefixes(name)),
            "Never run delta.py --apply, track.py --apply or delta.py --init here: when the code changed since the plan,",
            "next.py says so in its last line and in ledger/components/%s/status.json and carries on with this component;" % name,
            "the update of the whole analysis runs later in a whole-mode session (the assembly).",
            "", STOP_RULES.replace("{name}", name).replace("{questions}", questions), "",
            "COMPONENT DONE covers this component only, not the whole analysis: the assembly runs after every component.",
            "When it prints COMPONENT DONE, the next step is a verification of this component in a new session",
            "with verifying-a-codebase-analysis. Use a different model when available. Give the verifier this component's branch.", ""])
    texts["assemble.md"] = "\n".join([
        "Title: Codebase analysis - assemble the whole bible", "",
        "After every component pull request is merged, confirm 'Components: all' under '## Scope' in progress.md.",
        "Use the analyzing-a-codebase skill without --component.",
        "  " + run_line(repo, "next.py", args + " --new-session"),
        "It hands out the whole-system passes: sweep, data dictionary, HLD, mind map, front page, reference,",
        "knowledge base and the full quality gate, which also checks that each component's page names its callers.",
        "When the code changed since the plan's baseline it prints NEXT DELTA first: the update of the whole analysis runs here,",
        "never in a component session. Continue until it prints DONE, then do its numbered steps in order.",
        "", STOP_RULES.replace("{name}", "").replace("{questions}", "%s/ledger/questions.md" % analysis), "",
        "After DONE, stop: do not verify the analysis or write verification-report.md here. The whole-repository",
        "verification runs in a fresh session, using a different model when available.", ""])
    return texts


def record_baseline(repo, analysis, excludes, depth):
    """Record ledger/baseline.json at the end of the plan (re-check QREG-1), as next.py's whole run does: when no page
    cites code yet (label `start`) or every page's records match the code on disk. A component session never records
    it (its pull request may write only the component's folders), so the plan's pull request carries it to every
    component branch. Never written over pages it cannot place: then the whole-mode next.py hands out the update."""
    if os.path.isfile(os.path.join(repo, analysis, "ledger", "baseline.json")):
        return "kept %s/ledger/baseline.json (recorded before; drift is measured from it)" % analysis
    state = delta.no_baseline_state(repo, analysis, excludes)
    label = delta.baseline_label(state)
    if label:
        delta.init_baseline(repo, analysis, excludes, depth, label, write_records=False, by="discover.py")
        return ("recorded %s/ledger/baseline.json (label %s) and %s/.gitattributes: commit them with the plan; every "
                "component session measures drift from this file and never writes it" % (analysis, label, analysis))
    return ("no baseline recorded: pages already cite code that changed or that has no recorded version. Run next.py "
            "without --component once (it hands out the update, or asks which code the pages describe), before any "
            "component session")


def migrate(repo, analysis_abs, files, rows, undo):
    """Move lld/api/<group>.md to lld/api/<component>/<group>.md, or back with undo."""
    log_path = inventory.safe_target(repo, os.path.join(analysis_abs, "ledger", "layout-migration.json"))
    api = os.path.join(analysis_abs, "lld", "api")

    def rewrite_links(moves):
        for root, dirs, names in os.walk(analysis_abs):
            dirs[:] = [d for d in dirs if not os.path.islink(os.path.join(root, d))]
            for name in names:
                if not name.endswith(".md"):
                    continue
                full = os.path.join(root, name)
                with open(full, encoding="utf-8", errors="replace") as handle:
                    text = original = handle.read()
                rel = os.path.relpath(full, analysis_abs).replace(os.sep, "/")
                for old, new in moves:
                    text = re.sub(r"(?<![\w-])%s(?=\.md\b|\b)" % re.escape(old[:-3]), new[:-3], text)
                    text = re.sub(r"(?<=\.\./)%s(?=\.md\b)" % re.escape(old[len("lld/"):-3]), new[len("lld/"):-3], text)
                    if rel == "lld/api/README.md":
                        o, n = old[len("lld/api/"):], new[len("lld/api/"):]
                        text = re.sub(r"\]\((?:\./)?%s\)" % re.escape(o), "](%s)" % n, text)
                if text != original:
                    with open(inventory.safe_target(repo, full), "w", encoding="utf-8") as handle:
                        handle.write(text)

    def deeper(path, levels):
        """Relative links in a moved page: one folder deeper (levels=1) or back up (levels=-1)."""
        with open(path, encoding="utf-8", errors="replace") as handle:
            text = handle.read()
        if levels > 0:
            text = re.sub(r"\]\((?!https?:|#|/)", "](../", text)
        else:
            text = re.sub(r"\]\(\.\./", "](", text)
        with open(inventory.safe_target(repo, path), "w", encoding="utf-8") as handle:
            handle.write(text)

    if undo:
        if not os.path.isfile(log_path):
            inventory.fail("nothing to undo: ledger/layout-migration.json not found")
        with open(log_path, encoding="utf-8") as handle:
            moves = [(m["from"], m["to"]) for m in json.load(handle)["moves"]]
        for old, new in moves:
            src, dst = os.path.join(analysis_abs, new), os.path.join(analysis_abs, old)
            if os.path.isfile(src) and not os.path.exists(dst):
                deeper(src, -1)
                shutil.move(src, inventory.safe_target(repo, dst))
        rewrite_links([(new, old) for old, new in moves])
        os.remove(log_path)
        return ["moved back %d pages; links rewritten; removed ledger/layout-migration.json" % len(moves)]
    if not os.path.isdir(api):
        return ["nothing to move: no lld/api/ folder"]
    comp_of = components.component_map(files, rows)
    routes = []
    for f in files:
        for r in f["routes"]:
            if r["methods"] != ["UI"] and comp_of.get(f["path"]):
                path = coverage.norm_route(r["path"])
                routes.append((re.compile(r"(?<![\w/{<:-])" + re.escape(path) + r"/?(?![\w/{<-])"),
                               [m for m in r["methods"] if m != "ANY"], comp_of[f["path"]]))
    moves, report = [], []
    for name in sorted(os.listdir(api)):
        full = os.path.join(api, name)
        if not name.endswith(".md") or name == "README.md" or not os.path.isfile(full):
            continue
        with open(full, encoding="utf-8", errors="replace") as handle:
            text = handle.read()
        owners = set()
        for title, level, _body, _line in coverage.sections(text):
            if level < 2:
                continue
            for pattern, methods, comp in routes:
                if pattern.search(title) and all(re.search(r"\b%s\b" % m, title) for m in methods):
                    owners.add(comp)
        if len(owners) != 1:
            report.append("left `lld/api/%s`: %s" % (name, "its endpoint cards belong to %s; split it by component first" % ", ".join(sorted(owners))
                                                       if owners else "no endpoint card matched a route in the code"))
            continue
        comp = owners.pop()
        old, new = "lld/api/%s" % name, "lld/api/%s/%s" % (comp, name)
        if os.path.exists(os.path.join(analysis_abs, new)):
            report.append("left `%s`: `%s` already exists" % (old, new))
            continue
        os.makedirs(inventory.safe_target(repo, os.path.join(api, comp)), exist_ok=True)
        shutil.move(full, inventory.safe_target(repo, os.path.join(analysis_abs, new)))
        deeper(os.path.join(analysis_abs, new), 1)
        moves.append((old, new))
    rewrite_links(moves)
    if moves:
        write(repo, log_path, json.dumps({"tool": TOOL, "when": datetime.datetime.now().isoformat(timespec="seconds"),
                                          "moves": [{"from": a, "to": b} for a, b in moves]}, indent=1))
    return ["moved %d pages to lld/api/<component>/ and rewrote links%s" % (len(moves), "; undo with --migrate-layout --undo" if moves else "")] + report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--repo", default=".")
    parser.add_argument("--analysis", default="codebase-analysis")
    parser.add_argument("--depth", choices=sorted(coverage.DEPTHS), default="deep")
    parser.add_argument("--exclude", action="append", default=[])
    parser.add_argument("--budget", type=int, default=work_loop.DEFAULT_BUDGET, help="packets per session, for the session estimate (default 6)")
    parser.add_argument("--migrate-layout", action="store_true", help="move lld/api/<group>.md to lld/api/<component>/<group>.md")
    parser.add_argument("--undo", action="store_true", help="with --migrate-layout: move the pages back")
    args = parser.parse_args()

    repo = os.path.abspath(args.repo)
    analysis = work_loop.norm(args.analysis)
    if os.path.isabs(args.analysis) or ".." in analysis.split("/") or analysis in ("", "."):
        inventory.fail("--analysis must be a folder inside the repository, given relative to it")
    analysis_abs = os.path.join(repo, analysis)
    if not os.path.isdir(analysis_abs):
        inventory.fail("analysis folder not found: %s (run next.py first: it starts with the inventory)" % analysis)
    rows = components.parse_plan(components.read_plan_text(repo, analysis_abs))
    excludes = [work_loop.norm(e).strip("/") for e in args.exclude]
    files, _excluded = inventory.scan(repo, analysis, excludes)
    skips = coverage.load_skips(analysis_abs)
    proposed = rows is None
    if proposed:
        tops = {}
        for f in components.planned_files(files):
            comp = work_loop.component_of(f["path"])
            tops.setdefault(comp, set()).add(f["path"] if comp == "root" else comp + "/")
        rows = [(name, sorted(paths)) for name, paths in sorted(tops.items())]
    else:
        try:
            components.check_plan(rows, files, lambda path: coverage.skipped(skips, path, "*"))
            other = [f["path"] for f in files if f["kind"] == "other" and not coverage.skipped(skips, f["path"], "*")]
            if other:
                placed = work_loop.pages_by_source(coverage.load_docs(analysis_abs))
                unplaced = [path for path in other if path not in placed]
                if unplaced:
                    paths = ", ".join(inventory.plain_name(path) for path in unplaced[:20])
                    raise components.PlanError("%d other files need a page or a reason in ledger/not-documented.md: %s" %
                                               (len(unplaced), paths + (" ..." if len(unplaced) > 20 else "")))
        except components.PlanError as problem:
            print("The plan under `## Components` in %s/progress.md has problems:" % analysis)
            print(inventory.one_line(str(problem)))  # names from the repository never start a new line
            print("Fix the plan (references/passes.md, Pass 2), then run discover.py again.")
            for line in work_loop.leftover_lines(analysis, work_loop.leftovers(analysis_abs, [name for name, _paths in rows])):
                print(line)
            sys.exit(1)

    if args.migrate_layout:
        if proposed:
            inventory.fail("--migrate-layout needs the plan under `## Components` in progress.md")
        for line in migrate(repo, analysis_abs, files, rows, args.undo):
            print(line)
        if args.undo:
            return

    catalog = build(repo, analysis, files, rows, args.budget, args.depth, proposed, excludes)
    write(repo, os.path.join(analysis_abs, components.CATALOG), json.dumps(catalog, indent=1) + "\n")
    write(repo, os.path.join(analysis_abs, "components.md"), catalog_markdown(repo, catalog))
    if not proposed:
        for name, body in issue_texts(repo, catalog).items():
            write(repo, os.path.join(analysis_abs, "ledger", "issues", name), body)
        baseline_note = record_baseline(repo, analysis, excludes, args.depth)

    comps = catalog["components"]
    print("%s %d components, %d packets, about %d sessions at %d packets per session" % (
        "PROPOSED" if proposed else "CATALOG", len(comps), sum(c["packets"] for c in comps),
        sum(c["est_sessions"] for c in comps), args.budget))
    width = max([len(c["name"]) for c in comps] + [9])
    print("  %-*s %7s %8s %9s  %s" % (width, "component", "files", "packets", "sessions", "calls into"))
    for c in comps:
        print("  %-*s %7d %8d %9d  %s" % (width, inventory.plain_name(c["name"]), c["files"], c["packets"], c["est_sessions"],
                                         ", ".join(inventory.plain_name(n) for n in c["calls_into"]) or "-"))
    if proposed:
        print("No `## Components` section in progress.md yet: this split by top folder is only a proposal.")
        print("Write the plan (references/passes.md, Pass 2), then run discover.py again.")
    else:
        print("wrote %s/components.json, %s/components.md and %s/ledger/issues/" % (analysis, analysis, analysis))
        print(baseline_note)
        for line in work_loop.leftover_lines(analysis, work_loop.leftovers(analysis_abs, [c["name"] for c in comps])):
            print(line)
        print("Show the table to the user and record 'Components: all' or 'Components: name, name' under '## Scope' in progress.md.")
        print("Start each named component in a new chat with next.py --component <name> --new-session.")


if __name__ == "__main__":
    main()
