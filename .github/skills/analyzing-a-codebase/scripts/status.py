#!/usr/bin/env python3
"""Trust status of a codebase analysis: can another skill rely on it?

Works the status out from evidence on disk, never from a status someone typed:

  - the verification report's verdict (`verification-report.md`), its `major` corrections, and its
    re-check line ("After corrections: ... X of Y confirmed") when it has one
  - the analysis fingerprint the report recorded, compared with the pages now (any page changed
    since the verification makes the status STALE until the changed parts are verified)
  - the coverage gate, run now without writing anything (`coverage.py --report -`)
  - whether the code changed since the baseline (`ledger/baseline.json`, `delta.py`)
  - delta updates applied after the report (`delta-log.md`): their rewritten cards are unverified
  - per component (once discover.py wrote components.json): `ledger/components/NAME/verification-report.md`

  python3 -I <skill>/scripts/status.py --repo . --analysis codebase-analysis --check
  python3 -I <skill>/scripts/status.py --repo . --analysis codebase-analysis --write
  python3 -I <skill>/scripts/status.py --repo . --analysis codebase-analysis --fingerprint [--component NAME]

--check prints the status and its reasons and exits:
  0   VERIFIED: verified and current; rely on it
  10  STALE: verified, but out of date (the stale files and components are listed); refresh it first
  20  not verified (DRAFT, COMPONENTS_VERIFIED, or a failed or missing verification); do not rely on it
--write does the same work, writes `<analysis>/status.json`, and exits 0.
--fingerprint prints the fingerprint of the pages (or of one component's pages); the verifier
records it in its report's header as `| Analysis fingerprint | <value> |`.
--report-lint [REPORT] checks a verification report's own arithmetic and format (verdict counts, scores,
the Corrections table, citations inside it, carried results, the sample size) and exits 0 clean or 30 with
findings. Both lint and status require the measured evidence used to accept a positive verdict.

Read-only on the repository; --check writes nothing at all. Standard library only.
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import os
import re
import subprocess
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import inventory  # noqa: E402
import coverage  # noqa: E402
import components  # noqa: E402
import delta  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
# Report texts are untrusted (a session wrote them): every expression that reads one has no two quantifiers that can
# share the same characters, and is bounded, so a hostile line cannot make a match take more than linear time
# (security audit 1.12.0, M2: a "Re-check of" row padded with 13 KB of spaces took 20 minutes). The queue
# (bible_queue.py) must use these same expressions; tests/test_analysis_status.py times them.
# The Verdict cell must hold exactly one verdict and nothing else (not the template's "PASS / ... / FAIL").
VERDICT = re.compile(r"^\|[ \t]*Verdict[ \t]*\|[ \t]*(?:\*+[ \t]*)?(PASS AFTER CORRECTIONS|PASS|FAIL)[ \t]*(?:\*+[ \t]*)?\|[ \t]*$",
                     re.M | re.I)
VERDICT_ROW = re.compile(r"^\|[ \t]*Verdict[ \t]*\|", re.M | re.I)
REPORT_DATE = re.compile(r"^\|[ \t]*Date[ \t]*\|[ \t]*(\d{4}-\d{2}-\d{2}(?:[T ][\d:]{1,12})?)", re.M)
FINGERPRINT_ROW = re.compile(r"^\|[ \t]*Analysis fingerprint[ \t]*\|[ \t]*`?([0-9a-f]{16})`?", re.M | re.I)
# A component re-check may leave a correction only the coordinator can apply (components.md, the ledger) for the
# assembly: "..., X of Y confirmed, Z deferred to the assembly" (live Copilot run, 1 Dec 2026, L12). Bounded.
DEFERRED_LINE = re.compile(r"After corrections:[^\n]{0,300}?confirmed[ \t,;]{0,5}(?:and[ \t]{1,5})?(\d{1,6})[ \t]{1,10}"
                           r"deferred to the assembly", re.I)


def deferred_count(visible: str) -> int:
    match = DEFERRED_LINE.search(visible)
    return int(match.group(1)) if match else 0


def component_report(path) -> bool:
    return bool(path) and "/ledger/components/" in str(path).replace(os.sep, "/")


RECHECK_LINE = re.compile(r"After corrections:[^\n]{0,300}?\b(\d{1,6})[ \t]{1,10}of[ \t]{1,10}(\d{1,6})[ \t]{1,10}confirmed", re.I)
ACCURACY_ROW = re.compile(r"^\|[ \t]*Accuracy[^|\n]{0,200}\|[ \t]*(\d{1,3}(?:\.\d{1,6})?)[ \t]*%", re.M | re.I)
RECHECK_MIN_ACCURACY = 95.0  # a re-check judges a bounded list: only after a round as accurate as a PASS needs
REPORT_FILE = re.compile(r"^verification-report[\w.-]*\.md$")
# The earlier report's file name, backticked or plain; a backticked name may carry a short note after it, such as
# "(PASS AFTER CORRECTIONS, accuracy 100.0%)" (live Copilot run, 1 Dec 2026). Every quantifier stays bounded (M2).
RECHECK_OF_ROW = re.compile(r"^\|[ \t]*Re-check of[ \t]*\|[ \t]*(?:`([^`|\n]{1,200})`[^|\n]{0,200}?|([^|`\s][^|`\n]{0,200}?))"
                            r"[ \t]*\|[ \t]*$", re.M | re.I)


def recheck_of_name(match) -> str:
    return (match.group(1) or match.group(2) or "").strip()
# A report larger than this, or with a longer line, is not read at all: its verdict is UNREADABLE.
MAX_REPORT_CHARS = 4 * 1024 * 1024
MAX_REPORT_LINE = 100000
PAGE_ROW = re.compile(r"^\|\s*`?([^|`]+?)`?\s*\|\s*`?([0-9a-f]{12})`?\s*\|\s*$", re.M)
CITES_LINE = delta.RECORD
# Lines that change on every regeneration without changing any claim (knowledge.py's time stamps).
VOLATILE_LINE = re.compile(r'^\s*"generated":\s*"[^"]*",?\s*$|^Generated by `knowledge\.py` on ')
# Left out of the fingerprint: root bookkeeping and downstream review records, and the ledger. A page
# deeper down with the same name (a module page for progress.py) is fingerprinted like any other page.
ROOT_EXCLUDED = {"revision-log.md", "run-notes.md", "progress.md", "delta-log.md", "CHANGELOG.md", "components.md",
                 "components.json", "status.json", ".gitattributes"} | coverage.SHORTCOMINGS_DOCS
EXIT = {"VERIFIED": 0, "STALE": 10}
LINT_EXIT = 30
CARRIED_WORDS = re.compile(r"\bcarried\b|from my notes|not re-opened", re.I)


def read(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as handle:
            return handle.read()
    except OSError:
        return None


def oversized(text):
    """Why a report is too large to read safely, or None."""
    if len(text) > MAX_REPORT_CHARS:
        return "the report is over %d MB" % (MAX_REPORT_CHARS // (1024 * 1024))
    if any(len(line) > MAX_REPORT_LINE for line in text.split("\n")):
        return "the report has a line over %d characters" % MAX_REPORT_LINE
    return None


REPORT_FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
REPORT_INDENT = re.compile(r"^(?: {4}| {0,3}\t)")


def hide(text, keep_lines=False):
    """Remove Markdown code and closed HTML comments before reading report fields."""
    lines = []
    fence = ""
    # An open comment with a known terminator takes precedence over a fence on a later
    # line. An unclosed comment stays visible so a second verdict still causes refusal.
    comment_end = 0
    comments_exhausted = False
    offset = 0
    for line in text.splitlines(keepends=True):
        start = offset
        offset += len(line)
        hidden = False
        if start >= comment_end:
            block = REPORT_FENCE.match(line.rstrip("\r\n"))
            if fence:
                hidden = True
                if block and block[1].startswith(fence) and not block[2].strip():
                    fence = ""
            elif block:
                fence = block[1]
                hidden = True
            elif REPORT_INDENT.match(line):
                hidden = True
        if hidden:
            if keep_lines and line.endswith("\n"):
                lines.append("\n")
            continue
        i = max(0, comment_end - start)
        while not comments_exhausted and i < len(line):
            marker = line.find("<!--", i)
            if marker < 0:
                break
            end = text.find("-->", start + marker + 4)
            if end < 0:
                # No following comment can close. Keep processing Markdown code.
                comments_exhausted = True
                break
            comment_end = end + 3
            i = comment_end - start
        lines.append(line)
    visible = "".join(lines)
    # The regex starts only at candidates that have a terminator, so an unclosed tail
    # cannot cause quadratic rescanning at each subsequent "<!--".
    last_close = visible.rfind("-->")
    if last_close < 0:
        return visible
    body, tail = visible[:last_close + 3], visible[last_close + 3:]
    return re.sub(r"<!--.*?-->", lambda m: "\n" * m[0].count("\n") if keep_lines else "",
                  body, flags=re.S) + tail


WEIGHT_MARKS = "*_` \t"


def weight_of(cell):
    """A Weight cell as a word: `**major**`, `` `Major` ``, `_minor_` -> major, minor (code audit 1.12.0, H3)."""
    return (cell or "").strip(WEIGHT_MARKS).lower()


def correction_weights(corrections):
    """{"major": n, "minor": n} over the rows of a Corrections section: a row counts once, by the first of its cells
    that is a weight in any Markdown emphasis. The trust rule, the lint and the queue count majors this way."""
    counts = {"major": 0, "minor": 0}
    for line in (corrections or "").split("\n"):
        if not line.lstrip().startswith("|"):
            continue
        for cell in re.split(r"(?<!\\)\|", line.strip().strip("|")):
            word = weight_of(cell)
            if word in counts:
                counts[word] += 1
                break
    return counts


def fingerprint(analysis_abs, component=None):
    """16 hex characters over every file of the analysis, the knowledge graph included (`<!-- cites -->`
    lines and knowledge.py's time stamps left out), except the bookkeeping at the root (ROOT_EXCLUDED,
    verification-*) and ledger/. With a component: its pages only (lld/NAME/ and lld/api/NAME/)."""
    digest = hashlib.sha256()
    for rel, body in page_bodies(analysis_abs, component):
        digest.update(rel.encode("utf-8", "surrogateescape") + b"\0" + body.encode("utf-8", "replace") + b"\0")
    return digest.hexdigest()[:16]


def page_fingerprints(analysis_abs, component=None):
    """{page: 12 hex characters} over the same pages and by the same rule as fingerprint(): the table a verifier
    records, so a re-check can find every page changed since, without source control."""
    return {rel: hashlib.sha256(body.encode("utf-8", "replace")).hexdigest()[:12] for rel, body in page_bodies(analysis_abs, component)}


def page_bodies(analysis_abs, component=None):
    """(page, text without cites lines and time stamps) of every fingerprinted page, in a fixed order."""
    prefixes = ("lld/%s/" % component, "lld/api/%s/" % component) if component else None
    scope_path = {".": {"lld"}, "lld": {"api", component}, "lld/api": {component}} if component else {}
    for root, dirs, names in os.walk(analysis_abs):
        if scope_path:
            directory = os.path.relpath(root, analysis_abs).replace(os.sep, "/")
            if directory in scope_path:
                dirs[:] = [d for d in dirs if d in scope_path[directory]]
        dirs[:] = sorted(d for d in dirs if not os.path.islink(os.path.join(root, d)))
        for name in sorted(names):
            full = os.path.join(root, name)
            rel = os.path.relpath(full, analysis_abs).replace(os.sep, "/")
            if os.path.islink(full) or name == ".DS_Store":
                continue
            if prefixes:
                if not rel.startswith(prefixes):
                    continue
            elif rel.startswith("ledger/") or rel in ROOT_EXCLUDED or ("/" not in rel and name.startswith("verification-")):
                continue
            text = inventory.read_text(full)
            if text is None:
                continue
            body = "\n".join(l.rstrip() for l in text.splitlines()
                             if not CITES_LINE.match(l.strip()) and not VOLATILE_LINE.match(l)).strip()
            yield rel, body


def recorded_pages(report_text):
    """{page: hash} from a report's "## Page fingerprints" table (the (fingerprint) and (scope) rows included), or
    None when it has none."""
    table = section(report_text or "", "Page fingerprints")
    rows = dict(PAGE_ROW.findall(table)) if table else {}
    rows.update({"(%s)" % k: v for k, v in re.findall(r"^\|\s*\((fingerprint|scope)\)\s*\|\s*`?([^|`]+?)`?\s*\|\s*$", table, re.M)})
    return {k.strip(): v.strip() for k, v in rows.items() if k.strip().lower() != "page"} or None


def safe_report(analysis_abs, name):
    """The path of a report inside the analysis folder (its root or ledger/components/<name>/), or None."""
    clean = name.replace("\\", "/")
    if (os.path.isabs(name) or clean.startswith("/") or ":" in clean or ".." in clean.split("/") or not clean.endswith(".md")
            or ("/" in clean and not clean.startswith("ledger/components/"))):
        return None
    full = os.path.realpath(os.path.join(analysis_abs, clean))
    root = os.path.realpath(analysis_abs)
    return full if os.path.commonpath([full, root]) == root and os.path.isfile(full) else None


def base_accuracy(report_path, depth=0):
    """The lowest accuracy of the full round a re-check report builds on: its "Re-check of" row is followed (through
    earlier re-checks) to a report without one. Read there, not from the figures the re-check repeats (independent
    review: a row typed at 100% above the real one passed the bar). None when the chain is broken."""
    text = read(report_path)
    if text is None or depth > 20 or oversized(text):
        return None
    visible = hide(text)
    if len(VERDICT.findall(visible)) != 1 or len(VERDICT_ROW.findall(visible)) != 1:
        return None  # only a real report (one verdict) can be a round
    found = [float(v) for v in ACCURACY_ROW.findall(section(visible, "Scores"))]
    own = min(found) if found else None
    base = RECHECK_OF_ROW.search(visible)
    if base and RECHECK_LINE.search(visible):
        name = recheck_of_name(base)
        nxt = safe_report(os.path.dirname(report_path), name) if REPORT_FILE.match(os.path.basename(name)) else None
        older = base_accuracy(nxt, depth + 1) if nxt else None
        if older is None:
            return None  # a broken chain proves nothing
        return min(older, own) if own is not None else older  # never higher than any round on the way (third review)
    return own


def report_facts(path):
    """{verdict, date, majors, fingerprint, recheck} of a verification report, or None when there is none."""
    text = read(path)
    if text is None:
        return None
    too_big = oversized(text)
    if too_big:
        return {"accuracy": None, "noted": 0, "chained": False, "date": "", "majors": 0, "fingerprint": None,
                "recheck": None, "report": path, "verdict": "UNREADABLE (%s)" % too_big}
    visible = hide(text)  # a verdict inside a comment or a code block does not count
    verdicts = VERDICT.findall(visible)
    verdict = verdicts[0] if len(verdicts) == 1 and len(VERDICT_ROW.findall(visible)) == 1 else None
    date = REPORT_DATE.search(text)
    corrections = section(text, "Corrections")
    majors = correction_weights(corrections)["major"]  # counted in the raw text, as the queue does
    printed = FINGERPRINT_ROW.search(visible)
    recheck = RECHECK_LINE.search(visible)
    accuracy = base_accuracy(path)  # the lowest Accuracy of this report and of every round its Re-check of row leads to
    chained = bool(RECHECK_OF_ROW.search(visible))
    noted = sum(1 for line in section(visible, "Noticed outside the re-check").splitlines()
                if line.lstrip().startswith("|") and not re.match(r"^\|\s*(#|-{3}|none\s*\|)", line.strip(), re.I))
    return {"accuracy": accuracy, "noted": noted, "chained": chained, "verdict": verdict.upper() if verdict else "UNREADABLE (the report needs exactly one Verdict row, holding one verdict)", "date": date.group(1) if date else "", "majors": majors,
            "fingerprint": printed.group(1) if printed else None,
            "recheck": (int(recheck.group(1)), int(recheck.group(2))) if recheck else None, "report": path,
            "deferred": deferred_count(visible) if component_report(path) else 0}


def section(text, title):
    match = re.search(r"^##\s+%s\s*$" % re.escape(title), text, re.M)
    if not match:
        return ""
    rest = text[match.end():]
    nxt = re.search(r"^##\s", rest, re.M)
    return rest[:nxt.start()] if nxt else rest


def verdict_rejection(facts):
    """Return why a report's verdict cannot be accepted, before comparing page fingerprints."""
    if facts is None:
        return "no verification report"
    verdict = facts["verdict"]
    recheck = facts["recheck"]
    deferred = facts.get("deferred", 0) if component_report(facts.get("report")) else 0
    if recheck and deferred and recheck[0] + deferred <= recheck[1]:
        recheck = (recheck[0] + deferred, recheck[1])  # deferred to the assembly counts as answered, in component scope only
    if verdict not in ("PASS", "PASS AFTER CORRECTIONS"):
        return "verdict %s" % verdict
    if recheck and recheck[0] > recheck[1]:
        return "invalid re-check count: %d confirmed exceeds %d flagged" % recheck
    if facts["majors"] and not (recheck and recheck[0] == recheck[1]):
        return "verdict %s with %d major corrections not re-checked: verify the corrected parts again" % (verdict, facts["majors"])
    if recheck and (recheck[1] == 0 or recheck[0] < recheck[1]):
        if verdict != "PASS" or facts["majors"] or recheck[1] == 0 or facts.get("chained") or facts.get("noted"):
            return "after corrections only %d of %d flagged statements confirmed: correct and re-check the rest" % recheck
    if verdict == "PASS AFTER CORRECTIONS" and not recheck:
        return "verdict PASS AFTER CORRECTIONS: apply the corrections, then have them re-checked"
    if recheck and (facts.get("accuracy") is None or facts["accuracy"] < RECHECK_MIN_ACCURACY):
        given = ("%.1f%%" % facts["accuracy"] if facts.get("accuracy") is not None else
                 "none: its `Re-check of` row does not lead to a verification report in this folder" if facts.get("chained")
                 else "none in its Scores")
        return ("a re-check counts only after a round with accuracy of at least %.0f%% (the lowest on its chain: %s): "
                "verify in full" % (RECHECK_MIN_ACCURACY, given))
    return None


