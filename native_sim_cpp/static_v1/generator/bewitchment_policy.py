"""Exact36 value transports. No general Dict/NullableProbability or leaf rewrite."""
import copy,json,re
import frontend as F
import typed_pass as T
from source_identifier_projection import cpp_function

POLICY='bewitchment_source'
OWNER='gd_core_items/Exclusive/Bewitchment.gd'
ITEM='gd_core_items/Item.gd'
CORE='gd_core/CoreItem.gd'
CHAR='gd_core/CoreCharacter.gd'
BUFF='gd_core/CoreBuff.gd'
CONST='gd_core/CoreConst.gd'
COUNT='bewitchment_counts'
PICKS='bewitchment_picks'
FIELD=OWNER+'::typesDict'
PARENT_READY={('calls',owner+'::_readyInit'):{'args':[],'cpp':'h.rule_base_ready({self})','result':'void'}for owner in (ITEM,CORE)}
UNIVERSE='6cccf196a7abb1192a751f88e3da657d329ba30873c404d558b3aa84dc13fe0c'
OWN_FIELDS={'typesDict','manaNeeded','numDebuffs','bonusPoison','bonusBlind','bonusCold'}
OWN_METHODS={'canAffect','onPrepare','getDescription','doCooldownEffect','_readyInit'}
PRIVATE=('rule_bewitchment_counts','rule_bewitchment_least','rule_bewitchment_add',
 'rule_bewitchment_at','rule_bewitchment_roll','rule_bewitchment_give')
VIEW={'cpp':'static_v1::bewitchment::Picks','element':'i64_choice',
 'length_cpp':'{view}.size()','element_cpp':'{view}[{index}]',
 'immutable_elements':True,'iteration':'snapshot_length','private_source_policy':POLICY}
FILES=('native_sim_cpp/static_v1/generator/bewitchment_ref.hpp',
 'native_sim_cpp/static_v1/generator/bewitchment_atoms.inc',
 'native_sim_cpp/static_v1/generator/type_count_snapshot.hpp',
 'native_sim_cpp/static_v1/generator/type_count_atoms.inc',
 'native_sim_cpp/static_v1/generator/random_stack_atoms.inc',
 'native_sim_cpp/static_v1/generator/nullable_i64.hpp',
 'native_sim_cpp/static_v1/generator/scalar_views.hpp',
 'native_sim_cpp/static_v1/runtime/buff_runtime.hpp')


def digest(value):
 return F.sha(json.dumps(F.serialize(value),sort_keys=True,separators=(',',':'),allow_nan=False).encode())
def fail(reason):raise T.Unsupported(POLICY,reason)
def lower_path(path):
 path=re.sub(r'\.branches\[(\d+)\]\[1\]',r'.branches[\1].body',path)
 return re.sub(r'\.branches\[(\d+)\]\[0\]',r'.branches[\1].condition',path)
def canonical_class(program,owner):
 info=program.classes[owner];text=program.sources[info.source]
 decl=program.parser.Parser(program.parser.lex_gdscript(text,info.source),info.source).parse_class()
 for inner in owner.split('::')[1:]:
  decl=next((v for v in decl.inner_classes if v.name==inner),None)
  if decl is None:fail('inner declaration differs from actual Source:'+owner)
 if digest(decl)!=digest(info.decl):fail('Program AST differs from actual Source:'+owner)
 return digest(decl)
def _find(fn,predicate):return [(n,p)for n,p,_ in F.walk(fn)if predicate(n)]
def _name(n):return F.symbol_path(n.callee)if type(n).__name__=='CallExpr'else None


def nodes(program):
 if (digest({s:F.sha(t.encode())for s,t in program.sources.items()})!=UNIVERSE or
     F.sha(program.sources[OWNER].encode())!=_STATIC['source_sha256']):fail('actual complete Source bytes changed')
 for owner in (OWNER,ITEM,CORE,CHAR,BUFF,CONST,'gd_core/CoreRng.gd','gd_core/CoreUtil.gd',
               'gd_core/CoreContext.gd','gd_core/CoreGrid.gd'):canonical_class(program,owner)
 if (program.lineage(OWNER)!=[OWNER,ITEM,CORE] or
     program.by_tree['gd_core_items'].get('Bewitchment')!=OWNER or
     program.by_name.get('CoreConst')!=CONST or program.by_tree['gd_core_items'].get('CoreConst')is not None or
     program.by_name.get('CoreUtil')!='gd_core/CoreUtil.gd' or program.by_tree['gd_core_items'].get('CoreUtil')is not None):
  fail('actual owner/MRO/constant resolution required')
 if any(o!=OWNER and OWNER in program.lineage(o)for o in program.classes):fail('derived Bewitchment is unproved')
 decl=program.classes[OWNER].decl
 if {v.name for v in decl.vars}!=OWN_FIELDS or {f.name for f in decl.funcs}!=OWN_METHODS:fail('owned declarations changed')
 if program.fields(OWNER)['typesDict'][0]!=OWNER:fail('private field declaration shadowed')
 field=program.fields(OWNER)['typesDict'][1]
 if field.type_ann or field.init is not None or field.is_const:fail('typesDict must begin real Source Null')
 for method in ('countTypes','getLeastStacks','getChance','rollChance','giveStacks','opponent','character'):
  if program.method(OWNER,method)[0]!=CORE:fail('inherited Source method changed:'+method)
 selected={}
 def put(key,method,predicate):
  owner,fn=program.method(OWNER,method)
  if owner!=OWNER:fail('actual declaring method required:'+method)
  values=_find(fn,predicate)
  if len(values)!=1:fail('exactly one original '+key+' required')
  node,path=values[0];selected[key]={'node':node,'method':method,'path':path,'lower_path':lower_path(path)}
 for method,key in (('onPrepare','count_prepare'),('getDescription','count_description')):
  put(key,method,lambda n:_name(n)=='countTypes')
 put('least','doCooldownEffect',lambda n:_name(n)=='getLeastStacks')
 put('loop','doCooldownEffect',lambda n:type(n).__name__=='ForStmt'and F.symbol_path(n.seq)=='leastStacks')
 loop=selected['loop']['node']
 if loop.var!='debuffType':fail('actual key foreach variable changed')
 for slot,(typ,stack,bonus)in enumerate((('Nature','Poison','bonusPoison'),('Dark','Blind','bonusBlind'),('Ice','Cold','bonusCold'))):
  def roll(n,typ=typ):
   if _name(n)!='rollChance' or len(n.args)!=1:return False
   a=n.args[0]
   return(type(a).__name__=='BinExpr'and a.op=='*'and _name(a.left)=='getChance'and not a.left.args and
     type(a.right).__name__=='IndexExpr'and F.symbol_path(a.right.recv)=='typesDict'and
     F.symbol_path(a.right.key)=='CoreConst.Type.'+typ)
  put('roll'+str(slot),'doCooldownEffect',roll)
  put('add'+str(slot),'doCooldownEffect',lambda n,stack=stack,bonus=bonus:
      _name(n)=='ctx.util.dictAdd'and [F.symbol_path(a)for a in n.args]==['leastStacks','CoreConst.EventType.'+stack,bonus])
 put('index','doCooldownEffect',lambda n:type(n).__name__=='IndexExpr'and
     F.symbol_path(n.recv)=='leastStacks'and F.symbol_path(n.key)=='debuffType')
 put('give','doCooldownEffect',lambda n:_name(n)=='giveStacks')
 give=selected['give']['node']
 if (len(give.args)!=4 or _name(give.args[0])!='opponent' or give.args[0].args or
     F.symbol_path(give.args[1])!='debuffType' or give.args[2]is not selected['index']['node']or
     F.symbol_path(give.args[3])!='event' or len(loop.body)!=1 or loop.body[0].expr is not give):
  fail('original complete foreach giveStacks caller changed')
 least=selected['least']['node']
 if (len(least.args)!=3 or F.symbol_path(least.args[0])!='numDebuffs' or _name(least.args[1])!='opponent' or
     least.args[1].args or _name(least.args[2])!='CoreConst.getDebuffs' or least.args[2].args):
  fail('only original explicit debuff selector;no default/self fallback')
 for key in ('count_prepare','count_description'):
  n=selected[key]['node']
  if len(n.args)!=1 or _name(n.args[0])!='getAffectedItems'or n.args[0].args:fail('original countTypes input required')
 # Source field has two assignments/six literal indices; no identity,iteration,
 # reflection,materialized copy,method argument or foreign observer can escape.
 refs=[(n,p,parent)for method in decl.funcs for n,p,parent in F.walk(method)if
   type(n).__name__=='IdentExpr'and n.name=='typesDict']
 if len(refs)!=8 or any(type(parent).__name__ not in ('AssignStmt','IndexExpr')for _,_,parent in refs):
  fail('typesDict acquired alias/observer/writer')
 fn=program.method(OWNER,'doCooldownEffect')[1]
 local_refs=[n for n,_,_ in F.walk(fn)if type(n).__name__=='IdentExpr'and n.name=='leastStacks']
 expected=[selected['loop']['node'].seq,selected['index']['node'].recv]+[selected['add'+str(i)]['node'].args[0]for i in range(3)]
 if len(local_refs)!=5 or {id(n)for n in local_refs}!={id(n)for n in expected}:fail('local picked value escaped or aliased')
 for owner,info in program.classes.items():
  for fn in info.decl.funcs:
   if any(type(n).__name__=='AttrExpr'and n.attr=='typesDict'for n,_,_ in F.walk(fn)):
    fail('foreign/private typesDict property observer is unproved')
 return selected


