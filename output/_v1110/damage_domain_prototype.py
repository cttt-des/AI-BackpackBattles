"""Bounded domain-consumer experiment; production and prior evidence are read-only."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import threading
import time

import psutil

STAGE = Path(__file__).resolve().parent
ROOT = STAGE.parents[1]
WORK = STAGE / 'native_perf50/damage_domain_consumers_20261129'
PREV = STAGE / 'native_perf50/damage_state_prototype_20261128'
CONTROL = STAGE / 'native_perf50/damage_consumers_20261128'
CEA = 'cea3c1c81a9294e05f0aac3b609ee4e474aa7019a1bf766ad12c22d876fe4b52'
FLAGS = ['-O3', '-std=c++20', '-march=skylake', '-ffp-contract=off', '-w']


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save(name, value):
    (WORK / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf8')


def inventory(directory):
    return {p.relative_to(directory).as_posix(): sha(p) for p in sorted(directory.rglob('*'))
            if p.is_file() and p.suffix not in ('.dll', '.dylib', '.o', '.pyc') and '__pycache__' not in p.parts}


def boundary():
    data = json.loads((WORK / 'boundary_before.json').read_bytes())
    assert subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip() == data['head']
    entries = subprocess.check_output(['git', 'ls-files', '--stage', '-z'], cwd=ROOT)
    assert hashlib.sha256(entries).hexdigest() == data['index_sha256']
    assert all(sha(ROOT / name) == digest for name, digest in data['protected'].items())


def replace(text, old, new, count=1):
    assert text.count(old) == count, (old[:180], text.count(old), count)
    return text.replace(old, new)


HEADER = r'''#pragma once
#include "gd_rt.hpp"
#include <bit>
#include <cstdlib>
#include <type_traits>
namespace gd::damage_state {
enum Phase : unsigned { Other, Initialize, Producer, Listener, Log, Predicate, Property, PhaseCount };
inline bool collect=false;
inline thread_local uint64_t counters[256]{};
#ifdef GD_DAMAGE_DOMAIN_DIAGNOSTICS
inline thread_local unsigned phase=Other;
inline thread_local unsigned consumer=0;
inline void hit(unsigned i) {
    if(collect) {
        ++counters[i];
        if(i<12){++counters[16+phase*16+i];++counters[128+consumer*16+i];}
    }
}
struct Scope {
    unsigned previous,previous_consumer;
    explicit Scope(unsigned next):previous(phase),previous_consumer(consumer){
        phase=next;
        if(next==Producer)consumer=1;else if(next==Listener)consumer=2;else if(next==Log)consumer=3;
    }
    ~Scope(){phase=previous;consumer=previous_consumer;}
};
#else
inline void hit(unsigned){}
struct Scope { explicit Scope(unsigned){} };
#endif
template<bool Boolean> struct Scalar {
    using T=std::conditional_t<Boolean,bool,int64_t>;
    T value=0;
    Scalar& operator=(const GdVal& v) {
        hit(Boolean?3:1);
        if(v.kind!=(Boolean?GdVal::Kind::Bool:GdVal::Kind::Int)){hit(8);std::abort();}
        if constexpr(Boolean)value=v.b;else value=v.i;
        return *this;
    }
    operator GdVal() const {
        hit(Boolean?2:0);
        if constexpr(Boolean)return GdVal::from_bool(value);else return GdVal::from_int(value);
    }
    T native() const {hit(4);return value;}
    void store_native(T next){hit(7);value=next;}
    void reset_native(){hit(5);value=0;}
};
using Int=Scalar<false>;using Bool=Scalar<true>;
static_assert(sizeof(Int)==8 && sizeof(Bool)==1);
inline int64_t subtract_int(int64_t a,int64_t b) {
    return std::bit_cast<int64_t>(uint64_t(a)-uint64_t(b));
}
}
'''


def prepare():
    assert not WORK.exists(), 'Never overwrite a prior experiment'
    WORK.mkdir(parents=True)
    protected = ['README.md', '.gitignore', '.gitattributes', 'pyproject.toml',
                 'gd_core_py/_rt.py', 'gd_core_py/_godot_sort.py',
                 'native_sim_cpp/native_sim/gd_rt.cpp', 'native_sim_cpp/native_sim/gen/shards/shard_11.cpp',
                 'native_sim_cpp/tools/gd_to_cpp.py', 'native_sim_cpp/native_sim/native_godot_sort.hpp',
                 'oracle/Items/Item.gd', 'dist/native_1_1_10/libgdcore.dll',
                 'backpack_native/libgdcore.dll', 'output/_v1110/sim_native/native_sim_cpp/native_sim/libgdcore.dll',
                 'docs/validation/native_1_1_10_source.json']
    save('boundary_before.json', dict(head=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
         index_sha256=hashlib.sha256(subprocess.check_output(['git', 'ls-files', '--stage', '-z'], cwd=ROOT)).hexdigest(),
         protected={name: sha(ROOT / name) for name in protected}))
    assert sha(ROOT / 'dist/native_1_1_10/libgdcore.dll') == CEA
    source_manifest = json.loads((ROOT / 'docs/validation/native_1_1_10_source.json').read_bytes())['files']
    assert inventory(ROOT / 'native_sim_cpp/versions/1.1.10') == source_manifest
    # Freeze scope and decision rules before making the candidate.
    save('scope_plan.json', dict(production_dll_sha256=CEA, no_deployment=True, no_event_scheduler_change=True,
         state='The same CoreDamageResult object, five canonical scalar fields, unrestricted event/source/context fields unchanged',
         changes=['native bool consumers in producers/logging, internal listener predicates',
                  'two proven integer producer operations and live hit reads',
                  'boxed property adaptation only in existing empty-getter branches',
                  'compile diagnostic instrumentation completely out of timed builds'],
         retained=['generic method dispatch and bound listener semantics', 'original mixed arithmetic and comparisons',
                   'live reads after callbacks, RNG, frame/order/deferred behavior', 'all required log parameters and snapshots'],
         consistency='4800 existing actual-DLL field/FP/callback cases plus new consumer/alias/fallback cases; exact fixed200 results and event streams before timing',
         timing='Fresh matched ordinary baseline/candidate; fresh diagnostic candidate, no reused objects. Independent same-DLL A/A before A/B using prior accepted protocol.',
         acceptance='Unchanged A/A thresholds; freeze A/B null-envelope decision before its first sample. No consistency tolerance or sample deletion.',
         release='Prototype evidence only; any credible ordinary gain requires fresh formal PGO and optimization-enabled full2604 before deployment',
         prior_control_plan_sha256=sha(CONTROL / 'independent_aa_plan.json'),
         prior_conversion_evidence_sha256=sha(CONTROL / 'consumer_attribution.json')))
    old_plan = json.loads((PREV / 'plan.json').read_bytes())
    for label, origin in [('baseline', 'baseline'), ('domain', 'compact')]:
        source = PREV / (origin + '_src')
        actual = inventory(source)
        expected = {n: h for n, h in old_plan['snapshots'][origin].items()
                    if not n.endswith(('.dll', '.dylib', '.o', '.pyc')) and '__pycache__' not in n}
        assert actual == expected, origin
        target = WORK / (label + '_src')
        shutil.copytree(source, target, ignore=shutil.ignore_patterns('*.dll', '*.dylib', '*.o', '__pycache__'))
        (target / 'native_damage_state.hpp').write_text(HEADER, encoding='utf8')
        path = target / 'engine_wrapper.cpp'
        text = path.read_text('utf8')
        text = replace(text, 'return i<12?gd::damage_state::counters[i]:0;', 'return i<256?gd::damage_state::counters[i]:0;')
        path.write_text(text, encoding='utf8')
    make_domain(WORK / 'domain_src')
    save('source_manifest.json', {name: inventory(WORK / (name + '_src')) for name in ('baseline', 'domain')})
    boundary()
    print('Frozen source, scope and consistency contract prepared', flush=True)


def make_domain(source):
    changes = []
    path = source / 'gen/hdrs/Gd__gd_core__CoreDamageResult.hpp'
    text = path.read_text('utf8')
    methods = ['triggerOnHit', 'triggerOnDamaged', 'triggerOnMeleeAttacked', 'triggerOnAttacked',
               'canTriggerSpikes', 'canTriggerVampirism']
    additions = '''
    bool domain_hasHit(){return this->f_hit.native();}
    bool domain_wasCriticalHit(){
        if(this->rt_ctx_->native_event_kernel)return this->domain_hasHit() && this->f_critical.native();
        return gd::gd_truth(this->fn_wasCriticalHit(nullptr,0));
    }
    void domain_subtractReduction(){
        this->f_damage.store_native(gd::damage_state::subtract_int(this->f_damage.native(),this->f_damageReduction.native()));
    }
    void domain_copyHealthDamage(){this->f_healthDamage.store_native(this->f_damage.native());}
'''
    additions += ''.join('    bool domain_' + name + '();\n' for name in methods)
    text = replace(text, '    gd::GdVal fn_reset(', additions + '    gd::GdVal fn_reset(')
    text = '#define GD_DAMAGE_DOMAIN_MODEL 1\n' + text
    path.write_text(text, encoding='utf8')

    path = source / 'gen/shards/shard_09.cpp'
    text = path.read_text('utf8')
    # Private bool entrypoints retain the original short-circuit order and the
    # original GdVal arithmetic/comparisons and DamageSource callbacks.
    private = []
    for name in methods:
        start = text.index('gd::GdVal Gd__gd_core__CoreDamageResult::fn_' + name + '(')
        begin = text.index('    if (gd_ctx.native_event_kernel) {\n', start)
        end = text.index('\n    }', begin)
        old = text[begin:end]
        expression = re.search(r'\n    return (.*);\n', old).group(1)
        expression = expression.replace('gd::native_scalar_truth(this->fn_hasHit(nullptr, 0))', 'this->domain_hasHit()')
        private.append('bool Gd__gd_core__CoreDamageResult::domain_' + name + '(){\n'
                       '    gd::BattleCtx& gd_ctx=*this->rt_ctx_;\n'
                       '    if(!gd_ctx.native_event_kernel)return gd::native_scalar_truth(this->fn_' + name + '(nullptr,0));\n'
                       '    return gd::native_scalar_truth(' + expression + ');\n}\n')
        new = '    if (gd_ctx.native_event_kernel) {\n    return gd::GdVal::from_bool(this->domain_' + name + '());\n    return gd::GdVal::null();'
        text = text[:begin] + new + text[end:]
    old = 'return (gd::native_scalar_truth(this->fn_hasHit(nullptr, 0)) ? gd::GdVal::from_bool(gd::native_scalar_truth(this->f_critical)) : gd::GdVal::from_bool(false));'
    text = replace(text, old, 'return gd::GdVal::from_bool(this->domain_wasCriticalHit());')
    text += '\n' + '\n'.join(private)
    path.write_text(text, encoding='utf8')

    path = source / 'native_event_kernel.hpp'
    text = path.read_text('utf8')
    text += '''
template<bool (Gd__gd_core__CoreDamageResult::*Method)()>
inline bool native_damage_truth_call(gd::BattleCtx& ctx,const gd::GdVal& value,gd::SymId method){
    if(value.kind==gd::GdVal::Kind::Obj && value.obj && native_event_type_ok<Gd__gd_core__CoreDamageResult>(ctx,value)){
        gd::damage_state::hit(11);
        return (static_cast<Gd__gd_core__CoreDamageResult*>(value.obj)->*Method)();
    }
    return gd::native_scalar_truth(gd::call_method(ctx,value,method,nullptr,0));
}
'''
    path.write_text(text, encoding='utf8')
    for path in (source / 'gen/shards').glob('*.cpp'):
        text = path.read_text('utf8')
        before = text
        pattern = (r'gd::native_scalar_truth\(native_event_call<Gd__gd_core__CoreDamageResult, '
                   r'&Gd__gd_core__CoreDamageResult::fn_(hasHit|wasCriticalHit|' + '|'.join(methods) + r')>'
                   r'\(gd_ctx, (\w+), (SYM_GEN_\w+), nullptr, 0\)\)')
        text, n = re.subn(pattern, lambda m: 'native_damage_truth_call<&Gd__gd_core__CoreDamageResult::domain_' + m[1] + '>(gd_ctx, ' + m[2] + ', ' + m[3] + ')', text)
        if n: changes.append(dict(file=path.name, native_bool_call_sites=n))
        if text != before: path.write_text(text, encoding='utf8')

    path = source / 'gen/shards/shard_02.cpp'
    text = path.read_text('utf8')
    marker = '    gd::GdVal lv_damageRes = native_event_new<Gd__gd_core__CoreDamageResult>(gd_ctx, nullptr, 0);'
    text = replace(text, marker, marker + '\n    auto* domain_result=static_cast<Gd__gd_core__CoreDamageResult*>(lv_damageRes.obj);')
    hit = 'gd::native_scalar_truth(native_event_get<Gd__gd_core__CoreDamageResult, &Gd__gd_core__CoreDamageResult::f_hit>(gd_ctx, lv_damageRes, SYM_GEN_hit_1520))'
    text = replace(text, hit, 'domain_result->domain_hasHit()', 2)
    old = 'native_event_set<Gd__gd_core__CoreDamageResult>(gd_ctx, lv_damageRes, SYM_GEN_damage_1518, gd::gd_sub(native_event_get<Gd__gd_core__CoreDamageResult, &Gd__gd_core__CoreDamageResult::f_damage>(gd_ctx, lv_damageRes, SYM_GEN_damage_1518), native_event_get<Gd__gd_core__CoreDamageResult, &Gd__gd_core__CoreDamageResult::f_damageReduction>(gd_ctx, lv_damageRes, SYM_GEN_damageReduction_1063)));'
    text = replace(text, old, 'domain_result->domain_subtractReduction();')
    old = 'native_event_set<Gd__gd_core__CoreDamageResult>(gd_ctx, lv_damageRes, SYM_GEN_healthDamage_1519, native_event_get<Gd__gd_core__CoreDamageResult, &Gd__gd_core__CoreDamageResult::f_damage>(gd_ctx, lv_damageRes, SYM_GEN_damage_1518));'
    text = replace(text, old, 'domain_result->domain_copyHealthDamage();')
    path.write_text(text, encoding='utf8')

    # Reuse the previously audited row. Only an already empty property slot
    # reaches this adapter; ordinary member-pointer hits gain no new branch.
    path = source / 'native_inline_dispatch.hpp'
    text = path.read_text('utf8')
    declaration = 'bool try_native_resolved_property(BattleCtx&,GdObj*,SymId,GdVal&);'
    text = replace(text, declaration, declaration + '\nbool native_damage_domain_property(GdObj*,const NativeMethodRow*,int,GdVal&);')
    marker = '            if(ctx.native_resolved_collect)native_inline_property_hit(1);\n            return gd::get_prop(ctx,recv,prop);'
    text = replace(text, marker, '''            GdVal domain_value;
            if(native_damage_domain_property(recv.obj,row,slot,domain_value)){
                if(ctx.native_resolved_collect){native_inline_property_hit(0);if(slot>=32)native_inline_hot_slot_hit(1);}
                return domain_value;
            }
''' + marker)
    path.write_text(text, encoding='utf8')
    path = source / 'native_resolved_dispatch.hpp'
    text = path.read_text('utf8')
    marker = 'bool try_native_resolved_property(BattleCtx& ctx,GdObj* object,SymId prop,GdVal& out) {'
    adapter = '''bool native_damage_domain_property(GdObj* object,const NativeMethodRow* row,int slot,GdVal& out){
    if(row->metadata!=&META_Gd__gd_core__CoreDamageResult || (slot!=7 && slot!=52))return false;
    gd::damage_state::Scope scope(gd::damage_state::Property);
    auto* result=static_cast<const Gd__gd_core__CoreDamageResult*>(object);
    gd::damage_state::hit(6);
    out=slot==7?GdVal(result->f_damage):GdVal(result->f_healthDamage);
    return true;
}
'''
    text = replace(text, marker, adapter + marker)
    start = text.index('        if(row->metadata==&META_Gd__gd_core__CoreDamageResult && (slot==7 || slot==52)) {')
    end = text.index('\n        if(ctx.native_resolved_collect)native_inline_property_hit(1);', start)
    text = text[:start] + '''        if(native_damage_domain_property(object,row,slot,out)){
            if(ctx.native_resolved_collect){native_inline_property_hit(0);if(slot>=32)native_inline_hot_slot_hit(1);}
            return true;
        }''' + text[end:]
    path.write_text(text, encoding='utf8')

    # Scopes and counters are inert empty C++ constructs unless the separate
    # diagnostic DLL is compiled with GD_DAMAGE_DOMAIN_DIAGNOSTICS.
    for path in (source / 'gen/shards').glob('*.cpp'):
        text = path.read_text('utf8')
        pattern = re.compile(r'(?m)^(?:gd::GdVal|void|bool) (Gd__\w+)::(\w+)\([^\n]*\)(?: const)? \{\n')
        matches = list(pattern.finditer(text))
        for match in reversed(matches):
            end = text.find('\n}', match.end())
            body = text[match.end():end]
            owner, method = match.groups()
            if owner == 'Gd__gd_core__CoreDamageResult':
                phase = 'Initialize' if method == 'init_fields' else 'Property' if method in ('get_prop', 'set_prop') else 'Predicate'
            elif 'lv_damageRes' in body:
                phase = 'Producer' if owner == 'Gd__gd_core__CoreCharacter' and method == 'fn_takeDamage' else 'Log' if owner == 'Gd__gd_core__CoreCombatLog' else 'Listener'
            else:
                continue
            extra = '    gd::damage_state::Scope damage_scope(gd::damage_state::' + phase + ');\n'
            if owner == 'Gd__gd_core__CoreDamageResult' and method in ['fn_hasHit', 'fn_wasCriticalHit'] + ['fn_' + x for x in methods]:
                extra += '    gd::damage_state::hit(10);\n'
                if method == 'fn_hasHit': extra += '    gd::damage_state::hit(200);\n'
            text = text[:match.end()] + extra + text[match.end():]
        path.write_text(text, encoding='utf8')
    save('transformation_sites.json', changes)


def repair_prepare():
    boundary()
    assert not (WORK / 'normal_build_started.json').exists()
    source = WORK / 'domain_src'
    original = inventory(PREV / 'compact_src')
    changed = {n: h for n, h in inventory(source).items() if original.get(n) != h}
    archive = WORK / 'prepare_preflight_r1'
    archive.mkdir()
    for name in changed:
        target = archive / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source / name, target)
        if name not in ('native_damage_state.hpp', 'engine_wrapper.cpp'):
            shutil.copyfile(PREV / 'compact_src' / name, source / name)
    save('prepare_preflight_r1.json', dict(reason='Property resolver declaration is in native_inline_dispatch.hpp, not gd_rt.hpp; corrected before any candidate compilation or measurement',
         preserved_partial_sources=changed, corrected_script_sha256=sha(__file__)))
    make_domain(source)
    save('source_manifest.json', {name: inventory(WORK / (name + '_src')) for name in ('baseline', 'domain')})
    boundary()
    print('Corrected preparation completed before compilation', flush=True)


def build():
    boundary()
    manifest = json.loads((WORK / 'source_manifest.json').read_bytes())
    assert all(inventory(WORK / (name + '_src')) == manifest[name] for name in manifest)
    memory = psutil.virtual_memory().available
    assert memory >= 3.2 * 2**30, 'Compiler headroom requires at least 3.2 GiB available'
    workers = 2 if memory >= 5 * 2**30 else 1
    psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    session = Path(os.environ['NATIVE_BUILD_SESSION'])
    variants = {}; started = time.perf_counter()
    for name, schema, diagnostic in [('baseline', 'baseline', False), ('domain', 'domain', False), ('diagnostic', 'domain', True)]:
        target = session / name
        sources = [target / 'src/gd_rt.cpp', target / 'src/engine_wrapper.cpp', target / 'src/gen/sym_ids.cpp',
                   target / 'src/gen/register_all.cpp',
                   *[target / 'src/gen/shards' / p.name for p in sorted((WORK / (schema + '_src/gen/shards')).glob('*.cpp'))]]
        flags = FLAGS + (['-DGD_DAMAGE_DOMAIN_DIAGNOSTICS=1'] if diagnostic else [])
        variants[name] = dict(root=target, sources=sources, flags=flags, objects={}, schema=schema)
    save('normal_build_started.json', dict(workers=workers, available_memory_bytes=memory,
         flags={n: v['flags'] for n, v in variants.items()}, units={n: len(v['sources']) for n, v in variants.items()},
         all_objects_fresh=True, diagnostic_separate=True, started_unix=time.time()))

    partial_path = WORK / 'normal_build_partial.json'
    receipt = json.loads(partial_path.read_bytes()) if partial_path.exists() else {}
    for name, variant in variants.items():
        schema = variant['schema']
        source_id = hashlib.sha256(json.dumps(manifest[schema], sort_keys=True).encode()).hexdigest()
        if name in receipt:
            previous = receipt[name]
            assert previous['source_id'] == source_id and previous['flags'] == variant['flags']
            assert previous['dll_sha256'] == sha(WORK / (name + '.dll'))
            previous['reused_verified_completed_DLL_not_object_cache'] = True
            print('reused completed DLL', name, flush=True)
            continue
        shutil.copytree(WORK / (schema + '_src'), variant['root'] / 'src')
        (variant['root'] / 'objects').mkdir()
        variant['sources'] = [variant['root'] / 'src/gd_rt.cpp', variant['root'] / 'src/engine_wrapper.cpp',
                              variant['root'] / 'src/gen/sym_ids.cpp', variant['root'] / 'src/gen/register_all.cpp',
                              *sorted((variant['root'] / 'src/gen/shards').glob('*.cpp'))]
        failed = threading.Event()

        def compile_one(source):
            if failed.is_set(): raise RuntimeError('Cancelled after compiler failure')
            obj = variant['root'] / 'objects' / (source.stem + '.o')
            command = ['D:/mingw64/bin/g++.exe', *variant['flags'], '-I', str(variant['root'] / 'src'), '-c', str(source), '-o', str(obj)]
            try:
                with (WORK / f'{name}_{source.stem}_compile.log').open('wb') as log:
                    subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, check=True)
            except Exception:
                failed.set(); raise
            return source.name, sha(obj)

        with ThreadPoolExecutor(max_workers=workers) as pool:
            for job in as_completed([pool.submit(compile_one, source) for source in variant['sources']]):
                unit, digest = job.result(); variant['objects'][unit] = digest
                print('compiled', name, unit, flush=True)
        dll = variant['root'] / 'bundle.dll'
        objects = [variant['root'] / 'objects' / (p.stem + '.o') for p in variant['sources']]
        with (WORK / f'{name}_link.log').open('wb') as log:
            subprocess.run(['D:/mingw64/bin/g++.exe', *variant['flags'], '-shared', '-static', '-o', str(dll), *map(str, objects)], stdout=log, stderr=subprocess.STDOUT, check=True)
        shutil.copyfile(dll, WORK / (name + '.dll'))
        receipt[name] = dict(dll_sha256=sha(dll), object_sha256=variant['objects'], flags=variant['flags'],
                             source_id=source_id, all_units_fresh=True)
        save('normal_build_partial.json', receipt)
        print('linked', name, flush=True)
    save('normal_build.json', dict(variants=receipt, wall_s=time.perf_counter()-started, ordinary_only=True,
         all_objects_fresh=True, source_manifest_sha256=sha(WORK / 'source_manifest.json'), compiler_sha256=sha('D:/mingw64/bin/g++.exe')))
    boundary()


def add_checks():
    boundary()
    assert not (WORK / 'normal_build_started.json').exists()
    before = json.loads((WORK / 'source_manifest.json').read_bytes())
    for label in ('baseline', 'domain'):
        assert inventory(WORK / (label + '_src')) == before[label]
        path = WORK / (label + '_src/engine_wrapper.cpp')
        text = path.read_text('utf8')
        text = '#include "native_event_kernel.hpp"\n' + text
        text += '''
extern "C" void gd_diag_domain_producer(gd::BattleCtx* ctx,gd::GdObj* object,int operation){
    auto* result=static_cast<Gd__gd_core__CoreDamageResult*>(object);
#ifdef GD_DAMAGE_DOMAIN_MODEL
    if(operation==0)result->domain_subtractReduction();else result->domain_copyHealthDamage();
#else
    auto value=gd::GdVal::from_obj(object);
    if(operation==0){
        auto difference=gd::gd_sub(result->f_damage,result->f_damageReduction);
        native_event_set<Gd__gd_core__CoreDamageResult>(*ctx,value,SYM_GEN_damage_1518,difference);
    }else native_event_set<Gd__gd_core__CoreDamageResult>(*ctx,value,SYM_GEN_healthDamage_1519,result->f_damage);
#endif
}
extern "C" int gd_diag_domain_predicate(gd::BattleCtx* ctx,const gd::GdVal* value,int method){
    switch(method){
'''
        names = ['hasHit', 'wasCriticalHit', 'triggerOnHit', 'triggerOnDamaged',
                 'triggerOnMeleeAttacked', 'triggerOnAttacked', 'canTriggerSpikes', 'canTriggerVampirism']
        source = (WORK / (label + '_src/gen/sym_ids.hpp')).read_text('utf8')
        for i, name in enumerate(names):
            symbol = re.search(r'\bSYM_GEN_' + name + r'_\d+\b', source).group()
            text += f'''    case {i}:
#ifdef GD_DAMAGE_DOMAIN_MODEL
        return native_damage_truth_call<&Gd__gd_core__CoreDamageResult::domain_{name}>(*ctx,*value,{symbol});
#else
        return gd::native_scalar_truth(native_event_call<Gd__gd_core__CoreDamageResult,&Gd__gd_core__CoreDamageResult::fn_{name}>(*ctx,*value,{symbol},nullptr,0));
#endif
'''
        text += '    default:std::abort();\n    }\n}\n'
        path.write_text(text, encoding='utf8')
    save('probe_exports_added.json', dict(no_compilation_or_performance_samples_yet=True,
         purpose='Actual-DLL producer and bool bridge checks, including foreign receivers, caller/object execution modes and FP state',
         before_source_manifest_sha256=sha(WORK / 'source_manifest.json')))
    save('source_manifest.json', {name: inventory(WORK / (name + '_src')) for name in ('baseline', 'domain')})
    print('Actual-DLL consumer probe entrypoints added', flush=True)


def syntax():
    boundary()
    session = Path(os.environ['NATIVE_BUILD_SESSION'])
    for name in ('baseline', 'domain'):
        source = WORK / (name + '_src')
        probe = session / (name + '.cpp')
        probe.write_text('#include "native_event_kernel.hpp"\n', encoding='utf8')
        with (WORK / (name + '_syntax.log')).open('wb') as log:
            subprocess.run(['D:/mingw64/bin/g++.exe', *FLAGS, '-I', str(source), '-fsyntax-only', str(probe)], stdout=log, stderr=subprocess.STDOUT, check=True)
    print('Header syntax passed', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('phase', choices=('prepare', 'repair_prepare', 'add_checks', 'syntax', 'build'))
    args = parser.parse_args()
    {'prepare': prepare, 'repair_prepare': repair_prepare, 'add_checks': add_checks, 'syntax': syntax, 'build': build}[args.phase]()
