#!/usr/bin/env python3
"""Local session metadata and boot recovery. Never reads transcripts or sends prompts."""
import argparse
import contextlib
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import socket
import signal
import stat
import subprocess
import sys
import tempfile
import termios
import time
import tomllib

AGENTS = {'claude': {'claude', 'claude-code'}, 'codex': {'codex'}, 'agy': {'agy', 'antigravity', 'antigravity-cli'}}
SHELLS = {'bash', 'zsh', 'fish', 'sh', 'dash'}
ID = re.compile(r'^[A-Za-z0-9][A-Za-z0-9_-]{1,199}$')
ADDRESS = re.compile(r'^t[0-9a-z]+$')


def app_home():
    return Path(os.environ.get('HERDR_APP_HOME', '~/.config/herdr-app')).expanduser()


def boot_info():
    boot = Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    uptime = float(Path('/proc/uptime').read_text().split()[0])
    return boot, int((time.time() - uptime) * 1000)


def shutting_down():
    try:
        r = subprocess.run(['busctl', 'get-property', 'org.freedesktop.login1', '/org/freedesktop/login1', 'org.freedesktop.login1.Manager', 'PreparingForShutdown'], capture_output=True, text=True, timeout=1)
        return r.returncode == 0 and r.stdout.strip() == 'b true'
    except (OSError, subprocess.TimeoutExpired):
        return False


class Core:
    """One-call, newline JSON-RPC over the already existing local core socket."""
    def __init__(self, path=None):
        if path is None:
            config = Path(os.environ.get('XDG_CONFIG_HOME', str(Path.home()/'.config'))) / 'herdr-core/config.toml'
            settings = tomllib.loads(config.read_text()) if config.exists() else {}
            session = os.environ.get('HC_SESSION', 'default')
            path = os.environ.get('HC_SOCKET') or os.environ.get('HC_TERMINAL_SOCKET') or settings.get('socket') or str(Path(os.environ.get('XDG_RUNTIME_DIR', f'/run/user/{os.getuid()}'))/'herdr-core'/f'{session}.sock')
        self.path = str(path)
        self._namespace = None

    def call(self, method, params=None):
        info = os.stat(self.path)
        if not stat.S_ISSOCK(info.st_mode) or info.st_uid != os.getuid():
            raise ValueError('Core socket must belong to this user')
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
            client.settimeout(4)
            client.connect(self.path)  # No autostart, services, remote access or process changes.
            client.sendall((json.dumps({'jsonrpc':'2.0','id':1,'method':method,'params':params or {}})+'\n').encode())
            with client.makefile('rb') as stream:
                data = stream.readline(8*1024*1024 + 1)
            if len(data) > 8*1024*1024:
                raise ValueError('Core reply too large')
        result = json.loads(data)
        if result.get('error'):
            raise ValueError(str(result['error'].get('message', 'Core request failed')))
        return result['result']

    @property
    def namespace(self):
        if self._namespace is None:
            hello = self.call('hello')
            self._namespace = hashlib.sha256((self.path+'\0'+str(hello['core']['id'])).encode()).hexdigest()[:24]
        return self._namespace

    def get(self, address):
        if not ADDRESS.fullmatch(address):
            raise ValueError('Only local terminals are supported')
        return self.call('terminal.get', {'terminal':address})


def agent_kind(terminal):
    status = terminal.get('status') or {}
    label = status.get('app') if isinstance(status, dict) else ''
    foreground = terminal.get('foreground') or {}
    names = {label, foreground.get('name')}
    names.update(Path(value).name for value in foreground.get('argv', [])[:2] if isinstance(value, str))
    return next((agent for agent, aliases in AGENTS.items() if aliases.intersection(names)), None)


def ancestors(pid):
    result = set()
    while pid > 1 and pid not in result:
        result.add(pid)
        try:
            raw = Path(f'/proc/{pid}/stat').read_text().rsplit(')', 1)[1].split()
            pid = int(raw[1])
        except (OSError, ValueError, IndexError):
            break
    return result


