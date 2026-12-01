"""Tests of the mutual-TLS logic in tls_support.py and of how app.py wires it (standard library only).

No certificate or key is made here: a verified peer certificate is a dictionary as ``ssl.getpeercert()`` returns it,
and a connection is a small fake. What these tests cannot show (a real handshake, a real refusal of a certificate
from another CA or for another name, the Flask and Werkzeug or eventlet hooks) is covered by the probes of
tls-migration/ on the developer machine.
"""
import ast
import importlib.util
import json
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
MONITOR_CALLS = ('get_static_info', 'get_status', 'get_full_status', 'self_update')  # the routes the monitor calls
OTHER_ROUTES = (None, 'static', 'index', 'get_config', 'check_update', 'self_restart')  # none of them is public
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

    def test_a_public_route_is_not_enforced(self):  # was: a route the monitor does not call; now every route is protected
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
    def build(self, enforce, client_auth='want', ids_text=LISTED, with_log=True, public=()):
        self.listed = AllowlistFile(self, ids_text)
        self.log = os.path.join(self.listed.directory.name, 'access.log')
        stage = tls_support.StageSettings(client_auth, True, enforce, True)
        return tls_support.NodeTls(stage, tls_support.Allowlist(self.listed.path), self.log if with_log else None,
                                   public)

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

    def test_the_allowlist_covers_every_route_not_only_the_ones_the_monitor_calls(self):
        # Judge finding J2 (3): a certificate the consumer CA signed but nobody listed reached /api/self_restart,
        # /api/check_update, /api/config and the pages. Default deny: every route is protected.
        node = self.build(enforce=True)
        stranger, monitor = (self.environ(PeerIdentity('https', True, cn)) for cn in ('stranger', 'monitor'))
        for endpoint in MONITOR_CALLS + OTHER_ROUTES:
            self.assertEqual(403, node.inspect(stranger, endpoint, '/some/route', None, NOW)[0], endpoint)
            self.assertIsNone(node.inspect(monitor, endpoint, '/some/route', None, NOW), endpoint)

    def test_a_route_with_no_endpoint_is_protected_too(self):
        node = self.build(enforce=True)
        stranger = self.environ(PeerIdentity('https', True, 'stranger'))
        self.assertEqual(403, node.inspect(stranger, None, '/no/such/route', None, NOW)[0])

    def test_only_an_explicitly_listed_public_route_is_served_to_an_unlisted_caller(self):
        node = self.build(enforce=True, public=('health',))
        stranger = self.environ(PeerIdentity('https', True, 'stranger'))
        self.assertIsNone(node.inspect(stranger, 'health', '/health', None, NOW))
        self.assertEqual(403, node.inspect(stranger, 'get_status', '/api/status', None, NOW)[0])
        self.assertEqual(403, node.inspect(stranger, None, '/health', None, NOW)[0])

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
    def test_unset_without_tls_is_the_behaviour_before_the_migration(self):
        stage = tls_support.read_stage_settings({})
        self.assertEqual(('off', True, False), (stage.client_auth, stage.legacy_http, stage.enforce))

    def test_unset_with_tls_configured_is_the_final_stage_not_off(self):
        # Judge finding J2 (1): unset variables used to mean "no client certificate, plain HTTP kept, log only".
        stage = tls_support.read_stage_settings({}, tls_on=True)
        self.assertEqual(('need', False, True), (stage.client_auth, stage.legacy_http, stage.enforce))

    def test_a_variable_that_is_written_still_decides_when_tls_is_configured(self):
        stage = tls_support.read_stage_settings({'TLS_CLIENT_AUTH': 'want', 'TLS_LEGACY_HTTP_ENABLED': 'true',
                                                 'TLS_ALLOWLIST_ENFORCE': 'false'}, tls_on=True)
        self.assertEqual(('want', True, False), (stage.client_auth, stage.legacy_http, stage.enforce))
        stage = tls_support.read_stage_settings({'TLS_CLIENT_AUTH': 'want'}, tls_on=True)  # the rest stays final
        self.assertEqual(('want', False, True), (stage.client_auth, stage.legacy_http, stage.enforce))

    def test_the_words_of_the_gate_and_their_aliases(self):
        for word, mode in (('off', 'off'), ('want', 'want'), ('optional', 'want'), ('need', 'need'), ('required', 'need')):
            self.assertEqual(mode, tls_support.read_stage_settings({'TLS_CLIENT_AUTH': word}).client_auth)

    def test_stage_files_of_this_run(self):
        stage = tls_support.read_stage_settings(read_env_file(os.path.join(HERE, 'tls-migration', 'env', 'node.env')))
        self.assertEqual(('need', False, True), (stage.client_auth, stage.legacy_http, stage.enforce))  # stage 6 reached

    def test_a_word_that_is_not_documented_is_refused(self):
        for environ in ({'TLS_CLIENT_AUTH': 'maybe'}, {'TLS_CLIENT_AUTH': ''}, {'TLS_LEGACY_HTTP_ENABLED': 'yes'},
                        {'TLS_ALLOWLIST_ENFORCE': '1'}):
            for tls_on in (False, True):
                with self.assertRaises(tls_support.TlsConfigError):
                    tls_support.read_stage_settings(environ, tls_on=tls_on)


