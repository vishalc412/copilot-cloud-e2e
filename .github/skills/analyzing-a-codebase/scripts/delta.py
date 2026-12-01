#!/usr/bin/env python3
"""Delta update: bring a finished analysis in line with code that changed since, without starting again.

Compares the repository now with the fingerprint recorded when the analysis last matched the code
(`<analysis>/ledger/baseline.json`) and works out, file by file and function by function, what
changed: files added, removed, renamed and changed; functions added, removed, changed and only
moved; routes added and removed. No source control is used. The comparison is between line
fingerprints, so it works the same after a pull, a branch switch, a merge or a copied folder.

  python3 -I <skill>/scripts/delta.py --repo . --analysis codebase-analysis --init [--label NAME] [--changed FILE]
  python3 -I <skill>/scripts/delta.py --repo . --analysis codebase-analysis [--label NAME]
  python3 -I <skill>/scripts/delta.py --repo . --analysis codebase-analysis --apply [--label NAME]

--init      Records the fingerprint of the code the analysis describes now. next.py does this with the first
            packet (label `start`); --init on a tracked analysis renames it, and refuses when the code moved since.
            With --changed FILE, a list of paths a person made (for example the output of
            `git diff --name-status <commit the analysis was written from>`), the listed files are
            treated as changed since the analysis: their cards become work and every citation into
            them is marked for a recheck. For analyses written before delta updates existed.
(no flag)   Report only: writes ledger/delta.md with what changed and what --apply would do.
            Without a baseline (a run stopped before Finish), each file's old version is the one its pages
            record (`<!-- cites path@version -->`), read from the repository's .git with gitlocal.py; a
            version that cannot be read marks every citation of that file, with the reason. --apply then
            records the baseline.
--apply     The mechanical part, on the pages: moves every citation whose lines only moved, rewrites
            the paths of renamed files, marks each citation it cannot move with
            <!-- recheck: was path:lines -->, records the work left in ledger/baseline.json and adds
            a row to delta-log.md. next.py then hands that work out.

Writes only inside the analysis folder. Read-only on the repository. Standard library only; never
imports or runs repository code and runs no source-control command (old versions are read from .git as files).
"""

from __future__ import annotations

import argparse
import datetime
import difflib
import hashlib
import json
import os
import re
import shlex
import sys
import zlib

sys.dont_write_bytecode = True  # never leave __pycache__ inside the installed skill
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import inventory  # noqa: E402
import coverage  # noqa: E402

TOOL = "analyzing-a-codebase/scripts/delta.py 1.8.0"
NOT_CARDED = ("class", "table", "view", "paragraph", "imports")
RENAME_SIMILARITY = 0.5  # a removed and an added file this alike (same extension) are one file, renamed and edited
# Configuration files that may hold secrets keep a whole-file fingerprint only, never one per line.
SECRET_LIKE = re.compile(r"(^|/)\.env[^/]*$|\.(pem|key|p12|pfx|jks|keystore|crt|cer)$|secret|credential|passw|token", re.I)
# Historical records keep the line numbers they were written with; the gate does not count their citations either.
NOT_REWRITTEN = coverage.HISTORY_DOCS
# One line per cited file at the end of a page: the version of that file the page's citations count lines in.
RECORD = re.compile(r"^<!--[ \t]*cites[ \t]+([^\r\n]+)@([0-9a-f]{40})[ \t]*-->[ \t]*$", re.M)
HEADING_LINE = re.compile(r"^#{1,6}\s")
GITATTRIBUTES = """# Written by analyzing-a-codebase: how Git merges this folder when several people update it.
# A page changed on both sides is never mixed line by line (its line numbers would count against two versions
# of the code): Git keeps your side and reports a conflict. Inspect both sides before resolving. Preserve
# owner answers, decisions, unresolved questions, corrections and exclusions; recheck citations after merge.
# Changelogs keep both sides. Generated files keep one side and are rebuilt by the scripts.
*.md merge=binary
CHANGELOG.md merge=union
delta-log.md merge=union
ledger/baseline.json merge=binary
ledger/inventory.json merge=binary
ledger/session.json merge=binary
ledger/next.md merge=binary
ledger/delta.md merge=binary
ledger/track.md merge=binary
ledger/symbol-checklist.md merge=binary
ledger/coverage-report.md merge=binary
ledger/citations.tsv merge=binary
ledger/components/*/session.json merge=binary
ledger/components/*/status.json merge=binary
ledger/components/*/next.md merge=binary
ledger/components/*/coverage-report.md merge=binary
ledger/components/*/citations.tsv merge=binary
components.json merge=binary
knowledge/*.json merge=binary
knowledge/*.jsonl merge=binary
knowledge/*.csv merge=binary
"""


def now_iso() -> str:
    return datetime.datetime.now().isoformat(timespec="seconds")


