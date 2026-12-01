import getpass
import os
import sys

import tls_support

# The node is started with the stage variables of tls-migration/env/node.env (the values of the current stage), so
# supervisor never starts it on a weaker stage than the one on record. A node that finds none starts the final stage.
STAGE_ENV_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), tls_support.STAGE_ENV_FILE)


def _stage_environment():
    values = tls_support.read_stage_env_file(STAGE_ENV_FILE)
    tls_support.read_stage_settings(values, tls_on=True)  # a word that is not documented stops the generator, not the node
    return ",".join('%s="%s"' % (name, values[name]) for name in tls_support.STAGE_VARIABLES if name in values)


def _generate_conf(name, user, command, work_dir, auto_start, auto_restart, environment=None):
    conf = "[program:%s]" % name
    conf += "\nuser=%s" % user
    conf += "\ncommand=%s" % command
    conf += "\ndirectory=%s" % work_dir
    if environment:
        conf += "\nenvironment=%s" % environment
    conf += "\nautostart=%s" % ("true" if auto_start else "false")
    conf += "\nautorestart=%s" % ("true" if auto_restart else "false")
    conf += "\n"
    return conf


def generate_main_conf():
    user = getpass.getuser()
    python = sys.executable
    script = 'smonitor.py'
    command = "%s %s" % (python, script)
    work_dir = os.getcwd()
    return _generate_conf('smonitor', user, command, work_dir, True, True, _stage_environment())


def generate_manager_conf():
    user = 'root'
    python = sys.executable
    script = 'manager.py'
    command = "%s %s" % (python, script)
    work_dir = os.getcwd()
    return _generate_conf('smonitor-manager', user, command, work_dir, True, True)


if __name__ == '__main__':
    output_dir = 'supervisor-conf'
    if not os.path.isdir(output_dir):
        os.makedirs(output_dir)
    with open(os.path.join(output_dir, 'smonitor.conf'), 'w') as f:
        f.write(generate_main_conf())
    with open(os.path.join(output_dir, 'smonitor-manager.conf'), 'w') as f:
        f.write(generate_manager_conf())
