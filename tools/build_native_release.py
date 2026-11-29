"""Package the reviewed Git index and verified runtime in a disposable D: workspace."""
import argparse,hashlib,json,os,shutil,subprocess,sys,tarfile,tempfile,zipfile
from pathlib import Path,PurePosixPath
import psutil
ROOT=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--exe-only',action='store_true')
    ap.add_argument('--legacy-wheel',type=Path,default=ROOT/'dist/backpack_battles_sim-0.6.1-cp314-cp314-win_amd64.whl')
    args=ap.parse_args();psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    version=json.loads((ROOT/'backpack_native/selftest_case.json').read_bytes())['expected']['version']
    manifest=json.loads((ROOT/'backpack_native/manifest.json').read_bytes())
    for name,digest in manifest['sha256'].items():assert sha(ROOT/'backpack_native'/name)==digest,name
    expected=json.loads((ROOT/'docs/release_v0.6.1_verification.json').read_bytes())['assets'][args.legacy_wheel.name]['sha256']
    assert sha(args.legacy_wheel)==expected,'Legacy extensions must come from the verified v0.6.1 wheel'
    tree=subprocess.check_output(['git','write-tree'],cwd=ROOT,text=True).strip()
    print('Packaging reviewed tree',tree,flush=True)
    temp_root=Path('D:/CodexNativeBuilds/work');temp_root.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='release-',dir=temp_root) as directory:
        workspace=Path(directory).resolve();assert workspace.is_relative_to(temp_root.resolve())
        env=dict(os.environ,TEMP=str(workspace),TMP=str(workspace),PIP_NO_CACHE_DIR='1',PYINSTALLER_CONFIG_DIR=str(workspace/'pyinstaller-cache'))
        source=workspace/'source';source.mkdir();archive=workspace/'source.tar'
        names=['simulator','gd_core_py','backpack_native','assets','lineups','pyproject.toml','setup.py','README.md','native_simulator.py']
        with archive.open('wb') as f:subprocess.run(['git','archive','--format=tar',tree,'--',*names],cwd=ROOT,stdout=f,check=True)
        with tarfile.open(archive) as tar:
            members=tar.getmembers()
            for member in members:
                name=PurePosixPath(member.name)
                assert (member.isfile() or member.isdir()) and not name.is_absolute() and '..' not in name.parts
                assert ':' not in member.name and '\\' not in member.name
            # This archive is produced above from our reviewed Git tree. All
            # entries are non-link relative files/dirs in a fresh owned workspace.
            runtime_members=[m for m in members if not m.name.endswith('.pyx') and not m.name.startswith('assets/sprites/')]
            tar.extractall(source,members=runtime_members,filter='fully_trusted')
        print('Source export complete',flush=True)
        shutil.copyfile(ROOT/'backpack_native/libgdcore.dll',source/'backpack_native/libgdcore.dll')
        extensions=0
        with zipfile.ZipFile(args.legacy_wheel) as z:
            for name in z.namelist():
                # setuptools stores package data below purelib even for this
                # explicitly platform-tagged wheel; accept either layout.
                relative=name
                for library in ('/purelib/', '/platlib/'):
                    if library in relative:
                        relative=relative.split(library,1)[1]
                if relative.startswith('gd_core_py/') and relative.endswith('.pyd'):
                    path=PurePosixPath(relative);assert not path.is_absolute() and '..' not in path.parts and ':' not in relative and '\\' not in relative
                    target=source/relative
                    target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(z.read(name));extensions+=1
        assert extensions>0
        print('Preserved legacy extensions',extensions,flush=True)
        destination=ROOT/'dist';destination.mkdir(exist_ok=True)
        if not args.exe_only:
            subprocess.run([sys.executable,'-m','pip','wheel','.','--no-deps','--no-build-isolation','--no-cache-dir','-w',str(destination)],cwd=source,env=env,check=True)
        subprocess.run([sys.executable,'-m','PyInstaller','--noconfirm','--clean','--onefile','--windowed','--name','BackpackSimulator',
            '--distpath',str(destination),'--workpath',str(workspace/'build'),'--specpath',str(workspace),
            *[arg for name in ('libgdcore.dll','gd_core_runtime.json','manifest.json','sim.py','selftest_case.json')
              for arg in ('--add-binary' if name.endswith('.dll') else '--add-data',str(source/'backpack_native'/name)+';backpack_native')],
            'native_simulator.py'],cwd=source,env=env,check=True)
        native=destination/f'native-runtime-1.1.10-v{version}.zip'
        with zipfile.ZipFile(native,'w',compression=zipfile.ZIP_DEFLATED) as z:
            for name in ('libgdcore.dll','sim.py','gd_core_runtime.json','manifest.json'):z.write(source/'backpack_native'/name,name)
        receipt=dict(version=version,source_tree=tree,native_dll_sha256=manifest['sha256']['libgdcore.dll'],legacy_wheel_sha256=expected,
            preserved_legacy_extensions=extensions,temporary_storage='D:/CodexNativeBuilds/work; cleaned on exit')
    (destination/f'release_v{version}_build.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf8')
if __name__=='__main__':main()