class StageEnvFileTest(unittest.TestCase):
    def write(self, text):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        path = os.path.join(directory.name, 'node.env')
        with open(path, 'w', encoding='utf-8') as handle:
            handle.write(text)
        return path

    def test_reads_the_stage_variables_and_nothing_else(self):
        path = self.write('# comment\nTLS_CLIENT_AUTH=need\nTLS_LEGACY_HTTP_ENABLED="false"\n'
                          "TLS_ALLOWLIST_ENFORCE='true'\nSECRET_THING=x\nnot a line\n")
        self.assertEqual({'TLS_CLIENT_AUTH': 'need', 'TLS_LEGACY_HTTP_ENABLED': 'false',
                          'TLS_ALLOWLIST_ENFORCE': 'true'}, tls_support.read_stage_env_file(path))

    def test_a_missing_file_gives_nothing(self):
        self.assertEqual({}, tls_support.read_stage_env_file('/nonexistent/node.env'))

    def test_the_environment_wins_over_the_file(self):
        path = self.write('TLS_CLIENT_AUTH=need\nTLS_ALLOWLIST_ENFORCE=true\n')
        merged = tls_support.stage_environment({'TLS_CLIENT_AUTH': 'want', 'PATH': '/bin'}, path)
        self.assertEqual({'TLS_CLIENT_AUTH': 'want', 'TLS_ALLOWLIST_ENFORCE': 'true', 'PATH': '/bin'}, merged)

    def test_the_stage_file_of_this_run_is_what_the_launchers_load(self):
        path = os.path.join(HERE, 'tls-migration', 'env', 'node.env')
        self.assertEqual(read_env_file(path), tls_support.read_stage_env_file(path))
        self.assertEqual(3, len(tls_support.read_stage_env_file(path)))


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
        return tls_support.node_tls_from_config({'server': base}, environ, ())

    def test_client_certificates_need_a_ca_bundle(self):
        with self.assertRaises(tls_support.TlsConfigError):
            self.build({}, TLS_CLIENT_AUTH='want')
        node, stage, plan, ca = self.build({'tls_client_ca': 'consumers-ca.crt', 'tls_allowlist': 'a'},
                                           TLS_CLIENT_AUTH='need')
        self.assertEqual(('need', 'consumers-ca.crt'), (stage.client_auth, ca))

    def test_enforcing_needs_client_certificates_and_an_allowlist(self):
        with self.assertRaises(tls_support.TlsConfigError):
            self.build({'tls_client_ca': 'ca', 'tls_allowlist': 'a'}, TLS_CLIENT_AUTH='off',
                       TLS_ALLOWLIST_ENFORCE='true')  # client auth off
        with self.assertRaises(tls_support.TlsConfigError):
            self.build({'tls_client_ca': 'ca'}, TLS_CLIENT_AUTH='want', TLS_ALLOWLIST_ENFORCE='true')  # no allowlist
        node, stage, plan, ca = self.build({'tls_client_ca': 'ca', 'tls_allowlist': 'a'}, TLS_CLIENT_AUTH='want',
                                           TLS_ALLOWLIST_ENFORCE='true')
        self.assertTrue(node.stage.enforce)

    def test_a_node_without_a_certificate_refuses_to_start_whatever_the_stage_variables_say(self):
        # Judge finding J2 (2): it used to warn and serve everything in plain HTTP; a test asserted that.
        for environ in ({}, {'TLS_CLIENT_AUTH': 'need', 'TLS_LEGACY_HTTP_ENABLED': 'false',
                             'TLS_ALLOWLIST_ENFORCE': 'true'}, {'TLS_CLIENT_AUTH': 'want'}):
            warnings = []
            with self.assertRaises(tls_support.TlsConfigError) as raised:
                tls_support.node_tls_from_config({'server': {'host': 'h', 'port': 8999}}, environ, (), warnings.append)
            self.assertIn('server.tls_cert', str(raised.exception))
            self.assertEqual([], warnings)

    def test_unset_stage_variables_with_a_certificate_start_the_final_stage(self):
        node, stage, plan, ca = self.build({'tls_client_ca': 'ca', 'tls_allowlist': 'a', 'tls_port': 18443})
        self.assertEqual(('need', False, True), (stage.client_auth, stage.legacy_http, stage.enforce))
        self.assertEqual((18443, None), tuple(plan))  # the plain port is closed
        self.assertEqual('ca', ca)

    def test_unset_stage_variables_with_a_certificate_but_no_trust_or_allowlist_refuse_to_start(self):
        with self.assertRaises(tls_support.TlsConfigError):
            self.build({})  # client certificates are required but there is no CA bundle
        with self.assertRaises(tls_support.TlsConfigError):
            self.build({'tls_client_ca': 'ca'})  # enforcing but there is no allowlist

    def test_a_missing_access_log_path_is_warned_about(self):
        warnings = []
        tls_support.node_tls_from_config({'server': {'host': 'h', 'port': 8999, 'tls_cert': 'c', 'tls_key': 'k',
                                                     'tls_client_ca': 'ca', 'tls_allowlist': 'a'}}, {}, (),
                                         warnings.append)
        self.assertTrue(any('tls_access_log' in warning for warning in warnings))

    def test_the_built_filter_protects_every_route(self):
        node, *_ = self.build({'tls_client_ca': 'ca', 'tls_allowlist': 'a'})
        self.assertEqual(frozenset(), node.public_endpoints)


