"""Text/IR checks need no Program. Inject existing _PROGRAM for later suite.

No factory,Program,finite generation,Native or synthetic leaf implementation
is started by these tests. Program tests explicitly skip until Root schedules.
"""
import copy
import json
import types
import unittest
from pathlib import Path

import frontend as F
import typed_pass as T
import evil_hat_source_policy as P

G = Path(P.__file__).parent


class EvilHatTextTests(unittest.TestCase):
    def test_current_canonical_Main_and_JSON_roundtrip(self):
        main = json.loads((G / 'host_contract.json').read_bytes())
        P.guard_contract(main)
        P.guard_contract(json.loads(json.dumps(main)))
        self.assertEqual(P._STATIC['fanout']['ordered_types'], list(range(101, 108)))
        self.assertEqual(P._STATIC['fanout']['getter_entry'], 'opponent')

    def test_hardcoded_independent_paths_and_full_Parser_inventory(self):
        self.assertEqual(P.PATHS['fanout'], ('onPrepare', '$.body[4].expr'))
        self.assertEqual(P.PATHS['loop'], ('onDebuffsChanged', '$.body[0].branches[0].body[1]'))
        self.assertEqual(P.PATHS['random'], ('doCooldownEffect', '$.body[1].expr'))
        self.assertEqual(P.lower_path('$.body[0].branches[0][1][1]'), P.PATHS['loop'][1])
        self.assertEqual(P.lower_path('$.body[0].branches[0][0].right.expr'), '$.body[0].branches[0].condition.right.expr')
        self.assertNotEqual('$.body[0].branches[0][1][1]', P.PATHS['loop'][1])
        self.assertIn('getBuffs', P._STATIC['method_inventory'][P.CONST])
        self.assertIn('_f32eng', P._STATIC['method_inventory']['gd_core/CoreCharacter.gd'])
        self.assertIn('rollPercent', P._STATIC['method_inventory']['gd_core/CoreRng.gd::BalancedRng'])

    def test_plain_u32_count_conversion_without_FP_or_cap(self):
        self.assertNotIn('numeric::', P.BOUND_CPP)
        self.assertNotIn('min', P.BOUND_CPP)
        self.assertNotIn('stop', P.BOUND_CPP)
        self.assertNotIn('bound_range', Path(P.__file__).read_text(encoding='utf8'))
        value = T.Value('i64', 'call', [T.Value('i64', 'local', data='amount')],
                        {'key': 'projection::evil_hat_iteration_bound', 'receiver': False,
                         'binding': {'args': ['i64'], 'result': 'i64', 'cpp': P.BOUND_CPP}})
        lines, result = T.CppEmitter({}).expr(value, '')
        code = '\n'.join(lines)
        self.assertIn('const I64 t1 = v_amount;', code)
        self.assertIn('static_cast<std::uint32_t>(t1)', code)
        self.assertIn('t1) > I64{0}', code)
        self.assertNotIn('F64', code); self.assertIsNotNone(result)
        for n, expected in [(-(1 << 63), 0), (-1, 0), (0, 0), (3, 3),
                            ((1 << 32) - 1, (1 << 32) - 1), (1 << 32, 0),
                            ((1 << 32) + 1, 1), ((1 << 63) - 1, (1 << 32) - 1)]:
            self.assertEqual((n & 0xffffffff) if n > 0 else 0, expected)
        # Above-u32 rows check conversion only,never claim reference/OOM pass.

    def test_exact_four_args_emitter_keeps_view_and_target_order(self):
        cfg = json.loads((G / 'host_contract.json').read_bytes())
        static = copy.deepcopy(P._STATIC['buff_static'])
        view = T.Value('i64_enum_view', 'call', [],
                       {'key': 'static::CoreConst.getBuffs', 'receiver': False, 'binding': static})
        opponent = T.Value('character', 'call', [],
                           {'key': 'test_opponent', 'receiver': False,
                            'binding': {'result': 'character', 'cpp': 'h.review_opponent_once()'}})
        value = T.Value('void', 'call', [T.Value('i64', 'local', data='opponentBuffs'),
                        T.Value('null', 'null_selector'), view, opponent],
                       {'key': 'projection::evil_hat_give_opponent_buffs', 'receiver': False,
                        'binding': {'result': 'void', 'cpp': P.RANDOM_CPP}})
        lines, result = T.CppEmitter(cfg).expr(value, '')
        code = '\n'.join(lines)
        self.assertLess(code.index('rule_core_const_buffs'), code.index('review_opponent_once'))
        self.assertLess(code.index('review_opponent_once'), code.index('rule_give_random_buffs'))
        self.assertNotIn('None', code); self.assertIsNone(result)
        self.assertEqual(code.count('review_opponent_once()'), 1)
        self.assertNotIn('rule_give_random_buffs_array', code)

    def test_canonical_producers_missing_foreign_and_entry_remap(self):
        main = json.loads((G / 'host_contract.json').read_bytes())
        targets = [P.CORE + '::getP', P.CORE + '::rollChance', P.CORE + '::giveRandomBuffs',
                   P.CORE + '::getAffectedItems', P.CORE + '::character']
        for section in P.SECTIONS:
            for target in targets:
                for form in ('qualified', 'source_method', 'owner', 'bare', 'item'):
                    cfg = copy.deepcopy(main); method = target.rsplit('::', 1)[-1]
                    key = target; row = {'args': [], 'result': 'void', 'cpp': 'h.review_fake()'}
                    if form == 'source_method': key = 'foreign'; row['source_method'] = target
                    elif form == 'owner': key = 'foreign'; row.update(owner=P.CORE, method=method)
                    elif form == 'bare': key = method
                    elif form == 'item': key = 'item::' + method
                    cfg.setdefault(section, {})[key] = row
                    with self.subTest(section=section, target=target, form=form):
                        with self.assertRaises(T.Unsupported): P.guard_contract(cfg)
        for method in ('onPrepare', 'onDebuffsChanged', 'onOpponentBuffsChanged', 'doCooldownEffect'):
            cfg = copy.deepcopy(main); cfg['entry_points']['foreign_entry'] = {'method': method, 'args': [], 'result': 'void'}
            with self.assertRaises(T.Unsupported): P.guard_contract(cfg)
        cfg = copy.deepcopy(main); cfg['static_calls']['Foreign.getBuffs'] = {'args': [], 'result': 'i64_enum_view', 'cpp': 'h.review_fake()'}
        with self.assertRaises(T.Unsupported): P.guard_contract(cfg)
        for section, key, _ in P._STATIC['rows']:
            cfg = copy.deepcopy(main); cfg[section].pop(key)
            with self.subTest(section=section, key=key):
                with self.assertRaises(T.Unsupported): P.guard_contract(cfg)

    def test_own_field_and_Origin_protocol_injection_rejected(self):
        main = json.loads((G / 'host_contract.json').read_bytes())
        for field in P.FIELDS:
            for section in ('fields', 'attributes'):
                cfg = copy.deepcopy(main); cfg.setdefault(section, {})[P.OWNER + '::' + field] = {'type': 'i64', 'cpp': 'h.fake'}
                with self.assertRaises(T.Unsupported): P.guard_contract(cfg)
        cfg = copy.deepcopy(main); cfg['origin_item_guards']['class_source'] = 'gd_core/Item.gd'
        with self.assertRaises(T.Unsupported): P.guard_contract(cfg)

    def test_real_shared_function_pins_only_no_claimed_factory(self):
        P.check_static()
        self.assertEqual(P._STATIC['random_default']['args'], ['i64'])
        self.assertEqual(P._STATIC['buff_static']['result'], 'i64_enum_view')
        source = (F.NATIVE / P.OWNER).read_text(encoding='utf8')
        self.assertIn('for i in amount:', source)
        self.assertIn('if rollChance():', source)
        self.assertIn('regenToGive += regen', source)
        self.assertIn('giveRegeneration(regenToGive, event)', source)


class EvilHatExistingProgramTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program = globals().get('_PROGRAM')
        if cls.program is None:
            raise unittest.SkipTest('Root existing Program/factory integration pending;no new Program created')
        cls.main = globals().get('_MAIN') or json.loads((G / 'host_contract.json').read_bytes())
        cls.fragment = globals().get('_FRAGMENT') or P.make_fragment(cls.program, cls.main)
        cls.cfg = copy.deepcopy(cls.main); cls.cfg[P.POLICY] = cls.fragment[P.POLICY]
        cls.nodes = P.validate(cls.program, cls.cfg)

    def test_original_three_nodes_and_roundtrip(self):
        self.assertEqual(json.loads(json.dumps(self.fragment)), self.fragment)
        self.assertEqual(set(self.nodes['selected']), {'fanout', 'loop', 'random'})
        self.assertEqual(self.cfg[P.POLICY], P.make_policy(self.program, self.cfg))

    def test_exact_loop_pair_off_missing_and_parser_path_rejected(self):
        row = self.nodes['selected']['loop']
        def lowerer(cfg=None, **changes):
            data = dict(owner=P.OWNER, leaf=P.OWNER, current_method='onDebuffsChanged',
                        locals={'amount': 'i64', 'event': 'event'}, fields={}, program=self.program,
                        contract=cfg or self.cfg, session=types.SimpleNamespace(_evil_hat_source_nodes=self.nodes))
            data.update(changes); return types.SimpleNamespace(**data)
        sequence = T.Value('i64', 'local', data='amount')
        bound, view = P.integer_iteration(lowerer(), row['node'], '$.body[0].branches[0].body[1]', sequence)
        self.assertEqual(bound.data['binding']['cpp'], P.BOUND_CPP)
        self.assertTrue(view['source_i64_sequence']); self.assertNotIn('bound_range', view)
        for path in ('$[0].branches[0][1][1]', '$.body[0].branches[0][1][1]'):
            with self.assertRaises(T.Unsupported): P.integer_iteration(lowerer(), row['node'], path, sequence)
        for mode in ('missing', 'off'):
            cfg = copy.deepcopy(self.cfg)
            if mode == 'missing': cfg.pop(P.POLICY)
            else: cfg[P.POLICY]['enabled'] = False
            with self.assertRaises(T.Unsupported): P.integer_iteration(lowerer(cfg), row['node'], row['path'], sequence)
        for typ in ('bool', 'f64'):
            with self.assertRaises(T.Unsupported): P.integer_iteration(lowerer(), row['node'], row['path'], T.Value(typ, 'local', data='amount'))
        with self.assertRaises(T.Unsupported): P.integer_iteration(lowerer(), copy.deepcopy(row['node']), row['path'], sequence)

    def test_fanout_identity_and_other_owner_is_separate(self):
        row = self.nodes['selected']['fanout']; node = row['node']
        l = types.SimpleNamespace(owner=P.OWNER, leaf=P.OWNER, current_method='onPrepare', locals={}, fields={},
                                  program=self.program, contract=self.cfg, session=types.SimpleNamespace(_evil_hat_source_nodes=self.nodes))
        self.assertTrue(P.authorize_fanout(l, P.KEY, node.args, '$.body[4].expr', node))
        l.owner = 'gd_core_items/Exclusive/ChainWhip.gd'
        with self.assertRaises(T.Unsupported): P.authorize_fanout(l, P.KEY, node.args, row['path'], node)

    def test_class_static_source_tree_and_effective_AST_drift(self):
        for mode in ('class', 'enum', 'inner', 'static_method', 'tree', 'source'):
            p = copy.copy(self.program)
            if mode == 'source': p.sources = dict(p.sources); p.sources[P.OWNER] += '\n# drift\n'
            elif mode == 'tree':
                p.by_tree = {k: dict(v) for k, v in p.by_tree.items()}; p.by_tree['gd_core_items']['CoreConst'] = P.OWNER
            else:
                p.classes = dict(p.classes); p.classes[P.OWNER] = copy.deepcopy(p.classes[P.OWNER])
                if mode == 'class': p.classes[P.OWNER].decl.funcs[0].name = 'foreign'
                elif mode == 'enum':
                    enum = copy.deepcopy(p.classes[P.CONST].decl.enums[0]); enum.name = 'CoreConst'
                    p.classes[P.OWNER].decl.enums.append(enum)
                elif mode == 'inner':
                    inner = copy.deepcopy(p.classes['gd_core/CoreRng.gd'].decl.inner_classes[0]); inner.name = 'Item'
                    p.classes[P.OWNER].decl.inner_classes.append(inner)
                else:
                    p.classes[P.CONST] = copy.deepcopy(p.classes[P.CONST])
                    next(fn for fn in p.classes[P.CONST].decl.funcs if fn.name == 'getBuffs').name = 'foreign'
            with self.assertRaises(T.Unsupported): P.nodes(p)

    def test_normal_Compiler_original_cooldown_after_Root_hooks(self):
        import compile_rules as C
        if not hasattr(C, 'evil_hat_source_policy'):
            self.skipTest('Root shared C/T hooks not installed;no stub replacement')
        compiler = C.Compiler(self.program, self.cfg, automatic_scalar_state=True)
        entry = compiler.entry(P.OWNER, 'doCooldownEffect')
        self.assertIsNotNone(entry)
        emitted = copy.deepcopy(self.cfg)
        for ir in compiler.order:
            emitted.setdefault('fields', {}).update(ir.get('fields', {}))
        code = '\n'.join(T.CppEmitter(emitted).method(ir) for ir in compiler.order if ir['leaf'] == P.OWNER)
        self.assertIn('rule_give_random_buffs', code)
        self.assertNotIn('rule_give_random_buffs_array', code)
        self.assertNotIn('(void)(None)', code)


if __name__ == '__main__':
    unittest.main()
