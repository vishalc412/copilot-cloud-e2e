#!/usr/bin/env python3
"""Components of a codebase analysis: the plan, which file belongs where, and calls between components.

Imported by discover.py, next.py and coverage.py; not run on its own.

- The plan is the table (or list) under `## Components` in `<analysis>/progress.md`, which a
  person approves in pass 2. Each component names its folders or files in backticks.
- `<analysis>/components.json` is the catalog discover.py writes from that plan. next.py and
  coverage.py read the catalog, never the free text, so every run agrees on who owns what.
- A file belongs to the component with the longest matching path: `services/` and
  `services/orders/` can both be components. The same path claimed by two components is an error.
- A Python call from one component into another needs an import in its scope and one matching
  repository declaration. Library calls, unresolved receivers and other languages are left out.

Standard library only; never imports or runs repository code.
"""

from __future__ import annotations

import ast
import fnmatch
import json
import os
import re
import symtable
import sys

sys.dont_write_bytecode = True

import inventory  # noqa: E402

CATALOG = "components.json"
NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,39}$")  # the label bible/<name> must fit GitHub's 50 characters
WINDOWS_RESERVED = {"con", "prn", "aux", "nul"} | {"com%d" % i for i in range(1, 10)} | {"lpt%d" % i for i in range(1, 10)}
RESERVED = {"api", "data-dictionary", "plan", "assemble"}  # shared LLD folders and whole-analysis issue names
BACKTICK = re.compile(r"`([^`\n]+)`")


class PlanError(Exception):
    """The plan in progress.md cannot be used as it is; the message says why."""


def norm(path: str) -> str:
    path = path.replace("\\", "/").strip().strip("`")
    path = path.split(":")[0] if re.search(r":\d", path) else path
    while path.startswith("./"):
        path = path[2:]
    return path


def owned_prefixes(name: str):
    """The analysis paths a component may write while it runs on its own."""
    return ("lld/%s/" % name, "lld/api/%s/" % name, "ledger/components/%s/" % name)


def read_analysis_input(repo: str, path: str):
    """Read an optional bounded, regular analysis file. Reject unsafe paths before reading."""
    path = inventory.safe_target(repo, path)
    if not os.path.lexists(path):
        return None
    text, reason = inventory.read_text_why(path)
    if text is None:
        inventory.fail("cannot read %s: %s" % (inventory.plain_name(os.path.relpath(path, repo)), reason))
    return text


def read_analysis_json(repo: str, path: str):
    """A JSON object, or None for a missing file or an invalid object."""
    text = read_analysis_input(repo, path)
    if text is None:
        return None
    try:
        data = json.loads(text)
    except (ValueError, RecursionError):
        return None
    return data if isinstance(data, dict) else None


def read_plan_text(repo: str, analysis_abs: str) -> str:
    """Read progress.md, including UTF-16 with a byte-order mark as Windows editors write."""
    text = read_analysis_input(repo, os.path.join(analysis_abs, "progress.md"))
    return (text or "").removeprefix("\ufeff")


def plan_section(text: str):
    match = re.search(r"^##\s+Components\s*$", text, re.M)
    if not match:
        return None
    rest = text[match.end():]
    nxt = re.search(r"^##\s", rest, re.M)
    return rest[:nxt.start()] if nxt else rest


def parse_plan(text: str):
    """[(name, [paths])] from the `## Components` section, or None when there is no such section.
    A table needs a column whose header says component and one that says folder, file or path;
    without a table, list lines `- `name`: `path`, `path`` are read instead."""
    section = plan_section(text)
    if section is None:
        return None
    table, bullets, header = [], [], None
    for line in section.splitlines():
        stripped = line.strip()
        if stripped.startswith("|"):
            cells = [c.strip() for c in stripped.strip("|").split("|")]
            if header is None:
                header = [c.lower() for c in cells]
                continue
            if set("".join(cells)) <= set("-: "):
                continue
            name_col = next((i for i, h in enumerate(header) if "component" in h), None)
            path_col = next((i for i, h in enumerate(header) if any(w in h for w in ("folder", "file", "path"))), None)
            if name_col is None or path_col is None or max(name_col, path_col) >= len(cells):
                continue
            names = BACKTICK.findall(cells[name_col]) or [cells[name_col].strip("* ")]
            table.append((names[0].strip(), [norm(p) for p in BACKTICK.findall(cells[path_col])]))
            continue
        header = None
        match = re.match(r"^[-*]\s+\**`([^`]+)`\**\s*[:—-]\s*(.*)$", stripped)
        if match:
            bullets.append((match.group(1).strip(), [norm(p) for p in BACKTICK.findall(match.group(2))]))
    return table or bullets


def matches(path: str, pattern: str) -> int:
    """How specific the match is (the pattern's length), or -1 when the path is not covered."""
    pattern = pattern.rstrip("/")
    if not pattern:
        return -1
    if any(ch in pattern for ch in "*?["):
        return len(pattern) if fnmatch.fnmatchcase(path, pattern) or fnmatch.fnmatchcase(path, pattern + "/*") else -1
    return len(pattern) if path == pattern or path.startswith(pattern + "/") else -1


