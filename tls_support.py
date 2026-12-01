"""Mutual-TLS support for the monitor (migration rows HTTP-003 and HTTP-004).

Two sides, both standard library only (no Flask, no requests import) so the logic can be tested on its own:

* Producer, a node (``monitor.mode`` is ``node``): the listener asks callers for a client certificate, the app reads
  the certificate's common name (CN) from the request, checks it against the allowlist file, answers 403 for a CN that
  is not listed, and writes one access-log line per request in the format the readiness check reads.
* Consumer, the monitor (``monitor.mode`` is ``app``): builds the URL of each call to a node from the configured
  scheme and, for https, the CA bundle, client certificate and key paths. Never switches verification off.

Stage settings come from the environment (names as in the skill's Python page):
``TLS_CLIENT_AUTH`` (off, want, need), ``TLS_LEGACY_HTTP_ENABLED`` (true, false), ``TLS_ALLOWLIST_ENFORCE`` (true,
false). The gate's stage check reads the words want and need, so env files write those; ``optional`` and ``required``
are accepted as the same two modes. A variable that is not set means the FINAL stage (client certificate needed, plain
HTTP closed, allowlist enforced) as soon as the node serves TLS: never "off". A node without a certificate refuses to
start. Paths come from the config file; a path setting may name an environment variable (``$TLS_PRIVATE_DIR/...``).
Private keys are never read here.
"""
import json
import os
import re
import ssl
import threading
from collections import namedtuple
from datetime import datetime, timezone
from urllib.parse import quote

ACCESS_MARKER = 'tls-migration access'
PROBE_HEADER = 'X-TLS-Migration-Probe'
_SCHEMES = ('http', 'https')  # the schemes an access-log line may name

_CLIENT_AUTH_MODES = {'off': 'off', 'want': 'want', 'optional': 'want', 'need': 'need', 'required': 'need'}
_BOOLEANS = {'true': True, 'false': False}
_CN_PATTERN = re.compile(r'[A-Za-z0-9_.-]{1,64}')
_PROBE_PATTERN = re.compile(r'[A-Za-z0-9]{1,8}')
_ALLOWLIST_ID_LINE = re.compile(r'''^\s*-\s*id\s*:\s*(?:"([^"]*)"|'([^']*)'|([^\s#]+))\s*(?:#.*)?$''')


class TlsConfigError(ValueError):
    """A TLS setting is missing or wrong. The service refuses to start rather than run without the protection."""


# ---------------------------------------------------------------------------------------------------------------
# Producer: stage settings and listener plan

StageSettings = namedtuple('StageSettings', 'client_auth legacy_http enforce legacy_http_written')
ListenerPlan = namedtuple('ListenerPlan', 'tls_port plain_port')

STAGE_VARIABLES = ('TLS_CLIENT_AUTH', 'TLS_LEGACY_HTTP_ENABLED', 'TLS_ALLOWLIST_ENFORCE')
STAGE_ENV_FILE = os.path.join('tls-migration', 'env', 'node.env')  # the values of the current stage, loaded by the launchers


def read_stage_settings(environ, tls_on=False):
    """The three stage variables. A word that is not one of the documented ones is an error, never a guess.

    A variable that is not set means, with ``tls_on`` (the node serves TLS), the FINAL stage: a client certificate is
    needed, plain HTTP is closed and the allowlist is enforced. Unset never means off once TLS is configured: a launcher
    that forgot to export the stage variables must not start a weaker node. Without ``tls_on`` (no TLS listener, the
    monitor's own browser listener) unset means the behaviour before the migration."""
    final = bool(tls_on)
    raw_auth = environ.get('TLS_CLIENT_AUTH')
    if raw_auth is None:
        client_auth = 'need' if final else 'off'
    else:
        client_auth = _CLIENT_AUTH_MODES.get(raw_auth.strip().lower())
        if client_auth is None:
            raise TlsConfigError('TLS_CLIENT_AUTH must be off, want or need (optional and required are accepted too)')
    flags = {}
    for name, default in (('TLS_LEGACY_HTTP_ENABLED', not final), ('TLS_ALLOWLIST_ENFORCE', final)):
        raw = environ.get(name)
        if raw is None:
            flags[name] = default
        elif raw.strip().lower() in _BOOLEANS:
            flags[name] = _BOOLEANS[raw.strip().lower()]
        else:
            raise TlsConfigError('%s must be true or false' % name)
    return StageSettings(client_auth, flags['TLS_LEGACY_HTTP_ENABLED'], flags['TLS_ALLOWLIST_ENFORCE'],
                         'TLS_LEGACY_HTTP_ENABLED' in environ)


