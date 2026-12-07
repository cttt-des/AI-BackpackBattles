"""Finite typed seams for the unchanged MagicRing Source control flow.

No Ring battle callback is implemented here. This module authenticates the
original nodes and assigns their existing arrays/record fields concrete types.
"""
import json
import frontend as F
import typed_pass as T

POLICY = 'ring_typed_bridge'
OWNER = 'gd_core_items/Exclusive/MagicRing.gd'
TYPES = {'effect_ref': 'ring_effects::EffectRef',
         'effect_array': 'ring_effects::EffectArray',
         'effect_map': 'ring_effects::EffectMap'}
FIELDS = {'effects': 'effect_array', 'effectDict': 'effect_map', 'ringTypes': 'i64_array'}
REFS = ('native_sim_cpp/static_v1/generator/ring_effects.hpp',
        'native_sim_cpp/static_v1/generator/ring_type_table.hpp',
        'native_sim_cpp/static_v1/generator/ring_effects_atoms.inc',
        'native_sim_cpp/static_v1/generator/ring_bridge_atoms.inc',
        'native_sim_cpp/static_v1/generator/inventory_atoms.inc',
        'native_sim_cpp/static_v1/generator/dynamic_type_atoms.inc',
        'native_sim_cpp/static_v1/generator/services_ref.hpp',
        'native_sim_cpp/static_v1/runtime/core_runtime.hpp',
        'native_sim_cpp/static_v1/runtime/lifecycle.hpp',
        'native_sim_cpp/static_v1/runtime/input_view.hpp',
        'native_sim_cpp/static_v1/kernel_api.cpp',
        'native_sim_cpp/versions/1.1.10/gen/shards/shard_10.cpp',
        'native_sim_cpp/versions/1.1.10/gd_rt.cpp')


def digest(x):
    return F.sha(json.dumps(F.serialize(x), sort_keys=True, separators=(',', ':'), allow_nan=False).encode())