def trusted(facts, current):
    """('ok'|'stale'|'no', reason) for one verification report against the pages' fingerprint now."""
    rejection = verdict_rejection(facts)
    if rejection is not None:
        return "no", rejection
    verdict = facts["verdict"]
    open_items = ""
    if facts["recheck"] and facts.get("deferred") and component_report(facts.get("report")):
        open_items = "; %d of %d earlier corrections confirmed, %d deferred to the assembly" % (
            facts["recheck"] + (facts["deferred"],))
    elif facts["recheck"] and facts["recheck"][0] < facts["recheck"][1]:
        # The verdict rule only allows an incomplete re-check on a full PASS with minor corrections.
        open_items = "; %d of %d earlier corrections confirmed, the rest re-listed as minor corrections" % facts["recheck"]
    if not facts["fingerprint"]:
        return "no", "the report records no analysis fingerprint (`| Analysis fingerprint | ... |`): verify again with this version"
    if facts["fingerprint"] != current:
        return "stale", "pages changed since the verification (fingerprint %s then, %s now): verify the changed parts" % (facts["fingerprint"], current)
    recheck = ", after corrections %d of %d confirmed" % facts["recheck"] if facts["recheck"] else ""
    noted = "; %d minor item(s) noted outside the re-check, for the next full verification" % facts["noted"] if facts.get("noted") else ""
    if facts["recheck"] and not facts.get("chained"):
        noted += ("; judged as a full round: it names no earlier round (no `Re-check of` row)" if verdict == "PASS" else
                  "; the re-check names no earlier round (no `Re-check of` row): judged by its own Accuracy rows")
    return "ok", "verdict %s%s; the pages are the ones verified (fingerprint %s)%s%s" % (verdict, recheck if not open_items else "",
                                                                                     current, open_items, noted)


