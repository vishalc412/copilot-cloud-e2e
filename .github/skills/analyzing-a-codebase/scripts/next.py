#!/usr/bin/env python3
"""The work loop: print the one next job of the analysis, from the code and the pages on disk.

Each run scans the repository and the analysis folder fresh, works out which
packet (a source file, or a slice of a large one) is not yet documented to the
chosen depth, and prints exactly what to do next: the file and lines to read,
the page to write, every function to card with its branch lines and calls, and
every route declared there. When every packet is done it names the next pass,
and finally runs the gate. Nothing is remembered between runs except the
session counter, so the answer is always what the files show.

  python3 -I <skill>/scripts/next.py --repo . --analysis codebase-analysis [--depth deep] [--new-session]
  python3 -I <skill>/scripts/next.py --repo . --analysis codebase-analysis --component NAME [--new-session]
  python3 -I <skill>/scripts/next.py --repo . --analysis codebase-analysis --board

Prints one of:
  NEXT DELTA ...         the code changed since the analysis matched it: do the job, then run next.py again
  NEXT PACKET ...        do it, then run next.py again
  NEXT PASS ...          do it, then run next.py again
  NEW CHAT               stop; tell the user to continue in a new chat
  COMPONENT SCOPE       start the named components in their own chats
  STOP: no progress      the same job came back with nothing written: stop and tell the user why
  DONE                   the coverage gate passes; finish as SKILL.md says
  NEXT REVISION ...      the verification asked for corrections not answered yet (revcheck.py), or an update changed a
                         page an open correction names: apply them and log each one
  NEXT REVISION NAME ... (--component) the component's verification asked for corrections not applied yet: apply them
  COMPONENT DONE NAME    (--component) the component's pages are written and its check passes: stop
  WAITING FOR ANSWERS    (--component) questions.md has open questions: stop and ask the person

Exit code: 0 for every result above except STOP (3); 2 for a usage error. Names from the repository are printed
as they are when plain, else JSON-quoted with "(unusual characters)"; no printed line can hold a line break.

Without --component: writes `<analysis>/ledger/next.md` (the same text) and `<analysis>/ledger/session.json`.
With --component (after discover.py wrote components.json): only that component's packets, its page and
its check; writes next.md, session.json and status.json under `<analysis>/ledger/components/NAME/`, so
components can run in parallel on separate branches. --board prints where every component stands.
Drift (final audit 1.12.2, FIN-A1; re-check QREG-1): ledger/baseline.json is recorded when the plan is finished
(discover.py, label `start`), or by the first whole run that gets past the plan when there is none (runs that never use
components). A run never writes it over pages it cannot place. Every later run compares the code with it.
  Whole mode: NEXT DELTA before any packet or DONE; the update (delta.py --apply) runs there. Without a baseline, each
  page's `<!-- cites path@version -->` records are read from .git; with no record at all, NEXT DELTA asks which code the
  pages describe.
  Component mode (--component) never writes outside lld/NAME/, lld/api/NAME/ and ledger/components/NAME/: it never
  records the baseline and never runs the update. Drift is reported in the NOT COMPLETE line, in a note under the job,
  and in ledger/components/NAME/status.json ("drift"), and the session carries on with the component's own work; the
  update of the whole analysis runs later in a whole-mode session (the assembly, or a dedicated update). With no
  baseline at all it stops at NEXT PASS: baseline (run discover.py or a whole next.py once, on the branch the
  components start from).
Read-only on the repository. Standard library only; never imports or runs repository code.
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import os
import re
import shlex
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True  # never leave __pycache__ inside the installed skill
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import inventory  # noqa: E402
import coverage  # noqa: E402
import delta  # noqa: E402
import components  # noqa: E402
import status  # noqa: E402
import revcheck  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ABS = None  # set by main(); commands are printed relative to it
# Every name that comes from the repository (files, folders, functions, routes, pages) is printed through P: as it is
# when plain, else JSON-quoted (security audit 1.12.0, M3: a folder name holding a newline printed a fake job heading).
# finish() also makes every printed line one line, whatever it holds.
P = inventory.plain_name
STOP_EXIT = 3  # STOP: no progress (and STOP: nothing to analyse) exit with this code; every other result exits 0


def shown(name):
    """A script's path as printed and saved in ledger/next.md: relative to the repository when the skill sits
    inside it, under ~ when it sits in the home folder, else the neutral <skill-folder>/scripts/<name>, so no
    machine-specific path ever lands in a committed file (the gate's machinepaths check fails one)."""
    path = os.path.realpath(os.path.join(HERE, name))
    for base, prefix in ((REPO_ABS, ""), (os.path.expanduser("~"), "~/")):
        if not base or not os.path.isabs(base):
            continue
        base = os.path.realpath(base)
        if base == os.path.dirname(base):  # a filesystem root (HOME=/) is no shorter form
            continue
        try:
            if os.path.commonpath([path, base]) == base:
                return prefix + shlex.quote(os.path.relpath(path, base).replace(os.sep, "/"))
        except ValueError:  # another drive (Windows)
            continue
    return "<%s>/%s/%s" % (os.path.basename(os.path.dirname(HERE)), os.path.basename(HERE), name)
PACKET_LINES = 400
PACKET_FUNCTIONS = 25
DEFAULT_BUDGET = 6
DEFAULT_MAX_STEPS = 8
NOT_CARDED = ("class", "table", "view", "paragraph", "imports")
STOP_AFTER_REPEATS = 2  # the same job printed this many more times, nothing written in between: STOP
JOB_HEADS = ("NEXT PACKET", "NEXT PASS", "NEXT DELTA", "NEXT REVISION")
CLOSING_HEADS = ("NEW CHAT", "COMPONENT SCOPE", "DONE", "COMPONENT DONE", "WAITING FOR ANSWERS")
OPEN_QUESTION = re.compile(r"^\s*[-*]\s+\[ \]\s+\S", re.M)
# One chat's session, shared by main() and finish(): path, state, max_steps, note; and, in component
# mode, where next.md and status.json go and the packet counts for status.json.
SESSION = {"path": None, "state": None, "max_steps": 8, "note": [], "next_path": None, "status_path": None, "status": None,
           "progress": None, "gate": None, "drift": None, "stale_paths": set(), "stale_docs": set(), "gapped": {},
           "comp_drift": None}
# The last line of every output but DONE: a partial run must never read as a finished one (client run, 78k lines, 47
# components: the run stopped after 11 components and was reported as complete).
NOT_COMPLETE = "NOT COMPLETE: "


def analysis_arg(path: str) -> str:
    """Quote the relative analysis folder for a Git Bash or POSIX shell command."""
    return shlex.quote("./" + path if path.startswith("-") else path)


def path_flags(option, paths):
    """Append repeatable, quoted path options to a printed shell command."""
    return "".join(" --%s=%s" % (option, shlex.quote(path)) for path in paths)


def scope_options(analysis, depth, excludes):
    return "--repo . --analysis %s --depth %s%s" % (analysis_arg(analysis), depth, path_flags("exclude", excludes))


def model_hint(lines, symbols, has_endpoint=False, language="", delta_job=False):
    """Recommend a model tier from workload signals. Evidence gates stay independent."""
    load = sum(len(s.get("branches", ())) + len(s.get("calls", ())) for s in symbols)
    if lines > PACKET_LINES or load >= 45:
        return "Model tier: high (large or dense source; read in slices)"
    if delta_job or has_endpoint or lines > 120 or load > 12 or len(symbols) > 4 or language != "python":
        return "Model tier: mid (trace dependencies and open cited evidence)"
    return "Model tier: low (bounded packet; raise tier if source reveals unresolved behavior)"


def norm(path: str) -> str:
    return coverage.strip_dot(path.replace("\\", "/").strip().strip("`"))


def pages_by_source(docs):
    page_for = {}
    for doc, text in docs.items():
        declared = coverage.front_matter(text).get("source", [])
        for path in ([declared] if isinstance(declared, str) else declared):
            if path:
                page_for.setdefault(norm(path.split(":")[0]), []).append(doc)
        for decl in coverage.SOURCE_DECL.findall(text):
            for token in coverage.BACKTICK.findall(decl):
                page_for.setdefault(norm(token.split(":")[0]), []).append(doc)
    return {path: list(dict.fromkeys(pages)) for path, pages in page_for.items()}


def packets_for(f):
    """Split one file into packets at symbol boundaries: about 400 lines or 25 functions each.
    A class longer than one packet is split between its methods."""
    units = []
    for top in sorted((x for x in f["symbols"] if x["kind"] != "imports" and "." not in x["qualname"]), key=lambda x: x["start"]):
        members = [m for m in f["symbols"] if m["qualname"].startswith(top["qualname"] + ".")
                   and top["start"] <= m["start"] <= m["end"] <= top["end"]]
        if top["size"] > PACKET_LINES and members:
            units += [(m["start"], m["end"], 1) for m in sorted(members, key=lambda m: m["start"]) if m["qualname"].count(".") == 1]
        else:
            units.append((top["start"], top["end"], 1 + len(members)))
    if not units:
        return [(1, max(f["lines"], 1))]
    starts, first, count = [], None, 0
    for a, b, n in units:
        if first is not None and (b - first + 1 > PACKET_LINES or count + n > PACKET_FUNCTIONS):
            starts.append(first)
            first, count = None, 0
        if first is None:
            first = a
        count += n
    starts.append(first)
    starts[0] = 1
    return [(starts[i], (starts[i + 1] - 1) if i + 1 < len(starts) else max(f["lines"], starts[i])) for i in range(len(starts))]


def component_of(path: str) -> str:
    parts = path.split("/")
    return parts[0] if len(parts) > 1 else "root"


def module_page(path: str, component: str, siblings=()) -> str:
    """Use the filename stem when unique within the component. For a shared stem, keep the extension
    and replace slashes in the repository-relative path with double underscores (app/a/index.py becomes
    lld/<component>/app__a__index.py.md)."""
    stem = os.path.splitext(os.path.basename(path))[0]
    if sum(1 for s in siblings if os.path.splitext(os.path.basename(s))[0] == stem) > 1:
        stem = path.replace("/", "__")  # the whole path, extension kept: src/Foo.h and src/Foo.cpp stay apart
    return "lld/%s/%s.md" % (component, stem)


def packet_gaps(f, start, end, docs, pages, rules, skips, all_sections, stamps=None):
    """What is still missing for the symbols and routes declared in lines start..end."""
    gaps = []
    if not pages and not coverage.skipped(skips, f["path"], "*"):
        gaps.append(("page", None, "no page declares this file"))
    page_text = "\n".join(docs[p] for p in pages)
    page_sections = [sec for p in pages for sec in coverage.sections(docs[p])]
    for p in pages:
        if rules["frontmatter"] and not (coverage.front_matter(docs[p]).get("id") and coverage.front_matter(docs[p]).get("kind")):
            gaps.append(("frontmatter", None, "page %s has no front matter" % P(p)))
    symbols = [s for s in f["symbols"] if s["kind"] != "imports"]
    test_file = coverage.is_test_file(f["path"])
    base = os.path.basename(f["path"])
    for s in symbols:
        if not (start <= s["start"] <= end):
            continue
        if coverage.skipped(skips, f["path"], s["qualname"]) or coverage.skipped(skips, f["path"], s["name"]):
            continue
        if rules["card_lines"] is None:
            continue
        if not (page_text and coverage.mentions(page_text, s["name"])):
            gaps.append(("symbol", s, "not named on the page"))
            continue
        if s["kind"] in NOT_CARDED or s["size"] < rules["card_lines"] or test_file:
            continue
        body = coverage.find_card(page_sections, s, symbols, f["path"])
        if body is None:
            if coverage.repeated_declaration(s, symbols):
                source = P(coverage.declaration_source(f["path"], s))
                reason = ("expected exactly one card with that heading, Steps, and Source: `%s`; "
                          "check for a missing or duplicate card for this declaration" % source)
            else:
                reason = "no card (heading naming it, Steps, a `%s:<lines>` citation)" % base
            gaps.append(("card", s, reason))
            continue
        written_from = coverage.STAMP.search(body)
        if written_from and stamps is not None and written_from.group(1) != inventory.stamp(stamps, s["start"], s["end"]):
            gaps.append(("card", s, "the code changed since the card was written, or its stamp was mistyped: rewrite it and replace its stamp"))
            continue
        if rules["pseudo"] and not coverage.pseudo_ok(body, s["size"]):
            gaps.append(("card", s, "card has no pseudo-code block"))
        lines = sorted({b["line"] for b in s.get("branches", [])})
        if rules["branches"] and lines:
            ranges = []
            for row in coverage.branch_table_rows(body):
                for cited, a, b in coverage.CITE_IN_LINE.findall(row):
                    if cited == base and int(b or a) - int(a) <= 3:
                        ranges.append((int(a), int(b or a)))
            missing = [n for n in lines if not any(a <= n <= b for a, b in ranges)]
            if missing:
                gaps.append(("card", s, "branch lines not in its Branches and errors table: %s" % ", ".join(map(str, missing))))
    for r in f["routes"]:
        if not (start <= r["line"] <= end) or r["methods"] == ["UI"] or coverage.skipped(skips, f["path"], r["path"]):
            continue
        found = coverage.route_card(all_sections, r["methods"], r["path"], f["path"])  # the gate's own rule (M1)
        ok = found is not None and (not rules["sequence"] or "sequenceDiagram" in found[1])
        if not ok:
            gaps.append(("route", r, "no endpoint card in lld/api/ (heading with method and path, Request, Response%s)"
                         % (", sequence diagram" if rules["sequence"] else "")))
        elif stamps is not None:
            written_from = coverage.STAMP.search(found[1])
            span = coverage.route_handler_span(symbols, r)
            if written_from and written_from.group(1) != inventory.stamp(stamps, *span):
                gaps.append(("route", r, "endpoint stamp differs from the current handler; rewrite the card"))
    return gaps


def describe_symbol(s, hashes=None):
    branches = ", ".join(str(b["line"]) for b in s.get("branches", [])) or "none"
    every = s.get("calls", [])
    calls = (", ".join("`%s`" % P(c["name"]) for c in every[:20]) + (" and %d more (ledger/symbol-checklist.md)" % (len(every) - 20) if len(every) > 20 else "")) or "none"
    stamp = "; stamp `<!-- code: %s -->`" % inventory.stamp(hashes, s["start"], s["end"]) if hashes else ""
    return "`%s` (%s, lines %d-%d) - branch lines to cite: %s; calls: %s%s" % (P(s["qualname"]), s["kind"], s["start"], s["end"], branches, calls, stamp)


def file_hashes(repo, path):
    text = inventory.read_text(os.path.join(repo, path))
    return inventory.line_hashes(text) if text is not None else None


def open_note(opened, pages):
    """The line a delta job carries for the last verification's open corrections on its pages (WI-11)."""
    if not opened:
        return []
    ids = [i["id"] for i in opened["items"] if set(i["pages"]) & set(pages)]
    if not ids:
        return []
    return ["Open corrections of %s on these pages: %s: apply them now, in the same pass, and log each one in revision-log.md "
            "under `Applied from verification-report.md, fingerprint %s`" % (opened["report"], ", ".join(ids), opened["fingerprint"])]


def comp_pages(docs, comp, owns):
    """The pages of one component: under lld/<comp>/ and lld/api/<comp>/, or declaring a file the component owns."""
    page_for = pages_by_source(docs)
    mine = {d for d in docs if d.startswith(("lld/%s/" % comp, "lld/api/%s/" % comp))}
    return mine | {d for path, pages in page_for.items() if owns(path) for d in pages}


COMPONENT_DRIFT_RULE = ("A component session does not run the update: delta.py --apply (or track.py --apply) writes "
                        "ledger/baseline.json and other components' pages, outside this component's folders. Carry on with "
                        "this component's work; the update of the whole analysis runs later in a whole-mode session "
                        "(the assembly: next.py without --component prints NEXT DELTA first).")


def no_baseline_job(repo, analysis, excludes, depth, comp=None):
    """No ledger/baseline.json (final audit 1.12.2, FIN-A1). Record it when no page cites code yet (the start of a run:
    label `start`) or when every page's records match the code on disk, so every later change is measured. Otherwise
    the code changed under pages already written: hand out the update, which reads each page's recorded version from
    .git; with no record at all, ask which code the pages describe. Never records over pages it cannot place.
    With comp (re-check QREG-1): never writes; the plan (discover.py) or a whole run records it."""
    if os.path.isfile(os.path.join(repo, analysis, "ledger", "baseline.json")):
        return None
    scope_args = scope_options(analysis, depth, excludes)
    if comp:
        return ["NEXT PASS: baseline (--component needs %s/ledger/baseline.json, which the plan records)" % analysis,
                "A component session never records it: its pull request may write only lld/%s/, lld/api/%s/ and "
                "ledger/components/%s/, and parallel component branches would each record a different one." % (comp, comp, comp),
                "Stop now and tell the person: on the branch the components start from, run once",
                "  python3 -I %s %s" % (shown("discover.py"), scope_args),
                "(or next.py without --component), commit %s/ledger/baseline.json and %s/.gitattributes there, then start "
                "this component again." % (analysis, analysis)]
    state = delta.no_baseline_state(repo, analysis, excludes)
    label = delta.baseline_label(state)
    if label:
        delta.init_baseline(repo, analysis, excludes, depth, label, write_records=False, by="next.py")
        SESSION["note"] = SESSION["note"] + [
            "", "Recorded %s/ledger/baseline.json (label %s): from now on every next.py run compares the code with it, "
            "so a change made while the analysis is in progress becomes a NEXT DELTA job." % (analysis, label)]
        return None
    here = shown("delta.py")
    if not state["records"]:
        lines = ["NEXT DELTA: no baseline, and %d pages cite code without a `<!-- cites path@version -->` record: whether the "
                 "code changed under them cannot be measured" % len(state["unrecorded"]),
                 "Stop and ask the person which applies, then run that command:",
                 "  the code has not changed since these pages were written: python3 -I %s %s --init --label start"
                 % (here, scope_args)]
        tracker = "../../tracking-codebase-changes/scripts/track.py"
        if os.path.isfile(os.path.join(HERE, tracker)):
            lines.append("  it has, and the repository has Git history: python3 -I %s %s --since auto "
                         "(it shows a guess; confirm it, then --apply --since <commit>)"
                         % (shown(tracker), scope_args))
        lines += ["  it has, and the person can supply a reliable changed-file list: save that list to a file, then "
                  "python3 -I %s %s --init --changed <file> --label <name>" % (here, scope_args),
                  "  if neither the source snapshot nor the changed files can be established, keep the existing analysis "
                  "and start a separate run.",
                  "Then run next.py again. Pages: " + ", ".join(P(d) for d in state["unrecorded"][:8])
                  + (" and %d more" % (len(state["unrecorded"]) - 8) if len(state["unrecorded"]) > 8 else "")]
        return lines
    SESSION["drift"] = len(state["stale"])
    SESSION["stale_paths"] |= set(state["stale"]) | {p for d in state["unrecorded"] for p in delta.cited_files(state["docs"][d], state["now"])}
    pages = {d for v in state["stale"].values() for d in v} | set(state["unrecorded"])
    why = ("the code changed under pages already written (%d file%s changed since the version their pages record, on %d page%s)"
           % (len(state["stale"]), "" if len(state["stale"]) == 1 else "s", len(pages), "" if len(pages) == 1 else "s") if state["stale"] else
           "%d pages cite code with no record of its version: each of their citations is checked" % len(state["unrecorded"]))
    return ["NEXT DELTA: no baseline, and " + why,
            "Run: python3 -I %s %s --apply" % (here, scope_args),
            "(or tracking-codebase-changes' track.py --apply if installed and the repository has Git history)",
            "It reads the version each page records (`<!-- cites path@version -->`) from the repository's .git, moves each citation, "
            "marks the rest for a recheck (every citation of a file whose recorded version .git does not have), records the work "
            "and then the baseline.",
            "Then run next.py again: it hands that work out file by file."]


def delta_job(repo, analysis, excludes, files, depth, comp=None, owns=None):
    """The next job of a delta update, or None when there is none. With comp, the drift and the pages' versions are
    checked as in a whole run (the update is one command for the analysis), and the work handed out is the component's."""
    work = delta.pending_work(repo, analysis, excludes)
    opened = revcheck.open_corrections(os.path.join(repo, analysis)) if work is not None else None
    if work is None:
        return None
    here = shown("delta.py")
    scope_args = scope_options(analysis, depth, excludes)
    if work["drift"]:
        base = delta.load_baseline(os.path.join(repo, analysis, "ledger", "baseline.json")) or {}
        old = {p: e.get("sha") for p, e in base.get("files", {}).items()}
        new = {p: e.get("sha") for p, e in work["now"].items()}
        changed = {p for p in set(old) | set(new) if old.get(p) != new.get(p)}
        SESSION["drift"] = len(changed)
        SESSION["stale_paths"] |= changed
    SESSION["stale_paths"] |= {i["path"] for i in work["items"]} | {p for _d, p in work["behind_pages"]}
    SESSION["stale_docs"] |= {d for d, _n, _t in work["markers"]}
    if (work["drift"] or work["behind_pages"]) and comp:
        # Re-check QREG-1: report, never update, in component mode; new pages get no records while the code differs
        # from the baseline (the update marks their citations of changed files instead of guessing their version).
        changed = SESSION["stale_paths"] | {p for _d, p in work["behind_pages"]}
        mine_changed = sorted(p for p in changed if owns(p))
        if not SESSION["drift"]:
            SESSION["drift"] = len(changed)
        SESSION["comp_drift"] = {"files_changed": SESSION["drift"], "in_component": len(mine_changed),
                                 "files": [p for p in mine_changed[:20]]}
        SESSION["note"] = SESSION["note"] + [
            "", "Drift: %d file%s changed since the analysis last matched the code (%d in component %s%s)." % (
                SESSION["drift"], "" if SESSION["drift"] == 1 else "s", len(mine_changed), comp,
                (": " + ", ".join(P(p) for p in mine_changed[:5])) if mine_changed else ""),
            COMPONENT_DRIFT_RULE]
        work["items"] = [i for i in work["items"] if owns(i["path"])]
        mine = own_pages(work["docs"], comp, owns)
        work["markers"] = [m for m in work["markers"] if m[0] in mine]
        work["knowledge"] = False
        return delta_work(repo, work, files, analysis, opened, excludes)
    if work["drift"] or work["behind_pages"]:
        why = ("the code changed since the analysis last matched it" if work["drift"] else
               "%d pages count lines in another version of the code (after a merge or a page restored from Git): %s"
               % (len({d for d, _ in work["behind_pages"]}), ", ".join(P(d) for d in sorted({d for d, _ in work["behind_pages"]})[:5])))
        return ["NEXT DELTA: " + why,
                "Run: python3 -I %s %s --apply" % (here, scope_args),
                "(or tracking-codebase-changes' track.py --apply if installed and the repository has Git history)",
                "It moves each citation from the version its page or card was written against, marks the rest for a recheck and records the work.",
                "Then run next.py again: it hands that work out file by file."]
    mine = own_pages(work["docs"], comp, owns) if comp else None
    delta.record_new_pages(repo, os.path.join(repo, analysis), work["docs"], work["now"], only=mine)
    if comp:
        work["items"] = [i for i in work["items"] if owns(i["path"])]
        work["markers"] = [m for m in work["markers"] if m[0] in mine]
        work["knowledge"] = False  # the knowledge base is the whole run's
    return delta_work(repo, work, files, analysis, opened, excludes)


def own_pages(docs, comp, owns):
    """The component's pages it may write: those of comp_pages() inside its own folders (re-check QREG-1)."""
    return {d for d in comp_pages(docs, comp, owns) if d.startswith(("lld/%s/" % comp, "lld/api/%s/" % comp))}


def delta_work(repo, work, files, analysis, opened, excludes=()):
    """The open items and recheck markers of an update, one file or one page at a time; None when there are none."""
    by_path = {f["path"]: f for f in files}
    if work["items"]:
        path = work["items"][0]["path"]
        group = [i for i in work["items"] if i["path"] == path]
        pages = sorted(work["page_for"].get(path, set()))
        f = by_path.get(path)
        hashes = file_hashes(repo, path) if f else None
        has_endpoint = any(i["kind"] in ("endpoint", "remove-route") for i in group)
        names = {i["qualname"] for i in group if i["kind"] == "card"}
        symbols = [s for s in f["symbols"] if s["qualname"] in names] if f else []
        out = ["NEXT DELTA %s (%d items open in %d files)" % (P(path), len(work["items"]), len({i["path"] for i in work["items"]})),
               model_hint(sum(s["size"] for s in symbols), symbols, has_endpoint, delta_job=True),
               "Pages:     %s" % (", ".join("%s/%s" % (analysis, P(p)) for p in pages) or "none declares this file"),
               "Templates: references/templates-component.md (Function card)%s" % ("; references/templates-interfaces-data.md (endpoint cards)" if has_endpoint else ""),
               "", "To do (%d):" % len(group)]
        for item in group:
            kind = item["kind"]
            if kind == "card" and f:
                declarations = [s for s in f["symbols"] if s["qualname"] == item["qualname"]]
                for s in declarations:
                    if not delta.needs_card(path, s, work["rules"]):
                        continue
                    if len(declarations) > 1:
                        out.append("  - check card %s: use Source: `%s`; write or update the card if it is missing or stale"
                                   % (describe_symbol(s, hashes), P(coverage.declaration_source(path, s))))
                    else:
                        out.append("  - %s the card %s (%s): read the lines, write every part from the code, put the stamp on its Source line"
                                   % ("write" if item["why"] == "added" else "rewrite", describe_symbol(s, hashes), item["why"]))
            elif kind == "endpoint" and f:
                live = [r for r in f["routes"] if delta.route_key(r) == delta.route_key({"methods": item["methods"], "path": item["route"]})]
                handler = coverage.route_handler_symbol(f["symbols"], live[0]) if live else None
                span = (handler["start"], handler["end"]) if handler else ((live[0]["line"],) * 2 if live else (1, 1))
                out.append("  - endpoint %s %s -> `%s` (%s): rewrite or write its card in lld/api/, stamp `<!-- code: %s -->`"
                           % ("/".join(item["methods"]), P(item["route"]), P(item.get("handler", "")), item["why"], inventory.stamp(hashes or [], *span)))
            elif kind == "remove-card":
                surviving = f and any(s["qualname"] == item["qualname"] for s in f["symbols"])
                if surviving and item.get("source"):
                    out.append("  - declaration `%s` formerly at `%s` (stamp `%s`): remove the obsolete card and its references; keep cards for surviving declarations"
                               % (P(item["qualname"]), P(item["source"]), P(item["stamp"])))
                else:
                    out.append("  - `%s` is gone from the code: delete its card, its call-graph edges and every row that names it" % P(item["qualname"]))
            elif kind == "remove-route":
                out.append("  - endpoint %s %s is gone: delete its card and its row in lld/api/README.md" % ("/".join(item["methods"]), P(item["route"])))
            elif kind == "remove-file":
                out.append("  - the file is gone: delete its page (or its `Source file:` line), its rows in the component README and the indexes")
        out += ["", "Every citation with a `<!-- recheck ... -->` marker on these pages: open the code, fix the citation and its sentence, delete the marker."]
        out += open_note(opened, pages)
        out += ["Then update the component README and the HLD pages that describe what changed, and run next.py again."]
        return out
    if work["markers"]:
        doc = work["markers"][0][0]
        rows = [m for m in work["markers"] if m[0] == doc]
        out = ["NEXT DELTA recheck %s/%s (%d citations waiting in %d pages)" % (analysis, P(doc), len(work["markers"]), len({m[0] for m in work["markers"]})), "",
               "Model tier: mid (raise tier for ambiguous or high-impact claims)",
               "Each line below cites code that changed. Open the code, correct the citation and the sentence it supports, then delete the marker:"]
        out += ["  - line %d: %s" % (n, text[:200]) for _d, n, text in rows[:40]]
        return out + [""] + open_note(opened, [doc]) + ["Then run next.py again."]
    if work["knowledge"]:
        return ["NEXT DELTA: rebuild the knowledge base",
                "Run: python3 -I %s --repo . --analysis %s%s" %
                (shown("knowledge.py"), analysis_arg(analysis), path_flags("exclude", excludes)),
                "Then update knowledge/AGENT-CONTEXT.md where the change touches it, and run next.py again."]
    return None


def load_session(repo, path, new_session):
    """The chat's counters. `--new-session` starts fresh only when the last chat ended
    (NEW CHAT or DONE); otherwise its counts carry over, so an agent that restarts the
    skill inside the same chat cannot reset the budget and loop forever."""
    state = components.read_analysis_json(repo, path) or {}
    note = []
    if new_session:
        if state.get("closed", True):  # a file from before 1.8.1 has no "closed": treat as ended
            state = {"closed": False}
        else:
            shown_path = P(os.path.relpath(path, repo).replace(os.sep, "/"))
            note = ["",
                    "Note: --new-session ran before the last chat reached NEW CHAT or DONE, so its count carries over "
                    "(%d other jobs so far). In the same chat this keeps the loop bounded; in a new chat after a failure "
                    "it only means NEW CHAT comes sooner. A person can delete %s for a full budget." %
                    (state.get("steps", 0), shown_path)]
    state.setdefault("closed", False)
    return state, note


def write_session(repo, path, state):
    """Replace the session file atomically after checking its full repository path."""
    path = inventory.safe_target(repo, path)
    parent = os.path.dirname(path)
    os.makedirs(parent, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=parent, prefix=".session-", delete=False) as handle:
            temporary = handle.name
            json.dump(state, handle)
        os.replace(temporary, inventory.safe_target(repo, path))
        temporary = None
    finally:
        if temporary is not None:
            try:
                os.unlink(temporary)
            except FileNotFoundError:
                pass


def record_job(lines):
    """Count the job, catch a job printed again with nothing written, and close the chat on NEW CHAT or DONE."""
    state = SESSION["state"]
    head = lines[0] if lines else ""
    if head.startswith(JOB_HEADS):
        digest = hashlib.sha256("\n".join(lines).encode("utf-8")).hexdigest()[:16]
        packet = head.startswith("NEXT PACKET")
        if digest == state.get("last"):
            state["repeat"] = state.get("repeat", 0) + 1
        else:
            state["last"], state["repeat"] = digest, 0
            if not packet and state.get("steps", 0) <= SESSION["max_steps"]:
                state["steps"] = state.get("steps", 0) + 1
        if not packet and state.get("steps", 0) > SESSION["max_steps"]:
            state["closed"] = True
            return ["NEW CHAT",
                    "%d jobs other than packets done in this chat (budget %d). Stop now and tell the user:" % (SESSION["max_steps"], SESSION["max_steps"]),
                    "  continue the codebase analysis in a new chat",
                    "The next chat picks up this job: " + head,
                    "Command: " + SESSION["resume_command"]]
        if state["repeat"] >= STOP_AFTER_REPEATS:
            state["closed"] = True  # a new chat (--new-session) starts fresh after a STOP; this one must end
            return ["STOP: no progress",
                    "next.py printed the same job %d times in a row: the pages still show the same gap, so the work it names was not done:" % (state["repeat"] + 1),
                    "  " + head,
                    "Stop now. Do not start over, and do not run --new-session in this chat. Tell the user which item "
                    "could not be written and why (a failed model request, a file that cannot be read, a template that "
                    "does not fit). The next run continues from the pages on disk."]
    elif head.startswith(CLOSING_HEADS):
        state["closed"] = True
    return lines


def state_of(head: str) -> str:
    for prefix, state in (("COMPONENT DONE", "COMPONENT_DONE"), ("WAITING FOR ANSWERS", "WAITING_ANSWER"),
                          ("NEW CHAT", "NEW_CHAT"), ("STOP", "STOP")):
        if head.startswith(prefix):
            return state
    return "NEXT"


def open_questions(comp_dir: str):
    path = os.path.join(comp_dir, "questions.md")
    if not os.path.isfile(path):
        return []
    with open(path, encoding="utf-8", errors="replace") as handle:
        return [line.strip() for line in handle if OPEN_QUESTION.match(line)]


def leftovers(analysis_abs: str, names) -> list:
    """Folders and issue texts named for a component the catalog no longer has (a re-plan renamed, merged or split it).
    No check counts or tests them, and a component check reports their pages as written outside its folders."""
    names = {name.lower() for name in names}  # Windows and macOS: Tools and tools are one folder (catalog_names refuses both)
    found = []
    for sub, keep in (("lld", {"api"}), (os.path.join("lld", "api"), set()), (os.path.join("ledger", "components"), set())):
        folder = os.path.join(analysis_abs, sub)
        if os.path.isdir(folder):
            found += ["%s/%s/" % (sub.replace(os.sep, "/"), entry) for entry in sorted(os.listdir(folder))
                      if os.path.isdir(os.path.join(folder, entry)) and not entry.startswith(".")
                      and entry.lower() not in names and entry not in keep]
    issues = os.path.join(analysis_abs, "ledger", "issues")
    if os.path.isdir(issues):
        found += ["ledger/issues/%s" % entry for entry in sorted(os.listdir(issues))
                  if entry.endswith(".md") and entry not in ("plan.md", "assemble.md") and entry[:-3].lower() not in names]
    return found


def leftover_lines(analysis: str, found: list) -> list:
    if not found:
        return []
    return ["LEFTOVER FROM AN EARLIER PLAN (%d): named for a component components.json no longer has, so no check "
            "counts or tests them:" % len(found)] + \
           [inventory.one_line("  - `%s/%s`" % (analysis, path)) for path in found[:20]] + \
           (["  and %d more" % (len(found) - 20)] if len(found) > 20 else []) + \
           ["Move each out of the analysis folder, or move its pages into the component that now owns those files, "
            "before the assembly. Nothing was deleted."]


def open_components(repo: str, analysis_abs: str, names, just_done: str = None) -> list:
    """The names whose status.json does not say COMPONENT_DONE (just_done: the component finishing in this run)."""
    found = []
    for name in names:
        if name == just_done:
            continue
        status = components.read_analysis_json(repo, os.path.join(analysis_abs, "ledger", "components", name, "status.json")) or {}
        if status.get("state") != "COMPONENT_DONE":
            found.append(name)
    return found


def scope_states(repo: str, analysis_abs: str, catalog, just_done: str = None) -> dict:
    """Where the components stand against the scope in progress.md. The assembly needs every component and
    'Components: all' (whole mode stops on a subset or an invalid scope), so all three are reported."""
    names = [c["name"] for c in catalog["components"]]
    try:
        selected = selected_components(components.read_plan_text(repo, analysis_abs), set(names))
    except ValueError as exc:
        return {"error": str(exc), "open_in": [], "open_out": [], "subset": False}
    scope = selected if selected else names
    outside = [name for name in names if name not in scope]
    return {"error": None, "subset": bool(outside),
            "open_in": open_components(repo, analysis_abs, scope, just_done),
            "open_out": open_components(repo, analysis_abs, outside, just_done)}


def remaining_lines(state: dict) -> list:
    """What stands between the components and the assembly; empty when the assembly is next."""
    if state["error"]:
        return [inventory.one_line("the scope in progress.md is invalid (%s): fix '## Scope' first; the assembly needs "
                                   "'Components: all'" % state["error"])]
    open_in, open_out = state["open_in"], state["open_out"]
    if open_in and open_out:
        return [inventory.one_line("not yet through COMPONENT DONE: %s; then, with 'Components: all', also: %s; after them, the assembly"
                                   % (", ".join(open_in), ", ".join(open_out)))]
    if open_in:
        return [inventory.one_line("not yet through COMPONENT DONE: %s; after them, the assembly" % ", ".join(open_in))]
    if open_out:
        return [inventory.one_line("every selected component is done, but the assembly needs every component: not analysed yet: "
                                   "%s. Write 'Components: all' under '## Scope' in progress.md and run them first"
                                   % ", ".join(open_out))]
    if state["subset"]:
        return ["every component is done: write 'Components: all' under '## Scope' in progress.md, then run next.py "
                "without --component in a new chat: that is the assembly"]
    return []


def catalog_scope(analysis: str, catalog) -> str:
    """The scope options the plan was made with (components.json), so every printed command keeps them."""
    depth = catalog.get("depth") if catalog and catalog.get("depth") in coverage.DEPTHS else "deep"
    excludes = [e for e in (catalog or {}).get("excludes", []) if isinstance(e, str)]
    return scope_options(analysis, depth, excludes)


def assembly_lines(repo: str, analysis: str, catalog=None) -> list:
    return ["Run the assembly: in a new chat, without --component, on the branch that holds every component's pages:",
            "  python3 -I %s %s --new-session" % (shown("next.py"), catalog_scope(analysis, catalog)),
            "(the ready-to-paste text is %s/ledger/issues/assemble.md). It writes hld/, the mind map, reference/, the data "
            "dictionary, the front page and the knowledge graph, then runs the whole gate." % analysis,
            "The analysis is not complete until next.py without --component prints DONE."]


def assembled(analysis_abs: str, catalog) -> bool:
    depth = catalog.get("depth") if catalog.get("depth") in coverage.DEPTHS else "deep"
    return all(os.path.isfile(os.path.join(analysis_abs, page)) for page in coverage.REQUIRED[depth])


def before_assembly(repo: str, analysis: str, analysis_abs: str, catalog) -> list:
    """Whole run, every packet done: what must be settled before the whole-system passes (Fable F2, F3).
    Open questions (whole or per component) wait for a person; leftovers from an earlier plan stop the run."""
    waiting = []
    whole = os.path.join(analysis_abs, "ledger")
    for label, folder in [("ledger/questions.md", whole)] + \
            [("ledger/components/%s/questions.md" % c["name"], os.path.join(whole, "components", c["name"]))
             for c in (catalog or {}).get("components", [])]:
        count = len(open_questions(folder))
        if count:
            waiting.append("%d open in %s/%s" % (count, analysis, label))
    if waiting:
        return [inventory.one_line("WAITING FOR ANSWERS (%s)" % "; ".join(waiting)),
                "Ask the person; record each answer under its question and change \"- [ ]\" to \"- [x]\". "
                "Revise what depended on it, then run next.py again. The assembly waits for every answer."]
    if catalog:
        found = leftovers(analysis_abs, [c["name"] for c in catalog["components"]])
        if found:
            return ["STOP: leftovers from an earlier plan"] + leftover_lines(analysis, found) + \
                   ["A person moves them (they lie outside every component, so this session may not); then run next.py again."]
    return []


def board(repo: str, analysis: str, analysis_abs: str) -> None:
    catalog = components.load_catalog(repo, analysis_abs)
    if catalog is None:
        print("No component catalog yet: run discover.py (after pass 2), then --board again.")
        return
    comps = catalog["components"]
    width = max([len(c["name"]) for c in comps] + [9])
    print("Components of %s (%s%d):" % (analysis, "proposed, " if catalog.get("proposed") else "", len(comps)))
    print("  %-*s  %-15s %9s  %s" % (width, "component", "state", "packets", "updated"))
    finished = 0
    for c in comps:
        path = os.path.join(analysis_abs, "ledger", "components", c["name"], "status.json")
        status = components.read_analysis_json(repo, path) or {}
        state = status.get("state", "NOT_STARTED")
        finished += state == "COMPONENT_DONE"
        print(inventory.one_line("  %-*s  %-15s %4s/%-4s  %s" % (width, P(c["name"]), P(state), status.get("packets_done", 0),
                                                              status.get("packets_total", c["packets"]), P(status.get("updated", "-")))))
    print("%d of %d components done. States come from the last next.py run on this copy of the analysis;" % (finished, len(comps)))
    print("a component analysed on another branch shows here once that branch is merged.")
    if not catalog.get("proposed"):
        remaining = remaining_lines(scope_states(repo, analysis_abs, catalog))
        if remaining:
            print(remaining[0][0].upper() + remaining[0][1:] + ".")
        elif assembled(analysis_abs, catalog):
            print("ALL COMPONENTS DONE (%d). The whole-system pages exist: the assembly has run. Run next.py without "
                  "--component to reach the gate; the analysis is complete only when it prints DONE:" % len(comps))
            print("  python3 -I %s %s" % (shown("next.py"), catalog_scope(analysis, catalog)))
        else:
            print("ALL COMPONENTS DONE (%d). Next is the assembly; until it runs, the whole-system pages are missing." % len(comps))
            for line in assembly_lines(repo, analysis, catalog):
                print(line)
    for line in leftover_lines(analysis, leftovers(analysis_abs, [c["name"] for c in comps])):
        print(line)


def selected_components(progress, names):
    """Return named scope, or None for all components and for analyses without a scope record."""
    sections = re.split(r"(?m)^##[ \t]+", progress)
    scope = [s.partition("\n")[2] for s in sections[1:] if s.partition("\n")[0].strip() == "Scope"]
    if not scope:
        return None
    choices = re.findall(r"(?m)^Components:[ \t]*(.*)$", scope[0])
    if len(scope) != 1 or len(choices) != 1:
        raise ValueError("Write one 'Components: all' or 'Components: name, name' line under '## Scope'.")
    choice = choices[0].strip().replace("`", "")
    # 'all', or 'all (a note)'; a component name is matched exactly first ('all-tools' is a valid name). Fable N2.
    if choice not in names and re.fullmatch(r"(?i)all(\s*\(.*\))?", choice):
        return None
    selected = [name.strip() for name in choice.split(",")]
    if not any(selected) or not all(selected):  # 'Components:' with nothing, or 'a, , b' (Fable N3)
        raise ValueError("Write one 'Components: all' or 'Components: name, name' line under '## Scope'.")
    unknown = [name for name in selected if name not in names]
    if unknown:
        raise ValueError("Unknown component scope in progress.md: %s." % ", ".join(P(name) for name in unknown))
    return list(dict.fromkeys(selected))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--repo", default=".")
    parser.add_argument("--analysis", default="codebase-analysis")
    parser.add_argument("--depth", choices=sorted(coverage.DEPTHS), default="deep")
    parser.add_argument("--exclude", action="append", default=[])
    parser.add_argument("--priority", action="append", default=[], help="folder to do first (repeatable)")
    parser.add_argument("--new-session", action="store_true", help="start of a new chat: reset the packet budget")
    parser.add_argument("--budget", type=int, default=DEFAULT_BUDGET, help="packets per chat before NEW CHAT (default 6)")
    parser.add_argument("--max-steps", type=int, default=DEFAULT_MAX_STEPS, help="other jobs (passes, delta work) per chat before NEW CHAT (default 8)")
    parser.add_argument("--component", default=None, help="work on this component only (needs components.json from discover.py)")
    parser.add_argument("--board", action="store_true", help="print where every component stands, then stop")
    args = parser.parse_args()

    global REPO_ABS
    repo = os.path.abspath(args.repo)
    REPO_ABS = repo
    analysis = norm(args.analysis)
    if os.path.isabs(args.analysis) or ".." in analysis.split("/") or analysis in ("", "."):
        inventory.fail("--analysis must be a folder inside the repository, given relative to it")
    analysis_abs = os.path.join(repo, analysis)
    if not os.path.isdir(analysis_abs):
        os.makedirs(inventory.safe_target(repo, analysis_abs), exist_ok=True)
    if args.board:
        return board(repo, analysis, analysis_abs)
    catalog = components.load_catalog(repo, analysis_abs)
    rows = components.rows_of(catalog) if catalog and not catalog.get("proposed") else None
    plan = components.read_plan_text(repo, analysis_abs)
    comp = args.component
    excludes = [norm(e).strip("/") for e in args.exclude]
    priority = [norm(p).strip("/") for p in args.priority]
    scope_args = scope_options(analysis, args.depth, excludes)
    run_args = scope_args + path_flags("priority", priority)
    if args.budget != DEFAULT_BUDGET:
        run_args += " --budget %d" % args.budget
    if args.max_steps != DEFAULT_MAX_STEPS:
        run_args += " --max-steps %d" % args.max_steps
    command = "python3 -I %s %s" % (shown("next.py"), run_args)
    scoped_command = command + (" --component " + shlex.quote(comp) if comp else "")
    discover_command = "python3 -I %s %s --budget %d" % (shown("discover.py"), scope_args, args.budget)
    if comp is not None:
        if catalog is None or catalog.get("proposed"):
            sys.stdout.write("\n".join([
                "NEXT PASS: discovery (--component needs the component catalog)",
                "Run next.py without --component until pass 2 is done (the `## Components` plan in progress.md), then run:",
                "  " + discover_command,
                "Show its table, record the user's choice under '## Scope' in progress.md, then start a new chat with:",
                "  next.py --component <name> --new-session"]) + "\n")
            return
        names = [c["name"] for c in catalog["components"]]
        if comp not in names:
            inventory.fail("unknown component %r; components.json has: %s" % (comp, ", ".join(names)))
        comp_dir = inventory.safe_target(repo, os.path.join(analysis_abs, "ledger", "components", comp))
        session_path = os.path.join(comp_dir, "session.json")
        SESSION.update(next_path=os.path.join(comp_dir, "next.md"), status_path=os.path.join(comp_dir, "status.json"))
    else:
        session_path = os.path.join(analysis_abs, "ledger", "session.json")
    state, note = load_session(repo, session_path, args.new_session)
    SESSION.update(path=session_path, state=state, max_steps=args.max_steps, note=note,
                   resume_command=scoped_command + " --new-session")
    rules = coverage.DEPTHS[args.depth]
    files, _excluded = inventory.scan(repo, analysis, excludes)
    docs = coverage.load_docs(analysis_abs)
    page_for = pages_by_source(docs)
    skips = coverage.load_skips(analysis_abs)
    all_sections = [(doc, t, b, lvl) for doc, text in docs.items() for t, lvl, b, _ in coverage.sections(text)]
    SESSION["progress"] = {"files": files, "page_for": page_for, "docs": docs, "rows": rows, "depth": args.depth,
                           "analysis_abs": analysis_abs, "skips": skips, "rules": rules, "sections": all_sections, "repo": repo}

    if rows:
        try:
            selected = selected_components(plan, {name for name, _paths in rows})
        except ValueError as exc:
            return finish(["STOP: invalid component scope", str(exc)], analysis_abs, repo)
        if selected is not None and comp is None:
            # Never hand out finished components again: a loop that only re-lists them looks like "nothing left" and
            # the assembly never runs (client case, 1 Dec 2026). Once the selection is done, name the others.
            todo = open_components(repo, analysis_abs, selected)
            if todo:
                jobs = ["COMPONENT SCOPE", "Start each scoped component that is not done yet in a new chat:"]
            else:
                todo = open_components(repo, analysis_abs, [name for name, _paths in rows if name not in selected])
                jobs = ["COMPONENT SCOPE",
                        "Every selected component is done (%s), but the assembly needs every component. Write "
                        "'Components: all' under '## Scope' in progress.md, then start each remaining one in a new chat:"
                        % inventory.one_line(", ".join(selected))]
            jobs += ["  %s --component %s --new-session" % (command, shlex.quote(name)) for name in todo]
            if not todo:  # every component is done although the scope names only some: the assembly is next
                jobs = ["COMPONENT SCOPE", "Every component is done. Write 'Components: all' under '## Scope' in progress.md, "
                        "then run next.py without --component again: the assembly is next."]
            return finish(jobs, analysis_abs, repo)
        if selected is not None and comp not in selected:
            return finish(["STOP: component outside the recorded scope", "'## Scope' in progress.md selects: %s." %
                           ", ".join(selected)], analysis_abs, repo)

    comp_of = components.component_map(files, rows) if rows else {}

    def comp_name(path):
        return comp_of.get(path) or component_of(path)

    api_page = "lld/api/%s/<group>.md" % comp if comp else ("lld/api/<component>/<group>.md" if rows else "lld/api/<group>.md")
    out = []
    if comp:
        pass  # the plan, the inventory and the catalog exist: discover.py checked them
    elif not os.path.isfile(os.path.join(analysis_abs, "ledger", "inventory.json")):
        out = ["NEXT PASS 1: inventory",
               "Run: python3 -I %s --repo . --analysis %s%s" % (shown("inventory.py"), analysis_arg(analysis), path_flags("exclude", excludes)),
               "Then write ledger/coverage-ledger.md (references/passes.md, Pass 1), then run next.py again."]
    elif (components.plan_section(plan) is None
          and not os.path.isfile(os.path.join(analysis_abs, "ledger", "coverage-ledger.md"))):
        # Pass 1 is not done until its ledger exists (e2e audit, m17: the request was printed once and never held).
        out = ["NEXT PASS 1: coverage ledger",
               "Write ledger/coverage-ledger.md from the template (references/passes.md, Pass 1, step 3): every top-level "
               "folder and the sub-folders that hold distinct things, files by kind, status `not read`. Then run next.py again."]
    elif components.plan_section(plan) is None:
        comps = {}
        for f in files:
            if f["kind"] == "source" and not f["binary"] and f["lines"] > 0 and f["lang"] not in ("css", "html"):
                c = comps.setdefault(component_of(f["path"]), [0, 0, 0])
                c[0] += 1
                c[1] += len(packets_for(f))
                c[2] += len(f["routes"])
        out = ["NEXT PASS 2: components and plan",
               "Write progress.md with a '## Components' section (references/passes.md, Pass 2). Suggested split by top folder:"]
        out += ["  - %s: %d source files, %d packets, %d routes" % (P(c), v[0], v[1], v[2]) for c, v in sorted(comps.items(), key=lambda x: -x[1][1])]
        out += ["Total packets: %d. Split a large folder into the areas its routes, packages and services show." % sum(v[1] for v in comps.values()),
                "Then run discover.py, which checks the plan and writes the component catalog and its table:",
                "  " + discover_command,
                "Show its table to the user and record the choice under '## Scope' in progress.md.",
                "Start each named component in a new chat with next.py --component <name> --new-session.",
                "For 'Components: all', rerun next.py without --component for whole-repository packet order."]
    if out:
        return finish(out, analysis_abs, repo)

    def owns(path):  # the component a path belongs to, removed files included (component mode)
        return (comp_of.get(path) or components.assign(path, rows)[0]) == comp
    job = (no_baseline_job(repo, analysis, excludes, args.depth, comp)
           or delta_job(repo, analysis, excludes, files, args.depth, comp, owns if comp else None))
    if job:
        return finish(job, analysis_abs, repo)

    if rows and not comp:
        # A file added after the plan belongs to no component: a packet for it would write lld/<folder>/, a folder
        # no component owns (Fable N1). The plan comes first, then discovery, then the update.
        orphans = [f["path"] for f in components.planned_files(files)
                   if f["path"] not in comp_of and not coverage.skipped(skips, f["path"], "*")]
        if orphans:
            shown_paths = ", ".join(inventory.plain_name(p) for p in orphans[:20]) + (" ..." if len(orphans) > 20 else "")
            return finish(["NEXT PASS 2b: discovery",
                           inventory.one_line("%d source file%s in no component of the plan: %s" %
                                              (len(orphans), "" if len(orphans) == 1 else "s", shown_paths)),
                           "Add each to a component in the `## Components` table of %s/progress.md (or list it in "
                           "ledger/not-documented.md with a reason), run discover.py, then next.py again." % analysis],
                          analysis_abs, repo)

    source = [f for f in components.planned_files(files) if not coverage.skipped(skips, f["path"], "*")
              and (comp is None or comp_of.get(f["path"]) == comp)]
    routes_by_component = {}
    for f in source:
        name = comp_name(f["path"])
        routes_by_component[name] = routes_by_component.get(name, 0) + sum(r["methods"] != ["UI"] for r in f["routes"])

    def order(f):
        first = 0 if any(f["path"] == p or f["path"].startswith(p + "/") for p in priority) else 1
        mine = comp_name(f["path"])
        return (first, -routes_by_component[mine], mine, 0 if f["routes"] else 1,
                coverage.is_test_file(f["path"]), -f["lines"], f["path"])

    source.sort(key=order)
    queue = [(f, a, b) for f in source for a, b in packets_for(f)]
    total = len(queue)
    if total == 0 and not comp:
        return finish(["STOP: nothing to analyse",
                       "The repository has no source file with content in scope (check --exclude and the folder). Tell the user."],
                      analysis_abs, repo)
    pending = None
    done = 0
    last_path = None
    for index, (f, a, b) in enumerate(queue, 1):
        if f["path"] != last_path:
            last_path = f["path"]
            hashes = file_hashes(repo, last_path)
            pages = sorted(set(page_for.get(last_path, [])))
        gaps = packet_gaps(f, a, b, docs, pages, rules, skips, all_sections, hashes)
        SESSION["gapped"][f["path"]] = SESSION["gapped"].get(f["path"], False) or bool(gaps)
        if gaps:
            if pending is None:
                pending = (index, f, a, b, pages, gaps, hashes)
        else:
            done += 1

    state.setdefault("start_done", done)
    in_session = max(0, done - state["start_done"])
    if not comp and not rows and done == 0 and total > 0:
        out = ["NEXT PASS 2b: discovery",
               "The plan is written; check it and build the component catalog before the first packet:",
               "  " + discover_command,
               "Show the table and record the user's choice under '## Scope' in progress.md.",
               "Start each named component in a new chat with next.py --component <name> --new-session.",
               "For 'Components: all', rerun next.py without --component."]
        return finish(out, analysis_abs, repo)
    waiting = open_questions(comp_dir) if comp else []
    if comp:
        SESSION["status"] = {"component": comp, "packets_done": done, "packets_total": total}
        if waiting and pending is None:
            out = ["WAITING FOR ANSWERS (%d open in %s/ledger/components/%s/questions.md)" % (len(waiting), analysis, comp)]
            out += ["  " + q for q in waiting[:20]]
            out += ["", "Stop now. Put these questions to the person (on GitHub: in the pull request description) and end the session.",
                    "When the answers are here, write each one under its question, change \"- [ ]\" to \"- [x]\", and run next.py again.",
                    "The next session starts with: " + SESSION["resume_command"]]
            return finish(out, analysis_abs, repo)

    if pending is not None:
        index, f, a, b, pages, gaps, hashes = pending
        if in_session >= args.budget:
            out = ["NEW CHAT",
                   "%d packets done in this chat (%d of %d %s, %d%%). Stop now and tell the user:" % (
                       in_session, done, total, "in component %s" % comp if comp else "overall", 100 * done // max(total, 1)),
                   "  continue the codebase analysis%s in %s" % (" of component %s" % comp if comp else "", analysis),
                   "The next chat starts with: " + SESSION["resume_command"]]
            return finish(out, analysis_abs, repo)
        owner = comp_name(f["path"])
        page = pages[0] if pages else module_page(f["path"], owner, [g["path"] for g in source if comp_name(g["path"]) == owner])
        has_endpoint = any(a <= route["line"] <= b for route in f["routes"])
        symbols = [s for s in f["symbols"] if a <= s["start"] <= b and s["kind"] != "imports"]
        out = ["NEXT PACKET %d of %d (%d done, %d%%; %d in this chat, budget %d)" % (index, total, done, 100 * done // max(total, 1), in_session, args.budget),
               "Component: %s" % P(owner),
               "Read:      %s lines %d-%d (of %d), in full" % (P(f["path"]), a, b, f["lines"]),
               "Write:     %s/%s (%s)" % (analysis, P(page), "extend" if pages else "create; right under its title: Source file: `%s`" % P(f["path"])),
               "Templates: references/templates-common.md (Front matter); references/templates-component.md (module and function cards)%s" % ("; references/templates-interfaces-data.md (" + api_page + ")" if any(g[0] == "route" for g in gaps) else ""),
               "", "To do in this packet (%d):" % len(gaps)]
        out.insert(3, model_hint(b - a + 1, symbols, has_endpoint, f["lang"]))
        if b - a + 1 > PACKET_LINES:
            out.insert(3, ("Large packet: read and take notes in roughly %d-line slices. Keep one complete card and stamp "
                           "per declaration. Rerun after all slices are covered.") % PACKET_LINES)
        for kind, item, why in gaps:
            if kind == "symbol" and coverage.is_test_file(f["path"]):
                out.append("  - test `%s` (lines %d-%d): name it in the page's tests table with what it checks" % (P(item["qualname"]), item["start"], item["end"]))
            elif kind == "symbol" or kind == "card":
                out.append("  - card %s: %s" % (describe_symbol(item, hashes), why))
            elif kind == "route":
                span = coverage.route_handler_span(f["symbols"], item)
                stamp = "; stamp `<!-- code: %s -->`" % inventory.stamp(hashes, *span) if hashes is not None else ""
                out.append("  - endpoint %s %s -> `%s` (line %d): %s%s"
                           % ("/".join(item["methods"]), P(item["path"]), P(item["handler"]), item["line"], why, stamp))
            else:
                out.append("  - %s" % why)
        if waiting:
            out += ["", "%d open question(s) in ledger/components/%s/questions.md: carry on with the work that does not depend on them; "
                    "next.py stops to ask once the packets are done." % (len(waiting), comp)]
        out += ["", "When every item is written, %swrite one line to the user, and run next.py again." % ("" if comp else "tick the packet in progress.md, "),
                "Keep going: run next.py after every packet until it prints NEW CHAT or %s. Do not end your turn in between." % ("COMPONENT DONE" if comp else "DONE"),
                "Command: " + scoped_command]
        if comp:
            out.insert(-2, "Write only under lld/%s/, lld/api/%s/ and ledger/components/%s/: other components run in parallel." % (comp, comp, comp))
        return finish(out, analysis_abs, repo)

    if comp:
        return finish(component_end(repo, analysis, analysis_abs, comp, docs, total, args.depth, excludes), analysis_abs, repo)

    # Every packet is done: settle questions and leftovers, then the remaining passes, in order.
    if not comp:
        held = before_assembly(repo, analysis, analysis_abs, catalog if rows else None)
        if held:
            return finish(held, analysis_abs, repo)
    comps_in_pages = sorted({coverage.front_matter(t).get("component") for d, t in docs.items()
                             if d.startswith("lld/") and coverage.front_matter(t).get("component")})
    missing_readme = [c for c in comps_in_pages if "lld/%s/README.md" % c not in docs]
    progress = docs.get("progress.md", "")
    steps = [
        ("5: component design", missing_readme, "Write lld/<component>/README.md for: " + ", ".join(missing_readme)),
        ("6: sweep", [] if "## Sweep" in progress else ["sweep"], "Run the searches in references/search-sweep.md; record them under '## Sweep' in progress.md"),
        ("7: data dictionary", [] if "lld/data-dictionary.md" in docs else ["dd"], "Write lld/data-dictionary.md"),
        ("8: HLD", [h for h in ("hld/01-system-context.md", "hld/02-architecture.md", "hld/03-integrations.md",
                                "hld/04-data-architecture.md", "hld/05-key-flows.md", "hld/06-cross-cutting.md") if h not in docs], "Write: "),
        ("9: mind map, front page, reference", [h for h in ("00-mind-map.md", "README.md", "reference/glossary.md", "reference/configuration.md",
                                                           "reference/risks-and-surprises.md", "reference/open-questions.md")
                                                if h not in docs] +
         [h for h in coverage.api_index_required(source, args.depth) if h not in docs], "Write: "),
        # Live Copilot run, 1 Dec 2026: "Do: knowledge/AGENT-CONTEXT.md, run ..." was printed 4 times and nothing was
        # written. Name the template and the order.
        ("10: knowledge base", (["Write knowledge/AGENT-CONTEXT.md from the template under '## knowledge/AGENT-CONTEXT.md' in "
                                 "references/templates-records.md (rules in references/knowledge.md: facts and citations "
                                 "from the finished pages, under 3,000 words)"] if "knowledge/AGENT-CONTEXT.md" not in docs else []) +
         ([] if os.path.isfile(os.path.join(analysis_abs, "knowledge", "graph.json")) else
          ["run python3 -I %s --repo . --analysis %s%s" % (shown("knowledge.py"), analysis_arg(analysis), path_flags("exclude", excludes))]),
         "steps: "),
    ]
    for name, missing, text in steps:
        if missing:
            detail = ("; then ".join(missing) + ".") if text == "steps: " else \
                text + (", ".join(missing) if text.endswith(": ") else "")
            out = ["NEXT PASS %s" % name, "All %d packets are done." % total, detail,
                   "Read that pass's section in references/passes.md first. Then run next.py again."]
            return finish(out, analysis_abs, repo)

    gate = subprocess.run([sys.executable, "-I", os.path.join(os.path.dirname(os.path.abspath(__file__)), "coverage.py"),
                           "--repo", repo, "--analysis", analysis, "--depth", args.depth] +
                          sum((["--exclude", e] for e in excludes), []), capture_output=True, text=True)
    pending = revision_pending(analysis, analysis_abs, None) if gate.returncode == 0 else None
    if pending:
        return finish(pending, analysis_abs, repo)
    if gate.returncode == 0:
        steps = ["the checks in references/quality-gate.md;"]
        base_path = os.path.join(analysis_abs, "ledger", "baseline.json")
        recorded_by = (delta.load_baseline(base_path) or {}).get("recorded_by") if os.path.isfile(base_path) else None
        if not os.path.isfile(base_path):
            steps.append("record the code this analysis describes, so later changes are a delta (it adds a cites line to each page): "
                         "python3 -I %s %s --init --label NAME" % (shown("delta.py"), scope_args))
        elif recorded_by:  # the plan (discover.py) or next.py recorded it: name it (it refuses if the code moved since)
            steps.append("name the code this analysis describes (%s recorded it as `%s`): python3 -I %s %s "
                         "--init --label NAME" % (P(str(recorded_by)), delta.load_baseline(base_path).get("label", ""),
                                                  shown("delta.py"), scope_args))
        steps.append("knowledge.py, on the final pages: python3 -I %s --repo . --analysis %s%s" %
                     (shown("knowledge.py"), analysis_arg(analysis), path_flags("exclude", excludes)))
        # Numbered as printed, and no "stays unverified" on a bible whose verification holds now (e2e audit, m2).
        whole = status.report_facts(os.path.join(analysis_abs, "verification-report.md"))
        verified = status.trusted(whole, status.fingerprint(analysis_abs))[0] == "ok"
        steps.append("status.py --write, then finish as SKILL.md says" + (
            "." if verified else " (the bible stays unverified until verifying-a-codebase-analysis passes)."))
        # Live Copilot run, 1 Dec 2026: the assembly session ran its own "independent" verification and wrote
        # verification-report.md (FAIL, no sample) into the author pull request.

        out = ["DONE", "coverage.py: result PASS at depth %s (pass 11, the gate, is done). Now, in this order:" % args.depth] + \
              ["  %d. %s" % (number, step) for number, step in enumerate(steps, 1)] + \
              ["Then stop. Do not verify this analysis or write verification-report.md in this session: the whole "
               "verification runs in a new session, on a different model when available."]
    else:
        SESSION["gate"] = "GAPS"
        out = ["NEXT PASS 11: quality gate", "coverage.py reports gaps; fix them from ledger/coverage-report.md, then run next.py again.", ""] + \
              [line for line in gate.stdout.splitlines() if line.startswith("  - ")][:15]
    return finish(out, analysis_abs, repo)


def component_end(repo, analysis, analysis_abs, comp, docs, total, depth, excludes):
    """Every packet of the component is done: its design page, then its check, then COMPONENT DONE."""
    if "lld/%s/README.md" % comp not in docs:
        return ["NEXT PASS 5: component design for %s" % comp, "All %d packets of %s are done." % (total, comp),
                "Write lld/%s/README.md (references/passes.md, Pass 5). Its outbound calls table names every call into another "
                "component; its inbound part names the components that call it (components.md lists both)." % comp,
                "Then run next.py again."]
    gate = subprocess.run([sys.executable, "-I", os.path.join(HERE, "coverage.py"), "--repo", repo, "--analysis", analysis,
                           "--depth", depth, "--component", comp] + sum((["--exclude", e] for e in excludes), []),
                          capture_output=True, text=True)
    if gate.returncode == 0:
        pending = revision_pending(analysis, analysis_abs, comp)
        if pending:
            return pending
        catalog = components.load_catalog(repo, analysis_abs)
        remaining = remaining_lines(scope_states(repo, analysis_abs, catalog, comp)) if catalog else []
        if remaining:
            after = ["  this is one component, not the whole analysis: " + remaining[0]]
        else:
            after = ["  this is one component, not the whole analysis: every component in scope is done, "
                     "so the assembly is next (after this component's verification)"] + \
                    ["  " + line for line in assembly_lines(repo, analysis, catalog)]
        return ["COMPONENT DONE %s" % comp,
                "coverage.py --component %s: result PASS at depth %s (%d packets). Stop now and tell the user:" % (comp, depth, total),
                "  component %s is analysed and its check passes (report: %s/ledger/components/%s/coverage-report.md)" % (comp, analysis, comp),
                "  next: verify it in a new session, preferably with a different model (verifying-a-codebase-analysis, scope: component %s)" % comp] + \
            after + \
            ["Where the other components stand: python3 -I %s --repo . --analysis %s --board" % (shown("next.py"), analysis_arg(analysis))]
    return ["NEXT PASS: component check for %s" % comp,
            "coverage.py --component %s reports gaps; fix them from %s/ledger/components/%s/coverage-report.md, then run next.py again." % (comp, analysis, comp),
            ""] + [line for line in gate.stdout.splitlines() if line.startswith("  - ")][:15]


def revision_pending(analysis, analysis_abs, comp):
    """NEXT REVISION while revcheck.py has findings: the verification asked for corrections (any verdict but PASS, or a
    PASS listing a major, the queue's rule) and its revision log does not answer each one under the report's
    fingerprint, quotes an old wording that still stands on a page, or claims a change no page shows. Without this, a
    revision session sees the gate pass and stops with nothing applied (C05) or half applied (C09, #87).
    Whole runs also stop here while an open correction names a page the update changed and has no row (WI-11)."""
    where = "ledger/components/%s/" % comp if comp else ""
    rel = "%s/%sverification-report.md" % (analysis, where)
    result = revcheck.check(analysis_abs, comp)
    findings = result["findings"] if result else []
    if findings:
        facts = result["facts"]
        head = "NEXT REVISION %s: apply the verification's corrections" % comp if comp else \
            "NEXT REVISION: %d corrections not answered" % len(findings)
        scope = ("change the pages under %s/lld/%s/ and %s/lld/api/%s/, " % (analysis, comp, analysis, comp)) if comp else "change the pages, "
        return [head,
                "%s gives verdict %s (%d major); revcheck.py lists:" % (rel, facts["verdict"], facts["majors"])] + \
               ["  - " + f for f in findings[:25]] + \
               ["Apply every row of its Corrections table, majors first (references/revision.md%s): %sand record each item in "
                "%s/%srevision-log.md. A correction about a kind of slip covers every page: search for the old wording."
                % (", Component mode" if comp else "", scope, analysis, where),
                "Start this round's section of the log with: Applied from verification-report.md, fingerprint %s."
                % (result["fingerprint"] or "<none recorded>"),
                "Do not edit the verification report. Then run next.py again."]
    if comp:
        return None
    opened = revcheck.open_corrections(analysis_abs)
    blocking = [i for i in (opened or {}).get("items", []) if i["changed"]]
    if not blocking:
        return None
    return ["NEXT REVISION: %d open corrections of %s on pages this update changed" % (len(blocking), opened["report"]),
            "Each correction below names a page changed since the report and has no row in revision-log.md:"] + \
           ["  - %s on %s" % (i["id"], ", ".join(i["pages"]) or "(no page named)") for i in blocking[:25]] + \
           ["Apply each in the pages you rewrote, or say why it no longer applies, and log it in %s/revision-log.md under "
            "`Applied from verification-report.md, fingerprint %s` (`carried forward: <reason>` only for pages the update "
            "did not change). Then run next.py again." % (analysis, opened["fingerprint"])]


def stale_components(source, comp_of, progress) -> set:
    """Components that are not done although every file has a page (final audit 1.12.2, FIN-A2): a packet with a gap
    (a stale card stamp, a missing card), a file changed since the analysis matched it, delta work open on one of its
    files, or a recheck marker on one of its pages."""
    out = {comp_of[p] for p in SESSION["stale_paths"] if p in comp_of}
    for doc in SESSION["stale_docs"]:
        parts = doc.split("/")
        if len(parts) > 2 and parts[0] == "lld":
            out.add(parts[2] if parts[1] == "api" and len(parts) > 3 else parts[1])
        out |= {comp_of[p] for p, pages in progress["page_for"].items() if doc in pages and p in comp_of}
    for f in source:
        name = comp_of.get(f["path"])
        if not name or name in out or not progress["page_for"].get(f["path"]):
            continue
        gapped = SESSION["gapped"].get(f["path"])
        if gapped is None:  # not looked at in this run (another component's file): check it now
            pages = sorted(set(progress["page_for"][f["path"]]))
            gapped = bool(packet_gaps(f, 1, max(f["lines"], 1), progress["docs"], pages, progress["rules"], progress["skips"],
                                      progress["sections"], file_hashes(progress["repo"], f["path"])))
        if gapped:
            out.add(name)
    return out


def status_line() -> str:
    """One line that says how far the whole analysis is: printed last by every job but DONE, and kept in next.md."""
    parts = []
    progress = SESSION["progress"]
    if progress is None:
        parts.append("passes 1 and 2 (inventory, plan) not done")
    else:
        inventoried = [f for f in progress["files"] if f["kind"] == "source"]
        source = [f for f in components.planned_files(inventoried)
                  if not coverage.skipped(progress["skips"], f["path"], "*")]
        paged = {f["path"] for f in source if progress["page_for"].get(f["path"])}
        rows = progress["rows"] or []
        if rows:
            comp_of = components.component_map(source, rows)
            stale = stale_components(source, comp_of, progress)
            done = 0
            for name, _paths in rows:
                mine = [f["path"] for f in source if comp_of.get(f["path"]) == name]
                done += (bool(mine) and all(p in paged for p in mine) and "lld/%s/README.md" % name in progress["docs"]
                         and name not in stale)
            parts.append("%d of %d components done" % (done, len(rows)))
            orphans = [f["path"] for f in source if f["path"] not in comp_of]
            if orphans:  # FIN-A2: the catalog is older than the code
                parts.append("%d source file%s in no component (components.json is older than the code: add %s to the plan in "
                             "progress.md and run discover.py again)" % (len(orphans), "" if len(orphans) == 1 else "s",
                                                                         "it" if len(orphans) == 1 else "them"))
        parts.append("%d of %d source files have a page" % (len(paged), len(source)))
        if len(inventoried) != len(source):
            empty = sum(not f["binary"] and f["lines"] == 0 for f in inventoried)
            reasons = ["%d empty" % empty] if empty else []
            remaining = len(inventoried) - len(source) - empty
            if remaining:
                reasons.append("%d unreadable, markup/style or deliberately skipped" % remaining)
            parts.append("%d inventoried source files including %s" % (len(inventoried), " and ".join(reasons)))
        missing = [r for r in coverage.REQUIRED[progress["depth"]]
                   if r not in progress["docs"] and not os.path.isfile(os.path.join(progress["analysis_abs"], r))]
        parts.append("assembly not run (%d whole-system pages missing)" % len(missing) if missing else "whole-system pages present")
    parts.append("gate %s" % SESSION["gate"] if SESSION["gate"] else "gate not passed yet")
    if SESSION["drift"]:
        parts.append("%d file%s changed since the analysis last matched the code" % (SESSION["drift"], "" if SESSION["drift"] == 1 else "s"))
    return (NOT_COMPLETE + ", ".join(parts) + ". Continue with next.py (in a new session when this one ends); "
            "do not report the analysis as complete.")


def finish(lines, analysis_abs, repo):
    closing = [] if lines and str(lines[0]).startswith("DONE") else [status_line()]
    lines = [inventory.one_line(str(line)) for line in lines]  # nothing printed can start a new line (M3)
    if SESSION["path"]:
        lines = record_job(lines) + SESSION["note"]
        write_session(repo, SESSION["path"], SESSION["state"])
    lines = lines + [inventory.one_line(line) for line in closing]  # last, after any note (not part of the job's digest)
    if SESSION["status_path"] and SESSION["status"]:
        status = dict(SESSION["status"], state=state_of(lines[0] if lines else ""),
                      drift=SESSION["comp_drift"] or {"files_changed": 0, "in_component": 0, "files": []},
                      last_job_digest=SESSION["state"].get("last", "") if SESSION["state"] else "",
                      updated=datetime.datetime.now().isoformat(timespec="seconds"))
        with open(inventory.safe_target(repo, SESSION["status_path"]), "w", encoding="utf-8") as handle:
            json.dump(status, handle, indent=1)
    text = "\n".join(lines) + "\n"
    target = inventory.safe_target(repo, SESSION["next_path"] or os.path.join(analysis_abs, "ledger", "next.md"))
    os.makedirs(os.path.dirname(target), exist_ok=True)
    with open(target, "w", encoding="utf-8") as handle:
        handle.write("```text\n" + text + "```\n")
    sys.stdout.write(text)
    if lines and lines[0].startswith("STOP"):
        sys.stdout.flush()
        sys.exit(STOP_EXIT)  # a caller (a script, the queue's session, CI) sees the loop stopped (e2e audit 1.12.0, m12)


if __name__ == "__main__":
    main()
