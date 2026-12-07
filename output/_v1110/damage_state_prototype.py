"""Isolated, non-release native damage-state experiment on real replays."""
import argparse
from concurrent.futures import ThreadPoolExecutor,as_completed
import hashlib,json,os,re,shutil,subprocess,sys,time,threading
from pathlib import Path
import psutil

STAGE=Path(__file__).resolve().parent;ROOT=STAGE.parents[1]
SRC=STAGE/'native_perf50/frame_guard_reuse_bundle/bundle_src'
WORK=STAGE/'native_perf50/damage_state_prototype_20261128'
EXPECTED='cea3c1c81a9294e05f0aac3b609ee4e474aa7019a1bf766ad12c22d876fe4b52'
FIELDS=('event','damageSource','damage','healthDamage','hit','critical','damageReduction','_ctx')
NARROW={'damage':'Int','healthDamage':'Int','hit':'Bool','critical':'Bool','damageReduction':'Int'}
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(n,v):(WORK/n).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def boundary():
    from install_ordering_correctness import boundary as check
    check();assert sha(ROOT/'dist/native_1_1_10/libgdcore.dll')==EXPECTED
def inventory(p):return {f.relative_to(p).as_posix():sha(f) for f in p.rglob('*') if f.is_file()}

HEADER=r'''#pragma once
#include "gd_rt.hpp"
#include <cstdlib>
#include <type_traits>
namespace gd::damage_state {
inline thread_local bool collect=false;
inline thread_local uint64_t counters[12]{};
inline void hit(unsigned i){if(collect)++counters[i];}
template<bool Boolean> struct Scalar {
    using T=std::conditional_t<Boolean,bool,int64_t>;
    T value=0;
    Scalar& operator=(const GdVal& v) {
        hit(Boolean?3:1);
        // All production writes have already performed the original coercion.
        // This prototype rejects an unproved raw C++ write; it never silently
        // changes its kind, and is not a replacement for the raw-field ABI.
        if(v.kind!=(Boolean?GdVal::Kind::Bool:GdVal::Kind::Int)) {
            hit(8);std::abort();
        }
        if constexpr(Boolean)value=v.b;else value=v.i;
        return *this;
    }
    operator GdVal() const {
        hit(Boolean?2:0);
        if constexpr(Boolean)return GdVal::from_bool(value);else return GdVal::from_int(value);
    }
    T native() const {hit(4);return value;}
    void reset_native(){hit(5);value=0;}
};
using Int=Scalar<false>;using Bool=Scalar<true>;
static_assert(sizeof(Int)==8 && sizeof(Bool)==1);
}
'''
EXPORT=r'''
extern "C" void gd_diag_damage_state_collect(int enabled){gd::damage_state::collect=enabled!=0;}
extern "C" uint64_t gd_diag_damage_state_stat(unsigned i){return i<12?gd::damage_state::counters[i]:0;}
extern "C" size_t gd_diag_damage_state_size(){return sizeof(Gd__gd_core__CoreDamageResult);}
'''