def deltas_after(analysis_abs, when):
    """Rows of delta-log.md applied after the report date (a later day, or a later time when the report gives one)."""
    text = read(os.path.join(analysis_abs, "delta-log.md")) or ""
    if not when:
        return []
    rows = re.findall(r"^\|\s*(\d{4}-\d{2}-\d{2}T[\d:]+)\s*\|", text, re.M)
    if "T" not in when and " " not in when:
        return []  # a report with a date only: the fingerprint, not the day, says whether a delta changed the pages
    return [r for r in rows if r > when.replace(" ", "T")]


# ---------- provenance (enterprise audit 1.12.0: status.json said nothing of which repository, commit, toolkit or
# models it describes). Read from files only: Git's own files are read as text, Git is never run. ----------

HEX_ID = re.compile(r"^[0-9a-f]{40}(?:[0-9a-f]{24})?$")
VERSION_TEXT = re.compile(r"^\d{1,4}\.\d{1,4}\.\d{1,6}[\w.+-]{0,20}$")
PLAIN_NAME = re.compile(r"^[\w.-]{1,100}(?:/[\w.-]{1,100}){0,3}$")


def read_small(path, limit=1 << 20):
    try:
        if os.path.islink(path) or os.path.getsize(path) > limit:
            return None
        with open(path, encoding="utf-8", errors="replace") as handle:
            return handle.read()
    except OSError:
        return None


