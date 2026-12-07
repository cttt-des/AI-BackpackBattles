"""Five Native item predicates project truth without retagging raw helpers."""
import copy
import json
from pathlib import Path
import sys
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import compile_rules as C
from test_identity_truth import truth_contract


def native_predicate_truth_contract(contract):
    """Explicit Root merge; Source helper/raw return contracts do not change."""
    result = copy.deepcopy(contract)
    for name in C.NATIVE_TRUTH_ENTRIES:
        row = result['entry_points'][name]
        assert row.get('method', name) == name and row['args'] == ['item'] and row['result'] == 'bool'
        row['native_truth_projection'] = 'numeric_or_null'
    recipe = json.loads((F.RECIPE / 'recipe.json').read_bytes())
    paths = ['native_sim_cpp/versions/1.1.10/gd_rt.hpp', 'native_sim_cpp/versions/1.1.10/gd_rt.cpp',
             'native_sim_cpp/versions/1.1.10/gen/shards/shard_00.cpp', 'native_sim_cpp/versions/1.1.10/gen/shards/shard_08.cpp']
    result['native_truth_projection_source'] = {
        'scope': 'native_entry_truth_consumers_only', 'entries': sorted(C.NATIVE_TRUTH_ENTRIES),
        'reference_dll_sha256': recipe['target_dll_sha256'],
        'parser_effective_sha256': recipe['generator']['after_sha256'],
        'consumers': ['CoreItem native canAffect_color:5115,5133,5166,5289,5374,5420,5616',
                      'Bag native prepare/filter/onAdd:1437,1464', 'gd_rt.hpp native_scalar_truth'],
        'raw_helpers': 'No projection;their original typed tag or unsupported mixed-return boundary remains',
        'frozen_cpp': [{'path': path, 'sha256': F.sha((F.ROOT / path).read_bytes())} for path in paths]}
    return result


class NativeTruthProjectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parser, _, cls.identities = F.load_inputs()

    def contract(self, enabled=True):
        result = {'entry_points': {name: {'args': ['item'], 'result': 'bool'} for name in C.NATIVE_TRUTH_ENTRIES}}
        return native_predicate_truth_contract(result) if enabled else result

    def program(self, text):
        return F.Program(self.parser, {'gd_core_items/Leaf.gd': 'extends Reference\n' + text}, {})

    def compiler(self, text, contract=None):
        return C.Compiler(self.program(text), self.contract() if contract is None else contract)

    def entry(self, compiler):
        return compiler.entry('gd_core_items/Leaf.gd', 'canAffect')

    def raw(self, compiler):
        return compiler.compile('gd_core_items/Leaf.gd', 'gd_core_items/Leaf.gd', 'canAffect', ['item'])

    def test_each_exact_entry_has_separate_bool_version(self):
        for name in C.NATIVE_TRUTH_ENTRIES:
            c = self.compiler('func ' + name + '(item):\n\treturn 8\n')
            projected = c.entry('gd_core_items/Leaf.gd', name)
            raw = c.compile('gd_core_items/Leaf.gd', 'gd_core_items/Leaf.gd', name, ['item'])
            with self.subTest(entry=name):
                self.assertEqual((projected['result'], raw['result']), ('bool', 'i64'))
                self.assertNotEqual(projected['cpp_name'], raw['cpp_name'])
                self.assertTrue(projected['native_truth_projection'])
                self.assertFalse(raw['native_truth_projection'])

    def test_cache_order_does_not_pollute_raw_mask_tag_or_self_helper(self):
        for first in ('raw', 'entry'):
            c = self.compiler('func canAffect(item):\n\treturn 8\nfunc other(item):\n\treturn canAffect(item)\n')
            getattr(self, first)(c)
            projected, raw = self.entry(c), self.raw(c)
            helper = c.compile('gd_core_items/Leaf.gd', 'gd_core_items/Leaf.gd', 'other', ['item'])
            with self.subTest(first=first):
                self.assertEqual((raw['result'], helper['result'], projected['result']), ('i64', 'i64', 'bool'))
                self.assertEqual(helper['body'][-1]['value'].data['callee_cpp'], raw['cpp_name'])
                self.assertEqual(len(c.methods), 3)

    def test_numeric_returns_use_numeric_truth_and_zero_keeps_false_semantics(self):
        for literal, raw_type in [('0', 'i64'), ('8', 'i64'), ('-1', 'i64'), ('0.0', 'f64'), ('-0.0', 'f64'), ('0.5', 'f64'), ('false', 'bool')]:
            c = self.compiler('func canAffect(item):\n\treturn ' + literal + '\n')
            ir = self.entry(c)
            value = ir['body'][-1]['value']
            with self.subTest(literal=literal):
                self.assertEqual(value.type, 'bool')
                if raw_type != 'bool':
                    self.assertEqual(value.children[0].type, raw_type)
                    self.assertIn('numeric::truth', T.CppEmitter(c.contract).method(ir))
                self.assertEqual(self.raw(c)['result'], raw_type)
                self.assertEqual(ir['preserve_source_fp'], raw_type == 'f64')

    def test_literal_bare_and_implicit_null_only_at_native_boundary(self):
        for body in ['\treturn null\n', '\treturn\n', '\tpass\n']:
            c = self.compiler('func canAffect(item):\n' + body)
            ir = self.entry(c)
            with self.subTest(body=body):
                self.assertEqual((ir['body'][-1]['value'].type, ir['body'][-1]['value'].data), ('bool', False))
        c = self.compiler('func canAffect(item):\n\treturn null\n')
        self.entry(c)
        with self.assertRaisesRegex(T.Unsupported, 'Null return needs'):
            self.raw(c)

    def test_numeric_branch_returns_and_fallthrough_project_but_raw_stays_mixed(self):
        text = 'func canAffect(item):\n\tif item != null:\n\t\treturn 8\n\treturn 0.5\n'
        contract = self.contract(); contract['identity_equal'] = {'item': {'cpp': '({arg0} == {arg1})', 'ready_effect': 'readonly_no_dispatch'}}
        c = self.compiler(text, contract)
        self.assertEqual(self.entry(c)['result'], 'bool')
        with self.assertRaisesRegex(T.Unsupported, 'mixed dynamic return'):
            self.raw(c)
        c = self.compiler('func canAffect(item):\n\tif true:\n\t\treturn 8\n')
        ir = self.entry(c)
        self.assertEqual(ir['body'][-1]['value'].data, False)
        with self.assertRaisesRegex(T.Unsupported, 'implicit-null'):
            self.raw(c)

    def test_full_return_expression_and_previous_effects_are_evaluated_once(self):
        contract = self.contract()
        contract['calls'] = {'builtin::effect': {'args': [], 'result': 'void', 'cpp': 'h.effect()'},
            'builtin::value': {'args': ['item'], 'result': 'i64', 'cpp': 'h.value({arg0})'}}
        c = self.compiler('func canAffect(item):\n\teffect()\n\treturn value(item) + 1\n', contract)
        ir = self.entry(c); cpp = T.CppEmitter(c.contract).method(ir)
        self.assertEqual(cpp.count('h.effect()'), 1)
        self.assertEqual(cpp.count('h.value('), 1)
        self.assertLess(cpp.index('h.effect()'), cpp.index('h.value('))
        self.assertIn('numeric::add', cpp)
        self.assertIn('numeric::truth', cpp)
        c = self.compiler('func canAffect(item):\n\treturn 1.0 / 3.0\n')
        cpp = T.CppEmitter(c.contract).method(self.entry(c))
        self.assertIn('volatile F64', cpp)
        self.assertIn('numeric::div', cpp)

    def test_object_container_reflection_and_void_expression_are_not_general_truth(self):
        for expression in ['item', '[item]', '{}', 'unknown(item)', 'get("anything")']:
            contract = self.contract(); contract.update(truth_contract())
            c = self.compiler('func canAffect(item):\n\treturn ' + expression + '\n', contract)
            with self.subTest(expression=expression), self.assertRaises(T.Unsupported):
                self.entry(c)
        contract = self.contract(); contract['calls'] = {'builtin::effect': {'args': [], 'result': 'void', 'cpp': 'h.effect()'}}
        with self.assertRaisesRegex(T.Unsupported, 'Native predicate projection'):
            self.entry(self.compiler('func canAffect(item):\n\treturn effect()\n', contract))

    def test_fp_helper_clone_keeps_raw_result_and_source_fp_work_separate(self):
        c = self.compiler('func helper():\n\treturn 1.0 / 3.0\nfunc canAffect(item):\n\treturn helper()\n')
        projected = self.entry(c)
        raw = c.compile('gd_core_items/Leaf.gd', 'gd_core_items/Leaf.gd', 'helper', [])
        specialized = next(ir for ir in c.order if ir['name'] == 'helper' and ir['source_fp_context'])
        self.assertEqual((raw['result'], specialized['result'], projected['result']), ('f64', 'f64', 'bool'))
        self.assertNotEqual(raw['cpp_name'], specialized['cpp_name'])
        self.assertFalse(raw['preserve_source_fp'])
        self.assertTrue(specialized['preserve_source_fp'])
        self.assertEqual(projected['body'][-1]['value'].children[0].data['callee_cpp'], specialized['cpp_name'])
        self.assertIn('volatile F64', T.CppEmitter(c.contract).method(specialized))

    def test_outside_entry_alias_domain_or_missing_source_proof_is_rejected(self):
        for name in ('gainsStack', 'hasTag', 'getLucky'):
            contract = self.contract()
            contract['entry_points'][name] = {'args': ['item'], 'result': 'bool', 'native_truth_projection': 'numeric_or_null'}
            with self.subTest(name=name), self.assertRaisesRegex(T.Unsupported, 'five exact'):
                C.Compiler(self.program(''), contract)
        for field, value in [('args', ['event']), ('result', 'i64'), ('method', 'gainsStack'), ('native_truth_projection', True)]:
            contract = self.contract(); contract['entry_points']['canAffect'][field] = value
            with self.subTest(field=field), self.assertRaises(T.Unsupported):
                C.Compiler(self.program(''), contract)
        contract = self.contract(); del contract['native_truth_projection_source']
        with self.assertRaises(T.Unsupported): C.Compiler(self.program(''), contract)
        p = self.program(''); p.identities = self.identities
        contract = self.contract(); contract['native_truth_projection_source']['reference_dll_sha256'] = '0' * 64
        with self.assertRaises(T.Unsupported): C.Compiler(p, contract)

    def test_disabled_feature_keeps_original_entry_return_contract(self):
        c = self.compiler('func canAffect(item):\n\treturn 8\n', self.contract(enabled=False))
        with self.assertRaisesRegex(T.Unsupported, 'mixed dynamic return'):
            self.entry(c)
        self.assertEqual(self.raw(c)['result'], 'i64')


if __name__ == '__main__':
    unittest.main()
