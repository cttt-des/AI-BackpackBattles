"""Exact343 Null->Int15 descriptor dead-store under sealed inert readers.

The original write is NOT idempotent. No mutable descriptor or generic dead
write API is introduced. Root owns statement hook/global guards/integration.
"""
import copy,json
from pathlib import Path
import frontend as F
import typed_pass as T

POLICY='pumpkin_descriptor_projection'
OWNER='gd_core_items/Pumpkin.gd'
LEGACY='gd_core/Pumpkin.gd'
CORE='gd_core/CoreItem.gd'
DATA='gd_core/CoreItemData.gd'
ITEM='gd_core_items/Item.gd'
FOOD='gd_core_items/Food.gd'
UNIVERSE='6cccf196a7abb1192a751f88e3da657d329ba30873c404d558b3aa84dc13fe0c'
INVENTORY='08c997215927f605262ff7cc482bf09a0a19f6b66f11ccf1747a7418e8e772d1'
REFERENCE={'recipe_sha256':'a86b0a56e25929e07fd42bf6f25a3b899dc7b446e079c8592c3227a66de71003',
 'parser_effective_sha256':'fdc56fd699aca95d38eed5f7b959c3201e8da122b43bf0ec2b34895b708e8b04',
 'target_dll_sha256':'3539cf4415f7f96053a3635417354801e5e9076b77a8cf67c92149bbc66920a5'}
CLASSES={OWNER:['65aa61dbc2afc1ac75c0a275a259d6eaa8ea8f39a327b598b0fd08dc29e77553','cbeecb4a7ead42a31ce9d1501680569f2fd7385e34cb3cd4b347cf6763594d50'],
 LEGACY:['65aa61dbc2afc1ac75c0a275a259d6eaa8ea8f39a327b598b0fd08dc29e77553','cbeecb4a7ead42a31ce9d1501680569f2fd7385e34cb3cd4b347cf6763594d50'],
 FOOD:['2868efae865f52a0dec16f011c857cb764fbe93afc3ee4d9b9ab60e740c1bf0c','0d7f4fa783f885aac55d554426c38a06e30b2c0cc6ab9959f7f33f591a3a3b59'],
 ITEM:['4aeeab99c134462ba5abc80157ee7b676a17c644f1993d86dcd6c14f6300217e','f69432a18bb9bfb49825794377e993299848e45a989be20df4c201fcc428b972'],
 'gd_core/Item.gd':['d4faa2067b7a8eb0908858188d5343efbb57f6105e0ee67882973bb0f586fd0b','6e1b33a7cbefd0af868bc98f9c550eb5d71131f2630b9c2feddb12fbde4b6efc'],
 CORE:['c7bd691b0e9236455b3567ce7287765d85e00f66b9bdcb20787759ead8f2277e','4707dc95d98f6a6a9045cfbcd87acc872f2d85ee57e11275af57dad9fb0f2b23'],
 DATA:['1e166d913af3ba6b58f5b33a40d8f85e66b0ead03f02c682b18fd91fb046c4c6','6e766210e580b3543e1f7d5e9d7cd38256d729d4609ff20e5e745e5d753f9899'],
 **{o:['621b90a42fa67f59801963528bc1bf465753c6e13d4708c7f487786d6113a6d6','5850c131b26b89111d0a6ffeb853f5e7ee0dfe9e8e176a80e951fa76726139fc']for o in ('gd_core/Card.gd','gd_core_items/Card.gd')}}
