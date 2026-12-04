"""A stale manifest or README must block preparation of a public release."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
import hashlib

spec=importlib.util.spec_from_file_location('delivery_gate',Path(__file__).resolve().parents[1]/'packaging/verify_delivery.py')
gate=importlib.util.module_from_spec(spec);spec.loader.exec_module(gate)


class DeliveryGateTests(unittest.TestCase):
    def setUp(self):
        temporary=tempfile.TemporaryDirectory();self.addCleanup(temporary.cleanup);self.root=Path(temporary.name)
        (self.root/'downloads').mkdir();(self.root/'gametime/browser_extension').mkdir(parents=True)
        content=b'MZ verified fixture';digest=hashlib.sha256(content).hexdigest()
        (self.root/'downloads/GameTimeMonitor-Setup.exe').write_bytes(content)
        (self.root/'downloads/GameTimeMonitor-Setup.exe.sha256').write_text(digest+'  GameTimeMonitor-Setup.exe\n')
        (self.root/'downloads/latest.json').write_text(json.dumps(dict(version='2.50.5',installer_url=gate.DOWNLOAD_URL,sha256=digest,size=len(content),schema=1)))
        for name in ('README.md','README.hu.md'):(self.root/name).write_text('# Keep Improving — 2.50.5\n\n[Download]('+gate.DOWNLOAD_URL+')\n',encoding='utf-8')
        (self.root/'gametime/browser_extension/manifest.json').write_text('{"version":"2.50.5"}')

    def test_matching_publication_passes(self):self.assertEqual(gate.verify(self.root,'2.50.5').version,'2.50.5')
    def test_unpublished_local_version_fails(self):
        with self.assertRaisesRegex(AssertionError,'versions differ'):gate.verify(self.root,'2.50.6')
    def test_wrong_installer_fails(self):
        (self.root/'downloads/GameTimeMonitor-Setup.exe').write_bytes(b'MZ changed')
        with self.assertRaisesRegex(AssertionError,'Installer differs'):gate.verify(self.root,'2.50.5')
    def test_stale_hungarian_readme_fails(self):
        (self.root/'README.hu.md').write_text('# Keep Improving — 2.49.1',encoding='utf-8')
        with self.assertRaisesRegex(AssertionError,'another version'):gate.verify(self.root,'2.50.5')


if __name__=='__main__':unittest.main()