def make_policy(program):
    ci = program.classes[OWNER]
    inners = [x for x in ci.decl.inner_classes if x.name == 'RingEffect']
    if len(inners) != 1 or [(x.name, x.type_ann, x.init) for x in inners[0].vars] != [
            ('triggerType', 'int', None), ('stackType', 'int', None)]:
        raise T.Unsupported(POLICY, 'the two actual default Int0 RingEffect fields are required')
    inner = program.classes.get(OWNER + '::RingEffect')
    if (inner is None or inner.outer != OWNER or inner.base is not None or inners[0].extends is not None or
            any(fn.name in ('_init', '_readyInit') for fn in inners[0].funcs)):
        raise T.Unsupported(POLICY, 'RingEffect must retain its exact inert default constructor and inner identity')
    for owner in program.lineage(OWNER):
        decl = program.classes[owner].decl
        if (any(v.name == 'RingEffect' for v in decl.vars) or
                any(fn.name == 'RingEffect' for fn in decl.funcs) or
                any(e.name == 'RingEffect' or any(n == 'RingEffect' for n, v in e.members) for e in decl.enums) or
                owner != OWNER and any(x.name == 'RingEffect' for x in decl.inner_classes)):
            raise T.Unsupported(POLICY, 'RingEffect constructor lookup acquired a declaration shadow')
    declarations = {x.name: x for x in ci.decl.vars}
    if any(declarations[n].type_ann != ('Dictionary' if n == 'effectDict' else 'Array') or
           declarations[n].init is not None for n in FIELDS):
        raise T.Unsupported(POLICY, 'exact fresh annotated Ring Array/Dict declarations required')
    table = declarations['stackToTypes'].init
    if type(table).__name__ != 'DictExpr' or len(table.pairs) != 10:
        raise T.Unsupported(POLICY, 'actual ten-entry stack-to-type literal required')
    literal = T.Lowerer(program, OWNER, {})
    entries = [[literal.expr(k, POLICY).data, literal.expr(v, POLICY).data] for k, v in table.pairs]
    if sorted(k for k, v in entries) != list(range(101, 111)) or any(type(v) is not int for k, v in entries):
        raise T.Unsupported(POLICY, 'the exact finite stack key domain must remain101..110')
    if (F.ROOT / 'native_sim_cpp/static_v1/generator/ring_type_table.hpp').read_text(encoding='utf-8') != table_header(entries):
        raise T.Unsupported(POLICY, 'generated literal type table differs from the actual Source dictionary')
    inventory = []
    for owner, info in program.classes.items():
        for field in info.decl.vars:
            if field.name == 'stackToTypes' and owner != OWNER:
                raise T.Unsupported(POLICY, 'Ring table declaration shadow')
            for n, path, parent in F.walk(field.init):
                if (type(n).__name__ == 'IdentExpr' and n.name == 'stackToTypes' or
                        type(n).__name__ == 'AttrExpr' and n.attr == 'stackToTypes' or
                        type(n).__name__ == 'LitExpr' and n.kind == 'str' and n.val == 'stackToTypes'):
                    raise T.Unsupported(POLICY, 'Ring table escaped into an initializer')
        for fn in info.decl.funcs:
            if any(p.name == 'stackToTypes' for p in fn.params):
                raise T.Unsupported(POLICY, 'Ring table parameter shadow')
            for n, path, parent in F.walk(fn.body):
                if type(n).__name__ == 'VarStmt' and n.name == 'stackToTypes':
                    raise T.Unsupported(POLICY, 'Ring table local shadow')
                if (type(n).__name__ == 'AttrExpr' and n.attr == 'stackToTypes' or
                        type(n).__name__ == 'LitExpr' and n.kind == 'str' and n.val == 'stackToTypes'):
                    raise T.Unsupported(POLICY, 'Ring table acquired an external/reflective observer')
                if type(n).__name__ == 'IdentExpr' and n.name == 'stackToTypes':
                    if (owner != OWNER or fn.name != 'sortEffects' or type(parent).__name__ != 'IndexExpr' or
                            parent.recv is not n or F.symbol_path(parent.key) != 'effect.stackType' or
                            not any(type(v).__name__ == 'VarStmt' and v.name == 'newType' and v.init is parent
                                    for v, _, _ in F.walk(fn.body))):
                        raise T.Unsupported(POLICY, 'Ring table acquired a new read/write/escape')
                    inventory.append([owner, fn.name, path])
    if len(inventory) != 1:
        raise T.Unsupported(POLICY, 'exactly one private literal Ring table consumer required')
    return {'enabled': True, 'domain': 'source_magic_ring_records_arrays_presence_and_cold_packed_view',
        'source_universe': digest({k: F.sha(v.encode()) for k, v in program.sources.items()}),
        'source_sha256': F.sha(program.sources[OWNER].encode()), 'class_ast_sha256': digest(ci.decl),
        'fields': {OWNER + '::' + n: {'family': typ, 'declaration': digest(declarations[n])} for n, typ in FIELDS.items()},
        'stack_to_types': entries,
        'stack_to_types_inventory': inventory,
        'references': [{'path': p, 'sha256': F.sha((F.ROOT / p).read_bytes())} for p in REFS],
        'recipe_sha256': program.identities['recipe_sha256'],
        'scope': 'MagicRing owner/actual leaf only;original callbacks and ready RNG retained;no arbitrary Dict/String/object framework'}


def table_header(entries):
    return ('// Generated only from the actual MagicRing stackToTypes literal.\n#pragma once\n'
        '#include "../runtime/types.hpp"\n#include <array>\nnamespace static_v1::ring_effects {\n'
        'inline constexpr std::array<I64,10> source_stack_types{' +
        ','.join(str(v) for k, v in sorted(entries)) + '};\n}\n')


def validate(program, contract):
    expected = make_policy(program)
    if contract.get(POLICY) != expected:
        raise T.Unsupported(POLICY, 'actual Source/finite bridge/implementation identities differ')
    for section in ('fields', 'attributes', 'field_source_bindings', 'attribute_source_bindings', 'calls',
            'static_calls', 'literal_calls', 'literal_methods', 'entry_points', 'entries',
            'helper_signatures', 'timer_factories', 'literal_callback_fanouts', 'literal_bus_connections'):
        if any('stackToTypes' in str(k) or 'stackToTypes' in str(v) for k, v in contract.get(section, {}).items()):
            raise T.Unsupported(POLICY, 'private Ring type table acquired a contract observer')
    return expected