def read_stage_env_file(path):
    """The stage variables written in an env file (``NAME=value`` lines, as ``tls-migration/env/node.env``), and
    nothing else from it. A missing or unreadable file gives nothing: the node then starts the final stage."""
    values = {}
    try:
        with open(path, encoding='utf-8') as handle:
            lines = handle.read().splitlines()
    except (OSError, UnicodeDecodeError):
        return values
    for line in lines:
        line = line.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue
        name, _, value = line.partition('=')
        name, value = name.strip(), value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in '"\'':
            value = value[1:-1]
        if name in STAGE_VARIABLES:
            values[name] = value
    return values


def stage_environment(environ, env_file):
    """A copy of ``environ`` with the stage variables of ``env_file`` filled in where the environment sets none.
    What the launcher is given explicitly wins; the file is the record of the current stage."""
    merged = dict(environ)
    for name, value in read_stage_env_file(env_file).items():
        merged.setdefault(name, value)
    return merged


_PATH_SETTINGS = {'server': ('tls_cert', 'tls_key', 'tls_client_ca', 'tls_allowlist', 'tls_access_log'),
                  'node_client': ('tls_ca', 'tls_cert', 'tls_key')}
_VARIABLE = re.compile(r'\$(?:([A-Za-z_][A-Za-z0-9_]*)|\{([A-Za-z_][A-Za-z0-9_]*)\})')


def expand_tls_paths(config, environ):
    """Replace ``$NAME`` and ``${NAME}`` in the TLS path settings of a loaded config (``server.tls_*`` and
    ``node_client.tls_*``) with the environment's value, in place. A variable that is not set is an error: a path
    never keeps a ``$`` in it, and a key is never looked for in a guessed place. Other settings are not touched."""
    for section, names in _PATH_SETTINGS.items():
        settings = config.get(section)
        if not isinstance(settings, dict):
            continue
        for name in names:
            value = settings.get(name)
            if not isinstance(value, str):
                continue

            def replace(match, name=name, section=section):
                variable = match.group(1) or match.group(2)
                if variable not in environ:
                    raise TlsConfigError('"%s.%s" names the variable %s, which is not set' % (section, name, variable))
                return environ[variable]

            settings[name] = _VARIABLE.sub(replace, value)


def plan_listeners(server_config, stage):
    """Which listeners start.

    * No ``tls_cert``: one plain listener on ``port`` (unchanged behaviour).
    * ``tls_cert`` without ``tls_port``: one TLS listener on ``port`` (the behaviour of the monitor's own HTTPS
      change; no plain listener exists beside it).
    * ``tls_cert`` and ``tls_port``: TLS on ``tls_port``; the old plain listener stays on ``port`` only while
      ``TLS_LEGACY_HTTP_ENABLED`` is true (stages 2 to 5) and is gone at stage 6.
    """
    port = server_config['port']
    if not server_config.get('tls_cert'):
        return ListenerPlan(None, port)
    tls_port = server_config.get('tls_port')
    if tls_port is None:
        return ListenerPlan(port, None)
    if not isinstance(tls_port, int) or isinstance(tls_port, bool) or not 0 < tls_port < 65536:
        raise TlsConfigError('"server.tls_port" must be a port number')
    if tls_port == port:
        raise TlsConfigError('"server.tls_port" must differ from "server.port" (the plain listener of the old consumers)')
    return ListenerPlan(tls_port, port if stage.legacy_http else None)


def apply_client_auth(context, client_auth, ca_path):
    """Ask TLS clients for a certificate and verify it against the CA bundle. ``off`` leaves the context as it is
    (a server context asks for none by default). TLS 1.2 as the minimum is set by the caller."""
    if client_auth == 'off':
        return
    context.load_verify_locations(cafile=ca_path)
    context.verify_mode = ssl.CERT_OPTIONAL if client_auth == 'want' else ssl.CERT_REQUIRED


