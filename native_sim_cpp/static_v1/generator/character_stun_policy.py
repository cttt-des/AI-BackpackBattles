"""Authorize only the two actual Character.stun calls with explicit Item self."""
import json
import frontend as F
import typed_pass as T

POLICY='character_stun_consumers'
DOMAIN='exact_bazooka_hogus_character_stun_self_origin'
KEY='character::stun'
CALLERS={'gd_core_items/Exclusive/Bazooka.gd':'onDealtDamage',
         'gd_core_items/Exclusive/HogusBogus.gd':'doCooldownEffect'}
REFS=tuple('native_sim_cpp/static_v1/'+x for x in (
    'generator/character_stun_atoms.inc','generator/combat_scalar_atoms.inc',
    'runtime/rng.hpp','runtime/damage_runtime.hpp','runtime/event_runtime.hpp','runtime/core_frame.inc'))

def digest(value):return F.sha(json.dumps(F.serialize(value),sort_keys=True,separators=(',',':'),allow_nan=False).encode())

def make_policy(program,contract):
    callers={}
    for owner,method in CALLERS.items():
        actual,fn=program.method(owner,method)
        if actual!=owner:raise T.Unsupported(POLICY,'actual caller must own Source method')
        matches=[node for node,_,_ in F.walk(fn.body) if type(node).__name__=='CallExpr' and
            type(node.callee).__name__=='AttrExpr' and node.callee.attr=='stun' and
            type(node.callee.recv).__name__=='CallExpr' and F.symbol_path(node.callee.recv.callee)=='character']
        if len(matches)!=1:raise T.Unsupported(POLICY,'one exact direct stun per actual caller required')
        node=matches[0]
        if (len(node.args)!=(3 if owner.endswith('Bazooka.gd') else 2) or
            type(node.args[1]).__name__!='IdentExpr' or node.args[1].name!='self'):
            raise T.Unsupported(POLICY,'actual explicit self Item origin required')
        callers[owner]={'method':method,'source_sha256':F.sha(program.sources[owner].encode()),
            'method_ast_sha256':digest(fn),'expression_ast_sha256':digest(node)}
    return {'enabled':True,'domain':DOMAIN,'source_universe_sha256':digest({src:F.sha(text.encode()) for src,text in program.sources.items()}),
        'callers':callers,'binding':contract.get('calls',{}).get(KEY),
        'common_source':{'source_sha256':F.sha(program.sources['gd_core/CoreCharacter.gd'].encode()),
            'stun_ast_sha256':digest(program.method('gd_core/CoreCharacter.gd','stun')[1])},
        'refs':[{'path':path,'sha256':F.sha((F.ROOT/path).read_bytes())}for path in REFS]}

def authorize(lowerer,node,path,result):
    if result.op!='call' or result.data.get('key')!=KEY:return
    policy=lowerer.contract.get(POLICY,{})
    if (policy.get('enabled') is not True or policy!=make_policy(lowerer.program,lowerer.contract) or
        lowerer.owner not in CALLERS or lowerer.leaf!=lowerer.owner or
        lowerer.current_method!=CALLERS[lowerer.owner]):
        raise T.Unsupported(path,'Character.stun is limited to its exact two Source/self consumers')
    row=policy['callers'][lowerer.owner]
    if digest(node)!=row['expression_ast_sha256'] or 'self' in lowerer.locals:
        raise T.Unsupported(path,'Character.stun must retain its actual complete expression and explicit self')
    children=result.children
    if (len(children)not in(3,4) or children[0].type!='character' or children[1].type!='f64' or
        children[2].type!='item' or children[2].op!='self' or
        (len(children)==4 and children[3].type!='event') or
        result.data.get('binding')not in policy['binding']):
        raise T.Unsupported(path,'Character.stun must retain F64/self/Event transport without re-evaluation')
