"""Compiler forward-table mechanism fixtures;not a Native/item admission gate.

The synthetic Core methods have their own explicit AST/Source proofs. Actual
frozen C++/Runtime files are hash-bound,never replaced by a guessed hash.
"""
import copy
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import frontend as F
import compile_rules as C
import typed_pass as T

CORE = 'gd_core/CoreItem.gd'
LEAF = 'gd_core_items/DynamicDependencyProbe.gd'
SIGNATURES = {
    'getTypes': ([], 'i64_array'),
    'reactToItemTypeChange': (['item'], 'bool'),
    'onItemTypeChanged': (['item'], 'void'),
    'canAffect': (['item'], 'bool'),
    'canAffect_secondary': (['item'], 'bool'),
    'canAffect_tertiary': (['item'], 'bool'),
    'canAffect_lightning': (['item'], 'bool'),
    'getAffectedItems': (['i64'], 'item_array'),
    'onAffectedItemAdded': (['item', 'i64'], 'void'),
    'onAffectedItemRemoved': (['item', 'i64'], 'void'),
}
NOTIFY = ['reactToItemTypeChange', 'canAffect', 'canAffect_secondary',
    'canAffect_tertiary', 'canAffect_lightning', 'getAffectedItems',
    'onAffectedItemAdded', 'onAffectedItemRemoved']
ATOMS = {owner + '::' + method: (CORE + '::' + method, ['onItemTypeChanged'], ['i64', 'item'])
    for owner in (CORE, 'item') for method in ('addDynamicType', 'removeDynamicType')}
ATOMS[CORE + '::onItemTypeChanged'] = (CORE + '::onItemTypeChanged', NOTIFY, ['item'])
CYCLE = ('func onAffectedItemAdded(item,color:int):\n\titem.addDynamicType(8,self)\n'
         'func onAffectedItemRemoved(item,color:int):\n\titem.removeDynamicType(8,self)\n')


class DynamicRuntimeDependencyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parser, _, _ = F.load_inputs()
        paths = ('native_sim_cpp/versions/1.1.10/gen/shards/shard_00.cpp',
                 'native_sim_cpp/versions/1.1.10/gen/shards/shard_13.cpp',
                 'native_sim_cpp/static_v1/generator/dynamic_type_atoms.inc')
        cls.refs = [{'path': path, 'sha256': F.sha((F.ROOT / path).read_bytes())} for path in paths]
        cls.truth_proof = json.loads((Path(__file__).resolve().parent / 'host_contract.json').read_bytes())['native_truth_projection_source']

    def program(self, leaf='', missing=None):
        methods = {
            'getTypes': 'func getTypes():\n\tpass\n',
            'reactToItemTypeChange': 'func reactToItemTypeChange(item):\n\treturn true\n',
            'onItemTypeChanged': 'func onItemTypeChanged(item):\n\tpass\n',
            'getAffectedItems': 'func getAffectedItems(color:int=0):\n\tpass\n',
            'onAffectedItemAdded': 'func onAffectedItemAdded(item,color:int):\n\tpass\n',
            'onAffectedItemRemoved': 'func onAffectedItemRemoved(item,color:int):\n\tpass\n',
            'addDynamicType': 'func addDynamicType(type:int,byItem):\n\tpass\n',
            'removeDynamicType': 'func removeDynamicType(type:int,byItem):\n\tpass\n',
        }
        methods.update({name: 'func ' + name + '(item):\n\treturn true\n'
                        for name in ('canAffect', 'canAffect_secondary', 'canAffect_tertiary', 'canAffect_lightning')})
        core = 'extends Reference\n' + ''.join(body for name, body in methods.items() if name != missing)
        return F.Program(self.parser, {CORE: core, LEAF: 'extends CoreItem\n' + leaf}, {})

    def contract(self, program):
        contract = {'calls': {}, 'entry_points': {name: {'args': args, 'result': result}
                    for name, (args, result) in SIGNATURES.items()}, 'source_bindings': {},
                    'runtime_table_dependencies': {}}
        for key, (source, entries, args) in ATOMS.items():
            source_name = source.rsplit('::', 1)[1]
            fn = program.method(CORE, source_name)[1]
            contract['calls'][key] = {'args': args, 'result': 'void',
                'cpp': 'h.' + source_name + '({self}, {arg0}' + (', {arg1}' if len(args) == 2 else '') + ')',
                'dispatches': entries}
            contract['source_bindings'][key] = {'source': CORE, 'method': source_name,
                'effective_source_sha256': F.sha(program.sources[CORE].encode()),
                'method_ast_sha256': F.sha(json.dumps(F.serialize(fn), sort_keys=True, separators=(',', ':'), allow_nan=False).encode())}
            contract['runtime_table_dependencies'][key] = {'source_method': source,
                'dispatch_mode': 'source_owned_synchronous_runtime_tables', 'entries': entries,
                'frozen_cpp': copy.deepcopy(self.refs[:2]), 'runtime_cpp': copy.deepcopy(self.refs[2:])}
        # These two real base methods are Source-owned Host boundaries too,
        # but they do not need recursive-forward permission in this fixture.
        for name, result in (('getTypes', 'i64_array'), ('getAffectedItems', 'item_array')):
            contract['calls'][CORE + '::' + name] = {'args': SIGNATURES[name][0], 'result': result,
                'cpp': 'h.' + name + '()', 'ready_effect': 'readonly_no_dispatch', 'emits_signals': []}
        for name in ('reactToItemTypeChange', 'canAffect', 'canAffect_secondary', 'canAffect_tertiary', 'canAffect_lightning'):
            contract['calls'][CORE + '::' + name] = {'args': ['item'], 'result': 'bool',
                'cpp': 'h.base_' + name + '({self}, {arg0})', 'ready_effect': 'readonly_no_dispatch', 'emits_signals': []}
        return contract

    def compiler(self, leaf=CYCLE, *, missing=None):
        program = self.program(leaf, missing)
        return C.Compiler(program, self.contract(program))

    def test_external_item_calls_trigger_actual_forward_closure(self):
        compiler = self.compiler()
        ir = compiler.entry(LEAF, 'onAffectedItemAdded')
        value = next(row['value'] for row in ir['body'] if row['op'] == 'eval')
        self.assertEqual(value.data['key'], 'item::addDynamicType')
        self.assertEqual(T.evaluation_indices(value), [1, 2, 0])
        self.assertIn((LEAF, 'onAffectedItemAdded'), compiler.pending_runtime_entries)
        self.assertIn((LEAF, 'onItemTypeChanged'), compiler.pending_runtime_entries)
        compiler.finalize_runtime_dependencies(LEAF)
        self.assertEqual(set(compiler.resolved_runtime_entries), compiler.pending_runtime_entries)
        for pair in compiler.pending_runtime_entries:
            self.assertEqual(compiler.resolved_runtime_entries[pair], compiler.required_entries[pair[0]][pair[1]])
        self.assertEqual(sum(row['name'] == 'onAffectedItemAdded' for row in compiler.order), 1)
        self.assertEqual(sum(row['name'] == 'onItemTypeChanged' for row in compiler.order), 1)

    def test_without_forward_optin_the_same_cycle_is_rejected(self):
        program = self.program(CYCLE); contract = self.contract(program)
        del contract['runtime_table_dependencies']
        compiler = C.Compiler(program, contract)
        with self.assertRaisesRegex(T.Unsupported, 'recursive rule'):
            compiler.entry(LEAF, 'onAffectedItemAdded')

    def test_missing_policy_entries_and_host_dispatches_are_rejected(self):
        program = self.program()
        for kind in ('policy_entry', 'host_entry', 'source_method'):
            contract = self.contract(program)
            key = CORE + '::onItemTypeChanged'
            if kind == 'policy_entry': contract['runtime_table_dependencies'][key]['entries'] = NOTIFY[:-1]
            if kind == 'host_entry': contract['calls'][key]['dispatches'] = NOTIFY[:-1]
            if kind == 'source_method': contract['runtime_table_dependencies']['item::addDynamicType']['source_method'] = CORE + '::removeDynamicType'
            with self.subTest(kind=kind), self.assertRaises(T.Unsupported):
                C.Compiler(program, contract)

    def test_source_proof_missing_or_changed_is_not_waived(self):
        program = self.program()
        for kind in ('missing', 'owner', 'ast', 'effective'):
            contract = self.contract(program); key = 'item::addDynamicType'
            if kind == 'missing': del contract['source_bindings'][key]
            if kind == 'owner': contract['source_bindings'][key]['source'] = LEAF
            if kind == 'ast': contract['source_bindings'][key]['method_ast_sha256'] = '0' * 64
            if kind == 'effective': contract['source_bindings'][key]['effective_source_sha256'] = '0' * 64
            with self.subTest(kind=kind), self.assertRaises(T.Unsupported):
                C.Compiler(program, contract)

    def test_exact_signatures_and_nonoptional_roots_are_required(self):
        program = self.program()
        for name in SIGNATURES:
            for field, value in (('args', ['event']), ('result', 'void' if SIGNATURES[name][1] != 'void' else 'bool'),
                                 ('optional', True), ('dependency_only', True), ('method', 'other')):
                contract = self.contract(program); contract['entry_points'][name][field] = value
                with self.subTest(name=name, field=field), self.assertRaises(T.Unsupported):
                    C.Compiler(program, contract)
        for field, value in (('args', ['f64', 'item']), ('result', 'bool')):
            contract = self.contract(program); contract['calls']['item::addDynamicType'][field] = value
            with self.subTest(field=field), self.assertRaises(T.Unsupported): C.Compiler(program, contract)

    def test_unknown_alias_and_missing_or_bad_implementation_refs_are_rejected(self):
        program = self.program()
        for kind in ('unknown_alias', 'missing_grid', 'missing_runtime', 'bad_hash'):
            contract = self.contract(program); policies = contract['runtime_table_dependencies']
            policy = policies['item::addDynamicType']
            if kind == 'unknown_alias': policies['item::clearDynamicTypes'] = copy.deepcopy(policy)
            if kind == 'missing_grid': policy['frozen_cpp'] = policy['frozen_cpp'][:1]
            if kind == 'missing_runtime': policy['runtime_cpp'] = []
            if kind == 'bad_hash': policy['runtime_cpp'][0]['sha256'] = '0' * 64
            with self.subTest(kind=kind), self.assertRaises(T.Unsupported): C.Compiler(program, contract)

    def test_missing_mandatory_source_method_never_becomes_none(self):
        compiler = self.compiler('', missing='getTypes')
        with self.assertRaisesRegex(T.Unsupported, 'mandatory dynamic Runtime entry'):
            compiler.entry(LEAF, 'getTypes')
        compiler.pending_runtime_entries.add((LEAF, 'getTypes'))
        with self.assertRaisesRegex(T.Unsupported, 'mandatory dynamic Runtime entry'):
            compiler.finalize_runtime_dependencies(LEAF)
        self.assertNotIn('getTypes', compiler.required_entries.get(LEAF, {}))
        self.assertFalse(compiler.resolved_runtime_entries)

    def test_failed_forward_body_stays_failed_and_unresolved(self):
        compiler = self.compiler(CYCLE.replace('item.addDynamicType(8,self)', 'item.addDynamicType(8,self)\n\tunbound()'))
        with self.assertRaises(T.Unsupported): compiler.entry(LEAF, 'onAffectedItemAdded')
        with self.assertRaises(T.Unsupported): compiler.finalize_runtime_dependencies(LEAF)
        self.assertFalse(compiler.resolved_runtime_entries)
        self.assertFalse(any(row['name'] == 'onAffectedItemAdded' for row in compiler.methods.values()))

    def test_plain_ast_recursion_is_still_blocked(self):
        compiler = self.compiler('func recurse():\n\trecurse()\n')
        with self.assertRaisesRegex(T.Unsupported, 'recursive rule'):
            compiler.compile(LEAF, LEAF, 'recurse', [])

    def test_native_truth_entry_active_token_is_the_actual_entry_token(self):
        program = self.program('func canAffect(item):\n\taddDynamicType(8,self)\n\treturn true\n')
        contract = self.contract(program)
        contract['entry_points']['canAffect']['native_truth_projection'] = 'numeric_or_null'
        contract['native_truth_projection_source'] = copy.deepcopy(self.truth_proof)
        compiler = C.Compiler(program, contract)
        ir = compiler.entry(LEAF, 'canAffect')
        self.assertEqual(ir['result'], 'bool')
        self.assertIn((LEAF, 'canAffect'), compiler.pending_runtime_entries)
        compiler.finalize_runtime_dependencies(LEAF)
        self.assertEqual(compiler.resolved_runtime_entries[(LEAF, 'canAffect')], ir['cpp_name'])

    def test_mutation_and_ready_cache_checks_remain_conservative(self):
        compiler = self.compiler()
        ir = compiler.entry(LEAF, 'onAffectedItemAdded')
        self.assertTrue(compiler.method_mutations(ir['cpp_name'])['unknown'])
        program = self.program('var cache\nfunc _readyInit():\n\taddDynamicType(8,self)\n\tcache=1.0\n'
            'func onAffectedItemAdded(item,color:int):\n\tvar readCache=cache\n')
        contract = self.contract(program); contract['entry_points']['_readyInit'] = {'args': [], 'result': 'void'}
        compiler = C.Compiler(program, contract)
        compiler.entry(LEAF, '_readyInit')
        with self.assertRaisesRegex(T.Unsupported, 'ready path reads source Null before assignment'):
            compiler.finalize_scalars(LEAF)

    def test_current_set_projection_hook_precedes_generic_field_lowering(self):
        compiler = self.compiler('func probe():\n\treturn unboundCurrentSet\n')
        seen = []
        def project(lowerer, node, path):
            if type(node).__name__ == 'IdentExpr' and node.name == 'unboundCurrentSet':
                seen.append((lowerer.owner, lowerer.current_method, path))
                return T.Value('bool', 'literal', data=True)
            return None
        # Only attachment/order is mocked;ROOT's own module fixtures retain
        # responsibility for the real Source/hash/node projection policy.
        with patch.object(C.current_affected, 'lower', side_effect=project):
            ir = compiler.compile(LEAF, LEAF, 'probe', [])
        self.assertEqual(ir['result'], 'bool')
        self.assertEqual(len(seen), 1)
        self.assertEqual(seen[0][:2], (LEAF, 'probe'))


if __name__ == '__main__':
    unittest.main()
