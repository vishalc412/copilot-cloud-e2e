#!/usr/bin/env python3
"""Revision check: is every correction of the current verification report answered, and is the old wording gone?

Reads the verification report (its verdict, fingerprint, Corrections table and page table) and the section of
the revision log that starts with `Applied from verification-report.md, fingerprint <the report's fingerprint>`.
Findings, for a report that asks for a revision (any verdict but PASS, or a PASS with a major correction, and not
already trusted by status.py):

  1. no section of the revision log for this report's fingerprint
  2. a correction id (V-001 ...) of the report with no row in that section
  3. an "Old wording" cell quoting a sentence ("...") that still occurs on a page: every page and line is listed
     (the correction was applied only where the report named it)
  4. no page changed since the report although a row of that section says something was changed

--open lists every correction of the report (any verdict, PASS included) with no row in that section, with the
pages it names and whether each page changed since the report: an update hands these out with its jobs
(tracking-codebase-changes, step 4).

  python3 -I <skill>/scripts/revcheck.py --repo . --analysis codebase-analysis [--component NAME] [--open]

Exit 0 clean (or nothing to check), 1 findings, 2 usage error. Read-only; standard library only.
"""

from __future__ import annotations

import argparse
import os
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import inventory  # noqa: E402
import coverage  # noqa: E402
import status  # noqa: E402

CORRECTION_ROW = re.compile(r"^\|\s*(V-\d+)\s*\|(.*)$", re.M)
# The line that starts a round's section: "Applied from ..." at the start of a line (a heading or bold allowed), never
# a table row or a sentence that only mentions the words (code audit 1.12.0, L16b).
SECTION_START = re.compile(r"^[ \t]{0,3}(?:#{1,6}[ \t]+)?(?:[*_]{1,2})?Applied from\b[^\n]*$", re.M | re.I)
PAGE_PATH = re.compile(r"(?<![\w/.-])((?:[\w.-]+/)*[\w.-]+\.md)\b")
QUOTE = re.compile(r"\"([^\"\n]{12,})\"|“([^”\n]{12,})”")
# A row that says no page needed to change (the reason follows): it claims no edit (finding 4 ignores it).
NO_CHANGE = re.compile(r"\bno (?:page )?change|\bnot changed\b|\bunchanged\b|\bcarried forward\b|\bnothing (?:to )?change|"
                       r"\bnot applied\b|\brejected\b|\bdisagree", re.I)
CARRIED = re.compile(r"\bcarried forward\b", re.I)


def paths(analysis_abs, comp):
    base = os.path.join(analysis_abs, "ledger", "components", comp) if comp else analysis_abs
    return os.path.join(base, "verification-report.md"), os.path.join(base, "revision-log.md")


def corrections(report_text):
    """[(id, row text, [pages it names])] of the report's Corrections table, in order."""
    out = []
    for cid, rest in CORRECTION_ROW.findall(status.section(report_text, "Corrections")):
        cells = [c.strip() for c in re.split(r"(?<!\\)\|", rest)]
        named = PAGE_PATH.findall(cells[0] if cells else "") or PAGE_PATH.findall(rest)
        pages = []
        for p in named:
            p = coverage.strip_dot(p.strip("`"))  # only a leading "./": `.github/x.md` keeps its dot (L16a)
            if p not in pages and not p.startswith("verification-"):
                pages.append(p)
        out.append((cid, rest, pages))
    return out


def log_section(log_text, fingerprint):
    """The part of the log written for this report: from the `Applied from ...` line naming its fingerprint to the
    next `Applied from` line. None when there is no such line."""
    if not fingerprint:
        return None
    starts = [m for m in SECTION_START.finditer(log_text or "")]
    for index, match in enumerate(starts):
        if fingerprint in match.group(0):
            end = starts[index + 1].start() if index + 1 < len(starts) else len(log_text)
            return log_text[match.start():end]
    return None