def file_sha(full: str) -> str:
    digest = hashlib.sha256()
    with open(full, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def blob_id(raw: bytes) -> str:
    """The id Git gives this content (computed here; no Git command). Pages record it per cited file."""
    return hashlib.sha1(b"blob %d\x00" % len(raw) + raw).hexdigest()


def canonical(raw: bytes) -> bytes:
    """Text with CRLF line ends hashed as LF (Fable F8): a Windows checkout with core.autocrlf and a Copilot Cloud
    checkout of the same commit must not read as a code change. Binary content (a NUL byte) is hashed as it is.
    Files that are already LF hash exactly as before, so existing baselines stay valid."""
    if b"\r\n" in raw and b"\x00" not in raw[:8192]:
        return raw.replace(b"\r\n", b"\n")
    return raw


def file_ids(full: str):
    with open(full, "rb") as handle:
        raw = canonical(handle.read())
    return hashlib.sha256(raw).hexdigest(), blob_id(raw)


# ---------- the fingerprint of a tree ----------

def make_entry(f: dict, sha: str, text, blob: str = "") -> dict:
    """The baseline entry of one file: whole-file hash, and for text files line fingerprints, symbols and routes."""
    entry = {"sha": sha, "blob": blob, "kind": f["kind"], "lines": f["lines"], "binary": f["binary"]}
    if text is not None and not (f["kind"] != "source" and SECRET_LIKE.search(f["path"])):
        hashes = inventory.line_hashes(text)
        entry["hashes"] = hashes
        entry["symbols"] = [{"qualname": s["qualname"], "name": s["name"], "kind": s["kind"],
                             "start": s["start"], "end": s["end"], "size": s["size"],
                             "stamp": inventory.stamp(hashes, s["start"], s["end"])}
                            for s in f["symbols"] if s["kind"] != "imports"]
        entry["routes"] = [dict(r) for r in f["routes"]]
    return entry


def entry_from_bytes(path: str, raw: bytes) -> dict:
    """The same entry for content that is not on disk (a file as it was in an older commit)."""
    text = inventory.decode(raw)
    raw = canonical(raw)
    return make_entry(inventory.file_entry(path, text), hashlib.sha256(raw).hexdigest(), text, blob_id(raw))


def snapshot(repo: str, analysis: str, excludes):
    files, _excluded = inventory.scan(repo, analysis, excludes)
    snap = {}
    for f in files:
        full = os.path.join(repo, f["path"])
        try:
            sha, blob = file_ids(full)
        except OSError:
            continue
        snap[f["path"]] = make_entry(f, sha, None if f["binary"] else inventory.read_text(full), blob)
    return snap


def line_map(old: dict, new: dict):
    """old line -> new line for every line that is the same on both sides; None when the files are identical."""
    if old["sha"] == new["sha"]:
        return None
    if "hashes" not in old or "hashes" not in new:
        return {}
    mapping = {}
    matcher = difflib.SequenceMatcher(None, old["hashes"], new["hashes"], autojunk=False)
    for tag, i1, i2, j1, _j2 in matcher.get_opcodes():
        if tag == "equal":
            for k in range(i2 - i1):
                mapping[i1 + k + 1] = j1 + k + 1
    return mapping


def pair_symbols(old_syms, new_syms):
    by_name = {}
    for side, symbols in enumerate((old_syms, new_syms)):
        for symbol in symbols:
            by_name.setdefault(symbol["qualname"], ([], []))[side].append(symbol)
    pairs, added, removed = [], [], []
    for before, after in by_name.values():
        def by_stamp(symbols):
            groups = {}
            for symbol in symbols:
                groups.setdefault(symbol["stamp"], []).append(symbol)
            return groups

        old_stamps, new_stamps = by_stamp(before), by_stamp(after)
        matched_old, matched_new = set(), set()
        for stamp, old_group in old_stamps.items():
            new_group = new_stamps.get(stamp, [])
            if len(old_group) == len(new_group):
                if len(old_group) == 1:
                    pairs.append((old_group[0], new_group[0]))
                # Equal counts do not identify individual identical declarations.
                matched_old.add(stamp)
                matched_new.add(stamp)
        old_left = [s for s in before if s["stamp"] not in matched_old]
        new_left = [s for s in after if s["stamp"] not in matched_new]
        if len(before) == len(after) and len(old_left) == len(new_left) == 1:
            pairs.append((old_left[0], new_left[0]))
        else:
            removed.extend(old_left)
            added.extend(new_left)
    return pairs, added, removed


def route_key(r) -> tuple:
    return (tuple(sorted(r["methods"])), coverage.norm_route(r["path"]))


def compare(old: dict, new: dict) -> dict:
    added = sorted(set(new) - set(old))
    removed = sorted(set(old) - set(new))
    renames = {}
    by_sha = {}
    for p in added:
        by_sha.setdefault(new[p]["sha"], []).append(p)
    for p in removed:
        if by_sha.get(old[p]["sha"]):
            renames[p] = by_sha[old[p]["sha"]].pop(0)
    left = [p for p in added if p not in renames.values()]
    for p in removed:
        if p in renames or "hashes" not in old[p]:
            continue
        best, ratio = None, 0.0
        for q in left:
            if os.path.splitext(q)[1] != os.path.splitext(p)[1] or "hashes" not in new[q]:
                continue
            score = difflib.SequenceMatcher(None, old[p]["hashes"], new[q]["hashes"], autojunk=False).ratio()
            if score > ratio:
                best, ratio = q, score
        if best is not None and ratio >= RENAME_SIMILARITY:
            renames[p] = best
            left.remove(best)
    result = {"added": left, "removed": [p for p in removed if p not in renames], "renamed": renames,
              "changed": sorted(p for p in set(old) & set(new) if old[p]["sha"] != new[p]["sha"]), "files": {}}
    for old_path, new_path in [(p, p) for p in result["changed"]] + sorted(renames.items()):
        o, n = old[old_path], new[new_path]
        pairs, sym_added, sym_removed = pair_symbols(o.get("symbols", []), n.get("symbols", []))
        old_routes = {route_key(r): r for r in o.get("routes", [])}
        new_routes = {route_key(r): r for r in n.get("routes", [])}
        result["files"][new_path] = {
            "from": old_path,
            "changed": [b for a, b in pairs if a["stamp"] != b["stamp"]],
            "moved": [b for a, b in pairs if a["stamp"] == b["stamp"] and a["start"] != b["start"]],
            "added": sym_added, "removed": sym_removed,
            "routes_added": [new_routes[k] for k in new_routes if k not in old_routes],
            "routes_changed": [new_routes[k] for k in new_routes if k in old_routes
                               and handler_stamp(o, old_routes[k]) != handler_stamp(n, new_routes[k])],
            "routes_removed": [old_routes[k] for k in old_routes if k not in new_routes],
        }
    return result


# ---------- module-level names that changed (e2e audit 1.12.0, M2) ----------

# A line that gives a name a value: `BULK_THRESHOLD = 10`, `RATE: float = 0.1`, `const LIMIT = 5`,
# `static final int LIMIT = 5;`. Comparisons (==, =>) are not assignments.
ASSIGNED = re.compile(r"^[ \t]*(?:export[ \t]+)?(?:(?:public|private|protected|internal|static|final|const|let|var|readonly|val)[ \t]+){0,6}"
                      r"(?:[\w<>\[\],.?]{1,80}[ \t]+)?([A-Za-z_]\w{2,80})[ \t]*(?::[^=\n]{0,80})?=(?![=>~])")
BODY_KINDS = ("function", "method", "constructor", "procedure")


def changed_module_names(repo: str, diff: dict, old: dict, now: dict) -> dict:
    """{path now: {name: line}} for every name given a value on a line outside every function that is new or
    changed since the baseline (a module-level constant, a class attribute, a configuration value in code)."""
    out = {}
    for path, d in diff["files"].items():
        before, after = old.get(d["from"]), now.get(path)
        if not before or not after or "hashes" not in after or "hashes" not in before:
            continue
        mapping = line_map(before, after)
        if mapping is None:
            continue
        text = inventory.read_text(os.path.join(repo, path))
        if text is None:
            continue
        kept = set(mapping.values())
        inside = [(x["start"], x["end"]) for x in after.get("symbols", []) if x["kind"] not in NOT_CARDED + ("class",)]
        for number, line in enumerate(inventory.text_lines(text), 1):
            if number in kept or any(a <= number <= b for a, b in inside):
                continue
            match = ASSIGNED.match(line)
            if match:
                out.setdefault(path, {}).setdefault(match.group(1), number)
    return out


def readers_of(repo: str, changed: dict, now: dict) -> list:
    """[(path, qualname, start, end, name, where, lines)] for every function that reads a changed module-level name: in
    the same file, or in a file that names the module (an importer). where is `path:line` of the changed value, lines
    the lines of the function that name it."""
    found = []
    if not changed:
        return found
    texts = {}

    def lines_of(path):
        if path not in texts:
            text = inventory.read_text(os.path.join(repo, path))
            texts[path] = inventory.text_lines(text) if text is not None else []
        return texts[path]
    for path, names in sorted(changed.items()):
        stem = os.path.splitext(os.path.basename(path))[0]
        for other, entry in sorted(now.items()):
            if entry.get("kind") != "source" or not entry.get("symbols"):
                continue
            lines = lines_of(other)
            if other != path and not any(re.search(r"(?<![\w])%s(?![\w])" % re.escape(stem), l) for l in lines):
                continue
            for name, line in sorted(names.items()):
                pattern = coverage.name_pattern(name)
                for x in entry["symbols"]:
                    if x["kind"] in NOT_CARDED + ("class",) or not x.get("end"):
                        continue
                    hits = [n for n in range(x["start"], x["end"] + 1) if n <= len(lines) and pattern.search(lines[n - 1])]
                    if hits:
                        found.append((other, x["qualname"], x["start"], x["end"], name, "%s:%d" % (path, line), hits))
    return found


def name_mentions(docs: dict, changed: dict) -> list:
    """[(page, line, name, where)] for every line of a page that names a changed module-level name in backticks."""
    found = []
    wanted = {name: "%s:%d" % (path, line) for path, names in changed.items() for name, line in names.items()}
    if not wanted:
        return found
    pattern = re.compile(r"`(%s)`" % "|".join(re.escape(n) for n in sorted(wanted, key=len, reverse=True)))
    for doc in sorted(docs):
        if doc in NOT_REWRITTEN:
            continue
        in_fence = False
        for number, line in enumerate(inventory.text_lines(docs[doc]), 1):
            if line.strip().startswith("```"):
                in_fence = not in_fence
                continue
            if in_fence:
                continue
            for match in pattern.finditer(line):
                found.append((doc, number, match.group(1), wanted[match.group(1)]))
                break
    return found


# ---------- work items ----------

def needs_card(path: str, s: dict, rules: dict) -> bool:
    return (rules["card_lines"] is not None and s["kind"] not in NOT_CARDED
            and (s["size"] or 0) >= rules["card_lines"] and not coverage.is_test_file(path))


def items_from(diff: dict, new: dict, rules: dict):
    items = []
    for path, d in diff["files"].items():
        for why, group in (("changed", d["changed"]), ("added", d["added"])):
            items += [{"kind": "card", "path": path, "qualname": s["qualname"], "why": why}
                      for s in group if needs_card(path, s, rules)]
        items += [{"kind": "remove-card", "path": path, "qualname": s["qualname"], "name": s["name"],
                   "stamp": s["stamp"], "source": coverage.declaration_source(d["from"], s)}
                  for s in d["removed"] if s["kind"] not in ("imports",)]
        for r in new[path].get("routes", []):
            if r["methods"] == ["UI"]:
                continue
            if r in d["routes_added"] or r in d["routes_changed"]:
                items.append({"kind": "endpoint", "path": path, "methods": r["methods"], "route": r["path"],
                              "handler": r["handler"], "why": "added" if r in d["routes_added"] else "handler changed"})
        items += [{"kind": "remove-route", "path": path, "methods": r["methods"], "route": r["path"]}
                  for r in d["routes_removed"] if r["methods"] != ["UI"]]
    items += [{"kind": "remove-file", "path": p} for p in diff["removed"]]
    return items


def item_key(item) -> tuple:
    return (item["kind"], item["path"], item.get("qualname") or item.get("route") or "",
            tuple(sorted(item.get("methods", []))), item.get("source"))


def carry_over(items, diff: dict, new: dict):
    """Earlier items follow renames; items on code that disappeared since become removals."""
    out = []
    for item in items:
        item = dict(item)
        if item["path"] in diff["renamed"]:
            item["path"] = diff["renamed"][item["path"]]
        if item["path"] not in new and item["kind"] != "remove-file":
            item = {"kind": "remove-file", "path": item["path"]}
        elif item["kind"] == "card" and item["qualname"] not in {s["qualname"] for s in new[item["path"]].get("symbols", [])}:
            item = {"kind": "remove-card", "path": item["path"], "qualname": item["qualname"],
                    "name": item["qualname"].split(".")[-1]}
        elif item["kind"] == "endpoint" and route_key({"methods": item["methods"], "path": item["route"]}) not in \
                {route_key(r) for r in new[item["path"]].get("routes", [])}:
            item = {"kind": "remove-route", "path": item["path"], "methods": item["methods"], "route": item["route"]}
        out.append(item)
    return out


def merge(*groups):
    seen, out = set(), []
    for group in groups:
        for item in group:
            if item_key(item) not in seen:
                seen.add(item_key(item))
                out.append(item)
    return out


# ---------- reading the pages ----------

def pages_by_source(docs):
    page_for = {}
    for doc, text in docs.items():
        declared = coverage.front_matter(text).get("source", [])
        for path in ([declared] if isinstance(declared, str) else declared):
            if path:
                page_for.setdefault(coverage.strip_dot(path.strip("`").split(":")[0]), set()).add(doc)
        for decl in coverage.SOURCE_DECL.findall(text):
            for token in coverage.BACKTICK.findall(decl):
                page_for.setdefault(coverage.strip_dot(token.split(":")[0].strip()), set()).add(doc)
    return page_for


def endpoint_body(all_sections, methods, route, source=None):
    found = coverage.route_card(all_sections, methods, route, source)  # the gate's own rule
    return found[1] if found else None


def handler_stamp(entry: dict, route: dict) -> str:
    handler = coverage.route_handler_symbol(entry.get("symbols", []), route)
    line = route["line"]
    return handler["stamp"] if handler else inventory.stamp(entry.get("hashes", []), line, line)


def is_open(item, now, docs, page_for, all_sections, rules) -> bool:
    kind, path = item["kind"], item["path"]
    entry = now.get(path)
    pages = sorted(page_for.get(path, set()))
    if kind == "card":
        if entry is None:
            return False
        symbols = entry.get("symbols", [])
        match = [s for s in symbols if s["qualname"] == item["qualname"] and needs_card(path, s, rules)]
        if not match:
            return False
        page_sections = [sec for p in pages for sec in coverage.sections(docs[p])]
        for symbol in match:
            body = coverage.find_card(page_sections, symbol, symbols, path)
            stamp = coverage.STAMP.search(body) if body is not None else None
            if stamp is None or stamp.group(1) != symbol["stamp"]:
                return True
        return False
    if kind == "endpoint":
        if entry is None:
            return False
        body = endpoint_body(all_sections, item["methods"], item["route"], item["path"])
        wanted_key = route_key({"methods": item["methods"], "path": item["route"]})
        live = [r for r in entry.get("routes", []) if route_key(r) == wanted_key]
        if not live:
            return False
        wanted = handler_stamp(entry, live[0])
        return body is None or wanted not in coverage.STAMP.findall(body)
    if kind == "remove-card":
        if entry is None:
            return False
        live = entry.get("symbols", [])
        survivors = [s for s in live if s["qualname"] == item["qualname"]]
        if survivors and "stamp" not in item:  # Pending items from older ledgers had no declaration identity.
            return False
        removed = {"qualname": item["qualname"], "name": item["name"], "kind": "function"}
        symbols = [*live, removed]
        same_name = [s for s in live if s["name"] == item["name"]]
        for p in pages:
            for title, level, body, _line in coverage.sections(docs[p]):
                own = coverage.card_own_body(body)
                subject = coverage.card_subject(title, symbols)
                if not (level > 1 and coverage.subject_names(subject, removed, symbols, exact=bool(survivors))
                        and re.search(r"\bsteps?\b", own, re.I)):
                    continue
                if not same_name or (not survivors and subject != item["name"]):
                    return True
                source = coverage.card_source_span(own)
                stamp = coverage.STAMP.search(own)
                if stamp and stamp.group(1) != item.get("stamp"):
                    continue
                if any(source == coverage.declaration_source(path, s) and stamp and stamp.group(1) == s["stamp"]
                       for s in same_name) and "<!-- recheck" not in own:
                    continue
                old_source = item.get("source")
                old_range = old_source.rsplit(":", 1)[1] if old_source else None
                if stamp or (source and source in (old_source, "%s:%s" % (path, old_range))):
                    return True
        return False
    if kind == "remove-route":
        if any(route_key(r) == route_key({"methods": item["methods"], "path": item["route"]})
               for e in now.values() for r in e.get("routes", [])):
            return False
        return endpoint_body(all_sections, item["methods"], item["route"], item["path"]) is not None
    if kind == "remove-file":
        return path not in now and bool(pages)
    return False


def markers(docs):
    found = []
    for doc in sorted(docs):
        for number, line in enumerate(inventory.text_lines(docs[doc]), 1):
            if coverage.RECHECK.search(line):
                found.append((doc, number, line.strip()))
    return found


# ---------- moving citations ----------

def records_block(records: dict) -> list:
    """Record lines, a blank line between each, so two branches changing two files' records merge cleanly."""
    out = []
    for path in sorted(records):
        out += ["", "<!-- cites %s@%s -->" % (path, records[path])]
    return out


def settle_conflicts(text: str):
    """(text, unresolved): conflict blocks made only of record lines are dropped (both sides: those citations are
    then rechecked, never guessed); any other conflict leaves the page untouched for a person."""
    if "\n<<<<<<< " not in "\n" + text:
        return text, False
    out, block, state = [], [], None
    for line in text.split("\n"):
        if line.startswith("<<<<<<< ") and state is None:
            state, block = "in", []
        elif state == "in" and (line.startswith(">>>>>>> ")):
            if any(l.strip() and not RECORD.match(l) and l != "=======" and not l.startswith("||||||| ") for l in block):
                return text, True
            state = None
        elif state == "in":
            block.append(line)
        else:
            out.append(line)
    return "\n".join(out), state is not None


def page_records(text: str) -> dict:
    return {coverage.strip_dot(m.group(1)): m.group(2) for m in (RECORD.match(l) for l in text.split("\n")) if m}


def shift(mapping, start: int, end: int):
    """New (start, end) when every line of the range survived in one piece; None otherwise. mapping None = identity."""
    if mapping is None:
        return start, end
    if all(k in mapping for k in range(start, end + 1)) and mapping[end] - mapping[start] == end - start:
        return mapping[start], mapping[end]
    return None


def map_hashes(old_hashes, new_hashes):
    if old_hashes == new_hashes:
        return None
    mapping = {}
    for tag, i1, i2, j1, _j2 in difflib.SequenceMatcher(None, old_hashes, new_hashes, autojunk=False).get_opcodes():
        if tag == "equal":
            for k in range(i2 - i1):
                mapping[i1 + k + 1] = j1 + k + 1
    return mapping


def rewrite_docs(docs, old: dict, now: dict, maps: dict, renames: dict, hashes_of=None, readers=(), changed_names=None,
                 unreadable: str = ""):
    """Bring every citation to the code on disk, or mark it; record per page the version each cited file is at.

    Each citation is placed by the first rule that applies:
      1. Inside a stamped card, into the card's own lines: the card's code is found by its stamp, wherever it is
         now, and the citation moves with it. The card's code changed: marked.
      2. The page records the version of the cited file: lines are mapped from that version to the file now.
         A version that cannot be read: marked.
      3. No record, pages carry records elsewhere: kept if the file is unchanged since the baseline, else marked.
      4. No record anywhere yet (an analysis from before records): mapped from the baseline, as recorded.
    So a page merged in from another branch is placed by its own record, never by this branch's baseline.
    maps: old path -> (new path or None when removed, line map); renames: old path -> new path.
    readers (readers_of): a citation that lands in a function reading a module-level name that changed is marked,
    though its lines did not change; changed_names: each page line naming such a name in backticks is marked too.
    unreadable: why a recorded version could not be read (it goes into the marker). An old entry with "unknown" is a
    file whose old version is not known at all; its citations are marked with that reason.
    Returns (new texts of the changed docs, statistics).
    """
    stats = {"moved": 0, "renamed": 0, "marked": 0, "anchored": 0, "recorded": 0, "reads": 0}
    reads_in = {}
    for path, qualname, _a, _b, name, where, hits in readers:  # a citation of a line that reads the name (or of a range
        for line in hits:                                        # holding one, such as the card's own) is marked
            reads_in.setdefault(path, []).append((line, line, "`%s` reads %s, which changed at %s" % (qualname, name, where)))
    mention = None
    if changed_names:
        wanted = {name: "%s:%d" % (path, line) for path, names in changed_names.items() for name, line in names.items()}
        mention = (re.compile(r"`(%s)`(?!\s*<!--\s*recheck)" % "|".join(re.escape(n) for n in sorted(wanted, key=len, reverse=True))),
                   wanted)
    records_era = any(RECORD.search(t) for t in docs.values())
    back = {b: a for a, b in renames.items()}
    basenames = {}
    for p in set(old) | set(now):
        basenames.setdefault(os.path.basename(p), set()).add(p)
    by_blob = {e["blob"]: e["hashes"] for e in list(old.values()) + list(now.values()) if e.get("blob") and "hashes" in e}

    def version_hashes(blob):
        if blob in by_blob:
            return by_blob[blob]
        if hashes_of is not None:
            try:
                found = hashes_of(blob)
            except Exception:  # an unreadable version is unknown, and its citations are marked
                found = None
            if found is not None:
                by_blob[blob] = found
            return found
        return None

    declared_by = {}
    for path, pages in pages_by_source(docs).items():
        for doc in pages:
            declared_by.setdefault(doc, set()).add(path)
    front_renames = [(re.compile(r"(?<![\w./-])" + re.escape(a) + r"(?![\w/-])"), b) for a, b in renames.items()]
    out = {}
    for doc, text in docs.items():
        if doc in NOT_REWRITTEN:
            continue
        declared = declared_by.get(doc, set())
        original = text
        text, unresolved = settle_conflicts(text)
        if unresolved:
            stats.setdefault("conflicted", []).append(doc)
            continue
        records = page_records(text)
        lines = [l for l in text.split("\n") if not RECORD.match(l)]
        while lines and not lines[-1].strip():
            lines.pop()

        def resolve(cited):
            """(path in the baseline or None, path now or None) for a cited path, or None when it is not a known file."""
            if cited not in old and cited not in now and "/" not in cited:
                cands = {p for p in declared if os.path.basename(p) == cited} or basenames.get(cited, set())
                if len(cands) != 1:
                    return None
                cited = next(iter(cands))
            if cited in old:
                cur = renames.get(cited, cited)
                return cited, (cur if cur in now else None)
            if cited in now:
                return back.get(cited, cited), cited
            return None

        # Cards: the block under each heading (up to the next heading) that carries a stamp.
        anchor_of, in_fence, block = {}, False, None
        blocks = []
        for index, line in enumerate(lines):
            if line.strip().startswith("```"):
                in_fence = not in_fence
            if not in_fence and HEADING_LINE.match(line):
                block = [index]
                blocks.append(block)
            elif block is not None:
                block.append(index)
        for block in blocks:
            text_block = "\n".join(lines[i] for i in block)
            stamp = coverage.STAMP.search(text_block)
            if not stamp:
                continue
            source = coverage.card_source_span("\n".join(lines[i] for i in block[1:]))
            candidates = [m for index in block for m in coverage.CITATION.finditer(lines[index]) if m.group(3)
                          and not lines[index][m.end():].lstrip().startswith("<!-- recheck")]
            anchor = next((m for m in candidates if coverage.strip_dot(m.group(0)[1:-1]) == source), None)
            if anchor is None and source is None:
                anchor = candidates[0] if candidates else None
            if not anchor:
                continue
            found = resolve(coverage.strip_dot(anchor.group(1).replace("\\", "/")))
            if not found or not found[1]:
                continue
            old_path, cur = found
            a, b = int(anchor.group(2)), int(anchor.group(3))
            entry = now[cur]
            matches = [x for x in entry.get("symbols", []) if x["stamp"] == stamp.group(1)
                       and x["end"] - x["start"] == b - a]
            previous = old.get(old_path, {})
            record = records.get(cur) or records.get(old_path)
            same_version = (record == entry.get("blob") if record
                            else previous.get("sha") == entry["sha"] and not previous.get("unknown"))
            old_matches = [x for x in previous.get("symbols", []) if x["stamp"] == stamp.group(1)]
            ambiguous = len(matches) > 1 or len(old_matches) > 1
            offset = None
            if same_version and any(x["start"] == a for x in matches):
                offset = 0
            elif len(matches) == 1 and not ambiguous:
                offset = matches[0]["start"] - a
            for index in block:
                anchor_of[index] = (cur, a, b, offset, ambiguous)

        cited_now = set()

        def fix(match, index):
            raw = match.group(1)
            tail = match.string[match.end():].lstrip()
            cited = coverage.strip_dot(raw.replace("\\", "/"))
            found = resolve(cited)
            if found is None:
                return match.group(0)
            if tail.startswith("<!--") and coverage.RECHECK.match(tail):
                return match.group(0)  # already waiting for a recheck: its numbers belong to an older version
            old_path, cur = found
            start = int(match.group(2))
            end = int(match.group(3) or start)
            was = "%s:%d%s" % (raw, start, "-%d" % end if match.group(3) else "")
            ranged = bool(match.group(3))

            def mark(why):
                stats["marked"] += 1
                return match.group(0) + " <!-- recheck: was %s%s -->" % (was, ", " + why if why else "")

            if cur is None:
                return mark("file removed")
            path_text = raw
            if old_path and cur != old_path:
                if cited == old_path:
                    path_text = cur
                elif "/" not in cited and cited == os.path.basename(old_path) != os.path.basename(cur):
                    path_text = os.path.basename(cur)
                if path_text != raw:
                    stats["renamed"] += 1
            entry = now[cur]

            def place(new_range, how):
                if new_range is None:
                    return mark("")
                a, b = new_range
                hit = next((why for lo, hi, why in reads_in.get(cur, ()) if a <= hi and lo <= b), None)
                if hit:
                    stats["reads"] += 1
                    return mark(hit)
                if (a, b) != (start, end):
                    stats[how] += 1
                cited_now.add(cur)
                return "`%s:%s`" % (path_text, "%d-%d" % (a, b) if ranged else a)

            anchor = anchor_of.get(index)
            if anchor and anchor[0] == cur and anchor[1] <= start and end <= anchor[2]:
                if anchor[3] is None:
                    return mark("the card's declaration is ambiguous" if anchor[4] else "the card's code changed")
                return place((start + anchor[3], end + anchor[3]), "anchored")
            record = records.get(cur) or (records.get(old_path) if old_path else None)
            if record:
                if record == entry.get("blob"):
                    return place((start, end), "moved")
                old_hashes = version_hashes(record)
                if old_hashes is None or "hashes" not in entry:
                    return mark("version of the page unknown" + (": %s %s" % (record[:12], unreadable) if unreadable else ""))
                return place(shift(map_hashes(old_hashes, entry["hashes"]), start, end), "moved")
            if records_era:
                if old_path in old and old[old_path]["sha"] == entry["sha"]:
                    return place((start, end), "moved")
                why = (old.get(old_path) or {}).get("unknown")
                return mark("version of the page unknown" + (": " + why if why else ""))
            if old_path not in maps:
                return place((start, end), "moved")
            if (old.get(old_path) or {}).get("unknown"):
                return mark("version of the page unknown: " + old[old_path]["unknown"])
            return place(shift(maps[old_path][1], start, end), "moved")

        in_fence, front_end = False, 0
        if lines and lines[0].strip() == "---":
            front_end = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), 0)
        for index, line in enumerate(lines):
            if line.strip().startswith("```"):
                in_fence = not in_fence
                continue
            if in_fence:
                continue
            new_line = coverage.CITATION.sub(lambda m, i=index: fix(m, i), line)
            if mention and index > front_end:
                pattern, wanted = mention
                named = pattern.search(new_line)
                if named:
                    stats["marked"] += 1
                    stats["reads"] += 1
                    new_line = new_line[:named.end()] + " <!-- recheck: names %s, which changed at %s -->" % (
                        named.group(1), wanted[named.group(1)]) + new_line[named.end():]
            if index <= front_end:  # front matter: source, reads, writes ... name files without backticks
                for pattern, target in front_renames:
                    new_line = pattern.sub(lambda _m, t=target: t, new_line)
            else:  # `Source file:` lines and plain mentions
                for a, b in renames.items():
                    new_line = new_line.replace("`%s`" % a, "`%s`" % b)
            lines[index] = new_line
        new_records = {p: now[p]["blob"] for p in cited_now if now[p].get("blob")}
        if new_records:
            stats["recorded"] += 1
            while lines and not lines[-1].strip():
                lines.pop()
            lines += records_block(new_records)
        new_text = "\n".join(lines) + ("\n" if original.endswith("\n") else "")
        if new_text != original:
            out[doc] = new_text
    return out, stats