def assign(path: str, rows):
    """(component, [other components tied at the same specificity]) for one file."""
    best, ties, length = None, [], -1
    for name, paths in rows:
        score = max([matches(path, p) for p in paths] or [-1])
        if score < 0:
            continue
        if score > length:
            best, ties, length = name, [], score
        elif score == length and name != best:
            ties.append(name)
    return best, ties


def planned_files(files):
    """The files a component plan must place: source files that have lines and are not stylesheets or markup."""
    return [f for f in files if f["kind"] == "source" and not f["binary"] and f["lines"] > 0
            and f["lang"] not in ("css", "html")]


def name_problem(name):
    """Why a name cannot become a component folder, branch, label and issue file."""
    if not isinstance(name, str) or not NAME.fullmatch(name) or ".." in name or name.endswith(".") or name.lower().endswith(".lock"):
        return "use 1 to 40 letters, digits, dots, dashes or underscores, no `..`, not ending in `.` or `.lock`"
    if name.lower().split(".")[0] in WINDOWS_RESERVED:
        return "reserved device name on Windows"
    if name.lower() in RESERVED:
        return "reserved for a shared analysis folder or issue"
    return None


def catalog_names(entries):
    """Return usable catalog names or None for malformed, unsafe or duplicate entries."""
    names, seen = [], set()
    for entry in entries:
        name = entry.get("name") if isinstance(entry, dict) else None
        if name_problem(name) or name.lower() in seen:
            return None
        names.append(name)
        seen.add(name.lower())
    return names


def check_plan(rows, files, skipped=lambda path: False):
    """Raise PlanError listing every problem: bad names, duplicates, overlaps, files with no component."""
    problems, seen = [], set()
    if not rows:
        problems.append("the `## Components` section has no table rows with a component name and its folders or files in backticks")
    for name, paths in rows:
        problem = name_problem(name)
        if problem:
            problems.append("component name `%s`: %s" % (name, problem))
        if name.lower() in {n.lower() for n in seen} and name not in seen:
            problems.append("component `%s` differs from another only in letter case (folders clash on Windows and macOS)" % name)
        if name in seen:
            problems.append("component `%s` is listed twice" % name)
        seen.add(name)
        if not paths:
            problems.append("component `%s` names no folder or file in backticks" % name)
    owners = {}
    for name, paths in rows:
        for p in paths:
            owners.setdefault(p.rstrip("/"), []).append(name)
    for p, names in sorted(owners.items()):
        if len(set(names)) > 1:
            problems.append("`%s` is claimed by %s" % (p, " and ".join("`%s`" % n for n in sorted(set(names)))))
    unplaced = []
    for f in planned_files(files):
        best, ties = assign(f["path"], rows)
        if ties:
            problems.append("`%s` is claimed by %s at the same level" % (f["path"], " and ".join("`%s`" % n for n in [best] + ties)))
        elif best is None and not skipped(f["path"]):
            unplaced.append(f["path"])
    placed = {assign(f["path"], rows)[0] for f in planned_files(files)}
    for name, paths in rows:
        if paths and name not in placed:
            problems.append("component `%s` has no source file: its paths (%s) match nothing, or another component's longer path "
                            "takes every file" % (name, ", ".join("`%s`" % p for p in paths)))
    if unplaced:
        problems.append("%d source files are not in any component (add them to a component, or list them in "
                        "ledger/not-documented.md with a reason): %s" % (len(unplaced), ", ".join("`%s`" % p for p in unplaced[:20])
                                                                         + (" ..." if len(unplaced) > 20 else "")))
    if problems:
        raise PlanError("\n".join("- " + p for p in problems))


def load_catalog(repo: str, analysis_abs: str):
    """The catalog dict, or None for a missing catalog or an invalid object."""
    data = read_analysis_json(repo, os.path.join(analysis_abs, CATALOG))
    entries = data.get("components") if data else None
    if not isinstance(entries, list) or catalog_names(entries) is None:
        return None
    for entry in entries:
        paths = entry.get("paths", [])
        if not isinstance(paths, list) or any(not isinstance(path, str) for path in paths):
            return None
    return data


def rows_of(catalog):
    return [(c["name"], c.get("paths", [])) for c in catalog.get("components", [])]


def component_map(files, rows):
    """{path: component} for every file a component covers."""
    out = {}
    for f in files:
        best, _ties = assign(f["path"], rows)
        if best:
            out[f["path"]] = best
    return out


def python_module(path):
    """The module path under the repository root, including a package's __init__.py."""
    parts = path[:-3].split("/")
    return tuple(parts[:-1] if parts[-1] == "__init__" else parts)


def scope_nodes(body):
    """Walk statements in this scope, leaving nested scopes to their own bindings."""
    pending = list(reversed(body))
    while pending:
        node = pending.pop()
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda,
                             ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)):
            continue
        yield node
        pending.extend(reversed(list(ast.iter_child_nodes(node))))


