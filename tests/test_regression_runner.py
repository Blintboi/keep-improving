"""Regression orchestration must never turn a failed/stale run into a green gate."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('regression_runner', Path(__file__).resolve().parents[1] / 'scripts/check_regressions.py')
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)


class RegressionRunnerTests(unittest.TestCase):
    @unittest.skipUnless(os.name == 'nt', 'Windows desktop isolation')
    def test_private_desktop_includes_nested_interpreters_and_refuses_invalid_name(self):
        import uuid
        env = dict(os.environ, KI_TEST_DESKTOP='KeepImprovingTests-' + uuid.uuid4().hex,
                   PYTHONPATH=str(runner.ROOT / 'scripts/test_session') + os.pathsep + os.environ.get('PYTHONPATH', ''))
        probe = """import ctypes as c, os
from ctypes import wintypes as w
u = c.windll.user32
u.GetThreadDesktop.restype = w.HANDLE
handle = w.HANDLE(u.GetThreadDesktop(c.windll.kernel32.GetCurrentThreadId()))
name = c.create_unicode_buffer(256)
assert u.GetUserObjectInformationW(handle, 2, name, c.sizeof(name), c.byref(w.DWORD()))
assert name.value == os.environ['KI_TEST_DESKTOP']
assert not u.GetCursorPos(c.byref(w.POINT()))
"""
        outer = probe + '\nimport subprocess, sys\nsubprocess.run([sys.executable, "-c", ' + repr(probe) + '], check=True)'
        args = [sys.executable, '-B', '-c', outer]
        run = subprocess.run(args, env=env, capture_output=True, timeout=20, creationflags=subprocess.CREATE_NO_WINDOW)
        self.assertEqual(run.returncode, 0, run.stderr)
        env['KI_TEST_DESKTOP'] = 'Default'
        run = subprocess.run([sys.executable, '-c', 'print("unexpected execution")'], env=env,
                             capture_output=True, timeout=10, creationflags=subprocess.CREATE_NO_WINDOW)
        self.assertNotEqual(run.returncode, 0)
        self.assertNotIn(b'unexpected execution', run.stdout)
        self.assertIn(b'isolation failed', run.stderr)

    def test_timeout_reports_a_failed_stage(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            result = runner.run_stage('timeout', [sys.executable, '-c', 'import time; time.sleep(30)'],
                                      root, root, os.environ, timeout=1)
            self.assertFalse(result['passed'])
            self.assertIn('timed out', result['error'])

    def test_layout_edits_invalidate_the_verified_source(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            assets=root/'gametime'/'browser_extension'
            assets.mkdir(parents=True)
            for filename in ('panel.css','panel.html','check.svg'):
                path=assets/filename
                path.write_text('before')
                before=runner.source_fingerprint(root)
                path.write_text('after')
                self.assertNotEqual(before,runner.source_fingerprint(root),filename)

    def test_child_failure_and_missing_tool_are_failures(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            result = runner.run_stage('failure', [sys.executable, '-c', 'raise SystemExit(7)'], root, root, os.environ)
            self.assertFalse(result['passed']); self.assertEqual(result['exit_code'], 7)
            missing = runner.run_stage('missing', [str(root / 'no-such-tool.exe')], root, root, os.environ)
            self.assertFalse(missing['passed']); self.assertIn('error', missing)

    def report(self, stages_pass=True, changed=False):
        temporary = tempfile.TemporaryDirectory(); self.addCleanup(temporary.cleanup)
        root = Path(temporary.name); (root / 'tests').mkdir()
        (root / 'tests/test_new_feature.py').write_text('# Automatically discovered later test')
        (root / 'tests/new-feature.test.cjs').write_text('// Automatically discovered later test')
        calls = []
        def stage(name, command, *args):
            calls.append((name, command))
            failed = not stages_pass and name.startswith('desktop.')
            return dict(name=name, passed=not failed, exit_code=1 if failed else 0)
        with patch.object(runner, 'ROOT', root), patch.object(runner, 'run_stage', side_effect=stage), patch.object(runner, 'source_fingerprint', side_effect=['before', 'after' if changed else 'before']):
            code = runner.main(['--platform', 'desktop', '--report-dir', str(root / 'report')])
        return code, json.loads((root / 'report/summary.json').read_text('utf-8')), calls

    def test_failed_desktop_does_not_hide_browser_result_or_report_success(self):
        code, report, calls = self.report(stages_pass=False)
        self.assertEqual(code, 1); self.assertTrue(report['complete']); self.assertFalse(report['automated_passed'])
        self.assertEqual([name for name, _ in calls], ['diff', 'desktop.test_new_feature', 'browser'])
        self.assertTrue(any(str(arg).endswith('new-feature.test.cjs') for arg in calls[-1][1]))

    def test_changing_source_invalidates_otherwise_passing_checks(self):
        code, report, _ = self.report(changed=True)
        self.assertEqual(code, 1); self.assertFalse(report['source_unchanged']); self.assertFalse(report['automated_passed'])

    def test_passing_suite_still_identifies_manual_checks_separately(self):
        code, report, _ = self.report()
        self.assertEqual(code, 0); self.assertTrue(report['automated_passed'])
        self.assertIn('Not covered', report['manual_checks'])


if __name__ == '__main__':
    unittest.main()
