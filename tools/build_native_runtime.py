"""Fresh ordinary build of the frozen 1.1.10 source; never overwrites stable DLLs."""
import argparse,hashlib,importlib.util,json,os,re,shutil,subprocess,sys,tempfile,time,zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import psutil
ROOT=Path(__file__).resolve().parents[1]

def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def write_json(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf8')

def source_closure(source):
    """Copy/hash only the quoted include closure, including frozen reused headers."""
    found={};pending=[source.resolve()];native=(ROOT/'native_sim_cpp').resolve()
    while pending:
        path=pending.pop()
        if path in found:continue
        if not path.is_relative_to(native):raise ValueError(f'Include outside native source: {path}')
        raw=path.read_bytes();found[path]=hashlib.sha256(raw).hexdigest()
        for name in re.findall(r'^\s*#\s*include\s*"([^"]+)"',raw.decode('utf8'),re.M):
            pending.append((path.parent/name).resolve())
    return found

def checked_run(command,cwd,timeout):
    """One serial compiler/test; terminate its complete tree on a hard timeout."""
    started=time.monotonic()
    process=subprocess.Popen(command,cwd=cwd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
        text=True,encoding='utf8',errors='replace',creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS)
    try:
        output,_=process.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        parent=psutil.Process(process.pid)
        children=parent.children(recursive=True)
        for child in reversed(children):
            try:child.kill()
            except psutil.NoSuchProcess:pass
        parent.kill();output,_=process.communicate(timeout=10)
        return dict(exit_code=process.returncode,elapsed_s=time.monotonic()-started,timed_out=True,output=output)
    return dict(exit_code=process.returncode,elapsed_s=time.monotonic()-started,output=output)

def static_tests(args):
    """Permanent static-v1 component entry. This never certifies a Wave/battle."""
    session=Path(os.environ.get('NATIVE_BUILD_SESSION','')).resolve()
    owned=Path('D:/CodexNativeBuilds/work').resolve()
    if not os.environ.get('NATIVE_BUILD_SESSION') or not session.is_relative_to(owned):
        raise RuntimeError('Static native work must run through run_native_managed.py')
    if psutil.virtual_memory().available<3.2*2**30:
        raise RuntimeError('Need compiler memory plus a 2 GiB reserve')
    cxx=Path(shutil.which(args.cxx) or args.cxx).resolve()
    if not cxx.is_file():raise FileNotFoundError(cxx)
    scope=args.scope.resolve()
    expected=(ROOT/'output/_v1110/static_v1').resolve()
    if not scope.is_relative_to(expected):raise ValueError('Static receipts must stay in output/_v1110/static_v1/<wave>')
    scope.mkdir(parents=True,exist_ok=True)
    plan_path=scope/'plan.json';gate_path=scope/'gate.json';timing=scope/'timing_ab.json'
    if not plan_path.exists():
        write_json(plan_path,dict(schema_version=1,phase='Phase1',wave=scope.name,
            plan='docs/C++模拟器Track3修订路径规划_2026-12-03.md',
            plan_sha256=digest(ROOT/'docs/C++模拟器Track3修订路径规划_2026-12-03.md'),
            baseline_dll='backpack_native/libgdcore.dll',baseline_sha256=digest(ROOT/'backpack_native/libgdcore.dll'),
            runtime='backpack_native/gd_core_runtime.json',runtime_raw_sha256=digest(ROOT/'backpack_native/gd_core_runtime.json'),
            baseline_source_manifest_sha256=digest(ROOT/'docs/validation/native_1_1_10_source.json'),
            scope=['global constexpr catalog','borrowed PackedSide assembly','typed AST rule closure',
                   'actual active state reset','strict A corresponding 2604 subset'],
            acceptance=['assembly state equivalence','zero event differences on truly closed nonempty subset',
                        'no dynamic hot fallback','independent source review'],
            evidence_reuse='Frozen RNG and Phase0/0.5 evidence only where identity and applicability are unchanged.',
            resources=dict(max_compute_workers=3,compile_workers=1,priority='BelowNormal',reserve_gib=2,
                           component_compile_timeout_s=180,component_run_timeout_s=30,tier1_timeout_s=300),
            exclusions=['trainer changes','frozen source edits','active DLL/release/HEAD/index edits'],
            source_policy='Each actual native attempt binds its exact quoted include closure in gate.json; development changes require a new identity.'))
    gate=json.loads(gate_path.read_bytes()) if gate_path.exists() else dict(schema_version=1,wave_complete=False,
        strict_A_complete=False,components={},battle_acceptance={'status':'pending','cases':0})
    if not timing.exists():write_json(timing,dict(schema_version=1,status='not_run',samples=0,reason='No validated battle candidate yet.'))
    # This MinGW target caps preferred stack alignment at 16 bytes. Prefer
    # 128-bit aggregate copies: its 256-bit stack stores fault on 16-byte slots
    # in the input component (the failed native/GDB receipts are retained).
    flags=['-std=c++20','-O2','-g','-march=skylake','-mprefer-vector-width=128',
           '-ffp-contract=off','-fno-fast-math','-static-libgcc','-static-libstdc++']
    artifacts=scope/'artifacts';artifacts.mkdir(exist_ok=True)
    library=args.static_library
    resources=json.loads(plan_path.read_bytes()).get('resources',{})
    # Intermediate generated kernels need semantic diagnostics, not the large
    # DWARF graph for every leaf specialization. Component/release defaults
    # retain their existing debug flags; this opt-in changes no FP options.
    kernel_debug=resources.get('kernel_debug_info','full')
    if kernel_debug not in ('full','none'):
        raise ValueError('kernel_debug_info must be full or none')
    if library and kernel_debug=='none':
        flags[flags.index('-g')]='-g0'
    compile_timeout=int(resources.get('kernel_compile_timeout_s',600) if library else
                        resources.get('component_compile_timeout_s',180))
    if compile_timeout<=0:raise ValueError('Compile timeout must be positive')
    # The generated all-kind tables instantiate more than 32K COFF sections
    # once the rule closure grows. Bigobj changes only the object container;
    # it does not relax FP/code-generation options or affect component builds.
    if library:flags.extend(['-shared','-static','-Wa,-mbig-obj'])
    names=['kernel'] if library else args.static_tests or ['runtime','event_bus','input_view']
    for name in names:
        if not re.fullmatch('[a-z][a-z0-9_]*',name):raise ValueError(name)
        source=ROOT/('native_sim_cpp/static_v1/kernel_api.cpp' if library else f'native_sim_cpp/static_v1/tests/{name}_tests.cpp')
        files=source_closure(source)
        sources={p.relative_to(ROOT).as_posix():sha for p,sha in sorted(files.items())}
        identity=dict(sources=sources,flags=flags,compiler_sha256=digest(cxx))
        fingerprint=hashlib.sha256(json.dumps(identity,sort_keys=True,separators=(',',':')).encode()).hexdigest()
        records=gate['components'].setdefault(name,{})
        attempts=[v for v in records.values() if v.get('fingerprint')==fingerprint]
        old=next((v for v in reversed(attempts) if v.get('passed')),None)
        extension='.dll' if library else '.exe'
        artifact=ROOT/old['artifact'] if old else artifacts/f'{name}-{fingerprint[:16]}-attempt{len(attempts)+1}{extension}'
        if old and artifact.is_file() and digest(artifact)==old['exe_sha256']:
            print(json.dumps(dict(component=name,reused=True,passed=True,identity=fingerprint)),flush=True)
            continue
        build=session/f'static-tests-{name}';build.mkdir(exist_ok=True)
        for path in files:
            target=build/path.relative_to(ROOT);target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(path,target)
            if digest(target)!=files[path]:raise RuntimeError(f'Source changed during staging: {path}')
        executable=build/(name+extension)
        record=dict(identity=identity,fingerprint=fingerprint,passed=False,
            scope='compile only; not semantic acceptance' if library else 'component semantics only; not assembly, complete rule closure, or battle acceptance',
            builder_sha256=digest(Path(__file__)),managed_session=str(session),
            compile_timeout_s=compile_timeout)
        # Preserve the exact staged source bytes before the managed scope is
        # cleaned,including failed compilations. Workspace files may change
        # during the next Wave;hash-only history cannot reproduce that build.
        archive=artifact.with_suffix('.sources.zip')
        with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED) as bundle:
            for path,expected_sha in files.items():
                relative=path.relative_to(ROOT)
                raw=(build/relative).read_bytes()
                if hashlib.sha256(raw).hexdigest()!=expected_sha:raise RuntimeError('Staged source identity changed')
                bundle.writestr(relative.as_posix(),raw)
            bundle.writestr('build_identity.json',json.dumps(record,ensure_ascii=False,indent=2))
        record['source_archive']=archive.relative_to(ROOT).as_posix()
        record['source_archive_sha256']=digest(archive)
        records[fingerprint+f'/attempt{len(attempts)+1}']=record
        write_json(gate_path,gate)
        compilation=checked_run([str(cxx),*flags,str(source.relative_to(ROOT)),'-o',str(executable)],build,compile_timeout)
        record['compile']=compilation
        if compilation['exit_code']:
            write_json(gate_path,gate);raise RuntimeError(compilation['output'])
        shutil.copyfile(executable,artifact);record['exe_sha256']=digest(artifact)
        record['artifact']=artifact.relative_to(ROOT).as_posix()
        write_json(gate_path,gate)
        if library:
            record['passed']=True
            write_json(gate_path,gate)
            print(json.dumps(dict(component=name,compiled=True,semantic_acceptance=False,artifact=str(artifact))),flush=True)
            continue
        result=checked_run([str(executable)],build,30);record['run']=result
        try:result_json=json.loads(result['output'].strip().splitlines()[-1])
        except (ValueError,IndexError):result_json={}
        record['result']=result_json
        record['passed']=result['exit_code']==0 and result_json.get('passed') is True
        write_json(gate_path,gate)
        if not record['passed']:
            gdb=cxx.with_name('gdb.exe')
            if gdb.is_file():
                record['debug']=checked_run([str(gdb),'-batch','-ex','set pagination off','-ex','run',
                    '-ex','bt','-ex','frame 0','-ex','info locals','-ex','x/5i $pc','--args',str(executable)],build,30)
        write_json(gate_path,gate)
        print(json.dumps(dict(component=name,reused=False,passed=record['passed'],result=result_json)),flush=True)
        if not record['passed']:raise RuntimeError(f'{name} component failed')
    return 0