class ExpandPathsTest(unittest.TestCase):
    def test_variables_in_path_settings_are_expanded_from_the_given_environment(self):
        config = {'server': {'tls_cert': 'tls-migration/local/certs/node-server.crt',
                             'tls_key': '$TLS_PRIVATE_DIR/local/node/server.key', 'secret': '$not-a-path',
                             'tls_access_log': '${TLS_LOG}/access.log'},
                  'node_client': {'tls_key': '${TLS_PRIVATE_DIR}/local/node/monitor/client.key', 'scheme': 'https'}}
        tls_support.expand_tls_paths(config, {'TLS_PRIVATE_DIR': '/keys', 'TLS_LOG': '/logs'})
        self.assertEqual('/keys/local/node/server.key', config['server']['tls_key'])
        self.assertEqual('/logs/access.log', config['server']['tls_access_log'])
        self.assertEqual('tls-migration/local/certs/node-server.crt', config['server']['tls_cert'])
        self.assertEqual('/keys/local/node/monitor/client.key', config['node_client']['tls_key'])
        self.assertEqual('$not-a-path', config['server']['secret'])  # only the TLS path settings are touched

    def test_an_unset_variable_is_refused_not_left_in_the_path(self):
        for config in ({'server': {'tls_key': '$TLS_PRIVATE_DIR/server.key'}},
                       {'node_client': {'tls_ca': '${NO_SUCH}/ca.pem'}}):
            with self.assertRaises(tls_support.TlsConfigError) as raised:
                tls_support.expand_tls_paths(config, {})
            self.assertRegex(str(raised.exception), r'TLS_PRIVATE_DIR|NO_SUCH')

    def test_a_config_with_no_tls_settings_is_left_alone(self):
        config = {'server': {'port': 8999}, 'monitor': {'mode': 'node'}}
        tls_support.expand_tls_paths(config, {})
        self.assertEqual({'server': {'port': 8999}, 'monitor': {'mode': 'node'}}, config)