def stale_records(docs, now):
    """(page, file) pairs whose recorded version is not the file on disk: the page needs --apply."""
    return [(doc, path) for doc in sorted(docs) if doc not in NOT_REWRITTEN
            for path, blob in page_records(docs[doc]).items() if path in now and now[path].get("blob") and blob != now[path]["blob"]]


def record_new_pages(repo: str, analysis_abs: str, docs, now, only=None) -> int:
    """Pages written since the last apply cite the code on disk: give each its records. Call only with no drift.
    only: the pages that may be written (component mode: the component's own pages)."""
    count = 0
    for doc, text in docs.items():
        if doc in NOT_REWRITTEN or (only is not None and doc not in only):
            continue
        if settle_conflicts(text)[1] or "\n<<<<<<< " in "\n" + text:
            continue  # a page in a merge conflict is left to --apply and to the person
        have = page_records(text)
        cited = set()
        for match in coverage.CITATION.finditer(text):
            path = coverage.strip_dot(match.group(1).replace("\\", "/"))
            if path not in now and "/" not in path:
                cands = [p for p in now if os.path.basename(p) == path]
                path = cands[0] if len(cands) == 1 else path
            if path in now and now[path].get("blob") and path not in have:
                cited.add(path)
        if cited:
            have.update({p: now[p]["blob"] for p in cited})
            body = [l for l in text.split("\n") if not RECORD.match(l)]
            while body and not body[-1].strip():
                body.pop()
            write(repo, os.path.join(analysis_abs, doc), "\n".join(body + records_block(have)) + "\n")
            count += 1
    return count