class Store:
    def __init__(self, home):
        self.root = Path(home)/'data/warp-resume'
        self.path = self.root/'sessions.json'
        self.config = self.root/'config.json'

    def enabled(self):
        if not self.config.exists():
            return False
        value = json.loads(self.config.read_text())
        return isinstance(value, dict) and value.get('enabled') is True

    @contextlib.contextmanager
    def locked(self):
        self.root.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.root.chmod(0o700)
        with (self.root/'sessions.lock').open('a') as lock:
            os.chmod(lock.name, 0o600)
            fcntl.flock(lock, fcntl.LOCK_EX)
            state = json.loads(self.path.read_text()) if self.path.exists() else {'version':1,'records':{}}
            if not isinstance(state, dict) or state.get('version') != 1 or not isinstance(state.get('records'), dict):
                raise ValueError('Invalid session metadata; no recovery attempted')
            if any(not isinstance(record, dict) for record in state['records'].values()):
                raise ValueError('Invalid session record; no recovery attempted')
            original = json.dumps(state, sort_keys=True)
            yield state
            if json.dumps(state, sort_keys=True) != original or not self.path.exists():
                atomic_json(self.path, state)


def atomic_json(path, data):
    path = Path(path)
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix='.warp-', mode='w', encoding='utf-8', delete=False) as handle:
        json.dump(data, handle, ensure_ascii=False, indent=2)
        handle.write('\n'); handle.flush(); os.fsync(handle.fileno())
        temporary = Path(handle.name)
    temporary.chmod(0o600)
    temporary.replace(path)


def register(store, core, terminal, agent, session, cwd=None, source='hook'):
    if agent not in AGENTS or not isinstance(session, str) or not ID.fullmatch(session):
        return False
    if agent_kind(terminal) != agent or terminal.get('state') != 'live':
        return False
    boot, _ = boot_info()
    key = core.namespace+':'+terminal['address']
    with store.locked() as state:
        previous = state['records'].get(key, {})
        state['records'][key] = {
            'terminal':terminal['address'], 'namespace':core.namespace, 'created_ms':terminal['created_ms'],
            'agent':agent, 'session_id':session, 'cwd':(terminal.get('foreground') or {}).get('cwd') or cwd or terminal.get('cwd'),
            'boot':boot, 'active':True, 'captured_at':int(time.time()*1000), 'source':source,
            'attempt_boot':previous.get('attempt_boot'), 'status':'captured',
        }
    return True


def capture(store, agent, payload, core=None):
    if not store.enabled() or agent not in AGENTS:
        return False
    address = os.environ.get('HC_TERMINAL_ID', '')
    if not ADDRESS.fullmatch(address) or payload.get('agent_id') or payload.get('agentId'):
        return False
    session = payload.get('conversationId') if agent == 'agy' else payload.get('session_id')
    if agent == 'codex' and os.environ.get('CODEX_THREAD_ID') not in (None, '', session):
        return False
    core = core or Core()
    terminal = core.get(address)
    foreground_pid = (terminal.get('foreground') or {}).get('pid')
    if foreground_pid not in ancestors(os.getpid()):
        return False  # A shared daemon or unrelated subprocess must not claim another pane.
    return register(store, core, terminal, agent, session, payload.get('cwd'))


def discover_agy(pid, directory=None):
    """Exact Linux FLOCK owner -> conversation UUID; no recency guesses or transcripts."""
    directory = directory or Path.home()/'.gemini/antigravity-cli/presence'
    if not pid or not Path(directory).exists():
        return None
    held = set()
    for line in Path('/proc/locks').read_text().splitlines():
        fields = line.split()
        if len(fields) >= 8 and fields[1] == 'FLOCK' and fields[4] == str(pid):
            held.add(fields[5])
    found = []
    for path in Path(directory).glob('*.lock'):
        if not ID.fullmatch(path.stem):
            continue
        item = path.stat()
        key = f'{os.major(item.st_dev):02x}:{os.minor(item.st_dev):02x}:{item.st_ino}'
        if key in held:
            found.append(path.stem)
    return found[0] if len(found) == 1 else None


def root_terminal(core, shell_pid):
    address = os.environ.get('HC_TERMINAL_ID', '')
    if not ADDRESS.fullmatch(address):
        return None
    for _ in range(5):
        terminal = core.get(address)
        if terminal.get('pid') == shell_pid:
            return terminal
        if terminal.get('pid') is not None:
            return None
        time.sleep(.1)
    return None


def resume_argv(agent, session):
    if agent not in AGENTS or not ID.fullmatch(session):
        raise ValueError('Invalid recovery identity')
    # --no-daemon keeps Codex tied to this terminal, as required by the core manual.
    return {'claude':['claude','--resume',session], 'codex':['codex','--no-daemon','resume',session], 'agy':['agy','--conversation',session]}[agent]