def writer_inventory(program):
 result={}
 for owner,info in program.classes.items():
  for method in info.decl.funcs:
   refs=[]
   for n,path,_ in F.walk(method):
    kind=type(n).__name__
    field=(kind=='IdentExpr'and n.name=='buffPowers'or kind=='AttrExpr'and n.attr in(OWN_FIELDS|{'buffPowers'}))
    call=(kind=='CallExpr'and type(n.callee).__name__=='AttrExpr'and n.callee.attr in('giveBuffPower','changeBuffPower_allItems'))
    buff_write=False
    if kind=='AssignStmt'and type(n.target).__name__=='IndexExpr':
     recv=n.target.recv
     buff_write=(type(recv).__name__=='IdentExpr'and recv.name=='buffs'or type(recv).__name__=='AttrExpr'and recv.attr=='buffs')
    if field or call or buff_write:refs.append([path,digest(n)])
   if refs:
    canonical_class(program,owner)
    result[owner+'::'+method.name]={'method_ast_sha256':digest(method),'references':refs}
 return result


def guard_contract(contract):
 protected={OWNER+'::'+m for m in OWN_METHODS}|{CORE+'::'+m for m in
 ('countTypes','getLeastStacks','getChance','getBaseChance','applyBonusChance','rollChance','giveStacks')}|{ITEM+'::_readyInit',CORE+'::_readyInit'}
 canonical={(s,k):v for s,k,v in _STATIC['bindings']}|PARENT_READY
 helper_names={'countTypes','getLeastStacks','getChance','getBaseChance','applyBonusChance',
  'rollChance','giveStacks','giveBuffPower','changeBuffPower_allItems','gainStacks','getStacks',
  'getAffectedItems','getTypes','getP','useMana','getMana','opponent','character','activate'}
 for section in ('calls','literal_calls','literal_methods','static_calls','entries','helper_signatures','entry_points'):
  for key,rows in contract.get(section,{}).items():
   if(section,key)in canonical:
    if rows!=canonical[(section,key)]:fail('canonical existing helper binding drift:'+key)
    continue
   for row in rows if isinstance(rows,list)else[rows]:
    if not isinstance(row,dict):continue
    target=str(row.get('owner'))+'::'+str(row.get('method',key.rsplit('::',1)[-1]))
    if (key in protected or key in ('_readyInit','item::_readyInit')and any(k in row for k in ('cpp','source_method','owner')) or key.rsplit('::',1)[-1]in helper_names or row.get('source_method')in protected or target in protected or
        any(p in str(row.get('cpp',''))for p in PRIVATE)or row.get('result')in(COUNT,PICKS)or
        any(t in(COUNT,PICKS)for t in row.get('args',[]))):fail('private Source/transport Host alias:'+section+':'+key)
    if section=='entry_points':
     method=row.get('method',key)
     if method in ('getDescription','countTypes','getLeastStacks')or method in OWN_METHODS and method!=key:
      fail('UI/private helper or remapped public entry is not a CABI caller')
 for section in ('required_entries','runtime_table_dependencies'):
  rows=contract.get(section,[])
  if any(name in str(rows)for name in ('getDescription','getLeastStacks','countTypes')):
   fail('new UI/private helper table entrance is unproved:'+section)
 for section in ('fields','attributes'):
  for key,row in contract.get(section,{}).items():
   omitted_readonly={CORE+'::ctx','item::ctx',CORE+'::descriptor','item::descriptor',
    'gd_core/CoreContext.gd::util','context::util'}
   if key in omitted_readonly and(section,key)not in canonical:fail('new readonly producer alias:'+key)
   if (key in {o+'::'+name for o in (OWNER,'item')for name in OWN_FIELDS}or
       key in(CORE+'::buffPowers',CHAR+'::buffs')or isinstance(row,dict)and
       (row.get('owner')==OWNER or row.get('type')in(COUNT,PICKS)or any(p in str(row.get('cpp',''))for p in PRIVATE))):
    fail('canonical Source state cannot be Host replaced:'+key)
 for (s,k),v in canonical.items():
  if contract.get(s,{}).get(k)!=v:fail('canonical binding removed:'+k)
 if COUNT in contract.get('views',{}):fail('private count field is not an iterable/public view')
 if PICKS in contract.get('views',{})and contract['views'][PICKS]!=VIEW:fail('only exact private key foreach view')
 for key,row in contract.get('views',{}).items():
  if key!=PICKS and 'bewitchment::'in str(row):fail('private C++ value exposed by foreign view:'+key)
 for section in ('typed_arrays','typed_dicts','source_item_dict_policy','numeric_evolution'):
  fields=contract.get(section,{}).get('fields',{})
  if any(OWNER+'::'+name in fields for name in OWN_FIELDS):
   fail('owned fields cannot acquire a foreign typed-family hint:'+section)