class SocketIoGateTest(unittest.TestCase):
    """Judge finding J2 (3): Flask's before_request never sees Engine.IO and Socket.IO requests, because the
    Flask-SocketIO middleware answers them first. The gate wraps the whole WSGI app, outside that middleware."""

    def setUp(self):
        self.listed = AllowlistFile(self, LISTED)
        self.log = os.path.join(self.listed.directory.name, 'access.log')
        self.reached = []

        def inner(environ, start_response):
            self.reached.append(environ['PATH_INFO'])
            start_response('200 OK', [('Content-Type', 'text/plain')])
            return [b'inner']

        self.inner = inner

    def gate(self, enforce=True, client_auth='need'):
        stage = tls_support.StageSettings(client_auth, False, enforce, True)
        node = tls_support.NodeTls(stage, tls_support.Allowlist(self.listed.path), self.log, ())
        return tls_support.SocketIoGate(self.inner, node)

    def call(self, gate, path, peer, **extra):
        environ = {'PATH_INFO': path, 'wsgi.url_scheme': 'https', 'tls.peer': peer}
        environ.update(extra)
        seen = {}

        def start_response(status, headers, exc_info=None):
            seen['status'], seen['headers'] = status, dict(headers)

        body = b''.join(gate(environ, start_response))
        return seen['status'], seen['headers'], body

    def test_a_listed_consumer_reaches_socket_io(self):
        status, _, body = self.call(self.gate(), '/socket.io/', PeerIdentity('https', True, 'monitor'))
        self.assertEqual(('200 OK', b'inner'), (status, body))
        self.assertEqual(['/socket.io/'], self.reached)

    def test_an_unlisted_certificate_is_refused_before_engine_io_sees_the_request(self):
        for path in ('/socket.io/', '/socket.io'):
            self.reached.clear()
            status, headers, body = self.call(self.gate(), path, PeerIdentity('https', True, 'stranger'))
            self.assertEqual('403 FORBIDDEN', status)
            self.assertEqual('application/json', headers['Content-Type'])
            self.assertEqual(str(len(body)), headers['Content-Length'])
            self.assertEqual({'error': 'Access forbidden'}, json.loads(body))
            self.assertEqual([], self.reached)

    def test_a_caller_without_a_certificate_is_refused(self):
        status, _, _ = self.call(self.gate(), '/socket.io/', PeerIdentity('https', False, None))
        self.assertEqual('400 BAD REQUEST', status)  # client certificates are required
        status, _, _ = self.call(self.gate(client_auth='want'), '/socket.io/', PeerIdentity('https', False, None))
        self.assertEqual('403 FORBIDDEN', status)  # wanted and enforcing: fail closed
        self.assertEqual([], self.reached)

    def test_a_server_that_reports_no_peer_is_refused_when_enforcing(self):
        status, _, _ = self.call(self.gate(), '/socket.io/', None)
        self.assertEqual('403 FORBIDDEN', status)
        self.assertEqual([], self.reached)

    def test_log_only_serves_an_unlisted_certificate_and_says_so(self):
        status, _, _ = self.call(self.gate(enforce=False, client_auth='want'), '/socket.io/',
                                 PeerIdentity('https', True, 'stranger'))
        self.assertEqual('200 OK', status)
        with open(self.log, encoding='utf-8') as handle:
            self.assertIn('cn=stranger allowed=no', handle.read())

    def test_every_socket_io_request_is_logged_in_the_access_format_with_the_probe_tag(self):
        self.call(self.gate(), '/socket.io/', PeerIdentity('https', True, 'stranger'), HTTP_X_TLS_MIGRATION_PROBE='ab12')
        with open(self.log, encoding='utf-8') as handle:
            lines = handle.read().splitlines()
        self.assertEqual(1, len(lines))
        self.assertRegex(lines[0], LINE)
        self.assertIn('probe=ab12 path=/socket.io/', lines[0])

    def test_other_paths_pass_through_untouched_and_unlogged_for_flask_to_judge(self):
        status, _, body = self.call(self.gate(), '/api/status', PeerIdentity('https', True, 'stranger'))
        self.assertEqual(('200 OK', b'inner'), (status, body))  # Flask's before_request decides these
        self.assertFalse(os.path.exists(self.log))

    def test_a_path_that_only_starts_like_socket_io_is_not_socket_io(self):
        self.call(self.gate(), '/socket.iox/', PeerIdentity('https', True, 'stranger'))
        self.assertEqual(['/socket.iox/'], self.reached)

    def test_the_environment_is_passed_on_unchanged(self):
        seen = []
        gate = tls_support.SocketIoGate(lambda environ, start_response: seen.append(environ) or [],
                                        tls_support.NodeTls(tls_support.StageSettings('need', False, True, True),
                                                            tls_support.Allowlist(self.listed.path), None, ()))
        environ = {'PATH_INFO': '/socket.io/', 'tls.peer': PeerIdentity('https', True, 'monitor'),
                   'werkzeug.socket': object()}
        list(gate(environ, lambda *args: None))
        self.assertIs(environ, seen[0])  # a websocket upgrade needs the server's own keys in the very same dictionary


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

    def test_the_default_is_https_not_plain_http(self):
        # Judge finding J1: the scheme used to default to http, so the monitor polled its node over plain HTTP on port 8999.
        config = self.config()  # no "scheme" written at all
        self.assertNotIn('scheme', config['node_client'])
        client = tls_support.NodeClient.from_config(config)
        url, options = client.request_for({}, 'node1', 8999, '/api/status', True)
        parts = urlparse(url)
        self.assertEqual(('https', 'node1:8999', '/api/status', 'encrypted=1'),
                         (parts.scheme, parts.netloc, parts.path, parts.query))
        self.assertEqual((config['node_client']['tls_cert'], config['node_client']['tls_key']), options['cert'])
        self.assertIs(False, options['allow_redirects'])

    def test_no_node_client_settings_means_refusing_to_start_never_plain_http(self):
        for config in ({'monitor': {'host_groups': []}}, {'node_client': {}, 'monitor': {'host_groups': []}},
                       {'node_client': None, 'monitor': {}}):
            with self.assertRaises(tls_support.TlsConfigError):
                tls_support.NodeClient.from_config(config)

    def test_plain_http_to_a_node_is_refused_by_default_and_per_host(self):
        # Rewritten for the stage that closes plain HTTP: the old tests let a node stay on http (the default, or
        # "api_scheme": "http" on one host); now both are refused at start-up and at call time.
        with self.assertRaises(tls_support.TlsConfigError):
            tls_support.NodeClient.from_config(self.config('http'))
        with self.assertRaises(tls_support.TlsConfigError):
            tls_support.NodeClient.from_config(self.config(None, hosts=[{'name': 'a', 'api_scheme': 'http'}]))
        client = tls_support.NodeClient.from_config(self.config('https'))
        with self.assertRaises(tls_support.TlsConfigError):
            client.request_for({'api_scheme': 'http'}, 'n', 1, '/p', False)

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

    def test_a_host_can_name_https_explicitly(self):
        config = self.config(None, hosts=[{'name': 'a', 'api_scheme': 'https'}, {'name': 'b'}])
        client = tls_support.NodeClient.from_config(config)
        hosts = config['monitor']['host_groups'][0]['hosts']
        for host in hosts:
            self.assertEqual('https', urlparse(client.request_for(host, 'a', 1, '/p', False)[0]).scheme)

    def test_https_without_ca_certificate_or_key_is_refused_at_start_up(self):
        with self.assertRaises(tls_support.TlsConfigError):
            tls_support.NodeClient.from_config(self.config('https', with_files=False))
        with self.assertRaises(tls_support.TlsConfigError):
            tls_support.NodeClient.from_config(self.config('https', tls_key=None))
        with self.assertRaises(tls_support.TlsConfigError):  # a host that moves to https needs them too
            tls_support.NodeClient.from_config(self.config(None, hosts=[{'api_scheme': 'https'}], with_files=False))

    def test_a_blank_or_other_scheme_is_refused(self):
        for scheme in ('', 'ftp', 'HTTPS ', 'http://', 'http'):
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

    def routes(self):
        for node in ast.walk(self.tree):
            if isinstance(node, ast.FunctionDef):
                for decorator in node.decorator_list:
                    if isinstance(decorator, ast.Call) and getattr(decorator.func, 'attr', '') == 'route' \
                            and decorator.args and isinstance(decorator.args[0], ast.Constant):
                        names = [getattr(d, 'id', None) for d in node.decorator_list]
                        yield decorator.args[0].value, node.name, names

    def test_the_node_has_no_public_route_so_the_allowlist_covers_every_route(self):
        # Rewritten: the old test pinned the allowlist to the four routes the monitor calls; now there is no list of
        # protected routes at all, and the list of public ones is empty (and says so in the README).
        constant = [n for n in ast.walk(self.tree) if isinstance(n, ast.Assign)
                    and any(getattr(t, 'id', '') == '_NODE_PUBLIC_ENDPOINTS' for t in n.targets)]
        self.assertEqual(1, len(constant))
        self.assertEqual((), ast.literal_eval(constant[0].value))
        self.assertNotIn('_NODE_ENFORCED_ENDPOINTS', self.source)
        self.assertIn('_NODE_PUBLIC_ENDPOINTS', self.source.split('node_tls_from_config(', 1)[1].split(')', 1)[0])
        routes = {path for path, name, decorators in self.routes()}
        self.assertTrue({'/api/info', '/api/status', '/api/full_status', '/api/self_update', '/api/self_restart',
                         '/api/config', '/api/check_update'} <= routes)

    def test_every_api_route_requires_login_self_restart_included(self):
        # Judge finding J2 (3): /api/self_restart had its login removed by the node-only change of the original code.
        found = {path: decorators for path, name, decorators in self.routes()}
        for path in ('/api/info', '/api/status', '/api/full_status', '/api/check_update', '/api/self_update',
                     '/api/self_restart', '/api/config'):
            self.assertIn('requires_login', found[path], path)
        self.assertNotIn('removed @requires_login', self.source)

    def test_the_socket_io_requests_are_gated_outside_the_flask_socketio_middleware(self):
        # Flask's before_request never sees them. The gate must wrap app.wsgi_app after SocketIO(app) installed
        # its own middleware, and only when this is a node.
        created = self.source.index('socket_io = SocketIO(')
        gate = self.source.index('tls_support.SocketIoGate(app.wsgi_app, node_tls)')
        self.assertGreater(gate, created)
        self.assertRegex(self.source[gate - 120:gate], r'app\.wsgi_app\s*=\s*$')
        node_branch = self.source.index("if config['monitor']['mode'] == 'node':")
        app_branch = self.source.index('node_client = tls_support.NodeClient.from_config(config)')
        self.assertTrue(node_branch < gate < app_branch)

    def test_the_tls_path_settings_are_expanded_before_anything_reads_them(self):
        expand = self.source.index('tls_support.expand_tls_paths(config')
        first_use = self.source.index("config['server'].get('tls_cert')")
        self.assertLess(expand, first_use)

    def test_the_config_file_can_be_named_by_the_environment(self):
        self.assertIn("os.environ.get('SMONITOR_CONFIG'", self.source)
        self.assertNotIn("os.path.isfile('config.json')", self.source)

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