def git_dirs(repo):
    """(git folder, common folder) of the repository, from its .git folder or a worktree's .git file, or (None, None)."""
    dot = os.path.join(repo, ".git")
    if os.path.isdir(dot) and not os.path.islink(dot):
        return dot, dot
    pointer = read_small(dot, 4096) if os.path.isfile(dot) else None
    match = re.match(r"gitdir:[ \t]*(.+)", (pointer or "").strip())
    if not match:
        return None, None
    gitdir = os.path.normpath(os.path.join(repo, match.group(1).strip()))
    common = (read_small(os.path.join(gitdir, "commondir"), 4096) or "").strip()
    return gitdir, os.path.normpath(os.path.join(gitdir, common)) if common else gitdir


def git_head(repo):
    """{"commit", "branch"} of the checked-out commit, read from .git/HEAD and the refs; values None when unknown."""
    gitdir, common = git_dirs(repo)
    if not gitdir:
        return {"commit": None, "branch": None}
    head = (read_small(os.path.join(gitdir, "HEAD"), 4096) or "").strip()
    if HEX_ID.match(head):
        return {"commit": head, "branch": None}
    match = re.match(r"ref:[ \t]*(refs/[\w./-]{1,200})$", head)
    if not match or ".." in match.group(1):
        return {"commit": None, "branch": None}
    ref = match.group(1)
    branch = ref[len("refs/heads/"):] if ref.startswith("refs/heads/") else None
    for folder in (gitdir, common):
        value = (read_small(os.path.join(folder, *ref.split("/")), 4096) or "").strip()
        if HEX_ID.match(value):
            return {"commit": value, "branch": branch}
    for line in (read_small(os.path.join(common, "packed-refs"), 64 << 20) or "").split("\n"):
        parts = line.strip().split(" ")
        if len(parts) == 2 and parts[1] == ref and HEX_ID.match(parts[0]):
            return {"commit": parts[0], "branch": branch}
    return {"commit": None, "branch": branch}


def git_remote(repo):
    """"owner/name" of the remote called origin (or the only remote) in .git/config, without host or credentials."""
    _gitdir, common = git_dirs(repo)
    text = read_small(os.path.join(common, "config")) if common else None
    if not text:
        return None
    remotes, current = {}, None
    for line in text.split("\n"):
        line = line.strip()
        section = re.match(r'^\[remote[ \t]+"([^"]{1,100})"\]$', line)
        if section:
            current = section.group(1)
        elif line.startswith("["):
            current = None
        elif current:
            match = re.match(r"^url[ \t]*=[ \t]*(\S{1,500})$", line)
            if match:
                remotes[current] = match.group(1)
    url = remotes.get("origin") or (next(iter(remotes.values())) if len(remotes) == 1 else None)
    if not url:
        return None
    path = re.sub(r"^[a-z][a-z0-9+.-]*://[^/]*", "", url, flags=re.I)  # scheme, credentials and host
    path = path.split(":", 1)[1] if ":" in path and "/" not in path.split(":", 1)[0] else path  # git@host:owner/name
    parts = [p for p in path.split("/") if p][-2:]
    name = "/".join(parts)
    name = name[:-4] if name.endswith(".git") else name
    return name if PLAIN_NAME.match(name or "") else None


