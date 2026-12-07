"""Straight-line scalar phases, literal constants, and static-class proof.

Pure components only. No two-tag fields, native execution, or whole-item scan.
"""
import copy
import json
from pathlib import Path
import sys
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import compile_rules as C


def local_numeric_phase_contract():
    recipe = json.loads((F.RECIPE / 'recipe.json').read_bytes())
    paths = ['native_sim_cpp/versions/1.1.10/gd_rt.hpp', 'native_sim_cpp/versions/1.1.10/gd_rt.cpp']
    return {'local_numeric_phases': {'enabled': True}, 'local_numeric_phase_source': {
        'scope': 'straight_line_unannotated_i64_f64_locals',
        'reference_dll_sha256': recipe['target_dll_sha256'],
        'parser_effective_sha256': recipe['generator']['after_sha256'],
        'source': ['gd_to_cpp.py:1450-1465', 'gd_to_cpp.py:1803-1811', 'gd_rt.cpp scalar arithmetic'],
        'frozen_cpp': [{'path': path, 'sha256': F.sha((F.ROOT / path).read_bytes())} for path in paths]}}


class StaticScalarClosureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parser, _, cls.identities = F.load_inputs()

    def program(self, text, extra=None):
        sources = {'gd_core_items/Leaf.gd': 'extends Reference\n' + text}
        sources.update(extra or {})
        return F.Program(self.parser, sources, {})

    def compile(self, text, args=None, contract=None, extra=None):
        contract = local_numeric_phase_contract() if contract is None else contract
        c = C.Compiler(self.program(text, extra), contract)
        ir = c.compile('gd_core_items/Leaf.gd', 'gd_core_items/Leaf.gd', 'run', args or [])
        return c, ir, T.CppEmitter(c.contract).method(ir)

    def test_local_int_then_float_preserves_initial_tag_operation_and_later_reads(self):
        _, ir, cpp = self.compile('func run(volume = 0):\n\tvar before = volume\n'
            '\tvolume += 0.25\n\tvar after = volume\n\treturn after\n')
        self.assertEqual(ir['body'][0]['value'].type, 'i64') # Source default remains Int0.
        stage = next(row for row in ir['body'] if row.get('numeric_phase_change'))
        self.assertEqual((stage['value'].type, stage['value'].children[0].type, stage['value'].children[1].type), ('f64', 'i64', 'f64'))
        self.assertIn('volatile F64 v___numeric_phase_', cpp)
        self.assertIn('numeric::add(', cpp)
        self.assertEqual(ir['result'], 'f64')
        self.assertNotIn('numeric_value', cpp)

    def test_phase_changes_do_not_retype_copied_aliases_and_can_reset_to_int(self):
        _, ir, cpp = self.compile('func run():\n\tvar value = 2\n\tvar alias = value\n'
            '\tvalue = 0.5\n\tvalue = 3\n\treturn alias + value\n')
        changes = [row for row in ir['body'] if row.get('numeric_phase_change')]
        self.assertEqual([row['value'].type for row in changes], ['f64', 'i64'])
        self.assertEqual(ir['result'], 'i64')
        self.assertIn('I64 v_alias', cpp)
        self.assertIn('volatile I64 v___numeric_phase_', cpp)

    def test_opt_in_is_required_and_real_fields_stay_blocked(self):
        for text in ['func run(v=0):\n\tv += 0.5\n', 'var value=0\nfunc run():\n\tvalue += 0.5\n']:
            with self.subTest(text=text), self.assertRaises(T.Unsupported):
                self.compile(text, contract={})
        with self.assertRaisesRegex(T.Unsupported, 'compound assignment would change'):
            self.compile('var value=0\nfunc run():\n\tvalue += 0.5\n')
        with self.assertRaises(T.Unsupported):
            self.compile('func run():\n\tvar value=false\n\tvalue=0.5\n')

    def test_no_control_flow_type_join_is_silently_selected(self):
        for text in ['func run(flag: bool):\n\tvar value=0\n\tif flag:\n\t\tvalue=0.5\n\treturn value\n',
                     'func run(flag: int):\n\tvar value=0\n\tmatch flag:\n\t\t0:\n\t\t\tvalue=0.5\n\treturn value\n']:
            args = ['bool'] if 'flag: bool' in text else ['i64']
            with self.subTest(text=text), self.assertRaisesRegex(T.Unsupported, 'straight-line'):
                self.compile(text, args)
        contract = local_numeric_phase_contract()
        contract['calls'] = {'builtin::items': {'args': [], 'result': 'item_view', 'cpp': 'h.items()'}}
        contract['views'] = {'item_view': {'cpp': 'typename Host::RuleItemView', 'element': 'item',
                                         'iteration': 'snapshot_length', 'immutable_elements': True}}
        with self.assertRaisesRegex(T.Unsupported, 'straight-line'):
            self.compile('func run():\n\tvar value=0\n\tfor item in items():\n\t\tvalue += 0.5\n', contract=contract)

    def test_annotations_keep_source_assignment_coercion_instead_of_changing_phase(self):
        for text, args in [('func run(value: int):\n\tvalue += 0.5\n\treturn value\n', ['i64']),
                           ('func run():\n\tvar value: int=0\n\tvalue=0.5\n\treturn value\n', [])]:
            _, ir, cpp = self.compile(text, args)
            self.assertEqual(ir['result'], 'i64')
            self.assertFalse(any(row.get('numeric_phase_change') for row in ir['body']))
            self.assertIn('numeric::as_int(', cpp)

    def test_branch_scopes_keep_an_outer_phase_mapping(self):
        _, ir, cpp = self.compile('func run(flag: bool):\n\tvar value=0\n\tvalue=0.5\n'
            '\tif flag:\n\t\tvalue=1.5\n\treturn value\n', ['bool'])
        self.assertEqual(ir['body'][-1]['value'].type, 'f64')
        mapping = ir['body'][-1]['value'].data
        self.assertTrue(mapping.startswith('__numeric_phase_'))
        branch = ir['body'][-2]['branches'][0][1][0]
        self.assertEqual(branch['target'].data, mapping)
        self.assertIn('volatile F64', cpp)

    def test_generated_names_cannot_capture_a_source_local(self):
        _, ir, _ = self.compile('func run():\n\tvar value=0\n\tvalue=0.5\n'
            '\tvar __numeric_phase_1_value=3\n\treturn value\n')
        change = next(row for row in ir['body'] if row.get('numeric_phase_change'))
        self.assertNotEqual(change['name'], '__numeric_phase_1_value')

    def test_phase_source_proof_is_explicit_and_identity_bound(self):
        bad = local_numeric_phase_contract(); del bad['local_numeric_phase_source']
        with self.assertRaises(T.Unsupported):
            C.Compiler(self.program(''), bad)
        p = self.program(''); p.identities = self.identities
        for key in ('reference_dll_sha256', 'parser_effective_sha256'):
            bad = local_numeric_phase_contract(); bad['local_numeric_phase_source'][key] = '0' * 64
            with self.subTest(key=key), self.assertRaises(T.Unsupported):
                C.Compiler(p, bad)

    def test_literal_const_inlines_no_storage_and_preserves_numeric_tag(self):
        for value, typ in [('5.0', 'f64'), ('5', 'i64'), ('true', 'bool'), ('-0.0', 'f64'), ('-3', 'i64')]:
            with self.subTest(value=value):
                c, ir, cpp = self.compile('const factor=' + value + '\nfunc run():\n\treturn factor\n')
                self.assertEqual(ir['result'], typ)
                self.assertFalse(ir['fields'])
                self.assertFalse(c.scalar_fields)
                self.assertNotIn('scalar_rule', cpp)
        _, ir, cpp = self.compile('const factor:float=5.0\nfunc run():\n\treturn factor\n')
        self.assertEqual(ir['result'], 'f64')

    def test_const_nonliteral_fp_work_or_annotation_conversion_is_not_replayed(self):
        for value in ['1.0/3.0', 'int(0.25)', 'helper()', '[1,2]']:
            with self.subTest(value=value), self.assertRaisesRegex(T.Unsupported, 'pure numeric/bool literal'):
                self.compile('const factor=' + value + '\nfunc run():\n\treturn factor\n')
        with self.assertRaisesRegex(T.Unsupported, 'init_static'):
            self.compile('const factor:float=9007199254740993\nfunc run():\n\treturn factor\n')

    def static_contract(self):
        return {'static_calls': {'CoreConst.numStackTypes': {'args': [], 'result': 'i64', 'cpp': 'h.stack_count()',
            'receiver_symbol': 'CoreConst', 'receiver_class': 'gd_core/CoreConst.gd',
            'ready_effect': 'readonly_no_dispatch'}}}

    def static_sources(self, name='CoreConst'):
        return {'gd_core/CoreConst.gd': 'extends Reference\nclass_name ' + name + '\nstatic func numStackTypes() -> int:\n\treturn 11\n'}

    def test_explicit_actual_unique_class_receiver_is_admitted(self):
        _, ir, cpp = self.compile('func run():\n\treturn CoreConst.numStackTypes()\n', contract=self.static_contract(), extra=self.static_sources())
        self.assertEqual(ir['result'], 'i64')
        self.assertIn('h.stack_count()', cpp)

    def test_static_local_parameter_field_and_const_shadows_are_rejected(self):
        for text, args in [('func run(CoreConst: int):\n\treturn CoreConst.numStackTypes()\n', ['i64']),
                           ('func run():\n\tvar CoreConst=0\n\treturn CoreConst.numStackTypes()\n', []),
                           ('var CoreConst=0\nfunc run():\n\treturn CoreConst.numStackTypes()\n', []),
                           ('const CoreConst=0\nfunc run():\n\treturn CoreConst.numStackTypes()\n', [])]:
            with self.subTest(text=text), self.assertRaisesRegex(T.Unsupported, 'receiver is shadowed'):
                self.compile(text, args, self.static_contract(), self.static_sources())

    def test_filename_alias_missing_false_and_nonstatic_proofs_are_rejected(self):
        text = 'func run():\n\treturn CoreConst.numStackTypes()\n'
        for field, value in [('receiver_class', None), ('receiver_symbol', None), ('receiver_class', 'gd_core_items/Other.gd')]:
            bad = self.static_contract()
            if value is None: del bad['static_calls']['CoreConst.numStackTypes'][field]
            else: bad['static_calls']['CoreConst.numStackTypes'][field] = value
            with self.subTest(field=field, value=value), self.assertRaises(T.Unsupported):
                self.compile(text, contract=bad, extra=self.static_sources())
        with self.assertRaisesRegex(T.Unsupported, 'unique actual class_name'):
            self.compile(text, contract=self.static_contract(), extra=self.static_sources('NotCoreConst'))
        extra = self.static_sources()
        extra['gd_core_items/Other.gd'] = 'extends Reference\nclass_name CoreConst\nstatic func numStackTypes():\n\treturn 0\n'
        with self.assertRaisesRegex(T.Unsupported, 'unique actual class_name'):
            self.compile(text, contract=self.static_contract(), extra=extra)
        extra = {k: v.replace('static func', 'func') for k, v in self.static_sources().items()}
        with self.assertRaisesRegex(T.Unsupported, 'not owned/static'):
            self.compile(text, contract=self.static_contract(), extra=extra)


    def test_static_named_enum_base_and_outer_constant_shadows_are_rejected(self):
        extra = self.static_sources()
        with self.assertRaisesRegex(T.Unsupported, 'source-visible enum/constant'):
            self.compile('enum CoreConst { X }\nfunc run():\n\treturn CoreConst.numStackTypes()\n', contract=self.static_contract(), extra=extra)
        extra['gd_core_items/Base.gd'] = 'extends Reference\nenum CoreConst { X }\n'
        p = self.program('func run():\n\treturn CoreConst.numStackTypes()\n', extra)
        p.classes['gd_core_items/Leaf.gd'].base = 'gd_core_items/Base.gd'
        with self.assertRaisesRegex(T.Unsupported, 'source-visible enum/constant'):
            C.Compiler(p, self.static_contract()).compile('gd_core_items/Leaf.gd', 'gd_core_items/Leaf.gd', 'run', [])
        for declaration in ('enum CoreConst { X }', 'const CoreConst=0'):
            p = self.program(declaration + '\nclass Inner:\n\tfunc run():\n\t\treturn CoreConst.numStackTypes()\n', self.static_sources())
            owner = 'gd_core_items/Leaf.gd::Inner'
            with self.subTest(declaration=declaration), self.assertRaisesRegex(T.Unsupported, 'source-visible enum/constant'):
                C.Compiler(p, self.static_contract()).compile(owner, owner, 'run', [])


class ActualStaticScalarTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program = F.load_program()
        cls.contract = json.loads((Path(__file__).parent / 'host_contract.json').read_bytes())

    def test_actual_wisdom_puppy_drop_sound_keeps_real_int_to_float_addition(self):
        contract = copy.deepcopy(self.contract); contract.update(local_numeric_phase_contract())
        compiler = C.Compiler(self.program, contract)
        owner = 'gd_core_items/Exclusive/WisdomPuppy.gd'
        ir = compiler.compile(owner, owner, 'playDropSound', ['i64'])
        self.assertTrue(any(row.get('numeric_phase_change') for row in ir['body']))
        cpp = T.CppEmitter(compiler.contract).method(ir)
        self.assertIn('volatile I64', cpp)
        self.assertIn('volatile F64', cpp)
        self.assertIn('numeric::add(', cpp)
        self.assertNotIn('numeric_value', cpp)
        disabled = copy.deepcopy(self.contract)
        disabled['local_numeric_phases'] = {'enabled': False}
        with self.assertRaisesRegex(T.Unsupported, 'compound assignment would change'):
            C.Compiler(self.program, disabled).compile(owner, owner, 'playDropSound', ['i64'])

    def test_actual_djinn_literal_constant_uses_no_per_instance_scalar_pool(self):
        compiler = C.Compiler(self.program, self.contract)
        owner = 'gd_core_items/DjinnLamp.gd'
        expr = self.program.parser.IdentExpr('numIngredients')
        lowerer = C.SessionLowerer(compiler, owner, owner)
        value = lowerer.expr(expr, '$actual.numIngredients')
        self.assertEqual((value.type, value.op, value.data), ('f64', 'literal', 5.0))
        self.assertFalse(compiler.scalar_fields)
        self.assertFalse(lowerer.used_fields)

    def test_actual_scalar_view_class_identity_and_source_binding_are_accepted(self):
        contract = copy.deepcopy(self.contract)
        fragment = json.loads((Path(__file__).parent / 'scalar_view_atoms_contract.json').read_bytes())
        for key in ('static_calls', 'calls', 'views', 'source_bindings'):
            contract.setdefault(key, {}).update(fragment.get(key, {}))
        compiler = C.Compiler(self.program, contract)
        owner = 'gd_core_items/HeartofDarkness.gd'
        fn = self.program.method(owner, 'doCooldownEffect')[1]
        node = next(node for node, _, _ in F.walk(fn.body) if type(node).__name__ == 'CallExpr' and F.symbol_path(node.callee) == 'CoreConst.getBuffs')
        value = C.SessionLowerer(compiler, owner, owner).expr(node, '$actual.static')
        self.assertEqual(value.type, 'i64_enum_view')
        bad = copy.deepcopy(contract); del bad['source_bindings']['static::CoreConst.getBuffs']
        with self.assertRaisesRegex(T.Unsupported, 'exact source method/hash'):
            C.Compiler(self.program, bad)


if __name__ == '__main__':
    unittest.main()
