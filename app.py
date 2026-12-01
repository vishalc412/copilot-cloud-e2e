import _thread
import base64
import gzip
import json
import os
import socket
import ssl
import threading
import time
from functools import wraps
from urllib.parse import urlparse

import requests
from cryptography.fernet import Fernet, InvalidToken
from flask import Flask, jsonify, request, Response
from flask_socketio import SocketIO, emit, join_room, leave_room

import collector
import loggers
import repository
import tls_support

logger = loggers.get_logger(__name__)

# The configuration file is "config.json" in the current working directory, or the file named by SMONITOR_CONFIG
# (for example "config_node.local.json" on a developer machine; see the README).
config_file = os.environ.get('SMONITOR_CONFIG') or 'config.json'
config = None
if os.path.isfile(config_file):
    with open(config_file) as f_config:
        config = json.load(f_config)
else:
    print('Configuration file "%s" was not found. Please create it and put it in the current working '
          'directory (or name it in SMONITOR_CONFIG).\nIn the root folder of this repository, "config_app.json" is an '
          'example configuration for an app server and "config_node.json" is an example configuration for a node '
          'server.' % config_file)
    exit(1)
try:
    # TLS path settings may name environment variables ($TLS_PRIVATE_DIR/...); an unset variable stops the start
    tls_support.expand_tls_paths(config, os.environ)
except tls_support.TlsConfigError as tls_error:
    print('TLS configuration error: %s' % tls_error)
    exit(1)

app = Flask(__name__)
app.config['SECRET_KEY'] = config['server']['secret']

cookie_name = config['server'].get('cookie_name')
if cookie_name:
    app.config['SESSION_COOKIE_NAME'] = cookie_name
cookie_path = config['server'].get('cookie_path')
if cookie_path:
    app.config['SESSION_COOKIE_PATH'] = cookie_path

tls_cert = config['server'].get('tls_cert')
tls_key = config['server'].get('tls_key')
if bool(tls_cert) != bool(tls_key):
    print('Both "server.tls_cert" and "server.tls_key" must be set to serve HTTPS.')
    exit(1)
public_url = config['server'].get('public_url')
if tls_cert and public_url and urlparse(public_url.strip()).scheme.lower() == 'http':
    print('"server.public_url" uses the plain HTTP scheme but "server.tls_cert" is set: the listener serves HTTPS, '
          'so "server.public_url" must start with https.')
    exit(1)
if tls_cert or (public_url and public_url.lower().startswith('https://')):
    app.config['SESSION_COOKIE_SECURE'] = True
    app.config['SESSION_COOKIE_HTTPONLY'] = True
    app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'

socket_io = SocketIO(app, cors_allowed_origins='*')
session = requests.session()

# Mutual TLS (migration rows HTTP-003 and HTTP-004; see tls_support.py and the README).
# Producer (monitor.mode "node"): EVERY route of the node, Socket.IO and Engine.IO included, refuses a caller whose
# certificate CN is not on the allowlist when TLS_ALLOWLIST_ENFORCE is true (the final stage, which is also what
# unset stage variables mean). A route is public only if its endpoint name is in this list: none is.
# Consumer (monitor.mode "app"): the calls to nodes use https, the CA bundle and the client certificate configured
# under "node_client"; plain HTTP is refused at start-up.
_NODE_PUBLIC_ENDPOINTS = ()
node_tls = None
node_client = None
tls_client_ca = None
try:
    if config['monitor']['mode'] == 'node':
        node_tls, tls_stage, tls_plan, tls_client_ca = tls_support.node_tls_from_config(
            config, os.environ, _NODE_PUBLIC_ENDPOINTS, warn=logger.warning)
        node_tls.log_error = logger.error
        # Flask's before_request below never sees Engine.IO and Socket.IO requests (the Flask-SocketIO middleware
        # answers them first), so the same check wraps the whole WSGI app, outside that middleware.
        app.wsgi_app = tls_support.SocketIoGate(app.wsgi_app, node_tls)
    else:
        node_client = tls_support.NodeClient.from_config(config)
        tls_stage = tls_support.read_stage_settings(os.environ)
        tls_plan = tls_support.plan_listeners(config['server'], tls_stage)
        if tls_stage.client_auth != 'off' or tls_stage.enforce:
            logger.warning('TLS_CLIENT_AUTH and TLS_ALLOWLIST_ENFORCE are ignored in app mode: the browser listener '
                           'never asks for a client certificate')
