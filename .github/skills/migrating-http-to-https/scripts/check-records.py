#!/usr/bin/env python3
"""Checks a migration's record folder against the tree it describes (WI-5 of docs/internal/hardening-plan.md).

usage: python3 -I check-records.py --repo <repo> --folder https-migration|tls-migration

Read-only: it reads files, never runs repository code, git, gh or a network call, and prints paths relative
to the repository. Exit 0: clean. Exit 1: findings (each printed as <file>:<line>: <what>). Exit 2: bad usage.

Both folders:
  1. machine paths: no file of the folder holds an absolute path of this machine (a home folder, /private/,
     /var/folders/, a CI runner's work folder, a Windows drive path). tls-migration/local/ is skipped: it is
     never committed. The path itself is not printed. A path whose whole text occurs in a code or configuration
     file of the tree (a Dockerfile's WORKDIR) is a quote of the code and is not reported.
  2. citations: every backticked `path:N` or `path:N-M` in the folder's .md files names a file of the
     repository and lines it has, with one range (`a.py:5,19-20` is two citations: write them apart).
https-migration only (the TLS summary is checked by check.sh, E11):
  3. the summary's first lines (before the first ## heading) hold `Phase: 1|2|3` and `Overall result:`;
     a result starting with "pass" is refused while a table row of the summary says "not run", "fail",
     "skipped" or "not proven", a row of a verification table in the folder gives any result but a pass
     (also "n/a", "pending" or "unknown"), or the "Not proven" table has a row;
  4. every URL under "Successfully Migrated" occurs as https:// in the tree and its http:// form is gone;
     every URL under "Endpoints Remaining on HTTP" still occurs, and each of its lines outside documentation
     carries `TODO: HTTPS not supported` on it or in the three lines above, unless the row says
     `marker: not added (<reason>)`;
  5. every URL under "Changed, live check pending" occurs as https://, its http:// form is gone, and the row
     names the human action;
  6. at Phase 2 or 3, tests-before.txt and tests-after.txt both exist and the test count after is not
     smaller than before;
  7. once changed-files.txt lists a file outside the folder, https-inventory.md holds a line
     `Confirmed by: <who>, <where>`; changed-files.txt missing while the summary says files were changed (Phase 2
     or 3, or a migrated or pending row) is a finding, not a pass.
"""
from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path

FOLDERS = ("https-migration", "tls-migration")
MAX_BYTES = 5 * 1024 * 1024
# Folders never searched as "the tree": records, installed skills, dependencies, build output. The names in
# TREE_SKIP_NAMES are skipped at any depth, TREE_SKIP_ROOT only right under the repository (Perl's carton and
# build folders), the installed-skill folders of every assistant at any depth (as find-http-urls.sh does).
TREE_SKIP_NAMES = {".git", "node_modules", "__pycache__", "codebase-analysis", "tls-migration", "https-migration"}
TREE_SKIP_ROOT = {"vendor", "local", "blib"}
TREE_SKIP_PATHS = tuple(".%s/skills" % a for a in ("github", "agents", "claude", "cursor", "copilot", "codex",
                                                   "windsurf", "gemini"))
DOC_SUFFIXES = (".md", ".txt", ".rst")
MARKER = "TODO: HTTPS not supported"

# Built from parts so this file never holds a home-folder path itself (make-release.sh refuses one).
_BEFORE = r"(?<![A-Za-z0-9._~%-])"
MACHINE_PATHS = (
    ("a home-folder path", re.compile(_BEFORE + "/" + "(?:" + "Users" + "|" + "home" + ")" + r"/[A-Za-z0-9._-]+")),
    ("a /private/ path", re.compile(_BEFORE + r"/private/")),
    ("a /var/folders/ path", re.compile(_BEFORE + r"/var/folders/")),
    ("a CI runner's work folder", re.compile(_BEFORE + r"/runner/work/")),
    ("a Windows drive path", re.compile(r"(?<![A-Za-z0-9])[A-Za-z]:(?:\\|/(?!/))[A-Za-z0-9_.$ -]")),
)

# The whole path a MACHINE_PATHS match starts: up to a space, quote, backtick, bracket or table bar.
PATH_TOKEN = re.compile(r"[^\s`'\"<>|()\[\]{},;]+")


def path_token(line: str, start: int) -> str:
    """The path text a match at `start` begins, without trailing punctuation or slash."""
    found = PATH_TOKEN.match(line, start)
    return (found.group(0) if found else "").rstrip(".:!?/\\")


