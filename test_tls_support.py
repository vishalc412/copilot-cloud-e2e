"""Tests of the mutual-TLS logic in tls_support.py and of how app.py wires it (standard library only).

No certificate or key is made here: a verified peer certificate is a dictionary as ``ssl.getpeercert()`` returns it,
and a connection is a small fake. What these tests cannot show (a real handshake, a real refusal of a certificate
from another CA or for another name, the Flask and Werkzeug or eventlet hooks) is covered by the probes of
tls-migration/ on the developer machine.
"""
import ast
import os
import re
import ssl
import tempfile
import unittest
from urllib.parse import urlparse
from datetime import datetime, timezone
from types import SimpleNamespace

import tls_support
from tls_support import PeerIdentity

HERE = os.path.dirname(os.path.abspath(__file__))
ENDPOINTS = ('get_static_info', 'get_status', 'get_full_status', 'self_update')
LINE = re.compile(r'^tls-migration access ts=\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ scheme=(http|https) client_cert=(yes|no) '
                  r'cn=[A-Za-z0-9_.-]+ allowed=(yes|no|n/a) probe=([A-Za-z0-9]{1,8}|-) path=\S+$')
NOW = datetime(2026, 12, 1, 10, 30, 0, tzinfo=timezone.utc)


def certificate(*common_names, organisation='test'):
    subject = [(('organizationName', organisation),)]
    subject += [(('commonName', name),) for name in common_names]
    return {'subject': tuple(subject)}


class Connection(object):
    def __init__(self, result=None, error=None):
        self._result, self._error = result, error

    def getpeercert(self):
        if self._error:
            raise self._error
        return self._result


class AllowlistFile(object):
    def __init__(self, test, text):
        self.directory = tempfile.TemporaryDirectory()
        test.addCleanup(self.directory.cleanup)
        self.path = os.path.join(self.directory.name, 'allowed-consumers.yaml')
        self.write(text)

    def write(self, text):
        with open(self.path, 'w', encoding='utf-8') as handle:
            handle.write(text)
        stat = os.stat(self.path)  # a file system with coarse time stamps must still show the change
        os.utime(self.path, ns=(stat.st_atime_ns, stat.st_mtime_ns + 5_000_000_000 * (getattr(self, '_n', 0) + 1)))
        self._n = getattr(self, '_n', 0) + 1


LISTED = 'producer: node\nconsumers:\n  - id: monitor\n    owner: repository owner (@someone)\n    cadence: quarterly\n'


class CommonNameTest(unittest.TestCase):
    def test_single_cn(self):
        self.assertEqual('monitor', tls_support.common_name(certificate('monitor')))

    def test_no_cn_several_cns_or_odd_characters_have_no_usable_cn(self):
        self.assertIsNone(tls_support.common_name({'subject': ()}))
        self.assertIsNone(tls_support.common_name(certificate('evil', 'monitor')))
        self.assertIsNone(tls_support.common_name(certificate('monitor x')))
        self.assertIsNone(tls_support.common_name(certificate('monitor\nallowed=yes')))
        self.assertIsNone(tls_support.common_name(certificate('a' * 65)))


class PeerIdentityTest(unittest.TestCase):
    def test_plain_socket_is_http(self):
        self.assertEqual(PeerIdentity('http', False, None), tls_support.peer_identity(object()))

    def test_tls_without_a_certificate(self):
        self.assertEqual(PeerIdentity('https', False, None), tls_support.peer_identity(Connection({})))

    def test_tls_with_a_verified_certificate(self):
        self.assertEqual(PeerIdentity('https', True, 'monitor'),
                         tls_support.peer_identity(Connection(certificate('monitor'))))

    def test_an_unreadable_certificate_is_unknown_not_absent(self):
        self.assertEqual(PeerIdentity('https', None, None), tls_support.peer_identity(Connection(error=ValueError())))


