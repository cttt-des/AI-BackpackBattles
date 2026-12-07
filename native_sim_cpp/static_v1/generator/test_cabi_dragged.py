"""Fixed false dragged field for the sealed Packed/Replay C ABI only."""
import copy
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import compile_rules as C
import late_prepare_policy as L
import state_layout as S


def digest(value):
    return F.sha(json.dumps(F.serialize(value), sort_keys=True, separators=(',', ':')).encode())


class CabiDraggedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(__file__).parent
        cls.program = F.load_program()
        cls.fragment = json.loads((cls.root / 'cabi_dragged_contract.json').read_bytes())
        cls.main = json.loads((cls.root / 'host_contract.json').read_bytes())

    def config(self):
        cfg = copy.deepcopy(self.main)
        cfg['fields'].update(copy.deepcopy(self.fragment['fields']))
        cfg[L.SECTION].setdefault('leaves', {}).update(copy.deepcopy(self.fragment[L.SECTION]['leaves']))
        return cfg

    def test_exact_source_universe_has_one_false_declaration_and_no_writers(self):
        proof = self.fragment['cabi_dragged_source']
        self.assertEqual(digest(self.program.identities['sources']), proof['source_universe_sha256'])
        declarations, assignments, reflection = [], [], []
        for owner, info in self.program.classes.items():
            declarations.extend((owner, field) for field in info.decl.vars if field.name == 'dragged')
            for node, path, _ in F.walk(info.decl):
                kind = type(node).__name__
                if kind == 'AssignStmt' and ((type(node.target).__name__ == 'IdentExpr' and node.target.name == 'dragged') or
                        (type(node.target).__name__ == 'AttrExpr' and node.target.attr == 'dragged')):
                    assignments.append((owner, path))
                if kind == 'LitExpr' and node.kind == 'str' and node.val == 'dragged':
                    reflection.append((owner, path))
        self.assertEqual(len(declarations), 1)
        owner, field = declarations[0]
        self.assertEqual(owner, proof['source'])
        self.assertEqual(F.serialize(field), proof['field_ast'])
        self.assertEqual(digest(field), proof['field_ast_sha256'])
        self.assertEqual(F.serialize(field.init), {'node': 'LitExpr', 'kind': 'bool', 'val': False})
        self.assertEqual(F.sha(self.program.sources[owner].encode()), proof['effective_source_sha256'])
        self.assertEqual(assignments, proof['source_assignments'])
        self.assertEqual(reflection, proof['source_literal_reflection_keys'])

    def test_wrapper_abi_and_frozen_cpp_writes_remain_exact(self):
        proof = self.fragment['cabi_dragged_source']
        for row in proof['frozen_files']:
            with self.subTest(path=row['path']):
                self.assertEqual(F.sha((F.ROOT / row['path']).read_bytes()), row['sha256'])
        for row in proof['frozen_cpp_writes']:
            lines = (F.ROOT / row['path']).read_text(encoding='utf8').splitlines()
            self.assertEqual(lines[row['line'] - 1], row['text'])

    def test_readonly_field_has_no_slot_and_rejects_assignment(self):
        cfg = self.config()
        binding = cfg['fields']['gd_core/CoreItem.gd::dragged']
        self.assertEqual(binding, {'type': 'bool', 'cpp': 'false', 'readonly': True, 'phase': 'after_setup'})
        owner = 'gd_core_items/DraggedWriteProbe.gd'
        sources = dict(self.program.sources)
        sources[owner] = 'extends Item\nfunc run():\n\tdragged = true\n'
        program = F.Program(self.program.parser, sources, self.program.identities)
        with self.assertRaisesRegex(T.Unsupported, 'assignment to readonly typed field'):
            C.Compiler(program, cfg).compile(owner, owner, 'run', [], 'void')

    def test_actual_395_counter_and_preparation_close_without_native_claim(self):
        owner = 'gd_core_items/Exclusive/ShinyMantle.gd'
        cfg = self.config()
        compiler = C.Compiler(self.program, cfg)
        for method, result in [('getCounterValue', 'i64'), ('onPrepare', 'void')]:
            ir = compiler.compile(owner, owner, method, [], result)
            cpp = T.CppEmitter(compiler.contract).method(ir)
            if method == 'getCounterValue':
                self.assertIn('= false;', cpp)
                self.assertIn('if (numeric::truth(', cpp)
        cfg['target_item_ids'] = [395]
        report, _ = C.build(self.program, cfg)
        self.assertFalse(report['native_passed'])
        blocked = report['items'][0]['blocked']
        self.assertEqual(report['body_closed_item_ids'], [395])
        self.assertFalse(blocked)
        print(json.dumps({'scope': '395 sealed CABI dragged false, Source closure only',
            'body_closed_item_ids': report['body_closed_item_ids'], 'remaining': blocked, 'native_passed': False}))

    def test_prepare_proof_keeps_source_null_real_callbacks_and_original_cpp(self):
        leaf = L.SHINY
        compiler = C.Compiler(self.program, self.config())
        ready = compiler.entry(leaf, '_readyInit')
        prepare = compiler.entry(leaf, 'onPrepare')
        compiler.entry(leaf, 'doCooldownEffect')
        original = copy.deepcopy(compiler.order)
        callbacks = {row['method_id']: row for row in compiler.callback_order if row['leaf'] == leaf}
        pi = L.proof_inputs(self.program, compiler.contract, leaf, ready, compiler.order,
            lambda name: compiler.entry(leaf, name), prepare=prepare, callbacks=callbacks)
        plan = compiler.scalar_plans[leaf]
        with self.assertRaisesRegex(T.Unsupported, 'ready does not definitely initialize'):
            S.prove_ready(plan, leaf, ready, compiler.order, lambda name: compiler.entry(leaf, name), callbacks=callbacks)
        proofs = S.prove_ready(plan, leaf, pi.ready, pi.methods, pi.resolve_entry,
            callbacks=pi.callbacks, prepare=pi.prepare, deferred_fields=pi.deferred_fields)
        self.assertIsNone(plan.fields[L.SHINY_FIELD].initial_value)
        self.assertNotIn('manaNeeded', plan.initialization_cpp(leaf, proofs=proofs))
        self.assertEqual(set(pi.audit['metadata_patch_counts']), {'gd_core/CoreItem.gd::character'})
        self.assertTrue(pi.audit['proof_only'])
        self.assertEqual(compiler.order, original)
        originals = {row['cpp_name']: row for row in original}
        for ir in pi.methods:
            self.assertEqual(T.CppEmitter(compiler.contract).method(ir),
                             T.CppEmitter(compiler.contract).method(originals[ir['cpp_name']]))
        bad_prepare = copy.deepcopy(pi.prepare)
        bad_prepare['body'].insert(0, {'op': 'eval', 'value': T.Value('i64', 'field', data=L.SHINY_FIELD)})
        with self.assertRaisesRegex(T.Unsupported, 'prepare path reads source Null before assignment'):
            S.prove_ready(plan, leaf, pi.ready, pi.methods, pi.resolve_entry,
                callbacks=pi.callbacks, prepare=bad_prepare, deferred_fields=pi.deferred_fields)
        # A hypothetical pre-assignment emission into the real registered
        # callback must still expose a hypothetical deferred-field read there.
        # The exact Source callback only reads ready-initialized blind.
        bad_methods = copy.deepcopy(pi.methods)
        indexed = {row['cpp_name']: row for row in bad_methods}
        callback = next(row for row in pi.callbacks.values() if row['name'] == 'onInvuStarted')
        indexed[callback['cpp_name']]['body'].insert(0,
            {'op': 'eval', 'value': T.Value('i64', 'field', data=L.SHINY_FIELD)})
        emitted = T.Value('void', 'call', [], {'key': 'counterexample::emit', 'receiver': False,
            'binding': {'emits_signals': ['character_invulnerable_start'], 'result': 'void'}})
        indexed[pi.prepare['cpp_name']]['body'].insert(1, {'op': 'eval', 'value': emitted})
        with self.assertRaisesRegex(T.Unsupported, 'prepare path reads source Null before assignment'):
            S.prove_ready(plan, leaf, indexed[pi.ready['cpp_name']], bad_methods,
                lambda name: indexed[pi.resolve_entry(name)['cpp_name']], callbacks=pi.callbacks,
                prepare=indexed[pi.prepare['cpp_name']], deferred_fields=pi.deferred_fields)

    def test_shiny_policy_changes_and_opaque_reader_fail_closed(self):
        for mode in ('source', 'methods', 'character', 'opaque'):
            cfg = self.config()
            program = self.program
            if mode == 'source':
                program = copy.copy(program)
                program.sources = dict(program.sources)
                program.sources[L.SHINY] += '\n# changed source\n'
            elif mode == 'methods':
                cfg[L.SECTION]['leaves'][L.SHINY]['complete_leaf_methods_sha256'] = '0' * 64
            elif mode == 'character':
                cfg['calls']['gd_core/CoreItem.gd::character']['cpp'] = 'h.unknown_dispatch({self})'
            else:
                cfg['calls']['item::opaqueReader'] = {'args': [], 'result': 'i64', 'cpp': 'h.read_manaNeeded()'}
            with self.subTest(mode=mode), self.assertRaises(T.Unsupported):
                L.authenticate(program, cfg, L.SHINY)


if __name__ == '__main__':
    unittest.main()