def toolkit_version():
    """The installed toolkit's version (.migration-toolkit-version beside the skills, or the package's VERSION)."""
    skills_root = os.path.dirname(os.path.dirname(HERE))
    for path in (os.path.join(skills_root, ".migration-toolkit-version"), os.path.join(os.path.dirname(skills_root), "VERSION")):
        value = (read_small(path, 256) or "").strip()
        if VERSION_TEXT.match(value):
            return value
    return None


def header_cell(text, label):
    """The value of a `| label | value |` row in a report or front page, as one plain line (at most 200 characters)."""
    for line in (text or "").split("\n")[:400]:
        cells = [c.strip() for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))] if line.lstrip().startswith("|") else []
        if len(cells) >= 2 and cells[0].strip("*_ ").lower() == label.lower():
            value = re.sub(r"[\x00-\x1f\x7f\u0085\u2028\u2029]", " ", cells[1]).strip()
            return (value[:197] + "...") if len(value) > 200 else (value or None)
    return None


def provenance(repo, analysis_abs, current, whole, baseline):
    """Where a status comes from: the repository (its folder and Git remote), the commit, the baseline, the toolkit
    version, the analysis fingerprint, and the models the report and the front page name. A value not stated
    anywhere is null; nothing here is trusted for the status itself."""
    report_text = read(os.path.join(analysis_abs, "verification-report.md")) or ""
    if oversized(report_text):
        report_text = ""
    readme = read_small(os.path.join(analysis_abs, "README.md")) or ""
    head = git_head(repo)
    base = baseline or {}
    return {"repository": os.path.basename(os.path.abspath(repo)), "remote": git_remote(repo),
            "commit": head["commit"], "branch": head["branch"],
            "baseline": {"recorded": base.get("recorded") or None, "label": base.get("label") or None,
                         "commit": base.get("commit") if HEX_ID.match(str(base.get("commit") or "")) else None},
            "toolkit_version": toolkit_version(), "analysis_fingerprint": current,
            "verified_fingerprint": whole["fingerprint"] if whole else None,
            "verifier_model": header_cell(report_text, "Verified with"),
            "author_model": header_cell(readme, "Produced with") or header_cell(report_text, "Analysis produced with")}


def evaluate(repo, analysis, depth, excludes):
    analysis_abs = os.path.join(repo, analysis)
    catalog = components.load_catalog(repo, analysis_abs)
    whole = report_facts(os.path.join(analysis_abs, "verification-report.md"))
    current = fingerprint(analysis_abs)
    whole_state, whole_why = trust_with_evidence(whole, current)
    whole_ok = whole_state != "no"
    reasons, notes = [whole_why], []

    rows = components.rows_of(catalog) if catalog and not catalog.get("proposed") else []
    comp_status = {}
    for name, _paths in rows:
        facts = report_facts(os.path.join(analysis_abs, "ledger", "components", name, "verification-report.md"))
        state, why = trust_with_evidence(facts, fingerprint(analysis_abs, name))
        comp_status[name] = {"state": {"ok": "VERIFIED", "stale": "STALE"}.get(state, "UNVERIFIED" if facts is None else "NOT_VERIFIED"),
                             "verdict": facts["verdict"] if facts else "none", "why": why}

    drift = {"changed_files": 0, "files": [], "components": []}
    baseline_info = None
    base = None
    # A page that cannot be opened cannot be checked: the analysis is not trusted, and nothing reads it further
    # (code audit 1.12.0, L19: a mode-000 page gave a traceback here).
    unreadable = []
    coverage.load_docs(analysis_abs, unreadable)
    if unreadable:
        whole_ok = False
        reasons.append("; ".join(unreadable[:5]) + (" (and %d more)" % (len(unreadable) - 5) if len(unreadable) > 5 else "")
                       + ": the analysis cannot be checked; make the pages readable, then run again")
    work = None if unreadable else delta.pending_work(repo, analysis, excludes)
    base_path = os.path.join(analysis_abs, "ledger", "baseline.json")
    if work is not None:
        base = delta.load_baseline(base_path)
        baseline_info = {"recorded": base.get("recorded", ""), "files": len(base.get("files", {}))}
        old = {p: e["sha"] for p, e in base.get("files", {}).items()}
        new = {p: e["sha"] for p, e in work["now"].items()}
        changed = sorted(p for p in set(old) | set(new) if old.get(p) != new.get(p))
        comp_of = components.component_map([{"path": p} for p in changed], rows) if rows else {}
        drift = {"changed_files": len(changed), "files": changed[:50],
                 "components": sorted({comp_of[p] for p in changed if p in comp_of})}
        open_work = len(work["items"]) + len(work["markers"]) + len(work["behind_pages"])
        if open_work:
            drift["open_delta_work"] = open_work

    pending_components = set(drift["components"])
    pending_pages = set()
    if work is not None:
        pending_components.update(components.assign(item["path"], rows)[0] for item in work["items"])
        pending_pages.update(doc for doc, _path in work["behind_pages"])
        pending_pages.update(doc for doc, _line, _text in work["markers"])
    for name, component_result in comp_status.items():
        if component_result["state"] != "VERIFIED":
            continue
        prefixes = ("lld/%s/" % name, "lld/api/%s/" % name)
        if baseline_info is None:
            component_result.update(state="STALE", why="no source baseline to check whether this component is current")
        elif name in pending_components or any(doc.startswith(prefixes) for doc in pending_pages):
            component_result.update(state="STALE", why="source changed or delta work is open for this component: refresh and verify it")

    gate = "NOT RUN"
    if whole_ok:
        late = deltas_after(analysis_abs, whole["date"])
        if baseline_info is None:
            status = "STALE"
            reasons.append("no baseline: cannot tell whether the code changed since; record one with delta.py --init")
        elif drift["changed_files"] or drift.get("open_delta_work"):
            status = "STALE"
            what = "%d files changed since the baseline" % drift["changed_files"] if drift["changed_files"] else "delta work is still open"
            reasons.append("%s%s: %s" % (what, " (components: %s)" % ", ".join(drift["components"]) if drift["components"] else "",
                                         ", ".join(drift["files"][:10]) or "see ledger/delta.md"))
            reasons.append("refresh first: tracking-codebase-changes (or delta.py --apply and next.py), then verify the changed parts")
        elif work is not None and work["knowledge"]:
            status = "STALE"
            reasons.append("the knowledge graph needs a rebuild after delta: resume next.py and verify after rebuilding")
        else:
            # The code is the baseline's: the gate must pass on the pages as they are now.
            run = subprocess.run([sys.executable, "-I", os.path.join(HERE, "coverage.py"), "--repo", repo, "--analysis", analysis,
                                  "--depth", depth, "--report", "-"] + sum((["--exclude", e] for e in excludes), []),
                                 capture_output=True, text=True)
            gate = "PASS" if run.returncode == 0 else "GAPS"
            if run.returncode != 0:
                status = "DRAFT"
                reasons.append("the coverage gate does not pass now at depth %s: %s" % (
                    depth, "; ".join(l.strip("- ").strip() for l in run.stdout.splitlines() if l.startswith("  - "))[:300]))
            elif whole_state == "stale":
                status = "STALE"
            elif late:
                status = "STALE"
                reasons.append("%d delta updates applied after the report (%s): the cards they rewrote are unverified; verify them" % (len(late), late[-1]))
            else:
                status = "VERIFIED"
                reasons.append("coverage gate PASS at depth %s now; code matches the baseline of %s" % (depth, baseline_info["recorded"]))
    elif unreadable:
        status = "DRAFT"
    else:
        if rows and comp_status and all(c["state"] == "VERIFIED" for c in comp_status.values()):
            status = "COMPONENTS_VERIFIED"
            reasons.append("every component is verified; the whole analysis is not yet" + (
                ": run the assemble step, then verify the whole analysis" if whole is None else " (see the reason above)"))
        else:
            status = "DRAFT"
            if rows:
                done = sum(c["state"] == "VERIFIED" for c in comp_status.values())
                reasons.append("%d of %d components verified" % (done, len(comp_status)))
    # Schema 1 still: every earlier field is unchanged, "provenance" is added (a schema 1 reader ignores it).
    return {"schema": 1, "status": status, "gate": gate, "provenance": provenance(repo, analysis_abs, current, whole, base),
            "verification": {"verdict": whole["verdict"] if whole else "none", "date": whole["date"] if whole else "",
                             "major_corrections": whole["majors"] if whole else 0, "report": "verification-report.md" if whole else "",
                             "noted_outside_recheck": whole.get("noted", 0) if whole else 0},
            "baseline": baseline_info, "drift": drift, "components": comp_status,
            "reasons": reasons, "notes": notes, "checked": datetime.datetime.now().isoformat(timespec="seconds")}


