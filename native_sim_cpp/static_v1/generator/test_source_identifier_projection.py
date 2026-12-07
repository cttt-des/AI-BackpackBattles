"""Whole Source name-equality projection; no Native/String-runtime tests."""
import copy
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import compile_rules as C
import state_layout as S
import source_identifier_projection as P


class SourceIdentifierProjectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program = F.load_program()
        cls.fragment = json.loads(Path(__file__).with_name('source_identifier_projection_contract.json').read_bytes())
        cls.main = json.loads(Path(__file__).with_name('host_contract.json').read_bytes())
        cls.node = next(n for n, _, _ in F.walk(cls.program.method(P.OWNER, P.METHOD)[1].body) if P.comparison(n))

    def config(self):
        cfg = copy.deepcopy(self.main)
        cfg.update(copy.deepcopy(self.fragment))
        membership = json.loads(Path(__file__).with_name('item_array_membership_atoms_contract.json').read_bytes())
        cfg['item_array_membership'] = membership['item_array_membership']
        cfg['calls'].update(membership['calls'])
        cfg['source_bindings'].update(membership['source_bindings'])
        cfg['source_bindings'].update(membership['dependency_source_bindings'])
        return cfg

    def lowerer(self, cfg=None):
        lowerer = T.Lowerer(self.program, P.OWNER, cfg or self.config())
        lowerer.current_method = P.METHOD
        lowerer.locals['item'] = 'item'
        lowerer.session = SimpleNamespace(host_calls=set())
        return lowerer

    def test_actual_comparison_is_bool_and_evaluates_item_once_without_string(self):
        lowerer = self.lowerer()
        value = P.lower(lowerer, self.node, '$.comparison')
        self.assertEqual((value.type, value.op), ('bool', 'call'))
        self.assertEqual([(v.type, v.op, v.data) for v in value.children], [('item', 'local', 'item')])
        cpp, _ = T.CppEmitter(lowerer.contract).expr(value, '')
        text = '\n'.join(cpp)
        self.assertIn('h.rule_source_identifier_dragon_nest(', text)
        self.assertNotIn('getName', text)
        self.assertEqual(value.data['binding']['emits_signals'], [])
        self.assertIsNone(P.lower(lowerer, self.node.left, '$.raw_name'))

    def ruby_compiler(self):
        previous = C.SessionLowerer._expr
        def expr(lowerer, node, path):
            projected = P.lower(lowerer, node, path)
            return projected if projected is not None else previous(lowerer, node, path)
        with mock.patch.object(C.SessionLowerer, '_expr', expr):
            compiler = C.Compiler(self.program, self.config())
            ready = compiler.entry(P.RUBY, '_readyInit')
        return compiler, ready

    def test_actual_ruby_ready_proof_is_complete_but_only_leaf_proof_copy_changes(self):
        compiler, ready = self.ruby_compiler()
        resolve = lambda name: compiler.entry(P.RUBY, name)
        callbacks = {row['method_id']: row for row in compiler.callback_order if row['leaf'] == P.RUBY}
        plan = compiler.scalar_plans[P.RUBY]
        with self.assertRaisesRegex(T.Unsupported, 'opaque ready effect'):
            S.prove_ready(plan, P.RUBY, ready, compiler.order, resolve, callbacks=callbacks)
        original = F.serialize([ir for ir in compiler.order if ir['leaf'] == P.RUBY])
        class NotCloneable:
            def __deepcopy__(self, memo): raise AssertionError('other leaf must not be deep-copied')
        other = {'leaf': 'other', 'cpp_name': 'other_method', 'sentinel': NotCloneable()}
        overlay = P.ready_proof_inputs(self.program, compiler.contract, P.RUBY, ready, compiler.order + [other], resolve)
        self.assertIs(overlay['resolve_entry'], resolve)
        self.assertTrue(all(ir['leaf'] == P.RUBY for ir in overlay['methods']))
        proof = S.prove_ready(plan, P.RUBY, overlay['ready'], overlay['methods'], resolve, callbacks=callbacks)
        self.assertFalse(plan.unresolved(P.RUBY, proof))
        self.assertEqual(F.serialize([ir for ir in compiler.order if ir['leaf'] == P.RUBY]), original)
        self.assertTrue(overlay['audit']['proof_only'])
        self.assertFalse(overlay['audit']['runtime_ir_changed'])
        emitted = '\n'.join(T.CppEmitter(compiler.contract).method(ir) for ir in compiler.order)
        self.assertIn('rule_source_identifier_dragon_nest', emitted)
        self.assertIn('rule_item_array_membership', emitted)
        self.assertIn('projection::source_identifier_dragon_nest', compiler.host_calls)

    def test_ready_overlay_is_default_off_other_leaf_identity_and_wrong_phase_source_reject(self):
        compiler, ready = self.ruby_compiler()
        resolve = lambda name: compiler.entry(P.RUBY, name)
        args = (self.program, compiler.contract, P.RUBY, ready, compiler.order, resolve)
        with self.assertRaisesRegex(T.Unsupported, 'fresh CABI ready'):
            P.ready_proof_inputs(*args, phase='after_placement')
        other = P.ready_proof_inputs(self.program, compiler.contract, 'other', ready, compiler.order, resolve)
        self.assertIs(other['ready'], ready);self.assertIs(other['methods'], compiler.order)
        cfg = copy.deepcopy(compiler.contract);cfg[P.POLICY]['ruby_ready_placement']['enabled'] = False
        disabled = P.ready_proof_inputs(self.program, cfg, P.RUBY, ready, compiler.order, resolve)
        self.assertIs(disabled['methods'], compiler.order)
        for field in ('field_ast_sha256', 'cpp_segments'):
            cfg = copy.deepcopy(compiler.contract)
            cfg[P.POLICY]['ruby_ready_placement'][field] = 'bad'
            with self.subTest(field=field), self.assertRaises(T.Unsupported):
                P.ready_proof_inputs(self.program, cfg, P.RUBY, ready, compiler.order, resolve)
        placed = next(row for row in self.program.classes['gd_core/CoreItem.gd'].decl.vars if row.name == 'placed')
        original = placed.init.val
        try:
            placed.init.val = True
            with self.assertRaisesRegex(T.Unsupported, 'Boolfalse initializer'):
                P.ready_proof_inputs(*args)
        finally: placed.init.val = original

    def test_default_off_other_node_and_wrong_receiver_are_not_opened(self):
        for change in ('off', 'absent', 'other_method'):
            lowerer = self.lowerer()
            if change == 'off': lowerer.contract[P.POLICY]['enabled'] = False
            elif change == 'absent': lowerer.contract.pop(P.POLICY)
            else: lowerer.current_method = '_readyInit'
            with self.subTest(change=change): self.assertIsNone(P.lower(lowerer, self.node, '$.off'))
        self.assertIsNone(P.lower(self.lowerer(), copy.deepcopy(self.node), '$.foreign_node'))
        lowerer = self.lowerer();lowerer.locals['item'] = 'character'
        with self.assertRaisesRegex(T.Unsupported, 'loop-local Item'):
            P.lower(lowerer, self.node, '$.wrong_family')
        lowerer = self.lowerer();lowerer.phase = 'init_fields'
        with self.assertRaises(T.Unsupported): P.lower(lowerer, self.node, '$.early')

    def test_bad_source_cpp_registry_and_placeholder_identities_fail_closed(self):
        mutations = [lambda p: p.update(source_universe_sha256='bad'),
                     lambda p: p['consumer'].update(method_ast_sha256='bad'),
                     lambda p: p['consumer'].update(comparison_ast_sha256='bad'),
                     lambda p: p['get_name_declarations'].update({'other::getName': 'bad'}),
                     lambda p: p['cpp_refs'][0].update(sha256='bad'),
                     lambda p: p.update(immutable_registry_cpp_sha256='bad'),
                     lambda p: p.update(literal_ids_sha256='bad')]
        for mutate in mutations:
            cfg = self.config();mutate(cfg[P.POLICY])
            with self.subTest(mutate=mutate), self.assertRaises(T.Unsupported):
                P.validate(self.program, cfg[P.POLICY], cfg)
        cfg = self.config()
        cfg['literal_calls'][P.LITERAL_CALL]['literal_ids'][P.LITERAL] = 142 # wire kind is NOT its name token
        with self.assertRaisesRegex(T.Unsupported, 'placeholder literal-name'):
            P.validate(self.program, cfg[P.POLICY], cfg)

    def test_atoms_use_actual_descriptor_cell_and_separate_full_and_placeholder_names(self):
        cfg = self.config()
        mapping = cfg['literal_calls'][P.LITERAL_CALL]
        self.assertEqual(mapping['keys'][P.LITERAL], 142)
        self.assertEqual(mapping['literal_ids'][P.LITERAL], 164)
        text = (F.ROOT / P.ATOMS).read_text(encoding='utf8')
        self.assertIn('if(descriptor.is_null())return false', text)
        self.assertIn('if(!descriptor.full)return descriptor.key==std::uint16_t{164}', text)
        self.assertIn('catalog::kItems[n].identifier=="Dragon Nest"', text)
        self.assertIn('rule_item_descriptor(receiver)', text)
        self.assertNotIn('.item_id', text)
        self.assertNotIn('strcmp', text)
        # These checks audit the Source/identity interface. Root still compiles
        # and exercises the actual C++ helper through the managed candidate.


if __name__ == '__main__': unittest.main()
