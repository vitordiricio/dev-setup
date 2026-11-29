#!/usr/bin/env python3
"""Fetch the official Linux artifact with manifest SHA256; CI only, no installation."""
import hashlib
import json
from pathlib import Path
import sys
import tarfile
from urllib.request import urlopen
ROOT=Path(__file__).resolve().parent.parent
mode,destination=sys.argv[1:3]
product=sys.argv[3] if len(sys.argv)>3 else "app"
if product not in ["app","core"]: raise ValueError("Unknown product")
if mode=='baseline':
    target=json.loads((ROOT/'compatibility.json').read_text())['baseline_linux_x86_64' if product=='app' else 'baseline_core_linux_x86_64']
else:
    with urlopen(f'https://releases.herdr.dev/{product}/latest.json',timeout=30) as response: manifest=json.load(response)
    print('Latest Herdr App:',manifest['version']);target=manifest['targets']['linux-x86_64']
if not target['url'].startswith(f'https://releases.herdr.dev/{product}/'): raise ValueError('Unexpected release origin')
with urlopen(target['url'],timeout=60) as response: payload=response.read(200*1024*1024+1)
if len(payload)>200*1024*1024 or hashlib.sha256(payload).hexdigest()!=target['sha256']: raise ValueError('Artifact checksum mismatch')
root=Path(destination);root.mkdir(parents=True,exist_ok=True)
archive=root/'app.tar.gz';archive.write_bytes(payload)
with tarfile.open(archive) as source: source.extractall(root,filter='data')
print('Verified artifact:',root)
