"""Exact PoisonSpear ready/prepare proof; Source Null and runtime stay intact."""
import copy
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import compile_rules as C
import state_layout as S
import late_prepare_policy as L


class PoisonSpearPrepareTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program = F.load_program()
        cls.fragment = json.loads(Path(__file__).with_name('poison_spear_prepare_contract.json').read_bytes())
        cls.config = json.loads(Path(__file__).with_name('host_contract.json').read_bytes())
        cls.config[L.SECTION].setdefault('leaves', {}).update(cls.fragment[L.SECTION]['leaves'])

    def inputs(self):
        compiler = C.Compiler(self.program, copy.deepcopy(self.config))
        ready = compiler.entry(L.POISON, '_readyInit')
        prepare = compiler.entry(L.POISON, 'onPrepare')
        reader = compiler.entry(L.POISON, 'onPreDealDamage_late')
        callbacks = {row['method_id']: row for row in compiler.callback_order if row['leaf'] == L.POISON}
        pi = L.proof_inputs(self.program, compiler.contract, L.POISON, ready, compiler.order,
            lambda name: compiler.entry(L.POISON, name), prepare=prepare, callbacks=callbacks)
        return compiler, ready, prepare, reader, pi

    def test_real_provider_reader_and_repeat_prepare_keep_null_and_cpp(self):
        compiler, ready, prepare, reader, pi = self.inputs()
        before = copy.deepcopy(compiler.order)
        plan = compiler.scalar_plans[L.POISON]
        with self.assertRaisesRegex(T.Unsupported, 'ready does not definitely initialize'):
            S.prove_ready(plan, L.POISON, ready, compiler.order, lambda name: compiler.entry(L.POISON, name))
        proofs = S.prove_ready(plan, L.POISON, pi.ready, pi.methods, pi.resolve_entry,
            callbacks=pi.callbacks, prepare=pi.prepare, deferred_fields=pi.deferred_fields)
        self.assertFalse(plan.unresolved(L.POISON, proofs))
        self.assertIsNone(plan.fields[L.POISON_FIELD].initial_value)
        self.assertNotIn('blockRemoval', plan.initialization_cpp(L.POISON, proofs=proofs))
        self.assertEqual(set(pi.audit['metadata_patch_counts']), {'gd_core/CoreItem.gd::getAffectedItems'})
        self.assertTrue(all('repeat_prepare/live listeners verified' in value for value in proofs.values()))
        self.assertFalse(pi.audit['runtime_initialization_added'])
        originals = {row['cpp_name']: row for row in before}
        for ir in pi.methods:
            self.assertEqual(T.CppEmitter(compiler.contract).method(ir),
                             T.CppEmitter(compiler.contract).method(originals[ir['cpp_name']]))
        self.assertEqual(before, compiler.order)
        self.assertEqual(reader['name'], 'onPreDealDamage_late')

    def test_332_whole_leaf_source_closes_without_native_claim(self):
        cfg = copy.deepcopy(self.config)
        cfg['target_item_ids'] = [332]
        report, _ = C.build(self.program, cfg)
        self.assertEqual(report['body_closed_item_ids'], [332])
        self.assertFalse(report['items'][0]['blocked'])
        self.assertFalse(report['native_passed'])
        print(json.dumps({'scope': '332 exact ready/prepare Source only',
            'body_closed_item_ids': report['body_closed_item_ids'], 'native_passed': False}))

    def test_missing_provider_or_early_read_cannot_be_hidden(self):
        compiler, _, _, reader, pi = self.inputs()
        plan = compiler.scalar_plans[L.POISON]
        absent = copy.deepcopy(pi.prepare)
        self.assertEqual(absent['body'][0]['op'], 'assign')
        self.assertEqual(absent['body'][0]['target'].data, L.POISON_FIELD)
        absent['body'].clear()
        with self.assertRaisesRegex(T.Unsupported, 'prepare does not definitely initialize'):
            S.prove_ready(plan, L.POISON, pi.ready, pi.methods, pi.resolve_entry,
                callbacks=pi.callbacks, prepare=absent, deferred_fields=pi.deferred_fields)
        for phase in ('ready', 'prepare'):
            before = copy.deepcopy(pi.ready if phase == 'ready' else pi.prepare)
            before['body'].insert(0, {'op': 'eval', 'value': T.Value('f64', 'field', data=L.POISON_FIELD)})
            with self.subTest(phase=phase), self.assertRaisesRegex(T.Unsupported, 'source Null before assignment'):
                S.prove_ready(plan, L.POISON, before if phase == 'ready' else pi.ready, pi.methods, pi.resolve_entry,
                    callbacks=pi.callbacks, prepare=before if phase == 'prepare' else pi.prepare,
                    deferred_fields=pi.deferred_fields)
        # Moving the real late-damage consumer into ready is also rejected;
        # no synthetic initialized value is supplied to get past its reads.
        early = copy.deepcopy(pi.ready)
        early['body'].append({'op': 'eval', 'value': T.Value('void', 'call', [],
            {'callee_cpp': reader['cpp_name'], 'binding': {}})})
        with self.assertRaisesRegex(T.Unsupported, 'opaque ready effect before scalar initialization|source Null before assignment'):
            S.prove_ready(plan, L.POISON, early, pi.methods, pi.resolve_entry,
                callbacks=pi.callbacks, prepare=pi.prepare, deferred_fields=pi.deferred_fields)

    def test_source_host_getter_and_opaque_reader_changes_fail_closed(self):
        for mode in ('source', 'reader', 'binding', 'opaque', 'boundary', 'absence'):
            program = self.program
            cfg = copy.deepcopy(self.config)
            if mode == 'source':
                program = copy.copy(program)
                program.sources = dict(program.sources)
                program.sources[L.POISON] += '\n# changed provider\n'
            elif mode == 'reader':
                cfg[L.SECTION]['leaves'][L.POISON]['complete_leaf_methods_sha256'] = '0' * 64
            elif mode == 'binding':
                cfg['calls']['gd_core/CoreItem.gd::getAffectedItems'][0]['cpp'] = 'h.unknown_callback({self})'
            elif mode == 'opaque':
                cfg['calls']['item::opaque'] = {'args': [], 'result': 'f64', 'cpp': 'h.read_blockRemoval()'}
            elif mode == 'boundary':
                cfg[L.SECTION]['leaves'][L.POISON]['implementation_functions'].pop()
            else:
                del cfg[L.SECTION]['leaves'][L.POISON]
                self.assertIsNone(L.authenticate(program, cfg, L.POISON))
                continue
            with self.subTest(mode=mode), self.assertRaises(T.Unsupported):
                L.authenticate(program, cfg, L.POISON)

    def test_gem_preparation_registers_damage_listeners_without_attacking_parent(self):
        row = self.fragment[L.SECTION]['leaves'][L.POISON]
        required = {'gd_core_items/Gems/Gem.gd::onPrepare',
                    'gd_core_items/Gems/Sapphire.gd::prepareWeapon',
                    'gd_core_items/Gems/LumpofCoal.gd::prepareWeapon',
                    'gd_core_items/Gems/CorruptedCrystal.gd::prepareWeapon'}
        self.assertTrue(required <= row['source_methods'].keys())
        weapon_prepares = [(owner, fn) for owner, info in self.program.classes.items()
                           if owner.startswith('gd_core_items/Gems/') for fn in info.decl.funcs
                           if fn.name == 'prepareWeapon']
        forbidden = {'attack', 'dealDamage', 'onPreDealDamage_late', 'doCooldownEffect'}
        for owner, fn in weapon_prepares:
            for node, _, _ in F.walk(fn.body):
                if type(node).__name__ == 'CallExpr':
                    name = F.symbol_path(node.callee).rsplit('.', 1)[-1]
                    self.assertNotIn(name, forbidden, owner)
        # Actual common preparation iterates gems and completes parent provider;
        # activate_begin is admitted only from the completed Prepared phase.
        starts = {item['begin'] for item in row['implementation_functions']}
        self.assertIn('template<class Host> Status prepare_common_item(Host& h, EntityId id)', starts)
        self.assertIn('template<class Host> Status prepare_items(Host& h)', starts)
        self.assertIn('template<class Host> Status activate_begin(Host& h)', starts)


if __name__ == '__main__':
    unittest.main()