def numbers(cell):
    return [float(n.replace(",", "")) for n in re.findall(r"\d[\d,]*(?:\.\d+)?", cell or "")]


def score_cell(scores, label):
    """The value cell of the Scores row whose first cell is `label`, or None."""
    for line in scores.splitlines():
        cells = [c.strip() for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]
        if len(cells) >= 2 and cells[0].lower() == label.lower():
            return cells[1]
    return None


def positive_verdict_evidence(visible, verdict):
    """Check that positive verdicts contain measurable source checks and agree with their scores."""
    if verdict not in ("PASS", "PASS AFTER CORRECTIONS"):
        return []
    scores = section(visible, "Scores")
    sample = numbers(score_cell(scores, "Citations in the analysis / checked"))[:2]
    counts = numbers(score_cell(scores, "Confirmed / Citation off / Overstated / Wrong / Unsupported"))[:5]
    card_cell = score_cell(scores, "Cards audited: Complete / Partial / Shallow / Wrong") or ""
    card_cell = re.sub(r"^\d[\d,]*\s*:\s*", "", card_cell)  # older reports prefix the declared total
    cards = numbers(card_cell)[:4]
    errors = []
    if (len(sample) != 2 or not 0 < sample[1] <= sample[0]
            or len(counts) != 5 or sum(counts) != sample[1]
            or not all(value.is_integer() for value in sample + counts)):
        errors.append("Scores: record a nonempty sample and matching citation verdict counts")
    else:
        minimum = 95 if verdict == "PASS" else 85
        if (counts[0] + counts[1]) * 100 < minimum * sample[1]:
            errors.append("Scores: %s requires at least %d%% measured accuracy" % (verdict, minimum))
    accuracy_cell = score_cell(scores, "Accuracy / citation quality") or ""
    written = re.match(r"\s*(\d{1,3}(?:\.\d{1,6})?)\s*%", accuracy_cell)
    if not written:
        errors.append("Scores: record the measured accuracy")
    elif not errors:
        measured = 100.0 * (counts[0] + counts[1]) / sample[1]
        if abs(float(written.group(1)) - measured) > 0.05 + 1e-9:
            errors.append("Scores: recorded accuracy disagrees with the measured counts")
    if not section(visible, "Everything checked").strip():
        errors.append("Everything checked: record the citations or ranges checked")
    gate = (score_cell(scores, "Coverage gate") or "").strip(" `*")
    if verdict == "PASS" and not re.match(r"^PASS\b(?!\s*(?:/|AFTER))", gate):
        errors.append("Scores: PASS requires a recorded coverage gate PASS")
    elif verdict == "PASS AFTER CORRECTIONS" and not re.match(r"^(?:PASS|GAPS)\b(?!\s*/)", gate):
        errors.append("Scores: record the coverage gate result")
    if len(cards) != 4 or not all(value.is_integer() for value in cards):
        errors.append("Scores: record Complete, Partial, Shallow and Wrong card counts")
    elif sum(cards):
        if verdict == "PASS" and (cards[0] * 100 < 80 * sum(cards) or any(cards[2:])):
            errors.append("Scores: PASS requires at least 80% complete cards and zero shallow or wrong cards")
        elif verdict == "PASS AFTER CORRECTIONS" and sum(cards[:2]) * 100 < 80 * sum(cards):
            errors.append("Scores: PASS AFTER CORRECTIONS requires at least 80% usable cards")
    elif not section(visible, "Depth findings").strip():
        errors.append("Depth findings: explain why there were no eligible cards to audit")
    if RECHECK_OF_ROW.search(visible) and not RECHECK_LINE.search(visible):
        errors.append("Re-check of: record how many earlier findings were confirmed")
    return errors