def rows_for(section_text, cid):
    """Lines of the section that name this correction id."""
    pattern = re.compile(r"(?<![\w-])%s(?![\w-])" % re.escape(cid))
    return [line for line in (section_text or "").splitlines() if pattern.search(line)]


def old_wordings(section_text):
    """[(id or '', quoted sentence)] from every "Old wording" column of the section's tables."""
    found, column = [], None
    for line in (section_text or "").splitlines():
        if not line.lstrip().startswith("|"):
            column = None
            continue
        cells = [c.strip() for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]
        if column is None:
            heads = [c.lower() for c in cells]
            column = next((i for i, h in enumerate(heads) if "old wording" in h), None)
            continue
        if all(set(c) <= set("-: ") for c in cells) or column >= len(cells):
            continue
        cid = (re.search(r"\bV-\d+\b", cells[0]) or [""])[0] if cells else ""
        for match in QUOTE.finditer(cells[column]):
            found.append((cid, (match.group(1) or match.group(2)).strip()))
    return found


def pages_text(analysis_abs, comp):
    """{page: text} of the pages a reader sees: no records, no ledger; with a component, its own folders only."""
    docs = coverage.load_docs(analysis_abs)
    prefixes = ("lld/%s/" % comp, "lld/api/%s/" % comp) if comp else None
    return {d: t for d, t in docs.items()
            if d not in coverage.RECORD_DOCS and not d.startswith("ledger/") and (prefixes is None or d.startswith(prefixes))}


def occurrences(pages, sentence):
    """['page:line'] where the sentence still stands (whitespace ignored)."""
    want = " ".join(sentence.split())
    hits = []
    for doc, text in sorted(pages.items()):
        found = False
        for number, line in enumerate(text.splitlines(), 1):
            if want in " ".join(line.split()):
                hits.append("%s:%d" % (doc, number))
                found = True
        if not found and want in " ".join(text.split()):
            hits.append("%s (across lines)" % doc)
    return hits


def changed_pages(report_text, facts, analysis_abs, comp):
    """The set of pages changed since the report, from its page table; None when the report has no usable table."""
    table = status.recorded_pages(report_text)
    if not table:
        return None
    scope = "component:" + comp if comp else "whole"
    if table.pop("(scope)", None) != scope or table.pop("(fingerprint)", None) != facts.get("fingerprint"):
        return None
    now = status.page_fingerprints(analysis_abs, comp)
    return {p for p in set(table) | set(now) if table.get(p) != now.get(p)}


def needs_revision(facts, current):
    """The queue's rule (any verdict but PASS, or a PASS listing a major), unless status.py already trusts the report."""
    if not facts or not (facts["verdict"] in ("FAIL", "PASS AFTER CORRECTIONS") or (facts["verdict"] == "PASS" and facts["majors"])):
        return False
    return status.trusted(facts, current)[0] != "ok"


def check(analysis_abs, comp=None):
    """None when no revision is due; else {"facts", "fingerprint", "findings": [str]} (findings empty when answered)."""
    report_path, log_path = paths(analysis_abs, comp)
    facts = status.report_facts(report_path)
    current = status.fingerprint(analysis_abs, comp)
    if not needs_revision(facts, current):
        return None
    report = status.read(report_path) or ""
    log = status.read(log_path) or ""
    fp = facts["fingerprint"]
    findings = []
    section = log_section(log, fp)
    items = corrections(report)
    log_rel = os.path.relpath(log_path, analysis_abs).replace(os.sep, "/")
    if section is None:
        findings.append("%s has no section for this report: start it with the line `Applied from verification-report.md, "
                        "fingerprint %s`" % (log_rel, fp or "<the report records none: verify again>"))
    else:
        missing = [cid for cid, _row, _pages in items if not rows_for(section, cid)]
        for cid in missing:
            findings.append("%s is not answered in this report's section of %s: what you changed, or why no page needs to change"
                            % (cid, log_rel))
        pages = pages_text(analysis_abs, comp)
        for cid, sentence in old_wordings(section):
            hits = occurrences(pages, sentence)
            if hits:
                findings.append("%sthe old wording \"%s\" still stands on %s: a correction covers every occurrence"
                                % (cid + ": " if cid else "", sentence[:80], ", ".join(hits[:12])))
        if fp and fp == current:
            claimed = [cid for cid, _row, _pages in items
                       if rows_for(section, cid) and not all(NO_CHANGE.search(r) for r in rows_for(section, cid))]
            if claimed:
                findings.append("no page changed since the report (fingerprint %s), yet the log says %s changed a page: "
                                "apply it, or write why no page needs to change" % (fp, ", ".join(claimed)))
    return {"facts": facts, "fingerprint": fp, "findings": findings, "log": log_rel}