# ---------------------------------------------------------------------------------------------------------------
# Producer: who is calling

PeerIdentity = namedtuple('PeerIdentity', 'scheme has_cert cn')
"""scheme: 'http' or 'https'. has_cert: True, False, or None when the certificate could not be read. cn: the single,
well-formed common name of the verified certificate, or None (no certificate, none, several or an odd one)."""


def common_name(peercert):
    """The CN of a verified peer certificate as ``ssl.getpeercert()`` returns it. A subject with no CN, with more
    than one, or with characters outside letters, digits, dot, dash and underscore has no usable CN: it is never
    matched against the allowlist and never written into the access log."""
    names = [value for rdn in peercert.get('subject', ()) for key, value in rdn if key == 'commonName']
    if len(names) != 1 or not _CN_PATTERN.fullmatch(names[0]):
        return None
    return names[0]


def peer_identity(connection):
    """Who is on an accepted connection. ``connection`` is the accepted socket: an SSL socket carries the verified
    peer certificate, a plain socket has none."""
    getpeercert = getattr(connection, 'getpeercert', None)
    if getpeercert is None:
        return PeerIdentity('http', False, None)
    try:
        certificate = getpeercert()
    except (ValueError, OSError):  # the handshake has not finished, or the socket is gone
        return PeerIdentity('https', None, None)
    if not certificate:
        return PeerIdentity('https', False, None)
    return PeerIdentity('https', True, common_name(certificate))


class Allowlist(object):
    """The consumer ids of ``allowed-consumers.yaml`` (the ``- id: <name>`` lines). Re-read whenever the file
    changes, so a removed line cuts a consumer off at once. A missing or unreadable file allows nobody."""

    def __init__(self, path):
        self.path = path
        self._lock = threading.Lock()
        self._stamp = None
        self._ids = frozenset()

    def ids(self):
        try:
            info = os.stat(self.path)
            stamp = (info.st_mtime_ns, info.st_size, info.st_ino)
        except OSError:
            stamp = None
        with self._lock:
            if stamp != self._stamp or stamp is None:
                self._ids = self._read() if stamp is not None else frozenset()
                self._stamp = stamp
            return self._ids

    def _read(self):
        try:
            with open(self.path, encoding='utf-8') as handle:
                lines = handle.read().splitlines()
        except (OSError, UnicodeDecodeError):
            return frozenset()
        found = set()
        for line in lines:
            match = _ALLOWLIST_ID_LINE.match(line)
            if match:
                found.add(match.group(1) or match.group(2) or match.group(3))
        return frozenset(found)


def decide(peer, client_auth, enforce, protected, ids):
    """(status, allowed) for one request. ``status`` is None to serve, or 400 or 403. ``allowed`` is the access
    line's field: yes, no or n/a (no certificate to judge, or no allowlist to judge it by).

    * Plain HTTP (the legacy listener): served; it carries no certificate and is not judged.
    * TLS without a certificate: answered 400 when client certificates are required (the handshake already refuses
      it; this is the second line); 403 on a protected route while the allowlist is enforced; otherwise served.
    * TLS with a certificate: allowed when its CN is on the allowlist. When enforcing, a protected route answers 403
      for any other CN. Where the server cannot tell who is calling, enforcing fails closed (403).
    """
    if peer is None:
        return (403 if enforce and protected else None), 'n/a'
    if peer.scheme == 'http':
        return None, 'n/a'
    if peer.has_cert is None:
        return (403 if enforce and protected else None), 'n/a'
    if not peer.has_cert:  # required: 400; enforcing on a protected route: 403 (fail closed, security review)
        return (400 if client_auth == 'need' else 403 if enforce and protected else None), 'n/a'
    if ids is None:  # no allowlist to judge by: validated away at start-up when enforcing, fail closed regardless
        return (403 if enforce and protected else None), 'n/a'
    allowed = 'yes' if peer.cn is not None and peer.cn in ids else 'no'
    if enforce and protected and allowed != 'yes':
        return 403, allowed
    return None, allowed


