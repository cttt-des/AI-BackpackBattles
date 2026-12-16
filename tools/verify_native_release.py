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
    if not __debug__:
        raise RuntimeError("Release verification requires Python assertions")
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
    static_evidence = None
    phase3_versions = {'0.7.7': ('v077', 204), '0.7.8': ('v078', 208)}
    if version in phase3_versions or 'phase3_release' in gate:
        tag, source_count = phase3_versions[version]
        assert manifest['kernel'] == f'static519-b1-grid-{tag}-pgo-lto'
        reference = gate['phase3_release']
        assert reference['path'] == f'docs/validation/native_phase3_{tag}_release.json'
        proof_path = (ROOT / reference['path']).resolve()
        assert proof_path.is_relative_to(ROOT.resolve())
        assert digest(proof_path.read_bytes()) == reference['sha256']
        proof = json.loads(proof_path.read_bytes())
        assert proof['schema'] == 'static519-phase3-release-v1'
        assert proof['version'] == manifest['release_version'] == version
        assert proof['dll_sha256'] == gate['dll_sha256']
        assert proof['corpus']['candidate'] == proof['dll_sha256']
        if version == '0.7.8':
            previous = json.loads((ROOT / 'docs/release_v0.7.7_verification.json').read_bytes())
            assert proof['reference_v077'] == previous['native_dll_sha256']
        assert proof['runtime_data_sha256'] == gate['runtime_data_sha256']
        assert proof['strict']['passed'] and proof['strict']['total_cases'] == 2604
        assert not proof['strict']['failures'] and not proof['corpus']['failures']
        blocks = proof['corpus']['blocks']
        assert sum(block['n'] for block in blocks) == 2604
        assert all(b['candidate'] == b['parallel'] == b['threads8'] == b['expected'] for b in blocks)
        assert proof['gate1']['n_cases'] == 200 and proof['gate2']['n_fights'] == 5000
        assert all(proof[k]['passed'] for k in ('gate1', 'gate2', 'zero_rng'))
        assert proof['training']['passed'] and proof['public']['passed']
        assert proof['public']['selftest'] == expected
        assert proof['snapshot']['passed']
        snapshot_test = ROOT / 'native_sim_cpp/static_v1/tests/des_snapshot_tests.cpp'
        assert digest(snapshot_test.read_bytes()) == proof['snapshot']['source_sha256']
        assert len(proof['sources']) == proof['source_file_count'] == source_count
        for name, expected_hash in proof['sources'].items():
            target = (ROOT / name).resolve()
            assert target.is_relative_to(ROOT.resolve()) and digest(target.read_bytes()) == expected_hash, name
        static_evidence = dict(path=reference['path'], sha256=reference['sha256'],
                               source_files_verified=len(proof['sources']))
    if manifest.get('kernel') == 'static519-pgo-lto':
        assert gate.get('static_release'), 'Static kernel requires a release evidence manifest'
    if gate.get('static_release'):
        reference = gate['static_release']
        proof_path = ROOT / reference['path']
        assert digest(proof_path.read_bytes()) == reference['sha256']
        proof = json.loads(proof_path.read_bytes())
        assert proof['schema'] == 'native-static519-release-v1'
        assert proof['version'] == version and proof['complete']
        assert proof['dll_sha256'] == gate['dll_sha256']
        assert proof['runtime_data_sha256'] == gate['runtime_data_sha256']
        assert proof['source_file_count'] == len(proof['sources']) == 191
        for name, expected_hash in proof['sources'].items():
            target = (ROOT / name).resolve()
            assert target.is_relative_to(ROOT.resolve()), name
            assert digest(target.read_bytes()) == expected_hash, name
        for entry in proof['copied_evidence']:
            target = (ROOT / entry['path']).resolve()
            assert target.is_relative_to(ROOT.resolve()), entry['path']
            raw = target.read_bytes()
            assert len(raw) == entry['bytes'] and digest(raw) == entry['sha256'], entry['path']
        for key in ('membership', 'release_transport_bridge'):
            entry = proof[key]
            target = (ROOT / entry['path']).resolve()
            assert target.is_relative_to(ROOT.resolve()), entry['path']
            assert digest(target.read_bytes()) == entry['sha256'], entry['path']
        assert proof['semantic_gate']['full2604'] and proof['semantic_gate']['passed_originals'] == 2604
        assert sum(row['passed'] for row in proof['cohorts'].values()) == 2604
        static_evidence = dict(path=reference['path'], sha256=reference['sha256'],
                               source_files_verified=191, copied_receipts_verified=len(proof['copied_evidence']))
    build = json.loads((ROOT / f'dist/release_v{version}_build.json').read_bytes())
    old_wheel = ROOT / 'dist/backpack_battles_sim-0.6.1-cp314-cp314-win_amd64.whl'
    assert digest(old_wheel.read_bytes()) == build['legacy_wheel_sha256']
    with zipfile.ZipFile(old_wheel) as previous:
        old_extensions = legacy_extensions(previous)
    assert len(old_extensions) == build['preserved_legacy_extensions'] > 0
    archive = CArchiveReader(str(exe))
    with zipfile.ZipFile(wheel) as package:
        assert legacy_extensions(package) == old_extensions, 'Legacy extension content changed'
        packaged_files = dict(manifest['sha256'])
        packaged_files['manifest.json'] = digest((ROOT / 'backpack_native/manifest.json').read_bytes())
        for name, sha in packaged_files.items():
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
        assert json.loads(z.read('manifest.json')) == manifest
        for name,expected_hash in manifest['sha256'].items():assert digest(z.read(name))==expected_hash
    report['assets'][native_zip.name]={'bytes':native_zip.stat().st_size,'sha256':digest(native_zip.read_bytes())}
    if static_evidence is not None: report['static_release_evidence'] = static_evidence
    report['source_tree']=build['source_tree']
    report['legacy_extensions_from_verified_v061']=build['preserved_legacy_extensions']
    report['legacy_extension_content_checks']='all extension paths and SHA-256 hashes match v0.6.1'
    destination = ROOT / f'docs/release_v{version}_verification.json'
    destination.write_text(json.dumps(report, indent=2) + '\n', encoding='utf8')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
