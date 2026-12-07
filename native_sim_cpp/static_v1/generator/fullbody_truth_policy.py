"""Exact195 private Null|Bool field truth quotient;no public nullable Bool API."""
import copy
import json
from pathlib import Path
import frontend as F
import typed_pass as T

POLICY='fullbody_active_truth'
OWNER='gd_core_items/Exclusive/FullBodyProtection.gd'
ITEM='gd_core_items/Item.gd'
CORE='gd_core/CoreItem.gd'
CTX='gd_core/CoreContext.gd'
FIELD=OWNER+'::active'
INITIAL_KIND='NullProjectedToBoolTruth'
UNIVERSE='6cccf196a7abb1192a751f88e3da657d329ba30873c404d558b3aa84dc13fe0c'
SOURCES={OWNER:'e5346a2e5d4c4e8b80096be4d29cd594d8f0719f3ee85e4368ec68c9df8cde28',
 ITEM:'4aeeab99c134462ba5abc80157ee7b676a17c644f1993d86dcd6c14f6300217e',
 CORE:'c7bd691b0e9236455b3567ce7287765d85e00f66b9bdcb20787759ead8f2277e',
 CTX:'954ea31ddab87ccd11b8c3d57c7951934c7b0d556c1493c47a13c0c12066e2f5'}
DECLS={OWNER:'68b33443beb912c086cdcd8f8bb245cf1910120012d9c26899f53575792ba476',
 ITEM:'f69432a18bb9bfb49825794377e993299848e45a989be20df4c201fcc428b972',
 CORE:'4707dc95d98f6a6a9045cfbcd87acc872f2d85ee57e11275af57dad9fb0f2b23',
 CTX:'b75fb73dd2b515eaa781d2d5f32465d8918cf79dfa9a69fd6ac6a0d13fdeb142'}
IDENTITIES={'recipe_sha256':'a86b0a56e25929e07fd42bf6f25a3b899dc7b446e079c8592c3227a66de71003',
 'parser_effective_sha256':'fdc56fd699aca95d38eed5f7b959c3201e8da122b43bf0ec2b34895b708e8b04',
 'target_dll_sha256':'3539cf4415f7f96053a3635417354801e5e9076b77a8cf67c92149bbc66920a5'}
ENTRY_SHA='22d2a06ea4d57dd807d7f5398de4748f8ba0d951aff15d77d0d29840ab29d62d'
COOLDOWN_DISPATCH={'args':[],'cpp':'h.rule_item_cooldown_effect({recv})',
 'external_entry_required':['doCooldownEffect'],'result':'void'}
BINDINGS={('calls',CORE+'::prepare'):'4edf5b1c3b388748102c20acfed35ce3870900e0a7369c1ec8116a5f8f20e95f',
 ('calls',CORE+'::_readyInit'):'c51d7988a2799cb5dcf76a108eb6944438745d26c5d1c7473d9c926c4610d0a4',
 ('calls',ITEM+'::_readyInit'):'c51d7988a2799cb5dcf76a108eb6944438745d26c5d1c7473d9c926c4610d0a4',
 ('fields',CORE+'::inventory'):'90e768f7c7a4599b321a6b2957e712b45510e228812408ebf98532aca8ab27ca'}
# A remade JSON proof must not authorize a changed frozen truth implementation,
# reflective surface,input ABI,or observer which starts exporting privateactive.
FROZEN={
 'static_v1/kernel_api.cpp':'26c3f336013fcddec8ded29c0a5db87a75e82379145204eb6423acbcd56736a5',
 'versions/1.1.10/gen/shards/shard_07.cpp':'e04cd30a7943699b237e4146ea0a4d457243c2888e885c5ca05947dccb3cfff2',
 'versions/1.1.10/gd_rt.hpp':'06fa03f13b844179debf66160dae988a4632b3a8f1dbd256204ddb8561b357f1',
 'versions/1.1.10/gd_rt.cpp':'4b1ed4ea1fff8b3fd4d4d9d20fcb95ff7bf50f7ee5da2dfe422ed3aa86e76167',
 'versions/1.1.10/engine_wrapper.cpp':'e79389c751de59867441d19ef42c54cf67b4f00c38f34d5929f8c2bea5c0fac5',
 'static_v1/runtime/assembly_schema.hpp':'62b49fb3566f506eb3348fc2eedef4c6fb913f5c8bc198029cca44be9189b020',
 'static_v1/runtime/assembly_observation.hpp':'27b1f31bc936ef32fc107a1fc9c732c6c546e81000baa7773009359152d72b8d',
 'static_v1/runtime/assembly_oracle.hpp':'e53b1493222d4b778aff620e31840c8c542b69226db97e91cf522d84a71127f7',
 'stage0/packed_input.hpp':'8808bc7b0b8b45f18f5eae0aca6bd13e95e0ec5036c7ad7543d38b18fe69821d',
 'static_v1/runtime/abi.hpp':'17fb9186e849add3f00b8ac17c7dc93d4c96bdbf5522a130d498dca98df2505e'}
