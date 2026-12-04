"""Sequential, isolated regression checks. Never installs, publishes or edits a profile."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import uuid
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
CORE = (
    'test_core', 'test_budget_edit_runtime', 'test_budget_edit_ui',
    'test_budget_drafts', 'test_quality_regressions', 'test_editor_performance',
    'test_restriction_steps', 'test_target_actions', 'test_focus',
    'test_activity_sessions', 'test_device_sharing', 'test_phone_budgets',
    'test_phone_budgets_ui', 'test_statistics_sync', 'test_companion_sync',
    'test_preferences_sync', 'test_todos', 'test_todos_ui',
    'test_countdown_scope', 'test_updates', 'test_update_install', 'test_delivery_gate',
)
SOURCE_DIRS = ('gametime', 'android/app/src', 'tests', 'packaging', 'scripts')
SOURCE_EXTENSIONS = {'.py', '.java', '.js', '.cjs', '.json', '.xml', '.css', '.html', '.svg', '.cs', '.ps1', '.gradle'}


def source_fingerprint(root):
    files = [root / 'main.py', root / 'check.ps1', root / 'android/app/build.gradle']
    for folder in SOURCE_DIRS:
        files.extend(p for p in (root / folder).rglob('*')
                     if p.is_file() and p.suffix in SOURCE_EXTENSIONS and '__pycache__' not in p.parts)
    digest = hashlib.sha256()
    for path in sorted(set(files)):
        if path.is_file():
            digest.update(path.relative_to(root).as_posix().encode('utf-8') + b'\0')
            digest.update(hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def run_stage(name, command, root, directory, env, timeout=3600):
    log = directory / (name + '.log')
    result = dict(name=name, command=[str(arg) for arg in command], log=str(log), passed=False)
    started = time.monotonic()
    print('Checking ' + name + '...', flush=True)
    try:
        flags = (subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS) if os.name == 'nt' else 0
        with log.open('w', encoding='utf-8') as output, subprocess.Popen(
                command, cwd=root, env=env, stdout=output, stderr=subprocess.STDOUT, creationflags=flags) as process:
            try:
                process.wait(timeout)
            except (subprocess.TimeoutExpired, KeyboardInterrupt):
                if os.name == 'nt':
                    # Include the venv redirector and any private-desktop child.
                    subprocess.run(['taskkill', '/PID', str(process.pid), '/T', '/F'], creationflags=flags,
                                   stdout=output, stderr=subprocess.STDOUT)
                process.kill()
                raise
        result['exit_code'] = process.returncode
        result['passed'] = process.returncode == 0
    except (OSError, subprocess.TimeoutExpired) as error:
        result['error'] = str(error)
    result['seconds'] = round(time.monotonic() - started, 2)
    text = log.read_text('utf-8', errors='replace') if log.exists() else ''
    count = re.search(r'Ran (\d+) tests? in ', text)
    if count:
        result['tests'] = int(count.group(1))
        skipped = re.search(r'OK \(skipped=(\d+)\)', text)
        result['skipped'] = int(skipped.group(1)) if skipped else 0
    for key in ('tests', 'pass', 'fail', 'skipped'):
        found = re.search(r'^# ' + key + r' (\d+)\s*$', text, re.M)
        if found:
            result[key] = int(found.group(1))
    print(name + ': ' + ('PASS' if result['passed'] else 'FAIL') + ' — ' + str(log), flush=True)
    return result


def android_environment(root, env):
    env = dict(env)
    dev = Path(env.get('LOCALAPPDATA', str(root / 'build'))) / 'KeepImprovingDev'
    build = Path(env.get('KI_ANDROID_BUILD_ROOT', str(dev / 'android-build')))
    env['KI_ANDROID_BUILD_ROOT'] = str(build)
    readonly_cache = Path.home() / '.gradle/caches'
    if readonly_cache.is_dir():
        env['GRADLE_RO_DEP_CACHE'] = str(readonly_cache)
    project = dev / 'android-project'
    if not project.exists():
        project = root / 'android'
    elif project.resolve() != (root / 'android').resolve():
        raise ValueError('Android build junction belongs to a different checkout.')
    wrapper = root / 'android' / ('gradlew.bat' if os.name == 'nt' else 'gradlew')
    command = [str(wrapper), '-g', str(dev / 'gradle'), '-p', str(project),
               '--no-problems-report', '--max-workers=1', ':app:testPreviewUnitTest', ':app:lintPreview']
    return env, build, command


def save_report(path, report):
    path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--core', action='store_true', help='Shorter cross-feature suite for intermediate edits; final checks default to full discovery.')
    parser.add_argument('--platform', choices=('desktop', 'android', 'all'), default='all')
    parser.add_argument('--report-dir', type=Path)
    args = parser.parse_args(argv)
    label = datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S') + '-' + uuid.uuid4().hex[:6]
    directory = (args.report_dir or ROOT / 'test-reports/regressions' / label).resolve()
    directory.mkdir(parents=True, exist_ok=False)
    path = directory / 'summary.json'
    report = dict(started=datetime.now(timezone.utc).isoformat(), scope='core' if args.core else 'full',
                  platform=args.platform, source_sha256=source_fingerprint(ROOT), stages=[],
                  automated_passed=False, complete=False,
                  manual_checks='Not covered: actual installed UI/device behavior, launcher widget after upgrade, installer/profile preservation and public delivery. Follow AGENTS.md.')
    env = dict(os.environ, PYTHONUTF8='1', PYTHONDONTWRITEBYTECODE='1', PYTHONPATH=str(ROOT / 'tests') + os.pathsep + str(ROOT))
    # Retain the native Qt backend. Windows test windows live on a private desktop.
    env.pop('QT_QPA_PLATFORM', None)
    save_report(path, report)

    def check(name, command, environment=env, timeout=3600):
        result = run_stage(name, command, ROOT, directory, environment, timeout)
        report['stages'].append(result)
        save_report(path, report)
        return result

    check('diff', ['git', 'diff', '--check'])
    if args.platform in ('desktop', 'all'):
        desktop_env = env.copy()
        if os.name == 'nt':
            desktop_env['KI_TEST_DESKTOP'] = 'KeepImprovingTests-' + uuid.uuid4().hex
            desktop_env['PYTHONPATH'] = str(ROOT / 'scripts/test_session') + os.pathsep + env['PYTHONPATH']
            report['windows_test_desktop'] = 'private'
        modules = list(CORE) if args.core else sorted(p.stem for p in (ROOT / 'tests').glob('test_*.py'))
        if not modules:
            raise RuntimeError('No desktop regression tests discovered.')
        # Qt and Windows COM keep process-global state. Fresh processes bound
        # memory and keep native tests independent without skipping any module.
        for module in modules:
            check('desktop.' + module, [sys.executable, '-B', '-m', 'unittest', module, '-v'], desktop_env, timeout=900)
        scripts = sorted(str(p) for p in (ROOT / 'tests').glob('*.test.cjs'))
        if not scripts:
            raise RuntimeError('No browser regression tests discovered.')
        check('browser', ['node', '--test', '--test-concurrency=1', *scripts], timeout=600)
    if args.platform in ('android', 'all'):
        android_env, build, command = android_environment(ROOT, env)
        result = check('android', command, android_env, timeout=1800)
        if result['passed']:
            xml_files = list((build / 'app/test-results/testPreviewUnitTest').glob('TEST-*.xml'))
            counts = {key: sum(int(ET.parse(p).getroot().get(key, '0')) for p in xml_files)
                      for key in ('tests', 'failures', 'errors', 'skipped')}
            result.update(counts)
            result['passed'] = counts['tests'] > 0 and counts['failures'] == counts['errors'] == 0
            if result['passed']:
                check('interop', [sys.executable, '-B', 'android/verify_interop.py', '--build-dir', str(build / 'app')])
    report['source_unchanged'] = source_fingerprint(ROOT) == report['source_sha256']
    report['complete'] = True
    report['automated_passed'] = report['source_unchanged'] and all(s['passed'] for s in report['stages'])
    report['finished'] = datetime.now(timezone.utc).isoformat()
    save_report(path, report)
    print('Automated regressions: ' + ('PASS' if report['automated_passed'] else 'FAIL'), flush=True)
    print('Report: ' + str(path), flush=True)
    print(report['manual_checks'], flush=True)
    return 0 if report['automated_passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