def write_gitattributes(repo: str, analysis_abs: str) -> None:
    """Write the merge rules; to a file this script wrote before, add the rules newer versions need."""
    path = os.path.join(analysis_abs, ".gitattributes")
    if not os.path.isfile(path):
        write(repo, path, GITATTRIBUTES)
        return
    with open(path, encoding="utf-8", errors="replace") as handle:
        text = handle.read()
    if not text.startswith(GITATTRIBUTES.splitlines()[0]):
        return  # a person's own file: leave it alone
    have = set(text.splitlines())
    missing = [line for line in GITATTRIBUTES.splitlines() if line and not line.startswith("#") and line not in have]
    if missing:
        write(repo, path, text.rstrip("\n") + "\n" + "\n".join(missing) + "\n")


# ---------- files ----------

def ours_side(text: str) -> str:
    """The text with Git conflict blocks reduced to the checked-out side."""
    out, state = [], "both"
    for line in text.split("\n"):
        if line.startswith("<<<<<<< "):
            state = "ours"
        elif line.startswith("||||||| ") and state == "ours":
            state = "base"
        elif line == "=======" and state in ("ours", "base"):
            state = "theirs"
        elif line.startswith(">>>>>>> ") and state == "theirs":
            state = "both"
        elif state in ("both", "ours"):
            out.append(line)
    return "\n".join(out)