def trust_with_evidence(facts, current):
    state, reason = trusted(facts, current)
    if state == "no":
        return state, reason
    report = read(facts["report"]) or ""
    errors = positive_verdict_evidence(hide(report), facts["verdict"])
    if errors:
        return "no", "verification evidence incomplete or inconsistent: " + "; ".join(errors)
    return state, reason


def table_rows(block):
    """[(line number in block, cells)] of the first Markdown table in the block, header first, separator dropped."""
    rows = []
    for number, line in enumerate(block.splitlines(), 1):
        text = line.strip()
        if not text.startswith("|"):
            if rows:
                break
            continue
        inner = text[1:-1] if text.endswith("|") and not text.endswith("\\|") else text[1:]
        cells = [c.strip() for c in re.split(r"(?<!\\)\|", inner)]
        if all(set(c) <= set("-: ") for c in cells):
            continue
        rows.append((number, cells))
    return rows


def sample_floor(analysis_abs, report_path, level):
    """The rows the fixed rule draws from groups A, B and D of ledger/citations.tsv (group C only adds to it), or None."""
    tsv = os.path.join(os.path.dirname(report_path), "citations.tsv") if "/ledger/components/" in report_path.replace(os.sep, "/") \
        else os.path.join(analysis_abs, "ledger", "citations.tsv")
    text = read(tsv)
    if text is None or level not in ("quick", "standard", "full"):
        return None, 0
    rows = [line.split("\t") for line in text.splitlines()[1:] if line.strip()]
    chosen = 0
    for row in rows:
        try:
            index, doc, label = int(row[0]), row[1], (row[7] if len(row) > 7 else "")
        except (ValueError, IndexError):
            return None, len(rows)
        a = doc.startswith("hld/") or doc == "README.md"
        b = label in ("inferred", "assumed")
        if level == "full":
            chosen += 1
        elif level == "standard":
            chosen += a or b or index % 7 == 0
        else:
            chosen += ((a or b) and index % 2 == 0) or index % 20 == 0
    return chosen, len(rows)