SOURCE_SUFFIXES = {
    "py", "sh", "bash", "js", "mjs", "cjs", "ts", "tsx", "jsx", "java", "kt", "kts", "scala", "groovy", "gradle",
    "go", "cs", "csproj", "vb", "fs", "pl", "pm", "t", "cgi", "psgi", "rb", "php", "c", "h", "cc", "cpp", "hpp",
    "rs", "swift", "m", "sql", "yml", "yaml", "json", "xml", "toml", "ini", "cfg", "conf", "properties", "env",
    "md", "txt", "rst", "html", "htm", "tpl", "tt", "jsp", "erb", "vue", "svelte", "tf", "hcl", "ps1", "psm1",
    "bat", "cmd", "service", "lock", "csv", "wsdl", "xsd",
}
NO_SUFFIX = {"Dockerfile", "Makefile", "GNUmakefile", "makefile", "Rakefile", "Gemfile", "Vagrantfile",
             "Procfile", "Jenkinsfile", "Containerfile"}
CITATION = re.compile(r"`([^`\s]+?):(\d+(?:-\d+)?(?:,\d+(?:-\d+)?)*)`")
URL = re.compile(r"""https?://[^\s|`'"<>{}*\])]+""")
PASS_BLOCKERS = re.compile(r"^(not run\b|fail(ed)?\b|skipped\b|not proven\b|n/?a\b|not applicable\b)", re.I)
# In a verification table, where each row is one check, a result that is not a pass blocks it as well.
CHECK_BLOCKERS = re.compile(r"^(not run\b|fail(ed)?\b|skipped\b|not proven\b|n/?a\b|not applicable\b|pending\b|"
                            r"unknown\b|error\b|todo\b)", re.I)
TEST_COUNTS = (re.compile(r"\bRan (\d+) tests?\b"), re.compile(r"\bTests run: (\d+)"),
               re.compile(r"\bTests=(\d+)"), re.compile(r"\b(\d+) passed\b"))


