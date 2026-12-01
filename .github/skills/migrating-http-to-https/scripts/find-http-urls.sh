#!/usr/bin/env bash
# First-pass inventory for the HTTP -> HTTPS playbook.
# Read-only: it never modifies the repository.
#
# usage: find-http-urls.sh [--strict] <repo-path> [allowlist-file] [--strict]
#   allowlist-file: one entry per line. It applies to URLs, one at a time, in the
#   "Plain-http URLs" section only: each http:// URL of a line is compared with the
#   entries, and the line is left out only when every http:// URL on it is covered.
#   An entry is compared with the URL alone, never with the file path or the rest
#   of the line. An entry covers a URL that starts with it, at a boundary: after
#   the entry the URL ends or goes on with /, ?, #, or a colon and a digit (so
#   http://example.org covers http://example.org/x, never
#   http://example.org.evil.test/x). An entry that itself ends in /, ?, #, = or &
#   needs no boundary after it. An entry without a scheme (mozilla.org/MPL) is
#   compared with the URL after its http://. The scheme and host are compared in
#   any letter case.
#   Blank lines and lines starting with # are ignored, and so is a line ending
#   (CR). An entry shorter than 8 characters is refused (an entry such as "http"
#   would cover every URL), and so is an entry without a host: each entry starts
#   with a host name followed by / (mozilla.org/MPL), or with a scheme and a host
#   (http://localhost:8080). The number of URLs each entry covers is printed at the
#   end. The other sections and --strict never use the allowlist.
#   An https-allowlist.txt already in the repository is reported at the top of
#   the output: it came with the repository and is not used unless passed here.
#
#   Skipped: installed skills (.github, .agents, .claude, .cursor, .copilot, .codex,
#   .windsurf and .gemini, each /skills/, at any depth), the toolkit's own records
#   (codebase-analysis, tls-migration, https-migration) and .git and node_modules
#   folders, at any depth; vendor/, local/ and blib/ at the repository root only
#   (Perl's carton and build folders). They quote http:// URLs and client code as
#   data, or are not the project's own code.
#
#   --strict: exit 1 when the section "Outbound clients that follow redirects" or
#   the disabled-verification lines of "TLS verification settings" hold a line
#   outside documentation files (*.md, *.txt, *.rst). Without --strict the exit
#   code is 0 whatever is found (2 for a usage or allowlist error). The searches
#   are patterns: a form they do not know passes. Exit 0 is necessary, not
#   sufficient: read every outbound client the inventory lists.
set -euo pipefail

strict=0
positional=()
for arg in "$@"; do
  if [[ "$arg" == --strict ]]; then strict=1; else positional+=("$arg"); fi
done
set -- ${positional[@]+"${positional[@]}"}