FILES=('static_v1/generator/state_layout.py','static_v1/generator/compile_rules.py',
 'static_v1/generator/typed_pass.py','static_v1/generator/frontend.py',
 'static_v1/generator/host_methods.inc','static_v1/generator/prepare_dispatch_atoms.inc',
 'static_v1/runtime/lifecycle.hpp','static_v1/runtime/core_lifecycle.inc',
 'static_v1/runtime/core_runtime.hpp','static_v1/runtime/input_view.hpp',
 'static_v1/runtime/active_storage.hpp','static_v1/runtime/battle_state.hpp')

def digest(v):
    return F.sha(json.dumps(F.serialize(v),sort_keys=True,separators=(',',':'),allow_nan=False).encode())

def fail(message):raise T.Unsupported(POLICY,message)

def nodes(program):
    if digest({o:F.sha(s.encode())for o,s in program.sources.items()})!=UNIVERSE:
        fail('complete effective Source/observer universe differs')
    if any(program.identities.get(k)!=v for k,v in IDENTITIES.items()):
        fail('actual Source factory/parser/frozen reference identity differs')
    for o,h in SOURCES.items():
        if (o not in program.classes or program.classes[o].source!=o or
            F.sha(program.sources[o].encode())!=h or digest(program.classes[o].decl)!=DECLS[o] or
            program.by_name.get(Path(o).stem)!=o or program.by_tree[o.split('/')[0]].get(Path(o).stem)!=o):
            fail('actual Source/class/MRO resolution differs:'+o)
    if program.lineage(OWNER)!=[OWNER,ITEM,CORE] or [o for o in program.classes if OWNER in program.lineage(o)]!=[OWNER]:
        fail('only actual195 leaf,without descendants,is authorized')
    decl=[v for v in program.classes[OWNER].decl.vars if v.name=='active']
    if (len(decl)!=1 or decl[0].is_const or decl[0].init is not None or decl[0].type_ann is not None or
        program.fields(OWNER)['active'][0]!=OWNER):fail('unannotated owned Source-Null declaration required')
    inventory=[];writers=[];reads=[];attrs=[];strings=[]
    for o,info in program.classes.items():
        for fn in info.decl.funcs:
            for n,path,parent in F.walk(fn.body):
                kind=type(n).__name__
                if kind=='AttrExpr'and n.attr=='active':attrs.append([o,fn.name,path,digest(n)])
                if kind=='LitExpr'and n.kind=='str'and n.val=='active':strings.append([o,fn.name,path])
                if o!=OWNER or kind!='IdentExpr'or n.name!='active':continue
                # Exact full class hash closes local/parameter shadowing too.
                iswrite=type(parent).__name__=='AssignStmt'and parent.target is n
                inventory.append([fn.name,path,'write'if iswrite else'truth',digest(parent)])
                if iswrite:
                    value=parent.val
                    if (parent.op!='='or type(value).__name__!='LitExpr'or value.kind!='bool'or
                        type(value.val)is not bool):fail('only three original literalBool writes admitted')
                    writers.append([fn.name,path,value.val,digest(parent)])
                else:
                    if (fn.name!='onPrepare'or type(parent).__name__!='IfStmt'or
                        parent is not program.method(OWNER,'onPrepare')[1].body[1]or
                        parent.branches[0][0]is not n):fail('active may only be consumed by original if truth')
                    reads.append([fn.name,path,digest(n)])
    if [(m,path,val)for m,path,val,_ in writers]!=[
        ('onRemoveFromInventory','$[0].target',False),
        ('checkItems','$[4].branches[0][1][0].target',True),
        ('checkItems','$[4].else_body[0].target',False)]or len(reads)!=1:
        fail('complete actual private field read/write inventory differs')
    if [(o,m,path)for o,m,path,_ in attrs]!=[
        (CTX,'tickMotion','$[3].body[2].else_body[2].val'),
        (CORE,'_tickChargePath','$[2].target')]or strings:
        fail('foreign active observer/writer/string reflection requires new proof')
    return {'declaration':digest(decl[0]),'inventory':inventory,'writers':writers,
            'truth_read':reads[0],'external_charge_attrs':attrs,'active_string_observers':strings}