FROZEN={
 'static_v1/generator/activation_animation_atoms_contract.json':'46b99fe8e50420fef66b99e352ac89f3b9ec6c1582b47b70f87f624020789bfa',
 'static_v1/generator/activation_animation_atoms.inc':'30cd8ac33d338977e57a840f07f10ac688ab995c48c4d3d2d4b6404f749b78c7',
 'static_v1/generator/descriptor_atoms_contract.json':'46a2ad083fe60e97035c4ed4f747500b70d623f6930a4d73e89493703dc98662',
 'static_v1/generator/descriptor_atoms.inc':'7697e21d2dc27752dd5d1eaac1b5036bebb4fa9c71c5c401ac5cefa445308162',
 'static_v1/generator/descriptor_ref.hpp':'2eb30ac441875204cba41df7b5d25dd26f50eba3b4c6108f72ec8203b151ba32',
 'versions/1.1.10/engine_wrapper.cpp':'e79389c751de59867441d19ef42c54cf67b4f00c38f34d5929f8c2bea5c0fac5',
 'versions/1.1.10/gen/shards/shard_01.cpp':'89bfa091feb4f9565b48b268fb64bc6162c521952a88ea98880547d4f0386f4e',
 'versions/1.1.10/gen/shards/shard_02.cpp':'cd1a04c7102c76daf56dda7347168c0b86eaf55e35df1fd0fc7622c2f355a281',
 'versions/1.1.10/gen/shards/shard_05.cpp':'7b36453e0df25ecd6e9c16e03fc5b425468c56986f7ec6eb76e69e7546cbb325',
 'versions/1.1.10/gen/shards/shard_06.cpp':'d3d436d83de7d425ef0a5182a884a90e2b5a9783a30531ad9ae5e328f43b152c',
 'versions/1.1.10/gd_rt.hpp':'06fa03f13b844179debf66160dae988a4632b3a8f1dbd256204ddb8561b357f1',
 'versions/1.1.10/gd_rt.cpp':'4b1ed4ea1fff8b3fd4d4d9d20fcb95ff7bf50f7ee5da2dfe422ed3aa86e76167',
 'versions/1.1.10/native_scalar_equal.hpp':'34f5e48c247013243786e8027c4f6cd0f6e4b1c787a7c2abcfc4d896338dd4c0',
 'static_v1/kernel_api.cpp':'26c3f336013fcddec8ded29c0a5db87a75e82379145204eb6423acbcd56736a5',
 'static_v1/runtime/assembly_schema.hpp':'62b49fb3566f506eb3348fc2eedef4c6fb913f5c8bc198029cca44be9189b020',
 'static_v1/runtime/assembly_observation.hpp':'27b1f31bc936ef32fc107a1fc9c732c6c546e81000baa7773009359152d72b8d'}
FILES=('static_v1/generator/compile_rules.py','static_v1/generator/typed_pass.py',
 'static_v1/generator/host_methods.inc','static_v1/generator/descriptor_atoms.inc',
 'static_v1/runtime/core_runtime.hpp','static_v1/runtime/core_lifecycle.inc')
COOLDOWN={'args':[],'cpp':'h.rule_item_cooldown_effect({recv})','external_entry_required':['doCooldownEffect'],'result':'void'}
DESCRIPTOR_CALLS={'getPrice','getRarity','getShopChance','isClassItem','isMeleeWeapon','isNeutral','isRangedWeapon'}
EXTRA_CALLS={'descriptor::isNeutral':'07ecf66f0826bb7fd0870de9cf8fc034973bf5eaf815cb1b2785bce4d8029f77',
 'descriptor::isRangedWeapon':'3d671f15659996a9ec442bb116f927c625e04876c7776bd50975dc592eecc474',
 'descriptor::isClassItem':'41b72e54033bccb7c94139f58c707c77773c23f318794b602fb508312d47a8a9',
 'descriptor::isMeleeWeapon':'7eca3964f6317af25ef8a355af507a4f9a41773014d4aca3755976f7d1b22ab1'}

def digest(v):return F.sha(json.dumps(F.serialize(v),sort_keys=True,separators=(',',':'),allow_nan=False).encode())
def fail(message):raise T.Unsupported(POLICY,message)
def docs():
    return tuple(json.loads((F.ROOT/'native_sim_cpp/static_v1/generator'/name).read_bytes())for name in
      ('activation_animation_atoms_contract.json','descriptor_atoms_contract.json'))