def load_baseline(path: str):
    try:
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
        if "\n<<<<<<< " in "\n" + text:
            print("note: %s has a merge conflict; using the checked-out side. Every page is still placed by its own "
                  "record, and cards by their stamps. Mark the file resolved in Git after --apply." % os.path.basename(path))
            text = ours_side(text)
        return json.loads(text)
    except (OSError, ValueError):
        inventory.fail("cannot read %s; record a fresh one with --init" % path)


def write(repo: str, path: str, text: str) -> None:
    target = inventory.safe_target(repo, path)
    os.makedirs(os.path.dirname(target), exist_ok=True)
    with open(target, "w", encoding="utf-8") as handle:
        handle.write(text)


def parse_changed(path: str):
    """Plain paths, or `git diff --name-status` lines (M, A, D, R<score>, C<score>)."""
    changed, deleted, renamed = set(), set(), {}
    try:
        with open(path, encoding="utf-8", errors="replace") as handle:
            rows = handle.read().splitlines()
    except OSError:
        inventory.fail("cannot read the changed-files list: " + path)
    for row in rows:
        if not row.strip() or row.lstrip().startswith("#"):
            continue
        parts = [coverage.strip_dot(p.strip()) for p in row.split("\t")]
        status = parts[0][:1].upper() if len(parts) > 1 and re.match(r"^[ACDMRTU]\d*$", parts[0]) else ""
        if status == "D":
            deleted.add(parts[1])
        elif status == "R" and len(parts) >= 3:
            renamed[parts[1]] = parts[2]
        else:
            changed.add(parts[-1])
    return changed, deleted, renamed


def log_row(repo, analysis_abs, label_from, label_to, diff, stats, items) -> None:
    path = os.path.join(analysis_abs, "delta-log.md")
    head = ("# Delta log\n\nOne row per `delta.py --apply`: the code the analysis was brought in line with.\n\n"
            "| Applied | From | To | Files changed, added, removed, renamed | Functions changed | Citations moved | Citations to recheck | Work items |\n"
            "| --- | --- | --- | --- | --- | --- | --- | --- |\n")
    existing = open(path, encoding="utf-8").read() if os.path.isfile(path) else head
    functions = sum(len(d["changed"]) for d in diff["files"].values())
    row = "| %s | %s | %s | %d, %d, %d, %d | %d | %d | %d | %d |\n" % (
        now_iso(), label_from or "-", label_to or "-", len(diff["changed"]), len(diff["added"]),
        len(diff["removed"]), len(diff["renamed"]), functions, stats["moved"], stats["marked"], len(items))
    write(repo, path, existing.rstrip("\n") + "\n" + row)


def names(group) -> str:
    return (", ".join("`%s`" % inventory.plain_name(s["qualname"]) for s in group[:8]) + (" ..." if len(group) > 8 else "")) or "-"


