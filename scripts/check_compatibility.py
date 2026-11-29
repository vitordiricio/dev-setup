#!/usr/bin/env python3
"""Build without network; verify native runtime and public API imports when available."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from install import build, load_json, require_supported_app, ROOT


def check_api(contract):
    exported = set(re.findall(r'export\s+(?:declare\s+)?(?:function|const|class|type|interface|enum)\s+(\w+)', contract))
    used = set()
    for path in [*(ROOT/'mods').rglob('*.js'), *(ROOT/'lib').glob('*.js')]:
        for names in re.findall(r'import\s*\{([^}]+)\}\s*from\s*[\'"]herdr[\'"]', path.read_text()):
            used.update(name.strip().split(' as ')[0] for name in names.split(',') if name.strip())
    if missing := used-exported: raise ValueError('Herdr API missing: '+', '.join(sorted(missing)))
    print(f'Public API contract: {len(used)} imported symbols present')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--native',action='store_true',help='Require installed herdr-app and run every native mod check')
    parser.add_argument('--api',type=Path,help='Validate named herdr imports against an official herdr.d.ts')
    args=parser.parse_args()
    if args.api: check_api(args.api.read_text())
    with tempfile.TemporaryDirectory(prefix='herdr-warp-check-') as directory:
        output=Path(directory)/'app'; build(output)
        layout=load_json(output/'layouts/warp-gruvbox.json')
        refs=[]
        def walk(value):
            if isinstance(value,dict):
                if 'mod' in value: refs.append(value['mod'])
                for child in value.values():walk(child)
            elif isinstance(value,list):
                for child in value:walk(child)
        walk(layout)
        native={'files','changes','pane','workspace-status'}
        for name in refs:
            if name not in native and not (output/'mods'/name/'main.js').exists(): raise ValueError('Missing module: '+name)
        # All local helper imports resolve inside their own mod, as Herdr requires.
        for mod in (output/'mods').iterdir():
            for file in mod.glob('*.js'):
                for relative in re.findall(r'from\s*[\'"](\./[^\'"]+)[\'"]',file.read_text()):
                    if not (file.parent/relative).is_file(): raise ValueError('Missing helper: '+relative)
        print('Offline build and native component references: OK')
        if args.native:
            require_supported_app(load_json(ROOT/'compatibility.json'))
            environment=dict(os.environ,HERDR_APP_HOME=str(output))
            for mod in sorted((output/'mods').iterdir()):
                subprocess.run(['herdr-app','check',str(mod)],env=environment,check=True,timeout=40)


if __name__=='__main__': main()
