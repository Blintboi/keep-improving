"""Verify one coherent public delivery. Run before push and again with --online.

This does not publish, install, or modify the profile. Local previews deliberately
fail the source/public version check until a public delivery has been prepared.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys
from urllib.request import Request, urlopen

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from gametime import __version__
from gametime.updates import Release, DOWNLOAD_URL, MANIFEST_URL, fetch_release


def verify(root,version):
    record=Release.parse(json.loads((root/'downloads/latest.json').read_text('utf-8')))
    assert record.version==version, 'Source and public manifest versions differ'
    installer=root/'downloads/GameTimeMonitor-Setup.exe'
    with installer.open('rb') as stream:digest=hashlib.file_digest(stream,'sha256').hexdigest()
    assert installer.stat().st_size==record.size and digest==record.sha256, 'Installer differs from manifest'
    checksum=(root/'downloads/GameTimeMonitor-Setup.exe.sha256').read_text('utf-8-sig').strip().split()
    assert checksum==[digest,'GameTimeMonitor-Setup.exe'], 'Stable installer checksum differs'
    for name in ('README.md','README.hu.md'):
        beginning='\n'.join((root/name).read_text('utf-8').splitlines()[:5])
        assert version in beginning.splitlines()[0], name+' starts with another version'
        assert ']('+DOWNLOAD_URL+')' in beginning, name+' has no direct stable installer link at the top'
    extension=json.loads((root/'gametime/browser_extension/manifest.json').read_text('utf-8'))
    assert extension['version']==version, 'Extension and application versions differ'
    return record


def published(record):
    assert fetch_release()==record, 'Installed clients receive different public update metadata'
    for name in ('README.md','README.hu.md'):
        url=MANIFEST_URL.rsplit('/downloads/',1)[0]+'/'+name
        with urlopen(Request(url,headers={'User-Agent':'GameTimeMonitor/delivery-check'}),timeout=15) as response:
            beginning=response.read(8192).decode('utf-8')
        assert record.version in beginning.splitlines()[0] and ']('+DOWNLOAD_URL+')' in '\n'.join(beginning.splitlines()[:5]), 'Published README differs'
    from gametime.update_install import location
    digest=hashlib.sha256();size=0
    with urlopen(Request(DOWNLOAD_URL,headers={'User-Agent':'GameTimeMonitor/delivery-check'}),timeout=30) as response:
        location(response.geturl())
        while chunk:=response.read(1024*1024):
            size+=len(chunk);assert size<=record.size, 'Published installer is too large';digest.update(chunk)
    assert size==record.size and digest.hexdigest()==record.sha256, 'Published installer differs'


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--online',action='store_true');args=parser.parse_args()
    record=verify(ROOT,__version__)
    if args.online:published(record)
    print('Verified coherent '+('published' if args.online else 'prepared')+' Windows delivery '+record.version)