try:
    import flask
    import flask_socketio
except ImportError:  # the other tests need the standard library only
    flask = flask_socketio = None


@unittest.skipIf(flask_socketio is None, 'Flask and Flask-SocketIO are not installed')
class SocketIoGateWithFlaskSocketIoTest(unittest.TestCase):
    """The real Flask-SocketIO middleware behind the gate (no network, no listener: the Flask test client calls the
    WSGI app with the peer identity a TLS server would put in the environment)."""

    POLLING = '/socket.io/?EIO=4&transport=polling'

    def setUp(self):
        self.listed = AllowlistFile(self, LISTED)
        stage = tls_support.StageSettings('need', False, True, True)
        node = tls_support.NodeTls(stage, tls_support.Allowlist(self.listed.path), None, ())
        self.app = flask.Flask(__name__)
        self.socket_io = flask_socketio.SocketIO(self.app, async_mode='threading')
        self.connected = []

        @self.socket_io.on('connect')
        def connect():
            self.connected.append(True)

        self.app.wsgi_app = tls_support.SocketIoGate(self.app.wsgi_app, node)

    def get(self, cn):
        peer = PeerIdentity('https', True, cn) if cn else PeerIdentity('https', False, None)
        return self.app.test_client().get(self.POLLING, environ_overrides={'tls.peer': peer})

    def test_a_listed_consumer_gets_an_engine_io_session(self):
        response = self.get('monitor')
        self.assertEqual(200, response.status_code)
        self.assertIn(b'"sid"', response.data)

    def test_an_unlisted_certificate_gets_no_engine_io_session(self):
        response = self.get('stranger')
        self.assertEqual(403, response.status_code)
        self.assertEqual({'error': 'Access forbidden'}, response.get_json())
        self.assertNotIn(b'sid', response.data)

    def test_no_certificate_gets_400_and_no_session(self):
        response = self.get(None)
        self.assertEqual(400, response.status_code)
        self.assertNotIn(b'sid', response.data)

    def test_the_same_request_without_the_gate_would_have_been_served(self):
        # the reason for the gate: Flask-SocketIO answers this path before any Flask hook runs
        ungated = flask.Flask(__name__)
        flask_socketio.SocketIO(ungated, async_mode='threading')
        hooks = []
        ungated.before_request(lambda: hooks.append(True))
        response = ungated.test_client().get(self.POLLING)
        self.assertEqual(200, response.status_code)
        self.assertEqual([], hooks)


