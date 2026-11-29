#!/usr/bin/env python3
"""Fetch the official Linux artifact with manifest SHA256; CI only, no installation."""
import hashlib
import json
from pathlib import Path
import sys
import tarfile
import subprocess

def fetch(url, limit=200*1024*1024):
    # Use curl, as the official installer does (the CDN rejects urllib clients).
    return subprocess.run(["curl","--fail","--location","--silent","--show-error","--proto","=https","--proto-redir","=https","--max-time","90","--max-filesize",str(limit),url],capture_output=True,check=True).stdout
ROOT=Path(__file__).resolve().parent.parent
mode,destination=sys.argv[1:3]
product=sys.argv[3] if len(sys.argv)>3 else "app"
if product not in ["app","core"]: raise ValueError("Unknown product")
if mode=='baseline':
    target=json.loads((ROOT/'compatibility.json').read_text())['baseline_linux_x86_64' if product=='app' else 'baseline_core_linux_x86_64']
else:
    manifest=json.loads(fetch(f'https://releases.herdr.dev/{product}/latest.json',1024*1024))
    print('Latest Herdr App:',manifest['version']);target=manifest['targets']['linux-x86_64']
if not target['url'].startswith(f'https://releases.herdr.dev/{product}/'): raise ValueError('Unexpected release origin')
payload=fetch(target['url'])
if len(payload)>200*1024*1024 or hashlib.sha256(payload).hexdigest()!=target['sha256']: raise ValueError('Artifact checksum mismatch')
root=Path(destination);root.mkdir(parents=True,exist_ok=True)
archive=root/'app.tar.gz';archive.write_bytes(payload)
with tarfile.open(archive) as source: source.extractall(root,filter='data')
if product=='core' and not (root/'hc').exists():
    if not (root/'herdr-core').is_file(): raise ValueError('Core executable missing')
    (root/'hc').symlink_to('herdr-core')
print('Verified artifact:',root)
