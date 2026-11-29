"""Fresh ordinary build of the frozen 1.1.10 source; never overwrites stable DLLs."""
import argparse,hashlib,importlib.util,json,os,shutil,tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import psutil
ROOT=Path(__file__).resolve().parents[1]
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cxx',default='g++');parser.add_argument('--output',type=Path,default=ROOT/'dist/native_unverified/libgdcore.dll')
    args=parser.parse_args();psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    source=ROOT/'native_sim_cpp/versions/1.1.10';manifest=json.loads((ROOT/'docs/validation/native_1_1_10_source.json').read_bytes())
    for name,digest in manifest['files'].items():assert hashlib.sha256((source/name).read_bytes()).hexdigest()==digest,name
    available=psutil.virtual_memory().available
    if available<3.2*2**30:raise RuntimeError('Need compiler memory plus a 2 GiB reserve')
    workers=2 if available>=5*2**30 else 1;owned=Path('D:/CodexNativeBuilds/work');owned.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='native-source-',dir=owned) as directory:
        temporary=Path(directory).resolve();assert temporary.is_relative_to(owned.resolve())
        build=temporary/'source';shutil.copytree(source,build)
        os.environ.update(TEMP=str(temporary),TMP=str(temporary),NATIVE_SIM_OBJ=str(temporary/'objects'),NATIVE_SIM_CXX=args.cxx)
        spec=importlib.util.spec_from_file_location('_frozen_native_build',build/'build_windows.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        module.COMMON=[x.replace('-march=native','-march=skylake') for x in module.COMMON]
        module.ThreadPoolExecutor=lambda max_workers:ThreadPoolExecutor(max_workers=workers)
        result=module.build(force=True);args.output.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(result,args.output)
        receipt=dict(formal_release=False,pgo=False,workers=workers,flags=module.COMMON,
            dll_sha256=hashlib.sha256(args.output.read_bytes()).hexdigest(),source_manifest_sha256=hashlib.sha256((ROOT/'docs/validation/native_1_1_10_source.json').read_bytes()).hexdigest(),
            note='Fresh ordinary build, requires its own semantic/performance validation before release.')
        args.output.with_suffix('.build.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf8')
if __name__=='__main__':main()