def claim(store, core, terminal, boot, started_ms):
    key = core.namespace+':'+terminal['address']
    with store.locked() as state:
        record = state['records'].get(key)
        if not record or not record.get('active') or record.get('boot') == boot or record.get('attempt_boot') == boot:
            return None
        if record.get('created_ms') != terminal.get('created_ms') or terminal['created_ms'] >= started_ms:
            return None
        if any(other.get('agent') == record['agent'] and other.get('session_id') == record['session_id'] and other.get('attempt_boot') == boot for other in state['records'].values()):
            return None
        if not record.get('cwd') or Path(record['cwd']).resolve() != Path.cwd().resolve():
            record['status'] = 'cwd-mismatch'; return None
        record['attempt_boot'] = boot
        record['status'] = 'launching'
        return dict(record)


def run_foreground(argv, *, cwd, check=False):
    """Give the CLI its own foreground job, even while Bash reads .bashrc.

    This standalone, single-threaded helper can safely use preexec_fn. A TTY
    alone is insufficient: sharing Bash's process group makes the core clear
    the agent report as though the shell had already returned to its prompt.
    """
    fd = 0
    if not os.isatty(fd):
        raise OSError('Session recovery requires a controlling terminal')
    previous_group = os.tcgetpgrp(fd)
    previous_modes = termios.tcgetattr(fd)

    def child_setup():
        os.setpgrp()
        signal.signal(signal.SIGTTOU, signal.SIG_IGN)
        os.tcsetpgrp(fd, os.getpgrp())
        signal.signal(signal.SIGTTOU, signal.SIG_DFL)

    try:
        with subprocess.Popen(argv, cwd=cwd, preexec_fn=child_setup) as process:
            code = process.wait()
        if check and code:
            raise subprocess.CalledProcessError(code, argv)
        return subprocess.CompletedProcess(argv, code)
    finally:
        previous_ttou = signal.signal(signal.SIGTTOU, signal.SIG_IGN)
        try:
            os.tcsetpgrp(fd, previous_group)
            termios.tcsetattr(fd, termios.TCSADRAIN, previous_modes)
        except (OSError, termios.error):
            pass  # The core may have closed the PTY during shutdown.
        finally:
            signal.signal(signal.SIGTTOU, previous_ttou)


def process_info(pid):
    """Linux process identity only; never inspect process output or transcripts."""
    root = Path('/proc')/str(pid)
    try:
        fields = (root/'stat').read_text().rsplit(')', 1)[1].split()
        argv = [part.decode(errors='replace') for part in (root/'cmdline').read_bytes().split(b'\0') if part]
        return {'pid':pid, 'parent':int(fields[1]), 'group':int(fields[2]),
                'foreground_group':int(fields[5]), 'started':int(fields[19]), 'argv':argv}
    except (OSError, ValueError, IndexError):
        return None


def children_of(pid):
    try:
        return [int(value) for value in Path(f'/proc/{pid}/task/{pid}/children').read_text().split()]
    except (OSError, ValueError):
        return []


def legacy_identity(store, core, terminal, record):
    """Temporary display fallback for pre-fix helpers that are still running.

    Require exact root -> our shell-start helper -> resume CLI ancestry and
    conversation arguments. A retained app report or old session record alone
    must never turn a normal shell into an agent in the UI.
    """
    if not record or not record.get('active') or terminal.get('state') != 'live':
        return None
    if record.get('namespace') != core.namespace or record.get('created_ms') != terminal.get('created_ms'):
        return None
    root_pid = terminal.get('pid')
    foreground = terminal.get('foreground') or {}
    if foreground.get('pid') != root_pid or foreground.get('name') not in SHELLS:
        return None
    helper_path = str(store.root.parent.parent/'integrations/resume.py')
    expected = resume_argv(record['agent'], record['session_id'])[1:]
    for helper_pid in children_of(root_pid):
        helper = process_info(helper_pid)
        if not helper or helper['parent'] != root_pid:
            continue
        args = helper['argv']
        if helper_path not in args or 'shell-start' not in args or '--shell-pid' not in args:
            continue
        at = args.index('--shell-pid')
        if args[at+1:at+2] != [str(root_pid)]:
            continue
        for child_pid in children_of(helper_pid):
            child = process_info(child_pid)
            if not child or child['parent'] != helper_pid or child['group'] != helper['group'] or child['foreground_group'] != helper['group']:
                continue
            if not child['argv'] or Path(child['argv'][0]).name not in AGENTS[record['agent']]:
                continue
            if child['argv'][1:] != expected:
                continue
            # Re-read to reject a process that exited/reused its PID during inspection.
            if child != process_info(child_pid):
                continue
            return {'agent':record['agent'], 'pid':child_pid, 'started':child['started']}
    return None


