"""Opt-in local Bash and silent CLI hooks. Only owned entries are merged."""
import json
import os
from pathlib import Path
import selectors
import shlex
import shutil
import subprocess
import tempfile
import time

BEGIN = '# >>> herdr-warp session recovery >>>'
END = '# <<< herdr-warp session recovery <<<'


def require_supported_core(metadata):
    import re
    if not shutil.which('hc'): raise ValueError('--resume requires herdr-core (hc)')
    result = subprocess.run(['hc','--version'],capture_output=True,text=True,check=True)
    match = re.search(r'\b(\d+)\.(\d+)\.(\d+)\b',result.stdout)
    minimum = tuple(map(int,metadata['minimum_core_version'].split('.')))
    if not match or tuple(map(int,match.groups())) < minimum:
        raise ValueError('--resume requires Core '+metadata['minimum_core_version']+' or later')


def command(home, agent):
    return ' '.join(shlex.quote(str(s)) for s in ['python3', Path(home)/'integrations/resume.py', '--home', home, 'hook', agent])


def shell_block(home):
    helper = shlex.quote(str(Path(home)/'integrations/resume.py'))
    app = shlex.quote(str(home))
    call = f'python3 {helper} --home {app}'
    return f'''{BEGIN}
# Only new interactive root Bash terminals owned by Herdr. Other terminals are unchanged.
if [[ $- == *i* && -n ${{HC_TERMINAL_ID:-}} && -z ${{__herdr_warp_root:-}} ]] && {call} is-root --shell-pid "$$" 2>/dev/null; then
    __herdr_warp_root=1
    __herdr_warp_prompt() {{ {call} shell-prompt --shell-pid "$$" 2>/dev/null; }}
    if declare -F blehook >/dev/null; then
        blehook PRECMD+=__herdr_warp_prompt
    elif declare -p PROMPT_COMMAND 2>/dev/null | command grep -q 'declare -a'; then
        PROMPT_COMMAND+=(__herdr_warp_prompt)
    else
        PROMPT_COMMAND=("${{PROMPT_COMMAND:-}}" __herdr_warp_prompt)
    fi
    # The core requires a terminal-local Codex process for reliable session identity.
    if ! declare -F codex >/dev/null && ! alias codex >/dev/null 2>&1; then
        codex() {{
            local __herdr_warp_arg
            for __herdr_warp_arg in "$@"; do
                if [[ $__herdr_warp_arg == --no-daemon ]]; then command codex "$@"; return; fi
            done
            command codex --no-daemon "$@"
        }}
    fi
    {call} shell-start --shell-pid "$$"
fi
{END}
'''


def merge_shell(text, block):
    if text.count(BEGIN) != text.count(END) or text.count(BEGIN) > 1:
        raise ValueError('Invalid managed .bashrc block; leaving it untouched')
    if BEGIN in text:
        a, b = text.index(BEGIN), text.index(END)+len(END)
        if a > b: raise ValueError('Invalid managed .bashrc block')
        return text[:a]+block.rstrip('\n')+text[b:]
    return text+('' if not text or text.endswith('\n') else '\n')+'\n'+block


def load(path):
    value = json.loads(path.read_text()) if path.exists() else {}
    if not isinstance(value, dict): raise ValueError(f'Expected JSON object: {path}')
    return value


def prepare(home, user_home):
    home, user_home = Path(home), Path(user_home)
    if os.name != 'posix' or not Path('/proc/sys/kernel/random/boot_id').exists():
        raise ValueError('--resume currently requires Linux and interactive Bash')
    changes = {}
    for agent, path in [('claude', user_home/'.claude/settings.json'), ('codex', user_home/'.codex/hooks.json')]:
        value = load(path); hooks = value.setdefault('hooks', {})
        if not isinstance(hooks, dict): raise ValueError(f'Invalid hooks: {path}')
        own = command(home, agent)
        for event in ['SessionStart', 'Stop']:
            entries = hooks.setdefault(event, [])
            if not isinstance(entries, list): raise ValueError(f'Invalid event: {event}')
            # The unique command is the ownership boundary; preserve all other handlers.
            entries[:] = [entry for entry in entries if not (isinstance(entry, dict) and entry.get('hooks') == [{'type':'command','command':own}])]
            entries.append({'hooks':[{'type':'command','command':own}]})
        changes[path] = json.dumps(value, ensure_ascii=False, indent=2)+'\n'
    path = user_home/'.gemini/config/hooks.json'; value = load(path)
    value['herdr-warp-resume'] = {event:[{'type':'command','command':command(home, 'agy')}] for event in ['SessionStart', 'Stop']}
    changes[path] = json.dumps(value, ensure_ascii=False, indent=2)+'\n'
    bash = user_home/'.bashrc'
    changes[bash] = merge_shell(bash.read_text() if bash.exists() else '', shell_block(home))
    config = home/'data/warp-resume/config.json'
    changes[config] = json.dumps({'enabled':True}, indent=2)+'\n'
    # Validate every destination before backing up or changing any of them.
    for path in [*changes, user_home/'.codex/config.toml']:
        if any(p.is_symlink() for p in [path, *path.parents]): raise ValueError(f'Symlink destination rejected: {path}')
        if path.exists() and not path.is_file(): raise ValueError(f'Invalid destination: {path}')
    return changes