def prepare():
    boundary();WORK.mkdir(parents=True,exist_ok=True)
    assert not (WORK/'plan.json').exists()
    manifest=json.loads((SRC.parent/'source_before_build.json').read_bytes())
    assert all(sha(SRC/n)==h for n,h in manifest.items())
    # Inventory all eight fields, their production direct accesses, typed
    # member-pointer reads, explicit setters, and unresolved symbol sites.
    accesses=[];writers=[];escapes=[];calls=[]
    for p in sorted(SRC.rglob('*.cpp')):
        text=p.read_text('utf8');owner='';function=''
        for ln,line in enumerate(text.splitlines(),1):
            m=re.match(r'[^\n]*\b(Gd__\w+)::(\w+)\([^;]*\)\s*(?:const\s*)?\{',line)
            if m:owner,function=m.groups()
            is_own=owner=='Gd__gd_core__CoreDamageResult'
            if is_own or 'CoreDamageResult' in line:
                for field in FIELDS:
                    if re.search(r'\bf_'+re.escape(field)+r'\b',line):
                        row=dict(file=p.relative_to(SRC).as_posix(),line=ln,method=owner+'::'+function,field=field,source=line.strip())
                        accesses.append(row)
                        if re.search(r'\bf_'+re.escape(field)+r'\s*=',line):writers.append(row)
                if 'native_event_set<Gd__gd_core__CoreDamageResult>' in line:writers.append(dict(file=p.relative_to(SRC).as_posix(),line=ln,method=owner+'::'+function,field='dynamic_setter',source=line.strip()))
                if is_own and any(x in line for x in ('native_inline_call(','native_event_call<','gd_native_event_hooks_call')):
                    calls.append(dict(file=p.relative_to(SRC).as_posix(),line=ln,method=function,source=line.strip()))
            if 'SYM_GEN_' in line and any('SYM_GEN_'+f+'_' in line for f in FIELDS) and ('set_prop(' in line or 'set_prop<' in line):
                escapes.append(dict(file=p.relative_to(SRC).as_posix(),line=ln,source=line.strip()))
    subclasses=[]
    for p in (SRC/'gen/hdrs').glob('*.hpp'):
        if re.search(r':\s*public\s+Gd__gd_core__CoreDamageResult\b',p.read_text('utf8')):subclasses.append(p.name)
    assert not subclasses
    save('field_boundary_inventory.json',dict(fields=list(FIELDS),narrow_fields=NARROW,accesses=accesses,writers=writers,
        explicit_symbol_setter_sites=escapes,result_method_dynamic_calls=calls,generated_subclasses=subclasses,
        limits='Source inventory is syntactic, not whole-program alias proof. Manual closure and real-run conversion counts are required; arbitrary raw C++ member writes are outside this prototype.',
        authority='Exactly one result object; retained callbacks see that same object. Three unrestricted fields retain GdVal.'))
    for label in ('baseline','compact'):
        dst=WORK/(label+'_src');shutil.copytree(SRC,dst)
        (dst/'native_damage_state.hpp').write_text(HEADER,encoding='utf8')
        path=dst/'engine_wrapper.cpp';text=path.read_text('utf8')
        text='#include "native_damage_state.hpp"\n#include "gen/hdrs/Gd__gd_core__CoreDamageResult.hpp"\n'+text+EXPORT
        path.write_text(text,encoding='utf8')
    dst=WORK/'compact_src'
    p=dst/'gen/hdrs/Gd__gd_core__CoreDamageResult.hpp';text=p.read_text('utf8')
    text=text.replace('#include "../../gd_rt.hpp"','#include "../../gd_rt.hpp"\n#include "../../native_damage_state.hpp"')
    for f,t in NARROW.items():
        old='gd::GdVal f_'+f+';';assert text.count(old)==1;text=text.replace(old,'gd::damage_state::'+t+' f_'+f+';')
    p.write_text(text,encoding='utf8')
    p=dst/'native_event_kernel.hpp';text=p.read_text('utf8')
    old='template<class T, gd::GdVal T::* Field>';assert text.count(old)==1;text=text.replace(old,'template<class T, auto Field>')
    p.write_text(text,encoding='utf8')
    p=dst/'native_resolved_dispatch.hpp';text=p.read_text('utf8')
    for f in ('damage','healthDamage'):
        old='static_cast<GdVal GdObj::*>(&Gd__gd_core__CoreDamageResult::f_'+f+')'
        assert text.count(old)==1;text=text.replace(old,'nullptr')
    # Retain the same boxed property interface for these two changed slots.
    marker='''    if(!function) {
        if(ctx.native_resolved_collect)native_inline_property_hit(1);'''
    assert text.count(marker)==1
    text=text.replace(marker,'''    if(!function) {
        if(row->metadata==&META_Gd__gd_core__CoreDamageResult && (slot==7 || slot==52)) {
            auto* result=static_cast<const Gd__gd_core__CoreDamageResult*>(object);
            gd::damage_state::hit(6);
            out=slot==7?GdVal(result->f_damage):GdVal(result->f_healthDamage);
            if(ctx.native_resolved_collect) {native_inline_property_hit(0);if(slot>=32)native_inline_hot_slot_hit(1);}
            return true;
        }
        if(ctx.native_resolved_collect)native_inline_property_hit(1);''')
    p.write_text(text,encoding='utf8')
    # Native writes/reads for the pure reset and hit predicates. Mixed numeric
    # operations and callbacks keep their original evaluation and coercion.
    p=dst/'gen/shards/shard_09.cpp';text=p.read_text('utf8')
    for f,t in NARROW.items():
        value='gd::gd_coerce_bool(gd::GdVal::from_bool(false))' if t=='Bool' else 'gd::gd_coerce_int(gd::GdVal::from_int(0LL))'
        start=text.index('gd::GdVal Gd__gd_core__CoreDamageResult::fn_reset(');end=text.index('\n}',start)
        body=text[start:end];old='this->f_'+f+' = '+value+';'
        # damageReduction intentionally survives reset in the baseline.
        if f=='damageReduction':assert old not in body;continue
        assert body.count(old)==1;body=body.replace(old,'this->f_'+f+'.reset_native();');text=text[:start]+body+text[end:]
    start=text.index('gd::GdVal Gd__gd_core__CoreDamageResult::fn_hasHit(');end=text.index('\n}',start)
    body=text[start:end];assert body.count('return this->f_hit;')==1
    body=body.replace('return this->f_hit;','return gd::GdVal::from_bool(this->f_hit.native());');text=text[:start]+body+text[end:]
    p.write_text(text,encoding='utf8')
    save('plan.json',dict(baseline_production_dll=EXPECTED,scope='CoreDamageResult: 3 int64 and 2 bool fields single-authority native storage; full original combat loop and callbacks retained.',
        no_deployment=True,no_full_rewrite=True,full_fresh_normal_pair=True,no_pgo_at_prototype_stage=True,
        predeclared_timing='12 balanced ABBA/BAAB quads, each arm all 200 duration-stratified original replays, single fixed CPU2, no added samples after outcome.',
        semantic_gate='Both ordinary DLLs must equal CEA fixed200 complete BattleResult signature; affected event streams and field boundary tests before timing.',
        counts_separate_from_timing=True,original_manifest_sha256=sha(SRC.parent/'source_before_build.json'),
        snapshots={label:inventory(WORK/(label+'_src')) for label in ('baseline','compact')}))
    boundary();print('Prepared source audit and bounded state prototype',flush=True)