class AllowlistTest(unittest.TestCase):
    def test_reads_the_ids(self):
        listed = AllowlistFile(self, LISTED + '  - id: "billing"  # quoted\n  - id: \'ops\'\n')
        self.assertEqual({'monitor', 'billing', 'ops'}, set(tls_support.Allowlist(listed.path).ids()))

    def test_a_missing_file_allows_nobody(self):
        self.assertEqual(frozenset(), tls_support.Allowlist('/nonexistent/allowed-consumers.yaml').ids())

    def test_an_unreadable_file_allows_nobody(self):
        with tempfile.TemporaryDirectory() as directory:
            self.assertEqual(frozenset(), tls_support.Allowlist(directory).ids())  # a folder cannot be read as a file

    def test_a_removed_line_cuts_the_consumer_off_without_a_restart(self):
        listed = AllowlistFile(self, LISTED + '  - id: billing\n')
        allowlist = tls_support.Allowlist(listed.path)
        self.assertEqual({'monitor', 'billing'}, set(allowlist.ids()))
        listed.write('consumers:\n  - id: billing\n')
        self.assertEqual({'billing'}, set(allowlist.ids()))

    def test_a_deleted_file_cuts_everybody_off(self):
        listed = AllowlistFile(self, LISTED)
        allowlist = tls_support.Allowlist(listed.path)
        self.assertEqual({'monitor'}, set(allowlist.ids()))
        os.remove(listed.path)
        self.assertEqual(frozenset(), allowlist.ids())

    def test_the_planned_allowlist_of_this_run_lists_the_monitor(self):
        path = os.path.join(HERE, 'tls-migration', 'allowed-consumers.yaml')
        self.assertEqual({'monitor'}, set(tls_support.Allowlist(path).ids()))


class DecideTest(unittest.TestCase):
    monitor = PeerIdentity('https', True, 'monitor')
    stranger = PeerIdentity('https', True, 'stranger')
    ids = frozenset(['monitor'])

    def test_a_listed_consumer_is_served_when_enforcing(self):
        self.assertEqual((None, 'yes'), tls_support.decide(self.monitor, 'want', True, True, self.ids))

    def test_an_unlisted_cn_gets_403_when_enforcing(self):
        self.assertEqual((403, 'no'), tls_support.decide(self.stranger, 'want', True, True, self.ids))

    def test_log_only_serves_an_unlisted_cn_and_says_no(self):
        self.assertEqual((None, 'no'), tls_support.decide(self.stranger, 'want', False, True, self.ids))

    def test_a_route_the_monitor_does_not_call_is_not_enforced(self):
        self.assertEqual((None, 'no'), tls_support.decide(self.stranger, 'want', True, False, self.ids))

    def test_an_empty_allowlist_allows_nobody(self):
        self.assertEqual((403, 'no'), tls_support.decide(self.monitor, 'need', True, True, frozenset()))

    def test_a_certificate_with_no_usable_cn_is_refused(self):
        self.assertEqual((403, 'no'), tls_support.decide(PeerIdentity('https', True, None), 'want', True, True, self.ids))

    def test_plain_http_is_not_judged(self):
        self.assertEqual((None, 'n/a'), tls_support.decide(PeerIdentity('http', False, None), 'want', True, True, self.ids))

    def test_tls_without_a_certificate_is_served_while_wanted_and_answers_400_when_needed(self):
        nobody = PeerIdentity('https', False, None)
        self.assertEqual((None, 'n/a'), tls_support.decide(nobody, 'want', False, True, self.ids))
        self.assertEqual((400, 'n/a'), tls_support.decide(nobody, 'need', True, True, self.ids))

    def test_enforcing_refuses_tls_without_a_certificate_on_a_protected_route(self):
        # Security review, 1 Dec 2026: with client certificates only wanted (stages 3-5) and the allowlist enforced,
        # a caller sending no certificate must not reach a protected route (fail closed).
        nobody = PeerIdentity('https', False, None)
        self.assertEqual((403, 'n/a'), tls_support.decide(nobody, 'want', True, True, self.ids))
        self.assertEqual((None, 'n/a'), tls_support.decide(nobody, 'want', True, False, self.ids))

    def test_enforcing_fails_closed_when_the_caller_cannot_be_identified(self):
        self.assertEqual((403, 'n/a'), tls_support.decide(None, 'want', True, True, self.ids))
        self.assertEqual((403, 'n/a'), tls_support.decide(PeerIdentity('https', None, None), 'want', True, True, self.ids))
        self.assertEqual((403, 'n/a'), tls_support.decide(self.monitor, 'want', True, True, None))
        self.assertEqual((None, 'n/a'), tls_support.decide(None, 'want', False, True, self.ids))


