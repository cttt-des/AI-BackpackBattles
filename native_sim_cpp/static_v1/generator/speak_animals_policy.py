"""Exact SpeakwithAnimals49-name ready projection,not a String container.

All Book evaluations keep Source order. Only readonly release/rarity reads and
the nested cache used by the closed tooltip interface are omitted.
"""
import dataclasses
import json

import frontend as F
import typed_pass as T
from source_identifier_projection import cpp_function

POLICY = 'speak_animals_projection'
DOMAIN = 'exact_speak_animals_49_book_calls_cold_pet_cache'
OWNER = 'gd_core_items/Exclusive/SpeakwithAnimals.gd'
DATA = 'gd_core/CoreItemData.gd'
BOOK = 'gd_core/CoreItemBook.gd'
REFS = ('native_sim_cpp/versions/1.1.10/engine_wrapper.cpp',
        'native_sim_cpp/versions/1.1.10/gd_rt.cpp',
        'native_sim_cpp/versions/1.1.10/gd_rt.hpp',
        'native_sim_cpp/versions/1.1.10/gen/shards/shard_13.cpp',
        'native_sim_cpp/versions/1.1.10/gen/shards/shard_02.cpp',
        'native_sim_cpp/versions/1.1.10/gen/shards/shard_07.cpp',
        'native_sim_cpp/static_v1/kernel_api.cpp',
        'native_sim_cpp/static_v1/runtime/input_view.hpp',
        'native_sim_cpp/static_v1/runtime/observation.hpp',
        'native_sim_cpp/static_v1/catalog/catalog.hpp')


def digest(value):
    return F.sha(json.dumps(F.serialize(value), sort_keys=True, separators=(',', ':'), allow_nan=False).encode())


def owned(program, owner, name):
    found = program.method(owner, name)
    if found is None or found[0] != owner:
        raise T.Unsupported(POLICY, 'exact Source-owned method required:' + name)
    return found[1]