class CodexRPC:
    """Use the official app-server configuration API; no conversations or model calls."""
    def __init__(self, user_home):
        self.process = subprocess.Popen(['codex','app-server','--listen','stdio://'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env=dict(os.environ, CODEX_HOME=str(Path(user_home)/'.codex')), bufsize=0)
        self.counter = 0; self.buffer = b''
        self.selector = selectors.DefaultSelector(); self.selector.register(self.process.stdout, selectors.EVENT_READ)
        self.call('initialize', {'clientInfo':{'name':'herdr-warp','version':'3'},'capabilities':{'experimentalApi':True}})
    def call(self, method, params):
        self.counter += 1; identity = self.counter
        self.process.stdin.write((json.dumps({'id':identity,'method':method,'params':params})+'\n').encode()); self.process.stdin.flush()
        deadline = time.monotonic()+20
        while time.monotonic() < deadline:
            if b'\n' not in self.buffer:
                if not self.selector.select(max(0, deadline-time.monotonic())): break
                chunk = os.read(self.process.stdout.fileno(), 65536)
                if not chunk: raise ValueError('Codex configuration API closed')
                self.buffer += chunk
                continue
            raw, self.buffer = self.buffer.split(b'\n',1); value=json.loads(raw)
            if value.get('id') != identity: continue
            if 'error' in value: raise ValueError(str(value['error']))
            return value['result']
        raise ValueError('Codex configuration API timed out')
    def close(self):
        self.selector.close(); self.process.stdin.close()
        try: self.process.wait(timeout=2)
        except subprocess.TimeoutExpired:
            self.process.kill(); self.process.wait(timeout=2)


def trust_codex(home, user_home):
    if not shutil.which('codex'): return 'Codex absent: hooks installed, trust pending until Codex is installed'
    client = CodexRPC(user_home)
    try:
        expected = command(home, 'codex'); path = str(Path(user_home)/'.codex/hooks.json')
        entries = client.call('hooks/list', {'cwds':[str(user_home)]})['data']
        ours = [hook for entry in entries for hook in entry['hooks'] if hook.get('sourcePath') == path and hook.get('command') == expected and hook.get('eventName') in ['sessionStart','stop']]
        if {hook['eventName'] for hook in ours} != {'sessionStart','stop'}: raise ValueError('Codex did not load the two owned hooks; no trust settings changed')
        for hook in ours:
            key = 'hooks.state.'+json.dumps(hook['key'])+'.trusted_hash'
            client.call('config/value/write', {'keyPath':key,'mergeStrategy':'replace','value':hook['currentHash']})
        return 'Codex: exact owned hook definitions trusted using the official configuration API'
    finally: client.close()


def apply_resume(changes, home, user_home, backup):
    backup = Path(backup)/'resume'; backup.mkdir(mode=0o700)
    manifest=[]
    for i, path in enumerate([*changes, Path(user_home)/'.codex/config.toml']):
        saved = None
        if path.exists():
            saved = str(i); shutil.copy2(path, backup/saved); (backup/saved).chmod(0o600)
        manifest.append({'path':str(path),'previous':saved})
    (backup/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    try:
        for path, text in changes.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            mode = path.stat().st_mode & 0o777 if path.exists() else 0o600
            with tempfile.NamedTemporaryFile(dir=path.parent,mode='w',encoding='utf-8',delete=False) as temporary:
                temporary.write(text); temp=Path(temporary.name)
            temp.chmod(mode); temp.replace(path)
        (Path(home)/'data/warp-resume').chmod(0o700)
        print(trust_codex(home, user_home))
    except Exception:
        # Restore only these files if configuration/trust fails; keep the backup for review.
        for item in manifest:
            target=Path(item['path'])
            if item['previous'] is None:
                target.unlink(missing_ok=True)
            else:
                shutil.copy2(backup/item['previous'],target)
        raise
    print('Recovery configured. Existing CLIs are untouched; Bash startup applies to new terminals.')