class AccessLineTest(unittest.TestCase):
    def test_exact_fields_in_order(self):
        line = tls_support.access_line(NOW, 'https', PeerIdentity('https', True, 'monitor'), 'yes', '/api/status', None)
        self.assertEqual('tls-migration access ts=2026-12-01T10:30:00Z scheme=https client_cert=yes cn=monitor '
                         'allowed=yes probe=- path=/api/status', line)
        self.assertRegex(line, LINE)

    def test_no_certificate_and_plain_http(self):
        line = tls_support.access_line(NOW, 'http', PeerIdentity('http', False, None), 'n/a', '/api/info', None)
        self.assertEqual('tls-migration access ts=2026-12-01T10:30:00Z scheme=http client_cert=no cn=- allowed=n/a '
                         'probe=- path=/api/info', line)

    def test_the_probe_id_is_kept_only_when_well_formed(self):
        peer = PeerIdentity('https', True, 'monitor')
        self.assertIn(' probe=Ab12cd34 ', tls_support.access_line(NOW, 'https', peer, 'yes', '/', 'Ab12cd34'))
        for bad in ('', 'toolongprobe', 'a b', 'x;y', 'a\nb'):
            self.assertIn(' probe=- ', tls_support.access_line(NOW, 'https', peer, 'yes', '/', bad))

    def test_the_path_cannot_add_fields_or_lines(self):
        peer = PeerIdentity('https', True, 'monitor')
        line = tls_support.access_line(NOW, 'https', peer, 'yes', '/a b\nc=d', None)
        self.assertNotIn('\n', line)
        self.assertEqual(1, line.count(' path='))
        self.assertTrue(line.endswith('path=/a%20b%0Ac%3Dd'))


