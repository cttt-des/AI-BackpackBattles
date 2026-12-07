"""Rat's one ready-owned factory reached through its actual virtual helper.

This authorizes an existing AST factory; it supplies no replacement rule or
allocation primitive. The compiler must retain its ordinary shape/count check.
"""
import json

import frontend as F
import typed_pass as T
from source_identifier_projection import cpp_function

POLICY = 'rat_source_factory'
DOMAIN = 'exact_rat_ready_virtual_init_single_self_source'
OWNER = 'gd_core_items/Exclusive/Rat.gd'
CHEF = 'gd_core_items/Exclusive/RatChef.gd'
FOREST = 'gd_core_items/Exclusive/ForestFriend.gd'
ITEM = 'gd_core_items/Item.gd'
CORE = 'gd_core/CoreItem.gd'
HELPER = OWNER + '::initRat'
READY_TOKEN = (OWNER, OWNER, '_readyInit', (), False, False, False)
FACTORY = {'args': [], 'cpp': 'h.rule_create_damage_source({self})',
           'emits_signals': [], 'phase': 'after_setup',
           'ready_effect': 'owned_source_only_no_scalar_read',
           'restriction': 'single_self_damage_source_assignment', 'result': 'damage_source'}
SET_ITEM = {'args': ['item'], 'cpp': 'h.rule_set_damage_source_item({recv}, {arg0})',
            'emits_signals': [], 'phase': 'after_setup',
            'ready_effect': 'owned_source_from_common_ready_fields', 'result': 'damage_source'}
FIELD = {'field_id': 'damage_source', 'initial_cpp': 'no_damage',
         'storage': 'base', 'type': 'damage_source'}
CPP_FUNCTIONS = (
    ('native_sim_cpp/versions/1.1.10/gen/shards/shard_06.cpp',
     'gd::GdVal Gd__gd_core_items__Exclusive__Rat::fn_initRat('),
    ('native_sim_cpp/versions/1.1.10/gen/shards/shard_06.cpp',
     'gd::GdVal Gd__gd_core_items__Exclusive__Rat::fn__readyInit('),
    ('native_sim_cpp/versions/1.1.10/gen/shards/shard_07.cpp',
     'gd::GdVal Gd__gd_core_items__Exclusive__RatChef::fn_initRat('),
    ('native_sim_cpp/static_v1/generator/host_methods.inc',
     'DamageId rule_create_damage_source(EntityId self) {'),
    ('native_sim_cpp/static_v1/generator/host_methods.inc',
     'DamageId rule_set_damage_source_item(DamageId handle,EntityId self) {'),
)
CPP_FILES = ('native_sim_cpp/versions/1.1.10/engine_wrapper.cpp',
             'native_sim_cpp/static_v1/kernel_api.cpp')


def digest(value):
    return F.sha(json.dumps(F.serialize(value), sort_keys=True,
                           separators=(',', ':'), allow_nan=False).encode())


def owned(program, owner, method):
    result = program.method(owner, method)
    if result is None or result[0] != owner:
        raise T.Unsupported(POLICY, 'required actual declaring-owner method changed:' + owner + '::' + method)
    return result[1]


def source_inventory(program):
    # This also detects new literal callback/reflection mentions, not merely
    # direct calls in the Rat body. The complete effective universe is hashed
    # below; constructed method-name reflection has no typed public binding.
    mentions = {owner: F.sha(text.encode()) for owner, text in program.sources.items()
                if 'initRat' in text}
    if set(mentions) != {OWNER, CHEF}:
        raise T.Unsupported(POLICY, 'initRat acquired another Source caller/reference')
    references = []
    for owner in sorted(mentions):
        for fn in program.classes[owner].decl.funcs:
            for node, path, _ in F.walk(fn):
                if ((type(node).__name__ == 'IdentExpr' and node.name == 'initRat') or
                        (type(node).__name__ == 'AttrExpr' and node.attr == 'initRat') or
                        (type(node).__name__ == 'SuperCallExpr' and node.method == 'initRat') or
                        (type(node).__name__ == 'LitExpr' and node.kind == 'str' and 'initRat' in node.val)):
                    references.append({'owner': owner, 'method': fn.name, 'path': path,
                                       'node_ast_sha256': digest(node)})
    if (len(references) != 1 or references[0]['owner'] != OWNER or
            references[0]['method'] != '_readyInit' or references[0]['path'] != '$.body[1].expr.callee'):
        raise T.Unsupported(POLICY, 'initRat must have one bare virtual call in Rat ready only')
    return mentions, references