def report_lint(analysis_abs, report_path):
    """(findings, notes) about a verification report's own arithmetic and format (hardening plan WI-9)."""
    text = read(report_path) or ""
    findings, notes = [], []
    if oversized(text):
        return ["%s: not read" % oversized(text)], notes
    visible = hide(text, keep_lines=True)  # line numbers stay those of the file
    verdicts = VERDICT.findall(visible)
    if len(verdicts) != 1 or len(VERDICT_ROW.findall(visible)) != 1:
        findings.append("record exactly one Verdict row with a recognized verdict")
    else:
        if not FINGERPRINT_ROW.search(visible):
            findings.append("record the analysis fingerprint in the report header")
        findings.extend(positive_verdict_evidence(visible, verdicts[0].upper()))
    scores = section(visible, "Scores")
    counts_cell = score_cell(scores, "Confirmed / Citation off / Overstated / Wrong / Unsupported")
    checked_cell = score_cell(scores, "Citations in the analysis / checked")
    counts = numbers(counts_cell)[:5] if counts_cell else []
    total_checked = numbers(checked_cell)[:2] if checked_cell else []
    checked = total_checked[1] if len(total_checked) == 2 else None
    if len(counts) == 5 and checked is not None and sum(counts) != checked:
        findings.append("Scores: Confirmed + Citation off + Overstated + Wrong + Unsupported = %d, but %d were checked"
                        % (sum(counts), checked))
    accuracy_cell = score_cell(scores, "Accuracy / citation quality")
    written = [float(v) for v in re.findall(r"(\d+(?:\.\d+)?)\s*%", accuracy_cell or "")][:2]
    if len(counts) == 5 and checked and len(written) == 2:
        for name, value, want in (("Accuracy", written[0], 100.0 * (counts[0] + counts[1]) / checked),
                                  ("Citation quality", written[1], 100.0 * counts[0] / checked)):
            if abs(value - want) > 0.05 + 1e-9:
                findings.append("Scores: %s is written %.1f%%; the counts give %.2f%% (%.1f%%)" % (name, value, want, want))
    elif scores and not (len(counts) == 5 and checked):
        notes.append("Scores: the verdict counts or the checked figure could not be read, so the scores were not recomputed")
    rows = table_rows(section(visible, "Corrections"))
    if rows:
        header = rows[0][1]
        weight = next((i for i, h in enumerate(header) if h.lower() == "weight"), None)
        for number, cells in rows[1:]:
            if len(cells) != len(header):
                findings.append("Corrections row %s has %d cells, the header %d: escape a | inside a cell as \\|"
                                % (cells[0] or number, len(cells), len(header)))
            elif weight is not None and weight_of(cells[weight]) not in ("major", "minor"):
                findings.append("Corrections row %s: Weight is %r, not major or minor" % (cells[0], cells[weight]))
    for number, line in enumerate(visible.splitlines(), 1):
        for match in coverage.CITATION_LIST.finditer(line):
            findings.append("line %d: a citation with several ranges (`%s:%s`): one citation per range" % (number, match.group(1), match.group(2)))
        for match in coverage.OPAQUE.finditer(re.sub(r"`[^`\n]*`", "", line)):
            findings.append("line %d: a claim number (%s): cite the page and line instead" % (number, match.group(0)))
    for title in ("Scores", "How the sample was selected"):
        for line in section(visible, title).splitlines():
            match = CARRIED_WORDS.search(line)
            if match:
                findings.append("%s: %r: every sampled row is judged in this round, with its lines opened; nothing is carried"
                                % (title, match.group(0)))
    level = re.search(r"^\|\s*Sampling level\s*\|\s*`?(\w+)", visible, re.M | re.I)
    if checked is not None and len(total_checked) == 2 and not RECHECK_LINE.search(visible):
        floor, rows_now = sample_floor(analysis_abs, report_path, level.group(1).lower() if level else "")
        if floor is None or rows_now != total_checked[0]:
            notes.append("sample: %d checked of %d citations; the fixed rule's figure needs ledger/citations.tsv as it was "
                         "(it now has %d rows): a person judges" % (checked, total_checked[0], rows_now))
        elif checked < floor:
            findings.append("sample: %d rows checked, fewer than the %d that groups A, B and D of the fixed rule draw at level %s"
                            % (checked, floor, level.group(1)))
    return findings, notes


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--repo", default=".")
    parser.add_argument("--analysis", default="codebase-analysis")
    parser.add_argument("--depth", choices=sorted(coverage.DEPTHS), default=None,
                        help="depth the gate is run at (default: components.json's depth, else deep)")
    parser.add_argument("--exclude", action="append", default=[])
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true", help="print the status; exit 0 verified, 10 stale, 20 not verified")
    mode.add_argument("--write", action="store_true", help="also write <analysis>/status.json; exit 0")
    mode.add_argument("--fingerprint", action="store_true", help="print the pages' fingerprint for a verification report")
    mode.add_argument("--page-fingerprints", action="store_true",
                      help="print the per-page table for a report's \"## Page fingerprints\" section")
    mode.add_argument("--pages-changed-since", metavar="REPORT",
                      help="list the pages changed since REPORT (a report in the analysis folder) recorded its page table")
    mode.add_argument("--report-lint", nargs="?", const="verification-report.md", metavar="REPORT",
                      help="check a verification report's evidence, arithmetic and format; exit 0 clean, 30 findings")
    parser.add_argument("--component", default=None, help="with --fingerprint: one component's pages")
    args = parser.parse_args()

    repo = os.path.abspath(args.repo)
    analysis = args.analysis.replace("\\", "/").strip("/")
    if os.path.isabs(args.analysis) or ".." in analysis.split("/") or analysis in ("", "."):
        inventory.fail("--analysis must be a folder inside the repository, given relative to it")
    analysis_abs = os.path.join(repo, analysis)
    if not os.path.isdir(analysis_abs):
        print("UNVERIFIED: no analysis folder %s; run analyzing-a-codebase first" % analysis)
        sys.exit(20)
    if args.component and (args.fingerprint or args.page_fingerprints or args.pages_changed_since):
        catalog = components.load_catalog(repo, analysis_abs)
        names = components.catalog_names(catalog["components"]) if catalog else []
        if args.component not in names:
            inventory.fail("unknown component %s in components.json" % repr(args.component))
    if args.fingerprint:
        print(fingerprint(analysis_abs, args.component))
        return
    if args.page_fingerprints:
        print("| Page | Fingerprint |\n| --- | --- |")
        for page, digest in sorted(page_fingerprints(analysis_abs, args.component).items()):
            print("| `%s` | `%s` |" % (page, digest))
        # ties the table to the moment it was printed: --pages-changed-since refuses a table whose fingerprint is not
        # the report's own "Analysis fingerprint", or one recorded in another scope
        print("| (fingerprint) | `%s` |\n| (scope) | `%s` |" % (fingerprint(analysis_abs, args.component),
                                                            "component:" + args.component if args.component else "whole"))
        return
    if args.report_lint:
        path = safe_report(analysis_abs, args.report_lint)
        if path is None:
            inventory.fail("--report-lint takes a report file in the analysis folder (its root or ledger/components/<name>/)")
        findings, notes = report_lint(analysis_abs, path)
        name = os.path.relpath(path, os.path.realpath(analysis_abs)).replace(os.sep, "/")
        print("%s: %s" % (name, "%d findings" % len(findings) if findings else "clean"))
        for f in findings:
            print("  - " + f)
        for n in notes:
            print("  note: " + n)
        sys.exit(LINT_EXIT if findings else 0)
    if args.pages_changed_since:
        name = args.pages_changed_since
        path = safe_report(analysis_abs, name)
        if path is None:
            inventory.fail("--pages-changed-since takes a report file in the analysis folder, such as verification-report-2026-11-24.md")
        text = read(path)
        old = recorded_pages(text)
        if old is None:
            inventory.fail("%s has no \"## Page fingerprints\" table: the re-check cannot tell what changed; verify in full" % name)
        header = FINGERPRINT_ROW.search(hide(text or ""))
        scope = "component:" + args.component if args.component else "whole"
        if old.pop("(scope)", None) != scope:
            inventory.fail("%s's page table was not recorded for this scope (%s): verify in full" % (name, scope))
        if not header or old.pop("(fingerprint)", None) != header.group(1):
            inventory.fail("%s's page table does not belong to its Analysis fingerprint: it was printed at another time "
                           "or edited; verify in full" % name)
        now = page_fingerprints(analysis_abs, args.component)
        for page in sorted(set(old) | set(now)):
            if old.get(page) != now.get(page):
                print("%s %s" % ("added" if page not in old else "removed" if page not in now else "changed", page))
        return
    catalog = components.load_catalog(repo, analysis_abs)
    depth = args.depth or (catalog or {}).get("depth") or "deep"
    result = evaluate(repo, analysis, depth, [e.strip("/") for e in args.exclude])
    label = {"VERIFIED": "VERIFIED", "STALE": "STALE"}.get(result["status"], "UNVERIFIED (%s)" % result["status"])
    print("%s: %s" % (label, analysis))
    for reason in result["reasons"]:
        print("  - " + reason)
    for note in result["notes"]:
        print("  note: " + note)
    if args.write:
        target = inventory.safe_target(repo, os.path.join(analysis_abs, "status.json"))
        with open(target, "w", encoding="utf-8") as handle:
            json.dump(result, handle, indent=1)
        print("wrote %s/status.json" % analysis)
        sys.exit(0)
    sys.exit(EXIT.get(result["status"], 20))


if __name__ == "__main__":
    main()