def report(diff, stats, items, open_items, found_markers, baseline, label, applied, reads=None, recovered=False) -> str:
    files = diff["files"]
    since = ("No baseline was recorded: the old version of each file is the one its pages record (`<!-- cites "
             "path@version -->`), read from the repository's .git" + ("; the baseline is recorded now" if applied else "")
             if recovered else "Baseline recorded %s%s" % (baseline.get("recorded", "?"), " (%s)" % baseline["label"] if baseline.get("label") else ""))
    out = ["# Delta since the analysis last matched the code", "",
           "%s. %s on %s%s." % (since, "Applied" if applied else "Report only, nothing changed", now_iso(), " (%s)" % label if label else ""), "",
           "| Measure | Count |", "| --- | --- |",
           "| Files changed | %d |" % len(diff["changed"]), "| Files added | %d |" % len(diff["added"]),
           "| Files removed | %d |" % len(diff["removed"]), "| Files renamed | %d |" % len(diff["renamed"]),
           "| Functions changed | %d |" % sum(len(d["changed"]) for d in files.values()),
           "| Functions added | %d |" % sum(len(d["added"]) for d in files.values()),
           "| Functions removed | %d |" % sum(len(d["removed"]) for d in files.values()),
           "| Functions only moved | %d |" % sum(len(d["moved"]) for d in files.values()),
           "| Routes added, removed | %d, %d |" % (sum(len(d["routes_added"]) for d in files.values()),
                                                  sum(len(d["routes_removed"]) for d in files.values())),
           "| Citations %s to new lines | %d |" % ("moved" if applied else "that will move", stats["moved"]),
           "| Card citations %s with their code (found by stamp) | %d |" % ("moved" if applied else "that will move", stats.get("anchored", 0)),
           "| Citations %s for a recheck | %d |" % ("marked" if applied else "that will be marked", stats["marked"]),
           "| Work items open | %d |" % len(open_items), ""]
    if diff["renamed"]:
        out += ["## Renamed", "", "| From | To |", "| --- | --- |"] + ["| `%s` | `%s` |" % (inventory.plain_name(a), inventory.plain_name(b))
                                                                       for a, b in sorted(diff["renamed"].items())] + [""]
    for title, key in (("Files added (next.py hands these out as packets)", "added"), ("Files removed", "removed")):
        if diff[key]:
            out += ["## " + title, ""] + ["- `%s`" % inventory.plain_name(p) for p in diff[key]] + [""]
    if files:
        out += ["## Changed files", "", "| File | Changed | Added | Removed | Only moved |", "| --- | --- | --- | --- | --- |"]
        for path in sorted(files):
            d = files[path]
            out.append("| `%s` | %s | %s | %s | %d |" % (inventory.plain_name(path), names(d["changed"]), names(d["added"]), names(d["removed"]), len(d["moved"])))
        out.append("")
    out += ["## Work for the analysis", ""]
    if not applied:
        out += ["Run `delta.py --apply` to move the citations and record this work; next.py then hands it out.", ""]
    rows = open_items if applied else items
    out += ["- %s `%s` %s" % (i["kind"], inventory.plain_name(i["path"]), inventory.plain_name(i.get("qualname") or ("%s %s" % ("/".join(i.get("methods", [])), i.get("route", "")))))
            for i in rows] or ["None."]
    changed, readers, mentions = reads or ({}, [], [])
    if changed:
        P = inventory.plain_name
        out += ["", "## Module-level names that changed (%d)" % sum(len(v) for v in changed.values()), "",
                "A value given outside every function changed. Its line numbers did not move the cards below, and their "
                "stamps may still match: re-check every statement they make with the new value (the citations into them "
                "and each page line naming the name %s marked for a recheck)." % ("are" if applied else "will be"), ""]
        out += ["- `%s` in `%s` at line %d" % (P(name), P(path), line) for path, names in sorted(changed.items())
                for name, line in sorted(names.items(), key=lambda kv: kv[1])]
        if readers:
            out += ["", "### Cards to re-check: functions that read a changed name (%d)" % len(readers), ""]
            out += ["- re-check: `%s` `%s` (lines %d-%d) reads `%s` at line %s (%s)" % (P(p), P(q), a, b, P(n), ", ".join(map(str, h)), P(w))
                    for p, q, a, b, n, w, h in readers[:200]]
        if mentions:
            out += ["", "### Page lines that name a changed name (%d)" % len(mentions), ""]
            out += ["- %s:%d names `%s` (%s)" % (P(d), n, P(name), P(w)) for d, n, name, w in mentions[:200]]
        out.append("")
    if found_markers:
        out += ["", "## Citations waiting for a recheck (%d)" % len(found_markers), ""] + ["- %s:%d" % (inventory.plain_name(d), n) for d, n, _ in found_markers[:200]]
    return "\n".join(out) + "\n"


# ---------- what next.py asks ----------

def pending_work(repo: str, analysis: str, excludes, check_drift: bool = True):
    """None without a baseline; else {"drift": bool, "items": [...], "markers": [...], "knowledge": bool, "now": snapshot}."""
    analysis_abs = os.path.join(repo, analysis)
    path = os.path.join(analysis_abs, "ledger", "baseline.json")
    if not os.path.isfile(path):
        return None
    baseline = load_baseline(path)
    now = snapshot(repo, analysis, baseline.get("excludes", excludes))
    drift = check_drift and {p: e["sha"] for p, e in now.items()} != {p: e["sha"] for p, e in baseline["files"].items()}
    docs = coverage.load_docs(analysis_abs)
    behind_pages = stale_records(docs, now) if check_drift else []
    page_for = pages_by_source(docs)
    all_sections = [(d, t, b, lvl) for d, text in docs.items() for t, lvl, b, _ in coverage.sections(text)]
    rules = coverage.DEPTHS[baseline.get("depth", "deep")]
    items = [i for i in baseline.get("pending", []) if is_open(i, now, docs, page_for, all_sections, rules)]
    graph = os.path.join(analysis_abs, "knowledge", "graph.json")
    knowledge = bool(baseline.get("knowledge_after")) and (
        not os.path.isfile(graph) or os.path.getmtime(graph) < baseline["knowledge_after"])
    return {"drift": drift, "behind_pages": behind_pages, "items": items, "markers": markers(docs), "knowledge": knowledge, "docs": docs,
            "now": now, "page_for": page_for, "label": baseline.get("label"), "rules": rules}


# ---------- no baseline: each page's own records (final audit 1.12.2, FIN-A1) ----------
# A partial analysis (a large run stopped before Finish) has no ledger/baseline.json, but each page records, per cited
# file, the Git blob id of the version its citations count lines in. That version is read from the repository's own .git
# (gitlocal.py of tracking-codebase-changes: read-only, confined to the repository, size-capped; no git command), and the
# update runs exactly as with a baseline. A version that cannot be read marks every citation of that file, with the reason.

TRACK_SCRIPTS = os.path.join(os.path.dirname(os.path.dirname(HERE)), "tracking-codebase-changes", "scripts")


def git_reader(repo: str):
    """(read(blob id) -> bytes or None, why a version is not readable). The reason goes into recheck markers, so it
    never holds a path of this machine."""
    if not os.path.isfile(os.path.join(TRACK_SCRIPTS, "gitlocal.py")):
        return None, "is not readable: gitlocal.py (tracking-codebase-changes) is not installed next to this skill"
    if not os.path.exists(os.path.join(repo, ".git")):
        return None, "is not readable: the repository has no .git folder"
    if TRACK_SCRIPTS not in sys.path:
        sys.path.insert(0, TRACK_SCRIPTS)
    import gitlocal  # noqa: E402  (the sibling skill's reader)
    try:
        store = gitlocal.Repo(repo)
    except (gitlocal.GitError, OSError, ValueError, zlib.error):
        return None, "is not readable: the repository's .git cannot be read here"

    def read(blob):
        try:
            return store.blob(blob)
        except (gitlocal.GitError, OSError, ValueError, IndexError, zlib.error):
            return None
    return read, "is not readable: it is not in .git (garbage-collected, or written in another clone)"


def cited_files(text: str, now: dict) -> set:
    """Files on disk a page cites (a bare file name counts when exactly one file has it)."""
    out = set()
    for match in coverage.CITATION.finditer(text):
        path = coverage.strip_dot(match.group(1).replace("\\", "/"))
        if path not in now and "/" not in path:
            cands = [p for p in now if os.path.basename(p) == path]
            path = cands[0] if len(cands) == 1 else path
        if path in now:
            out.add(path)
    return out


def no_baseline_state(repo: str, analysis: str, excludes, docs=None, now=None) -> dict:
    """What the pages' records say when there is no baseline:
    citing      pages that cite a file on disk
    unrecorded  pages that cite a file without a record of its version
    stale       {path: pages} whose recorded version is not the file on disk, or whose file is gone
    records     record lines found."""
    analysis_abs = os.path.join(repo, analysis)
    now = snapshot(repo, analysis, excludes) if now is None else now
    docs = coverage.load_docs(analysis_abs) if docs is None else docs
    citing, unrecorded, stale, records = set(), set(), {}, 0
    for doc, text in docs.items():
        if doc in NOT_REWRITTEN:
            continue
        if "\n<<<<<<< " in "\n" + text:
            text = ours_side(text)
        have = page_records(text)
        records += len(have)
        for path, blob in have.items():
            if path in now:
                if now[path].get("blob") != blob:
                    stale.setdefault(path, set()).add(doc)
            elif not os.path.isfile(os.path.join(repo, path)):  # gone (a file only left out of scope is not a change)
                stale.setdefault(path, set()).add(doc)
        cited = cited_files(text, now)
        if cited:
            citing.add(doc)
            if cited - set(have):
                unrecorded.add(doc)
    return {"now": now, "docs": docs, "citing": sorted(citing), "unrecorded": sorted(unrecorded), "stale": stale, "records": records}