def shapes(program):
    expected = [OWNER, FOREST, ITEM, CORE]
    if program.lineage(OWNER) != expected or program.lineage(CHEF) != [CHEF, *expected]:
        raise T.Unsupported(POLICY, 'actual Rat/RatChef ready lineage changed')
    ready, helper = owned(program, OWNER, '_readyInit'), owned(program, OWNER, 'initRat')
    chef_helper = owned(program, CHEF, 'initRat')
    if ready.params or helper.params or chef_helper.params or len(ready.body) != 2 or len(helper.body) != 3:
        raise T.Unsupported(POLICY, 'Rat requires its zero-argument ready and complete three-node helper')
    first, call = ready.body[0], ready.body[1]
    if (type(first).__name__ != 'ExprStmt' or type(first.expr).__name__ != 'SuperCallExpr' or
            first.expr.method != '_readyInit' or first.expr.args or
            type(call).__name__ != 'ExprStmt' or type(call.expr).__name__ != 'CallExpr' or
            type(call.expr.callee).__name__ != 'IdentExpr' or call.expr.callee.name != 'initRat' or call.expr.args):
        raise T.Unsupported(POLICY, 'Rat ready must keep super then one actual virtual initRat call')
    assignment = helper.body[0]
    outer = assignment.val if type(assignment).__name__ == 'AssignStmt' else None
    recv = outer.callee.recv if type(outer).__name__ == 'CallExpr' and type(outer.callee).__name__ == 'AttrExpr' else None
    if (type(assignment).__name__ != 'AssignStmt' or assignment.op != '=' or
            type(assignment.target).__name__ != 'IdentExpr' or assignment.target.name != 'damageSource' or
            type(outer).__name__ != 'CallExpr' or outer.callee.attr != 'setItem' or len(outer.args) != 1 or
            type(outer.args[0]).__name__ != 'IdentExpr' or outer.args[0].name != 'self' or
            type(recv).__name__ != 'CallExpr' or F.symbol_path(recv.callee) != 'CoreDamageSource.new' or recv.args):
        raise T.Unsupported(POLICY, 'Rat factory must remain one nonescaping new().setItem(self) assignment')
    for row, field in zip(helper.body[1:], ('poison', 'blind')):
        value = row.val if type(row).__name__ == 'AssignStmt' else None
        param = value.args[0] if type(value).__name__ == 'CallExpr' and len(value.args) == 1 else None
        if (type(row).__name__ != 'AssignStmt' or row.op != '=' or F.symbol_path(row.target) != field or
                type(value).__name__ != 'CallExpr' or F.symbol_path(value.callee) != 'int' or
                type(param).__name__ != 'CallExpr' or F.symbol_path(param.callee) != 'getP' or len(param.args) != 1 or
                type(param.args[0]).__name__ != 'LitExpr' or param.args[0].kind != 'str' or param.args[0].val != field):
            raise T.Unsupported(POLICY, 'Rat ordered poison/blind initialization changed')
    if len(chef_helper.body) != 1 or type(chef_helper.body[0]).__name__ != 'PassStmt':
        raise T.Unsupported(POLICY, 'RatChef virtual initRat must stay actual Pass')
    if program.fields(OWNER).get('damageSource', (None,))[0] != CORE:
        raise T.Unsupported(POLICY, 'Rat must write the existing common damageSource field')
    # No ancestor ready can allocate a second source on this lineage.
    for ancestor in expected[1:]:
        fn = owned(program, ancestor, '_readyInit')
        if any(type(node).__name__ == 'CallExpr' and F.symbol_path(node.callee) == 'CoreDamageSource.new'
               for node, _, _ in F.walk(fn)):
            raise T.Unsupported(POLICY, 'Rat ancestor ready acquired another Source factory')
    mentions, references = source_inventory(program)
    return ready, helper, mentions, references


