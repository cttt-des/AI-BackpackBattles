"""Source transport/lifecycle only; ROOT owns new Dict Native components."""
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


class SourceItemDictPolicyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program = F.load_program()
        cls.main = json.loads(Path(__file__).with_name('host_contract.json').read_bytes())
        cls.fragment = json.loads(Path(__file__).with_name('source_item_dict_policy_contract.json').read_bytes())

    def config(self):
        cfg = copy.deepcopy(self.main)
        cfg[P.POLICY] = copy.deepcopy(self.fragment[P.POLICY])
        cfg['calls'].update(copy.deepcopy(self.fragment['calls']))
        cfg['source_bindings'].update(copy.deepcopy(self.fragment['source_bindings']))
        return cfg

    def test_four_annotated_fields_are_fresh_empty_and_exact_families(self):
        cfg = self.config()
        for key, (family, _) in P.FIELDS.items():
            owner = key.rsplit('::', 1)[0]
            plan = S.plan_layout(self.program, {0: owner}, {key}, contract=cfg)
            row = plan.fields[key]; initial = plan.initialization_cpp(owner)
            self.assertEqual((row.type, row.initial_kind, row.initial_value.op), (family, 'Dict', 'dict_empty'))
            self.assertEqual(initial.count('h.' + T.DICT_FACTORIES[family] + '()'), 1)
            self.assertNotIn('seven', initial)
            self.assertEqual(plan.allocate_actual([0, 0])['initialized_objects'], 2)

    def test_actual_prepare_fresh_index_vs_live_bool_clear_set_and_origin_reader(self):
        c = C.Compiler(self.program, self.config())
        for key, (family, callback) in P.FIELDS.items():
            owner = key.rsplit('::', 1)[0]
            prepare = c.compile(owner, owner, 'onPrepare', [], 'void')
            cpp = T.CppEmitter(c.contract).method(prepare)
            handler = c.compile(owner, owner, callback, ['i64', 'event'], 'void')
            body = T.CppEmitter(c.contract).method(handler)
            self.assertTrue('h.rule_item_dict_origin_in(' in body, owner)
            self.assertFalse('h.rule_dict_lookup(' in body, 'membership must not test index0/Boolfalse as values')
            if family == P.INDEX:
                self.assertEqual(cpp.count('h.rule_array_as_index_dict('), 1)
                self.assertNotIn('h.rule_dict_clear(', cpp)
                self.assertNotIn('h.rule_dict_set(', cpp)
            else:
                self.assertEqual(cpp.count('h.rule_dict_clear('), 1)
                self.assertEqual(cpp.count('h.rule_dict_set('), 1)
                self.assertLess(cpp.index('h.rule_dict_clear('), cpp.index('h.rule_dict_set('))
                self.assertTrue('true' in cpp)

    def test_old_two_domains_unchanged_new_reads_returns_and_default_off_closed(self):
        self.assertEqual(T.BASE_DICT_FAMILIES, {'item_dict': ('item', 'item'), 'float_dict': ('i64', 'f64')})
        self.assertEqual(T.dict_calls('item_index_dict'), {})
        self.assertEqual(set(T.dict_calls('item_bool_dict')), {'clear'})
        self.assertEqual(T.dict_calls('item_dict')['get'][0]['result'], 'item')
        self.assertEqual(T.dict_calls('float_dict')['get'][0]['result'], 'f64')
        for family in P.INDEX, P.BOOL:
            with self.assertRaises(T.Unsupported): T.cpp_type({}, family)
        cfg = self.config(); cfg.pop(P.POLICY)
        key = next(iter(P.FIELDS)); owner = key.rsplit('::', 1)[0]
        with self.assertRaises(T.Unsupported): S.plan_layout(self.program, {0: owner}, {key}, contract=cfg)
        cfg = self.config(); cfg['typed_dicts']['fields'][key] = copy.deepcopy(cfg[P.POLICY]['fields'][key])
        with self.assertRaises(T.Unsupported): T.dict_field_policy(self.program, cfg, {owner})

    def test_refs_registry_unknown_writers_and_pair_changes_fail_closed(self):
        for mutate in (
            lambda p: p['refs'].pop(),
            lambda p: p['refs'].append(copy.deepcopy(p['refs'][0])),
            lambda p: p.update(runtime_raw_sha256='bad'),
            lambda p: p['fields'][next(iter(p['fields']))].update(family='float_dict'),
            lambda p: p['fields'][next(iter(p['fields']))]['writers'].update({'foreign::write': {}}),
            lambda p: p['targets'].update({'191': 'gd_core_items/Unknown.gd'})):
            cfg = self.config(); mutate(cfg[P.POLICY])
            with self.assertRaises(T.Unsupported): P.validate(self.program, cfg)

    def test_clone_producer_origin_wrong_tag_and_non_literal_true_are_rejected(self):
        c = C.Compiler(self.program, self.config())
        P.require_schema(c.contract) # the same valid input used by five-target proof
        for owner in ('gd_core_items/Exclusive/AcornAce.gd', 'gd_core_items/Exclusive/VampiricCollar.gd'):
            call = next(node for fn in self.program.classes[owner].decl.funcs for node, _, _ in F.walk(fn.body)
                        if type(node).__name__ == 'CallExpr' and F.symbol_path(node.callee) == 'ctx.util.arrayAsIndexDict')
            lowerer = C.SessionLowerer(c, owner, owner); lowerer.current_method = 'onPrepare'
            with self.assertRaises(T.Unsupported): P.require_producer(lowerer, call, '$.other_real_source')
        cfg = self.config(); cfg['calls']['foreign::escape'] = {'args': [P.INDEX], 'result': 'void', 'cpp': 'h.escape({arg0})'}
        with self.assertRaises(T.Unsupported): P.require_schema(cfg)
        key = next(iter(P.FIELDS)); owner = key.rsplit('::', 1)[0]
        _, _, _, _, _, producer, member = P.facts(self.program, key)
        lowerer = C.SessionLowerer(c, owner, owner); lowerer.current_method = 'onPrepare'
        with self.assertRaises(T.Unsupported): P.require_producer(lowerer, copy.deepcopy(producer), '$.clone')
        lowerer.locals['ctx'] = 'item'
        with self.assertRaises(T.Unsupported): P.require_producer(lowerer, producer, '$.shadow')
        lowerer.locals.pop('ctx'); lowerer.current_method = P.FIELDS[key][1]
        wrong = T.Value('i64', 'literal', data=0)
        with self.assertRaises(T.Unsupported):
            P.membership(lowerer, member, wrong, T.Value(P.INDEX, 'field', data=key), '$.wrong_origin')
        key = next(key for key, row in P.FIELDS.items() if row[0] == P.BOOL)
        owner = key.rsplit('::', 1)[0]; _, _, _, assign, _, _, _ = P.facts(self.program, key)
        lowerer = C.SessionLowerer(c, owner, owner); lowerer.current_method = 'onPrepare'
        changed = copy.deepcopy(assign.val); changed.val = False
        with self.assertRaises(T.Unsupported): P.require_index_write(lowerer, assign.target, changed, '=', '$.false')

    def test_all_five_real_targets_and_frog_threshold_dispatch_remain_source_ast(self):
        cfg = self.config(); cfg['target_item_ids'] = list(P.TARGETS)
        report, cpp = C.build(self.program, cfg)
        self.assertEqual(set(report['body_closed_item_ids']), set(P.TARGETS),
                         [(row['item_id'], row['blocked']) for row in report['items']])
        self.assertEqual(len(report['items']), 5)
        self.assertFalse(report['native_passed'])
        self.assertTrue('h.rule_array_as_index_dict(' in cpp)
        self.assertTrue('h.rule_item_dict_origin_in(' in cpp)
        source_methods = {(row['leaf'], row['owner'], row['name']) for row in report['methods']}
        frog = P.TARGETS[191]
        self.assertIn((frog, frog, 'onGainThresholdReached'), source_methods)
        self.assertIn((frog, frog, 'onUseThresholdReached'), source_methods)
        print(json.dumps({'scope': 'five exact Item-key Dict Source targets',
                          'body_closed_item_ids': report['body_closed_item_ids'], 'native_passed': False}))


if __name__ == '__main__':
    unittest.main()