def authorize(lowerer, path):
    if lowerer.owner != OWNER or getattr(lowerer, 'leaf', OWNER) != OWNER:
        raise T.Unsupported(path, 'Ring typed consumers require their exact Source owner and actual leaf')
    session = getattr(lowerer, 'session', lowerer)
    if not getattr(session, '_ring_bridge_validated', False):
        validate(lowerer.program, lowerer.contract)
        session._ring_bridge_validated = True
    method = getattr(lowerer, 'current_method', None)
    if method is not None:
        target = lowerer.program.method(OWNER, method)
        if target is None or target[0] != OWNER:
            raise T.Unsupported(path, 'Ring bridge cannot bind a foreign lexical method')


def field_policy(program, contract, owners):
    if OWNER not in owners or contract.get(POLICY, {}).get('enabled') is not True:
        return {}
    return validate(program, contract)['fields']


def call(lowerer, path, name, result, values, *, readonly=False):
    authorize(lowerer, path)
    binding = {'args': [x.type for x in values], 'result': result,
        'cpp': 'h.' + name + '(' + ', '.join('{arg' + str(i) + '}' for i in range(len(values))) + ')',
        'phase': 'after_setup', 'emits_signals': []}
    if readonly:
        binding['ready_effect'] = 'readonly_no_dispatch'
    return T.Value(result, 'call', values, {'key': 'ring_bridge::' + name, 'receiver': False, 'binding': binding})