class NodeTlsTest(unittest.TestCase):
    def build(self, enforce, client_auth='want', ids_text=LISTED, with_log=True):
        self.listed = AllowlistFile(self, ids_text)
        self.log = os.path.join(self.listed.directory.name, 'access.log')
        stage = tls_support.StageSettings(client_auth, True, enforce, True)
        return tls_support.NodeTls(stage, tls_support.Allowlist(self.listed.path), self.log if with_log else None,
                                   ENDPOINTS)

    def environ(self, peer):
        return {'tls.peer': peer, 'wsgi.url_scheme': peer.scheme if peer else 'http'}

    def lines(self):
        with open(self.log, encoding='utf-8') as handle:
            return handle.read().splitlines()

    def test_listed_consumer_served_unlisted_refused_and_both_logged(self):
        node = self.build(enforce=True)
        self.assertIsNone(node.inspect(self.environ(PeerIdentity('https', True, 'monitor')), 'get_status',
                                       '/api/status', None, NOW))
        self.assertEqual((403, 'Access forbidden'), node.inspect(self.environ(PeerIdentity('https', True, 'stranger')),
                                                                 'get_status', '/api/status', None, NOW))
        written = self.lines()
        self.assertEqual(2, len(written))
        self.assertIn('cn=monitor allowed=yes', written[0])
        self.assertIn('cn=stranger allowed=no', written[1])
        for line in written:
            self.assertRegex(line, LINE)

    def test_log_only_mode_serves_everyone(self):
        node = self.build(enforce=False)
        self.assertIsNone(node.inspect(self.environ(PeerIdentity('https', True, 'stranger')), 'get_status',
                                       '/api/status', None, NOW))
        self.assertIn('allowed=no', self.lines()[0])

    def test_a_removed_line_takes_effect_on_the_next_request(self):
        node = self.build(enforce=True)
        peer = self.environ(PeerIdentity('https', True, 'monitor'))
        self.assertIsNone(node.inspect(peer, 'self_update', '/api/self_update', None, NOW))
        self.listed.write('consumers: []\n')
        self.assertEqual(403, node.inspect(peer, 'self_update', '/api/self_update', None, NOW)[0])

    def test_a_missing_allowlist_file_allows_nobody(self):
        node = self.build(enforce=True)
        os.remove(self.listed.path)
        self.assertEqual(403, node.inspect(self.environ(PeerIdentity('https', True, 'monitor')), 'get_status',
                                           '/api/status', None, NOW)[0])

    def test_a_required_certificate_that_is_missing_answers_400(self):
        node = self.build(enforce=True, client_auth='need')
        self.assertEqual(400, node.inspect(self.environ(PeerIdentity('https', False, None)), 'get_status',
                                           '/api/status', None, NOW)[0])

    def test_legacy_plain_http_still_answers_and_is_logged_as_http(self):
        node = self.build(enforce=True)
        self.assertIsNone(node.inspect(self.environ(PeerIdentity('http', False, None)), 'get_status', '/api/status',
                                       None, NOW))
        self.assertIn('scheme=http client_cert=no cn=- allowed=n/a', self.lines()[0])

    def test_a_server_that_reports_no_peer_is_logged_by_its_url_scheme_and_refused_when_enforcing(self):
        node = self.build(enforce=True)
        self.assertEqual(403, node.inspect({'wsgi.url_scheme': 'https'}, 'get_status', '/api/status', None, NOW)[0])
        self.assertIn('scheme=https client_cert=no', self.lines()[0])

    def test_without_an_access_log_path_nothing_is_written(self):
        node = self.build(enforce=False, with_log=False)
        node.inspect(self.environ(PeerIdentity('https', True, 'monitor')), 'get_status', '/api/status', None, NOW)
        self.assertFalse(os.path.exists(self.log))

    def test_an_unwritable_access_log_is_reported_and_does_not_stop_the_request(self):
        node = self.build(enforce=False)
        node.access_log_path = os.path.join(self.listed.directory.name, 'no-such-folder', 'access.log')
        problems = []
        node.log_error = problems.append
        self.assertIsNone(node.inspect(self.environ(PeerIdentity('https', True, 'monitor')), 'get_status',
                                       '/api/status', None, NOW))
        self.assertEqual(1, len(problems))


class StageSettingsTest(unittest.TestCase):
    def test_unset_means_the_behaviour_before_the_migration(self):
        stage = tls_support.read_stage_settings({})
        self.assertEqual(('off', True, False), (stage.client_auth, stage.legacy_http, stage.enforce))

    def test_the_words_of_the_gate_and_their_aliases(self):
        for word, mode in (('off', 'off'), ('want', 'want'), ('optional', 'want'), ('need', 'need'), ('required', 'need')):
            self.assertEqual(mode, tls_support.read_stage_settings({'TLS_CLIENT_AUTH': word}).client_auth)

    def test_stage_files_of_this_run(self):
        stage = tls_support.read_stage_settings(read_env_file(os.path.join(HERE, 'tls-migration', 'env', 'node.env')))
        self.assertEqual(('need', False, True), (stage.client_auth, stage.legacy_http, stage.enforce))  # stage 6 reached

    def test_a_word_that_is_not_documented_is_refused(self):
        for environ in ({'TLS_CLIENT_AUTH': 'maybe'}, {'TLS_CLIENT_AUTH': ''}, {'TLS_LEGACY_HTTP_ENABLED': 'yes'},
                        {'TLS_ALLOWLIST_ENFORCE': '1'}):
            with self.assertRaises(tls_support.TlsConfigError):
                tls_support.read_stage_settings(environ)