def access_line(now, scheme, peer, allowed, path, probe):
    """One access-log line, exactly the seven fields in order and nothing after ``path``."""
    probe_id = probe if probe is not None and _PROBE_PATTERN.fullmatch(probe) else '-'
    return '%s ts=%s scheme=%s client_cert=%s cn=%s allowed=%s probe=%s path=%s' % (
        ACCESS_MARKER, now.strftime('%Y-%m-%dT%H:%M:%SZ'), scheme,
        'yes' if peer is not None and peer.has_cert else 'no',
        peer.cn if peer is not None and peer.cn else '-', allowed, probe_id, quote(path, safe='/')[:256])


class NodeTls(object):
    """The node listener's request filter: allowlist, 400/403 answers and the access-log line.

    Every route is protected: an unlisted caller gets 403 on all of them while the allowlist is enforced. The only
    exception is ``public_endpoints``, an explicit list of Flask endpoint names (none today). A request with no
    endpoint (an unknown path, Socket.IO) is never public."""

    def __init__(self, stage, allowlist, access_log_path, public_endpoints=()):
        self.stage = stage
        self.allowlist = allowlist
        self.access_log_path = access_log_path
        self.public_endpoints = frozenset(public_endpoints)
        self._log_lock = threading.Lock()
        self.log_error = None  # set by the caller: called with a message when the access log cannot be written

    def inspect(self, environ, endpoint, path, probe, now=None):
        """Judge one request. Returns None to serve it, or (status, message) to refuse it. Writes the access line
        first, so a refused request is logged too."""
        peer = environ.get('tls.peer')
        ids = self.allowlist.ids() if self.allowlist is not None else None
        status, allowed = decide(peer, self.stage.client_auth, self.stage.enforce,
                                 endpoint is None or endpoint not in self.public_endpoints, ids)
        if self.access_log_path:
            scheme = peer.scheme if peer is not None else environ.get('wsgi.url_scheme')
            self._write(access_line(now or datetime.now(timezone.utc), scheme if scheme in _SCHEMES else 'http',
                                    peer, allowed, path, probe))
        if status == 400:
            return 400, 'A client certificate is required'
        if status == 403:
            return 403, 'Access forbidden'
        return None

    def _write(self, line):
        try:
            with self._log_lock, open(self.access_log_path, 'a', encoding='utf-8') as handle:
                handle.write(line + '\n')
        except OSError as error:
            if self.log_error:
                self.log_error('Cannot write the access log %s: %s' % (self.access_log_path, error))


def node_tls_from_config(config, environ, public_endpoints=(), warn=lambda message: None):
    """Validate the node's TLS settings and build the filter. Raises TlsConfigError on a setting that would leave the
    listener less protected than configured, and on a node that would serve plain HTTP only (no ``server.tls_cert``,
    whatever the stage variables say). Returns (NodeTls, StageSettings, ListenerPlan, CA bundle path)."""
    server = config['server']
    if not server.get('tls_cert'):
        message = 'A node serves TLS only: "server.tls_cert" and "server.tls_key" are not set, so it would listen in plain HTTP'
        if any(name in environ for name in STAGE_VARIABLES):
            message += ' (the stage variables cannot protect a plain listener)'
        raise TlsConfigError(message)
    stage = read_stage_settings(environ, tls_on=True)
    plan = plan_listeners(server, stage)
    ca_path = server.get('tls_client_ca')
    allowlist_path = server.get('tls_allowlist')
    if stage.client_auth != 'off' and not ca_path:
        raise TlsConfigError('TLS_CLIENT_AUTH is %s but "server.tls_client_ca" is not set' % stage.client_auth)
    if stage.enforce and stage.client_auth == 'off':
        raise TlsConfigError('TLS_ALLOWLIST_ENFORCE is true but TLS_CLIENT_AUTH is off: nobody could be identified')
    if stage.enforce and not allowlist_path:
        raise TlsConfigError('TLS_ALLOWLIST_ENFORCE is true but "server.tls_allowlist" is not set')
    if not server.get('tls_access_log'):
        warn('"server.tls_access_log" is not set: no access line is written and readiness cannot be built')
    if stage.legacy_http_written and stage.legacy_http and plan.plain_port is None:
        warn('TLS_LEGACY_HTTP_ENABLED is true but "server.tls_port" is not set: no plain listener is started')
    allowlist = Allowlist(allowlist_path) if allowlist_path else None
    node_tls = NodeTls(stage, allowlist, server.get('tls_access_log'), public_endpoints)
    return node_tls, stage, plan, ca_path


