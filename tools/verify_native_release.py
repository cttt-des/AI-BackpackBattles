"""Check the installed wheel and frozen EXE, including their runtime manifests."""
import hashlib
import json
from pathlib import Path
import subprocess
import shutil
import sys
import tempfile
import zipfile
import os
import psutil

from PyInstaller.archive.readers import CArchiveReader

ROOT = Path(__file__).resolve().parents[1]


def digest(data):
    return hashlib.sha256(data).hexdigest()


def legacy_extensions(package):
    extensions = {}
    for name in package.namelist():
        relative = name
        for library in ('/purelib/', '/platlib/'):
            if library in relative:
                relative = relative.split(library, 1)[1]
        if relative.startswith('gd_core_py/') and relative.endswith('.pyd'):
            assert relative not in extensions, relative
            extensions[relative] = digest(package.read(name))
    return extensions


def main():
    psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    version=json.loads((ROOT/'backpack_native/selftest_case.json').read_bytes())['expected']['version']
    exe = ROOT / 'dist/BackpackSimulator.exe'
    wheel = ROOT / f'dist/backpack_battles_sim-{version}-cp314-cp314-win_amd64.whl'
    manifest = json.loads((ROOT / 'backpack_native/manifest.json').read_bytes())
    expected = json.loads((ROOT / 'backpack_native/selftest_case.json').read_bytes())['expected']
    gate_bytes = (ROOT / 'docs/validation/native_1_1_10_full_gate.json').read_bytes()
    gate = json.loads(gate_bytes)
    assert manifest['gate_sha256'] == digest(gate_bytes)
    runtime = json.loads((ROOT / 'backpack_native/gd_core_runtime.json').read_bytes())
    canonical = json.dumps(runtime, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    assert digest(canonical.encode('utf8')) == gate['runtime_data_sha256']
    assert manifest['sha256']['libgdcore.dll'] == gate['dll_sha256']
    assert gate['complete']
    build = json.loads((ROOT / f'dist/release_v{version}_build.json').read_bytes())
    old_wheel = ROOT / 'dist/backpack_battles_sim-0.6.1-cp314-cp314-win_amd64.whl'
    assert digest(old_wheel.read_bytes()) == build['legacy_wheel_sha256']
    with zipfile.ZipFile(old_wheel) as previous:
        old_extensions = legacy_extensions(previous)
    assert len(old_extensions) == build['preserved_legacy_extensions'] > 0
    archive = CArchiveReader(str(exe))
    with zipfile.ZipFile(wheel) as package:
        assert legacy_extensions(package) == old_extensions, 'Legacy extension content changed'
        for name, sha in manifest['sha256'].items():
            matches = [p for p in package.namelist()
                       if p == 'backpack_native/' + name or p.endswith('/backpack_native/' + name)]
            assert len(matches) == 1, (name, matches)
            assert digest(package.read(matches[0])) == sha, ('wheel', name)
            frozen = [p for p in archive.toc if p.replace('\\', '/') == 'backpack_native/' + name]
            assert len(frozen) == 1, (name, frozen)
            assert digest(archive.extract(frozen[0])) == sha, ('exe', name)
    with tempfile.TemporaryDirectory(prefix='backpack_release_',dir='D:/CodexNativeBuilds/work') as directory:
        os.environ['TEMP']=directory;os.environ['TMP']=directory;os.environ['PIP_NO_CACHE_DIR']='1'
        target = Path(directory)
        installed = target / 'installed'
        subprocess.run([sys.executable, '-m', 'pip', 'install', '--no-deps', '--no-compile',
                        '--target', str(installed), str(wheel)], check=True)
        wheel_report, exe_report = target / 'wheel.json', target / 'exe.json'
        code = (
            'import sys, pathlib, runpy; '
            f'sys.path.insert(0, {str(installed)!r}); '
            'import backpack_native; '
            f'assert pathlib.Path(backpack_native.__file__).is_relative_to({str(installed)!r}); '
            f'sys.argv=["backpack_native.gui", "--selftest", {str(wheel_report)!r}]; '
            'runpy.run_module("backpack_native.gui", run_name="__main__")'
        )
        subprocess.run([sys.executable, '-I', '-c', code], cwd=directory, check=True, timeout=60)
        # Test a fresh deployment, separate from local path-specific compatibility settings.
        deployed_exe = target / exe.name
        shutil.copyfile(exe, deployed_exe)
        subprocess.run([str(deployed_exe), '--selftest', str(exe_report)], cwd=directory,
                       check=True, timeout=60)
        for report in (wheel_report, exe_report):
            assert json.loads(report.read_bytes()) == expected, report
    report = {
        'version': version,
        'isolated_wheel_selftest': 'passed',
        'frozen_exe_selftest': 'passed',
        'selftest': 'complex lineup, seeds 42/43, repeated for determinism',
        'runtime_manifest_checks': 'wheel and EXE match all SHA-256 entries',
        'native_dll_sha256': gate['dll_sha256'],
        'existing_event_gate': gate['cohorts'],
        'assets': {p.name: {'bytes': p.stat().st_size, 'sha256': digest(p.read_bytes())}
                   for p in (exe, wheel)},
    }
    native_zip=ROOT/f'dist/native-runtime-1.1.10-v{version}.zip'
    with zipfile.ZipFile(native_zip) as z:
        for name,expected_hash in manifest['sha256'].items():assert digest(z.read(name))==expected_hash
    report['assets'][native_zip.name]={'bytes':native_zip.stat().st_size,'sha256':digest(native_zip.read_bytes())}
    report['source_tree']=build['source_tree']
    report['legacy_extensions_from_verified_v061']=build['preserved_legacy_extensions']
    report['legacy_extension_content_checks']='all extension paths and SHA-256 hashes match v0.6.1'
    destination = ROOT / f'docs/release_v{version}_verification.json'
    destination.write_text(json.dumps(report, indent=2) + '\n', encoding='utf8')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
