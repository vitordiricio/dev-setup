import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from configure_resume import prepare, merge_shell, shell_block, apply_resume, command, CodexRPC
spec=importlib.util.spec_from_file_location('resume',ROOT/'runtime/resume.py');r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)

class FakeCore:
    namespace='test-core'
    def __init__(self, terminal):self.terminal=terminal
    def get(self,address):return self.terminal

class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.home=Path(self.tmp.name);self.store=r.Store(self.home)
        r.atomic_json(self.store.config,{'enabled':True})
        self.terminal={'address':'t1','created_ms':1,'pid':os.getpid(),'parent':None,'state':'live','cwd':str(Path.cwd()),'foreground':{'pid':os.getpid(),'name':'claude','cwd':str(Path.cwd())}}
        self.core=FakeCore(self.terminal)
        with patch.object(r,'boot_info',return_value=('old',0)):
            self.assertTrue(r.register(self.store,self.core,self.terminal,'claude','test-session'))
    def state(self):return json.loads(self.store.path.read_text())['records']['test-core:t1']
    def test_resume_exact_arguments_once_on_new_boot(self):
        calls=[]
        def run(argv,**kwargs):calls.append((argv,kwargs));return subprocess.CompletedProcess(argv,0)
        with patch.dict(os.environ,{'HC_TERMINAL_ID':'t1'}), patch.object(r,'boot_info',return_value=('new',100)),patch.object(r,'shutting_down',return_value=False):
            self.assertTrue(r.shell_start(self.store,self.core,os.getpid(),runner=run))
            self.assertFalse(r.shell_start(self.store,self.core,os.getpid(),runner=run))
        self.assertEqual(calls[0][0],['claude','--resume','test-session']);self.assertEqual(len(calls),1)
        self.assertFalse(self.state()['active'])
        self.assertEqual(self.store.path.stat().st_mode & 0o777,0o600)
    def test_same_boot_closed_wrong_terminal_and_cwd_never_resume(self):
        self.assertIsNone(r.claim(self.store,self.core,self.terminal,'old',100))
        changed=dict(self.terminal,created_ms=2)
        self.assertIsNone(r.claim(self.store,self.core,changed,'new',100))
        with patch.object(r.Path,'cwd',return_value=Path('/different')):
            self.assertIsNone(r.claim(self.store,self.core,self.terminal,'new',100))
        with patch.dict(os.environ,{'HC_TERMINAL_ID':'t1'}),patch.object(r,'shutting_down',return_value=False):r.shell_prompt(self.store,self.core,os.getpid())
        self.assertIsNone(r.claim(self.store,self.core,self.terminal,'new',100))
    def test_duplicate_conversation_and_failed_launch_do_not_loop(self):
        with self.store.locked() as state:state['records']['test-core:t2']=dict(self.state(),terminal='t2')
        self.assertIsNotNone(r.claim(self.store,self.core,self.terminal,'new',100))
        self.assertIsNone(r.claim(self.store,self.core,dict(self.terminal,address='t2'),'new',100))
    def test_disabled_corrupt_and_foreign_hooks_fail_closed(self):
        self.store.path.write_text('[]')
        with self.assertRaises(ValueError),self.store.locked():pass
        r.atomic_json(self.store.config,{'enabled':False})
        self.assertFalse(r.capture(self.store,'claude',{'session_id':'abc'},self.core))
        r.atomic_json(self.store.config,{'enabled':True})
        with patch.dict(os.environ,{'HC_TERMINAL_ID':'t1'}):
            self.assertFalse(r.capture(self.store,'claude',{'session_id':'abc','agent_id':'child'},self.core))
    def test_capture_rejects_shared_daemon_and_no_shell_injection(self):
        self.terminal['foreground']['pid']=-1
        with patch.dict(os.environ,{'HC_TERMINAL_ID':'t1'}):self.assertFalse(r.capture(self.store,'claude',{'session_id':'abc'},self.core))
        for identity in ['$(touch bad)','a;ls','../x','x\ny','--flag']:
            with self.assertRaises(ValueError):r.resume_argv('claude',identity)
        self.assertEqual(r.resume_argv('codex','thread-id'),['codex','--no-daemon','resume','thread-id'])
        self.assertEqual(r.resume_argv('agy','conversation-id'),['agy','--conversation','conversation-id'])
    def test_legacy_display_requires_exact_live_helper_and_resume_process(self):
        record=self.state();self.terminal['foreground']={'pid':os.getpid(),'name':'bash'}
        root=os.getpid();helper=100001;child=100002
        processes={helper:{'pid':helper,'parent':root,'argv':['python3',str(self.home/'integrations/resume.py'),'--home',str(self.home),'shell-start','--shell-pid',str(root)],'group':root},child:{'pid':child,'parent':helper,'argv':['claude','--resume','test-session'],'group':root,'foreground_group':root,'started':10}}
        def children(pid):return {root:[helper],helper:[child]}.get(pid,[])
        with patch.object(r,'children_of',side_effect=children),patch.object(r,'process_info',side_effect=lambda pid:processes.get(pid)):
            self.assertEqual(r.legacy_identity(self.store,self.core,self.terminal,record),{'agent':'claude','pid':child,'started':10})
            processes[child]['argv']=['claude','--resume','different-session']
            self.assertIsNone(r.legacy_identity(self.store,self.core,self.terminal,record))
            processes[child]['argv']=['bash']
            self.assertIsNone(r.legacy_identity(self.store,self.core,self.terminal,record))
            del processes[child]
            self.assertIsNone(r.legacy_identity(self.store,self.core,self.terminal,record))
        self.assertIsNone(r.legacy_identity(self.store,self.core,self.terminal,dict(record,active=False)))

    def test_failed_launch_has_one_attempt_and_returns_to_shell(self):
        with patch.dict(os.environ,{'HC_TERMINAL_ID':'t1'}),patch.object(r,'boot_info',return_value=('new',100)),patch.object(r,'shutting_down',return_value=False):
            def fail(*args,**kwargs):raise FileNotFoundError('missing CLI')
            self.assertTrue(r.shell_start(self.store,self.core,os.getpid(),runner=fail))
            self.assertFalse(r.shell_start(self.store,self.core,os.getpid(),runner=fail))
        self.assertEqual(self.state()['status'],'launch-error')
        self.assertFalse(self.state()['active'])

    def test_shutdown_preserves_active_record(self):
        with patch.object(r,'shutting_down',return_value=True):
            r.shell_prompt(self.store,self.core,os.getpid())
            self.assertEqual(r.sync(self.store,self.core,[])['records'],[])
        self.assertTrue(self.state()['active'])
    def test_hooks_are_silent_and_unsupported_terminal_is_ignored(self):
        for agent,expected in [('claude',''),('codex',''),('agy','{}\n')]:
            result=subprocess.run([sys.executable,str(ROOT/'runtime/resume.py'),'--home',str(self.home),'hook',agent],input=json.dumps({'session_id':'example','conversationId':'example','prompt':'must not be stored'}),text=True,capture_output=True,env=dict(os.environ,HC_TERMINAL_ID='remote/t1'))
            self.assertEqual((result.returncode,result.stdout,result.stderr),(0,expected,''))
        self.assertNotIn('must not be stored',self.store.path.read_text())

