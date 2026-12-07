"""Small isolated worker: actual frozen binding and complete real battles."""
import ctypes as ct,gc,hashlib,importlib.util,json,re,sys,time
from pathlib import Path
import psutil
from measurement_platform import Counters

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    config=json.loads(sys.stdin.readline());p=psutil.Process()
    p.nice(psutil.BELOW_NORMAL_PRIORITY_CLASS);p.cpu_affinity([config['cpu']])
    root=Path(__file__).resolve().parent;binding=root/'sim_native/native_sim_cpp/native_sim/sim.py'
    sys.path.insert(0,str(root/'sim_native'))
    runtime=root/'sim_native/assets/gd_core_runtime.json';cache=Path(config['cache'])
    assert sha(cache)==config['cache_sha256'] and sha(config['dll'])==config['dll_sha256']
    data=json.loads(cache.read_bytes());assert sha(binding)==data['binding_sha256'] and sha(runtime)==data['runtime_sha256']
    spec=importlib.util.spec_from_file_location('_bench_native_binding',binding);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    sim=module.NativeSimulator(lib_path=Path(config['dll']),runtime_path=runtime)
    jobs=[([sim.pack_side(*a,**kw) for a,kw in job['side_calls']],job['options']) for job in data['jobs']]
    names=set(re.findall(r'self\.lib\.(gd_sim_run_one\w*)\(',binding.read_text('utf8')))
    originals={n:getattr(sim.lib,n) for n in names if hasattr(sim.lib,n)};calls=[];owners=[]
    def recorder(fn):
        def wrapped(*args):calls.append((fn,args));owners.append(dict(sys._getframe(1).f_locals));return 0
        return wrapped
    try:
        for n,fn in originals.items():setattr(sim.lib,n,recorder(fn))
        for sides,opts in jobs:sim.run_one(*sides,**opts)
    finally:
        for n,fn in originals.items():setattr(sim.lib,n,fn)
    assert len(calls)==200;results=[args[3]._obj for fn,args in calls];counter=Counters()
    for fn,args in calls:assert fn(*args) in (None,0)
    assert hashlib.sha256(b''.join(bytes(r) for r in results)).hexdigest()==data['result_sha256']
    print(json.dumps(dict(ready=True,pid=p.pid,module_base=sim.lib._handle,first_output_address=ct.addressof(results[0]),
        dll_sha256=config['dll_sha256'],cache_sha256=config['cache_sha256'],result_sha256=data['result_sha256'])),flush=True)
    for line in sys.stdin:
        cmd=json.loads(line)
        if cmd['op']=='stop':break
        if cmd['op']=='gc':gc.enable();gc.collect();gc.disable();print('{}',flush=True);continue
        indices=cmd['indices'];cpu=time.thread_time();cycles=counter.cycles();start=time.perf_counter();statuses=[]
        for i in indices:fn,args=calls[i];statuses.append(fn(*args))
        end=time.perf_counter();cycles=counter.cycles()-cycles;used=time.thread_time()-cpu
        assert all(s in (None,0) for s in statuses)
        assert all(hashlib.sha256(bytes(results[i])).hexdigest()==data['case_hashes'][i] for i in indices)
        print(json.dumps(dict(cpu_s=used,wall_s=end-start,cycles=cycles,midpoint=(start+end)/2,
            logical_cpu=int(counter.processor()),verified_cases=len(indices))),flush=True)
if __name__=='__main__':main()