def repair_preflight():
    # Preserve the first compiler failure; no performance samples exist yet.
    old=WORK/'build_preflight_r1';old.mkdir();shutil.copyfile(WORK/'plan.json',old/'plan.json')
    for path in WORK.glob('*_normal_compile.log'):shutil.move(path,old/path.name)
    shutil.move(WORK/'normal_build_started.json',old/'normal_build_started.json')
    for label in ('baseline','compact'):
        p=WORK/(label+'_src')/'engine_wrapper.cpp';text=p.read_text('utf8')
        assert text.count('#include "native_damage_state.hpp"')==1
        text=text.replace('#include "native_damage_state.hpp"','#include "native_damage_state.hpp"\n#include "gen/hdrs/Gd__gd_core__CoreDamageResult.hpp"')
        p.write_text(text,encoding='utf8')
        (WORK/(label+'_src')/'native_damage_state.hpp').write_text(HEADER,encoding='utf8')
    p=WORK/'compact_src/native_resolved_dispatch.hpp';text=p.read_text('utf8')
    mark='bool try_native_resolved_property(BattleCtx& ctx,GdObj* object,SymId prop,GdVal& out) {'
    assert text.count(mark)==1
    text=text.replace(mark,mark+'\n    static_assert(native_property_slots[SYM_GEN_damage_1518]==7 && native_property_slots[SYM_GEN_healthDamage_1519]==52);')
    p.write_text(text,encoding='utf8')
    plan=json.loads((WORK/'plan.json').read_bytes());plan['snapshots']={label:inventory(WORK/(label+'_src')) for label in ('baseline','compact')}
    plan['preflight_repair']='Diagnostic sizeof export needed the concrete result header; added to both variants. Explicit type_traits include and property-slot static assertions added before any successful builds or timing.'
    save('plan.json',plan);boundary()