def import_bindings(body, scope, path):
    """Map a binding to (spelling prefix, module path, imported member, line) when unambiguous."""
    direct = {id(node) for node in body}
    found, seen = {}, set()
    package = python_module(path)
    if path.rsplit("/", 1)[-1] != "__init__.py":
        package = package[:-1]
    for node in scope_nodes(body):
        if not isinstance(node, (ast.Import, ast.ImportFrom)):
            continue
        for alias in node.names:
            if alias.name == "*":
                return {}
            imported = tuple(alias.name.split("."))
            prefix = (alias.asname,) if alias.asname else imported
            module, member = imported, ()
            if isinstance(node, ast.ImportFrom):
                if node.level > len(package):
                    continue
                member, prefix = imported, (alias.asname or alias.name,)
                module = tuple(node.module.split(".")) if node.module else ()
                if node.level:
                    module = package[:len(package) - node.level + 1] + module
            name = prefix[0]
            if name not in scope.get_identifiers():
                continue
            symbol = scope.lookup(name)
            if name in seen:
                found.pop(name, None)
            elif id(node) in direct and not (symbol.is_assigned() or symbol.is_parameter()):
                found[name] = (prefix, module, member, node.lineno)
            seen.add(name)
    return found


def call_parts(expr):
    parts = []
    while isinstance(expr, ast.Attribute):
        parts.append(expr.attr)
        expr = expr.value
    return (expr.id, *reversed(parts)) if isinstance(expr, ast.Name) else ()


def imported_calls(tree, scope, path, global_imports, owner="", class_depth=0):
    """Yield each statically bound call and its candidate (module, symbol path) pairs."""
    scopes = {(child.get_name(), child.get_lineno()): child for child in scope.get_children()}
    for decl in tree.body:
        if not isinstance(decl, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        local = scopes.get((decl.name, decl.lineno))
        if local is None:
            continue
        caller = owner + decl.name
        if isinstance(decl, ast.ClassDef):
            if class_depth < 2:
                yield from imported_calls(decl, local, path, global_imports, caller + ".", class_depth + 1)
            continue
        local_imports = import_bindings(decl.body, local, path)
        for node in scope_nodes(decl.body):
            if not isinstance(node, ast.Call):
                continue
            parts = call_parts(node.func)
            if not parts:
                continue
            name = parts[0]
            if name not in local.get_identifiers():
                continue
            symbol = local.lookup(name)
            if symbol.is_global() and not (symbol.is_assigned() or symbol.is_imported()):
                binding = global_imports.get(name)
            else:
                binding = local_imports.get(name)
                if binding and node.lineno < binding[3]:
                    binding = None
            if binding:
                prefix, module, member, _ = binding
                if parts[:len(prefix)] == prefix:
                    attributes = parts[len(prefix):]
                    candidates = ((module, member + attributes),)
                    if member:
                        candidates += ((module + member, attributes),)
                    yield caller, node.lineno, parts[-1], candidates


def cross_calls(repo: str, files, comp_of: dict, is_test=lambda path: False):
    """Cross-component calls with one imported Python target, using source line numbers."""
    python_files = [f for f in files if f["lang"] == "python" and f["path"].endswith(".py")]
    modules = {}
    for f in python_files:
        path = f["path"]
        module = python_module(path)
        roots = (module, module[1:]) if len(module) > 1 and module[0] == "src" else (module,)
        symbols = [s["qualname"] for s in f["symbols"] if s["kind"] in ("function", "method", "class")]
        for root in roots:
            modules.setdefault(root, []).append((path, symbols))

    edges = []
    base = os.path.realpath(repo)
    for f in python_files:
        path = f["path"]
        comp = comp_of.get(path)
        if not comp or is_test(path) or not any(s["kind"] == "imports" and s["imports"] for s in f["symbols"]):
            continue
        full = os.path.abspath(os.path.join(base, path))
        if os.path.commonpath([base, full]) != base or os.path.realpath(full) != full:
            continue
        text = inventory.read_text(full)
        if text is None:
            continue
        try:
            tree = ast.parse(text)
            scope = symtable.symtable(text, path, "exec")
        except (SyntaxError, RecursionError):
            continue
        imports = import_bindings(tree.body, scope, path)
        for caller, line, name, candidates in dict.fromkeys(imported_calls(tree, scope, path, imports)):
            targets = []
            for module, reference in candidates:
                matches = modules.get(module, ())
                if len(matches) != 1:
                    continue
                target_path, symbols = matches[0]
                target = ".".join(reference)
                if symbols.count(target) == 1:
                    targets.append((target_path, target))
            if len(targets) != 1:
                continue
            target_path, target = targets[0]
            target_comp = comp_of.get(target_path)
            if target_comp and target_comp != comp:
                edges.append({"component": comp, "path": path, "caller": caller, "line": line,
                              "target_component": target_comp, "target_path": target_path, "target": target, "name": name})
    return edges