except tls_support.TlsConfigError as tls_error:
    print('TLS configuration error: %s' % tls_error)
    exit(1)

clients = {}
clients_lock = threading.Lock()
worker_thread = None
worker_thread_lock = threading.Lock()

host_info = {}

_security_secret = config['security']['secret']
try:
    _crypt = Fernet(_security_secret.encode('utf-8')) # new handling of secret
except ValueError:
    # fallback to old handling
    _crypt = Fernet(base64.urlsafe_b64encode(_security_secret.encode('utf-8')))


def _dummy_requires_login(f):
    @wraps(f)
    def wrapped(*args, **kwargs):
        return f(*args, **kwargs)

    return wrapped


if config['monitor']['mode'] == 'app':
    from auth_connect import oauth
    from auth_connect.oauth import requires_login

    oauth.init_app(app)
else:
    # disable all oauth logic
    oauth = None
    requires_login = _dummy_requires_login


def _encrypt(content):
    raw = json.dumps(content).encode('utf-8')
    zipped = gzip.compress(raw)
    return base64.urlsafe_b64decode(_crypt.encrypt(zipped))


def _decrypt(content):
    zipped = _crypt.decrypt(base64.urlsafe_b64encode(content))
    raw = gzip.decompress(zipped)
    return json.loads(raw.decode('utf-8'))


if node_tls is not None:
    @app.before_request
    def _tls_filter():
        # one access-log line per request, then the allowlist on every route (Socket.IO: see SocketIoGate)
        verdict = node_tls.inspect(request.environ, request.endpoint, request.path,
                                   request.headers.get(tls_support.PROBE_HEADER))
        if verdict is not None:
            return jsonify(error=verdict[1]), verdict[0]


@app.route('/')
@requires_login
def index():
    return app.send_static_file('index.html')


@app.route('/api/config')
@requires_login
def get_config():
    _config = dict(config['monitor'])
    _config['port'] = config['server']['port']
    _config['package'] = collector.get_static_info()['package']
    user = oauth.get_user() if oauth is not None else None
    if user:
        _config['user'] = user.to_dict()
    return jsonify(_config)


@app.route('/api/info')
@requires_login
def get_static_info():
    data = collector.get_static_info()

    if request.args.get('encrypted'):
        return Response(_encrypt(data), mimetype='application/octet-stream')
    elif request.remote_addr != '127.0.0.1':
        return jsonify(error='Access forbidden'), 403
    return jsonify(data)


@app.route('/api/status')
@requires_login
def get_status():
    data = collector.get_status()

    if request.args.get('encrypted'):
        return Response(_encrypt(data), mimetype='application/octet-stream')
    elif request.remote_addr != '127.0.0.1':
        return jsonify(error='Access forbidden'), 403
    return jsonify(data)


@app.route('/api/full_status')
@requires_login
def get_full_status():
    data = collector.get_full_status()

    if request.args.get('encrypted'):
        return Response(_encrypt(data), mimetype='application/octet-stream')
    elif request.remote_addr != '127.0.0.1':
        return jsonify(error='Access forbidden'), 403
    return jsonify(data)


@app.route('/api/check_update')
@requires_login
def check_update():
    logger.info('[Check Update] Started')
    try:
        latest_label, repo_label, runtime_label = _check_update()
        return jsonify(repo_label=repo_label, runtime_label=runtime_label, latest_label=latest_label)
    except Exception as e:
        error = str(e)
        logger.error('[Check Update] Failed: %s' % error)
        return jsonify(error=error), 500


@app.route('/api/self_update')
@requires_login
def self_update():
    logger.info('[Self Update] Started')
    try:
        latest_label, repo_label, runtime_label = _check_update()
        if runtime_label == latest_label:  # implies repo_label == latest_label
            logger.info('[Self Update] Already up-to-date')
            return jsonify(success=True, already_latest=True, label=latest_label)
        if repo_label != latest_label:
            repository.pull()
        socket_io.start_background_task(target=_restart)
    except Exception as e:
        error = str(e)
        logger.error('[Self Update] Failed: %s' % error)
        return jsonify(error=error), 500
    logger.info('[Self Update] Succeeded')
    return jsonify(success=True, repo_label=repo_label, runtime_label=runtime_label, latest_label=latest_label)