def amend_counter_flag():
    # Baseline compilations are independent. Amend the compact image before
    # any compact task begins; never rewrite a header used by an active task.
    assert not list(WORK.glob('compact_*_normal_compile.log'))
    scopes=list(Path('D:/CodexNativeBuilds/work').glob('damage_state_prototype-build-*'));assert len(scopes)==1
    live=scopes[0]/'compact/src/native_damage_state.hpp'
    frozen=WORK/'compact_src/native_damage_state.hpp'
    assert sha(live)==sha(frozen)
    old=frozen.read_text('utf8');mark='inline thread_local bool collect=false;';assert old.count(mark)==1
    amended=old.replace(mark,'// Global opt-in checked before touching any TLS counter; diagnostic use is single-threaded.\ninline bool collect=false;')
    save('counter_flag_before_candidate_compile.json',dict(reason='Avoid TLS lookup on the disabled instrumentation path.',
        old_header_sha256=sha(frozen),no_compact_compile_task_started=True,build_scope=str(scopes[0]),old_plan_sha256=sha(WORK/'plan.json')))
    (WORK/'counter_flag_original_header.hpp').write_text(old,encoding='utf8')
    frozen.write_text(amended,encoding='utf8');live.write_text(amended,encoding='utf8')
    assert not list(WORK.glob('compact_*_normal_compile.log'))
    plan=json.loads((WORK/'plan.json').read_bytes());plan['snapshots']['compact']=inventory(WORK/'compact_src')
    plan['counter_flag_amendment']='Before the first compact compilation, changed only its disabled diagnostic gate to a global flag, so TLS counters are touched only during diagnostics. Baseline diagnostic exports retain the original flag and are not used in timing.'
    save('plan.json',plan);boundary()

def build():
    boundary();plan=json.loads((WORK/'plan.json').read_bytes())
    session=Path(os.environ['NATIVE_BUILD_SESSION']);cxx='D:/mingw64/bin/g++.exe'
    psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    # Complete fresh compilation for both schemas in this single managed scope.
    tasks=[];receipts={};start=time.perf_counter()
    for label in ('baseline','compact'):
        src=WORK/(label+'_src');assert inventory(src)==plan['snapshots'][label]
        target=session/label;shutil.copytree(src,target/'src');(target/'obj').mkdir()
        sources=[target/'src/gd_rt.cpp',target/'src/engine_wrapper.cpp',target/'src/gen/sym_ids.cpp',target/'src/gen/register_all.cpp',*sorted((target/'src/gen/shards').glob('*.cpp'))]
        receipts[label]=dict(source_sha256=plan['snapshots'][label],objects={},sources=sources,root=target)
        for source in sources:tasks.append((label,source,target/'obj'/(source.stem+'.o')))
    flags=['-O3','-std=c++20','-march=skylake','-ffp-contract=off','-Wno-invalid-offsetof','-w']
    save('normal_build_started.json',dict(flags=flags,units_per_schema=20,workers=2,pgo=False,started_unix=time.time()))
    failed=threading.Event()
    def compile_one(row):
        if failed.is_set():raise RuntimeError('Cancelled after earlier compiler failure')
        label,source,obj=row;log=WORK/(label+'_'+source.stem+'_normal_compile.log')
        try:
            with log.open('wb') as stream:subprocess.run([cxx,*flags,'-I',str(receipts[label]['root']/'src'),'-c',str(source),'-o',str(obj)],stdout=stream,stderr=subprocess.STDOUT,check=True)
        except Exception:
            failed.set();raise
        return label,source.stem,sha(obj)
    with ThreadPoolExecutor(max_workers=2) as pool:
        for job in as_completed([pool.submit(compile_one,t) for t in tasks]):
            label,name,digest=job.result();receipts[label]['objects'][name]=digest;print('compiled',label,name,flush=True)
    output={}
    for label,r in receipts.items():
        objects=[r['root']/'obj'/(s.stem+'.o') for s in r['sources']];dll=r['root']/'bundle.dll'
        with (WORK/(label+'_normal_link.log')).open('wb') as stream:subprocess.run([cxx,*flags,'-shared','-static','-o',str(dll),*map(str,objects)],stdout=stream,stderr=subprocess.STDOUT,check=True)
        shutil.copyfile(dll,WORK/(label+'.dll'));output[label]=dict(dll_sha256=sha(dll),object_sha256=r['objects'],all_units_fresh=True)
    save('normal_build.json',dict(variants=output,flags=flags,wall_s=time.perf_counter()-start,performance_scope='Matched ordinary builds only; not a comparison of production PGO versus ordinary.',deployment=False))
    boundary();print('Both fresh ordinary schemas linked',flush=True)

def main():
    parser=argparse.ArgumentParser();parser.add_argument('phase',choices=('prepare','repair_preflight','amend_counter_flag','build'));args=parser.parse_args()
    {'prepare':prepare,'repair_preflight':repair_preflight,'amend_counter_flag':amend_counter_flag,'build':build}[args.phase]()
if __name__=='__main__':main()