def make_policy(program,contract):
 selected=nodes(program);guard_contract(contract)
 if F.sha(F.RUNTIME.read_bytes())!=_STATIC['runtime_sha256']:fail('actual registry/descriptor bytes changed')
 for row in _STATIC['frozen_functions']:
  if F.sha(cpp_function(row['path'],row['marker']).encode())!=row['sha256']:fail('frozen Source operation changed:'+row['marker'])
 return {'enabled':True,'source_universe_sha256':UNIVERSE,'source_sha256':_STATIC['source_sha256'],
  'nodes':{k:{'method':r['method'],'path':r['path'],'lower_path':r['lower_path'],'ast_sha256':digest(r['node'])}for k,r in selected.items()},
  'field':FIELD,'families':[COUNT,PICKS],'counts_initial':'real Null via Counts.present=false,not present zeros',
  'parent_ready_bindings':[[s,k,copy.deepcopy(v)]for(s,k),v in PARENT_READY.items()],
  'power_and_buff_writer_inventory':writer_inventory(program),
  'local_keys':'closed11Int100..110+realNull;insertion order;unique local value/noescape',
  'description':'actual Source second writer/three reads pinned;getDescription is NOT an admitted public CABI entry',
  'null_probability':'outer getChance once;Null product then raw getBaseChance fallback;no general NullableProbability',
  'files':[{'path':p,'sha256':F.sha((F.ROOT/p).read_bytes())}for p in FILES],
  'frozen_functions':copy.deepcopy(_STATIC['frozen_functions']),
  'field_obligations':'canonical declaring-state field;all6ownedfields/no Host aliases;two Source publishers;no general field hints',
  'pending':'normal Compiler/finite/whole/Native not proved by this Source policy'}


def validate(program,contract):
 proof=contract.get(POLICY,{})
 if proof.get('enabled')is not True or proof!=make_policy(program,contract):fail('actual enabled Source proof missing/off/drift')
def field_candidate(program,contract,key):
 if key!=FIELD:return None
 validate(program,contract);return {'inferred_type':COUNT,'types':[COUNT],'exact_source_policy':POLICY}
def _auth(lowerer):
 if not getattr(lowerer.session,'_bewitchment_authenticated',False):
  validate(lowerer.program,lowerer.contract);lowerer.session._bewitchment_authenticated=True
 if not hasattr(lowerer.session,'_bewitchment_nodes'):lowerer.session._bewitchment_nodes=nodes(lowerer.program)
 return lowerer.session._bewitchment_nodes
def _scope(lowerer,node,path):
 selected=_auth(lowerer)
 if lowerer.owner!=OWNER or lowerer.leaf!=OWNER:fail('original declaring owner and leaf required')
 if ({'self','CoreConst','ctx',*OWN_FIELDS}&set(lowerer.locals)):fail('Source field/class/context is locally shadowed')
 row=next((r for r in selected.values()if r['node']is node),None)
 if row is None or row['method']!=lowerer.current_method or row['lower_path']!=path:fail('original node/method/lowering path required')
 return selected

def _field(lowerer,value,key,typ):
 if not lowerer.session.automatic_scalar_state:fail('canonical declaring state required')
 binding=lowerer.session.scalar_binding(lowerer.leaf,key)
 if(value.op!='field'or value.data!=key or value.type!=typ or binding.get('type')!=typ or
    lowerer.used_fields.get(key)!=binding):fail('canonical live field binding required:'+key)

def _call(lowerer,path,name,result,values,cpp,**effects):
 binding={'args':[v.type for v in values],'result':result,'cpp':cpp,'phase':'after_setup',**effects}
 key='projection::bewitchment_'+name
 lowerer.require_phase(binding,path)
 if hasattr(lowerer.session,'require_host_dependencies'):lowerer.session.require_host_dependencies(lowerer.leaf,key,binding)
 lowerer.session.host_calls.add(key)
 return T.Value(result,'call',values,{'key':key,'receiver':False,'binding':binding})

def lower(lowerer,node,path):
 kind=type(node).__name__;name=_name(node)
 private_read=kind=='IndexExpr'and F.symbol_path(node.recv)=='leastStacks'
 private_call=name in('countTypes','getLeastStacks')or name=='rollChance'and any(
   type(n).__name__=='IdentExpr'and n.name=='typesDict'for n,_,_ in F.walk(node))or name=='giveStacks'and len(node.args)==4 and F.symbol_path(node.args[1])=='debuffType'
 if not private_read and not private_call:return None
 if lowerer.owner!=OWNER:
  # Ordinary parent/foreign calls keep their existing lowering. A transplant of
  # one of our actual private nodes is still rejected if it reaches this hook.
  if lowerer.leaf==OWNER and any(r['node']is node for r in _auth(lowerer).values()):fail('transplanted private node')
  return None
 selected=_scope(lowerer,node,path)
 which=next(k for k,r in selected.items()if r['node']is node)
 if which.startswith('count_'):
  values=[lowerer.expr(node.args[0],path+'.args[0]')]
  if values[0].type!='item_array':fail('actual getAffectedItems Array producer required')
  return _call(lowerer,path,'counts',COUNT,values,'h.rule_bewitchment_counts({self}, {arg0})',emits_signals=[],dispatches=['getTypes'])
 if which=='least':
  values=[lowerer.expr(a,path+'.args['+str(i)+']')for i,a in enumerate(node.args)]
  if[v.type for v in values]!=['i64','character','i64_enum_view']:fail('original Int/Character/exactDebuffs tags required')
  _field(lowerer,values[0],OWNER+'::numDebuffs','i64')
  return _call(lowerer,path,'least',PICKS,values,'h.rule_bewitchment_least({arg0}, {arg1}, {arg2})',emits_signals=[])
 if which.startswith('roll'):
  slot=int(which[-1]);product=node.args[0]
  values=[lowerer.expr(product.left,path+'.args[0].left'),lowerer.expr(product.right.recv,path+'.args[0].right.recv')]
  if[v.type for v in values]!=['f64',COUNT]:fail('actual outer chance and canonical private counts required')
  _field(lowerer,values[1],FIELD,COUNT)
  return _call(lowerer,path,which,'bool',values,'h.template rule_bewitchment_roll<'+str(slot)+'>({self}, {arg0}, {arg1})',emits_signals=[])
 if which=='index':
  values=[lowerer.expr(node.recv,path+'.recv'),lowerer.expr(node.key,path+'.key')]
  if[v.type for v in values]!=[PICKS,'i64_choice']or values[0].op!='local'or values[0].data!='leastStacks'or values[1].op!='local'or values[1].data!='debuffType':fail('original readonly picked key/value pair required')
  return _call(lowerer,path,'at','i64',values,'h.rule_bewitchment_at({arg0}, {arg1})',emits_signals=[])
 if which=='give':
  values=[lowerer.expr(a,path+'.args['+str(i)+']')for i,a in enumerate(node.args)]
  if[v.type for v in values]!=['character','i64_choice','i64','event']:fail('original target/key/count/parent tags required')
  if values[1].op!='local'or values[1].data!='debuffType'or values[3].op!='local'or values[3].data!='event':fail('actual foreach key and mana event required')
  # Retain the full existing stack signal fanout;Null key closure only affects
  # the private give helper,never enclosing generated method dependency analysis.
  old=next(r for s,k,v in _STATIC['bindings']if s=='calls'and k==CORE+'::giveStacks'for r in v if r['args']==['character','i64','i64','event'])
  return _call(lowerer,path,'give','event',values,'h.rule_bewitchment_give({self}, {arg0}, {arg1}, {arg2}, {arg3})',emits_signals=copy.deepcopy(old['emits_signals']))
 fail('operation requires its exact statement/foreach transport hook')