@app.route('/api/self_restart')
@requires_login
def self_restart():
    logger.info('[Self Restart] Started')
    socket_io.start_background_task(target=_restart)
    return jsonify(success=True)


@socket_io.on('connect')
def socket_connect():
    try:
        user = oauth.get_user() if oauth is not None else None  # will return None if OAuth is skipped
    except oauth.OAuthError:
        return False

    global worker_thread
    with clients_lock:
        sid = request.sid
        address = None
        if config['server'].get('behind_proxy'):
            address = request.environ.get('HTTP_X_REAL_IP')
        if address is None:
            address = request.remote_addr
        user_agent = request.headers.get('User-Agent')
        new_client = {
            'short_id': sid[-6:],
            'address': address,
            'hostname': None,
            'user': user.to_dict() if user else None,
            'user_agent': user_agent
        }
        clients[sid] = new_client
        logger.info('[Socket Connected] ID=%s, IP=%s, UA=%s, TotalClients=%d' %
                    (sid, address, user_agent, len(clients)))
        with worker_thread_lock:
            if worker_thread is None:
                worker_thread = socket_io.start_background_task(target=_status_worker)
    if config['monitor']['mode'] == 'app':
        emit('info', host_info)
    else:
        emit('info', collector.get_static_info())
    try:
        new_client['hostname'] = socket.gethostbyaddr(new_client['address'])[0]
    except socket.herror:
        pass
    socket_io.emit('clients', clients)


@socket_io.on('disconnect')
def socket_disconnect():
    with clients_lock:
        sid = request.sid
        if sid in clients:
            del clients[sid]
        if clients:
            socket_io.emit('clients', clients)
        logger.info('[Socket Disconnected] ID=%s, TotalClients=%d' % (sid, len(clients)))


@socket_io.on('enable_full_status')
def socket_enable_full_status(host):
    if config['monitor']['mode'] == 'app':
        join_room(host)
        subscribers = len(socket_io.server.manager.rooms['/'].get(host) or ())
        logger.info('[Subscribe Full Status] ID=%s, Host=%s, TotalSubscribers=%d' % (request.sid, host, subscribers))
    else:
        join_room('local')
        subscribers = len(socket_io.server.manager.rooms['/'].get('local') or ())
        logger.info('[Subscribe Full Status] ID=%s, TotalSubscribers=%d' % (request.sid, subscribers))


@socket_io.on('disable_full_status')
def socket_disable_full_status(host):
    if config['monitor']['mode'] == 'app':
        leave_room(host)
        subscribers = len(socket_io.server.manager.rooms['/'].get(host) or ())
        logger.info('[Unsubscribe Full Status] ID=%s, Host=%s, TotalSubscribers=%d' %
                    (request.sid, host, subscribers))
    else:
        leave_room('local')
        subscribers = len(socket_io.server.manager.rooms['/'].get('local') or ())
        logger.info('[Unsubscribe Full Status] ID=%s, TotalSubscribers=%d' %
                    (request.sid, subscribers))


@socket_io.on('update')
def socket_update(host_id):
    if config['monitor']['mode'] != 'app':
        logger.error('Socket update is only for remote host update in app mode')
        return
    host = None
    for host_group in config['monitor']['host_groups']:
        for _host in host_group['hosts']:
            if _host['name'] == host_id:
                host = _host
                break
        if host:
            break
    if host:
        result = _get_remote_data(host, '/api/self_update', (0.2, 30), False)
        if result.get('success'):
            if result.get('already_latest'):
                emit('update_result', {host_id: result})
            else:
                updated = False
                if host_id in host_info:
                    del host_info[host_id]  # force update
                for _ in range(5):
                    time.sleep(config['monitor']['interval'])
                    info = host_info.get(host_id)
                    if info is None:  # not yet ready
                        continue
                    if 'error' in info:  # connection failed
                        continue
                    label = info['package']['label']
                    if label != result.get('latest_label'):
                        del host_info[host_id]
                    else:
                        updated = True
                        break
                if updated:
                    emit('update_result', {host_id: result})
                else:
                    emit('update_result', {
                        host_id: {
                            'error': {
                                "type": "restart_daemon",
                                "message": "Failed to restart daemon"
                            }
                        }
                    })
        else:
            emit('update_result', {host_id: result})


@app.cli.command('gen_sec_secret')
def gen_sec_secret():
    # generate a base64 encoded string of a 32-bit random bytes
    import secrets
    _bytes = secrets.token_bytes(32)
    encoded = base64.urlsafe_b64encode(_bytes)
    print(encoded.decode())