def shape(program):
    fields = {row.name: row for row in program.classes[OWNER].decl.vars}
    pets, cache = fields['pets'], fields['petDescriptors']
    if (not pets.is_const or type(pets.init).__name__ != 'ArrayExpr' or len(pets.init.elems) != 49 or
            any(type(n).__name__ != 'LitExpr' or n.kind != 'str' for n in pets.init.elems) or
            len({n.val for n in pets.init.elems}) != 49 or cache.is_const or cache.type_ann is not None or
            type(cache.init).__name__ != 'ArrayExpr' or len(cache.init.elems) != 5 or
            any(type(n).__name__ != 'ArrayExpr' or n.elems for n in cache.init.elems)):
        raise T.Unsupported(POLICY, 'original49 String constants/five empty private buckets required')
    ready = owned(program, OWNER, '_readyInit')
    if ready.params or len(ready.body) != 3:
        raise T.Unsupported(POLICY, 'complete three-node ready required')
    base, sale, loop = ready.body
    if (type(base).__name__ != 'ExprStmt' or type(base.expr).__name__ != 'SuperCallExpr' or
            base.expr.method != '_readyInit' or base.expr.args or
            type(sale).__name__ != 'AssignStmt' or sale.op != '=' or F.symbol_path(sale.target) != 'salesChance' or
            type(loop).__name__ != 'ForStmt' or loop.var != 'pet' or F.symbol_path(loop.seq) != 'pets' or
            len(loop.body) != 2 or type(loop.body[0]).__name__ != 'VarStmt' or loop.body[0].name != 'desc' or
            type(loop.body[1]).__name__ != 'IfStmt' or len(loop.body[1].branches) != 1 or loop.body[1].else_body):
        raise T.Unsupported(POLICY, 'super/sales/one descriptor loop shape changed')
    call = loop.body[0].init
    condition, branch = loop.body[1].branches[0]
    if (type(call).__name__ != 'CallExpr' or F.symbol_path(call.callee) != 'ctx.item_book.getDescriptor' or
            len(call.args) != 1 or F.symbol_path(call.args[0]) != 'pet' or
            type(condition).__name__ != 'CallExpr' or F.symbol_path(condition.callee) != 'desc.isReleased' or condition.args or
            len(branch) != 1 or type(branch[0]).__name__ != 'ExprStmt'):
        raise T.Unsupported(POLICY, 'actual one Book/released/append loop required')
    push = branch[0].expr
    if (type(push).__name__ != 'CallExpr' or type(push.callee).__name__ != 'AttrExpr' or
            push.callee.attr != 'push_back' or len(push.args) != 1 or F.symbol_path(push.args[0]) != 'desc' or
            type(push.callee.recv).__name__ != 'IndexExpr' or F.symbol_path(push.callee.recv.recv) != 'petDescriptors' or
            type(push.callee.recv.key).__name__ != 'CallExpr' or F.symbol_path(push.callee.recv.key.callee) != 'desc.getRarity' or
            push.callee.recv.key.args):
        raise T.Unsupported(POLICY, 'exact private rarity-indexed append changed')
    rarity = owned(program, DATA, 'getRarity')
    if (rarity.params or len(rarity.body) != 1 or type(rarity.body[0]).__name__ != 'ReturnStmt' or
            F.symbol_path(rarity.body[0].expr) != 'rarity'):
        raise T.Unsupported(POLICY, 'rarity getter must remain one readonly field return')
    released = owned(program, DATA, 'isReleased')
    allowed = {'IfStmt', 'ReturnStmt', 'BinExpr', 'UnaryExpr', 'IdentExpr', 'AttrExpr', 'LitExpr'}
    for node, _, _ in F.walk(released.body):
        if type(node).__name__ not in allowed:
            raise T.Unsupported(POLICY, 'release getter has a new side effect/call')
        if type(node).__name__ == 'IdentExpr' and node.name not in {
                'releaseState', 'ReleaseState', '_playtest', '_full_version', '_editor', '_engineer_test'}:
            raise T.Unsupported(POLICY, 'release getter reads a new domain')
        if type(node).__name__ == 'AttrExpr' and F.symbol_path(node) not in ('ReleaseState.Demo', 'ReleaseState.Full'):
            raise T.Unsupported(POLICY, 'release getter has a new property read')
    # The private cache cannot escape to another Source owner or reflection key.
    uses = set()
    for src, ci in program.classes.items():
        for fn in ci.decl.funcs:
            for node, _, _ in F.walk(fn.body):
                if ((type(node).__name__ == 'IdentExpr' and node.name == 'petDescriptors') or
                        (type(node).__name__ == 'AttrExpr' and node.attr == 'petDescriptors')):
                    uses.add(src + '::' + fn.name)
        if any(type(node).__name__ == 'LitExpr' and node.kind == 'str' and
               node.val == 'petDescriptors' for node, _, _ in F.walk(ci.decl)):
            raise T.Unsupported(POLICY, 'private cache gains a reflection key')
    if uses != {OWNER + '::_readyInit', OWNER + '::getRelatedItems'}:
        raise T.Unsupported(POLICY, 'private cache has a new reader/writer/alias')
    return ready, pets, call


def make_policy(program, contract):
    ready, pets, call = shape(program)
    book = contract.get('literal_calls', {}).get('ctx.item_book.getDescriptor', {})
    runtime = json.loads(F.RUNTIME.read_bytes())
    rows = list(runtime['items'].items())
    mappings = []
    for literal in pets.init.elems:
        name = literal.val
        key = book.get('keys', {}).get(name)
        if type(key) is not int or not 0 <= key < len(rows) or rows[key][0] != name:
            raise T.Unsupported(POLICY, 'all49 Book names need their exact existing registry key')
        desc = rows[key][1]['descr']
        if desc['rarity'] not in range(5) or desc.get('releaseState', 1) not in range(3):
            raise T.Unsupported(POLICY, 'registered descriptor would escape the five Source buckets')
        mappings.append({'name': name, 'kind': key, 'literal_id': book['literal_ids'][name],
                         'rarity': desc['rarity'], 'release_state': desc.get('releaseState', 1)})
    dependencies = {OWNER: ('_readyInit', 'getRelatedItems', 'canAffect', 'doCooldownEffect'),
                    DATA: ('isReleased', 'getRarity'), BOOK: ('getDescriptor', 'register'),
                    'gd_core/CoreUtil.gd': ('flatten',),
                    'gd_core_items/Item.gd': ('canShowBuildIntoRecipesTooltip',)}
    return {'enabled': True, 'domain': DOMAIN, 'kind': 414, 'owner': OWNER,
            'recipe_sha256': program.identities.get('recipe_sha256'),
            'reference_dll_sha256': program.identities.get('target_dll_sha256'),
            'parser_effective_sha256': program.identities.get('parser_effective_sha256'),
            'source_universe_sha256': digest(program.identities.get('sources')),
            'runtime_raw_sha256': F.sha(F.RUNTIME.read_bytes()),
            'class_ast_sha256': digest(program.classes[OWNER].decl),
            'methods': {owner + '::' + name: digest(owned(program, owner, name))
                        for owner, names in dependencies.items() for name in names},
            'book_binding': book, 'ordered_mappings': mappings,
            'book_cpp_sha256': F.sha(cpp_function('native_sim_cpp/static_v1/generator/host_methods.inc',
                'template<std::uint16_t Kind,std::uint16_t LiteralToken> DescriptorRef rule_book_descriptor() const {').encode()),
            'refs': [{'path': path, 'sha256': F.sha((F.ROOT / path).read_bytes())} for path in REFS],
            'proof': 'The exact49 Book calls retain their original order after super and salesChance. Book lazy placeholder creation is not assumed inert. Only the subsequent field-only isReleased/getRarity reads and private cache append are omitted. Their CoreItemData receiver is nonnull registered metadata or a real named placeholder;registered rarity is sealed ABI metadata in0..4 and placeholder rarity is Int0. Getters have no calls,dispatch,RNG,signal or write. The five fresh nested buckets have no admitted observer;only cold getRelatedItems flattens them and its only indirect caller is cold canShowBuildIntoRecipesTooltip. No String container,tooltip,getter or reflection API is opened. Actual Pet predicate and doCooldownEffect remain unmodified Source AST.'}