def lower_statement(lowerer,stmt,path):
 if type(stmt).__name__!='ExprStmt'or _name(stmt.expr)!='ctx.util.dictAdd':return None
 if lowerer.owner!=OWNER:return None
 selected=_scope(lowerer,stmt.expr,path+'.expr')
 slot=next((i for i in range(3)if selected['add'+str(i)]['node']is stmt.expr),None)
 if slot is None or lowerer.locals.get('leastStacks')!=PICKS:fail('only actual unique local picked update')
 values=[lowerer.expr(a,path+'.expr.args['+str(i)+']')for i,a in enumerate(stmt.expr.args)]
 if[v.type for v in values]!=[PICKS,'i64','i64']or values[0].op!='local'or values[0].data!='leastStacks':fail('original value local/literal/Int bonus tags required')
 if values[1].op not in('literal','constant')or values[1].data!=108+slot:fail('original fixed added debuff key required')
 _field(lowerer,values[2],OWNER+'::'+('bonusPoison','bonusBlind','bonusCold')[slot],'i64')
 value=_call(lowerer,path,'copy_add',PICKS,values,'h.rule_bewitchment_add({arg0}, {arg1}, {arg2})',emits_signals=[])
 return [{'op':'assign','target':T.Value(PICKS,'local',data='leastStacks'),'value':value}]


def make_fragment(program,main):
 proof=make_policy(program,main)
 frozen_files=[{'path':path,'sha256':F.sha((F.ROOT/path).read_bytes())}for path in dict.fromkeys(
   row['path']for row in _STATIC['frozen_functions']if row['path'].startswith('native_sim_cpp/versions/1.1.10/'))]
 dependencies={}
 for owner,names in ((OWNER,tuple(sorted(OWN_METHODS))),(CORE,('getLeastStacks','countTypes','getChance','getBaseChance','applyBonusChance','rollChance','giveStacks','giveBuffPower','setup')),
     (CHAR,('gainStacks','getStacks')),(BUFF,('gainStacks','gainTemporary')),(CONST,('getDebuffs','getStacks')),
     ('gd_core/CoreUtil.gd',('dictAdd',)),('gd_core/CoreRng.gd',('pickRandomElement',))):
  for name in names:
   actual,method=program.method(owner,name)
   dependencies[POLICY+'::'+owner+'::'+name]={'source':actual,'method':name,
    'effective_source_sha256':F.sha(program.sources[program.classes[actual].source].encode()),'method_ast_sha256':digest(method),
    'frozen_cpp':copy.deepcopy(frozen_files)}
 return {'schema_version':1,'fragment_only':True,'native_passed':False,POLICY:proof,
  'source_bindings':dependencies,
  'views':{PICKS:copy.deepcopy(VIEW)},'private_value_fields':{FIELD:{'type':COUNT,'cpp':'bewitchment::Counts','initializer':'bewitchment::Counts{}','Source_initial':'Null'}},
  'component':{'path':'native_sim_cpp/static_v1/tests/bewitchment_tests.cpp','sha256':F.sha((F.ROOT/'native_sim_cpp/static_v1/tests/bewitchment_tests.cpp').read_bytes()),'compiled':False,'ran':False},
  'integration':{
   'C':'unconditional guard_contract before any Host entry/binding;enabled validate/cache once. lower expression prehook and lower_statement for the three exact ExprStmt updates. No custom leaf body/no while authorization outside private selector.',
   'T_S':'Register private COUNT cpp bewitchment::Counts as stored value with SourceNull initializer Counts{}, canonical field_candidate only. Register PICKS cpp bewitchment::Picks with exact VIEW(element i64_choice). No public annotations/nullable probability/dictionary/field hints. Canonical field binding lookup must not revalidate auto-enriched cfg as user Main.',
   'Host':'global include bewitchment_ref.hpp and scalar_views.hpp;member include atoms after existing countTypes,random_stack and chance helpers. No new Runtime pool/reset/deferred/entry/table.',
   'dictAdd':'Before generic ExprStmt lowering call lower_statement;returned local=copyAdd(value,key,bonus) replaces the unique local value. Never mutate a temporary reference. All enclosing branches/foreach/caller remain standard generated Source.',
   'views':'foreach uses original generated loop over copied private value;keys are I64Choice,not fakeInt0/-1. Exact index and give wrappers consume only original Source key nodes.',
   'pending':'factory/pure/finite/whole/Native await Root managed schedule;no Source acceptance claim from draft'}}

