"""Optional488 ItemIndexDict extension; original four Event-origin fields stay exact."""
import copy
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import state_layout as S
import compile_rules as C
import source_item_dict_policy as P


def values(value):
    if isinstance(value, T.Value):
        yield value
        for child in value.children: yield from values(child)
    elif isinstance(value, dict):
        for child in value.values(): yield from values(child)
    elif isinstance(value, (list, tuple)):
        for child in value: yield from values(child)


class VampiricDictTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(__file__).parent
        cls.program = F.load_program()
        cls.main = json.loads((cls.root / 'host_contract.json').read_bytes())
        cls.original = json.loads((cls.root / 'source_item_dict_policy_contract.json').read_bytes())
        cls.fragment = json.loads((cls.root / 'vampiric_dict_contract.json').read_bytes())
        cls.origin = json.loads((cls.root / 'source_origin_contract.json').read_bytes())
        cls.ranger = json.loads((cls.root / 'ranger_extension_contract.json').read_bytes())

    def config(self, extended=True):
        cfg = copy.deepcopy(self.main)
        cfg[P.POLICY] = copy.deepcopy((self.fragment if extended else self.original)[P.POLICY])
        for table in ('attributes', 'attribute_source_bindings'):
            cfg[table].update(copy.deepcopy(self.origin[table]))
        cfg['ranger_extension_projection'] = copy.deepcopy(self.ranger['ranger_extension_projection'])
        cfg.pop('source_origin_consumers', None)  # no dependency on Mecha/Piercing strategy
        return cfg

    def test_default_four_fields_five_targets_and_exact_policy_remain_unchanged(self):
        cfg = self.config(extended=False)
        self.assertEqual(len(P.FIELDS), 4)
        self.assertEqual(len(P.TARGETS), 5)
        self.assertEqual(P.active_fields(cfg), P.FIELDS)
        self.assertEqual(P.active_targets(cfg), P.TARGETS)
        self.assertEqual(P.make_policy(self.program, cfg), self.original[P.POLICY])
        self.assertNotIn(P.VAMP_FIELD, cfg[P.POLICY]['fields'])
        P.validate(self.program, cfg)

    def test_extended_annotated_dictionary_has_fresh_header_not_array_alias(self):
        cfg = self.config()
        self.assertEqual(P.active_targets(cfg)[488], P.VAMP)
        plan = S.plan_layout(self.program, {488: P.VAMP}, {P.VAMP_FIELD}, contract=cfg)
        row = plan.fields[P.VAMP_FIELD]
        self.assertEqual((row.type, row.initial_kind, row.initial_value.op), (P.INDEX, 'Dict', 'dict_empty'))
        self.assertEqual(plan.initialization_cpp(P.VAMP).count('h.rule_item_index_dict_empty()'), 1)
        self.assertEqual(plan.allocate_actual([488, 488])['initialized_objects'], 2)
        compiler = C.Compiler(self.program, cfg)
        ir = compiler.compile(P.VAMP, P.VAMP, 'onPrepare', [], 'void')
        producer = next(value for value in values(ir) if value.op == 'call' and
                        value.data.get('key') == 'core_util::arrayAsIndexDict')
        self.assertEqual(producer.children[-1].type, 'item_array')
        self.assertEqual(producer.children[-1].op, 'field')
        self.assertEqual(producer.children[-1].data, 'gd_core_items/RangerCollar.gd::affectedItems')
        cpp = T.CppEmitter(compiler.contract).method(ir)
        self.assertEqual(cpp.count('h.rule_array_as_index_dict('), 1)
        self.assertNotIn('h.rule_dict_clear(', cpp)

    def test_actual_damage_origin_membership_uses_live_originref_not_value_truth(self):
        cfg = self.config()
        compiler = C.Compiler(self.program, cfg)
        ir = compiler.compile(P.VAMP, P.VAMP, 'onOpponentAttacked', ['damage_result'], 'void')
        member = next(value for value in values(ir) if value.op == 'call' and
                      value.data.get('key') == P.INDEX + '::origin_in')
        origin, dictionary = member.children
        self.assertEqual(origin.type, 'origin')
        self.assertEqual(origin.data['key'], 'damage_source::origin')
        self.assertEqual(origin.children[0].data['key'], 'damage_result::damageSource')
        self.assertEqual(origin.children[0].children[0].type, 'damage_result')
        self.assertEqual(dictionary.data, P.VAMP_FIELD)
        cpp = T.CppEmitter(compiler.contract).method(ir)
        self.assertIn('h.rule_source_origin_ref(', cpp)
        self.assertIn('h.rule_result_source_handle(', cpp)
        self.assertIn('h.rule_item_dict_origin_in(', cpp)
        self.assertNotIn('h.rule_event_origin(', cpp)
        self.assertNotIn('h.rule_dict_lookup(', cpp)

    def test_disabled_forged_family_origin_and_inherited_array_are_rejected(self):
        for mode in ('disabled', 'family', 'item_origin', 'unknown_extension', 'integer_flag', 'writer'):
            cfg = self.config()
            if mode == 'disabled': cfg[P.POLICY].pop('extensions')
            elif mode == 'family': cfg[P.POLICY]['fields'][P.VAMP_FIELD]['family'] = P.BOOL
            elif mode == 'item_origin': cfg['attributes']['damage_source::origin']['type'] = 'item'
            elif mode == 'unknown_extension': cfg[P.POLICY]['extensions']['arbitrary'] = {'enabled': True}
            elif mode == 'integer_flag': cfg[P.POLICY]['extensions']['vampiric_collar']['enabled'] = 1
            else: cfg[P.POLICY]['fields'][P.VAMP_FIELD]['writers']['foreign::write'] = {}
            with self.subTest(mode=mode), self.assertRaises(T.Unsupported): P.validate(self.program, cfg)
        cfg = self.config()
        compiler = C.Compiler(self.program, cfg)
        lowerer = C.SessionLowerer(compiler, P.VAMP, P.VAMP)
        lowerer.current_method = 'onPrepare'
        producer = P.facts(self.program, P.VAMP_FIELD)[5]
        lowerer.locals['affectedItems'] = 'item_array'
        with self.assertRaisesRegex(T.Unsupported, 'inherited Ranger'):
            P.require_producer(lowerer, producer, '$.shadow')

    def test_event_origin_and_wrong_result_transport_cannot_borrow_vampiric_node(self):
        compiler = C.Compiler(self.program, self.config())
        ir = compiler.compile(P.VAMP, P.VAMP, 'onOpponentAttacked', ['damage_result'], 'void')
        origin = next(value for value in values(ir) if value.op == 'call' and value.data.get('key') == 'damage_source::origin')
        lowerer = C.SessionLowerer(compiler, P.VAMP, P.VAMP)
        lowerer.current_method = 'onOpponentAttacked'
        node = P.facts(self.program, P.VAMP_FIELD)[6]
        dictionary = T.Value(P.INDEX, 'field', data=P.VAMP_FIELD)
        for mode in ('event', 'integer', 'nonlocal_result', 'wrong_field'):
            left, right = copy.deepcopy(origin), dictionary
            if mode == 'event':
                left = T.Value('origin', 'call', [T.Value('event', 'local', data='event')],
                    {'key': 'event::origin', 'receiver': True,
                     'binding': compiler.contract['attributes']['event::origin']})
            elif mode == 'integer': left = T.Value('i64', 'literal', data=0)
            elif mode == 'nonlocal_result': left.children[0].children[0].op = 'field'
            else: right = T.Value(P.INDEX, 'field', data=next(iter(P.FIELDS)))
            with self.subTest(mode=mode), self.assertRaises(T.Unsupported):
                P.membership(lowerer, node, left, right, '$.wrong')

    def test_only_actual488_source_closes_without_native_claim(self):
        cfg = self.config()
        cfg['target_item_ids'] = [488]
        report, _ = C.build(self.program, cfg)
        self.assertEqual(report['body_closed_item_ids'], [488])
        self.assertFalse(report['items'][0]['blocked'])
        self.assertFalse(report['native_passed'])
        print(json.dumps({'scope': '488 exact damage Source OriginRef + ItemIndexDict Source only',
            'body_closed_item_ids': report['body_closed_item_ids'], 'native_passed': False}))


if __name__ == '__main__':
    unittest.main()