PLAN_DOCS = ("progress.md",)  # the plan: written against the code on disk in the same session that records the baseline


def baseline_label(state: dict):
    """The label to record a baseline under when there is none, or None when it cannot be recorded (pages cite code that
    changed, or cite it without a record). No page but the plan cites code: `start` (re-check: a plan whose progress.md
    cites code, as Pass 2 asks, is still the start of the run). Every record matches the code: `pages matched the code`."""
    if not state["citing"] or (not state["stale"] and set(state["citing"]) <= set(PLAN_DOCS)):
        return "start"
    if not (state["stale"] or state["unrecorded"]):
        return "pages matched the code"
    return None


def unknown_entry(entry, why: str) -> dict:
    """An old version that is not known: every citation into it is marked, every card of the file is work."""
    return {"sha": "-", "blob": "", "kind": (entry or {}).get("kind", "source"), "lines": 0, "binary": False, "unknown": why}


def recovered_old(docs, now: dict, read, why: str) -> dict:
    """The code the pages were written against, file by file, from their records. A file cited by no record keeps no
    known version; a file nobody cites is taken as unchanged (it has no page to be stale; next.py gives it packets)."""
    versions, cited = {}, set()
    for doc, text in docs.items():
        if doc in NOT_REWRITTEN:
            continue
        for path, blob in page_records(text).items():
            versions.setdefault(path, {})
            versions[path][blob] = versions[path].get(blob, 0) + 1
        cited |= cited_files(text, now)
    old = dict(now)
    for path in sorted(cited - set(versions)):
        old[path] = unknown_entry(now.get(path), "no page records which version of this file it was written against")
    for path, blobs in sorted(versions.items()):
        current = (now.get(path) or {}).get("blob")
        others = [b for b in blobs if b != current]
        if not others:
            continue
        blob = max(others, key=lambda b: (blobs[b], b))  # pages written at different times: the most cited version
        raw = read(blob) if read else None
        old[path] = entry_from_bytes(path, raw) if raw is not None else unknown_entry(now.get(path), "%s %s" % (blob[:12], why))
    return old


NO_RECORDS = ("no ledger/baseline.json, and the pages carry no <!-- cites path@version --> records: which code they describe "
              "cannot be measured. If the code has not changed since they were written: --init --label NAME. If it has: "
              "use tracking-codebase-changes if installed and the old revision is confirmed, or get a reliable list of "
              "changed files and use --init --changed FILE --label NAME. If neither is available, preserve the existing "
              "analysis and use a separate folder (references/delta.md)")


def recover(repo: str, analysis: str, excludes, rules: dict, apply: bool, label: str, read=None, why=None, extra=None):
    """run_delta with each file's old version taken from the pages' records, for an analysis without a baseline.
    None when no page carries a record (nothing to measure against: the caller says so). With apply, the baseline is
    recorded once every page is placed."""
    analysis_abs = os.path.join(repo, analysis)
    docs = coverage.load_docs(analysis_abs)
    now = snapshot(repo, analysis, excludes)
    state = no_baseline_state(repo, analysis, excludes, docs, now)
    if not state["records"]:
        return None
    if why is None:
        read, why = git_reader(repo)

    def hashes_of(blob):
        raw = read(blob) if read else None
        text = inventory.decode(raw) if raw is not None else None
        return inventory.line_hashes(text) if text is not None else None
    old = recovered_old(docs, now, read, why)
    baseline = {"label": "", "pending": [], "excludes": excludes, "recorded": "-", "recovered": True}
    result = run_delta(repo, analysis, baseline, old, now, rules, apply, label, extra, hashes_of, unreadable=why)
    result["unknown"] = {p: e["unknown"] for p, e in old.items() if e.get("unknown")}
    return result


def init_baseline(repo: str, analysis: str, excludes, depth: str, label: str, write_records: bool = True, by: str = "") -> dict:
    """Record the code on disk as the code the analysis describes (ledger/baseline.json) and, with write_records, give
    each page its records. Never replaces a baseline: the caller checks there is none."""
    analysis_abs = os.path.join(repo, analysis)
    baseline_path = os.path.join(analysis_abs, "ledger", "baseline.json")
    if os.path.isfile(baseline_path):
        raise ValueError("ledger/baseline.json exists")
    now = snapshot(repo, analysis, excludes)
    if write_records:
        texts, _stats = rewrite_docs(coverage.load_docs(analysis_abs), now, now, {}, {})
        for doc, text in texts.items():
            write(repo, os.path.join(analysis_abs, doc), text)
    write_gitattributes(repo, analysis_abs)
    baseline = {"tool": TOOL, "recorded": now_iso(), "label": label, "excludes": excludes, "depth": depth,
                "pending": [], "files": now, "knowledge_after": None}
    if by:
        baseline["recorded_by"] = by
    write(repo, baseline_path, json.dumps(baseline, indent=0))
    return now


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--repo", default=".")
    parser.add_argument("--analysis", default="codebase-analysis")
    parser.add_argument("--depth", choices=sorted(coverage.DEPTHS), default="deep")
    parser.add_argument("--exclude", action="append", default=[])
    parser.add_argument("--label", default="", help="a name for the code now, as the person gives it (branch, tag, date)")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--init", action="store_true", help="record the fingerprint of the code the analysis describes now")
    mode.add_argument("--apply", action="store_true", help="move citations, mark the rest, record the work")
    parser.add_argument("--changed", default=None, help="with --init: list of paths changed since the analysis")
    args = parser.parse_args()

    repo = os.path.abspath(args.repo)
    analysis = coverage.strip_dot(args.analysis.replace("\\", "/")).strip("/")
    if os.path.isabs(args.analysis) or ".." in analysis.split("/") or analysis in ("", "."):
        inventory.fail("--analysis must be a folder inside the repository, given relative to it")
    analysis_abs = os.path.join(repo, analysis)
    if not os.path.isdir(analysis_abs):
        inventory.fail("analysis folder not found: " + analysis)
    if args.changed and not args.init:
        inventory.fail("--changed goes with --init")
    rules = coverage.DEPTHS[args.depth]
    excludes = [coverage.strip_dot(e.replace("\\", "/")).strip("/") for e in args.exclude]
    baseline_path = os.path.join(analysis_abs, "ledger", "baseline.json")
    docs = coverage.load_docs(analysis_abs)

    if args.init:
        if os.path.isfile(baseline_path):
            return refresh_baseline(repo, analysis, analysis_abs, baseline_path, args)
        now = snapshot(repo, analysis, excludes)
        items, diff = [], {"changed": [], "added": [], "removed": [], "renamed": {}, "files": {}}
        texts, stats = rewrite_docs(docs, now, now, {}, {})  # the pages match this code: record it on each page
        if args.changed:
            changed, deleted, renamed = parse_changed(args.changed)
            # Without the old fingerprint nothing can be moved: every citation into a listed file is marked.
            old = {p: {"sha": "-"} for p in set(now) | deleted | set(renamed)}
            maps = {p: (None, {}) for p in deleted}
            maps.update({a: (b, {}) for a, b in renamed.items() if b in now})
            maps.update({p: (p, {}) for p in changed if p in now})
            texts, stats = rewrite_docs(docs, old, now, maps, {a: b for a, b in renamed.items() if b in now})
            touched = sorted({p for p in changed if p in now} | {b for b in renamed.values() if b in now})
            for p in touched:
                items += [{"kind": "card", "path": p, "qualname": s["qualname"], "why": "listed as changed"}
                          for s in now[p].get("symbols", []) if needs_card(p, s, rules)]
                items += [{"kind": "endpoint", "path": p, "methods": r["methods"], "route": r["path"],
                           "handler": r["handler"], "why": "listed as changed"}
                          for r in now[p].get("routes", []) if r["methods"] != ["UI"]]
            items += [{"kind": "remove-file", "path": p} for p in sorted(deleted) if p not in now]
            diff.update({"changed": touched, "removed": sorted(deleted - set(now)), "renamed": renamed})
        for doc, text in texts.items():
            write(repo, os.path.join(analysis_abs, doc), text)
        write_gitattributes(repo, analysis_abs)
        baseline = {"tool": TOOL, "recorded": now_iso(), "label": args.label, "excludes": excludes,
                    "depth": args.depth, "pending": items, "files": now,
                    "knowledge_after": datetime.datetime.now().timestamp() if args.changed and (items or stats["marked"]) else None}
        write(repo, baseline_path, json.dumps(baseline, indent=0))
        if args.changed:
            log_row(repo, analysis_abs, "(analysis)", args.label, diff, stats, items)
        print("ok: recorded the fingerprint of %d files%s" % (len(now), " (%s)" % args.label if args.label else ""))
        if args.changed:
            print("%d citations marked for a recheck, %d paths renamed, %d work items" % (stats["marked"], stats["renamed"], len(items)))
            print_next(repo, analysis, args.depth, excludes)
        print("wrote " + os.path.relpath(baseline_path, repo))
        return

    if not os.path.isfile(baseline_path):
        # A partial analysis (no Finish yet): each page's records say which version of the code it describes (FIN-A1).
        result = recover(repo, analysis, excludes, rules, args.apply, args.label)
        if result is None:
            inventory.fail(NO_RECORDS)
        print("no baseline yet: the old version of each file is the one its pages record (<!-- cites -->), read from .git")
        for path, why in sorted(result["unknown"].items())[:20]:
            print("version unknown, every citation %s: %s (%s)" % ("marked" if args.apply else "will be marked", inventory.plain_name(path), why))
        print_summary(repo, analysis, result, args.apply, args.depth, excludes)
        if args.apply:
            print("wrote " + os.path.relpath(baseline_path, repo))
        return
    baseline = load_baseline(baseline_path)
    excludes = baseline.get("excludes", excludes)
    now = snapshot(repo, analysis, excludes)
    result = run_delta(repo, analysis, baseline, baseline["files"], now, rules, args.apply, args.label)
    print_summary(repo, analysis, result, args.apply, args.depth, excludes)