class ConfigurationTests(unittest.TestCase):
    def test_merges_only_owned_hooks_and_bash_is_idempotent(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);home=root/'app';user=root/'user';user.mkdir()
            existing={'hooks':{'Stop':[{'hooks':[{'type':'command','command':'old-hook'}]}]},'permissions':{'defaultMode':'default'}}
            path=user/'.claude/settings.json';path.parent.mkdir();path.write_text(json.dumps(existing))
            changes=prepare(home,user);new=json.loads(changes[path]);self.assertEqual(new['permissions'],existing['permissions']);self.assertEqual(new['hooks']['Stop'][0],existing['hooks']['Stop'][0])
            for target,text in changes.items():target.parent.mkdir(parents=True,exist_ok=True);target.write_text(text)
            self.assertEqual(prepare(home,user),changes)
            bash=changes[user/'.bashrc'];subprocess.run(['bash','-n'],input=bash,text=True,check=True)
            self.assertIn('--no-daemon',bash)
            self.assertNotIn('dangerously',json.dumps(changes[path]))
    def test_bash_wrapper_preserves_args_and_adds_no_daemon_only_once(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);fake=root/'codex';fake.write_text('#!/bin/sh\nprintf "%s\\n" "$@"\n');fake.chmod(0o755)
            block=shell_block(root/'app')
            setup='python3() { return 0; }; HC_TERMINAL_ID=t1; PROMPT_COMMAND="true;";\n'
            script=setup+block+'\ncodex resume example\ncodex --no-daemon resume example\n'
            result=subprocess.run(['bash','--noprofile','--norc','-i'],input=script,text=True,capture_output=True,env=dict(os.environ,PATH=str(root)+':'+os.environ['PATH']))
            self.assertEqual(result.returncode,0)
            self.assertEqual(result.stdout.splitlines(),['--no-daemon','resume','example']*2)

    def test_trust_failure_restores_configs_and_keeps_backup(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);app=root/'app';user=root/'user';user.mkdir();backup=root/'backup';backup.mkdir()
            bash=user/'.bashrc';bash.write_text('original shell\n');config=user/'.codex/config.toml';config.parent.mkdir();config.write_text('model = "original"\n')
            changes=prepare(app,user)
            with patch('configure_resume.trust_codex',side_effect=ValueError('unsupported hook API')),self.assertRaises(ValueError):
                apply_resume(changes,app,user,backup)
            self.assertEqual(bash.read_text(),'original shell\n');self.assertEqual(config.read_text(),'model = "original"\n')
            self.assertFalse((user/'.claude/settings.json').exists());self.assertFalse((app/'data/warp-resume/config.json').exists())
            self.assertTrue((backup/'resume/manifest.json').exists())

    def test_malformed_shell_and_symlink_are_rejected(self):
        with self.assertRaises(ValueError):merge_shell('# >>> herdr-warp session recovery >>>','block')
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);user=root/'user';user.mkdir();(user/'.bashrc').symlink_to(root/'other')
            with self.assertRaises(ValueError):prepare(root/'app',user)

if __name__=='__main__':unittest.main()
