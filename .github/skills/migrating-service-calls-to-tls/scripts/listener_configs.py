"""Readers for listener configuration that is not the service's own code: a proxy beside the
service (nginx, Envoy, stunnel) and a standalone Tomcat's server.xml. Used by the gate (E7,
E12) for the proxy pattern (references/proxy.md) and the legacy Java page
(references/java-legacy.md). Standard library only; nothing here connects anywhere.

Every reader returns one model, the same for every kind:

    {"kind": "nginx", "file": "<relative path>", "files": [every file read, includes too],
     "listeners": [ {inbound listener} ...], "outbound": [ {listener that originates TLS} ...],
     "unreadable": [why a part could not be read], "notes": [...]}

An inbound listener:
    where, listen (as written), host, port, tls (bool), client_auth (need | want | none | no-verify),
    trust, cert, key (paths as written, "" when not set), protocols (as written), floor ("1.2", "1.3",
    "old" or "" when nothing sets it), ciphers, upstreams (where it sends requests: "127.0.0.1:9080",
    "unix:/run/app.sock", "https://inventory:8443"), enforce (True: callers off the allowlist are
    refused; False: written as log-only; None: no allowlist at all), allow_names (set of CNs the
    proxy allows, or None when it names none), sets_headers ({lower-case name: value}),
    removes_headers (set), client_cert_details (Envoy's forward_client_cert_details, "" when unset),
    health_only (bool: every location of the listener serves a health path).

An outbound listener (the app's plain-HTTP calls in, mutual TLS out):
    where, listen, host, port, target (host:port), tls (bool), cert, key, trust, verify (bool),
    verify_name (the name the server certificate is checked against, "" when none), protocols, floor.
"""
from __future__ import annotations

import glob
import json
import os
import re
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

import tlslib

PROXY_KINDS = ("nginx", "envoy", "stunnel")
HEALTH_PATH = re.compile(r"^=?\s*/(?:health|healthz|livez|readyz|ready|live|ping|status)(?:/[\w.-]*)?$")
CN_IN_TEXT = re.compile(r"CN=\\?([A-Za-z0-9][A-Za-z0-9_.\-]*)")


def _rel(repo: Path, path: Path) -> str:
    try:
        return path.resolve().relative_to(repo.resolve()).as_posix()
    except ValueError:
        return str(path)


def _empty(kind: str, file: str) -> dict[str, Any]:
    return {"kind": kind, "file": file, "files": [file], "listeners": [], "outbound": [], "unreadable": [], "notes": []}


def _host_port(listen: str) -> tuple[str, str]:
    """('127.0.0.1', '9080') from '127.0.0.1:9080', ('', '8443') from '8443', ('[::1]', '8443') from '[::1]:8443'."""
    text = str(listen).strip()
    if text.startswith("unix:"):
        return text, ""
    match = re.fullmatch(r"(\[[0-9a-fA-F:]+\]|[^:\s]*)(?::(\d{1,5}))?", text)
    if not match:
        return text, ""
    host, port = match.group(1), match.group(2) or ""
    if not port and host.isdigit():
        return "", host
    return host, port


def protocol_version(text: str) -> str:
    """'old', '1.2', '1.3' or '' (not a protocol name this reader knows, such as Envoy's TLS_AUTO)."""
    word = str(text).strip().strip("\"'").lstrip("+").upper().replace("_", ".")
    if re.fullmatch(r"SSLV[23]|TLSV1|TLSV1\.[01]|TLS1\.[01]|1\.[01]", word):
        return "old"
    if re.fullmatch(r"TLSV1\.2|TLS1\.2|1\.2", word):
        return "1.2"
    if re.fullmatch(r"TLSV1\.3|TLS1\.3|1\.3", word):
        return "1.3"
    return ""


def floor_of(protocols: list[str]) -> str:
    """'old' when any protocol before TLS 1.2 is enabled, else the lowest of 1.2 and 1.3, else '' (nothing written)."""
    found = {protocol_version(item) for item in protocols if str(item).strip()} - {""}
    if "old" in found:
        return "old"
    return min(found) if found else ""


# ---------------------------------------------------------------- nginx

def _nginx_tokens(text: str) -> list[tuple[str, int]]:
    """Words, quoted strings, '{', '}' and ';' with their line numbers; comments left out."""
    tokens: list[tuple[str, int]] = []
    i, line, n = 0, 1, len(text)
    while i < n:
        ch = text[i]
        if ch == "\n":
            line += 1
            i += 1
        elif ch.isspace():
            i += 1
        elif ch == "#":
            while i < n and text[i] != "\n":
                i += 1
        elif ch in "{};":
            tokens.append((ch, line))
            i += 1
        elif ch in "\"'":
            quote, j, word = ch, i + 1, []
            while j < n and text[j] != quote:
                if text[j] == "\\" and j + 1 < n:
                    word.append(text[j + 1])
                    j += 2
                    continue
                if text[j] == "\n":
                    line += 1
                word.append(text[j])
                j += 1
            tokens.append(("".join(word), line))
            i = j + 1
        else:
            j = i
            while j < n and not text[j].isspace() and text[j] not in "{};" and not (text[j] == "#" and j == i):
                j += 1
            tokens.append((text[i:j], line))
            i = j
    return tokens


MAX_NESTING = 64          # blocks inside blocks: deeper is refused, never a RecursionError
MAX_INCLUDE_FILES = 64    # files an nginx config may load through include, counted every time one is loaded
MAX_INCLUDE_DEPTH = 8     # include inside include
MAX_READ_SECONDS = 5.0    # all of one config's includes and globs


class _Unsure(Exception):
    """A part of the allowlist the reader cannot evaluate: the location counts as not guarded."""


def _nginx_tree(tokens: list[tuple[str, int]], start: int = 0, depth: int = 0) -> tuple[list[dict[str, Any]], int]:
    """Directives: {name, args, line, children (None for a simple directive)}."""
    if depth > MAX_NESTING:
        raise ValueError(f"blocks nested more than {MAX_NESTING} deep: the config is not read")
    out: list[dict[str, Any]] = []
    words: list[tuple[str, int]] = []
    i = start
    while i < len(tokens):
        word, line = tokens[i]
        if word == ";":
            if words:
                out.append({"name": words[0][0], "args": [w for w, _ in words[1:]], "line": words[0][1], "children": None})
            words = []
        elif word == "{":
            children, i = _nginx_tree(tokens, i + 1, depth + 1)
            if words:
                out.append({"name": words[0][0], "args": [w for w, _ in words[1:]], "line": words[0][1], "children": children})
            words = []
        elif word == "}":
            return out, i
        else:
            words.append((word, line))
        i += 1
    return out, i


GLOB_CHARS = re.compile(r"[*?\[]")


def _inside(repo: Path, path: Path) -> bool:
    real, top = path.resolve(), repo.resolve()
    return real == top or top in real.parents