_STATIC=json.loads(r'''{"bindings":[["calls","gd_core/CoreItem.gd::countTypes",{"args":["item_array"],"result":"type_counts_snapshot","cpp":"h.rule_count_types_snapshot({self}, {arg0})","phase":"after_setup","dispatches":["getTypes"],"emits_signals":[]}],["calls","gd_core/CoreItem.gd::getChance",{"args":[],"cpp":"h.rule_base_get_chance({self})","result":"f64"}],["calls","gd_core/CoreItem.gd::rollChance",[{"args":[],"cpp":"h.rule_roll_chance({self})","result":"bool"},{"args":["null"],"cpp":"h.rule_roll_chance({self})","result":"bool"},{"args":["i64"],"cpp":"h.rule_roll_chance({self}, {arg0})","result":"bool"},{"args":["f64"],"cpp":"h.rule_roll_chance({self}, {arg0})","result":"bool"},{"args":["bool"],"cpp":"h.rule_roll_chance({self}, {arg0})","result":"bool"}]],["calls","gd_core/CoreItem.gd::giveStacks",[{"args":["character","i64","i64"],"cpp":"h.rule_give_stacks({self}, {arg0}, {arg1}, {arg2}, no_event)","emits_signals":["character_block_changed","character_lucky_changed","character_regeneration_changed","character_vampirism_changed","character_spikes_changed","character_mana_changed","character_empower_changed","character_heat_changed","character_poison_changed","character_blind_changed","character_cold_changed"],"phase":"after_setup","result":"event"},{"args":["character","i64","i64","event"],"cpp":"h.rule_give_stacks({self}, {arg0}, {arg1}, {arg2}, {arg3})","emits_signals":["character_block_changed","character_lucky_changed","character_regeneration_changed","character_vampirism_changed","character_spikes_changed","character_mana_changed","character_empower_changed","character_heat_changed","character_poison_changed","character_blind_changed","character_cold_changed"],"phase":"after_setup","result":"event"},{"args":["character","i64","f64"],"cpp":"h.rule_give_stacks({self}, {arg0}, {arg1}, {arg2}, no_event)","emits_signals":["character_block_changed","character_lucky_changed","character_regeneration_changed","character_vampirism_changed","character_spikes_changed","character_mana_changed","character_empower_changed","character_heat_changed","character_poison_changed","character_blind_changed","character_cold_changed"],"phase":"after_setup","result":"event"},{"args":["character","i64","f64","event"],"cpp":"h.rule_give_stacks({self}, {arg0}, {arg1}, {arg2}, {arg3})","emits_signals":["character_block_changed","character_lucky_changed","character_regeneration_changed","character_vampirism_changed","character_spikes_changed","character_mana_changed","character_empower_changed","character_heat_changed","character_poison_changed","character_blind_changed","character_cold_changed"],"phase":"after_setup","result":"event"},{"args":["character","i64","bool"],"cpp":"h.rule_give_stacks({self}, {arg0}, {arg1}, {arg2}, no_event)","emits_signals":["character_block_changed","character_lucky_changed","character_regeneration_changed","character_vampirism_changed","character_spikes_changed","character_mana_changed","character_empower_changed","character_heat_changed","character_poison_changed","character_blind_changed","character_cold_changed"],"phase":"after_setup","result":"event"},{"args":["character","i64","bool","event"],"cpp":"h.rule_give_stacks({self}, {arg0}, {arg1}, {arg2}, {arg3})","emits_signals":["character_block_changed","character_lucky_changed","character_regeneration_changed","character_vampirism_changed","character_spikes_changed","character_mana_changed","character_empower_changed","character_heat_changed","character_poison_changed","character_blind_changed","character_cold_changed"],"phase":"after_setup","result":"event"},{"args":["character","f64","i64"],"cpp":"h.rule_give_stacks({self}, {arg0}, {arg1}, {arg2}, no_event)","emits_signals":["character_block_changed","character_lucky_changed","character_regeneration_changed","character_vampirism_changed","character_spikes_changed","character_mana_changed","character_empower_changed","character_heat_changed","character_poison_changed","character_blind_changed","character_cold_changed"],"phase":"after_setup","result":"event"},{"args":["character","f64","i64","event"],"cpp":"h.rule_give_stacks({self}, {arg0}, {arg1}, {arg2}, {arg3})","emits_signals":["character_block_changed","character_lucky_changed","character_regeneration_changed","character_vampirism_changed","character_spikes_changed","character_mana_changed","character_empower_changed","character_heat_changed","character_poison_changed","character_blind_changed","character_cold_changed"],"phase":"after_setup","result":"event"},{"args":["character","f64","f64"],"cpp":"h.rule_give_stacks({self}, {arg0}, {arg1}, {arg2}, no_event)","emits_signals":["character_block_changed","character_lucky_changed","character_regeneration_changed","character_vampirism_changed","character_spikes_changed","character_mana_changed","character_empower_changed","character_heat_changed","character_poison_changed","character_blind_changed","character_cold_changed"],"phase":"after_setup","result":"event"},{"args":["character","f64","f64","event"],"cpp":"h.rule_give_stacks({self}, {arg0}, {arg1}, {arg2}, {arg3})","emits_signals":["character_block_changed","character_lucky_changed","character_regeneration_changed","character_vampirism_changed","character_spikes_changed","character_mana_changed","character_empower_changed","character_heat_changed","character_poison_changed","character_blind_changed","character_cold_changed"],"phase":"after_setup","result":"event"},{"args":["character","f64","bool"],"cpp":"h.rule_give_stacks({self}, {arg0}, {arg1}, {arg2}, no_event)","emits_signals":["character_block_changed","character_lucky_changed","character_regeneration_changed","character_vampirism_changed","character_spikes_changed","character_mana_changed","character_empower_changed","character_heat_changed","character_poison_changed","character_blind_changed","character_cold_changed"],"phase":"after_setup","result":"event"},{"args":["character","f64","bool","event"],"cpp":"h.rule_give_stacks({self}, {arg0}, {arg1}, {arg2}, {arg3})","emits_signals":["character_block_changed","character_lucky_changed","character_regeneration_changed","character_vampirism_changed","character_spikes_changed","character_mana_changed","character_empower_changed","character_heat_changed","character_poison_changed","character_blind_changed","character_cold_changed"],"phase":"after_setup","result":"event"},{"args":["character","bool","i64"],"cpp":"h.rule_give_stacks({self}, {arg0}, {arg1}, {arg2}, no_event)","emits_signals":["character_block_changed","character_lucky_changed","character_regeneration_changed","character_vampirism_changed","character_spikes_changed","character_mana_changed","character_empower_changed","character_heat_changed","character_poison_changed","character_blind_changed","character_cold_changed"],"phase":"after_setup","result":"event"},{"args":["character","bool","i64","event"],"cpp":"h.rule_give_stacks({self}, {arg0}, {arg1}, {arg2}, {arg3})","emits_signals":["character_block_changed","character_lucky_changed","character_regeneration_changed","character_vampirism_changed","character_spikes_changed","character_mana_changed","character_empower_changed","character_heat_changed","character_poison_changed","character_blind_changed","character_cold_changed"],"phase":"after_setup","result":"event"},{"args":["character","bool","f64"],"cpp":"h.rule_give_stacks({self}, {arg0}, {arg1}, {arg2}, no_event)","emits_signals":["character_block_changed","character_lucky_changed","character_regeneration_changed","character_vampirism_changed","character_spikes_changed","character_mana_changed","character_empower_changed","character_heat_changed","character_poison_changed","character_blind_changed","character_cold_changed"],"phase":"after_setup","result":"event"},{"args":["character","bool","f64","event"],"cpp":"h.rule_give_stacks({self}, {arg0}, {arg1}, {arg2}, {arg3})","emits_signals":["character_block_changed","character_lucky_changed","character_regeneration_changed","character_vampirism_changed","character_spikes_changed","character_mana_changed","character_empower_changed","character_heat_changed","character_poison_changed","character_blind_changed","character_cold_changed"],"phase":"after_setup","result":"event"},{"args":["character","bool","bool"],"cpp":"h.rule_give_stacks({self}, {arg0}, {arg1}, {arg2}, no_event)","emits_signals":["character_block_changed","character_lucky_changed","character_regeneration_changed","character_vampirism_changed","character_spikes_changed","character_mana_changed","character_empower_changed","character_heat_changed","character_poison_changed","character_blind_changed","character_cold_changed"],"phase":"after_setup","result":"event"},{"args":["character","bool","bool","event"],"cpp":"h.rule_give_stacks({self}, {arg0}, {arg1}, {arg2}, {arg3})","emits_signals":["character_block_changed","character_lucky_changed","character_regeneration_changed","character_vampirism_changed","character_spikes_changed","character_mana_changed","character_empower_changed","character_heat_changed","character_poison_changed","character_blind_changed","character_cold_changed"],"phase":"after_setup","result":"event"},{"args":["character","null","i64"],"cpp":"h.rule_give_stacks({self}, {arg0}, I64{{0}}, {arg2}, no_event)","emits_signals":["character_block_changed","character_lucky_changed","character_regeneration_changed","character_vampirism_changed","character_spikes_changed","character_mana_changed","character_empower_changed","character_heat_changed","character_poison_changed","character_blind_changed","character_cold_changed"],"phase":"after_setup","result":"event"},{"args":["character","null","i64","event"],"cpp":"h.rule_give_stacks({self}, {arg0}, I64{{0}}, {arg2}, {arg3})","emits_signals":["character_block_changed","character_lucky_changed","character_regeneration_changed","character_vampirism_changed","character_spikes_changed","character_mana_changed","character_empower_changed","character_heat_changed","character_poison_changed","character_blind_changed","character_cold_changed"],"phase":"after_setup","result":"event"},{"args":["character","null","f64"],"cpp":"h.rule_give_stacks({self}, {arg0}, I64{{0}}, {arg2}, no_event)","emits_signals":["character_block_changed","character_lucky_changed","character_regeneration_changed","character_vampirism_changed","character_spikes_changed","character_mana_changed","character_empower_changed","character_heat_changed","character_poison_changed","character_blind_changed","character_cold_changed"],"phase":"after_setup","result":"event"},{"args":["character","null","f64","event"],"cpp":"h.rule_give_stacks({self}, {arg0}, I64{{0}}, {arg2}, {arg3})","emits_signals":["character_block_changed","character_lucky_changed","character_regeneration_changed","character_vampirism_changed","character_spikes_changed","character_mana_changed","character_empower_changed","character_heat_changed","character_poison_changed","character_blind_changed","character_cold_changed"],"phase":"after_setup","result":"event"},{"args":["character","null","bool"],"cpp":"h.rule_give_stacks({self}, {arg0}, I64{{0}}, {arg2}, no_event)","emits_signals":["character_block_changed","character_lucky_changed","character_regeneration_changed","character_vampirism_changed","character_spikes_changed","character_mana_changed","character_empower_changed","character_heat_changed","character_poison_changed","character_blind_changed","character_cold_changed"],"phase":"after_setup","result":"event"},{"args":["character","null","bool","event"],"cpp":"h.rule_give_stacks({self}, {arg0}, I64{{0}}, {arg2}, {arg3})","emits_signals":["character_block_changed","character_lucky_changed","character_regeneration_changed","character_vampirism_changed","character_spikes_changed","character_mana_changed","character_empower_changed","character_heat_changed","character_poison_changed","character_blind_changed","character_cold_changed"],"phase":"after_setup","result":"event"}]],["calls","gd_core/CoreItem.gd::opponent",{"args":[],"cpp":"h.rule_base_opponent({self})","result":"character"}],["calls","gd_core/CoreItem.gd::character",{"args":[],"cpp":"h.rule_base_character({self})","result":"character"}],["static_calls","CoreConst.getDebuffs",{"args":[],"cpp":"h.rule_core_const_debuffs()","emits_signals":[],"producer_nonempty":true,"ready_effect":"readonly_no_dispatch","receiver_class":"gd_core/CoreConst.gd","receiver_symbol":"CoreConst","result":"i64_enum_view"}],["fields","gd_core/CoreItem.gd::ctx",{"common_lifecycle_owned":true,"cpp":"h.rule_item_context(self)","do_not_reinitialize_in_ready":true,"emits_signals":[],"field_id":"core_ctx","phase":"after_setup","readonly":true,"source_annotation":"","source_initializer_ast":null,"storage":"base","type":"context"}],["calls","character::getStacks",[{"args":["i64"],"cpp":"h.rule_sustain_get_stacks({recv}, {arg0})","emits_signals":[],"phase":"after_setup","ready_effect":"readonly_no_dispatch","result":"i64"}]],["calls","gd_core/CoreItem.gd::getBaseChance",[{"args":[],"cpp":"h.rule_more_base_chance({self})","emits_signals":[],"phase":"after_setup","ready_effect":"readonly_no_dispatch","result":"f64"}]],["calls","gd_core/CoreItem.gd::giveBuffPower",[{"args":["i64","i64"],"argument_domain":{"arg0":"existing Int key100..110;not a stack bitmask"},"cpp":"h.rule_scalar_give_buff_power({self}, {arg0}, {arg1})","emits_signals":[],"phase":"after_setup","result":"void"},{"args":["i64","f64"],"argument_domain":{"arg0":"existing Int key100..110;not a stack bitmask"},"cpp":"h.rule_scalar_give_buff_power({self}, {arg0}, {arg1})","emits_signals":[],"phase":"after_setup","result":"void"},{"args":["i64","bool"],"argument_domain":{"arg0":"existing Int key100..110;not a stack bitmask"},"cpp":"h.rule_scalar_give_buff_power({self}, {arg0}, {arg1})","emits_signals":[],"phase":"after_setup","result":"void"}]],["calls","item::getBaseChance",[{"args":[],"cpp":"h.rule_more_base_chance({recv})","emits_signals":[],"phase":"after_setup","ready_effect":"readonly_no_dispatch","result":"f64"}]],["calls","item::giveBuffPower",[{"args":["i64","i64"],"argument_domain":{"arg0":"existing Int key100..110;not a stack bitmask"},"cpp":"h.rule_scalar_give_buff_power({recv}, {arg0}, {arg1})","emits_signals":[],"phase":"after_setup","result":"void"},{"args":["i64","f64"],"argument_domain":{"arg0":"existing Int key100..110;not a stack bitmask"},"cpp":"h.rule_scalar_give_buff_power({recv}, {arg0}, {arg1})","emits_signals":[],"phase":"after_setup","result":"void"},{"args":["i64","bool"],"argument_domain":{"arg0":"existing Int key100..110;not a stack bitmask"},"cpp":"h.rule_scalar_give_buff_power({recv}, {arg0}, {arg1})","emits_signals":[],"phase":"after_setup","result":"void"}]],["calls","character::getMana",{"args":[],"cpp":"h.rule_character_stack({recv}, 105)","result":"i64"}],["calls","gd_core/CoreItem.gd::activate",[{"args":[],"cpp":"h.rule_activate({self})","emits_signals":["activated"],"result":"event"},{"args":["damage_result"],"cpp":"h.rule_activate({self}, {arg0})","emits_signals":["activated"],"result":"event"},{"args":["damage_result","bool"],"cpp":"h.rule_activate({self}, {arg0}, false, {arg1})","emits_signals":["activated"],"result":"event"},{"animation_override_proof":"Int or Null override only controls empty installed NativeHooks.playActivationAnimation;provided arguments still evaluated before call.","args":["damage_result","bool","bool"],"cpp":"h.rule_activate({self}, {arg0}, {arg2}, {arg1})","emits_signals":["activated"],"result":"event"},{"animation_override_proof":"Int or Null override only controls empty installed NativeHooks.playActivationAnimation;provided arguments still evaluated before call.","args":["damage_result","bool","bool","i64"],"cpp":"h.rule_activate({self}, {arg0}, {arg2}, {arg1})","emits_signals":["activated"],"result":"event"},{"animation_override_proof":"Int or Null override only controls empty installed NativeHooks.playActivationAnimation;provided arguments still evaluated before call.","args":["damage_result","bool","bool","null"],"cpp":"h.rule_activate({self}, {arg0}, {arg2}, {arg1})","emits_signals":["activated"],"result":"event"},{"animation_override_proof":"Int or Null override only controls empty installed NativeHooks.playActivationAnimation;provided arguments still evaluated before call.","args":["null"],"cpp":"h.rule_activate({self}, no_damage, false, true)","emits_signals":["activated"],"result":"event"},{"animation_override_proof":"Int or Null override only controls empty installed NativeHooks.playActivationAnimation;provided arguments still evaluated before call.","args":["null","bool"],"cpp":"h.rule_activate({self}, no_damage, false, {arg1})","emits_signals":["activated"],"result":"event"},{"animation_override_proof":"Int or Null override only controls empty installed NativeHooks.playActivationAnimation;provided arguments still evaluated before call.","args":["null","bool","bool"],"cpp":"h.rule_activate({self}, no_damage, {arg2}, {arg1})","emits_signals":["activated"],"result":"event"},{"animation_override_proof":"Int or Null override only controls empty installed NativeHooks.playActivationAnimation;provided arguments still evaluated before call.","args":["null","bool","bool","i64"],"cpp":"h.rule_activate({self}, no_damage, {arg2}, {arg1})","emits_signals":["activated"],"result":"event"},{"animation_override_proof":"Int or Null override only controls empty installed NativeHooks.playActivationAnimation;provided arguments still evaluated before call.","args":["null","bool","bool","null"],"cpp":"h.rule_activate({self}, no_damage, {arg2}, {arg1})","emits_signals":["activated"],"result":"event"}]],["calls","gd_core/CoreItem.gd::getAffectedItems",[{"args":[],"cpp":"h.rule_base_affected_items({self})","result":"item_array"},{"args":["i64"],"cpp":"h.rule_base_affected_items({self}, {arg0})","result":"item_array"}]],["calls","gd_core/CoreItem.gd::useMana",[{"args":["i64"],"cpp":"h.rule_stack_use_mana({self}, {arg0}, no_event)","dispatches":["character"],"emits_signals":["character_mana_changed"],"result":"event"},{"args":["i64","event"],"cpp":"h.rule_stack_use_mana({self}, {arg0}, {arg1})","dispatches":["character"],"emits_signals":["character_mana_changed"],"result":"event"},{"args":["f64"],"cpp":"h.rule_stack_use_mana({self}, {arg0}, no_event)","dispatches":["character"],"emits_signals":["character_mana_changed"],"result":"event"},{"args":["f64","event"],"cpp":"h.rule_stack_use_mana({self}, {arg0}, {arg1})","dispatches":["character"],"emits_signals":["character_mana_changed"],"result":"event"},{"args":["bool"],"cpp":"h.rule_stack_use_mana({self}, {arg0}, no_event)","dispatches":["character"],"emits_signals":["character_mana_changed"],"result":"event"},{"args":["bool","event"],"cpp":"h.rule_stack_use_mana({self}, {arg0}, {arg1})","dispatches":["character"],"emits_signals":["character_mana_changed"],"result":"event"}]],["calls","item::character",{"args":[],"cpp":"h.rule_gem_item_character({recv})","emits_signals":[],"external_entry_required":["character"],"ready_effect":"readonly_no_dispatch","replace_existing_binding_if_present":true,"result":"character"}],["calls","item::opponent",{"args":[],"cpp":"h.rule_opponent({recv})","dispatch_entry":"opponent","result":"character"}],["calls","gd_core/CoreItem.gd::getTypes",{"args":[],"result":"i64_array","cpp":"h.rule_dynamic_base_get_types({self})","phase":"after_setup","ready_effect":"readonly_no_dispatch","emits_signals":[]}],["calls","item::getTypes",{"args":[],"result":"i64_array","cpp":"h.rule_dynamic_get_types({recv})","phase":"after_setup","dispatches":["getTypes"]}],["calls","item::getAffectedItems",{"args":[],"result":"item_array","cpp":"h.rule_item_affected_items_default({recv})","phase":"after_setup","dispatches":["getAffectedItems"],"external_entry_required":["getAffectedItems"]}],["literal_methods","descriptor::getP",{"cpp":"h.template rule_descriptor_param<catalog::ParamKey::{key}>({recv})","keys":{"acc":"acc","accuracy":"accuracy","activations":"activations","advance":"advance","ampbonus":"ampbonus","attackspeed":"attackspeed","attackst":"attackst","bagweight":"bagweight","basecd":"basecd","blind":"blind","blind_self":"blind_self","block":"block","block2":"block2","blockbonus":"blockbonus","blockfactor":"blockfactor","blockfordam":"blockfordam","blockpercard":"blockpercard","blockperhealth":"blockperhealth","blockremoval":"blockremoval","blockt":"blockt","bonus_damblock":"bonus_damblock","bonuschance":"bonuschance","bonusdam":"bonusdam","bonusdur":"bonusdur","bonusspeed":"bonusspeed","bonusvalue":"bonusvalue","bookchance":"bookchance","buff":"buff","buffedcd":"buffedcd","buffedstam":"buffedstam","buffremoval":"buffremoval","buffs":"buffs","buffs2":"buffs2","buffs_amulet":"buffs_amulet","buffst":"buffst","buffsteal":"buffsteal","cards":"cards","cd":"cd","cdadvance":"cdadvance","cdadvance_base":"cdadvance_base","cdadvance_bonus":"cdadvance_bonus","cdincrease":"cdincrease","chance":"chance","chance_vamp":"chance_vamp","charges":"charges","cleanse":"cleanse","cleanses":"cleanses","cold":"cold","cold2":"cold2","coldonhit":"coldonhit","coldresist":"coldresist","coldt":"coldt","crit":"crit","critchance":"critchance","critdam":"critdam","crits":"crits","dam":"dam","dam_blind":"dam_blind","dam_empower":"dam_empower","dam_flat":"dam_flat","dam_perm":"dam_perm","dam_spikes":"dam_spikes","dam_temp":"dam_temp","dam_tile":"dam_tile","damagegain":"damagegain","damagereduction":"damagereduction","damblock":"damblock","damblock2":"damblock2","dambonus":"dambonus","dambuff":"dambuff","damfactor":"damfactor","damforpoison":"damforpoison","damincrease":"damincrease","dampercard":"dampercard","damperdebuff":"damperdebuff","damperheat":"damperheat","damperspike":"damperspike","damreduction":"damreduction","damresistance":"damresistance","damt":"damt","darkspeed":"darkspeed","debuffs":"debuffs","debufft":"debufft","delay":"delay","dmgreduction":"dmgreduction","dodge":"dodge","dur":"dur","dur_1":"dur_1","dur_base":"dur_base","dur_blind":"dur_blind","dur_bonus":"dur_bonus","dur_cold":"dur_cold","dur_dmgreduction":"dur_dmgreduction","dur_invu":"dur_invu","dur_rage":"dur_rage","dur_resist":"dur_resist","dur_self_stun":"dur_self_stun","dur_speed":"dur_speed","dur_stun":"dur_stun","dur_stun_amulet":"dur_stun_amulet","dur_stunself":"dur_stunself","dur_unhealing":"dur_unhealing","effects":"effects","empower":"empower","empower_holy":"empower_holy","empowerdam":"empowerdam","empowert":"empowert","fatigue":"fatigue","fatiguemana":"fatiguemana","fire":"fire","flatsteal":"flatsteal","foodspeed":"foodspeed","gain":"gain","gained":"gained","gempower":"gempower","gold":"gold","gold1":"gold1","gold2":"gold2","goldvalue":"goldvalue","hatch":"hatch","heal":"heal","heal_bonus":"heal_bonus","heal_dark":"heal_dark","heal_food":"heal_food","heal_regen":"heal_regen","healamp":"healamp","healingreduction":"healingreduction","healreduction":"healreduction","health":"health","healthamp":"healthamp","healthreduction":"healthreduction","healtht":"healtht","healtht_opp":"healtht_opp","heat":"heat","heat1":"heat1","heat2":"heat2","heatt":"heatt","heatt1":"heatt1","heatt2":"heatt2","heatt3":"heatt3","hits":"hits","insideitems":"insideitems","lifesteal":"lifesteal","lifesteal_factor":"lifesteal_factor","lifesteal_scaling":"lifesteal_scaling","lifesteal_weapon":"lifesteal_weapon","luck":"luck","luck2":"luck2","luckneeded":"luckneeded","luckt":"luckt","lucky":"lucky","mana":"mana","mana1":"mana1","mana2":"mana2","manacost":"manacost","manaforblock":"manaforblock","manaonhit":"manaonhit","manat":"manat","manat1":"manat1","manat2":"manat2","manat3":"manat3","max":"max","max1":"max1","max2":"max2","max_regen":"max_regen","maxblock":"maxblock","maxhealth":"maxhealth","maxhealth_base":"maxhealth_base","maxhealth_bonus":"maxhealth_bonus","maxhealth_item":"maxhealth_item","maxhealth_spell":"maxhealth_spell","maxhealth_use":"maxhealth_use","maxspeed":"maxspeed","maxspikes":"maxspikes","maxspikes_food":"maxspikes_food","maxstamina":"maxstamina","missdam":"missdam","num":"num","opphpt":"opphpt","ownhpt":"ownhpt","penalty":"penalty","petspeed":"petspeed","poison":"poison","poison2":"poison2","poisononhit":"poisononhit","poisonperspike":"poisonperspike","poisonpierce":"poisonpierce","poisont":"poisont","pos":"pos","potions":"potions","purge":"purge","ragedamreduction":"ragedamreduction","ragespeed":"ragespeed","reflect":"reflect","refund":"refund","refund_buffs":"refund_buffs","refund_stamina":"refund_stamina","regen":"regen","regen_holy":"regen_holy","regeneration":"regeneration","regent":"regent","reincarnate_health":"reincarnate_health","remove":"remove","resist":"resist","revealspeed":"revealspeed","round1":"round1","round2":"round2","sale":"sale","sales":"sales","scale1":"scale1","scale2":"scale2","scale3":"scale3","scale4":"scale4","selfdam":"selfdam","skillround":"skillround","slow":"slow","speed":"speed","speed2":"speed2","speed3":"speed3","speed_blind":"speed_blind","speed_cold":"speed_cold","speed_dark":"speed_dark","speed_rage":"speed_rage","speedbonus":"speedbonus","speedbuff":"speedbuff","speedincrease":"speedincrease","speedperspike":"speedperspike","speedreduction":"speedreduction","spikedam":"spikedam","spikes":"spikes","spikest":"spikest","stamina":"stamina","stamina2":"stamina2","staminacost":"staminacost","staminaregen":"staminaregen","staminat":"staminat","staminat1":"staminat1","staminat2":"staminat2","steal":"steal","time":"time","unhealing":"unhealing","unhealing2":"unhealing2","uniques":"uniques","uniquest":"uniquest","use":"use","used":"used","value":"value","vamp":"vamp","vampirism":"vampirism","vampirism2":"vampirism2","weight":"weight"},"phase":"after_setup","ready_effect":"readonly_no_dispatch","result":"f64"}],["fields","gd_core/CoreItem.gd::descriptor",{"common_lifecycle_owned":true,"cpp":"h.rule_item_descriptor(self)","do_not_reinitialize_in_ready":true,"field_id":"core_descriptor","phase":"after_setup","readonly":true,"storage":"base","type":"descriptor"}],["entry_points","character",{"args":[],"result":"character"}],["entry_points","getAffectedItems",{"args":["i64"],"result":"item_array"}],["entry_points","opponent",{"args":[],"result":"character"}],["entry_points","getTypes",{"args":[],"result":"i64_array"}],["attributes","context::util",{"cpp":"h.rule_context_util({recv})","emits_signals":[],"phase":"after_setup","readonly":true,"ready_effect":"readonly_no_dispatch","type":"core_util"}],["attributes","item::descriptor",{"cpp":"h.rule_item_descriptor({recv})","phase":"after_setup","readonly":true,"type":"descriptor"}]],"frozen_functions":[{"path":"native_sim_cpp/versions/1.1.10/gen/shards/shard_00.cpp","line":8447,"marker":"gd::GdVal Gd__gd_core_items__Exclusive__Bewitchment::fn_doCooldownEffect(","sha256":"2004bf3a31636fc3fe20e79381d0a8c08fb5bff7f7f908897e19adc5702b2047"},{"path":"native_sim_cpp/versions/1.1.10/gen/shards/shard_00.cpp","line":4307,"marker":"gd::GdVal Gd__gd_core__CoreItem::fn_getLeastStacks(","sha256":"2d2885fe9ed31b629da5125232582f55a58b6157c145b700f7d2ff4fa2176961"},{"path":"native_sim_cpp/versions/1.1.10/gen/shards/shard_00.cpp","line":2580,"marker":"gd::GdVal Gd__gd_core__CoreItem::fn_getChance(","sha256":"6fdd8f108d867534a00105aee93e27649c8531c186c907bff182a064734bbbcc"},{"path":"native_sim_cpp/versions/1.1.10/gen/shards/shard_00.cpp","line":2598,"marker":"gd::GdVal Gd__gd_core__CoreItem::fn_rollChance(","sha256":"bcc01de3e5b2c497ad2f88457f6edcc8730e15e223e93088b5acd831d1d5848c"},{"path":"native_sim_cpp/versions/1.1.10/gen/shards/shard_00.cpp","line":2818,"marker":"gd::GdVal Gd__gd_core__CoreItem::fn_giveStacks(","sha256":"81566ad123474816399aba6b5c9494711bf6fa82299f296d1570572a16dc301c"},{"path":"native_sim_cpp/versions/1.1.10/gen/shards/shard_02.cpp","line":3798,"marker":"gd::GdVal Gd__gd_core__CoreCharacter::fn_gainStacks(","sha256":"47efb5ed3789700b3a8bf63df491ef103e30296c89e8b954867ccbe03eebd979"},{"path":"native_sim_cpp/versions/1.1.10/gen/shards/shard_00.cpp","line":6493,"marker":"gd::GdVal Gd__gd_core__CoreBuff::fn_gainStacks(","sha256":"ffc8838f32bb16ef6cdaa007ae2061d35889ae928313ed3019e5ba94b88af378"},{"path":"native_sim_cpp/versions/1.1.10/gen/shards/shard_03.cpp","line":1360,"marker":"gd::GdVal Gd__gd_core__CoreRng::fn_pickRandomElement(","sha256":"fb9a1879f41cf5af313b85588e58bd4c813e7c93563e4e1935c9acb6edc2539e"},{"path":"native_sim_cpp/versions/1.1.10/gd_rt.cpp","line":551,"marker":"GdVal gd_mul_slow(","sha256":"1821b3fbf7d7424f9f5dc14fccd61077bd4740f70f48d94d12569fa6dc0b245e"},{"path":"native_sim_cpp/versions/1.1.10/gd_rt.cpp","line":624,"marker":"GdVal gd_round(","sha256":"b98f5c0faa9c32df05358f35c1bd7dc57ee5699327ee5d1063ce3ca4222b6eeb"},{"path":"native_sim_cpp/versions/1.1.10/gd_rt.cpp","line":1065,"marker":"GdVal GdDict::get(","sha256":"7056b3fc714b0d5135ebedf2965f9224bd9195bde1868ca351efc5bb2476bca0"},{"path":"native_sim_cpp/versions/1.1.10/gd_rt.cpp","line":1650,"marker":"GdVal call_method(BattleCtx& ctx,","sha256":"97ab5803e442f761b541c3ef5a27e13129854bc89d5e33646462d8deb4ae0230"},{"path":"native_sim_cpp/versions/1.1.10/engine_wrapper.cpp","line":1518,"marker":"static bool valid_replay_buffs(","sha256":"10cddccfc6879d462e7c2dfee83441ac586643a63e1f4e45970bf06d1ca83b89"},{"path":"native_sim_cpp/static_v1/generator/host_methods.inc","marker":"F64 rule_base_get_chance(","sha256":"ea264fc180644a1fbb6d821248726c93979be39837fbd68aa583ca1d0862accf"},{"path":"native_sim_cpp/static_v1/generator/host_methods.inc","marker":"template<class N> bool rule_roll_chance(","sha256":"8df2798967bdc6ab84d1509f87564e39a43f314c88756389eb363748afb1356e"},{"path":"native_sim_cpp/static_v1/generator/host_methods.inc","marker":"bool rule_roll_chance(EntityId self)","sha256":"99f3d3d0baf41f45627446fcc7024e04202bf0328394b9bf7d3d3b37e6fc980f"},{"path":"native_sim_cpp/static_v1/generator/random_stack_atoms.inc","marker":"EventId rule_random_stack_give(","sha256":"c5bdce8d4ee41b92568203e4ff8fc7b93da4ca761a00167ee0420efc3365af63"},{"path":"native_sim_cpp/static_v1/generator/type_count_atoms.inc","marker":"type_counts::Snapshot rule_count_types_snapshot(","sha256":"30274f153c1656f5a37f8c35cbfdf4866531cdec0263ee29707abbe604b1e0c0"}],"source_sha256":"55504c3790f74028f21ca5c2cdd87b928439915a2ea23a8229c734717706accb","runtime_sha256":"850d14676efdc5b17f2fc0d8bcac2c1e4a7cf9b40c456ff48c6d9d082adfda4e"}''')
