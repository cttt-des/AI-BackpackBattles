"""Pure Source/IR checks for the optional cached display-slot prefix only."""
import copy
import json
from pathlib import Path
import sys
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import compile_rules as C

OWNER = 'gd_core_items/Greatsword.gd'
KEY = OWNER + '::getStaminaCost'
HERE = Path(__file__).resolve().parent


def merge_prefix(contract, fragment):
    result = copy.deepcopy(contract)
    for key in ('stat_display_override_prefix', 'stat_display_override_prefix_source'):
        result[key] = copy.deepcopy(fragment[key])
    result.setdefault('source_bindings', {}).update(copy.deepcopy(fragment['source_bindings']))
    return result


class StatDisplayPrefixTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parser, cls.sources, cls.identities = F.load_inputs()
        cls.fragment = json.loads((HERE / 'stat_display_prefix_atoms_contract.json').read_bytes())
        keys = ('gd_core/CoreItem.gd', 'gd_core_items/Item.gd', 'gd_core_items/Weapon.gd', OWNER)
        cls.small = F.Program(cls.parser, {key: cls.sources[key] for key in keys}, {})
        cls.fn = cls.small.method(OWNER, 'getStaminaCost')[1]
        cls.minimal = merge_prefix({}, cls.fragment)

    def parsed(self, body):
        text = 'extends Reference\nfunc getStaminaCost() -> float:\n' + ''.join('\t' + line + '\n' for line in body.splitlines())
        return F.Program(self.parser, {OWNER: text}, {}).method(OWNER, 'getStaminaCost')[1]

    def test_actual_prefix_is_one_cached_read_and_exact_slot_expression(self):
        local, index = C.stat_display_prefix_shape(self.fn)
        self.assertEqual(local, 'override')
        self.assertEqual(index, self.fragment['stat_display_override_prefix']['methods'][KEY]['index_ast'])
        self.assertEqual(sum(type(node).__name__ == 'IndexExpr' for node, _, _ in F.walk(self.fn.body[:2])), 1)

    def test_shape_rejects_other_return_intervening_effect_else_and_tail_use(self):
        variants = [
            'var override = statDisplayOverrides[2]\nif override: return statDisplayOverrides[3]\nreturn 1.0',
            'var override = statDisplayOverrides[2]\neffect()\nif override: return override\nreturn 1.0',
            'var override = statDisplayOverrides[2]\nif override: return override\nelse: return 0.0',
            'var override = statDisplayOverrides[2]\nif override: return override\nreturn override',
            'var override = statDisplayOverrides[2]\nif override: return override\noverride = 1.0\nreturn 1.0',
            'var override: float = statDisplayOverrides[2]\nif override: return override\nreturn 1.0',
            'const override = statDisplayOverrides[2]\nif override: return override\nreturn 1.0',
            'var override = effect()\nif override: return override\nreturn 1.0']
        for text in variants:
            with self.subTest(text=text), self.assertRaises(T.Unsupported):
                C.stat_display_prefix_shape(self.parsed(text))

    def test_slot_shape_and_full_source_identity_fail_closed(self):
        for kind in ('slot', 'prefix', 'source', 'abi', 'parser'):
            contract = copy.deepcopy(self.minimal)
            if kind == 'slot': contract['stat_display_override_prefix']['slot'] = 3
            elif kind == 'prefix': contract['stat_display_override_prefix']['methods'][KEY]['prefix_ast_sha256'] = '0' * 64
            elif kind == 'source': contract['source_bindings'][KEY]['method_ast_sha256'] = '0' * 64
            elif kind == 'abi':
                next(row for row in contract['stat_display_override_prefix_source']['implementation'] if row['path'].endswith('kernel_api.cpp'))['sha256'] = '0' * 64
            else:
                contract['stat_display_override_prefix_source']['parser_effective_sha256'] = '0' * 64
            program = self.small
            if kind == 'parser':
                program = copy.copy(program); program.identities = self.identities
            with self.subTest(kind=kind), self.assertRaises(T.Unsupported): C.Compiler(program, contract)

    def test_array_alias_and_source_writer_capabilities_are_not_opened(self):
        for kind in ('writer', 'reflective', 'field', 'attribute', 'whole_getter'):
            contract = copy.deepcopy(self.minimal)
            if kind in ('writer', 'reflective'):
                key = 'item::setStat' if kind == 'writer' else 'item::set'
                contract['calls'] = {key: {'args': [], 'result': 'void', 'cpp': 'h.forbidden()'}}
            elif kind == 'field':
                contract['fields'] = {'gd_core/CoreItem.gd::statDisplayOverrides': {'type': 'item_array', 'cpp': 'h.forbidden()', 'storage': 'base'}}
            elif kind == 'attribute':
                contract['attributes'] = {'item::statDisplayOverrides': {'type': 'item_array', 'cpp': 'h.forbidden()'}}
            else:
                contract['calls'] = {KEY: {'args': [], 'result': 'f64', 'cpp': 'h.forbidden()'}}
            with self.subTest(kind=kind), self.assertRaises(T.Unsupported): C.Compiler(self.small, contract)

    def test_literal_or_dynamic_different_index_is_not_the_certified_prefix(self):
        for expression in ('2', '3', 'someIndex', 'CoreConst.ItemStat.Speed'):
            fn = self.parsed('var override = statDisplayOverrides[' + expression + ']\nif override: return override\nreturn 1.0')
            compiler = C.Compiler(self.small, self.minimal)
            lowerer = C.SessionLowerer(compiler, OWNER, OWNER)
            with self.subTest(expression=expression), self.assertRaises(T.Unsupported):
                compiler.lower_stat_display_prefix(lowerer, fn, KEY)

    def test_derived_field_shadow_rejects_before_any_tail_lowering(self):
        shadow = 'gd_core_items/DisplayShadow.gd'
        sources = dict(self.small.sources)
        sources[shadow] = 'extends "res://gd_core_items/Greatsword.gd"\nvar statDisplayOverrides: Array = []\n'
        program = F.Program(self.parser, sources, {})
        compiler = C.Compiler(program, self.minimal)
        lowerer = C.SessionLowerer(compiler, shadow, OWNER)
        with self.assertRaisesRegex(T.Unsupported, 'shadowed'):
            compiler.lower_stat_display_prefix(lowerer, self.fn, KEY)

    def test_guarded_ir_leaves_source_tail_and_default_off_unchanged(self):
        compiler = C.Compiler(self.small, self.minimal)
        lowerer = C.SessionLowerer(compiler, OWNER, OWNER)
        prefix, tail = compiler.lower_stat_display_prefix(lowerer, self.fn, KEY)
        self.assertEqual(tail, self.fn.body[2:])
        condition, body = prefix[0]['branches'][0]
        self.assertEqual(condition.type, 'bool')
        self.assertEqual(body[0]['value'].type, 'f64')
        self.assertEqual(condition.data['binding']['ready_effect'], 'readonly_no_dispatch')
        self.assertIn('h.template ', condition.data['binding']['cpp'])
        self.assertIn('h.template ', body[0]['value'].data['binding']['cpp'])
        lowerer.discard_returns = True
        discarded, _ = compiler.lower_stat_display_prefix(lowerer, self.fn, KEY)
        self.assertIsNone(discarded[0]['branches'][0][1][0]['value'])
        self.assertEqual(compiler.lower_stat_display_prefix(lowerer, self.fn, OWNER + '::different'), ([], self.fn.body))
        off = C.Compiler(self.small, {})
        self.assertEqual(off.lower_stat_display_prefix(C.SessionLowerer(off, OWNER, OWNER), self.fn, KEY), ([], self.fn.body))

    def test_actual_three_kind_full_entries_and_ready_closure(self):
        # Real frozen AST and current Host contracts,targeted exactly three
        # kinds;no all-kind codegen or native execution is performed.
        program = F.Program(self.parser, self.sources, self.identities)
        contract = merge_prefix(json.loads((HERE / 'host_contract.json').read_bytes()), self.fragment)
        contract['target_item_ids'] = [75, 208, 289]
        report, header, *_ = C.build(program, contract)
        self.assertEqual(report['body_closed_item_ids'], [75, 208, 289],
                         [(row['item_id'], row.get('blocked')) for row in report['items']])
        self.assertEqual(len(report['lowered_stat_display_prefixes']), 3)
        for row in report['items']:
            self.assertTrue(row['entries']['getStaminaCost'])
            self.assertTrue(row['entries']['_readyInit'])
        self.assertIn('h.template rule_stat_display_truth<2>(self)', header)
        self.assertIn('h.template rule_stat_display_f64_assume_truth<2>(self)', header)
        self.assertIn('numeric::mul(', header)
        self.assertFalse(report['host_effects_closed'])


if __name__ == '__main__':
    unittest.main()
