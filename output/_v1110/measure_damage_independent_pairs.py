"""One independent process pair per statistical unit, finite null/gain plans."""
import hashlib,json,math,random,statistics,subprocess,sys,time
from pathlib import Path
import psutil
ROOT=Path(__file__).resolve().parent
WORK=ROOT/'native_perf50/damage_consumers_20261128'
PREV=ROOT/'native_perf50/damage_state_prototype_20261128'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(n,v):(WORK/n).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def boundary():
    from damage_state_prototype import boundary as check
    check()
def pair_cost(arms,metric):
    x,z=arms[0],arms[3];est=[]
    for y in arms[1:3]:
        u=(y['midpoint']-x['midpoint'])/(z['midpoint']-x['midpoint'])
        est.append(math.exp((1-u)*math.log(x[metric])+u*math.log(z[metric])))
    inner=statistics.mean(a[metric] for a in arms[1:3]);outer=statistics.mean(est)
    return {'A':outer,'B':inner} if x['label']=='A' else {'A':inner,'B':outer}
def busy(before,after,cpu):
    x,y=before[cpu],after[cpu];total=sum(y)-sum(x)
    return 100*(total-y.idle+x.idle)/total if total>0 else None

class Arm:
    def __init__(self,path,plan):
        self.proc=subprocess.Popen([sys.executable,'-u','-X','utf8',str(ROOT/'damage_replay_worker.py')],
            stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,encoding='utf8',creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS)
        cfg=dict(dll=str(path),dll_sha256=sha(path),cache=str(WORK/'cached_real200_jobs.json'),cache_sha256=plan['cache_sha256'],cpu=plan['logical_cpu'])
        self.proc.stdin.write(json.dumps(cfg)+'\n');self.proc.stdin.flush()
        line=self.proc.stdout.readline()
        if not line:raise RuntimeError('Replay worker initialization failed')
        self.ready=json.loads(line);assert self.ready['ready']
    def ask(self,op,indices=None):
        self.proc.stdin.write(json.dumps(dict(op=op,indices=indices))+'\n');self.proc.stdin.flush()
        line=self.proc.stdout.readline()
        if not line:raise RuntimeError(f'Worker exited: {self.proc.poll()}')
        return json.loads(line)
    def close(self):
        if self.proc.poll() is None:
            self.proc.stdin.write('{"op":"stop"}\n');self.proc.stdin.flush();self.proc.wait(timeout=30)
        assert self.proc.returncode==0

def prepare(mode):
    boundary();assert mode in ('aa','ab') and not (WORK/f'independent_{mode}_plan.json').exists()
    cache=json.loads((WORK/'cached_jobs_receipt.json').read_bytes());assert cache['passed'] and cache['cache_sha256']==sha(WORK/'cached_real200_jobs.json')
    old=json.loads((WORK/'isolated_aa_plan.json').read_bytes())
    if mode=='aa':assert not json.loads((WORK/'isolated_aa_gate.json').read_bytes())['passed']
    else:assert json.loads((WORK/'independent_aa_gate.json').read_bytes())['passed']
    for pattern in ('ABBA','BAAB'):
        for ratio in (1.,.95,1.05):
            rows=[dict(label=label,midpoint=t,value=math.exp(.01*t)*(ratio if label=='B' else 1)) for label,t in zip(pattern,(2,11,29,44))]
            costs=pair_cost(rows,'value');assert abs(costs['B']/costs['A']-ratio)<1e-12
    sessions=[]
    for i in (1,2):
        seed=(281500 if mode=='aa' else 281600)+i;rng=random.Random(seed)
        orders=[['A','B']]*3+[['B','A']]*3;rng.shuffle(orders)
        sessions.append(dict(id=i,seed=seed,creation_orders=orders))
    paths={'A':str(PREV/'baseline.dll'),'B':str(PREV/('baseline.dll' if mode=='aa' else 'compact.dll'))}
    save(f'independent_{mode}_plan.json',dict(mode=mode,paths=paths,dll_sha256={k:sha(p) for k,p in paths.items()},sessions=sessions,
        script_sha256=sha(__file__),worker_sha256=sha(ROOT/'damage_replay_worker.py'),counter_sha256=sha(ROOT/'measurement_platform.py'),
        cache_sha256=cache['cache_sha256'],cache_receipt_sha256=sha(WORK/'cached_jobs_receipt.json'),
        logical_cpu=old['logical_cpu'],selected_core=old['selected_core'],chunks=old['chunks'],gate=old['gate'],
        sessions_count=2,pairs_per_session=6,passes_per_pair=4,global_warmup_s=120,warmup_full200_per_worker=8,
        independent_process_pair_per_statistical_unit=True,one_measured_macro_per_pair=True,
        all_samples_retained=True,no_compilation_or_other_experiments_during_measurement=True,
        reason='Two long-lived process pairs cannot separate process-specific layout/history effects from label effects. Use twelve independently constructed pairs with balanced creation order, fixed eight full-workload warmups each, and one macro per pair. Cache only exact previously untimed preparation to make independent replication practical.',
        preceding_control_sha256=sha(WORK/'isolated_aa_gate.json'),
        no_threshold_relaxation=True,loglinear_interpolation_math_checks_passed=True,no_subpercent_resolution_or_deployment_claim=True))

def probe():
    receipt=json.loads((WORK/'cached_jobs_receipt.json').read_bytes());old=json.loads((WORK/'isolated_aa_plan.json').read_bytes())
    arm=Arm(PREV/'baseline.dll',dict(cache_sha256=receipt['cache_sha256'],logical_cpu=old['logical_cpu']))
    try:arm.ask('gc');save('independent_worker_probe.json',dict(passed=True,ready=arm.ready,worker_sha256=sha(ROOT/'damage_replay_worker.py')))
    finally:arm.close()