def static_assembly_oracle(args):
    """Fresh diagnostic twin; keep existing scalar oracle and receipts intact."""
    session_value=os.environ.get('NATIVE_BUILD_SESSION')
    if not session_value:raise RuntimeError('Use run_native_managed.py')
    session=Path(session_value).resolve()
    if not session.is_relative_to(Path('D:/CodexNativeBuilds/work').resolve()):
        raise RuntimeError('Unexpected managed build root')
    scope=args.scope.resolve()
    if not scope.is_relative_to((ROOT/'output/_v1110/static_v1').resolve()):
        raise ValueError('Assembly receipts must stay in the static Wave scope')
    available=psutil.virtual_memory().available
    if available<3.2*2**30:raise RuntimeError('Need compiler memory plus 2 GiB reserve')
    plan=json.loads((scope/'plan.json').read_bytes())
    worker_cap=plan.get('resources',{}).get('compile_workers',1)
    if type(worker_cap) is not int or not 1<=worker_cap<=3:raise ValueError('Invalid frozen compiler worker cap')
    workers=min(2 if available>=5*2**30 else 1,worker_cap)
    cxx=Path(shutil.which(args.cxx) or args.cxx).resolve()
    if not cxx.is_file():raise FileNotFoundError(cxx)
    patcher_path=ROOT/'tools/native_stage0_oracle.py'
    spec=importlib.util.spec_from_file_location('_static_assembly_oracle_preparer',patcher_path)
    patcher=importlib.util.module_from_spec(spec);spec.loader.exec_module(patcher)
    source=session/'assembly-oracle-source'
    patch=patcher.prepare_source_copy(source,assembly_observer=True)
    variant_name=getattr(args,'assembly_observer_variant','strict-v1')
    if variant_name!='strict-v1':
        variant_path=ROOT/'tools/static_assembly_observer_variants.py'
        variant_spec=importlib.util.spec_from_file_location('_static_assembly_observer_variants',variant_path)
        variant_module=importlib.util.module_from_spec(variant_spec)
        variant_spec.loader.exec_module(variant_module)
        selected=variant_module.observer_variant(variant_name)
        utility_sha=digest(variant_path)
        staged_utility=source/'assembly_observer_variant_selector.py'
        if staged_utility.exists():
            raise RuntimeError('Observer selector collides with staged source')
        shutil.copyfile(variant_path,staged_utility)
        if digest(staged_utility)!=utility_sha:
            raise RuntimeError('Observer selector changed during staging')
        # The ordinary preparer already authenticated the production source,
        # wrapper/scalar-observer patches and strict assembly header. Replace
        # only the declared diagnostic sidecar in this isolated source tree.
        if digest(source/'assembly_oracle.hpp')!=selected['base_header_sha256']:
            raise RuntimeError('Staged strict assembly observer identity differs')
        for entry in selected['files']:
            target=source/entry['staged_name']
            if entry['staged_name']!='assembly_oracle.hpp' and target.exists():
                raise RuntimeError('Observer auxiliary file collides with staged source')
            if digest(entry['path'])!=entry['sha256']:
                raise RuntimeError('Observer variant source changed before staging')
            shutil.copyfile(entry['path'],target)
            if digest(target)!=entry['sha256']:
                raise RuntimeError('Observer variant source changed during staging')
        patch['assembly_observer_variant']={
            'name':variant_name,'selection':selected,
            'utility_path':variant_path.relative_to(ROOT).as_posix(),
            'utility_sha256':utility_sha,
            'staged_utility':'assembly_observer_variant_selector.py',
            'scope':'Diagnostic-only narrow Bag socket post-prepare Null;no gameplay source patch'}
        patch['assembly_observer']['added_files'].update(
            {entry['staged_name']:entry['sha256'] for entry in selected['files']})
    flags=['-std=c++20','-O0','-march=skylake','-mprefer-vector-width=128',
           '-ffp-contract=off','-fno-fast-math','-Wa,-mbig-obj','-w']
    sources={p.relative_to(source).as_posix():digest(p) for p in sorted(source.rglob('*')) if p.is_file()}
    identity=dict(sources=sources,flags=flags,compiler_sha256=digest(cxx))
    fingerprint=hashlib.sha256(json.dumps(identity,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    gate_path=scope/'gate.json';gate=json.loads(gate_path.read_bytes())
    records=gate.setdefault('components',{}).setdefault('assembly_oracle',{})
    attempts=[x for x in records.values() if x.get('fingerprint')==fingerprint]
    old=next((x for x in reversed(attempts) if x.get('passed')),None)
    if old and (ROOT/old['artifact']).is_file() and digest(ROOT/old['artifact'])==old['exe_sha256']:
        print(json.dumps(dict(component='assembly_oracle',reused=True,artifact=old['artifact'])),flush=True)
        return 0
    artifacts=scope/'artifacts';artifacts.mkdir(exist_ok=True)
    stem=f'assembly-oracle-{fingerprint[:16]}-attempt{len(attempts)+1}'
    artifact=artifacts/(stem+'.dll');archive=artifacts/(stem+'.sources.zip')
    record=dict(identity=identity,fingerprint=fingerprint,passed=False,diagnostic_only=True,
        performance_baseline=False,timing_samples=0,patch=patch,workers=workers,
        builder_sha256=digest(Path(__file__)),scope='Build only;published result/events equivalence and assembly comparison remain required')
    with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED) as bundle:
        for name,expected in sources.items():
            raw=(source/name).read_bytes()
            if hashlib.sha256(raw).hexdigest()!=expected:raise RuntimeError('Staged diagnostic input changed')
            bundle.writestr(name,raw)
        bundle.writestr('build_identity.json',json.dumps(record,indent=2))
    record.update(source_archive=archive.relative_to(ROOT).as_posix(),source_archive_sha256=digest(archive))
    records[fingerprint+f'/attempt{len(attempts)+1}']=record;write_json(gate_path,gate)
    units=[source/'gd_rt.cpp',source/'engine_wrapper.cpp',source/'gen/sym_ids.cpp',source/'gen/register_all.cpp',
           *sorted((source/'gen/shards').glob('*.cpp'))]
    if len(units)!=20:raise ValueError('Unexpected frozen source compilation inventory')
    objects=session/'assembly-oracle-objects';objects.mkdir()
    def compile_one(unit):
        obj=objects/(unit.stem+'.o')
        try:
            if psutil.virtual_memory().available<2*2**30:raise RuntimeError('Memory reserve exhausted')
            result=checked_run([str(cxx),*flags,'-I',str(source),'-c',str(unit),'-o',str(obj)],source,180)
        except Exception as error:
            result=dict(exit_code=-1,exception_type=type(error).__name__,output=str(error),
                        scope='compiler launch/resource failure;not a semantic result')
        print(json.dumps(dict(assembly_oracle_unit=unit.name,exit_code=result['exit_code'])),flush=True)
        return unit.name,obj,result
    # All futures are joined before failure/cleanup;no orphan compiler work.
    with ThreadPoolExecutor(max_workers=workers) as pool:compiled=list(pool.map(compile_one,units))
    record['compile']={name:r for name,obj,r in compiled};write_json(gate_path,gate)
    if any(r['exit_code'] for name,obj,r in compiled):
        raise RuntimeError('Diagnostic compilation failed;see preserved gate and source archive')
    binary=session/'assembly-oracle.dll'
    link=checked_run([str(cxx),*flags,'-shared','-static','-o',str(binary),*[str(obj) for name,obj,r in compiled]],source,180)
    record['link']=link;write_json(gate_path,gate)
    if link['exit_code']:raise RuntimeError(link['output'])
    shutil.copyfile(binary,artifact)
    record.update(passed=True,artifact=artifact.relative_to(ROOT).as_posix(),exe_sha256=digest(artifact))
    write_json(gate_path,gate)
    print(json.dumps(dict(component='assembly_oracle',compiled=True,semantic_acceptance=False,artifact=str(artifact))),flush=True)
    return 0


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cxx',default='g++');parser.add_argument('--output',type=Path,default=ROOT/'dist/native_unverified/libgdcore.dll')
    parser.add_argument('--static-tests',nargs='*',metavar='COMPONENT',help='Build/run static-v1 components (runtime event_bus input_view by default); managed only')
    parser.add_argument('--static-library',action='store_true',help='Build isolated static-v1 kernel DLL only; managed, does not validate semantics')
    parser.add_argument('--static-assembly-oracle',action='store_true',help='Build a separate frozen-source diagnostic twin with private assembly observation; managed only')
    parser.add_argument('--assembly-observer-variant',choices=('strict-v1','bag-socket-null-v1'),default='strict-v1',
                        help='Explicit diagnostic source variant;default preserves the certified strict observer')
    parser.add_argument('--scope',type=Path,default=ROOT/'output/_v1110/static_v1/wave1')
    args=parser.parse_args();psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    if args.assembly_observer_variant!='strict-v1' and not args.static_assembly_oracle:
        parser.error('--assembly-observer-variant requires --static-assembly-oracle')
    if args.static_assembly_oracle:
        if args.static_tests is not None or args.static_library:parser.error('Choose one native build mode')
        return static_assembly_oracle(args)
    if args.static_tests is not None or args.static_library:
        if args.static_tests is not None and args.static_library:parser.error('Choose component tests or kernel DLL')
        return static_tests(args)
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
if __name__=='__main__':sys.exit(main())