def read_env_file(path):
    values = {}
    with open(path, encoding='utf-8') as handle:
        for line in handle:
            line = line.strip()
            if line and not line.startswith('#') and '=' in line:
                name, _, value = line.partition('=')
                values[name.strip()] = value.strip()
    return values


class ListenerPlanTest(unittest.TestCase):
    def plan(self, server, **environ):
        return tls_support.plan_listeners(dict(server, port=8999), tls_support.read_stage_settings(environ))

    def test_no_certificate_means_one_plain_listener_as_before(self):
        self.assertEqual((None, 8999), tuple(self.plan({})))

    def test_a_certificate_without_a_tls_port_means_one_tls_listener_on_the_port(self):
        self.assertEqual((8999, None), tuple(self.plan({'tls_cert': 'c'})))

    def test_tls_beside_the_old_plain_port_until_stage_6(self):
        server = {'tls_cert': 'c', 'tls_port': 8443}
        self.assertEqual((8443, 8999), tuple(self.plan(server)))
        self.assertEqual((8443, 8999), tuple(self.plan(server, TLS_LEGACY_HTTP_ENABLED='true')))
        self.assertEqual((8443, None), tuple(self.plan(server, TLS_LEGACY_HTTP_ENABLED='false')))

    def test_the_two_ports_must_differ_and_be_ports(self):
        for port in (8999, 'x', 0, 70000, True):
            with self.assertRaises(tls_support.TlsConfigError):
                self.plan({'tls_cert': 'c', 'tls_port': port})


class NodeConfigTest(unittest.TestCase):
    def build(self, server, **environ):
        base = {'host': '0.0.0.0', 'port': 8999, 'tls_cert': 'node.crt', 'tls_key': 'node.key'}
        base.update(server)
        return tls_support.node_tls_from_config({'server': base}, environ, ENDPOINTS)

    def test_client_certificates_need_a_ca_bundle(self):
        with self.assertRaises(tls_support.TlsConfigError):
            self.build({}, TLS_CLIENT_AUTH='want')
        node, stage, plan, ca = self.build({'tls_client_ca': 'consumers-ca.crt'}, TLS_CLIENT_AUTH='need')
        self.assertEqual(('need', 'consumers-ca.crt'), (stage.client_auth, ca))

    def test_enforcing_needs_client_certificates_and_an_allowlist(self):
        with self.assertRaises(tls_support.TlsConfigError):
            self.build({'tls_client_ca': 'ca', 'tls_allowlist': 'a'}, TLS_ALLOWLIST_ENFORCE='true')  # client auth off
        with self.assertRaises(tls_support.TlsConfigError):
            self.build({'tls_client_ca': 'ca'}, TLS_CLIENT_AUTH='want', TLS_ALLOWLIST_ENFORCE='true')  # no allowlist
        node, stage, plan, ca = self.build({'tls_client_ca': 'ca', 'tls_allowlist': 'a'}, TLS_CLIENT_AUTH='want',
                                           TLS_ALLOWLIST_ENFORCE='true')
        self.assertTrue(node.stage.enforce)

    def test_without_a_certificate_the_stage_variables_do_nothing_and_say_so(self):
        warnings = []
        node, stage, plan, ca = tls_support.node_tls_from_config(
            {'server': {'host': 'h', 'port': 8999}}, {'TLS_CLIENT_AUTH': 'want'}, ENDPOINTS, warnings.append)
        self.assertEqual((None, 8999), tuple(plan))
        self.assertIsNone(ca)
        self.assertEqual(1, len(warnings))

    def test_a_missing_access_log_path_is_warned_about(self):
        warnings = []
        tls_support.node_tls_from_config({'server': {'host': 'h', 'port': 8999, 'tls_cert': 'c', 'tls_key': 'k'}}, {},
                                         ENDPOINTS, warnings.append)
        self.assertTrue(any('tls_access_log' in warning for warning in warnings))


