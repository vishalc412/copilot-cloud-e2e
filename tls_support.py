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
are accepted as the same two modes. Paths come from ``config.json``. Private keys are never read here.
"""
import os
import re
import ssl
import threading
from collections import namedtuple
from datetime import datetime, timezone
from urllib.parse import quote

ACCESS_MARKER = 'tls-migration access'
PROBE_HEADER = 'X-TLS-Migration-Probe'
_SCHEMES = ('http', 'https')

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


def read_stage_settings(environ):
    """The three stage variables. Unset means the behaviour before the migration: no client certificate asked,
    plain HTTP kept, allowlist log-only. A value that is not one of the documented words is an error, never a guess."""
    raw_auth = environ.get('TLS_CLIENT_AUTH')
    if raw_auth is None:
        client_auth = 'off'
    else:
        client_auth = _CLIENT_AUTH_MODES.get(raw_auth.strip().lower())
        if client_auth is None:
            raise TlsConfigError('TLS_CLIENT_AUTH must be off, want or need (optional and required are accepted too)')
    flags = {}
    for name, default in (('TLS_LEGACY_HTTP_ENABLED', True), ('TLS_ALLOWLIST_ENFORCE', False)):
        raw = environ.get(name)
        if raw is None:
            flags[name] = default
        elif raw.strip().lower() in _BOOLEANS:
            flags[name] = _BOOLEANS[raw.strip().lower()]
        else:
            raise TlsConfigError('%s must be true or false' % name)
    return StageSettings(client_auth, flags['TLS_LEGACY_HTTP_ENABLED'], flags['TLS_ALLOWLIST_ENFORCE'],
                         'TLS_LEGACY_HTTP_ENABLED' in environ)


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
    """The node listener's request filter: allowlist, 400/403 answers and the access-log line."""

    def __init__(self, stage, allowlist, access_log_path, protected_endpoints):
        self.stage = stage
        self.allowlist = allowlist
        self.access_log_path = access_log_path
        self.protected_endpoints = frozenset(protected_endpoints)
        self._log_lock = threading.Lock()
        self.log_error = None  # set by the caller: called with a message when the access log cannot be written

    def inspect(self, environ, endpoint, path, probe, now=None):
        """Judge one request. Returns None to serve it, or (status, message) to refuse it. Writes the access line
        first, so a refused request is logged too."""
        peer = environ.get('tls.peer')
        ids = self.allowlist.ids() if self.allowlist is not None else None
        status, allowed = decide(peer, self.stage.client_auth, self.stage.enforce,
                                 endpoint in self.protected_endpoints, ids)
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


def node_tls_from_config(config, environ, protected_endpoints, warn=lambda message: None):
    """Validate the node's TLS settings and build the filter. Raises TlsConfigError on a setting that would leave the
    listener less protected than configured. Returns (NodeTls, StageSettings, ListenerPlan, CA bundle path or None)."""
    server = config['server']
    stage = read_stage_settings(environ)
    plan = plan_listeners(server, stage)
    tls_on = bool(server.get('tls_cert'))
    ca_path = server.get('tls_client_ca')
    allowlist_path = server.get('tls_allowlist')
    if tls_on:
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
    else:
        if stage.client_auth != 'off' or stage.enforce:
            warn('TLS_CLIENT_AUTH and TLS_ALLOWLIST_ENFORCE have no effect while "server.tls_cert" is not set')
        ca_path = None
    allowlist = Allowlist(allowlist_path) if allowlist_path and tls_on else None
    node_tls = NodeTls(stage, allowlist, server.get('tls_access_log'), protected_endpoints)
    return node_tls, stage, plan, ca_path


# ---------------------------------------------------------------------------------------------------------------
# Consumer: the monitor's calls to nodes


class NodeClient(object):
    """How the monitor calls its nodes. Configuration (``node_client`` in config.json):

    * ``scheme``: ``http`` (the default, nothing changes) or ``https``; a host may override it with ``api_scheme``,
      so nodes can move one at a time while the others still answer plain HTTP.
    * ``tls_ca``: the CA bundle that signs the nodes' server certificates; every https call verifies against it.
    * ``tls_cert``, ``tls_key``: the monitor's client certificate (leaf, then intermediates) and its key.
    """

    def __init__(self, scheme, ca, cert, key):
        self.scheme, self.ca, self.cert, self.key = scheme, ca, cert, key

    @classmethod
    def from_config(cls, config):
        settings = config.get('node_client') or {}
        scheme = settings.get('scheme', 'http')
        client = cls(scheme, settings.get('tls_ca'), settings.get('tls_cert'), settings.get('tls_key'))
        schemes = {scheme}
        for group in config.get('monitor', {}).get('host_groups', []):
            for host in group.get('hosts', []):
                schemes.add(host.get('api_scheme') or scheme)
        for item in schemes:
            if item not in _SCHEMES:
                raise TlsConfigError('The node scheme must be http or https, not %r' % (item,))
        if 'https' in schemes:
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
        if scheme not in _SCHEMES:
            raise TlsConfigError('The node scheme must be http or https, not %r' % (scheme,))
        url = '%s://%s:%d%s' % (scheme, address, port, path)
        if encrypted:
            url += '?encrypted=1'
        options = {'allow_redirects': False}
        if scheme == 'https':
            options['verify'] = self.ca
            options['cert'] = (self.cert, self.key)
        return url, options