class Records:
    def __init__(self, repo: Path, folder: str) -> None:
        self.repo, self.folder = repo, folder
        self.base = repo / folder
        self.findings: list[str] = []
        self._tree: list[tuple[str, list[str]]] | None = None
        self._code: list[str] | None = None
        self.claims_changes = False

    def find(self, where: str, what: str) -> None:
        self.findings.append(f"{where}: {what}")

    # ------------------------------------------------------------------ reading
    def read(self, path: Path) -> str | None:
        return self.load(path)[0]

    def load(self, path: Path) -> tuple[str | None, str]:
        """The file's text, or None and why it is not read (a link, outside, too large, binary, ...)."""
        try:
            if path.is_symlink():
                return None, "a symbolic link (not followed)"
            if not path.resolve().is_relative_to(self.repo):
                return None, "outside the repository"
            if not path.exists():
                return None, "no such file in the repository"
            if not path.is_file():
                return None, "not a plain file"
            if path.stat().st_size > MAX_BYTES:
                return None, f"larger than {MAX_BYTES // (1 << 20)} MB (not read)"
            data = path.read_bytes()
        except (OSError, RuntimeError) as error:
            return None, f"cannot be read ({getattr(error, 'strerror', None) or type(error).__name__})"
        if b"\0" in data[:4096]:
            return None, "a binary file"
        return data.decode("utf-8", errors="replace"), ""

    def rel(self, path: Path) -> str:
        return path.relative_to(self.repo).as_posix()

    def folder_files(self) -> list[Path]:
        found = []
        for root, dirs, files in os.walk(self.base):
            here = Path(root)
            dirs[:] = sorted(d for d in dirs if not (here / d).is_symlink()
                             and not (self.folder == "tls-migration" and here == self.base and d == "local"))
            found += [here / f for f in sorted(files)]
        return found

    def tree(self) -> list[tuple[str, list[str]]]:
        """Every text file of the repository outside the records, as (relative path, lines)."""
        if self._tree is None:
            self._tree = []
            for root, dirs, files in os.walk(self.repo):
                here = Path(root)
                rel_here = here.relative_to(self.repo).as_posix()

                def skipped(d: str) -> bool:
                    rel_d = d if rel_here == "." else f"{rel_here}/{d}"
                    return d in TREE_SKIP_NAMES or (rel_here == "." and d in TREE_SKIP_ROOT) or \
                        (here / d).is_symlink() or \
                        any(rel_d == p or rel_d.endswith("/" + p) for p in TREE_SKIP_PATHS)
                dirs[:] = sorted(d for d in dirs if not skipped(d))
                for name in sorted(files):
                    text = self.read(here / name)
                    if text is not None:
                        self._tree.append((self.rel(here / name), text.splitlines()))
        return self._tree

    # ------------------------------------------------------------------ 1. machine paths
    def in_code(self, token: str) -> bool:
        """Does this path text occur verbatim in a code or configuration file of the tree (documentation not
        counted)? A record quoting a Dockerfile's WORKDIR quotes the code, not this machine."""
        if len(token) < 4:
            return False
        if self._code is None:
            self._code = ["\n".join(lines) for rel, lines in self.tree() if not rel.lower().endswith(DOC_SUFFIXES)]
        return any(token in text for text in self._code)

    def check_machine_paths(self) -> None:
        for path in self.folder_files():
            text = self.read(path)
            if text is None:
                continue
            for number, line in enumerate(text.splitlines(), 1):
                what = next((what for what, pattern in MACHINE_PATHS for match in pattern.finditer(line)
                             if not self.in_code(path_token(line, match.start()))), None)
                if what:
                    self.find(f"{self.rel(path)}:{number}", f"{what} (write paths relative to the repository root; "
                              "name a file outside it by its file name or as $TLS_PRIVATE_DIR/...)")

    # ------------------------------------------------------------------ 2. citations
    @staticmethod
    def looks_like_file(path: str) -> bool:
        if "://" in path or path.startswith(("$", "~")):
            return False
        name = path.rsplit("/", 1)[-1]
        if name in NO_SUFFIX:
            return True
        if "." not in name or re.fullmatch(r"[0-9.]+", name):
            return False
        return "/" in path or name.rsplit(".", 1)[-1].lower() in SOURCE_SUFFIXES

    def check_citations(self) -> None:
        for path in self.folder_files():
            if path.suffix.lower() != ".md":
                continue
            text = self.read(path)
            if text is None:
                continue
            for number, line in enumerate(text.splitlines(), 1):
                for match in CITATION.finditer(line):
                    target, ranges = match.group(1), match.group(2)
                    target = target[2:] if target.startswith("./") else target
                    if not self.looks_like_file(target):
                        continue
                    where, shown = f"{self.rel(path)}:{number}", f"`{target}:{ranges}`"
                    if "," in ranges:
                        self.find(where, f"{shown} holds several ranges: one range per citation")
                        continue
                    if target.startswith("/") or ".." in Path(target).parts:
                        self.find(where, "citation of a path outside the repository")
                        continue
                    lines, why = self.load(self.repo / target)
                    if lines is None:
                        self.find(where, f"{shown}: {why}")
                        continue
                    count = len(lines.splitlines())
                    first, _, last = ranges.partition("-")
                    low, high = int(first), int(last or first)
                    if low < 1 or high < low or high > count:
                        self.find(where, f"{shown}: the file has {count} line(s)")

    # ------------------------------------------------------------------ the summary's tables
    @staticmethod
    def sections(text: str) -> dict[str, list[tuple[int, list[str]]]]:
        """Data rows of each ## section's tables: {heading: [(line number, cells)]}."""
        found: dict[str, list[tuple[int, list[str]]]] = {"": []}
        heading = ""   # rows before the first heading (a verification table with no heading)
        for number, line in enumerate(text.splitlines(), 1):
            if line.startswith("## "):
                heading = line[3:].strip()
                found.setdefault(heading, [])
                continue
            stripped = line.strip()
            if not stripped.startswith("|"):
                continue
            cells = [c.strip() for c in re.split(r"(?<!\\)\|", stripped.strip("|"))]
            if all(re.fullmatch(r":?-{3,}:?", c) for c in cells if c):
                continue
            found[heading].append((number, cells))
        # The first row of each table is its header.
        for heading, rows in found.items():
            found[heading] = rows[1:] if rows else rows
        return found

    @staticmethod
    def section(sections: dict, prefix: str) -> list[tuple[int, list[str]]]:
        return next((rows for heading, rows in sections.items() if heading.lower().startswith(prefix.lower())), [])

    @staticmethod
    def is_placeholder(cells: list[str]) -> bool:
        first = cells[0].strip("`*_ ").lower() if cells else ""
        return not any(c.strip() for c in cells) or first in ("none", "-", "n/a", "")

    def url_lines(self, url: str) -> list[tuple[str, int, list[str]]]:
        """Occurrences of url in the tree at a boundary (http://a/x never matches http://a/xyz)."""
        pattern = re.compile(re.escape(url) + r"(?![A-Za-z0-9_~.-])")
        hits = []
        for rel, lines in self.tree():
            for index, line in enumerate(lines):
                if pattern.search(line):
                    hits.append((rel, index, lines))
        return hits

    @staticmethod
    def row_url(cells: list[str]) -> str | None:
        match = URL.search(cells[0]) if cells else None
        return match.group(0).rstrip("/.,;") if match else None

    def check_switched(self, rows, label: str, where_file: str, remaining: list[str], need_action: bool) -> None:
        for number, cells in rows:
            if self.is_placeholder(cells):
                continue
            where = f"{where_file}:{number}"
            url = self.row_url(cells)
            if not url:
                self.find(where, f"a {label} row names no URL")
                continue
            if not url.startswith("https://"):
                self.find(where, f"{url}: a {label} row must name an https:// URL")
                continue
            if not self.url_lines(url):
                self.find(where, f"{url} does not occur in the tree")
            plain = "http://" + url[len("https://"):]
            left = [f"{rel}:{i + 1}" for rel, i, lines in self.url_lines(plain)
                    if not any(r.startswith(plain) and r != plain and r in lines[i] for r in remaining)]
            if left:
                self.find(where, f"{url} is listed as {label}, but its http:// form is still in "
                          + ", ".join(left[:5]) + (" ..." if len(left) > 5 else ""))
            if need_action and not any(c.strip() for c in cells[1:]):
                self.find(where, f"{url}: the row names no human action")

    def check_summary(self) -> None:
        summary = self.base / "https-migration-summary.md"
        rel = f"{self.folder}/https-migration-summary.md"
        text = self.read(summary)
        if text is None:
            self.find(rel, "no summary file")
            return None
        head = text.split("\n## ", 1)[0]
        phase = re.search(r"^\s*\**\s*Phase:\s*\**\s*([123])\s*\**\s*$", head, re.M)
        result = re.search(r"^\s*Overall result:\s*\**\s*(.+?)\s*\**\s*$", head, re.M | re.I)
        if not phase:
            self.find(rel, "no 'Phase: 1|2|3' line before the first ## heading")
        if not result:
            self.find(rel, "no 'Overall result:' line before the first ## heading")
        elif not re.fullmatch(r"(pass, pending sign-off|pass|not proven|fail)", result.group(1).strip(), re.I):
            self.find(rel, f"'Overall result: {result.group(1)[:40]}' is not one of pass, pass, pending sign-off, "
                      "not proven, fail")
        sections = self.sections(text)
        if result and result.group(1).strip().lower().startswith("pass"):
            blockers = []
            tables = [(rel, sections)] + [(self.rel(p), self.sections(self.read(p) or "")) for p in self.folder_files()
                                          if "verification" in p.name.lower() and p.suffix.lower() == ".md"]
            for file_rel, parsed in tables:
                blocking = PASS_BLOCKERS if file_rel == rel else CHECK_BLOCKERS
                for heading, rows in parsed.items():
                    for number, cells in rows:
                        if heading.lower().startswith("not proven") and not self.is_placeholder(cells):
                            blockers.append(f"{file_rel}:{number} (Not proven)")
                        elif any(blocking.match(c.strip("`*_ ")) for c in cells[1:]):
                            blockers.append(f"{file_rel}:{number}")
            if blockers:
                self.find(rel, "the overall result says pass while a check is not run or failed: " + ", ".join(blockers[:6]))
        self.claims_changes = any(not self.is_placeholder(c) for heading in ("Successfully Migrated",
                                  "Changed, live check pending") for _, c in self.section(sections, heading))
        remaining_rows = self.section(sections, "Endpoints Remaining on HTTP")
        remaining = [u for u in (self.row_url(c) for _, c in remaining_rows if not self.is_placeholder(c)) if u]
        self.check_switched(self.section(sections, "Successfully Migrated"), "migrated", rel, remaining, False)
        self.check_switched(self.section(sections, "Changed, live check pending"), "changed, live check pending", rel,
                            remaining, True)
        for number, cells in remaining_rows:
            if self.is_placeholder(cells):
                continue
            where, url = f"{rel}:{number}", self.row_url(cells)
            if not url:
                self.find(where, "a Remaining on HTTP row names no URL")
                continue
            hits = self.url_lines(url)
            if not hits:
                self.find(where, f"{url} is listed as remaining on HTTP but does not occur in the tree")
                continue
            reason = re.search(r"marker:\s*not added\s*\(([^)]*\S[^)]*)\)", " | ".join(cells), re.I)
            if reason:
                continue
            bare = [f"{r}:{i + 1}" for r, i, lines in hits if not r.lower().endswith(DOC_SUFFIXES)
                    and not any(MARKER in lines[j] for j in range(max(0, i - 3), i + 1))]
            if bare:
                self.find(where, f"{url} stays on HTTP without the '{MARKER}' marker at " + ", ".join(bare[:5])
                          + " (add it, or write 'marker: not added (<reason>)' in the row)")
        return phase.group(1) if phase else None

    # ------------------------------------------------------------------ 6. tests before and after
    @staticmethod
    def test_count(text: str) -> int | None:
        for pattern in TEST_COUNTS:
            found = pattern.findall(text)
            if found:
                return int(found[-1])
        return None

    def check_tests(self, phase: str | None) -> None:
        if phase not in ("2", "3"):
            return
        counts = {}
        for name in ("tests-before.txt", "tests-after.txt"):
            text = self.read(self.base / name)
            if text is None:
                self.find(f"{self.folder}/{name}", f"missing at Phase {phase}")
                continue
            counts[name] = self.test_count(text)
            if counts[name] is None:
                self.find(f"{self.folder}/{name}", "no test count found (Ran N tests, Tests run: N, Tests=N, N passed)")
        before, after = counts.get("tests-before.txt"), counts.get("tests-after.txt")
        if before is not None and after is not None and after < before:
            self.find(f"{self.folder}/tests-after.txt", f"{after} test(s) after the change, {before} before: "
                      "never delete or weaken a test")

    # ------------------------------------------------------------------ 7. confirmation
    def check_confirmed(self, phase: str | None) -> None:
        changed = self.read(self.base / "changed-files.txt")
        if changed is None:
            # Fail closed: the summary says files were changed (Phase 2 or 3, or a migrated or pending row), so the
            # list of changed files, and with it the confirmation check, cannot be skipped.
            if phase in ("2", "3") or self.claims_changes:
                self.find(f"{self.folder}/changed-files.txt", "missing, but the summary says files were changed "
                          f"({'Phase ' + phase if phase in ('2', '3') else 'a migrated or pending row'}): list every "
                          "changed file, one path relative to the repository root per line")
            return
        outside = [line.strip().lstrip("-* ").strip("`") for line in changed.splitlines()]
        outside = [p for p in outside if p and not p.startswith("#") and not p.startswith(self.folder + "/")]
        if not outside:
            return
        inventory = self.read(self.base / "https-inventory.md") or ""
        if not re.search(r"^\s*[-*]?\s*Confirmed by:\s*[^,\s][^,]*,\s*\S", inventory, re.M):
            self.find(f"{self.folder}/https-inventory.md", f"changed-files.txt lists {len(outside)} file(s) outside the "
                      "folder, but the inventory has no line 'Confirmed by: <who>, <where>' (the user's confirmation "
                      "of the inventory before the first edit)")

    def run(self) -> int:
        self.check_machine_paths()
        self.check_citations()
        if self.folder == "https-migration":
            phase = self.check_summary()
            self.check_tests(phase)
            self.check_confirmed(phase)
        for finding in self.findings:
            print(finding)
        if self.findings:
            print(f"records check: {len(self.findings)} finding(s) in {self.folder}/")
            return 1
        note = "" if self.folder == "https-migration" else " (the summary itself is checked by check.sh, E11)"
        print(f"records check: clean, {self.folder}/{note}")
        return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("--repo", required=True)
    parser.add_argument("--folder", required=True, choices=FOLDERS)
    try:
        args = parser.parse_args()
    except SystemExit as stop:
        return 0 if stop.code == 0 else 2  # --help exits 0; bad usage 2
    repo = Path(args.repo).resolve()
    base = repo / args.folder
    if not repo.is_dir() or base.is_symlink() or not base.is_dir():
        print(f"no plain {args.folder}/ folder in the repository", file=sys.stderr)
        return 2
    return Records(repo, args.folder).run()


if __name__ == "__main__":
    sys.exit(main())
