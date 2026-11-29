"""Requires hc; uses only a unique temporary core and fake CLI, never a model."""
import importlib.util,json,os,subprocess,time,tempfile,sys,shlex
from pathlib import Path
REPO=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('resume',REPO/'runtime/resume.py');r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
temporary=tempfile.TemporaryDirectory(prefix='herdr-warp-test-');root=Path(temporary.name);print('Isolated recovery test',flush=True)
env=dict(os.environ,HOME=str(root/'user'),XDG_CONFIG_HOME=str(root/'config'),XDG_DATA_HOME=str(root/'data'),XDG_STATE_HOME=str(root/'state'),XDG_CACHE_HOME=str(root/'cache'),XDG_RUNTIME_DIR=str(root/'run'),HC_SESSION='herdr-warp-test-recovery',HC_SOCKET=str(root/'core.sock'))
for key in ['HC_TERMINAL_ID','HC_TERMINAL_SOCKET','CODEX_THREAD_ID']:env.pop(key,None)
for key in ['HOME','XDG_CONFIG_HOME','XDG_DATA_HOME','XDG_STATE_HOME','XDG_CACHE_HOME','XDG_RUNTIME_DIR']:Path(env[key]).mkdir(parents=True,mode=0o700)
app=root/'app';store=r.Store(app);r.atomic_json(store.config,{'enabled':True})
rc=root/'test.bashrc';rc.write_text('PS1="test> "\npython3 '+shlex.quote(str(root/'driver.py'))+' "$$"\n')
config=Path(env['XDG_CONFIG_HOME'])/'herdr-core/config.toml';config.parent.mkdir();config.write_text('notes = false\nshell = '+json.dumps(['bash','--noprofile','--rcfile',str(rc),'-i'])+'\n')
bin=root/'bin';bin.mkdir();fake=bin/'claude';result=root/'resumed.json'
fake.write_text('#!/usr/bin/env python3\nimport sys,os,json,time,subprocess\nfrom pathlib import Path\nif "--resume" in sys.argv:\n Path('+repr(str(result))+').write_text(json.dumps({"argv":sys.argv[1:],"tty":os.isatty(0)}))\nelse:\n time.sleep(.7)\n subprocess.run(["python3",'+repr(str(REPO/'runtime/resume.py'))+',"--home",'+repr(str(app))+',"hook","claude"],input=json.dumps({"session_id":"test-conversation"}).encode())\n time.sleep(120)\n')
fake.chmod(0o755);env['PATH']=str(bin)+':'+env['PATH']
(root/'driver.py').write_text('import importlib.util,os,sys,time\nfrom pathlib import Path\ns=importlib.util.spec_from_file_location("r",'+repr(str(REPO/'runtime/resume.py'))+');r=importlib.util.module_from_spec(s);s.loader.exec_module(r)\nr.boot_info=lambda:("simulated-new-boot",int(time.time()*1000))\nr.shutting_down=lambda:False\nr.shell_start(r.Store(Path('+repr(str(app))+')),r.Core(),int(sys.argv[1]))\n')
def hc(*args):
 assert env['HC_SESSION']=='herdr-warp-test-recovery' and str(root) in env['HC_SOCKET']
 value=subprocess.run(['hc',*args],env=env,capture_output=True,text=True,timeout=15)
 if value.returncode:raise RuntimeError(value.stderr)
 return json.loads(value.stdout) if value.stdout.strip() else None
started=False
try:
 hc('server','start');started=True
 value=hc('run','--bg','--keep','--no-parent','--cwd',str(root),'--',str(fake));address=value['address'];print('test terminal:',address,flush=True)
 for _ in range(40):
  if store.path.exists():break
  time.sleep(.1)
 assert store.path.exists(),'Real SessionStart hook was not captured'
 records=json.loads(store.path.read_text())['records'];record=next(iter(records.values()));assert record['session_id']=='test-conversation'
 print('Real foreground hook capture: OK',flush=True)
 before=hc('get',address)
 hc('server','stop');started=False
 hc('server','start');started=True
 for _ in range(50):
  if result.exists():break
  time.sleep(.1)
 after=hc('get',address)
 print('created_ms preserved:',before['created_ms']==after['created_ms'],flush=True)
 if not result.exists():
  print('metadata:',store.path.read_text());print('screen:',hc('read',address,'--lines','20'));raise AssertionError('resume did not run')
 value=json.loads(result.read_text());assert value=={'argv':['--resume','test-conversation'],'tty':True},value
 print('Kept terminal restore on actual TTY, exact resume arguments, simulated boot: OK',flush=True)
finally:
 if started:hc('server','stop')
 temporary.cleanup()