if [[ $# -lt 1 || $# -gt 2 || ! -d "$1" ]]; then
  echo "usage: $(basename "$0") [--strict] <repo-path> [allowlist-file]" >&2
  exit 2
fi

repo_path="$1"
while [[ "$repo_path" == */ && "$repo_path" != / ]]; do repo_path="${repo_path%/}"; done
# A path that starts with - would be read as an option by grep and find.
[[ "$repo_path" == -* ]] && repo_path="./$repo_path"
allowlist_file="${2:-}"
[[ "$allowlist_file" == -* ]] && allowlist_file="./$allowlist_file"

if [[ -n "$allowlist_file" && ! -f "$allowlist_file" ]]; then
  echo "allowlist file not found: $allowlist_file" >&2
  exit 2
fi

# The allowlist's entries: comments, blank lines and a line ending (CR) removed.
entries_file="$(mktemp)"
trap 'rm -f "$entries_file"' EXIT
if [[ -n "$allowlist_file" ]]; then
  { tr -d '\r' < "$allowlist_file" | grep -v -E '^[[:space:]]*(#|$)' || true; } > "$entries_file"
  short_entries="$(awk 'length($0) < 8' "$entries_file")"
  if [[ -n "$short_entries" ]]; then
    echo "allowlist refused: entries shorter than 8 characters drop too much:" >&2
    printf '  %s\n' "$short_entries" >&2
    exit 2
  fi
  # A host, then a path, or a scheme and a host: an entry the length rule lets through
  # can still be a path fragment or a word that occurs in every line.
  host='(localhost|([A-Za-z0-9-]+\.)+[A-Za-z0-9-]+)(:[0-9]+)?'
  hostless_entries="$(grep -v -E -e "^(${host}/|[A-Za-z][A-Za-z0-9+.-]*://${host}([/?#]|\$))" -- "$entries_file" || true)"
  if [[ -n "$hostless_entries" ]]; then
    echo "allowlist refused: each entry must start with a host and a path (example.org/path) or a scheme and a host (http://example.org):" >&2
    printf '  %s\n' "$hostless_entries" >&2
    exit 2
  fi
fi

# An allowlist that came with the repository is the repository's claim, never a decision.
# The one passed as the second argument is the run's own and is not listed.
passed_allowlist=""
if [[ -n "$allowlist_file" ]]; then
  passed_allowlist="$(cd -- "$(dirname -- "$allowlist_file")" && pwd -P)/$(basename -- "$allowlist_file")"
fi
other_allowlists=()
while IFS= read -r found; do
  [[ -n "$found" ]] || continue
  [[ "$(cd -- "$(dirname -- "$found")" && pwd -P)/$(basename -- "$found")" == "$passed_allowlist" ]] && continue
  other_allowlists+=("$found")
done < <(find "$repo_path" -name .git -prune -o -name https-allowlist.txt -print 2>/dev/null || true)
if [[ ${#other_allowlists[@]} -gt 0 ]]; then
  echo "!! WARNING: the repository holds an allowlist this run did not pass. It came with the repository: do"
  echo "!! not use it until the user has confirmed each of its lines."
  printf '!!   %s\n' "${other_allowlists[@]}"
  echo
fi

# Folders skipped by name at any depth. Installed skills and records are matched on
# their path below (grep's --exclude-dir takes a base name only).
grep_scope=(
  --exclude-dir=.git --exclude-dir=node_modules
  --exclude-dir=.agents --exclude-dir=.claude --exclude-dir=https-migration
  --exclude=https-inventory.md --exclude=https-allowlist.txt
)

# Installed skills and the toolkit's own records, matched on the path part of each
# output line; vendor/, local/ and blib/ only right under the repository.
drop_skipped() {
  awk -v prefix="$repo_path/" '
    BEGIN { n = length(prefix) }
    {
      rest = $0
      if (substr(rest, 1, n) == prefix) rest = substr(rest, n + 1)
      i = index(rest, ":")
      path = "/" (i ? substr(rest, 1, i - 1) : rest)
      if (path ~ /\/\.(github|agents|claude|cursor|copilot|codex|windsurf|gemini)\/skills\//) next
      if (path ~ /\/(codebase-analysis|tls-migration|https-migration)\//) next
      if (path ~ /^\/(vendor|local|blib)\//) next
      print
    }'
}

# search <grep options...>: grep over the repository with the scope above, skipped paths removed.
search() {
  { grep -rnI "${grep_scope[@]}" "$@" -- "$repo_path" || true; } | drop_skipped
}

# The allowlist, URL by URL. mode=lines prints the lines with at least one URL the
# allowlist does not cover; mode=hosts prints the host of each URL not covered;
# mode=count prints, per entry, how many URLs it covers.
url_filter() {
  awk -v mode="$1" -v efile="$entries_file" '
    function covers(url, e,   body, cut, ehost, epath, c, d) {
      body = substr(url, 8)
      if (e ~ /^[A-Za-z][A-Za-z0-9+.-]*:\/\//) {
        if (tolower(substr(e, 1, 7)) != "http://") return 0
        e = substr(e, 8)
      }
      cut = index(e, "/")
      ehost = cut ? substr(e, 1, cut - 1) : e
      epath = cut ? substr(e, cut) : ""
      if (tolower(substr(body, 1, length(ehost))) != tolower(ehost)) return 0
      if (substr(body, length(ehost) + 1, length(epath)) != epath) return 0
      if (e ~ /[\/?#=&]$/) return 1
      c = substr(body, length(e) + 1, 1)
      d = substr(body, length(e) + 2, 1)
      return c == "" || c == "/" || c == "?" || c == "#" || (c == ":" && d ~ /[0-9]/)
    }
    BEGIN {
      n = 0
      while ((getline e < efile) > 0) if (e != "") { n++; ent[n] = e; hits[n] = 0 }
      url_re = "[Hh][Tt][Tt][Pp]://[^ \t\"\047<>`(){}|\\\\]*"
    }
    {
      line = $0
      if (match(line, /:[0-9]+:/)) text = substr(line, RSTART + RLENGTH); else text = line
      kept = 0
      while (match(text, url_re)) {
        url = substr(text, RSTART, RLENGTH)
        text = substr(text, RSTART + RLENGTH)
        sub(/[.,;:!]+$/, "", url)
        covered = 0
        for (k = 1; k <= n; k++) if (covers(url, ent[k])) { covered = 1; hits[k]++ }
        if (!covered) {
          kept = 1
          if (mode == "hosts") {
            h = substr(url, 8)
            if (match(h, /^[A-Za-z0-9._-]+/)) print "http://" substr(h, 1, RLENGTH)
            else print "http://"
          }
        }
      }
      if (mode == "lines" && kept) print line
    }
    END { if (mode == "count") for (k = 1; k <= n; k++) printf "%d  %s\n", hits[k], ent[k] }'
}

# Lines whose file is not documentation (*.md, *.txt, *.rst): only those fail --strict.
not_docs() {
  { grep -v -i -E '^[^:]*\.(md|txt|rst):[0-9]+:' || true; } | { grep -v '^$' || true; }
}

# Prints a titled section of lines matching an extended regex (any letter case).
# '|| true' throughout because no matches is a valid result.
report_matches() {
  echo
  echo "## $1"
  search -iE -e "$2"
}

echo "## Plain-http URLs"
# Fixed-string match, any letter case, so interpolated hosts such as "http://$host/"
# and HTTP://HOST are caught too.
raw_http_lines="$(search -iF -e 'http://')"
plain_http_lines="$(printf '%s\n' "$raw_http_lines" | { grep -v '^$' || true; } | url_filter lines)"
if [[ -n "$plain_http_lines" ]]; then
  echo "$plain_http_lines"
  echo "Plain-http lines remaining: $(echo "$plain_http_lines" | wc -l | tr -d ' ')"
  echo
  echo "## Plain-http hosts by frequency (top 20)"
  # A host that appears hundreds of times is usually a licence header or a
  # vendored library: allowlist it, then re-run.
  printf '%s\n' "$plain_http_lines" | url_filter hosts | sort | uniq -c | sort -rn | head -20
else
  echo "Plain-http lines remaining: 0"
fi

report_matches "TLS verification settings" \
  'verify_hostname|SSL_verify_mode|PERL_LWP_SSL_VERIFY_HOSTNAME|verify_SSL|--insecure|--no-check-certificate|curl[^|;]* -[a-z]*k[a-z]*( |$)|verify[[:space:]]*=|CERT_NONE|check_hostname|_create_unverified_context|InsecureSkipVerify|rejectUnauthorized|strictSSL|NODE_TLS_REJECT_UNAUTHORIZED|checkServerIdentity|TrustAll|TrustManager|HostnameVerifier|checkServerTrusted|EndpointIdentificationAlgorithm|ServerCertificateValidationCallback|ServerCertificateCustomValidationCallback|RemoteCertificateValidationCallback|DangerousAcceptAnyServerCertificateValidator|sslVerify|GIT_SSL_NO_VERIFY|CURLOPT_SSL_VERIFY'

# The settings above include ones that switch checking on (verify_hostname => 1); only
# the forms that switch it off are counted, and only those fail --strict. The forms
# follow the TLS gate's rules (migrating-service-calls-to-tls, scan_rules.py,
# VERIFY_OFF_RULES), written as line patterns.
q="[\"']"
disabled_forms=(
  # Perl and curl
  'verify_hostname[[:space:]]*=>[[:space:]]*0'
  'SSL_verify_mode[[:space:]]*=>[[:space:]]*(0|SSL_VERIFY_NONE)'
  'PERL_LWP_SSL_VERIFY_HOSTNAME[^0-9A-Za-z]*0'
  'verify_SSL[[:space:]]*=>[[:space:]]*0'
  '--insecure' '--no-check-certificate'
  'curl[^|;]* -[a-zA-Z]*k[a-zA-Z]*( |$)'
  'CURLOPT_SSL_VERIFY(PEER|HOST)[^,]*,[[:space:]]*(0|false)'
  # Git
  'ssl[Vv]erify[[:space:]]*=?[[:space:]]*false' 'GIT_SSL_NO_VERIFY'
  # Python
  'verify[[:space:]]*=[[:space:]]*False' "${q}verify${q}[[:space:]]*:[[:space:]]*False"
  '(^|[^A-Za-z0-9_.])(verify_)?ssl[[:space:]]*=[[:space:]]*False'
  'PYTHONHTTPSVERIFY[^0-9A-Za-z]*0'
  'CERT_NONE' 'check_hostname[[:space:]]*=[[:space:]]*False' '_create_unverified_context'
  # Go and YAML
  'InsecureSkipVerify[[:space:]]*[:=][[:space:]]*true'
  "[Ii]nsecure[-_]?[Ss]kip[-_]?([Tt][Ll][Ss][-_]?)?[Vv]erify${q}?[[:space:]]*[:=][[:space:]]*${q}?true"
  # Node
  "${q}?rejectUnauthorized${q}?[[:space:]]*[:=][[:space:]]*(false|0|!1)"
  "${q}?strictSSL${q}?[[:space:]]*[:=][[:space:]]*false"
  'NODE_TLS_REJECT_UNAUTHORIZED[^0-9A-Za-z]*0'
  'checkServerIdentity[[:space:]]*[:=][[:space:]]*(\([^)]*\)|[A-Za-z_$][A-Za-z0-9_$]*)[[:space:]]*=>[[:space:]]*(undefined|null|\{[[:space:]]*(return[[:space:]]*(undefined|null)?[[:space:]]*;?[[:space:]]*)?\})'
  'checkServerIdentity[[:space:]]*[:=][[:space:]]*function[[:space:]]*[A-Za-z0-9_$]*[[:space:]]*\([^)]*\)[[:space:]]*\{[[:space:]]*(return[[:space:]]*(undefined|null)?[[:space:]]*;?[[:space:]]*)?\}'
  # Java and Kotlin: trust-all, host-name checking off, a hand-written trust manager
  '[Tt]rustAll' 'TrustSelfSignedStrategy' 'InsecureTrustManagerFactory'
  'NoopHostnameVerifier' 'ALLOW_ALL_HOSTNAME_VERIFIER' 'AllowAllHostnameVerifier'
  '([Hh]ostnameVerifier|SSLConnectionSocketFactory|SSLSocketFactory|TlsStrategy)[^;{}]*->[[:space:]]*(\{[[:space:]]*return[[:space:]]+)?(true|Boolean\.TRUE)'
  '[Hh]ostnameVerifier[[:space:]]*\{[^{}]*->[[:space:]]*true[[:space:]]*\}'
  'boolean[[:space:]]+verify[[:space:]]*\([^)]*SSLSession[^)]*\)[[:space:]]*\{[[:space:]]*return[[:space:]]+true'
  'X509(Extended)?TrustManager[[:space:]]*\([[:space:]]*\)[[:space:]]*\{'
  'loadTrustMaterial[[:space:]]*\([^;{}]*(->|::|new[[:space:]]+TrustStrategy)'
  '[Ee]ndpointIdentificationAlgorithm[[:space:]]*\([[:space:]]*(null|"")[[:space:]]*\)'
  'disableHostnameVerification'
  # .NET
  '(Server|Remote)Certificate[A-Za-z]*ValidationCallback.*(=>[[:space:]]*true|return[[:space:]]+true)'
  'DangerousAcceptAnyServerCertificateValidator'
)
disabled_pattern="$(IFS='|'; printf '%s' "${disabled_forms[*]}")"

# Go: InsecureSkipVerify set from anything but the literal false (a variable, a call):
# it can be true at run time.
go_skip_verify() {
  search -E -e 'InsecureSkipVerify[[:space:]]*(:|=[^=])' |
    { grep -v -E 'InsecureSkipVerify[[:space:]]*[:=][[:space:]]*(false|true)([^A-Za-z0-9_]|$)' || true; }
}

# Java and Kotlin: a checkServerTrusted or checkClientTrusted whose body is empty, also
# when the parameters or the braces run over several lines.
empty_trust_checks() {
  local file
  { grep -rlIE "${grep_scope[@]}" -e 'check(Server|Client)Trusted' -- "$repo_path" || true; } | drop_skipped |
    while IFS= read -r file; do
      [[ -f "$file" ]] || continue
      awk '
        { line[NR] = $0 }
        END {
          for (i = 1; i <= NR; i++) {
            if (line[i] !~ /check(Server|Client)Trusted[ \t]*\(/) continue
            s = ""
            for (j = i; j <= NR && j < i + 8; j++) { t = line[j]; sub(/\/\/.*$/, "", t); s = s " " t }
            gsub(/\/\*[^*]*\*\//, " ", s)
            if (s ~ /check(Server|Client)Trusted[ \t]*\([^)]*\)[^{;]*\{[ \t]*(return[ \t]*;[ \t]*)?\}/ ||
                s ~ /check(Server|Client)Trusted[ \t]*\([^)]*\)[ \t]*(:[ \t]*Unit[ \t]*)?=[ \t]*Unit/)
              printf "%s:%d:%s\n", FILENAME, i, line[i]
          }
        }' "$file"
    done
}

disabled_lines="$({ search -E -e "$disabled_pattern"; go_skip_verify; empty_trust_checks; } | awk 'NF && !seen[$0]++')"
echo
echo "### Disabled verification"
[[ -n "$disabled_lines" ]] && printf '%s\n' "$disabled_lines"
disabled_count="$(printf '%s\n' "$disabled_lines" | not_docs | grep -c . || true)"
echo "Disabled-verification lines (outside documentation): $disabled_count"

# The text of the call that starts on line <n> of <file>: from that line until its
# parentheses close (at most 20 lines), comments after # or // left out.
call_text() {
  awk -v start="$2" '
    NR < start { next }
    NR >= start + 20 { exit }
    {
      t = $0
      sub(/[ \t]#.*$/, "", t); sub(/^#.*$/, "", t); sub(/[ \t]\/\/.*$/, "", t); sub(/^[ \t]*\/\/.*$/, "", t)
      out = out " " t
      o = gsub(/\(/, "(", t); c = gsub(/\)/, ")", t)
      depth += o - c; opened += o
      if (opened && depth <= 0) exit
    }
    END { print out }' "$1"
}

# Outbound clients that follow redirects: a client that follows https -> http undoes the move.
# scan_redirects <line regex> <guard in the same file> <guard in the call> [file suffixes]
scan_redirects() {
  local line_re="$1" file_guard="$2" call_guard="$3" suffixes="${4:-}" hit file number
  search -E -e "$line_re" |
    while IFS= read -r hit; do
      [[ -n "$hit" ]] || continue
      file="$(printf '%s\n' "$hit" | sed -E 's/:[0-9]+:.*$//')"
      if [[ -n "$suffixes" ]] && ! printf '%s\n' "$file" | grep -qiE -e "\.($suffixes)\$"; then continue; fi
      if [[ -n "$call_guard" && -f "$file" ]]; then
        number="$(printf '%s\n' "${hit#"$file":}" | sed -E 's/^([0-9]+):.*$/\1/')"
        if call_text "$file" "$number" | grep -qE -e "$call_guard"; then continue; fi
      fi
      if [[ -n "$file_guard" && -f "$file" ]] && grep -qE -e "$file_guard" -- "$file"; then continue; fi
      printf '%s\n' "$hit"
    done
}

js='js|mjs|cjs|jsx|ts|tsx|mts|cts|vue|svelte'
echo
echo "## Outbound clients that follow redirects"
redirect_lines="$(
  {
  # Python urllib: no class deriving from HTTPRedirectHandler in the file.
  scan_redirects '(^|[^A-Za-z0-9_])(urlopen|build_opener)\(' \
    'class[[:space:]]+[A-Za-z_][A-Za-z0-9_]*[[:space:]]*\([^)]*HTTPRedirectHandler' ''
  # Python requests: the call does not switch redirects off; a session in a file that
  # never sets max_redirects = 0; allow_redirects=True anywhere.
  scan_redirects '(^|[^A-Za-z0-9_])requests\.(get|post|put|patch|delete|head|options|request)\(' '' \
    'allow_redirects[[:space:]]*=[[:space:]]*False'
  scan_redirects '(^|[^A-Za-z0-9_])requests\.([Ss]ession)\(' 'max_redirects[[:space:]]*=[[:space:]]*0([^0-9]|$)' '' 'py'
  scan_redirects 'allow_redirects[[:space:]]*=[[:space:]]*True' '' ''
  scan_redirects '(^|[^A-Za-z0-9_])httpx\.(get|post|put|patch|delete|head|options|request|stream|Client|AsyncClient)\(' '' \
    'follow_redirects[[:space:]]*=[[:space:]]*False'
  # curl -L / --location without --proto-redir.
  scan_redirects '(^|[^A-Za-z0-9_-])curl([[:space:]].*)?[[:space:]](-[A-Za-z]*L[A-Za-z]*|--location[A-Za-z-]*)([[:space:]]|$)' '' '--proto-redir'
  # Java HttpClient; OkHttp, which follows https -> http unless told not to.
  scan_redirects 'followRedirects\([^)]*(ALWAYS|NORMAL)' '' ''
  scan_redirects 'OkHttpClient(\.Builder)?[[:space:]]*\(' \
    'follow(Ssl)?Redirects[[:space:]]*\([[:space:]]*false|followSslRedirects[[:space:]]*=[[:space:]]*false' '' 'java|kt|kts|scala|groovy'
  # Node: follow-redirects, or maxRedirects other than 0; fetch without redirect: error or
  # manual; axios without maxRedirects: 0 or a beforeRedirect hook.
  scan_redirects 'follow-redirects|maxRedirects[[:space:]]*[:=][[:space:]]*[1-9]' '' ''
  scan_redirects '(^|[^A-Za-z0-9_.$])fetch[[:space:]]*\(|(window|globalThis|self)\.fetch[[:space:]]*\(' '' \
    "redirect[[:space:]]*:[[:space:]]*[\"'\`](error|manual)" "$js"
  scan_redirects "(^|[^A-Za-z0-9_.\$])axios[[:space:]]*\(|axios[\"']?\)?\.(get|post|put|patch|delete|head|options|request|create)[[:space:]]*\(" \
    'axios\.defaults\.maxRedirects[[:space:]]*=[[:space:]]*0([^0-9]|$)' 'maxRedirects[[:space:]]*:[[:space:]]*0([^0-9]|$)|beforeRedirect' "$js"
  # Go: an http.Client in a file with no CheckRedirect; http.Get and the other
  # DefaultClient calls in a file that does not set DefaultClient.CheckRedirect.
  scan_redirects 'http\.Client[[:space:]]*\{' 'CheckRedirect' ''
  scan_redirects '(^|[^A-Za-z0-9_])http\.(Get|Post|PostForm|Head)\(|http\.DefaultClient' 'DefaultClient\.CheckRedirect' '' 'go'
  # Perl: LWP::UserAgent in a file with no max_redirect or requests_redirectable.
  scan_redirects 'LWP::UserAgent' 'max_redirect|requests_redirectable' ''
  } | awk 'NF && !seen[$0]++'
)"
[[ -n "$redirect_lines" ]] && printf '%s\n' "$redirect_lines"
redirect_count="$(printf '%s\n' "$redirect_lines" | not_docs | grep -c . || true)"
echo "Redirect-following lines (outside documentation): $redirect_count"

report_matches "Scheme detection and URL building" \
  'SERVER_PORT|SERVER_NAME|X[-_]FORWARDED[-_]PROTO|url_scheme|ENV\{.?HTTPS.?\}|->https([^A-Za-z_]|$)|->protocol([^A-Za-z_]|$)|request\.scheme|req\.protocol|req\.secure|is_secure\(|isSecure\(|getScheme\(|r\.TLS[^A-Za-z]|SECURE_PROXY_SSL_HEADER|trust proxy|ForwardedHeaders'

report_matches "Cookies" \
  'Set-Cookie|send_cookie\(|bake_cookie|CGI::Cookie|-secure|httponly|samesite|set_cookie\(|res\.cookie\(|SESSION_COOKIE_SECURE|CSRF_COOKIE_SECURE|new Cookie\(|setSecure\(|http\.Cookie\{|express-session|cookie-session'

report_matches "Outbound HTTP clients" \
  'LWP::UserAgent|HTTP::Tiny|Net::HTTP|XMLRPC::Lite->|SOAP::Lite->|WWW::Mechanize|Mojo::UserAgent|protocols_allowed|urllist|(^|[^A-Za-z_])(curl|wget) |(^|[^A-Za-z0-9_])(requests|httpx|aiohttp|urllib3?)\.|urlopen\(|(^|[^A-Za-z0-9_.])fetch\(|axios|superagent|https?\.(request|get)\(|HttpClient|HttpURLConnection|RestTemplate|WebClient|OkHttpClient|http\.(Get|Post|Head|NewRequest|Client)|HttpWebRequest'

report_matches "Inbound plain listeners (report only)" \
  'ListenAndServe\(|HTTPServer\(|http\.createServer\(|\.listen\([[:space:]]*[0-9]|app\.run\(|uvicorn\.run\(|HttpServer\.create\(|serve_forever\('

report_matches "Other plaintext protocols (out of scope; report only)" \
  'Net::LDAP|Net::SMTP|Net::FTP|ldap://|ftp://|smtp://'

if [[ -n "$allowlist_file" ]]; then
  echo
  echo "## URLs covered per allowlist entry (plain-http section)"
  printf '%s\n' "$raw_http_lines" | { grep -v '^$' || true; } | url_filter count
fi

if [[ $strict -eq 1 ]]; then
  echo
  if [[ $redirect_count -gt 0 || $disabled_count -gt 0 ]]; then
    echo "strict: FAIL, $redirect_count redirect-following line(s) and $disabled_count disabled-verification line(s) outside documentation files"
    exit 1
  fi
  echo "strict: pass, no redirect-following or disabled-verification line outside documentation files"
fi