def lower(lowerer, node, path):
    if lowerer.owner != OWNER:
        return None
    kind = type(node).__name__
    if (kind == 'BinExpr' and node.op == '!=' and F.symbol_path(node.left) == 'inventory' and
            type(node.right).__name__ == 'LitExpr' and node.right.kind == 'null'):
        if 'inventory' in lowerer.locals or lowerer.fields.get('inventory', (None,))[0] != 'gd_core/CoreItem.gd':
            raise T.Unsupported(path, 'Ring inventory Null check must retain its installed grid field')
        return call(lowerer,path,'rule_ring_inventory_present','bool',[lowerer.expr(node.left,path+'.left')],readonly=True)
    if kind == 'CallExpr' and F.symbol_path(node.callee) == 'inventory.onItemTypeChanged':
        if len(node.args) != 1 or F.symbol_path(node.args[0]) != 'self' or 'inventory' in lowerer.locals:
            raise T.Unsupported(path, 'Ring type notification must retain its original installed inventory/self pair')
        receiver=lowerer.expr(node.callee.recv,path+'.recv')
        if receiver.type != 'inventory':
            raise T.Unsupported(path, 'Ring type notification receiver must remain the actual grid handle')
        return call(lowerer,path,'rule_ring_inventory_type_changed','void',[receiver,lowerer.expr(node.args[0],path+'.arg')])
    if kind == 'CallExpr' and F.symbol_path(node.callee) == 'CoreConst.isBuff':
        authorize(lowerer, path)
        if ('CoreConst' in lowerer.locals or 'CoreConst' in lowerer.fields or
                lowerer.program.by_name.get('CoreConst') != 'gd_core/CoreConst.gd' or len(node.args) != 1):
            raise T.Unsupported(path, 'exact unshadowed shared CoreConst.isBuff call required')
        values = [lowerer.expr(node.args[0], path + '.arg')]
        if values[0].type != 'i64' or not hasattr(lowerer, 'session'):
            raise T.Unsupported(path, 'shared Source isBuff needs its existing Int argument and leaf compiler')
        ir = lowerer.session.compile(lowerer.leaf, 'gd_core/CoreConst.gd', 'isBuff', ['i64'], 'bool')
        binding = {'args': ['i64'], 'result': 'bool', 'cpp': ir['cpp_name'] + '(h, {self}, {arg0})'}
        return T.Value('bool', 'call', values, {'key': 'gd_core/CoreConst.gd::isBuff',
            'receiver': False, 'binding': binding, 'callee_cpp': ir['cpp_name']})
    if kind == 'CallExpr' and F.symbol_path(node.callee) == 'RingEffect.new':
        if node.args or 'RingEffect' in lowerer.locals or 'RingEffect' in lowerer.fields:
            raise T.Unsupported(path, 'RingEffect constructor must retain exact unshadowed zero-arg Source form')
        method = getattr(lowerer, 'current_method', None)
        fn = lowerer.program.method(OWNER, method) if method in ('randEffects', 'setCraftedEffects') else None
        if fn is None or not any(n is node for n, _, _ in F.walk(fn[1].body)):
            raise T.Unsupported(path, 'RingEffect construction is limited to its two actual Source allocation sites')
        return call(lowerer, path, 'rule_ring_effect_new', 'effect_ref', [])
    if kind == 'CallExpr' and F.symbol_path(node.callee) == 'ctx.util.dictAppend':
        values = [lowerer.expr(x, path + '.arg') for x in node.args]
        if [x.type for x in values] != ['effect_map', 'i64', 'effect_ref']:
            raise T.Unsupported(path, 'Ring dictAppend needs the exact record/bucket types')
        return call(lowerer, path, 'rule_ring_effect_dict_append', 'void', values)
    if kind == 'IndexExpr' and F.symbol_path(node.recv) == 'stackToTypes':
        if 'stackToTypes' in lowerer.locals:
            raise T.Unsupported(path, 'Ring stack type table is shadowed')
        key = lowerer.expr(node.key, path + '.key')
        if key.type != 'i64':
            raise T.Unsupported(path, 'stack type table only accepts the original Int key')
        return call(lowerer, path, 'rule_ring_stack_type', 'i64', [key], readonly=True)
    if kind == 'IndexExpr':
        recv = lowerer.expr(node.recv, path + '.recv')
        if recv.type == 'effect_map':
            key = lowerer.expr(node.key, path + '.key')
            if key.type != 'i64':
                raise T.Unsupported(path, 'effect bucket lookup needs an Int trigger')
            return call(lowerer, path, 'rule_ring_effect_map_get', 'effect_array', [recv, key], readonly=True)
        if recv.type == 'packed_ring_effect':
            if type(node.key).__name__ != 'LitExpr' or node.key.kind != 'str' or node.key.val not in ('triggerType', 'stackType'):
                raise T.Unsupported(path, 'packed effect only exposes its two actual literal Int keys')
            name = 'trigger' if node.key.val == 'triggerType' else 'stack'
            return call(lowerer, path, 'rule_ring_packed_' + name, 'i64', [recv], readonly=True)
    if kind == 'BinExpr' and node.op in ('in', '+'):
        # Only exact Ring-owned Source nodes enter; ordinary numeric/container
        # expressions continue through the existing lowering below.
        if node.op == 'in':
            right = lowerer.expr(node.right, path + '.right')
            if right.type == 'effect_map':
                left = lowerer.expr(node.left, path + '.left')
                if left.type != 'i64':
                    raise T.Unsupported(path, 'effect bucket membership needs an Int trigger')
                return call(lowerer, path, 'rule_ring_effect_map_contains', 'bool', [right, left], readonly=True)
            if right.type == 'i64_array':
                left = lowerer.expr(node.left, path + '.left')
                if left.type != 'i64':
                    raise T.Unsupported(path, 'Ring type membership needs an Int type')
                return call(lowerer, path, 'rule_ring_int_contains', 'bool', [right, left], readonly=True)
        elif getattr(lowerer, 'current_method', None) == 'getTypes':
            left = lowerer.expr(node.left, path + '.left');right = lowerer.expr(node.right, path + '.right')
            if left.type != 'i64_array' or right.type != 'i64_array':
                raise T.Unsupported(path, 'Ring getTypes retains two IntArray operands')
            return call(lowerer, path, 'rule_ring_int_concat', 'i64_array', [left, right])
    if kind == 'CallExpr' and type(node.callee).__name__ == 'AttrExpr':
        # Do not speculate on ctx/Source method receivers here.
        attr = node.callee.attr
        if attr not in ('clear', 'push_back', 'append', 'size', 'empty'):
            return None
        recv = lowerer.expr(node.callee.recv, path + '.recv')
        if recv.type == 'effect_map' and attr == 'clear' and not node.args:
            return call(lowerer, path, 'rule_ring_effect_map_clear', 'void', [recv])
        if recv.type == 'effect_array':
            args = [lowerer.expr(x, path + '.arg') for x in node.args]
            if attr in ('push_back', 'append') and [x.type for x in args] == ['effect_ref']:
                return call(lowerer, path, 'rule_ring_effect_array_append', 'void', [recv] + args)
            if not args and attr in ('clear', 'size', 'empty'):
                name, typ = {'clear': ('clear','void'), 'size': ('size','i64'), 'empty': ('empty_test','bool')}[attr]
                return call(lowerer, path, 'rule_ring_effect_array_' + name, typ, [recv], readonly=typ != 'void')
            raise T.Unsupported(path, 'unadmitted EffectArray operation')
    return None


