"""Pure checks require Root's existing _PROGRAM injection; no loader/Native."""
import copy
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import eat_current_policy as P

_PROGRAM = None


class EatCurrentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if _PROGRAM is None:
            raise RuntimeError('Inject the existing Program as module._PROGRAM; this suite never calls F.load_program')
        cls.program = _PROGRAM
        cls.main = json.loads((Path(__file__).parent / 'host_contract.json').read_bytes())

    def config(self):
        cfg = copy.deepcopy(self.main)
        cfg[P.POLICY] = P.make_policy(self.program, cfg)
        return cfg

    def simple(self, cfg=None):
        lowerer = SimpleNamespace(program=self.program, contract=cfg or self.config(),
            owner=P.LEAF, leaf=P.LEAF, current_method=P.METHOD,
            fields=dict(self.program.fields(P.LEAF)), locals={'item': 'item'},
            session=SimpleNamespace(host_calls=set()), require_phase=lambda *a: None)
        lowerer.enum = lambda name: T.Value('i64', 'literal', data=0)
        lowerer.expr = lambda node, path: T.Value('item', 'local', data='item')
        return lowerer

    def test_factory_json_roundtrip_and_no_mutable_proof_alias(self):
        cfg = json.loads(json.dumps(self.config()))
        P.validate(self.program, cfg)
        original = P.make_policy(self.program, self.main)
        altered = P.make_policy(self.program, self.main)
        altered['binding']['cpp'] = 'false'
        altered['binding']['args'].append('bool')
        altered['reference_inventory'].clear()
        altered['runtime_bindings'][0]['sha256'] = 'bad'
        self.assertEqual(P.make_policy(self.program, self.main), original)
        cfg[P.POLICY] = altered
        with self.assertRaises(T.Unsupported):
            P.validate(self.program, cfg)

    def test_actual_node_with_real_session_lowerer_not_whole_target(self):
        import compile_rules as C
        cfg = self.config()
        compiler = C.Compiler(self.program, cfg)
        lowerer = C.SessionLowerer(compiler, P.LEAF, P.LEAF)
        lowerer.current_method = P.METHOD
        lowerer.locals['item'] = 'item'
        value = P.lower(lowerer, P.shape(self.program), '$.actual')
        self.assertEqual(value.type, 'bool')
        self.assertEqual([child.type for child in value.children], ['item', 'i64'])
        self.assertEqual(value.children[0].data, 'item')
        self.assertEqual(value.children[1].data, 0)
        self.assertEqual(value.data['binding'], P.BINDING)
        emitted, _ = T.CppEmitter(compiler.contract).expr(value, '    ')
        self.assertIn('h.rule_dynamic_current_affected_contains', '\n'.join(emitted))
        self.assertNotIn('cached', '\n'.join(emitted))

    def test_off_missing_clone_foreign_leaf_and_shadow_reject(self):
        node = P.shape(self.program)
        for mode in ('off', 'missing', 'clone', 'foreign_leaf', 'local_field_shadow', 'enum_shadow', 'foreign_field'):
            lowerer = self.simple()
            actual = node
            if mode == 'off': lowerer.contract[P.POLICY]['enabled'] = False
            elif mode == 'missing': lowerer.contract.pop(P.POLICY)
            elif mode == 'clone': actual = copy.deepcopy(node)
            elif mode == 'foreign_leaf': lowerer.leaf = P.CORE
            elif mode == 'local_field_shadow': lowerer.locals['currentAffectedItems'] = 'item'
            elif mode == 'enum_shadow': lowerer.locals['CoreConst'] = 'i64'
            else:
                owner, declaration = lowerer.fields['currentAffectedItems']
                lowerer.fields['currentAffectedItems'] = (P.LEAF, declaration)
            with self.subTest(mode=mode), self.assertRaises(T.Unsupported):
                P.lower(lowerer, actual, '$.bad')
        foreign = self.simple()
        foreign.owner = P.CORE
        self.assertIsNone(P.lower(foreign, node, '$.not147'))

    def test_field_and_host_alias_cannot_be_remade_even_off_missing(self):
        for mode in ('field', 'attribute', 'owned_method', 'core_method', 'generic_method', 'private_helper', 'entry', 'callback'):
            cfg = self.config()
            if mode == 'field': cfg['fields'][P.FIELD] = {'type': 'item_array', 'cpp': 'h.fake()'}
            elif mode == 'attribute': cfg['attributes']['item::currentAffectedItems'] = {'type': 'item_array', 'cpp': 'h.fake()'}
            elif mode == 'owned_method': cfg['calls'][P.LEAF + '::' + P.METHOD] = {'args': ['item'], 'result': 'bool', 'cpp': 'false'}
            elif mode == 'core_method': cfg['calls'][P.CORE + '::' + P.METHOD] = {'args': ['item'], 'result': 'bool', 'cpp': 'false'}
            elif mode == 'generic_method': cfg['literal_methods']['item::canAffect_global'] = {'args': ['item'], 'result': 'bool', 'cpp': 'false'}
            elif mode == 'private_helper': cfg['calls']['foreign'] = {'args': [], 'result': 'bool', 'cpp': 'h.rule_dynamic_current_affected_contains(self,no_entity,0)'}
            elif mode == 'entry': cfg['entry_points']['foreign_global'] = {'method': P.METHOD, 'args': ['item'], 'result': 'bool'}
            else: cfg.setdefault('literal_callback_fanouts', {})['foreign'] = {'method': P.METHOD}
            with self.subTest(mode=mode), self.assertRaises(T.Unsupported):
                P.make_policy(self.program, cfg)
            for state in ('off', 'missing'):
                bad = copy.deepcopy(cfg)
                if state == 'off': bad[P.POLICY]['enabled'] = False
                else: bad.pop(P.POLICY)
                with self.subTest(mode=mode, state=state), self.assertRaises(T.Unsupported):
                    P.guard_contract(self.program, bad)

    def test_canonical_live_primitives_and_old_two_consumer_policy_remain_exact(self):
        cfg = self.config()
        cfg['calls'][P.CORE + '::onItemTypeChanged']['cpp'] = 'h.fake_notify({self},{arg0})'
        with self.assertRaises(T.Unsupported): P.make_policy(self.program, cfg)
        cfg = self.config()
        cfg['current_affected_projection']['methods'].pop('gd_core_items/CorruptedArmor.gd::reactToItemTypeChange')
        with self.assertRaises(T.Unsupported): P.make_policy(self.program, cfg)
        self.assertEqual(set(self.main['current_affected_projection']['methods']), {
            'gd_core_items/CorruptedArmor.gd::reactToItemTypeChange',
            'gd_core_items/Exclusive/SunArmor.gd::reactToItemTypeChange'})

    def test_source_bytes_and_anonymous_enum_ast_drift_reject_without_new_program(self):
        program = copy.copy(self.program)
        program.sources = dict(self.program.sources)
        program.sources[P.LEAF] += '\n# foreign source bytes\n'
        with self.assertRaises(T.Unsupported): P.make_policy(program, self.main)
        program = copy.copy(self.program)
        program.classes = dict(self.program.classes)
        changed = copy.copy(program.classes[P.LEAF])
        changed.decl = copy.deepcopy(changed.decl)
        changed.decl.enums[0].name = 'CoreConst'
        program.classes[P.LEAF] = changed
        with self.assertRaises(T.Unsupported): P.make_policy(program, self.main)

    def test_original_control_flow_and_nullable_callback_domain_not_widened(self):
        fn = self.program.method(P.LEAF, P.METHOD)[1]
        self.assertEqual(len(fn.body), 3)
        condition = fn.body[0].branches[0][0]
        self.assertEqual(condition.op, 'not')
        self.assertEqual(F.symbol_path(condition.expr.callee), 'item.hasType')
        self.assertEqual(F.symbol_path(condition.expr.args[0]), 'CoreConst.Type.Food')
        self.assertTrue(P.operation(fn.body[1].branches[0][0]))
        self.assertTrue(fn.body[2].expr.val)
        self.assertNotIn('canAffect_global', self.main['entry_points'])
        self.assertNotIn('canAffect_global', __import__('compile_rules').DYNAMIC_RUNTIME_SIGNATURES)
        self.assertEqual(P.EXPECTED['node_path'], '$.body[1].branches[0][0]')


if __name__ == '__main__':
    unittest.main()