def session(mode,index):
    boundary();plan=json.loads((WORK/f'independent_{mode}_plan.json').read_bytes());assert sha(__file__)==plan['script_sha256']
    assert sha(ROOT/'damage_replay_worker.py')==plan['worker_sha256'] and sha(ROOT/'measurement_platform.py')==plan['counter_sha256']
    assert not (WORK/f'independent_{mode}_session_{index}.json').exists()
    psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS);spec=plan['sessions'][index-1];rng=random.Random(spec['seed']);macros=[]
    for label,path in plan['paths'].items():assert sha(path)==plan['dll_sha256'][label]
    prime=Arm(plan['paths']['A'],plan)
    try:
        start=time.perf_counter()
        while time.perf_counter()-start<plan['global_warmup_s']:prime.ask('run',list(range(200)))
    finally:prime.close()
    try:
        for pair,creation_order in enumerate(spec['creation_orders']):
            arms={}
            try:
                for label in creation_order:arms[label]=Arm(plan['paths'][label],plan)
                for _ in range(plan['warmup_full200_per_worker']):
                    for label in creation_order:arms[label].ask('run',list(range(200)))
                for arm in arms.values():arm.ask('gc')
                sums={m:{'A':0.,'B':0.} for m in ('cpu_s','wall_s','cycles')};windows=[]
                for iteration in range(plan['passes_per_pair']):
                    order=list(range(8));rng.shuffle(order);patterns=['ABBA']*4+['BAAB']*4;rng.shuffle(patterns)
                    for chunk,pattern in zip(order,patterns):
                        before=psutil.cpu_times(percpu=True);rows=[]
                        for label in pattern:
                            row=arms[label].ask('run',plan['chunks'][chunk]);row['label']=label;rows.append(row)
                        for metric in sums:
                            costs=pair_cost(rows,metric)
                            for label in ('A','B'):sums[metric][label]+=costs[label]
                        windows.append(dict(pass_id=iteration,chunk=chunk,pattern=pattern,arms=rows,
                            sibling_busy_pct=busy(before,psutil.cpu_times(percpu=True),plan['selected_core'][1])))
                macros.append(dict(pair=pair,creation_order=creation_order,workers={k:a.ready for k,a in arms.items()},costs=sums,
                    reduction_pct={m:100*(1-v['B']/v['A']) for m,v in sums.items()},windows=windows))
                print('independent',mode,index,pair,'complete',flush=True)
            finally:
                for arm in arms.values():arm.close()
    finally:
        save(f'independent_{mode}_session_{index}.json',dict(plan_sha256=sha(WORK/f'independent_{mode}_plan.json'),spec=spec,
            macros=macros,exact_real_fights_per_pair=3200,all_samples_retained=True))
    boundary()

def analyze(mode):
    boundary();plan=json.loads((WORK/f'independent_{mode}_plan.json').read_bytes())
    sessions=[json.loads((WORK/f'independent_{mode}_session_{i}.json').read_bytes()) for i in (1,2)]
    groups=[[r['reduction_pct'] for r in s['macros']] for s in sessions];assert all(len(g)==6 for g in groups)
    metrics=('cpu_s','wall_s','cycles');med={m:statistics.median(r[m] for g in groups for r in g) for m in metrics}
    sm=[{m:statistics.median(r[m] for r in g) for m in metrics} for g in groups];rng=random.Random(281503 if mode=='aa' else 281603);intervals={}
    for block in (2,3):
        values={m:[] for m in metrics}
        for _ in range(10000):
            sample=[]
            for group in groups:
                temp=[]
                while len(temp)<6:
                    start=rng.randrange(6);temp.extend(group[(start+j)%6] for j in range(block))
                sample+=temp[:6]
            for m in metrics:values[m].append(statistics.median(x[m] for x in sample))
        intervals[block]={m:[sorted(v)[250],sorted(v)[9749]] for m,v in values.items()}
    report=dict(median_pct=med,session_medians_pct=sm,block95_pct=intervals,raw_pair_reductions=[r for g in groups for r in g],
        source_sha256={str(i):sha(WORK/f'independent_{mode}_session_{i}.json') for i in (1,2)},independent_pairs=12,all_samples_retained=True)
    if mode=='aa':
        checks={};gate=plan['gate']
        for m,short in [('cpu_s','cpu'),('wall_s','wall')]:
            checks[m]=abs(med[m])<=gate[f'abs_pooled_median_{short}_pct'] and all(abs(s[m])<=gate[f'abs_session_median_{short}_pct'] for s in sm)
            for b in (2,3):
                lo,hi=intervals[b][m];checks[f'{m}_block{b}']=lo<=0<=hi and (hi-lo)/2<=gate[f'max_block95_halfwidth_{short}_pct']
        report.update(passed=all(checks.values()),checks=checks)
    else:report['improvement_identified']=all(intervals[b][m][0]>0 for b in (2,3) for m in ('cpu_s','wall_s'))
    name=f'independent_{mode}_'+('gate' if mode=='aa' else 'assessment')+'.json';save(name,report)
    print(json.dumps(report,indent=2),flush=True)

if __name__=='__main__':
    action=sys.argv[1]
    if action=='probe':probe()
    elif action=='prepare':prepare(sys.argv[2])
    elif action=='analyze':analyze(sys.argv[2])
    elif action=='session':session(sys.argv[2],int(sys.argv[3]))