def make_policy(program,contract):
    facts=nodes(program)
    methods={fn.name for fn in program.classes[OWNER].decl.funcs}
    protected={OWNER+'::'+m for m in methods}|{ITEM+'::getData',ITEM+'::setData'}
    generic=methods|{'item::'+m for m in methods}|{'active','item::active'}
    for v in program.classes[OWNER].decl.vars:
        if OWNER+'::'+v.name in contract.get('fields',{}):fail('all own state must remain canonical generated fields')
    for section in ('calls','literal_methods','literal_calls','static_calls','entries','helper_signatures','attributes','fields','literal_signal_emits'):
        for key,rows in contract.get(section,{}).items():
            if section=='calls'and key=='item::doCooldownEffect':
                if rows!=COOLDOWN_DISPATCH:fail('existing generic cooldown must dispatch real generated body')
                continue
            for row in rows if isinstance(rows,list)else[rows]:
                target=str(row.get('owner'))+'::'+str(row.get('method',key.rsplit('::',1)[-1]))if isinstance(row,dict)else''
                if (key in protected|{FIELD,OWNER+'::blockAmp',OWNER+'::damReduction'} or
                    key in generic or isinstance(row,dict)and(row.get('source_method')in protected|{FIELD}or target in protected|{FIELD})):
                    fail('Source business/observer cannot be replaced by Host alias')
    entries=contract.get('entry_points',{})
    import chess_protocol_policy as Chess
    resolved={k:v for k,v in entries.items()if program.method(OWNER,v.get('method',k)) and not Chess.authorize_entry_extension(contract,k,v)}
    if digest(resolved)!=ENTRY_SHA:fail('actual195 resolvable entry set/signatures/remaps differ')
    for key,row in entries.items():
        if isinstance(row,dict)and(row.get('source_method')in protected or str(row.get('owner'))+'::'+str(row.get('method',''))in protected):
            fail('new entry observer/business aliases forbidden')
    for (section,key),h in BINDINGS.items():
        if digest(contract.get(section,{}).get(key))!=h:fail('actual ready/prepare/inventory primitive differs:'+key)
    runtime=list(json.loads(F.RUNTIME.read_bytes())['items'].values())
    if [i for i,r in enumerate(runtime)if r['script'].removeprefix('res://')==OWNER]!=[195]:
        fail('only actual registry195 is authorized')
    for rel,h in FROZEN.items():
        if F.sha((F.ROOT/'native_sim_cpp'/rel).read_bytes())!=h:fail('frozen truth/reflection/observer/input domain changed:'+rel)
    return {'enabled':True,'field':FIELD,'domain':'exact195_private_source_Null_or_Bool_truth_only',
      'Source_initial_kind':'Null','physical_type':'bool','physical_initializer':False,'initial_kind':INITIAL_KIND,
      'sources':copy.deepcopy(SOURCES),'class_ast_sha256':copy.deepcopy(DECLS),'Source_universe_sha256':UNIVERSE,
      'factory':copy.deepcopy(IDENTITIES),'field_facts':facts,'entry_sha256':ENTRY_SHA,
      'frozen_files':[{'path':'native_sim_cpp/'+p,'sha256':h}for p,h in FROZEN.items()],
      'implementation_files':[{'path':'native_sim_cpp/'+p,'sha256':F.sha((F.ROOT/'native_sim_cpp'/p).read_bytes())}for p in FILES],
      'boundary':'q(Null)=false,q(Boolb)=b;only exact original private if read,three original Bool writes. No guaranteed assignment,reset atprepare,public Bool getter,tag export or arbitraryreflection equivalence. SourceNull retained in audit. Original business remains standard Lowerer.'}

def validate(program,contract):
    proof=contract.get(POLICY)
    if not isinstance(proof,dict)or proof.get('enabled')is not True or proof!=make_policy(program,contract):
        fail('complete exact195 truth projection proof missing/off/drifted')

def initializer(program,contract,key,typ):
    if key!=FIELD:return None # unrelated field retains existing strict Null behavior
    if typ!='bool':fail('exact195 field needs inferred Bool writer family')
    validate(program,contract)
    return T.Value('bool','literal',data=False)