def _check_update():
    labels = repository.fetch()
    repo_label = labels['head']
    latest_label = labels['fetch_head']
    runtime_label = collector.get_static_info()['package']['label']
    return latest_label, repo_label, runtime_label


def _restart():
    time.sleep(1)
    logger.info('[Restart] Calling manager to restart')
    requests.get("http://%s:%d/restart" % (config['manager']['host'], config['manager']['port']))


def _status_worker():
    global worker_thread
    logger.info('[Status Worker] Worker Started')
    interval = config['monitor']['interval']
    app_mode = config['monitor']['mode'] == 'app'
    request_timeout = (0.2, interval)
    batch_timeout = min(0.2, interval)

    host_retry = {}
    while clients:
        start_time = time.time()
        if app_mode:
            _collect_remote_status(host_retry, request_timeout, batch_timeout)
        else:
            rooms = socket_io.server.manager.rooms.get('/')
            if rooms and rooms.get('local'):
                full_status = collector.get_full_status()
                socket_io.emit('status', full_status['basic'])
                socket_io.emit('full_status', full_status['full'], room='local')
            else:
                socket_io.emit('status', collector.get_status())
        elapsed_time = time.time() - start_time
        if elapsed_time < interval:
            socket_io.sleep(interval - elapsed_time)
        else:
            logger.warning('[Status Worker] Iteration slower than configured interval: %ds' % elapsed_time)
    with worker_thread_lock:
        worker_thread = None
    logger.info('[Status Worker] Worker Terminated')


def _collect_remote_status(host_retry, request_timeout, batch_timeout):
    status_map = {}
    full_status_map = {}
    info_map = {}
    rooms = socket_io.server.manager.rooms.get('/')

    batch_start_time = time.time()
    for host_group in config['monitor']['host_groups']:
        for host in host_group['hosts']:
            name = host['name']
            retry = host_retry.get(name)
            if retry is None or retry['wait_remain'] <= 0:
                fetch_full_status = False
                if rooms is not None and rooms.get(name):
                    fetch_full_status = True
                if fetch_full_status:
                    status = _get_remote_data(host, '/api/full_status', request_timeout, True)
                    if 'error' in status:
                        status_map[name] = status
                        full_status_map[name] = status
                    else:
                        status_map[name] = status['basic']
                        full_status_map[name] = status['full']
                else:
                    status = _get_remote_data(host, '/api/status', request_timeout, True)
                    status_map[name] = status
                info = {}
                existing_info = host_info.get(name)
                if 'error' in status or existing_info is None or 'error' in existing_info:
                    info = _get_remote_data(host, '/api/info', request_timeout, True)
                    info_map[name] = info
                    host_info[name] = info
                if 'error' in status or 'error' in info:
                    if retry is not None:
                        retry['wait'] = min(20, retry['wait'] * 2)
                        retry['wait_remain'] = retry['wait']
                    else:
                        host_retry[name] = retry = {
                            'wait': 1,
                            'wait_remain': 1
                        }
                else:
                    if retry is not None:
                        del host_retry[name]
                        retry = None
            if retry is not None:
                retry['wait_remain'] -= 1
            if time.time() - batch_start_time > batch_timeout:
                if info_map:
                    socket_io.emit('info', info_map)
                if status_map:
                    socket_io.emit('status', status_map)
                for host_name, status in full_status_map.items():
                    socket_io.emit('full_status', {host_name: status}, room=host_name)
                info_map.clear()
                status_map.clear()
                full_status_map.clear()
                batch_start_time = time.time()

    # the remaining data to send
    if info_map:
        socket_io.emit('info', info_map)
    if status_map:
        socket_io.emit('status', status_map)
    for host_name, status in full_status_map.items():
        socket_io.emit('full_status', {host_name: status}, room=host_name)


