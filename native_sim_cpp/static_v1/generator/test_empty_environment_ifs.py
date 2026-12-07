"""Four frozen empty-environment Ifs only;pure Source/IR checks,no DLL calls."""
import copy
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import compile_rules as C

FORTUNE = 'gd_core_items/Exclusive/AmuletofFortune.gd'
DARKNESS = 'gd_core_items/Exclusive/AmuletofDarkness.gd'
KEY = 'source_empty_environment_ifs'


class EmptyEnvironmentIfTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parser, cls.sources, cls.identities = F.load_inputs()
        cls.program = F.Program(cls.parser, cls.sources, cls.identities)
        here = Path(__file__).resolve().parent
        cls.fragment = json.loads((here / 'empty_environment_if_contract.json').read_bytes())
        cls.main = json.loads((here / 'host_contract.json').read_bytes())

    def compiler(self, contract=None, program=None):
        return C.Compiler(program or self.program, self.fragment if contract is None else contract)

    def combined(self):
        return dict(copy.deepcopy(self.main), **copy.deepcopy(self.fragment))

    def shape(self, condition, tail='', extra=''):
        source = 'extends Reference\nfunc f(key):\n\tif ' + condition + ':\n\t\tdiagnostic()\n'
        if tail:
            source += tail
        source += extra
        parser = self.parser.Parser(self.parser.lex_gdscript(source, 'probe.gd'), 'probe.gd')
        return parser.parse_class().funcs[0].body[0]

    def test_four_whole_if_source_cpp_and_effective_emitter_proofs(self):
        compiler = self.compiler()
        self.assertEqual(len(compiler.empty_environment_ifs), 4)
        self.assertEqual(compiler.empty_environment_ifs[(FORTUNE, 'onPrepare', '$.body[1]')]['if_ast_sha256'],
            'a6f379f0fa9c3af98dd68a7836f5c960095d86e6dd3c16c4cab648fb3523038e')
        self.assertEqual({row['cpp_witness']['empty_literal_index'] for row in compiler.empty_environment_ifs.values()}, {17, 25})
        self.assertFalse(compiler.pruned_empty_environment_ifs)

    def test_only_literal_environment_inequality_and_whole_no_else_shape(self):
        condition = 'OS.get_environment("GD_FORTPROBE") != ""'
        self.assertTrue(C.empty_environment_if_shape(self.shape(condition), 'GD_FORTPROBE'))
        for altered in ('true', 'OS.has_feature("GD_FORTPROBE") != ""',
                'OS.get_environment(key) != ""', 'OS.get_environment(effect()) != ""',
                'OS.get_environment("GD_FORTPROBE",effect()) != ""',
                'OS.get_environment("OTHER") != ""', 'OS.get_environment("GD_FORTPROBE") == ""',
                'OS.get_environment("GD_FORTPROBE") != "nonempty"',
                'other.get_environment("GD_FORTPROBE") != ""',
                'OS.get_environment("GD_FORTPROBE") != "" and effect()'):
            with self.subTest(condition=altered):
                self.assertFalse(C.empty_environment_if_shape(self.shape(altered), 'GD_FORTPROBE'))
        for tail in ('\telse:\n\t\teffect()\n', '\telif other():\n\t\teffect()\n'):
            self.assertFalse(C.empty_environment_if_shape(self.shape(condition, tail), 'GD_FORTPROBE'))

    def test_missing_or_disabled_switch_leaves_original_string_blocker(self):
        for config in ({}, {KEY: {'enabled': False}}):
            contract = copy.deepcopy(self.main); contract.update(config)
            if not config:
                contract.pop(KEY, None)
            compiler = self.compiler(contract)
            with self.subTest(config=config), self.assertRaises(T.Unsupported):
                compiler.compile(FORTUNE, FORTUNE, 'onPrepare', [])
            self.assertFalse(compiler.pruned_empty_environment_ifs)

    def test_fortune_keeps_getter_then_real_loop_and_amount_read(self):
        contract = self.combined()
        # Test-only typed boundary for the independently reported unbound real
        # method. This checks retained AST ordering;it certifies no Host atom.
        contract.setdefault('calls', {})['item::addBonusChance'] = {'args': ['f64'], 'result': 'void',
            'cpp': 'h.test_only_add_bonus_chance({recv}, {arg0})'}
        original = F.serialize(self.program.method(FORTUNE, 'onPrepare')[1])
        compiler = self.compiler(contract)
        ir = compiler.compile(FORTUNE, FORTUNE, 'onPrepare', [])
        self.assertEqual([row['op'] for row in ir['body']], ['let', 'for_array'])
        self.assertEqual(ir['body'][0]['name'], '_aff')
        loop = ir['body'][1]
        self.assertEqual(loop['sequence'].type, 'item_array')
        self.assertEqual(loop['sequence'].data, '_aff')
        cpp = T.CppEmitter(compiler.contract).method(ir)
        self.assertLess(cpp.index('v__aff ='), cpp.index('h.test_only_add_bonus_chance'))
        self.assertIn('rule<', cpp)  # The real cached bonusChance remains read.
        self.assertNotIn('get_environment', cpp)
        self.assertNotIn('_names', cpp)
        self.assertEqual(F.serialize(self.program.method(FORTUNE, 'onPrepare')[1]), original)
        audit = list(compiler.pruned_empty_environment_ifs.values())
        self.assertEqual(len(audit), 1)
        self.assertEqual((audit[0]['leaf'], audit[0]['node_path']), (FORTUNE, '$.body[1]'))
        self.assertEqual(audit[0]['reference_dll_sha256'], self.identities['target_dll_sha256'])

    def test_actual_darkness_callbacks_reach_business_after_pruned_ifs(self):
        # An unrelated unbound business call remains blocked. Future certified
        # Host additions may close it;neither outcome suppresses its evaluation.
        for name, args, required in [('onPrepare', [], 3), ('onItemActivated', ['event'], 2)]:
            compiler = self.compiler(self.combined())
            try:
                ir = compiler.compile(DARKNESS, DARKNESS, name, args)
            except T.Unsupported as error:
                self.assertIn('dealEffectDamage', str(error))
            else:
                cpp = T.CppEmitter(compiler.contract).method(ir)
                self.assertIn('rollChance', ''.join(compiler.host_calls) + cpp)
                self.assertNotIn('debug_flip_tag', cpp)
            self.assertEqual(len(compiler.pruned_empty_environment_ifs), required)

    def test_reference_recipe_parser_and_emitter_preimage_patch_drift_reject(self):
        for name in ('reference_dll_sha256', 'recipe_sha256', 'parser_effective_sha256'):
            changed = copy.deepcopy(self.fragment); changed[KEY][name] = '0' * 64
            with self.subTest(field=name), self.assertRaises(T.Unsupported): self.compiler(changed)
        for name in self.fragment[KEY]['emitter_binding']:
            changed = copy.deepcopy(self.fragment); changed[KEY]['emitter_binding'][name] = 'wrong'
            with self.subTest(emitter=name), self.assertRaises(T.Unsupported): self.compiler(changed)
        program = copy.copy(self.program); program.identities = {}
        with self.assertRaises(T.Unsupported): self.compiler(program=program)

    def test_only_exact_owner_method_path_env_cpp_literal_and_ordinal(self):
        for name, value in [('owner', '*'), ('method', '*'), ('node_path', '$.body[0]'),
                ('environment_literal', 'OTHER'), ('if_ast_sha256', '0' * 64),
                ('effective_source_sha256', '0' * 64)]:
            changed = copy.deepcopy(self.fragment); changed[KEY]['entries'][0][name] = value
            with self.subTest(field=name), self.assertRaises(T.Unsupported): self.compiler(changed)
        for name, value in [('path', 'unrelated.cpp'), ('function', 'another_fn'),
                ('empty_literal_index', 0), ('condition_ordinal', 1)]:
            changed = copy.deepcopy(self.fragment); changed[KEY]['entries'][0]['cpp_witness'][name] = value
            with self.subTest(witness=name), self.assertRaises(T.Unsupported): self.compiler(changed)

    def test_cpp_equality_proof_missing_changed_duplicated_and_domain_reject(self):
        for mode in ('missing', 'changed', 'duplicate_ref', 'duplicate_if', 'domain', 'empty'):
            changed = copy.deepcopy(self.fragment); config = changed[KEY]; row = config['entries'][0]
            if mode == 'missing': row['required_frozen_cpp'].pop()
            if mode == 'changed': row['required_frozen_cpp'][0]['sha256'] = '0' * 64
            if mode == 'duplicate_ref': row['required_frozen_cpp'].append(copy.deepcopy(row['required_frozen_cpp'][0]))
            if mode == 'duplicate_if': config['entries'].append(copy.deepcopy(row))
            if mode == 'domain': config['execution_domain'] = 'all_OS_calls'
            if mode == 'empty': config['entries'] = []
            with self.subTest(mode=mode), self.assertRaises(T.Unsupported): self.compiler(changed)

    def test_whole_source_and_whole_if_cannot_be_self_reauthenticated(self):
        program = copy.copy(self.program); program.sources = dict(self.sources)
        program.sources[FORTUNE] += '\n# modified after the authenticated If\n'
        changed = copy.deepcopy(self.fragment)
        changed[KEY]['entries'][0]['effective_source_sha256'] = F.sha(program.sources[FORTUNE].encode())
        with self.assertRaisesRegex(T.Unsupported, 'frozen recipe'): self.compiler(changed, program)
        compiler = self.compiler()
        lowerer = C.SessionLowerer(compiler, FORTUNE, FORTUNE); lowerer.current_method = 'onPrepare'
        stmt = copy.deepcopy(self.program.method(FORTUNE, 'onPrepare')[1].body[1])
        stmt.branches[0][1].append(self.parser.PassStmt())
        with self.assertRaisesRegex(T.Unsupported, 'whole If changed'):
            compiler.skip_source_dead_statement(lowerer, stmt, '$.body[1]')

    def test_no_implicit_inherited_leaf_or_different_method_path_pruning(self):
        compiler = self.compiler()
        lowerer = C.SessionLowerer(compiler, FORTUNE, FORTUNE); lowerer.current_method = 'onPrepare'
        stmt = self.program.method(FORTUNE, 'onPrepare')[1].body[1]
        self.assertFalse(compiler.skip_source_dead_statement(lowerer, stmt, '$.body[0]'))
        lowerer.leaf = 'unproven_derived_leaf'
        self.assertFalse(compiler.skip_source_dead_statement(lowerer, stmt, '$.body[1]'))
        self.assertFalse(compiler.pruned_empty_environment_ifs)


if __name__ == '__main__': unittest.main()