def integer_view(lowerer, stmt, path):
    if lowerer.owner != OWNER:
        return None
    authorize(lowerer, path)
    if getattr(lowerer, 'current_method', None) != 'randEffects' or F.symbol_path(stmt.seq) != 'numEffects':
        raise T.Unsupported(path, 'only the actual randEffects Int-count loop is admitted')
    fn = lowerer.program.method(OWNER, 'randEffects')[1]
    if not any(node is stmt for node, _, _ in F.walk(fn.body)):
        raise T.Unsupported(path, 'Ring integer loop must be the actual bound Source node')
    return {'element': 'i64', 'source_i64_sequence': True}


def core_method_allowed(compiler, leaf, owner, name, args, fn):
    if (leaf != OWNER or owner != 'gd_core/CoreConst.gd' or name != 'isBuff' or args != ['i64'] or
            not any(t[0] == OWNER and t[1] == OWNER and t[2] == 'giveStacksFromEffect' for t in compiler.active)):
        return False
    validate(compiler.program, compiler.contract)
    if (not fn.is_static or len(fn.params) != 1 or fn.params[0].name != '_type' or fn.ret_type != 'bool' or
            len(fn.body) != 1 or type(fn.body[0]).__name__ != 'ReturnStmt'):
        raise T.Unsupported(POLICY, 'shared isBuff must remain its exact pure static range predicate')
    value = fn.body[0].expr
    if type(value).__name__ != 'BinExpr' or value.op != 'and':
        raise T.Unsupported(POLICY, 'shared isBuff conjunction changed')
    for node, op, member in ((value.left, '>=', 'Block'), (value.right, '<=', 'Heat')):
        if (type(node).__name__ != 'BinExpr' or node.op != op or F.symbol_path(node.left) != '_type' or
                F.symbol_path(node.right) != 'EventType.' + member):
            raise T.Unsupported(POLICY, 'shared isBuff Source range operands changed')
    return True


def authorize_bitwise_compound(lowerer, stmt, target, value, path):
    authorize(lowerer, path)
    if (getattr(lowerer, 'current_method', None) != 'sortEffects' or stmt.op != '|=' or
            F.symbol_path(stmt.target) != 'gainedStacks' or target.type != 'i64' or value.type != 'i64'):
        raise T.Unsupported(path, 'only the actual Ring Int gainedStacks OR assignment is admitted')
    fn = lowerer.program.method(OWNER, 'sortEffects')[1]
    if not any(n is stmt for n, _, _ in F.walk(fn.body)):
        raise T.Unsupported(path, 'Ring OR assignment is not the bound Source node')


def authorize_property(lowerer, target, value_node, operator, path):
    if lowerer.owner != OWNER or target.attr not in ('stackType', 'triggerType'):
        return
    receiver = lowerer.expr(target.recv, path + '.receiver')
    if receiver.type != 'effect_ref':
        return
    authorize(lowerer, path)
    if operator != '=' or lowerer.expr(value_node, path + '.value').type != 'i64':
        raise T.Unsupported(path, 'Ring record writes retain their exact Int producer;no numeric adaptation')