def validate(program, contract):
    if contract.get(POLICY) != make_policy(program, contract):
        raise T.Unsupported(POLICY, 'complete SpeakAnimals Source/registry/CABI/frozen proof differs')
    cold = {'getRelatedItems', 'canShowBuildIntoRecipesTooltip', 'getGatedDescriptor', 'onSaleRoll'}
    for section in ('entry_points', 'entries', 'helper_signatures'):
        for name, row in contract.get(section, {}).items():
            if name in cold or row.get('method', name) in cold:
                raise T.Unsupported(POLICY, 'cold tooltip/cache reader cannot become a public entry')
    for section in ('calls', 'attributes', 'fields'):
        for key in contract.get(section, {}):
            owner, _, name = key.rpartition('::')
            if owner in (OWNER, 'item', 'gd_core_items/Item.gd') and name in cold | {'petDescriptors', 'pets'}:
                raise T.Unsupported(POLICY, 'cold cache API or reflection binding is outside this projection')
    runtime = json.loads(F.RUNTIME.read_bytes())
    if list(runtime['items'].values())[414]['script'].removeprefix('res://') != OWNER:
        raise T.Unsupported(POLICY, 'actual registered kind414 differs')
    return shape(program)


def lower_statements(lowerer, body, path):
    if (lowerer.contract.get(POLICY, {}).get('enabled') is not True or lowerer.owner != OWNER or
            lowerer.leaf != OWNER or lowerer.current_method != '_readyInit'):
        return None
    session = lowerer.session
    cached = getattr(session, '_speak_animals_projection_nodes', None)
    if cached is None:
        cached = session._speak_animals_projection_nodes = validate(lowerer.program, lowerer.contract)
    ready, pets, call = cached
    if path != '$.body' or len(body) != len(ready.body) or any(a is not b for a, b in zip(body, ready.body)):
        return None
    if ('ctx' in lowerer.locals or lowerer.fields.get('ctx', (None,))[0] != 'gd_core/CoreItem.gd' or
            any(name in lowerer.locals or lowerer.fields.get(name, (None,))[0] != OWNER
                for name in ('pets', 'petDescriptors', 'salesChance'))):
        raise T.Unsupported(path, 'exact SpeakAnimals context/private fields are shadowed')
    # Reuse actual Source literal nodes and the actual Book callee. Ordinary
    # literal-call lowering keeps full-vs-placeholder identities unchanged.
    evaluations = [dataclasses.replace(body[0], expr=dataclasses.replace(call, args=[name]))
                   for name in pets.init.elems]
    session.speak_animals_projection_audit = {
        'domain': DOMAIN, 'method_ast_sha256': digest(ready), 'ordered_book_call_count': 49,
        'sales_chance_retained': True, 'cold_container_omitted': True, 'native_passed': False}
    return T.Lowerer.statements(lowerer, [body[0], body[1], *evaluations], path)