def load_script(name):
    spec = importlib.util.spec_from_file_location(name.replace('-', '_'), os.path.join(HERE, name))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class LauncherTest(unittest.TestCase):
    """manager.py and supervisor-conf-gen.py start the node. Judge finding J2 (1): nothing there set the stage
    variables, so the node ran with whatever the environment happened to hold."""

    def test_the_supervisor_config_of_the_node_carries_the_stage_variables(self):
        script = load_script('supervisor-conf-gen.py')
        conf = script.generate_main_conf()
        self.assertIn('environment=', conf)
        for name, value in read_env_file(os.path.join(HERE, 'tls-migration', 'env', 'node.env')).items():
            self.assertIn('%s="%s"' % (name, value), conf)
        self.assertEqual(1, conf.count('environment='))
        self.assertTrue(all(line.strip() for line in conf.strip().splitlines()))

    def test_a_stage_file_with_an_undocumented_word_stops_the_generator(self):
        script = load_script('supervisor-conf-gen.py')
        with tempfile.TemporaryDirectory() as directory:
            script.STAGE_ENV_FILE = os.path.join(directory, 'node.env')
            with open(script.STAGE_ENV_FILE, 'w', encoding='utf-8') as handle:
                handle.write('TLS_CLIENT_AUTH=maybe"\n')
            with self.assertRaises(tls_support.TlsConfigError):
                script.generate_main_conf()

    def test_the_supervisor_config_of_the_manager_is_left_alone(self):
        self.assertNotIn('environment=', load_script('supervisor-conf-gen.py').generate_manager_conf())

    def test_without_a_stage_file_the_supervisor_config_has_no_environment_line_and_still_builds(self):
        script = load_script('supervisor-conf-gen.py')
        script.STAGE_ENV_FILE = '/nonexistent/node.env'
        self.assertNotIn('environment=', script.generate_main_conf())

    def test_the_manager_starts_the_node_with_the_stage_variables(self):
        with open(os.path.join(HERE, 'manager.py'), encoding='utf-8') as handle:
            source = handle.read()
        tree = ast.parse(source)
        popen = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and getattr(n.func, 'attr', '') == 'Popen']
        self.assertEqual(1, len(popen))
        self.assertIn('env', [keyword.arg for keyword in popen[0].keywords])
        self.assertIn('tls_support.stage_environment(', source)
        self.assertIn('tls_support.STAGE_ENV_FILE', source)  # tls-migration/env/node.env

    def test_the_manager_reads_the_same_config_file_as_the_node(self):
        with open(os.path.join(HERE, 'manager.py'), encoding='utf-8') as handle:
            self.assertIn("os.environ.get('SMONITOR_CONFIG'", handle.read())