def guard_contract(contract):
    anim,descriptor=docs()
    names={'_readyInit','onPrepare','onDealtDamage','onFatigueStarted','onShopEntered','doCooldownEffect'}
    readers={'playActivationAnimation','resetSprite'}
    protected={OWNER+'::'+m for m in names}|{o+'::'+m for o in
      ('gd_core/Item.gd',ITEM,'gd_core/Card.gd','gd_core_items/Card.gd')for m in readers}
    for section in ('calls','literal_calls','literal_methods','entries','helper_signatures','static_calls','attributes','fields'):
        for key,raw in contract.get(section,{}).items():
            if section=='calls'and key in anim['calls']:
                if raw!=anim['calls'][key]:fail('existing exact default animation bridge changed')
                continue
            if section=='calls'and key=='item::doCooldownEffect':
                if raw!=COOLDOWN:fail('ordinary generated cooldown dispatch changed')
                continue
            if key in protected or key in names|readers|{'item::'+m for m in names|readers}or key.startswith(OWNER+'::'):
                fail('Pumpkin business/own field cannot be replaced by Host')
            if key.rsplit('::',1)[-1]=='activationAni'or key in ('CoreItemData.new',DATA+'::fromDict','descriptor::set','descriptor::new'):
                fail('activation tag observer/mutator is not public')
            for row in raw if isinstance(raw,list)else[raw]:
                if isinstance(row,dict):
                    target=str(row.get('owner'))+'::'+str(row.get('method',key.rsplit('::',1)[-1]))
                    if (row.get('source_method')in protected or target in protected or row.get('owner')in (OWNER,DATA)or
                        str(row.get('source_method','')).startswith(DATA+'::')or row.get('field')=='activationAni'):
                        fail('Pumpkin reader/owner/source/field alias forbidden')
    for key,row in contract.get('entry_points',{}).items():
        if row.get('method',key)in readers:fail('new animation observer entry forbidden')
        if row.get('method',key)in names and(row.get('method',key)!=key or key not in ('_readyInit','onPrepare','onDealtDamage','onShopEntered','doCooldownEffect')):
            fail('new/remapped Pumpkin business entry forbidden')
        if row.get('owner')==OWNER or row.get('source_method')in protected:fail('Pumpkin entry alias forbidden')
    for name,args in [('_readyInit',[]),('onPrepare',[]),('doCooldownEffect',[]),('onDealtDamage',['damage_result'])]:
        if contract.get('entry_points',{}).get(name)!={'args':args,'result':'void'}:fail('actual business entry signature changed:'+name)
    for section,expected in [('calls',anim['calls']),('attributes',descriptor['attributes']),('calls',descriptor['calls'])]:
        for key,value in expected.items():
            if contract.get(section,{}).get(key)!=value:fail('existing exact animation/readonly descriptor primitive changed:'+key)
    for key,row in contract.get('attributes',{}).items():
        if key.startswith('descriptor::')and key not in descriptor['attributes']:fail('new descriptor observer forbidden')
    for key,row in contract.get('calls',{}).items():
        if key.startswith('descriptor::')and key.split('::')[-1]not in DESCRIPTOR_CALLS:fail('new descriptor call domain forbidden')
    for key,sha in EXTRA_CALLS.items():
        if digest(contract.get('calls',{}).get(key))!=sha:fail('existing readonly descriptor trait changed:'+key)
    for section,key,sha in [('fields',CORE+'::descriptor','4352a78f1543469e7cd8bb6ad9eafd12d0fd532321660dff1af6578150b39487'),
        ('attributes','item::descriptor','e535e1499142899e39ea58b504fd80d9a9d4648b4028842b8ca960ffc2d36d55')]:
        if digest(contract.get(section,{}).get(key))!=sha:fail('canonical descriptor identity producer changed')