def shell_start(store, core, shell_pid, runner=run_foreground):
    if not store.enabled() or shutting_down():
        return False
    terminal = root_terminal(core, shell_pid)
    if terminal is None or terminal.get('parent'):
        return False
    boot, started_ms = boot_info()
    record = claim(store, core, terminal, boot, started_ms)
    if not record:
        return False
    key = core.namespace+':'+terminal['address']
    previous_sigint = signal.signal(signal.SIGINT, lambda *_: None)
    try:
        # Spawn directly on the startup shell's TTY. No hc send, eval, prompts, or new panes.
        result = runner(resume_argv(record['agent'], record['session_id']), cwd=record['cwd'], check=False)
        status = 'closed' if result.returncode == 0 else 'exit-error'
    except (OSError, termios.error, subprocess.SubprocessError):
        status = 'launch-error'
    finally:
        signal.signal(signal.SIGINT, previous_sigint)
    if not shutting_down():
        with store.locked() as state:
            current = state['records'].get(key)
            if current and current['session_id'] == record['session_id']:
                current.update(active=False, status=status)
    return True


def shell_prompt(store, core, shell_pid):
    if not store.enabled() or shutting_down():
        return
    terminal = root_terminal(core, shell_pid)
    if terminal is None:
        return
    boot, _ = boot_info()
    key = core.namespace+':'+terminal['address']
    with store.locked() as state:
        record = state['records'].get(key)
        if record and record.get('created_ms') == terminal.get('created_ms'):
            # A real root Bash prompt proves its foreground agent has ended.
            record.update(active=False, status='closed', closed_boot=boot)


def sync(store, core, snapshot):
    if not store.enabled():
        return {'enabled':False, 'records':[], 'message':'Enable with install.sh --resume'}
    if shutting_down():
        return {'enabled':True, 'records':[], 'message':'Shutdown: keeping the last captured state'}
    boot, _ = boot_info()
    visible = {item['address']:item for item in snapshot if ADDRESS.fullmatch(item.get('address',''))}
    live = []
    for address in visible:
        try:
            terminal = core.get(address)
        except (OSError, ValueError, KeyError):
            continue
        live.append(terminal)
        if agent_kind(terminal) == 'agy':
            session = discover_agy((terminal.get('foreground') or {}).get('pid'))
            if session:
                register(store, core, terminal, 'agy', session, source='pid-lock')
    identities = {}
    with store.locked() as state:
        for terminal in live:
            key = core.namespace+':'+terminal['address']; record = state['records'].get(key)
            if not record or record.get('created_ms') != terminal.get('created_ms'):
                continue
            identity = legacy_identity(store, core, terminal, record)
            if identity:
                identities[terminal['address']] = identity
            if not identity and record['boot'] == boot and record.get('active') and not agent_kind(terminal) and time.time()*1000-record['captured_at']>10000:
                foreground = (terminal.get('foreground') or {}).get('name')
                if foreground in SHELLS:
                    record.update(active=False, status='closed')
        records = [dict(record) for record in state['records'].values() if record.get('namespace') == core.namespace]
    return {'enabled':True,'records':records,'identities':identities,'message':'Recovery runs from new root Bash shells after a new boot'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--home', type=Path, default=app_home())
    sub = parser.add_subparsers(dest='action', required=True)
    hook = sub.add_parser('hook'); hook.add_argument('agent', choices=AGENTS)
    sub.add_parser('sync').add_argument('snapshot')
    for name in ['is-root','shell-start','shell-prompt']:
        sub.add_parser(name).add_argument('--shell-pid', type=int, required=True)
    args = parser.parse_args()
    store = Store(args.home)
    if args.action == 'hook':
        try:
            payload = json.loads(sys.stdin.buffer.read(1024*1024))
            if isinstance(payload, dict): capture(store, args.agent, payload)
        except (OSError, ValueError, KeyError, TypeError):
            pass
        if args.agent == 'agy': print('{}')
        return
    try:
        core = Core()
        if args.action == 'is-root':
            sys.exit(0 if store.enabled() and root_terminal(core, args.shell_pid) else 1)
        elif args.action == 'shell-start': shell_start(store, core, args.shell_pid)
        elif args.action == 'shell-prompt': shell_prompt(store, core, args.shell_pid)
        else: print(json.dumps(sync(store, core, json.loads(args.snapshot)), ensure_ascii=False))
    except (OSError, ValueError, KeyError, TypeError) as error:
        if args.action == 'sync': print(json.dumps({'enabled':True,'records':[],'error':str(error)}))
        elif args.action == 'is-root': sys.exit(1)
        # Shell startup and hooks must never break the user's terminal on failure.


if __name__ == '__main__':
    main()