def _nginx_load(repo: Path, path: Path, model: dict[str, Any], depth: int = 0,
                budget: dict[str, Any] | None = None, chain: tuple[str, ...] = ()) -> list[dict[str, Any]]:
    """The directives of one file, with include directives replaced by what they include. Bounded: at most
    MAX_INCLUDE_FILES loads, MAX_INCLUDE_DEPTH levels, MAX_READ_SECONDS in all; a pattern that does not start
    inside the repository is never globbed; a file that includes itself is not followed."""
    if budget is None:
        budget = {"loads": 0, "deadline": time.monotonic() + MAX_READ_SECONDS, "stopped": False}
    budget["loads"] += 1
    text = tlslib.read_regular(path, errors="replace")
    tree, _ = _nginx_tree(_nginx_tokens(text))
    relative = _rel(repo, path)
    chain = chain + (str(path.resolve()),)

    def refuse(item: dict[str, Any], why: str) -> None:
        model["unreadable"].append(f"{relative}:{item['line']} includes {item['args'][0]}: {why}: what it sets cannot be read")

    def expand(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
        result = []
        for item in items:
            item["file"] = relative
            if item["name"] == "include" and item["children"] is None and item["args"]:
                pattern = item["args"][0]
                if budget["stopped"]:
                    continue
                if depth >= MAX_INCLUDE_DEPTH:
                    refuse(item, f"includes nested more than {MAX_INCLUDE_DEPTH} deep")
                    continue
                target = pattern if Path(pattern).is_absolute() else str(path.parent / pattern)
                fixed = GLOB_CHARS.split(target, 1)[0]
                start = Path(fixed if not GLOB_CHARS.search(target) else (os.path.dirname(fixed) or "."))
                if not _inside(repo, start):
                    refuse(item, "not a file in the repository")
                    continue
                matches = []
                for found in glob.iglob(target):
                    matches.append(found)
                    if len(matches) > MAX_INCLUDE_FILES or time.monotonic() > budget["deadline"]:
                        break
                if len(matches) > MAX_INCLUDE_FILES or time.monotonic() > budget["deadline"]:
                    refuse(item, f"matches more than {MAX_INCLUDE_FILES} files or takes too long to list")
                    budget["stopped"] = True
                    continue
                inside = [Path(m) for m in sorted(matches) if Path(m).is_file() and _inside(repo, Path(m))]
                if not inside:
                    refuse(item, "not a file in the repository")
                    continue
                for found in inside:
                    if str(found.resolve()) in chain:
                        refuse(item, f"{_rel(repo, found)} includes itself")
                        continue
                    if budget["loads"] >= MAX_INCLUDE_FILES or time.monotonic() > budget["deadline"]:
                        refuse(item, f"more than {MAX_INCLUDE_FILES} file loads or {MAX_READ_SECONDS:g} s for one config")
                        budget["stopped"] = True
                        break
                    if _rel(repo, found) not in model["files"]:
                        model["files"].append(_rel(repo, found))
                    result += _nginx_load(repo, found, model, depth + 1, budget, chain)
                continue
            if item["children"] is not None:
                item["children"] = expand(item["children"])
            result.append(item)
        return result

    return expand(tree)


def _walk(items: list[dict[str, Any]]):
    for item in items:
        yield item
        if item["children"]:
            yield from _walk(item["children"])


def _first(items: list[dict[str, Any]], name: str) -> dict[str, Any] | None:
    found = [i for i in items if i["name"] == name and i["children"] is None]
    return found[-1] if found else None


def _arg(items: list[dict[str, Any]], name: str, inherited: dict[str, Any] | None = None) -> str:
    item = _first(items, name)
    if item is not None:
        return " ".join(item["args"])
    return (inherited or {}).get(name, "")


NGINX_INHERITED = ("ssl_certificate", "ssl_certificate_key", "ssl_client_certificate", "ssl_trusted_certificate",
                   "ssl_verify_client", "ssl_protocols", "ssl_ciphers", "proxy_ssl_certificate", "proxy_ssl_certificate_key",
                   "proxy_ssl_trusted_certificate", "proxy_ssl_verify", "proxy_ssl_name", "proxy_ssl_server_name",
                   "proxy_ssl_protocols", "proxy_ssl")


def _nginx_upstreams(http_items: list[dict[str, Any]]) -> dict[str, list[str]]:
    groups = {}
    for item in http_items:
        if item["name"] == "upstream" and item["children"] is not None and item["args"]:
            groups[item["args"][0]] = [" ".join(s["args"][:1]) for s in item["children"] if s["name"] == "server" and s["args"]]
    return groups


# ---- the allowlist, evaluated: what the maps give for a caller with a verified certificate whose CN is not listed
UNLISTED_CN = "zz-unlisted-caller.invalid"
SCENARIO = {"scheme": "https", "https": "on", "ssl_client_verify": "SUCCESS",
            "ssl_client_s_dn": f"CN={UNLISTED_CN},O=Unlisted", "ssl_client_s_dn_legacy": f"/O=Unlisted/CN={UNLISTED_CN}"}
VARIABLE = re.compile(r"\$(?:\{(\w+)\}|(\w+))")
REWRITE_DIRECTIVES = ("if", "return", "rewrite", "break", "set")
# Content handlers that hand a request to an upstream: proxy_pass, fastcgi_pass, uwsgi_pass, scgi_pass, grpc_pass,
# memcached_pass and any other *_pass (FIN-P1). Each one reaches the app as proxy_pass does.
PASS_DIRECTIVE = re.compile(r"^[a-z][a-z0-9_]*_pass$")
SECURE_SCHEMES = ("https", "grpcs", "suwsgi")
# Content handlers whose target is code the gate does not read: never a pass (FIN-P1, fail closed).
UNREAD_HANDLER = re.compile(r"^(?:\w+_by_lua(?:jit)?(?:_block|_file)?|js_content|js_access|perl)$")
# Directives that write a variable (FIN-P2): one that writes an allowlist variable overrides the map.
VARIABLE_WRITERS = ("set", "auth_request_set", "js_set", "perl_set")
# Directives that define a variable at http level beside the maps (FIN-P5): the variable is their last argument
# (geo, split_clients, map) or their first (js_set, perl_set, set_by_lua*).
LAST_ARG_DEFINERS = ("geo", "split_clients", "map")
FIRST_ARG_DEFINER = re.compile(r"^(?:js_set|perl_set|set_by_lua(?:jit)?(?:_block|_file)?)$")


def _defined_variable(item: dict[str, Any]) -> str:
    args = item["args"]
    if item["name"] == "map":
        return args[1].lstrip("$") if len(args) >= 2 else ""
    if item["name"] in LAST_ARG_DEFINERS:
        return args[-1].lstrip("$") if args and args[-1].startswith("$") else ""
    if FIRST_ARG_DEFINER.match(item["name"]):
        return args[0].lstrip("$") if args and args[0].startswith("$") else ""
    return ""


def _redefinition(every: list[dict[str, Any]], maps: "_Maps") -> str:
    """Why the allowlist's variables are defined by something other than the one map the reader evaluates for each
    ('' when they are not): a geo, split_clients, js_set, perl_set or set_by_lua* of a variable of the chain, a second
    map of the same variable, or a map of a variable nginx itself sets (ssl_client_s_dn and the like)."""
    if not maps.maps:
        return ""
    chain: set[str] = set()
    for name in maps.maps:
        chain |= maps.chain(name)
    every_map = [i for i in every if i["name"] == "map" and i["children"] is not None and len(i["args"]) >= 2]
    for item in every_map:                       # a variable a duplicate map depends on belongs to the chain too
        if _defined_variable(item) in chain:
            for word in [item["args"][0]] + [w for e in item["children"] for w in e["args"]]:
                chain |= {m.group(1) or m.group(2) for m in VARIABLE.finditer(word)}
    seen: dict[str, int] = {}
    for item in every:
        name = _defined_variable(item)
        if not name or name not in chain:
            continue
        where = f"{item.get('file', '')}:{item['line']}"
        if item["name"] != "map":
            return f"{item['name']} ${name} ({where}) redefines a variable of the allowlist"
        if name in SCENARIO:
            return f"map ${name} ({where}) redefines a variable nginx sets from the client certificate"
        seen[name] = seen.get(name, 0) + 1
        if seen[name] > 1:
            return f"a second map ${name} ({where}) redefines a variable of the allowlist: which one nginx uses is not read"
    return ""


def _callers(names: set[str] | None) -> list[dict[str, str]]:
    """The SCENARIO caller, then callers derived from each name the allowlist lets through, whose certificate is
    NOT that name: a longer CN, a shorter-prefixed CN, a sub-domain-like CN, and the name inside another attribute.
    Every one must be refused; a map pattern that is not anchored to the whole CN at the start of the subject lets one of
    them through (FIN-P3, and the escaped comma of gate 2.8.3)."""
    callers = [SCENARIO]
    for name in sorted(names or ()):
        for cn in (f"{name}x", f"x{name}", f"{name}.evil"):
            callers.append(dict(SCENARIO, ssl_client_s_dn=f"CN={cn},O=Unlisted", ssl_client_s_dn_legacy=f"/O=Unlisted/CN={cn}"))
        callers.append(dict(SCENARIO, ssl_client_s_dn=f"CN={UNLISTED_CN},OU=CN={name},O=Unlisted",
                            ssl_client_s_dn_legacy=f"/O=CN={name}/CN={UNLISTED_CN}"))
        callers.append(dict(SCENARIO, ssl_client_s_dn=f"CN={UNLISTED_CN},O=CN={name}",
                            ssl_client_s_dn_legacy=f"/O=Unlisted/CN={UNLISTED_CN}/OU=CN={name}"))
        # The name inside an attribute that comes BEFORE the CN: a pattern that extracts the CN without (^|,) or ^
        # takes the first CN= it finds (FIN-P5).
        for attribute in (f"O=CN={name}", f"O=xCN={name}"):
            callers.append(dict(SCENARIO, ssl_client_s_dn=f"{attribute},CN={UNLISTED_CN}",
                                ssl_client_s_dn_legacy=f"/CN={UNLISTED_CN}/{attribute}"))
        # RFC 2253 writes a comma inside a value as "\,": (^|,)CN= then matches a CN= inside another attribute, before
        # or after the real CN, and a CN value with a comma must not be cut at it. Only ^CN= is safe.
        for subject in (f"O=x\\,CN={name},CN={UNLISTED_CN}", f"CN={UNLISTED_CN},O=x\\,CN={name}",
                        f"CN={name}\\,x,O=Unlisted"):
            callers.append(dict(SCENARIO, ssl_client_s_dn=subject, ssl_client_s_dn_legacy=f"/O=x,CN={name}/CN={UNLISTED_CN}"))
    return callers


def _caller_cn(scenario: dict[str, str]) -> str:
    return scenario["ssl_client_s_dn"]


# A map or if regex is evaluated only when it cannot backtrack without bound (FIN-P4): Python's engine, like nginx's
# PCRE, backtracks, and a pattern such as ^(a+)+$ would hold the gate for ever. The screen is static and conservative:
# a pattern it refuses is not evaluated and the config is not run.
REGEX_REFUSED = "is not evaluated:"
MAX_REGEX_LENGTH = 256     # characters of one pattern
MAX_REGEX_INPUT = 1024     # characters of the text a pattern is matched against
MAX_UNBOUNDED = 2          # *, +, {n,} and {n,m} (m > n) in one pattern: polynomial at worst, n^2 on MAX_REGEX_INPUT
MAX_CHOICES = 8            # ? and | in one pattern
_QUANTIFIER = re.compile(r"\*|\+|\?|\{(\d*)(?:(,)(\d*))?\}")


def regex_problem(text: str) -> str:
    """'' when the pattern is one the gate evaluates in bounded time, else why it is not evaluated: a backreference or
    conditional, a repeated group that holds a quantifier or an alternation (nested quantifiers: exponential), more
    than MAX_UNBOUNDED unbounded quantifiers or MAX_CHOICES choices, or a pattern longer than MAX_REGEX_LENGTH."""
    if len(text) > MAX_REGEX_LENGTH:
        return f"longer than {MAX_REGEX_LENGTH} characters"
    groups: list[dict[str, bool]] = [{"inner": False}]
    unbounded = choices = 0
    i, n = 0, len(text)

    def quantifier(at: int) -> tuple[str, int]:
        """('', 0) when no quantifier follows at `at`, else (once | repeat, its length with a lazy/possessive mark)."""
        match = _QUANTIFIER.match(text, at)
        if not match:
            return "", 0
        word = match.group(0)
        if word == "?":
            kind = "once"
        elif word in ("*", "+"):
            kind = "repeat"
        elif not match.group(1) and not match.group(2):
            return "", 0                                   # "{}" is a literal
        else:
            low = int(match.group(1) or 0)
            if not match.group(2):
                kind = "fixed" if low > 1 else ""          # {n}
            elif not match.group(3):
                kind = "repeat"                            # {n,}
            else:
                high = int(match.group(3))
                kind = "repeat" if high > max(low, 1) else "once" if high > low else "fixed" if low > 1 else ""
        end = match.end()
        if end < n and text[end] in "?+":
            end += 1
        return kind, end - at

    def count(kind: str) -> None:
        nonlocal unbounded, choices
        if kind == "repeat":
            unbounded += 1
        elif kind == "once":
            choices += 1
        if kind:
            groups[-1]["inner"] = True

    while i < n:
        ch = text[i]
        if ch == "\\":
            following = text[i + 1:i + 2]
            if following.isdigit() and following != "0" or following in ("k", "g"):
                return "a backreference"
            i += 2
        elif ch == "[":
            j = i + 1
            if text[j:j + 1] == "^":
                j += 1
            if text[j:j + 1] == "]":
                j += 1
            while j < n and text[j] != "]":
                j += 2 if text[j] == "\\" else 1
            i = j + 1
        elif ch == "(":
            if text.startswith("(?P=", i) or text.startswith("(?(", i):
                return "a backreference or conditional"
            groups.append({"inner": False})
            i += 1
            if text[i:i + 1] == "?":
                named = re.match(r"\?P?<(?![=!])[^>]*>|\?[:=!]|\?<[=!]|\?[aiLmsux-]+:?", text[i:])
                i += named.end() if named else 1
            continue
        elif ch == ")":
            if len(groups) == 1:
                return "an unbalanced parenthesis"
            group = groups.pop()
            kind, length = quantifier(i + 1)
            if kind in ("repeat", "fixed") and group["inner"]:
                return "a repeated group that holds a quantifier or an alternation (nested quantifiers backtrack without bound)"
            count(kind if kind != "fixed" else "")
            groups[-1]["inner"] = groups[-1]["inner"] or group["inner"]
            i += 1 + length
            continue
        elif ch == "|":
            choices += 1
            groups[-1]["inner"] = True
            i += 1
            continue
        else:
            i += 1
        kind, length = quantifier(i)
        count(kind if kind != "fixed" else "")
        i += length
    if unbounded > MAX_UNBOUNDED:
        return f"more than {MAX_UNBOUNDED} unbounded quantifiers"
    if choices > MAX_CHOICES:
        return f"more than {MAX_CHOICES} optional parts or alternatives"
    return ""


def _regex_text(text: str) -> str:
    return text[2:] if text.startswith("~*") else text[1:] if text.startswith("~") else text


def _nginx_regex(text: str) -> re.Pattern[str]:
    flags = 0
    if text.startswith("~*"):
        text, flags = text[2:], re.I
    elif text.startswith("~"):
        text = text[1:]
    why = regex_problem(text)
    if why:
        raise _Unsure(f"the regular expression {text[:80]} {REGEX_REFUSED} {why}")
    try:
        return re.compile(re.sub(r"\(\?<(?![=!])", "(?P<", text), flags)
    except re.error as problem:
        raise _Unsure(f"the regular expression {text} cannot be read ({problem})") from None


class _Maps:
    """nginx map blocks, evaluated for one caller (SCENARIO unless another is given)."""

    def __init__(self, items: list[dict[str, Any]], scenario: dict[str, str] | None = None):
        self.scenario = scenario or SCENARIO
        self.maps: dict[str, dict[str, Any]] = {}
        for item in items:
            if item["name"] == "map" and item["children"] is not None and len(item["args"]) >= 2:
                self.maps[item["args"][1].lstrip("$")] = item
        self.cache: dict[str, str] = {}

    def value(self, name: str, depth: int = 0, extra: dict[str, str] | None = None) -> str:
        if extra and name in extra:
            return extra[name]
        if name == "ssl_client_s_dn_legacy":
            raise _Unsure("$ssl_client_s_dn_legacy writes attribute values without escaping, so no pattern can tell a CN "
                          "from text inside another attribute: map $ssl_client_s_dn with ~^CN=... instead")
        if name in self.scenario:
            return self.scenario[name]
        if name in self.cache:
            return self.cache[name]
        item = self.maps.get(name)
        if item is None or depth > 12:
            raise _Unsure(f"${name} is not a map the reader can evaluate")
        source = self.text(item["args"][0], depth + 1)
        default, regexes, result = "", [], None
        for entry in item["children"]:
            key, args = entry["name"], entry["args"]
            if key in ("hostnames",):
                raise _Unsure(f"map ${name} uses hostnames")
            if key == "volatile":
                continue
            if key == "default":
                default = args[0] if args else ""
                continue
            if key.startswith("~"):
                regexes.append((_nginx_regex(key), args[0] if args else ""))
            elif key.startswith("\\"):
                key = key[1:]
            if not key.startswith("~") and key == source and result is None:
                result = self.text(args[0] if args else "", depth + 1)
        if result is None:
            if regexes and len(source) > MAX_REGEX_INPUT:
                raise _Unsure(f"map ${name} would match a regular expression against {len(source)} characters (over {MAX_REGEX_INPUT})")
            for pattern, out in regexes:
                match = pattern.search(source)
                if match:
                    captures = {k: v or "" for k, v in match.groupdict().items()}
                    captures.update({str(i): g or "" for i, g in enumerate(match.groups(), 1)})
                    result = self.text(out, depth + 1, captures)
                    break
        if result is None:
            result = self.text(default, depth + 1)
        self.cache[name] = result
        return result

    def text(self, text: str, depth: int = 0, extra: dict[str, str] | None = None) -> str:
        return VARIABLE.sub(lambda m: self.value(m.group(1) or m.group(2), depth, extra), text)

    def chain(self, name: str, seen: set[str] | None = None) -> set[str]:
        """Every variable the map `name` depends on, itself included."""
        seen = set() if seen is None else seen
        if name in seen:
            return seen
        seen.add(name)
        item = self.maps.get(name)
        if item is not None:
            words = [item["args"][0]] + [w for e in item["children"] for w in e["args"]]
            for word in words:
                for match in VARIABLE.finditer(word):
                    self.chain(match.group(1) or match.group(2), seen)
        return seen


def _if_true(args: list[str], maps: _Maps) -> tuple[bool, str]:
    """(whether the condition holds for the SCENARIO caller, the variable it tests)."""
    text = " ".join(args).strip()
    if text.startswith("(") and text.endswith(")"):
        text = text[1:-1].strip()
    match = re.fullmatch(r"\$(\w+)(?:\s*(=|!=|~\*|~|!~\*|!~)\s*(.*))?", text)
    if not match:
        raise _Unsure(f"if ({text}) is not a test of one variable")
    name, op, operand = match.group(1), match.group(2), (match.group(3) or "").strip()
    if len(operand) >= 2 and operand[0] == operand[-1] and operand[0] in "\"'":
        operand = operand[1:-1]
    if "$" in operand:
        raise _Unsure(f"if ({text}) compares with a variable")
    value = maps.value(name)
    if op is None:
        return value not in ("", "0"), name
    if op in ("=", "!="):
        return (value == operand) == (op == "="), name
    pattern = _nginx_regex(("~*" if "*" in op else "~") + operand)
    if len(value) > MAX_REGEX_INPUT:
        raise _Unsure(f"if ({text}) would match a regular expression against {len(value)} characters (over {MAX_REGEX_INPUT})")
    return bool(pattern.search(value)) == (not op.startswith("!")), name


def _returns_403(block: list[dict[str, Any]]) -> bool:
    for item in block:
        if item["name"] in REWRITE_DIRECTIVES and item["children"] is None:
            return item["name"] == "return" and item["args"][:1] == ["403"]
    return False


def _guard(block: list[dict[str, Any]], maps: _Maps) -> tuple[bool, str]:
    """(refused, why not) for one server or location block: whether its own rewrite directives refuse the
    SCENARIO caller with 403 before anything else can end the rewrite phase or change the map's variables."""
    if not maps.maps and not any(i["name"] == "return" for i in block):
        return False, "no allowlist map"
    for item in block:
        if item["name"] not in REWRITE_DIRECTIVES:
            continue
        if item["name"] == "set":
            target = item["args"][0].lstrip("$") if item["args"] else ""
            if any(target in maps.chain(n) for n in maps.maps):
                return False, f"set ${target} at line {item['line']} overrides the allowlist's variables"
            continue
        if item["name"] == "return" and item["children"] is None:
            return item["args"][:1] == ["403"], f"return {' '.join(item['args'])} at line {item['line']} comes first"
        if item["name"] == "if" and item["children"] is not None:
            try:
                holds, _ = _if_true(item["args"], maps)
            except _Unsure as problem:
                if _returns_403(item["children"]) or any(c["name"] in ("return", "rewrite", "break") for c in item["children"]):
                    return False, f"the check at line {item['line']} cannot be evaluated: {problem}"
                continue
            if holds and _returns_403(item["children"]):
                return True, ""
            if holds and any(c["name"] in ("return", "rewrite", "break") for c in item["children"]):
                return False, f"the if at line {item['line']} ends the rewrite phase before any allowlist check"
            continue
        return False, f"{item['name']} at line {item['line']} comes before any allowlist check"
    return False, "no if (...) { return 403; } that refuses a caller whose CN is not listed"


def _access_denies_all(levels: list[list[dict[str, Any]]]) -> bool:
    """allow/deny: the innermost level that has any decides; True when that is deny all with no allow."""
    for block in levels:
        rules = [i for i in block if i["name"] in ("allow", "deny") and i["children"] is None]
        if rules:
            return rules[0]["name"] == "deny" and rules[0]["args"][:1] == ["all"]
    return False


def _headers(levels: list[list[dict[str, Any]]]) -> dict[str, str]:
    """proxy_set_header in effect: the innermost level that has any (nginx inherits none into a level that sets one)."""
    for block in levels:
        found = [i for i in block if i["name"] == "proxy_set_header" and i["children"] is None and i["args"]]
        if found:
            return {i["args"][0].lower(): (i["args"][1] if len(i["args"]) > 1 else "") for i in found}
    return {}


def _is_pass(item: dict[str, Any]) -> bool:
    return bool(PASS_DIRECTIVE.match(item["name"])) and item["children"] is None and bool(item["args"])


def _pass_target(item: dict[str, Any]) -> str:
    """The target of a *_pass directive written as proxy_pass would write it: http://host:port, https://host:port,
    http://unix:/path: or http://<upstream group>, so the loopback and app_listen comparisons read every handler."""
    text = item["args"][0]
    if item["name"] == "proxy_pass":
        return text
    scheme = re.match(r"([a-z][a-z0-9+.-]*)://(.*)$", text)
    if scheme:
        return ("https://" if scheme.group(1) in SECURE_SCHEMES else "http://") + scheme.group(2)
    if text.startswith("unix:"):
        return f"http://{text.rstrip(':')}:"
    return "http://" + text


def _proxied_locations(body: list[dict[str, Any]], parents: list[list[dict[str, Any]]]):
    """(label, block, enclosing blocks innermost first, targets) for every location (nested ones too) that holds a
    *_pass handler of its own (directly, or inside its if / limit_except blocks)."""
    for item in body:
        if item["name"] != "location" or item["children"] is None:
            continue
        own = []
        for child in item["children"]:
            if _is_pass(child):
                own.append(_pass_target(child))
            elif child["name"] in ("if", "limit_except") and child["children"]:
                own += [_pass_target(c) for c in _walk(child["children"]) if _is_pass(c)]
        label = f"location {' '.join(item['args'])} ({item.get('file', '')}:{item['line']})"
        if own:
            yield label, item["children"], [item["children"]] + parents, own
        yield from _proxied_locations(item["children"], [item["children"]] + parents)


def _allow_names(maps: _Maps) -> set[str] | None:
    names = set()
    for item in maps.maps.values():
        for entry in item["children"]:
            for word in [entry["name"]] + entry["args"]:
                names |= set(CN_IN_TEXT.findall(word))
        if item["args"] and "cn" in item["args"][0].lower():
            names |= {e["name"] for e in item["children"]
                      if e["name"] not in ("default", "hostnames", "volatile", "include") and e["args"][:1] in (["1"], ["yes"])}
    return names or None


def _expand_targets(targets: list[str], groups: dict[str, list[str]], stream: bool = False) -> tuple[list[str], list[str]]:
    """(plain upstreams as host:port or unix:path, https:// targets)."""
    upstreams, outbound = [], []
    for text in targets:
        if stream:
            for item in groups.get(text, [text]):
                upstreams.append(item)
            continue
        group = re.match(r"(https?)://([^/:$]+)(?::\d+)?(/.*)?$", text)
        expanded = [f"{group.group(1)}://{s}" for s in groups[group.group(2)]] if group and group.group(2) in groups else [text]
        for item in expanded:
            if item.startswith("https://"):
                outbound.append(item)
            else:
                upstreams.append(re.sub(r"^http://", "", item).rstrip("/").split("/", 1)[0]
                                 if not item.startswith("http://unix:") else item[len("http://"):].rstrip(":/"))
    return upstreams, outbound


def read_nginx(repo: Path, path: Path) -> dict[str, Any]:
    model = _empty("nginx", _rel(repo, path))
    try:
        items = _nginx_load(repo, path, model)
    except TimeoutError:
        raise
    except (OSError, ValueError) as problem:
        model["unreadable"].append(f"{model['file']}: {problem}")
        return model
    http_blocks = [i for i in _walk(items) if i["name"] == "http" and i["children"] is not None]
    stream_blocks = [i for i in _walk(items) if i["name"] == "stream" and i["children"] is not None]
    for block in (i for i in _walk(items) if i["name"] == "mail" and i["children"] is not None):
        model["unreadable"].append(f"{block.get('file', model['file'])}:{block['line']}: a mail block is not read by the gate")
    scopes = http_blocks or ([] if stream_blocks else [{"name": "http", "args": [], "children": items, "line": 1, "file": model["file"]}])
    every = list(_walk(items))
    maps = _Maps(every)
    allow_names = _allow_names(maps) if maps.maps else None
    # The allowlist is judged for the unlisted caller and for every caller derived from a listed name (FIN-P3).
    callers = [maps] + [_Maps(every, scenario) for scenario in _callers(allow_names)[1:]]
    allow_vars = set().union(*(maps.chain(n) for n in maps.maps)) if maps.maps else set()
    # A variable of the allowlist defined elsewhere at http level (geo, js_set, a second map...) overrides what the
    # reader evaluates for every server (FIN-P5).
    redefined = _redefinition(every, maps)
    # A map or if regex the reader will not evaluate (it could backtrack without bound) is not run (FIN-P4).
    for item in every:
        texts = []
        if item["name"] == "map" and item["children"] is not None:
            texts = [e["name"] for e in item["children"] if e["name"].startswith("~")]
        elif item["name"] == "if" and item["children"] is not None:
            found = re.search(r"(?:^|\s)!?~\*?\s*(.+?)\)?$", " ".join(item["args"]).strip())
            texts = ["~" + found.group(1).strip().strip("\"'")] if found else []
        for text in texts:
            why = regex_problem(_regex_text(text))
            if why:
                model["unreadable"].append(f"{item.get('file', model['file'])}:{item['line']}: the regular expression "
                                           f"{_regex_text(text)[:80]} is not evaluated ({why}): the allowlist cannot be read")
    for http in scopes:
        inherited = {name: _arg(http["children"], name) for name in NGINX_INHERITED if _first(http["children"], name)}
        groups = _nginx_upstreams(http["children"])
        http_errors = [i for i in http["children"] if i["name"] == "error_page" and "403" in i["args"]]
        for server in [i for i in http["children"] if i["name"] == "server" and i["children"] is not None]:
            body = server["children"]
            where = f"{server.get('file', model['file'])}:{server['line']}"
            listens = [i for i in body if i["name"] == "listen" and i["children"] is None]
            ssl_on = _arg(body, "ssl").lower() == "on"
            values = {name: _arg(body, name, inherited) for name in NGINX_INHERITED}
            locations = [i for i in body if i["name"] == "location" and i["children"] is not None]
            # Every location that sends requests on, nested ones too; a server without locations is one location.
            proxied = list(_proxied_locations(body, [body, http["children"]]))
            if not locations:
                own = [_pass_target(c) for c in _walk(body) if _is_pass(c)]
                if own:
                    proxied = [(f"server {where}", body, [body, http["children"]], own)]
            for item in _walk(body):
                if UNREAD_HANDLER.match(item["name"]):
                    model["unreadable"].append(f"{item.get('file', model['file'])}:{item['line']}: {item['name']} hands requests "
                                               "to code the gate does not read: whether it reaches the app unchecked cannot be told")
            # A write of an allowlist variable anywhere in the server (server level, inside any if, in any location)
            # overrides the map for every location (FIN-P2): nginx runs the server's rewrite directives first.
            override = next((f"{i['name']} {i['args'][0]} at line {i['line']} overrides the allowlist's variables"
                             for i in _walk(body) if i["name"] in VARIABLE_WRITERS and i["args"]
                             and i["args"][0].lstrip("$") in allow_vars), "")
            override = override or redefined
            server_guard, server_why = _guard_all(body, callers)
            if override:
                server_guard, server_why = False, override
            error_pages = http_errors + [i for i in _walk(body) if i["name"] == "error_page" and "403" in i["args"]]
            passes: list[tuple[str, dict[str, str]]] = []
            unguarded: list[str] = []
            header_sets: list[tuple[str, dict[str, str]]] = []
            for label, block, levels, targets in proxied:
                if _access_denies_all(levels) or (block is not body and _returns_unconditionally(block)):
                    continue                                   # nothing reaches the app through it
                local = {name: _arg(block, name, values) for name in NGINX_INHERITED}
                passes += [(target, local) for target in targets]
                header_sets.append((label, _headers(levels)))
                guarded, why = (server_guard, server_why) if server_guard else _guard_all(block, callers) if block is not body else (False, server_why)
                if override:
                    guarded, why = False, override
                if error_pages:
                    guarded, why = False, f"error_page 403 at line {error_pages[0]['line']} turns the refusal into another request"
                # A check that rests on a regex the reader refused to evaluate is unknown, not unguarded: the refusal is
                # in model["unreadable"], so the config is not run, and never passes (FIN-P4).
                if not guarded and REGEX_REFUSED not in why:
                    unguarded.append(f"{label}: {why}")
            if not header_sets:
                header_sets.append((f"server {where}", _headers([body, http["children"]])))
            set_headers: dict[str, str] = {}
            removed: set[str] = set()
            if header_sets:
                first = header_sets[0][1]
                for name, value in first.items():
                    values_all = [h.get(name) for _, h in header_sets]
                    if all(v not in (None, "", '""', "''") for v in values_all):
                        set_headers[name] = value
                    if all(v in ("", '""', "''") for v in values_all):
                        removed.add(name)
            # A map alone is never enforcement (FIN-P1): with no handler the gate reads, only a check that refuses
            # every caller (the server's own allowlist check, or a bare return 403) counts.
            refused_all = server_guard or (REGEX_REFUSED in server_why and not override) or (not passes and not override and _returns_403(body))
            if passes and not unguarded:
                enforce: bool | None = True
            elif refused_all:
                enforce = True
            elif passes and (maps.maps or server_guard):
                enforce = False
            else:
                enforce = None
                if not passes and maps.maps:
                    unguarded.append(f"server {where}: no check refuses a caller whose CN is not listed, and no handler the "
                                     "gate reads (*_pass) shows where requests go; a map alone is not an allowlist")
            health_only = bool(locations) and all(HEALTH_PATH.match(" ".join(l["args"])) for l in locations)
            for listen in listens or [{"args": ["80"], "line": server["line"]}]:
                args = listen["args"]
                address = args[0] if args else "80"
                host, port = _host_port(address)
                tls = ssl_on or "ssl" in args[1:]
                upstreams, outbound_targets = [], []
                for target, local in passes:
                    plain, secure = _expand_targets([target], groups)
                    upstreams += plain
                    outbound_targets += [(item, local) for item in secure]
                at = f"{listen.get('file', where.split(':')[0])}:{listen['line']}"
                if tls:
                    verify = values["ssl_verify_client"].lower()
                    client_auth = {"on": "need", "optional": "want", "optional_no_ca": "no-verify"}.get(verify, "none")
                    protocols = values["ssl_protocols"].split()
                    model["listeners"].append({
                        "where": at, "listen": address, "host": host, "port": port,
                        "tls": True, "client_auth": client_auth,
                        "trust": values["ssl_client_certificate"] or values["ssl_trusted_certificate"],
                        "cert": values["ssl_certificate"], "key": values["ssl_certificate_key"],
                        "protocols": values["ssl_protocols"], "floor": floor_of(protocols) if protocols else "",
                        "ciphers": values["ssl_ciphers"], "upstreams": upstreams + [t for t, _ in outbound_targets],
                        "enforce": enforce, "allow_names": allow_names, "unguarded": unguarded if enforce is not True else [],
                        "sets_headers": set_headers, "removes_headers": removed, "header_locations": header_sets,
                        "client_cert_details": "", "health_only": health_only})
                    continue
                if outbound_targets and not upstreams:
                    for target, local in outbound_targets:
                        model["outbound"].append(_nginx_outbound(at, address, host, port, target, local))
                    continue
                model["listeners"].append({
                    "where": at, "listen": address, "host": host, "port": port,
                    "tls": False, "client_auth": "none", "trust": "", "cert": "", "key": "", "protocols": "", "floor": "",
                    "ciphers": "", "upstreams": upstreams, "enforce": None, "allow_names": None, "unguarded": [],
                    "sets_headers": set_headers, "removes_headers": removed, "header_locations": header_sets,
                    "client_cert_details": "", "health_only": health_only})
    for stream in stream_blocks:
        _read_stream(stream, model)
    if not model["listeners"] and not model["outbound"]:
        model["unreadable"].append(f"{model['file']}: no server block with a listen directive was found")
    return model


def _safe_guard(block: list[dict[str, Any]], maps: _Maps) -> tuple[bool, str]:
    try:
        return _guard(block, maps)
    except _Unsure as problem:
        return False, str(problem)


def _guard_all(block: list[dict[str, Any]], callers: list[_Maps]) -> tuple[bool, str]:
    """_guard for the unlisted caller and for every caller derived from a listed name (FIN-P3): all are refused."""
    first, why = _safe_guard(block, callers[0])
    if not first:
        return first, why
    for maps in callers[1:]:
        refused, _ = _safe_guard(block, maps)
        if not refused:
            return False, (f"a caller whose subject is {_caller_cn(maps.scenario)} is not refused: the allowlist's pattern is "
                           "not anchored to the whole CN at the start of the subject (write ~^CN=<name>(,|$) on $ssl_client_s_dn, "
                           "or extract the CN with ~^CN=(?<cn>[A-Za-z0-9_.-]+)(,|$); the (^|,)CN= form also matches "
                           "after an escaped comma inside another attribute, proxy.md)")
    return True, ""


def _returns_unconditionally(block: list[dict[str, Any]]) -> bool:
    """The block's first rewrite directive is a return: nothing after it, proxy_pass included, runs."""
    for item in block:
        if item["name"] in REWRITE_DIRECTIVES:
            return item["name"] == "return" and item["children"] is None
    return False


def _nginx_outbound(at: str, address: str, host: str, port: str, target: str, local: dict[str, str]) -> dict[str, Any]:
    hostport = re.sub(r"^https://", "", target).split("/", 1)[0]
    protocols = local["proxy_ssl_protocols"].split()
    verify = local["proxy_ssl_verify"].lower() == "on"
    return {"where": at, "listen": address, "host": host, "port": port, "target": hostport, "tls": True,
            "cert": local["proxy_ssl_certificate"], "key": local["proxy_ssl_certificate_key"],
            "trust": local["proxy_ssl_trusted_certificate"], "verify": verify,
            "verify_name": (local["proxy_ssl_name"] or hostport.split(":")[0]) if verify else "",
            "protocols": local["proxy_ssl_protocols"], "floor": floor_of(protocols) if protocols else ""}


def _read_stream(stream: dict[str, Any], model: dict[str, Any]) -> None:
    """nginx stream {} servers: TCP forwards. A TLS one has no HTTP allowlist (no 403) and sets no header."""
    inherited = {name: _arg(stream["children"], name) for name in NGINX_INHERITED if _first(stream["children"], name)}
    groups = _nginx_upstreams(stream["children"])
    for server in [i for i in stream["children"] if i["name"] == "server" and i["children"] is not None]:
        body = server["children"]
        values = {name: _arg(body, name, inherited) for name in NGINX_INHERITED}
        targets = [c["args"][0] for c in body if c["name"] == "proxy_pass" and c["children"] is None and c["args"]]
        upstreams, _ = _expand_targets(targets, groups, stream=True)
        for listen in [i for i in body if i["name"] == "listen" and i["children"] is None] or []:
            args = listen["args"]
            address = args[0] if args else ""
            host, port = _host_port(address)
            at = f"{listen.get('file', model['file'])}:{listen['line']}"
            if values["proxy_ssl"].lower() == "on" and "ssl" not in args[1:]:
                for target in upstreams:
                    model["outbound"].append(_nginx_outbound(at, address, host, port, "https://" + target, values))
                continue
            tls = "ssl" in args[1:]
            verify = values["ssl_verify_client"].lower()
            protocols = values["ssl_protocols"].split()
            model["listeners"].append({
                "where": at, "listen": address, "host": host, "port": port, "tls": tls,
                "client_auth": {"on": "need", "optional": "want", "optional_no_ca": "no-verify"}.get(verify, "none") if tls else "none",
                "trust": (values["ssl_client_certificate"] or values["ssl_trusted_certificate"]) if tls else "",
                "cert": values["ssl_certificate"] if tls else "", "key": values["ssl_certificate_key"] if tls else "",
                "protocols": values["ssl_protocols"] if tls else "", "floor": (floor_of(protocols) if protocols else "") if tls else "",
                "ciphers": values["ssl_ciphers"] if tls else "", "upstreams": upstreams, "enforce": None, "allow_names": None,
                "unguarded": [f"stream (TCP) server {at}: passes connections on without an HTTP allowlist (no 403)"] if tls else [],
                "sets_headers": {}, "removes_headers": set(), "header_locations": [], "client_cert_details": "",
                "health_only": False, "stream": True})


# ---------------------------------------------------------------- Envoy

def _get(value: Any, *keys: str) -> Any:
    for key in keys:
        if not isinstance(value, dict):
            return None
        value = value.get(key)
    return value


def _items(value: Any) -> list[Any]:
    return value if isinstance(value, list) else [] if value is None else [value]


def _filename(value: Any) -> str:
    if isinstance(value, dict):
        return str(value.get("filename") or ("(inline)" if value.get("inline_string") or value.get("inline_bytes") else ""))
    return ""


def _socket(address: Any) -> tuple[str, str, str]:
    sock = _get(address, "socket_address")
    if isinstance(sock, dict):
        host, port = str(sock.get("address", "")), str(sock.get("port_value", ""))
        return (f"[{host}]" if ":" in host else host) + (f":{port}" if port else ""), host, port
    pipe = _get(address, "pipe", "path")
    if pipe:
        return f"unix:{pipe}", f"unix:{pipe}", ""
    return "", "", ""


def _tls_context(transport: Any) -> dict[str, Any] | None:
    if not isinstance(transport, dict):
        return None
    typed = transport.get("typed_config") if isinstance(transport.get("typed_config"), dict) else {}
    kind = str(typed.get("@type", "")) + str(transport.get("name", ""))
    if "tls" not in kind.lower():
        return None
    return typed


def _line_of(text: str, needle: str, default: int = 1) -> int:
    position = text.find(needle) if needle else -1
    return text.count("\n", 0, position) + 1 if position >= 0 else default


# Only ^CN=<name>(,|$) (anchored at the start of the RFC 2253 subject) or ^<name>$ name one CN: (^|,)CN= also matches
# after an escaped comma ("\,") inside another attribute.
PRINCIPAL_REGEX = re.compile(r"\^CN=((?:[A-Za-z0-9_\-]|\\\.)+)\(,\|\$\)|\^((?:[A-Za-z0-9_\-]|\\\.)+)\$")


def _principal_names(principal: Any) -> tuple[set[str], str]:
    """(the CNs one RBAC principal lets through, why it is not a list of names: "" when it is). Only
    authenticated.principal_name with exact, or a safe_regex of the documented form, names a CN; anything
    else (any, not_id, header, source_ip, prefix, suffix, contains, a free regex) lets other callers through."""
    if not isinstance(principal, dict) or len(principal) != 1:
        return set(), "a principal the reader cannot read"
    key, value = next(iter(principal.items()))
    if key == "or_ids":
        names: set[str] = set()
        for sub in _items(_get(value, "ids")):
            more, why = _principal_names(sub)
            if why:
                return set(), why
            names |= more
        return names, ""
    if key != "authenticated":
        return set(), f"principal {key} is not a list of certificate names"
    match = _get(value, "principal_name")
    if not isinstance(match, dict):
        return set(), "authenticated without principal_name lets every holder of a certificate from the CA through"
    if set(match) - {"exact", "safe_regex", "ignore_case"}:
        return set(), f"principal_name {sorted(set(match) - {'exact', 'safe_regex', 'ignore_case'})} matches more than one name"
    if match.get("exact"):
        return {str(match["exact"])}, ""
    regex = str(_get(match, "safe_regex", "regex") or "")
    found = PRINCIPAL_REGEX.fullmatch(regex)
    if found:
        return {(found.group(1) or found.group(2)).replace("\\.", ".")}, ""
    return set(), (f"principal_name regex {regex!r} is not one CN (write exact, or ^CN=<name>(,|$); the (^|,)CN= form "
                   "also matches after an escaped comma inside another attribute)")


# HTTP filters that may come before RBAC: none of them sends the request on or runs code (FIN-P5). Any other filter
# before RBAC, Lua, Wasm, Go, ext_authz, ext_proc or one the gate does not know, leaves the allowlist not proven.
KNOWN_FILTERS = ("health_check", "cors", "buffer", "compressor", "decompressor", "grpc_web", "grpc_stats", "fault",
                 "local_ratelimit", "cdn_loop", "gzip")
CODE_FILTER = re.compile(r"lua|wasm|golang|ext_authz|ext_proc|dynamic_modules|composite|tap", re.I)


def _known_filter(kind: str) -> bool:
    """kind: the filter's typed_config @type, or its name when it has none."""
    found = re.search(r"(?:^|/)envoy\.(?:extensions\.)?filters\.http\.(\w+)(?:\.|$)", kind)
    return bool(found) and found.group(1) in KNOWN_FILTERS


def _rbac_state(http_filter: Any, after_router: bool) -> tuple[str, str, set[str]]:
    """(enforced | log-only | weak | deny, why it does not enforce the allowlist, the names it lets through)."""
    rbac = _get(http_filter, "typed_config") or {}
    if after_router:
        return "weak", "the RBAC filter comes after the router: it never runs", set()
    if _get(http_filter, "disabled") is True or str(_get(http_filter, "disabled")).lower() == "true":
        return "weak", "the RBAC filter is disabled", set()
    if rbac.get("matcher") or rbac.get("shadow_matcher") or _get(http_filter, "config_discovery"):
        return "weak", "the RBAC filter uses a matcher or discovery the reader does not read", set()
    rules, shadow = rbac.get("rules"), rbac.get("shadow_rules")
    if not rules:
        return ("log-only", "", _policy_names(shadow)[0]) if shadow else ("weak", "the RBAC filter has no rules", set())
    if str(rules.get("action", "ALLOW")).upper() != "ALLOW":
        return "deny", f"RBAC action {rules.get('action')} is not an allowlist", set()
    names, why = _policy_names(rules)
    return ("weak", why, names) if why else ("enforced", "", names)


def _policy_names(rules: Any) -> tuple[set[str], str]:
    policies = _get(rules, "policies")
    if not isinstance(policies, dict):
        return set(), "" if policies is None else "RBAC policies the reader cannot read"
    names: set[str] = set()
    for label, policy in policies.items():
        principals = _items(_get(policy, "principals"))
        if not principals:
            return set(), f"RBAC policy {label} names no principal"
        for principal in principals:
            more, why = _principal_names(principal)
            if why:
                return set(), f"RBAC policy {label}: {why}"
            names |= more
    return names, ""


def read_envoy(repo: Path, path: Path) -> dict[str, Any]:
    model = _empty("envoy", _rel(repo, path))
    try:
        text = tlslib.read_regular(path, errors="replace")
        data = json.loads(text) if path.suffix.lower() == ".json" else tlslib.load_yaml(path)
    except TimeoutError:
        raise
    except (OSError, ValueError) as problem:
        model["unreadable"].append(f"{model['file']}: {str(problem).splitlines()[0]} (the gate's reader takes block-style YAML "
                                   "or JSON; flow maps and anchors are refused)")
        return model
    static = _get(data, "static_resources") or {}
    if _get(data, "dynamic_resources"):
        model["unreadable"].append(f"{model['file']}: dynamic_resources (xDS): the listeners come from a control plane at run time")
    clusters = {}
    for cluster in _items(_get(static, "clusters")):
        if not isinstance(cluster, dict):
            continue
        endpoints = []
        for group in _items(_get(cluster, "load_assignment", "endpoints")):
            for lb in _items(_get(group, "lb_endpoints")):
                written, _, _ = _socket(_get(lb, "endpoint", "address"))
                if written:
                    endpoints.append(written)
        clusters[str(cluster.get("name"))] = {"endpoints": endpoints, "tls": _tls_context(cluster.get("transport_socket"))}
    for listener in _items(_get(static, "listeners")):
        if not isinstance(listener, dict):
            continue
        written, host, port = _socket(listener.get("address"))
        where = f"{model['file']}:{_line_of(text, str(listener.get('name') or ''), 1)}"
        for chain in _items(listener.get("filter_chains")) + _items(listener.get("default_filter_chain")):
            if not isinstance(chain, dict):
                continue
            tls = _tls_context(chain.get("transport_socket"))
            common = _get(tls, "common_tls_context") or {}
            certs = _items(common.get("tls_certificates"))
            validation = _get(common, "validation_context") or {}
            protocols = [str(_get(common, "tls_params", "tls_minimum_protocol_version") or "")]
            routes, sets, removes, details, enforce, names, health = [], {}, set(), "", None, None, False
            unguarded: list[str] = []
            for flt in _items(chain.get("filters")):
                config = _get(flt, "typed_config") or {}
                kind = str(flt.get("name", "")) + str(config.get("@type", ""))
                if "tcp_proxy" in kind.lower() or "TcpProxy" in kind:
                    if config.get("cluster"):
                        routes.append(str(config["cluster"]))
                    for weighted in _items(_get(config, "weighted_clusters", "clusters")):
                        if _get(weighted, "name"):
                            routes.append(str(weighted["name"]))
                    unguarded.append(f"{where}: tcp_proxy passes connections on without an HTTP allowlist (no 403)")
                    continue
                if "http_connection_manager" not in kind.lower() and "HttpConnectionManager" not in kind:
                    continue
                details = str(config.get("forward_client_cert_details") or "")
                route_config = config.get("route_config") or {}
                if config.get("rds"):
                    model["unreadable"].append(f"{where}: routes come from RDS at run time")
                for name in _items(route_config.get("request_headers_to_remove")):
                    removes.add(str(name).lower())
                paths = []
                overrides = [route_config] if isinstance(route_config, dict) else []
                for host_block in _items(route_config.get("virtual_hosts")):
                    overrides.append(host_block)
                    for name in _items(_get(host_block, "request_headers_to_remove")):
                        removes.add(str(name).lower())
                    for add in _items(_get(host_block, "request_headers_to_add")) + _items(route_config.get("request_headers_to_add")):
                        header = _get(add, "header") or {}
                        overwrite = str(_get(add, "append_action") or "") in ("OVERWRITE_IF_EXISTS_OR_ADD", "OVERWRITE_IF_EXISTS") \
                            or _get(add, "append") is False or str(_get(add, "append")).lower() == "false"
                        if header.get("key") and overwrite:
                            sets[str(header["key"]).lower()] = str(header.get("value", ""))
                    for route in _items(_get(host_block, "routes")):
                        overrides.append(route)
                        cluster = _get(route, "route", "cluster")
                        if cluster:
                            routes.append(str(cluster))
                        for weighted in _items(_get(route, "route", "weighted_clusters", "clusters")):
                            if _get(weighted, "name"):
                                routes.append(str(weighted["name"]))
                        if _get(route, "route", "cluster_header") or _get(route, "route", "cluster_specifier_plugin"):
                            model["unreadable"].append(f"{where}: a route picks its cluster at run time")
                        prefix = _get(route, "match", "prefix") or _get(route, "match", "path") or ""
                        paths.append(str(prefix))
                health = bool(paths) and all(HEALTH_PATH.match(p) for p in paths)
                states, found = [], set()
                filters = _items(config.get("http_filters"))
                router_at = next((i for i, f in enumerate(filters) if "router" in str(_get(f, "name") or "").lower()), len(filters))
                ahead: list[str] = []                 # filters that run before the RBAC filter reached so far
                kinds: dict[int, str] = {}            # what each of them is: its @type (Envoy goes by it), else its name
                for index, http_filter in enumerate(filters):
                    label = str(_get(http_filter, "name") or "")
                    if "rbac" not in label.lower() + str(_get(http_filter, "typed_config", "@type") or "").lower():
                        ahead.append(label or "(no name)")
                        kinds[len(ahead) - 1] = str(_get(http_filter, "typed_config", "@type") or label)
                        continue
                    state, why, named = _rbac_state(http_filter, index > router_at)
                    # A filter before RBAC that runs code, calls out or is unknown may answer from, or send the request
                    # to, the app before RBAC runs (FIN-P5): this RBAC filter does not prove the allowlist.
                    before = [(f, kinds[i]) for i, f in enumerate(ahead) if not _known_filter(kinds[i])]
                    if state == "enforced" and before:
                        state, why = "weak", (f"HTTP filter {before[0][0]} comes before RBAC and "
                                              + ("runs code or calls a service the gate does not read"
                                                 if CODE_FILTER.search(before[0][1]) else "is not one the gate reads")
                                              + ": whether a request reaches the app before RBAC cannot be told")
                    states.append(state)
                    found |= named
                    if why:
                        unguarded.append(f"{where}: {why}")
                for block in overrides:
                    per_route = _get(block, "typed_per_filter_config")
                    if isinstance(per_route, dict) and any("rbac" in str(k).lower() for k in per_route):
                        unguarded.append(f"{where}: typed_per_filter_config changes RBAC for a route or virtual host")
                        states.append("weak")
                # Every request must pass every RBAC filter: one that enforces the allowlist is enough, unless a
                # route or virtual host changes RBAC for itself.
                overridden = any("typed_per_filter_config" in u for u in unguarded)
                if "enforced" in states and not overridden:
                    enforce = True
                elif states:
                    enforce = False
                names = found or None
            if enforce is True and any("tcp_proxy" in u for u in unguarded):
                enforce = False
            upstreams = []
            outbound_cluster = None
            for name in routes:
                cluster = clusters.get(name)
                if cluster is None:
                    model["unreadable"].append(f"{where}: routes to cluster {name}, which is not in static_resources")
                    continue
                if cluster["tls"] is not None:
                    outbound_cluster = (name, cluster)
                upstreams += [("https://" if cluster["tls"] is not None else "") + e for e in cluster["endpoints"]]
            if tls is not None:
                require = str(tls.get("require_client_certificate", "")).lower() == "true"
                trust = _filename(validation.get("trusted_ca"))
                client_auth = "need" if require and trust else "want" if trust else "none"
                if require and not trust:
                    client_auth = "no-verify"
                if str(validation.get("trust_chain_verification", "")).upper() == "ACCEPT_UNTRUSTED":
                    client_auth = "no-verify"
                model["listeners"].append({
                    "where": where, "listen": written, "host": host, "port": port, "tls": True, "client_auth": client_auth,
                    "trust": trust, "cert": _filename(_get(certs[0], "certificate_chain")) if certs else "",
                    "key": _filename(_get(certs[0], "private_key")) if certs else "",
                    "protocols": " ".join(p for p in protocols if p), "floor": floor_of(protocols),
                    "ciphers": " ".join(str(c) for c in _items(_get(common, "tls_params", "cipher_suites"))),
                    "upstreams": upstreams, "enforce": enforce, "allow_names": names, "sets_headers": sets,
                    "unguarded": unguarded if enforce is not True else [],
                    "removes_headers": removes, "client_cert_details": details, "health_only": health})
                continue
            if outbound_cluster is not None and len(routes) == 1:
                name, cluster = outbound_cluster
                up = cluster["tls"]
                up_common = _get(up, "common_tls_context") or {}
                up_certs = _items(up_common.get("tls_certificates"))
                up_validation = _get(up_common, "validation_context") or {}
                sans = _items(up_validation.get("match_typed_subject_alt_names")) + _items(up_validation.get("match_subject_alt_names"))
                verify_name = ""
                for san in sans:
                    matcher = _get(san, "matcher") or san
                    verify_name = verify_name or str(_get(matcher, "exact") or "")
                trust = _filename(up_validation.get("trusted_ca"))
                up_protocols = [str(_get(up_common, "tls_params", "tls_minimum_protocol_version") or "")]
                model["outbound"].append({
                    "where": where, "listen": written, "host": host, "port": port,
                    "target": cluster["endpoints"][0] if cluster["endpoints"] else "", "tls": True,
                    "cert": _filename(_get(up_certs[0], "certificate_chain")) if up_certs else "",
                    "key": _filename(_get(up_certs[0], "private_key")) if up_certs else "", "trust": trust,
                    "verify": bool(trust) and str(up_validation.get("trust_chain_verification", "")).upper() != "ACCEPT_UNTRUSTED",
                    "verify_name": verify_name, "protocols": " ".join(p for p in up_protocols if p), "floor": floor_of(up_protocols)})
                continue
            model["listeners"].append({
                "where": where, "listen": written, "host": host, "port": port, "tls": False, "client_auth": "none", "trust": "",
                "cert": "", "key": "", "protocols": "", "floor": "", "ciphers": "", "upstreams": upstreams, "enforce": enforce,
                "allow_names": names, "sets_headers": sets, "unguarded": [], "removes_headers": removes, "client_cert_details": details,
                "health_only": health})
    if not model["listeners"] and not model["outbound"] and not model["unreadable"]:
        model["unreadable"].append(f"{model['file']}: no static listener with a filter chain was found")
    return model


# ---------------------------------------------------------------- stunnel

def read_stunnel(repo: Path, path: Path) -> dict[str, Any]:
    model = _empty("stunnel", _rel(repo, path))
    try:
        text = tlslib.read_regular(path, errors="replace")
    except TimeoutError:
        raise
    except (OSError, ValueError) as problem:
        model["unreadable"].append(f"{model['file']}: {problem}")
        return model
    sections: list[tuple[str, int, dict[str, list[str]]]] = [("(global)", 1, {})]
    for number, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line[0] in ";#":
            continue
        header = re.fullmatch(r"\[([^\]]+)\]", line)
        if header:
            sections.append((header.group(1), number, {}))
            continue
        match = re.fullmatch(r"([A-Za-z][\w.]*)\s*=\s*(.*?)\s*", line)
        if match and match.group(1).lower() == "include":
            model["unreadable"].append(f"{model['file']}:{number}: include = {match.group(2)} is not followed by the gate: "
                                       "the services it adds cannot be read")
        elif match:
            sections[-1][2].setdefault(match.group(1).lower(), []).append(match.group(2))
        else:
            model["unreadable"].append(f"{model['file']}:{number}: a line the gate cannot read")
    base = sections[0][2]

    def value(options: dict[str, list[str]], key: str) -> str:
        found = options.get(key) or base.get(key) or []
        return found[-1] if found else ""

    for name, number, options in sections[1:]:
        where = f"{model['file']}:{number}"
        accept, connect = value(options, "accept"), value(options, "connect")
        is_client = value(options, "client").lower() == "yes"
        verify = value(options, "verify")
        chain = value(options, "verifychain").lower() == "yes"
        peer = value(options, "verifypeer").lower() == "yes"
        require = value(options, "requirecert").lower()
        protocols = [value(options, "sslversionmin") or value(options, "sslversion")]
        no_old = {o.upper() for o in (options.get("options") or []) + (base.get("options") or [])}
        if not protocols[0] and {"NO_SSLV3", "NO_TLSV1", "NO_TLSV1.1"} <= no_old:
            protocols = ["TLSv1.2"]
        host, port = _host_port(accept)
        if is_client:
            names = options.get("checkhost") or []
            verifies = chain or peer or verify in ("2", "3")
            model["outbound"].append({
                "where": where, "listen": accept, "host": host, "port": port, "target": connect, "tls": True,
                "cert": value(options, "cert"), "key": value(options, "key"),
                "trust": value(options, "cafile") or value(options, "capath"), "verify": verifies,
                "verify_name": names[0] if names and verifies else "", "protocols": protocols[0] or "", "floor": floor_of(protocols)})
            continue
        if chain or peer or verify in ("2", "3"):
            client_auth = "want" if require == "no" else "need"
        elif verify == "1":
            client_auth = "want"
        elif verify == "4":
            client_auth = "no-verify"
        else:
            client_auth = "none"
        names = set(options.get("checkhost") or []) or None
        model["listeners"].append({
            "where": where, "listen": accept, "host": host, "port": port, "tls": True, "client_auth": client_auth,
            "trust": value(options, "cafile") or value(options, "capath"), "cert": value(options, "cert"),
            "key": value(options, "key") or value(options, "cert"), "protocols": protocols[0] or "", "floor": floor_of(protocols),
            "ciphers": value(options, "ciphers"), "upstreams": [connect] if connect else [],
            "enforce": True if names else None, "allow_names": names, "sets_headers": {}, "removes_headers": set(),
            "client_cert_details": "", "health_only": False})
    if not model["listeners"] and not model["outbound"]:
        model["unreadable"].append(f"{model['file']}: no service section with accept and connect was found")
    return model


# ---------------------------------------------------------------- Tomcat server.xml

def read_tomcat(repo: Path, path: Path) -> dict[str, Any]:
    """A standalone Tomcat's server.xml: every Connector, the TLS ones with their SSLHostConfig."""
    model = _empty("tomcat", _rel(repo, path))
    try:
        text = tlslib.read_regular(path, errors="replace")
        if "<!ENTITY" in text:
            raise ValueError("an XML entity declaration: refused")
        root = ET.fromstring(text)
    except TimeoutError:
        raise
    except (OSError, ValueError, ET.ParseError) as problem:
        model["unreadable"].append(f"{model['file']}: {str(problem).splitlines()[0]}")
        return model
    lines = text.splitlines()

    def line_of(port: str) -> int:
        for number, line in enumerate(lines, 1):
            if "<Connector" in line and f'port="{port}"' in line:
                return number
        return _line_of(text, f'port="{port}"')

    for connector in root.iter("Connector"):
        port = connector.get("port", "")
        where = f"{model['file']}:{line_of(port)}"
        protocol = connector.get("protocol", "HTTP/1.1")
        ssl = str(connector.get("SSLEnabled", "")).lower() == "true"
        address = connector.get("address", "")
        listen = f"{address}:{port}" if address else port
        if not ssl:
            model["listeners"].append({
                "where": where, "listen": listen, "host": address, "port": port, "tls": False, "client_auth": "none",
                "trust": "", "cert": "", "key": "", "protocols": "", "floor": "", "ciphers": "", "upstreams": [],
                "enforce": None, "allow_names": None, "sets_headers": {}, "removes_headers": set(), "client_cert_details": "",
                "health_only": False, "ajp": "AJP" in protocol.upper()})
            continue
        hosts = list(connector.iter("SSLHostConfig")) or [None]
        for host in hosts:
            attrs = dict(connector.attrib)
            if host is not None:
                attrs.update(host.attrib)
            cert = next(iter(host.iter("Certificate")), None) if host is not None else None
            cert_attrs = dict(cert.attrib) if cert is not None else {}
            verification = (attrs.get("certificateVerification") or "").strip()
            legacy = (connector.get("clientAuth") or "").strip()
            raw = verification or legacy
            client_auth = {"required": "need", "require": "need", "true": "need", "yes": "need", "optional": "want",
                           "want": "want", "optionalnoca": "no-verify", "optional_no_ca": "no-verify", "none": "none",
                           "false": "none", "no": "none", "": "none"}.get(raw.lower(), raw)
            protocols_text = attrs.get("protocols") or attrs.get("sslEnabledProtocols") or ""
            parts = [p for p in re.split(r"[,\s+]+", protocols_text) if p and p.lower() not in ("all",)]
            floor = floor_of([p.lstrip("+") for p in parts if not p.startswith("-")]) if parts else ""
            if protocols_text.strip().lower() == "all":
                floor = "old"
            model["listeners"].append({
                "where": where, "listen": listen, "host": address, "port": port, "tls": True, "client_auth": client_auth,
                "client_auth_raw": raw, "trust": attrs.get("truststoreFile") or attrs.get("caCertificateFile") or "",
                "cert": cert_attrs.get("certificateFile") or cert_attrs.get("certificateKeystoreFile") or attrs.get("keystoreFile", ""),
                "key": cert_attrs.get("certificateKeyFile") or cert_attrs.get("certificateKeystoreFile") or attrs.get("keystoreFile", ""),
                "protocols": protocols_text, "floor": floor, "ciphers": attrs.get("ciphers", ""), "upstreams": [],
                "enforce": None, "allow_names": None, "sets_headers": {}, "removes_headers": set(), "client_cert_details": "",
                "health_only": False, "ajp": False})
    if not model["listeners"]:
        model["unreadable"].append(f"{model['file']}: no Connector element")
    return model


READERS = {"nginx": read_nginx, "envoy": read_envoy, "stunnel": read_stunnel, "tomcat": read_tomcat}


def read(repo: Path, kind: str, path: Path) -> dict[str, Any]:
    reader = READERS.get(str(kind).lower())
    if reader is None:
        model = _empty(str(kind), _rel(repo, path))
        model["unreadable"].append(f"the gate has no reader for a {kind} config (it reads {', '.join(PROXY_KINDS)}); "
                                   "the stage settings in it cannot be judged")
        return model
    if not path.is_file():
        model = _empty(str(kind), _rel(repo, path))
        model["unreadable"].append(f"{_rel(repo, path)}: no such file in the repository")
        return model
    try:
        return reader(repo, path)
    except TimeoutError:
        raise
    except RecursionError:
        why = "nested too deeply to read"
    except Exception as problem:  # noqa: BLE001 - a config the reader trips on is not read, and says why
        why = f"the reader could not read it ({type(problem).__name__}: {str(problem)[:200]})"
    model = _empty(str(kind), _rel(repo, path))
    model["unreadable"].append(f"{_rel(repo, path)}: {why}")
    return model