def open_corrections(analysis_abs, comp=None):
    """None without a report that records a fingerprint; else {"report", "fingerprint", "changed", "items"} where items
    is [{"id", "pages", "changed", "row"}] for every correction with no row in this report's section of the log
    (a row saying `carried forward` does not count for a page the update changed)."""
    report_path, log_path = paths(analysis_abs, comp)
    facts = status.report_facts(report_path)
    if not facts or not facts["fingerprint"]:
        return None
    report = status.read(report_path) or ""
    section = log_section(status.read(log_path) or "", facts["fingerprint"]) or ""
    changed = changed_pages(report, facts, analysis_abs, comp)
    any_change = facts["fingerprint"] != status.fingerprint(analysis_abs, comp)
    items = []
    for cid, row, pages in corrections(report):
        hit = (any_change if changed is None else bool(set(pages) & changed)) if pages else any_change
        rows = rows_for(section, cid)
        answered = rows and not (hit and all(CARRIED.search(r) for r in rows))
        if not answered:
            items.append({"id": cid, "pages": pages, "changed": hit, "row": row})
    return {"report": os.path.relpath(report_path, analysis_abs).replace(os.sep, "/"), "fingerprint": facts["fingerprint"],
            "changed": changed, "items": items}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--repo", default=".")
    parser.add_argument("--analysis", default="codebase-analysis")
    parser.add_argument("--component", default=None)
    parser.add_argument("--open", action="store_true", help="list the corrections of the report with no row in the log")
    args = parser.parse_args()
    repo = os.path.abspath(args.repo)
    analysis = args.analysis.replace("\\", "/").strip("/")
    if os.path.isabs(args.analysis) or ".." in analysis.split("/") or analysis in ("", "."):
        inventory.fail("--analysis must be a folder inside the repository, given relative to it")
    analysis_abs = os.path.join(repo, analysis)
    if not os.path.isdir(analysis_abs):
        inventory.fail("analysis folder not found: " + analysis)
    if args.component and not re.match(r"^[A-Za-z0-9][A-Za-z0-9_.-]*$", args.component):
        inventory.fail("bad component name")
    if args.open:
        result = open_corrections(analysis_abs, args.component)
        if result is None:
            print("no verification report with a fingerprint: nothing open")
            return
        print("%d open corrections of %s (fingerprint %s)%s" % (
            len(result["items"]), result["report"], result["fingerprint"],
            "" if result["changed"] is not None else "; the report has no page table, so every page counts as changed once any page did"))
        for item in result["items"]:
            print("  %s %s%s" % (item["id"], ", ".join(item["pages"]) or "(no page named)",
                                 " (changed since the report)" if item["changed"] else ""))
        return
    result = check(analysis_abs, args.component)
    if result is None:
        print("no revision due: no report, or its verdict asks for none, or status.py trusts it")
        return
    if not result["findings"]:
        print("revision answered: every correction of the report has a row in %s" % result["log"])
        return
    print("%d findings" % len(result["findings"]))
    for f in result["findings"]:
        print("  - " + f)
    sys.exit(1)


if __name__ == "__main__":
    main()