class ClientAuthContextTest(unittest.TestCase):
    def fake(self):
        self.loaded = []
        return SimpleNamespace(verify_mode=None, load_verify_locations=lambda **kwargs: self.loaded.append(kwargs))

    def test_want_verifies_a_certificate_when_one_is_sent(self):
        context = self.fake()
        tls_support.apply_client_auth(context, 'want', 'consumers-ca.crt')
        self.assertEqual(ssl.CERT_OPTIONAL, context.verify_mode)
        self.assertEqual([{'cafile': 'consumers-ca.crt'}], self.loaded)

    def test_need_requires_a_certificate(self):
        context = self.fake()
        tls_support.apply_client_auth(context, 'need', 'consumers-ca.crt')
        self.assertEqual(ssl.CERT_REQUIRED, context.verify_mode)

    def test_off_asks_for_nothing(self):
        context = self.fake()
        tls_support.apply_client_auth(context, 'off', 'consumers-ca.crt')
        self.assertIsNone(context.verify_mode)
        self.assertEqual([], self.loaded)


class FakeSession(object):
    def __init__(self):
        self.calls = []

    def get(self, url, **kwargs):
        self.calls.append((url, kwargs))
        return SimpleNamespace(status_code=302)


class NodeClientTest(unittest.TestCase):
    def files(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        paths = []
        for name in ('ca.pem', 'client.crt', 'client.key'):  # empty stand-ins: only their existence is checked
            path = os.path.join(directory.name, name)
            open(path, 'w').close()
            paths.append(path)
        return paths

    def config(self, scheme=None, hosts=(), with_files=True, **extra):
        node_client = {}
        if scheme:
            node_client['scheme'] = scheme
        if with_files:
            node_client.update(zip(('tls_ca', 'tls_cert', 'tls_key'), self.files()))
        node_client.update(extra)
        return {'node_client': node_client, 'monitor': {'host_groups': [{'hosts': list(hosts)}]}}

    def test_the_default_is_the_old_behaviour_and_asks_nothing_of_the_client(self):
        client = tls_support.NodeClient.from_config({'monitor': {'host_groups': []}})
        url, options = client.request_for({}, 'node1', 8999, '/api/status', True)
        parts = urlparse(url)
        self.assertEqual(('http', 'node1:8999', '/api/status', 'encrypted=1'),
                         (parts.scheme, parts.netloc, parts.path, parts.query))
        self.assertEqual({'allow_redirects': False}, options)

    def test_https_sends_the_client_certificate_and_verifies_against_the_configured_ca_on_every_call(self):
        config = self.config('https')
        client = tls_support.NodeClient.from_config(config)
        for path, encrypted in (('/api/status', True), ('/api/self_update', False)):
            url, options = client.request_for({}, '127.0.0.1', 8443, path, encrypted)
            self.assertTrue(url.startswith('https://127.0.0.1:8443' + path))
            self.assertEqual(config['node_client']['tls_ca'], options['verify'])
            self.assertIsInstance(options['verify'], str)  # a path, never a boolean an environment variable can replace
            self.assertEqual((config['node_client']['tls_cert'], config['node_client']['tls_key']), options['cert'])
            self.assertIs(False, options['allow_redirects'])

    def test_verification_is_never_switched_off(self):
        client = tls_support.NodeClient.from_config(self.config('https'))
        _, options = client.request_for({}, 'node1', 8443, '/api/info', True)
        self.assertNotEqual(False, options['verify'])
        self.assertNotIn(options['verify'], (None, True, ''))

    def test_a_host_can_move_to_https_while_the_others_stay_on_http(self):
        config = self.config(None, hosts=[{'name': 'a', 'api_scheme': 'https'}, {'name': 'b'}])
        client = tls_support.NodeClient.from_config(config)
        hosts = config['monitor']['host_groups'][0]['hosts']
        self.assertEqual('https', urlparse(client.request_for(hosts[0], 'a', 1, '/p', False)[0]).scheme)
        self.assertEqual('http', urlparse(client.request_for(hosts[1], 'b', 1, '/p', False)[0]).scheme)

    def test_https_without_ca_certificate_or_key_is_refused_at_start_up(self):
        with self.assertRaises(tls_support.TlsConfigError):
            tls_support.NodeClient.from_config(self.config('https', with_files=False))
        with self.assertRaises(tls_support.TlsConfigError):
            tls_support.NodeClient.from_config(self.config('https', tls_key=None))
        with self.assertRaises(tls_support.TlsConfigError):  # a host that moves to https needs them too
            tls_support.NodeClient.from_config(self.config(None, hosts=[{'api_scheme': 'https'}], with_files=False))

    def test_a_blank_or_other_scheme_is_refused(self):
        for scheme in ('', 'ftp', 'HTTPS ', 'http://'):
            config = self.config(scheme or None)
            if not scheme:
                config['node_client']['scheme'] = scheme
            with self.assertRaises(tls_support.TlsConfigError):
                tls_support.NodeClient.from_config(config)
        client = tls_support.NodeClient.from_config(self.config('https'))
        with self.assertRaises(tls_support.TlsConfigError):
            client.request_for({'api_scheme': 'gopher'}, 'n', 1, '/p', False)

    def test_a_redirect_is_not_followed(self):
        client = tls_support.NodeClient.from_config(self.config('https'))
        session = FakeSession()
        url, options = client.request_for({}, 'node1', 8443, '/api/status', True)
        response = session.get(url, timeout=(0.2, 3), **options)
        self.assertEqual(302, response.status_code)  # the caller then reports an error response, as for any non-200
        self.assertIs(False, session.calls[0][1]['allow_redirects'])
        self.assertEqual((0.2, 3), session.calls[0][1]['timeout'])  # the call keeps its timeouts


class AppWiringTest(unittest.TestCase):
    """app.py needs Flask to import, so these tests read its source."""

    @classmethod
    def setUpClass(cls):
        with open(os.path.join(HERE, 'app.py'), encoding='utf-8') as handle:
            cls.source = handle.read()
        cls.tree = ast.parse(cls.source)

    def test_the_enforced_endpoints_are_the_routes_the_monitor_calls(self):
        called = set()
        for node in ast.walk(self.tree):
            if isinstance(node, ast.FunctionDef):
                for decorator in node.decorator_list:
                    if isinstance(decorator, ast.Call) and getattr(decorator.func, 'attr', '') == 'route' \
                            and decorator.args and isinstance(decorator.args[0], ast.Constant) \
                            and decorator.args[0].value in ('/api/info', '/api/status', '/api/full_status',
                                                            '/api/self_update'):
                        called.add(node.name)
        self.assertEqual(set(ENDPOINTS), called)
        constant = [n for n in ast.walk(self.tree) if isinstance(n, ast.Assign)
                    and any(getattr(t, 'id', '') == '_NODE_ENFORCED_ENDPOINTS' for t in n.targets)]
        self.assertEqual(set(ENDPOINTS), set(ast.literal_eval(constant[0].value)))

    def test_the_node_polling_call_has_no_hard_coded_scheme_and_goes_through_the_client(self):
        for node in ast.walk(self.tree):
            if isinstance(node, ast.FunctionDef) and node.name == '_get_remote_data':
                body = ast.get_source_segment(self.source, node)
                self.assertNotIn('http://', body)
                self.assertIn('node_client.request_for', body)
                self.assertIn('**options', body)
                return
        self.fail('_get_remote_data not found')

    def test_verification_is_not_switched_off_anywhere(self):
        with open(os.path.join(HERE, 'tls_support.py'), encoding='utf-8') as handle:
            support = handle.read()
        for text in (self.source, support):
            self.assertNotRegex(text, r'verify\s*=\s*' + 'Fal' + 'se')
            self.assertNotIn('check_hostname = ' + 'Fal' + 'se', text)
            self.assertNotIn('CERT_' + 'NONE', text)


if __name__ == '__main__':
    unittest.main()