SOCKET_IO_PATH = '/socket.io'


class SocketIoGate(object):
    """WSGI middleware that holds Engine.IO and Socket.IO requests to the same identity check as every other route.

    Flask-SocketIO answers ``/socket.io/`` requests in a middleware that sits outside Flask, so Flask's
    ``before_request`` filter never sees them. Install this around ``app.wsgi_app`` AFTER ``SocketIO(app)`` has
    installed its own middleware, so it runs first. A refused request never reaches Engine.IO: no session is opened.
    Other paths pass through untouched (Flask's filter judges and logs them). The WSGI environment is passed on
    as it came: a WebSocket upgrade needs the server's own keys in that very dictionary."""

    def __init__(self, wsgi_app, node_tls, path=SOCKET_IO_PATH):
        self.wsgi_app = wsgi_app
        self.node_tls = node_tls
        self.path = path.rstrip('/')

    def _is_socket_io(self, path):
        return path == self.path or path.startswith(self.path + '/')

    def __call__(self, environ, start_response):
        path = environ.get('PATH_INFO', '')
        if not self._is_socket_io(path):
            return self.wsgi_app(environ, start_response)
        verdict = self.node_tls.inspect(environ, None, path, environ.get('HTTP_' + PROBE_HEADER.upper().replace('-', '_')))
        if verdict is None:
            return self.wsgi_app(environ, start_response)
        status, message = verdict
        body = json.dumps({'error': message}).encode('utf-8')
        start_response('%d %s' % (status, 'BAD REQUEST' if status == 400 else 'FORBIDDEN'),
                       [('Content-Type', 'application/json'), ('Content-Length', str(len(body)))])
        return [body]


# ---------------------------------------------------------------------------------------------------------------
# Consumer: the monitor's calls to nodes


class NodeClient(object):
    """How the monitor calls its nodes. Configuration (``node_client`` in the config file):

    * ``scheme``: ``https``, which is also what a missing setting means. Plain HTTP is not an option: ``http`` here,
      or as ``api_scheme`` on a host, is refused at start-up. A host may name ``api_scheme: https`` explicitly.
    * ``tls_ca``: the CA bundle that signs the nodes' server certificates; every call verifies against it.
    * ``tls_cert``, ``tls_key``: the monitor's client certificate (leaf, then intermediates) and its key.

    Without these files the monitor refuses to start; it never falls back to plain HTTP.
    """

    def __init__(self, scheme, ca, cert, key):
        self.scheme, self.ca, self.cert, self.key = scheme, ca, cert, key

    @classmethod
    def from_config(cls, config):
        settings = config.get('node_client') or {}
        scheme = settings.get('scheme', 'https')
        client = cls(scheme, settings.get('tls_ca'), settings.get('tls_cert'), settings.get('tls_key'))
        schemes = {scheme}
        for group in config.get('monitor', {}).get('host_groups', []):
            for host in group.get('hosts', []):
                schemes.add(host.get('api_scheme') or scheme)
        for item in schemes:
            if item != 'https':
                raise TlsConfigError('The node scheme must be https, not %r: plain HTTP to a node is closed' % (item,))
        for label, value in (('tls_ca', client.ca), ('tls_cert', client.cert), ('tls_key', client.key)):
            if not value:
                raise TlsConfigError('Calls to nodes use https but "node_client.%s" is not set' % label)
            if not os.path.isfile(value):
                raise TlsConfigError('"node_client.%s" does not name a file' % label)
        return client

    def request_for(self, host, address, port, path, encrypted):
        """(url, keyword arguments for ``requests``) for one call. An https call carries the CA bundle as a path
        (never a boolean: an environment variable cannot swap it) and the client certificate on every call. No call
        follows a redirect."""
        scheme = host.get('api_scheme') or self.scheme
        if scheme != 'https':
            raise TlsConfigError('The node scheme must be https, not %r: plain HTTP to a node is closed' % (scheme,))
        url = '%s://%s:%d%s' % (scheme, address, port, path)
        if encrypted:
            url += '?encrypted=1'
        return url, {'allow_redirects': False, 'verify': self.ca, 'cert': (self.cert, self.key)}