def nodes(program):
    if any(program.identities.get(k)!=v for k,v in REFERENCE.items()):fail('actual frozen factory/parser/reference differs')
    if digest({o:F.sha(s.encode())for o,s in program.sources.items()})!=UNIVERSE:fail('complete Source/observer universe changed')
    for o,(source,cls)in CLASSES.items():
        if F.sha(program.sources[o].encode())!=source or digest(program.classes[o].decl)!=cls:fail('actual factory/reader/writer Source changed:'+o)
    if (program.lineage(OWNER)!=[OWNER,FOOD,ITEM,CORE]or program.by_name.get('Pumpkin')!=LEGACY or
        program.by_tree['gd_core_items'].get('Pumpkin')!=OWNER or any(OWNER in program.lineage(o)[1:]for o in program.classes)):
        fail('actual343 Source/MRO without descendants required')
    fn=program.method(OWNER,'onPrepare')[1];stmt=fn.body[0]
    if (len(fn.body)!=2 or type(stmt).__name__!='AssignStmt'or stmt.op!='='or
        F.symbol_path(stmt.target)!='descriptor.activationAni'or F.symbol_path(stmt.val)!='ActivationAni.Throw'):
        fail('exact original first descriptor assignment required')
    inventory=sorted([[o,fn.name,path,digest(n)]for o,info in program.classes.items()for fn in info.decl.funcs
      for n,path,_ in F.walk(fn)if type(n).__name__=='AttrExpr'and n.attr=='activationAni'])
    if digest(inventory)!=INVENTORY:fail('all actual activation tag readers/writers must remain fixed')
    declared=[o for o,i in program.classes.items()if any(v.name=='activationAni'for v in i.decl.vars)]
    if declared!=[DATA]:fail('unique CoreItemData field declaration required')
    if any(type(n).__name__=='LitExpr'and n.kind=='str'and n.val=='activationAni'for i in program.classes.values()for fn in i.decl.funcs for n,_,_ in F.walk(fn)):
        fail('new string/reflection observer forbidden')
    return stmt,inventory

def make_policy(program,contract):
    guard_contract(contract);stmt,inventory=nodes(program)
    for path,sha in FROZEN.items():
        if F.sha((F.ROOT/'native_sim_cpp'/path).read_bytes())!=sha:fail('immutable factory/truth/observer/animation proof changed:'+path)
    runtime=list(json.loads(F.RUNTIME.read_bytes())['items'].values())
    if [i for i,r in enumerate(runtime)if r['script'].removeprefix('res://')==OWNER]!=[343]:fail('only actual343 wire kind authorized')
    return {'enabled':True,'domain':'actual343_first_descriptor_Null_to_Int15_unobserved_write',
      'Source_initial_tag':'Null','Source_written_tag':['Int',15],'not_idempotent':True,
      'Source_classes':copy.deepcopy(CLASSES),'Source_universe_sha256':UNIVERSE,
      'reference_identities':dict(REFERENCE),
      'statement_ast_sha256':digest(stmt),'path':'$.body[0]','read_write_inventory':inventory,
      'frozen_files':dict(FROZEN),'implementation_files':[{'path':'native_sim_cpp/'+p,'sha256':F.sha((F.ROOT/'native_sim_cpp'/p).read_bytes())}for p in FILES],
      'preserved':'Original second fatigue_start registration and every other Source statement;activation sound/animationScene RNG,damage/stun/cooldown remain live. No overlay or hot branch.',
      'boundary':'Shared kind343 descriptor really changes Null->Int15 in Source. All admitted exact Item/Card default readers are zeroFP/RNG for BOTH states. Existing readonly identity aliases retained;arbitraryreflection/tag export/newreader rejects. Not a generic mutable-descriptor/dead-write API.'}

def validate(program,contract):
    guard_contract(contract)
    if contract.get(POLICY,{}).get('enabled')is not True or contract[POLICY]!=make_policy(program,contract):fail('complete343 dead descriptor proof missing/off/drifted')
    return nodes(program)[0]

def skip_statement(lowerer,stmt,path):
    if lowerer.owner!=OWNER:return False
    if type(stmt).__name__!='AssignStmt'or F.symbol_path(stmt.target)!='descriptor.activationAni':return False
    cfg=getattr(lowerer.session,'contract',lowerer.contract);guard_contract(cfg)
    if cfg.get(POLICY,{}).get('enabled')is not True:return False
    if lowerer.leaf!=OWNER or lowerer.current_method!='onPrepare'or set(lowerer.locals)&{'self','descriptor','ActivationAni'}:
        fail('only actual343 unshadowed prepare statement may project')
    actual=getattr(lowerer.session,'_pumpkin_descriptor_node',None)
    if actual is None:actual=validate(lowerer.program,cfg);lowerer.session._pumpkin_descriptor_node=actual
    if stmt is not actual or path!='$.body[0]'or digest(stmt)!=cfg[POLICY]['statement_ast_sha256']:
        fail('actual original assignment identity/path required')
    return True