def make_policy(program):
    ready, helper, mentions, references = shapes(program)
    owners = (OWNER, CHEF, FOREST, ITEM, CORE)
    return {'enabled': True, 'domain': DOMAIN, 'kind': 363, 'owner': OWNER, 'helper': 'initRat',
            'ratchef_kind': 364, 'recipe_sha256': program.identities.get('recipe_sha256'),
            'reference_dll_sha256': program.identities.get('target_dll_sha256'),
            'parser_effective_sha256': program.identities.get('parser_effective_sha256'),
            'runtime_raw_sha256': F.sha(F.RUNTIME.read_bytes()),
            'source_universe_sha256': digest({owner: F.sha(text.encode()) for owner, text in program.sources.items()}),
            'lineages': {owner: program.lineage(owner) for owner in (OWNER, CHEF)},
            'sources': {owner: F.sha(program.sources[owner].encode()) for owner in owners},
            'ready_methods': {owner + '::_readyInit': digest(owned(program, owner, '_readyInit')) for owner in owners},
            'helper_ast_sha256': digest(helper), 'ratchef_helper_ast_sha256': digest(owned(program, CHEF, 'initRat')),
            'factory_assignment_ast_sha256': digest(helper.body[0]),
            'caller_ast_sha256': digest(ready.body[1]), 'mention_sources': mentions, 'references': references,
            'factory_binding': FACTORY, 'set_item_binding': SET_ITEM, 'common_field_binding': FIELD,
            'cpp_functions': [{'path': path, 'marker': marker, 'sha256': F.sha(cpp_function(path, marker).encode())}
                              for path, marker in CPP_FUNCTIONS],
            'cpp_refs': [{'path': path, 'sha256': F.sha((F.ROOT / path).read_bytes())} for path in CPP_FILES],
            'proof': 'Only actual Rat363 initRat reached by the single active Rat ready body may allocate its one existing self-owned Source. The helper remains generated Source AST in source order,with its only caller and all ready ancestors authenticated. No helper entry,callback,reflection,other receiver,extra Source or allocation pool is admitted. RatChef364 keeps virtual dispatch to its actual Pass override and allocates no Rat Source.'}


def contains_helper(value):
    if isinstance(value, str):
        return value == 'initRat' or value.endswith('::initRat') or value.endswith('.initRat')
    if isinstance(value, dict):
        return any(contains_helper(key) or contains_helper(row) for key, row in value.items())
    if isinstance(value, (list, tuple)):
        return any(contains_helper(row) for row in value)
    return False


def validate(program, contract):
    if contract.get(POLICY) != make_policy(program):
        raise T.Unsupported(POLICY, 'complete Rat ready-helper Source/ownership proof differs')
    # Compiler.__init__ adds this one concrete accessor to all base fields.
    # Accept exactly raw contract or that deterministic expansion,not arbitrary
    # extra keys/a second storage cell supplied through a broad subset check.
    field = contract.get('fields', {}).get(CORE + '::damageSource')
    if (contract.get('static_calls', {}).get('CoreDamageSource.new') != FACTORY or
            contract.get('calls', {}).get('damage_source::setItem') != SET_ITEM or
            field not in (FIELD, dict(FIELD, cpp='h.template field<Field::damage_source>(self)'))):
        raise T.Unsupported(POLICY, 'existing single-self factory/initializer/common cell contract changed')
    sections = ('entry_points', 'entries', 'helper_signatures', 'calls', 'static_calls', 'literal_calls',
                'literal_methods', 'timer_factories', 'literal_callback_fanouts', 'literal_bus_connections',
                'literal_signal_emits', 'attributes', 'fields')
    for section in sections:
        if contains_helper(contract.get(section, {})):
            raise T.Unsupported(POLICY, 'initRat cannot be exposed as an entry,Host helper,callback or reflection binding')
    for section in ('calls', 'static_calls', 'literal_methods'):
        if any(key.rsplit('::', 1)[-1] in ('call', 'callv', 'call_deferred')
               for key in contract.get(section, {})):
            raise T.Unsupported(POLICY, 'generic dynamic method invocation is outside Rat ownership')
    obligation = 'every actual instance calls reset_generated_rules before assembly and exactly one generated ready'
    if obligation not in contract.get('cold_entry_obligations', []):
        raise T.Unsupported(POLICY, 'Rat requires the existing one-ready-per-instance CABI obligation')
    runtime = json.loads(F.RUNTIME.read_bytes())
    rows = list(runtime['items'].values())
    if any(rows[kind]['script'].removeprefix('res://') != source for kind, source in ((363, OWNER), (364, CHEF))):
        raise T.Unsupported(POLICY, 'actual Rat/RatChef registration changed')
    return True


def authorize(compiler, leaf, fn, key, args=()):
    """Narrow exception to ONLY the old check's fn.name == _readyInit test.

    Call after ordinary shape/count validation. The compiler's current method
    has not yet been inserted into active,so exactly Rat ready must be active.
    Callers must not cache this context decision or rename the compiled method.
    """
    if key != HELPER or compiler.contract.get(POLICY, {}).get('enabled') is not True:
        return False
    if (leaf != OWNER or fn is not owned(compiler.program, OWNER, 'initRat') or args or
            fn.name != 'initRat' or compiler.active != {READY_TOKEN}):
        raise T.Unsupported(POLICY, 'Rat factory helper requires its exact active zero-argument ready owner')
    # Recheck contract surfaces each time. They must not be bypassed by an old
    # cached approval after an external entry or reflection binding is added.
    validate(compiler.program, compiler.contract)
    return True
