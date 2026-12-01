import json
import os
import subprocess
import sys
import threading

from flask import Flask, jsonify
from markupsafe import escape

import tls_support

app = Flask(__name__)
# the same configuration file as the node (SMONITOR_CONFIG, default config.json)
with open(os.environ.get('SMONITOR_CONFIG') or 'config.json') as f:
    config = json.load(f)
# The node this manager starts gets the stage variables of tls-migration/env/node.env (the environment wins), so it
# never starts on a weaker stage than the one on record. See tls_support.stage_environment.
STAGE_ENV_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), tls_support.STAGE_ENV_FILE)
process = None
process_lock = threading.Lock()


@app.route('/')
def get_index():
    mode = config['manager']['mode']
    info = "mode=%s" % mode
    if mode == 'self' and process is not None:
        info += " monitor_pid=%s" % str(process.pid)
    public_url = config['server'].get('public_url')
    if public_url and public_url.lower().startswith('https://'):
        monitor_address = public_url.rstrip('/')
    else:
        host = config['server']['host']
        if host == '0.0.0.0':
            host = 'localhost'  # Windows-compatible
        scheme = 'https' if config['server'].get('tls_cert') and config['server'].get('tls_key') else 'http'
        monitor_address = '%s://%s:%d' % (scheme, host, config['server']['port'])
    return "<html><body><h1>SMonitor Manager</h1><p>%s</p><p>Monitor Server: <a href='%s'>%s</a></p></body></html>" % \
           (info, escape(monitor_address), escape(monitor_address))


@app.route('/restart')
def restart():
    _config = config['manager']
    mode = _config['mode']
    try:
        if mode == 'self':
            _restart()
        elif mode == 'supervisor':
            subprocess.run(['supervisorctl', 'restart', 'smonitor'], check=True, stdout=subprocess.PIPE)
        else:
            raise RuntimeError('Mode (%s) is not supported' % mode)
    except Exception as e:
        return 500, jsonify(error=str(e))
    return jsonify(success=True)


def _restart():
    global process
    with process_lock:
        if process:
            process.kill()
        process = subprocess.Popen([sys.executable, 'app.py'],
                                   env=tls_support.stage_environment(os.environ, STAGE_ENV_FILE))


if config['manager']['mode'] == 'self':
    _restart()

if __name__ == '__main__':
    app.run(host=config['manager']['host'], port=config['manager']['port'])