def _get_remote_data(host, path, timeout, encrypted):
    address = host.get('api_address') or host['address']
    port_num = host.get('api_port') or host.get('port') or config['server']['port']
    response = None
    data = None
    try:
        url, options = node_client.request_for(host, address, port_num, path, encrypted)
        response = session.get(url, timeout=timeout, **options)
    except Exception as e:
        data = {
            "error": {
                "type": "remote_connection",
                "message": "Failed to connect to remote host",
                "exception": str(e)
            }
        }
    if response is not None:
        if response.status_code != 200:
            data = {
                "error": {
                    "type": "remote_status_request",
                    "message": "Error response (%d) when requesting data from remote host" %
                               response.status_code
                }
            }
        else:
            try:
                content = response.content
                if encrypted:
                    data = _decrypt(content)
                else:
                    data = json.loads(content.decode())
            except InvalidToken as e:
                data = {
                    "error": {
                        "type": "remote_status_decryption",
                        "message": "Failed to decrypt data from remote host",
                        "exception": str(e)
                    }
                }
            except Exception as e:
                data = {
                    "error": {
                        "type": "remote_status_parsing",
                        "message": "Failed to parse data from remote host",
                        "exception": str(e)
                    }
                }
    return data


collector.init()

def _build_tls_context(context_class):
    context = context_class(ssl.PROTOCOL_TLS_SERVER)
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    context.load_cert_chain(tls_cert, tls_key)
    if node_tls is not None:
        # a node asks callers for a client certificate (want or need) and verifies it against the CA bundle
        tls_support.apply_client_auth(context, node_tls.stage.client_auth, tls_client_ca)
    return context


def _serve_eventlet(host):
    import eventlet
    import eventlet.wsgi
    from eventlet.green import ssl as green_ssl

    protocol = eventlet.wsgi.HttpProtocol
    if node_tls is not None:
        class PeerProtocol(eventlet.wsgi.HttpProtocol):
            def get_environ(self):
                # self.request is the accepted socket: an SSL socket carries the verified client certificate
                environ = super().get_environ()
                environ['tls.peer'] = tls_support.peer_identity(self.request)
                return environ

        protocol = PeerProtocol

    def listen(port):
        # resolve the address family like SocketIO.run does, so an IPv6 host such as '::' works
        addresses = socket.getaddrinfo(host, port)
        if not addresses:
            raise RuntimeError('Could not resolve host to a valid address')
        return eventlet.listen(addresses[0][4], addresses[0][0])

    plain = listen(tls_plan.plain_port) if tls_plan.plain_port is not None else None
    if tls_plan.tls_port is None:
        eventlet.wsgi.server(plain, app, protocol=protocol)
        return
    tls_socket = _build_tls_context(green_ssl.SSLContext).wrap_socket(listen(tls_plan.tls_port), server_side=True)
    if plain is not None:
        eventlet.spawn(eventlet.wsgi.server, plain, app, protocol=protocol)  # the old plain port, until stage 6
    eventlet.wsgi.server(tls_socket, app, protocol=protocol)


def _serve_threading(host):
    from werkzeug.serving import WSGIRequestHandler, make_server

    options = {}
    if node_tls is not None:
        class PeerRequestHandler(WSGIRequestHandler):
            def make_environ(self):
                # self.connection is the accepted socket: an SSL socket carries the verified client certificate
                environ = super().make_environ()
                environ['tls.peer'] = tls_support.peer_identity(self.connection)
                return environ

        options['request_handler'] = PeerRequestHandler

    if tls_plan.tls_port is None:
        socket_io.run(app, host=host, port=tls_plan.plain_port, **options)
        return
    if tls_plan.plain_port is not None:
        plain_server = make_server(host, tls_plan.plain_port, app, threaded=True, **options)  # binds now

        def run_plain():
            try:
                plain_server.serve_forever()
            except Exception:
                logger.exception('[TLS] The plain HTTP listener stopped')
                _thread.interrupt_main()  # never keep running with half the listeners

        threading.Thread(target=run_plain, name='plain-http-listener', daemon=True).start()
    socket_io.run(app, host=host, port=tls_plan.tls_port, ssl_context=_build_tls_context(ssl.SSLContext), **options)


if __name__ == '__main__':
    try:
        host = config['server']['host']
        logger.info('[TLS] Listeners: TLS port=%s, plain HTTP port=%s' % (tls_plan.tls_port, tls_plan.plain_port))
        if not tls_cert and not (node_tls is not None and node_tls.access_log_path):
            # plain HTTP only and nothing to log: exactly the listener this service always had
            socket_io.run(app, host=host, port=config['server']['port'])
        elif socket_io.async_mode == 'eventlet':
            _serve_eventlet(host)
        else:
            _serve_threading(host)
    finally:
        collector.clean_up()  # FIXME will not be called if in WSGI mode