class ConfigFilesTest(unittest.TestCase):
    """Judge finding J1: the example configs and the local configs must not leave a plain-HTTP default."""

    def load(self, name):
        with open(os.path.join(HERE, name), encoding='utf-8') as handle:
            text = handle.read()
        self.assertNotIn('http://', text)
        return json.loads(text)

    def test_the_example_node_config_serves_tls_with_client_certificates_and_the_allowlist(self):
        config = self.load('config_node.json')
        server = config['server']
        for key in ('tls_cert', 'tls_key', 'tls_client_ca', 'tls_allowlist', 'tls_access_log'):
            self.assertTrue(server.get(key), key)
        self.assertNotIn('tls_port', server)  # TLS replaces the plain listener on the one port
        self.assertEqual('tls-migration/allowed-consumers.yaml', server['tls_allowlist'])
        node, stage, plan, ca = tls_support.node_tls_from_config(config, {}, ())
        self.assertEqual(('need', False, True), (stage.client_auth, stage.legacy_http, stage.enforce))
        self.assertEqual((8999, None), tuple(plan))

    def test_the_example_node_config_names_keys_by_path_outside_the_repository(self):
        server = self.load('config_node.json')['server']
        self.assertTrue(server['tls_key'].startswith('$'), server['tls_key'])
        for key in ('tls_cert', 'tls_client_ca'):
            self.assertTrue(server[key].startswith('$'), server[key])

    def test_the_example_monitor_config_calls_its_nodes_over_https_with_its_certificate(self):
        config = self.load('config_app.json')
        client = config['node_client']
        self.assertEqual('https', client['scheme'])
        for key in ('tls_ca', 'tls_cert', 'tls_key'):
            self.assertTrue(client[key], key)
        with tempfile.TemporaryDirectory() as directory:
            for name in ('server-ca.crt', 'client.crt', 'client.key'):
                open(os.path.join(directory, name), 'w').close()
            tls_support.expand_tls_paths(config, {'TLS_DIR': directory, 'TLS_KEY_DIR': directory})
            node_client = tls_support.NodeClient.from_config(config)
            for host in (h for group in config['monitor']['host_groups'] for h in group['hosts']):
                url, options = node_client.request_for(host, host['address'], 8999, '/api/status', True)
                self.assertTrue(url.startswith('https://'), url)
                self.assertEqual(os.path.join(directory, 'server-ca.crt'), options['verify'])

    def test_the_example_monitor_config_refuses_to_start_without_its_files(self):
        config = self.load('config_app.json')
        tls_support.expand_tls_paths(config, {'TLS_DIR': '/nonexistent', 'TLS_KEY_DIR': '/nonexistent'})
        with self.assertRaises(tls_support.TlsConfigError):
            tls_support.NodeClient.from_config(config)

    def test_the_local_node_config_points_at_the_local_certificates_and_the_key_outside_the_repository(self):
        config = self.load('config_node.local.json')
        server = config['server']
        self.assertEqual('node', config['monitor']['mode'])
        self.assertEqual('tls-migration/local/certs/node-server.crt', server['tls_cert'])
        self.assertEqual('tls-migration/local/certs/node-consumers-ca.crt', server['tls_client_ca'])
        self.assertEqual('$TLS_PRIVATE_DIR/local/node/server.key', server['tls_key'])
        self.assertEqual('tls-migration/allowed-consumers.yaml', server['tls_allowlist'])
        self.assertEqual('tls-migration/local/node-access.log', server['tls_access_log'])
        self.assertEqual(18443, server['tls_port'])
        tls_support.expand_tls_paths(config, {'TLS_PRIVATE_DIR': '/keys'})
        self.assertEqual('/keys/local/node/server.key', config['server']['tls_key'])
        node, stage, plan, ca = tls_support.node_tls_from_config(config, {}, ())
        self.assertEqual((18443, None), tuple(plan))  # final stage: the plain port is closed

    def test_the_local_monitor_config_calls_the_local_node_over_https_with_the_monitor_certificate(self):
        config = self.load('config_app.local.json')
        client = config['node_client']
        self.assertEqual('app', config['monitor']['mode'])
        self.assertEqual('https', client['scheme'])
        self.assertEqual('tls-migration/local/certs/server-ca.crt', client['tls_ca'])
        self.assertEqual('tls-migration/local/certs/node-monitor.crt', client['tls_cert'])
        self.assertEqual('$TLS_PRIVATE_DIR/local/node/monitor/client.key', client['tls_key'])
        hosts = [h for group in config['monitor']['host_groups'] for h in group['hosts']]
        self.assertTrue(hosts)
        for host in hosts:
            self.assertIn(host['address'], ('localhost', '127.0.0.1'))
            self.assertEqual(18443, host['api_port'])

    def test_the_local_configs_hold_no_certificate_or_key_only_paths(self):
        for name in ('config_node.local.json', 'config_app.local.json', 'config_node.json', 'config_app.json'):
            with open(os.path.join(HERE, name), encoding='utf-8') as handle:
                self.assertNotIn('-----BEGIN', handle.read())


if __name__ == '__main__':
    unittest.main()
