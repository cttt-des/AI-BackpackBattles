"""Exact late-prepare Source gate; pure Python, no Native/full-kind scan."""
import copy
import json
from pathlib import Path
import unittest

import frontend as F
import typed_pass as T
import compile_rules as C
import state_layout as S
import late_prepare_policy as L


class LatePreparePolicyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program = F.load_program()
        cls.cfg = json.loads(Path(__file__).with_name('host_contract.json').read_bytes())
        cls.policy = json.loads(Path(__file__).with_name('late_prepare_contract.json').read_bytes())
        cls.cfg.update(cls.policy)
        cls.compiler = C.Compiler(cls.program, cls.cfg)
        cls.ready = cls.compiler.entry(L.LEAF, '_readyInit')
        cls.prepare = cls.compiler.entry(L.LEAF, 'onPrepare')

    def inputs(self, **kw):
        compiler = self.compiler
        args = dict(prepare=self.prepare,
                    callbacks={r['method_id']: r for r in compiler.callback_order if r['leaf'] == L.LEAF})
        args.update(kw)
        return L.proof_inputs(self.program, compiler.contract, L.LEAF, self.ready,
                             compiler.order, lambda name: compiler.entry(L.LEAF, name), **args)

    def test_actual_provider_reader_proof_keeps_null_and_cpp(self):
        c = self.compiler
        before = copy.deepcopy(c.order)
        contract_before = copy.deepcopy(c.contract)
        proof_input = self.inputs()
        plan = c.scalar_plans[L.LEAF]
        proofs = S.prove_ready(plan, L.LEAF, proof_input.ready, proof_input.methods,
            proof_input.resolve_entry, callbacks=proof_input.callbacks,
            prepare=proof_input.prepare, deferred_fields=proof_input.deferred_fields)
        self.assertFalse(plan.unresolved(L.LEAF, proofs))
        self.assertIsNone(plan.fields[L.FIELD].initial_value)
        self.assertNotIn('staminaRegenPerBuff', plan.initialization_cpp(L.LEAF, proofs=proofs))
        original = {ir['cpp_name']: ir for ir in c.order if ir['leaf'] == L.LEAF}
        for ir in proof_input.methods:
            self.assertEqual(T.CppEmitter(c.contract).method(original[ir['cpp_name']]),
                             T.CppEmitter(c.contract).method(ir))
        self.assertEqual(c.order, before)
        self.assertEqual(c.contract, contract_before)
        self.assertEqual(set(proof_input.audit['metadata_patch_counts']), set(L.PATCH_KEYS))
        self.assertTrue(all('repeat_prepare/live listeners verified' in p for p in proofs.values()))

    def test_default_off_and_other_leaf_do_not_enable_policy(self):
        cfg = copy.deepcopy(self.compiler.contract)
        del cfg[L.SECTION]
        self.assertIsNone(L.authenticate(self.program, cfg, L.LEAF))
        self.assertIsNone(L.authenticate(self.program, self.compiler.contract,
                                        'gd_core_items/Exclusive/AmuletofAgility.gd'))
        with self.assertRaisesRegex(T.Unsupported, 'ready does not definitely initialize'):
            S.prove_ready(self.compiler.scalar_plans[L.LEAF], L.LEAF, self.ready,
                          self.compiler.order, lambda n: self.compiler.entry(L.LEAF, n))

    def test_source_or_reader_ast_change_fails_closed(self):
        changed = copy.copy(self.program)
        changed.sources = dict(self.program.sources)
        changed.sources[L.LEAF] += '\n# changed provider source\n'
        with self.assertRaisesRegex(T.Unsupported, 'effective Source changed'):
            L.authenticate(changed, self.compiler.contract, L.LEAF)
        changed = copy.copy(self.program)
        changed.classes = dict(self.program.classes)
        changed.classes[L.LEAF] = copy.deepcopy(self.program.classes[L.LEAF])
        changed.method(L.LEAF, 'onBuffChanged')[1].body.clear()
        with self.assertRaisesRegex(T.Unsupported, 'method AST changed'):
            L.authenticate(changed, self.compiler.contract, L.LEAF)

    def test_virtual_character_or_affected_binding_change_is_not_pure(self):
        for key in ('gd_core/CoreItem.gd::character', 'gd_core/CoreItem.gd::getAffectedItems'):
            cfg = copy.deepcopy(self.compiler.contract)
            row = cfg['calls'][key]
            row = row[0] if isinstance(row, list) else row
            row['cpp'] = 'h.arbitrary_virtual_callback({self})'
            with self.subTest(key=key), self.assertRaisesRegex(T.Unsupported, 'Host binding changed'):
                L.authenticate(self.program, cfg, L.LEAF)

    def test_real_prepare_and_precompiled_entry_required(self):
        fake = copy.deepcopy(self.prepare)
        fake['owner'] = 'gd_core/CoreItem.gd'
        with self.assertRaisesRegex(T.Unsupported, 'compiled actual onPrepare'):
            self.inputs(prepare=fake)
        pi = self.inputs()
        with self.assertRaisesRegex(T.Unsupported, 'missing precompiled real entry'):
            # An unknown optional lookup cannot be turned into a fabricated None.
            L.proof_inputs(self.program, self.compiler.contract, L.LEAF, self.ready,
                self.compiler.order, lambda _: None, prepare=self.prepare).resolve_entry('getAffectedItems')
        affected = pi.resolve_entry('getAffectedItems')
        self.assertIn(affected, pi.methods)
        self.assertIsNot(affected, self.compiler.entry(L.LEAF, 'getAffectedItems'))

    def test_foreign_leaf_ir_is_not_copied_or_authenticated_as_wolp(self):
        foreign = {'leaf': 'foreign', 'cpp_name': 'foreign', 'opaque': object()}
        pi = L.proof_inputs(self.program, self.compiler.contract, L.LEAF, self.ready,
            self.compiler.order + [foreign], lambda n: self.compiler.entry(L.LEAF, n),
            prepare=self.prepare)
        self.assertTrue(all(ir['leaf'] == L.LEAF for ir in pi.methods))


if __name__ == '__main__':
    unittest.main()
