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

BRANDED_URL='https://github.com/Blintboi/keep-improving/raw/refs/heads/main/downloads/KeepImproving-Windows-Setup.exe'
INSTALLERS=(DOWNLOAD_URL,BRANDED_URL)

def verify_readme(name,text,version):
    lines=text.splitlines()[:5]
    assert lines and version in lines[0], name+' starts with another version'
    for url in INSTALLERS:
        assert ']('+url+')' in '\n'.join(lines), name+' has no direct link to '+url


def verify(root,version):
    record=Release.parse(json.loads((root/'downloads/latest.json').read_text('utf-8')))
    assert record.version==version, 'Source and public manifest versions differ'
    for url in INSTALLERS:
        installer=root/'downloads'/url.rsplit('/',1)[1]
        with installer.open('rb') as stream:digest=hashlib.file_digest(stream,'sha256').hexdigest()
        assert installer.stat().st_size==record.size and digest==record.sha256, 'Installer differs from manifest: '+installer.name
        checksum=installer.with_suffix('.exe.sha256').read_text('utf-8-sig').strip().split()
        assert checksum==[digest,installer.name], 'Stable installer checksum differs: '+installer.name
    for name in ('README.md','README.hu.md'):
        verify_readme(name,(root/name).read_text('utf-8'),version)
    extension=json.loads((root/'gametime/browser_extension/manifest.json').read_text('utf-8'))
    assert extension['version']==version, 'Extension and application versions differ'
    return record


def published(record):
    assert fetch_release()==record, 'Installed clients receive different public update metadata'
    for name in ('README.md','README.hu.md'):
        url=MANIFEST_URL.rsplit('/downloads/',1)[0]+'/'+name
        with urlopen(Request(url,headers={'User-Agent':'GameTimeMonitor/delivery-check'}),timeout=15) as response:
            beginning=b''.join(response.readline(8192) for _ in range(5)).decode('utf-8')
        verify_readme(name,beginning,record.version)
    from gametime.update_install import location
    for url in INSTALLERS:
        digest=hashlib.sha256();size=0
        with urlopen(Request(url,headers={'User-Agent':'GameTimeMonitor/delivery-check'}),timeout=30) as response:
            location(response.geturl())
            while chunk:=response.read(1024*1024):
                size+=len(chunk);assert size<=record.size, 'Published installer is too large';digest.update(chunk)
        assert size==record.size and digest.hexdigest()==record.sha256, 'Published installer differs: '+url


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--online',action='store_true');args=parser.parse_args()
    record=verify(ROOT,__version__)
    if args.online:published(record)
    print('Verified coherent '+('published' if args.online else 'prepared')+' Windows delivery '+record.version)