def refresh_baseline(repo, analysis, analysis_abs, baseline_path, args) -> None:
    """--init on a tracked analysis: name the code again (discover.py records the baseline with the plan, or next.py with the first packet, labelled
    start), only while the code is still the code the baseline holds. It never overwrites a baseline the code moved from."""
    if args.changed:
        inventory.fail("ledger/baseline.json exists: --changed is for an analysis without one. Run without --init to see the delta")
    baseline = load_baseline(baseline_path)
    work = pending_work(repo, analysis, baseline.get("excludes", []))
    if work["drift"] or work["behind_pages"]:
        inventory.fail("ledger/baseline.json exists and the code changed since it was recorded (%s): run --apply first; "
                       "--init never overwrites a baseline the code has moved from" % (baseline.get("label") or baseline.get("recorded", "?")))
    was = baseline.get("label") or "-"
    baseline.update({"label": args.label or baseline.get("label", ""), "recorded": now_iso(), "tool": TOOL})
    baseline.pop("recorded_by", None)
    added = record_new_pages(repo, analysis_abs, work["docs"], work["now"])
    write(repo, baseline_path, json.dumps(baseline, indent=0))
    print("ok: the code still matches ledger/baseline.json; label %s (was %s), %d open work items kept, %d pages given records"
          % (baseline["label"] or "-", was, len(baseline.get("pending", [])), added))
    print("wrote " + os.path.relpath(baseline_path, repo))


def run_delta(repo, analysis, baseline, old, now, rules, apply, label, extra=None, hashes_of=None, unreadable=""):
    """Compare old with now; with apply, rewrite citations, record the work and log it. Returns the result.
    A baseline marked "recovered" (recover()) is not a recorded one: old comes from the pages' records."""
    analysis_abs = os.path.join(repo, analysis)
    baseline_path = os.path.join(analysis_abs, "ledger", "baseline.json")
    recovered = bool(baseline.pop("recovered", False))
    docs = coverage.load_docs(analysis_abs)
    diff = compare(old, now)
    maps = {p: (p, line_map(old[p], now[p])) for p in diff["changed"]}
    maps.update({a: (b, line_map(old[a], now[b])) for a, b in diff["renamed"].items()})
    maps.update({p: (None, {}) for p in diff["removed"]})
    changed = changed_module_names(repo, diff, old, now)
    readers = readers_of(repo, changed, now)
    mentions = name_mentions(docs, changed)
    texts, stats = rewrite_docs(docs, old, now, maps, diff["renamed"], hashes_of, readers, changed, unreadable)
    items = merge(carry_over(baseline.get("pending", []), diff, now), items_from(diff, now, rules))
    for item in items:  # a file whose old version is unknown: each card is checked against the code, not written anew
        if item.get("why") == "added" and (old.get(item["path"]) or {}).get("unknown"):
            item["why"] = "the version its page describes is unknown: check it against the code"
    if apply:
        label_from = baseline.get("label", "")
        pages_changed = any(docs.get(doc) != text for doc, text in texts.items())
        for doc, text in texts.items():
            write(repo, os.path.join(analysis_abs, doc), text)
        docs.update(texts)
        write_gitattributes(repo, analysis_abs)
        anything = bool(diff["changed"] or diff["added"] or diff["removed"] or diff["renamed"])
        depth = next(name for name, settings in coverage.DEPTHS.items() if settings == rules)
        baseline.update({"tool": TOOL, "recorded": now_iso(), "files": now, "pending": items, "depth": depth,
                         "label": label or baseline.get("label", ""), "excludes": baseline.get("excludes", [])})
        baseline.update(extra or {})
        if anything or pages_changed:
            baseline["knowledge_after"] = datetime.datetime.now().timestamp()
        if anything:
            log_row(repo, analysis_abs, label_from, label, diff, stats, items)
        write(repo, baseline_path, json.dumps(baseline, indent=0))
    page_for = pages_by_source(docs)
    all_sections = [(d, t, b, lvl) for d, text in docs.items() for t, lvl, b, _ in coverage.sections(text)]
    open_items = [i for i in items if is_open(i, now, docs, page_for, all_sections, rules)]
    text = report(diff, stats, items, open_items, markers(docs), baseline, label, apply, (changed, readers, mentions), recovered)
    write(repo, os.path.join(analysis_abs, "ledger", "delta.md"), text)
    return {"diff": diff, "stats": stats, "items": items, "open": open_items, "page_for": page_for, "docs": docs,
            "readers": readers, "mentions": mentions, "changed_names": changed}


def print_next(repo, analysis, depth, excludes):
    script = os.path.join(HERE, "next.py").replace(os.sep, "/")
    command = ["python3", "-I", script, "--repo", repo.replace(os.sep, "/"),
               "--analysis=" + analysis, "--depth", depth]
    command.extend("--exclude=" + path for path in excludes)
    print("next: " + shlex.join(command))


def print_summary(repo, analysis, result, applied, depth, excludes=()) -> None:
    diff, stats = result["diff"], result["stats"]
    functions = sum(len(d["changed"]) for d in diff["files"].values())
    print("files: %d changed, %d added, %d removed, %d renamed; functions changed: %d"
          % (len(diff["changed"]), len(diff["added"]), len(diff["removed"]), len(diff["renamed"]), functions))
    print("citations: %d %s, %d %s" % (stats["moved"] + stats.get("anchored", 0), "moved" if applied else "would move",
                                         stats["marked"], "marked for a recheck" if applied else "would be marked"))
    print("work items open: %d" % len(result["open"]))
    if stats.get("conflicted"):
        print("pages left untouched, they hold a merge conflict a person must resolve: " + ", ".join(stats["conflicted"]))
    print("wrote " + os.path.relpath(os.path.join(repo, analysis, "ledger", "delta.md"), repo))
    if applied:
        print_next(repo, analysis, depth, excludes)
    elif functions or diff["added"] or diff["removed"] or diff["renamed"] or diff["changed"]:
        print("next: run again with --apply")


if __name__ == "__main__":
    main()
