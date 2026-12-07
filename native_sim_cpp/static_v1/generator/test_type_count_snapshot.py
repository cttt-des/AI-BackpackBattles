"""RainbowOrb's Source-local type-count projection; no Native/full scan.

The minimal Host signatures below test transport/emission, not implementation
of countTypes or acceptance of a complete item/battle.
"""
import copy
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T

OWNER = 'gd_core_items/Exclusive/RainbowOrb.gd'
METHOD = 'onCombatStart'
LOGICAL = 'type_counts_snapshot'


def digest(node):
    return F.sha(json.dumps(F.serialize(node), sort_keys=True, separators=(',', ':')).encode())


class TypeCountSnapshotTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program = F.load_program()
        cls.fragment = json.loads(Path(__file__).with_name('type_count_snapshot_contract.json').read_bytes())

    def config(self):
        cfg = copy.deepcopy(self.fragment)
        cfg['typed_arrays'] = {'enabled': True} # existing ItemArray transport only
        cfg['entries'] = {OWNER + '::' + METHOD: {'args': [], 'result': 'void'}}
        cfg['param_named'] = 'h.param_named<{key}>(self)'
        signatures = {'getAffectedItems': ([], 'item_array'),
                      'countTypes': (['item_array'], LOGICAL),
                      'giveVampirism': (['f64'], 'event'), 'giveMana': (['f64'], 'event'),
                      'character': ([], 'character'), 'inflictRandomDebuffs': (['f64'], 'void'),
                      'activate': ([], 'event')}
        cfg['calls'] = {'gd_core/CoreItem.gd::' + name: {'args': args, 'result': result,
                       'cpp': 'h.' + name + '({self}' + ''.join(', {arg' + str(i) + '}' for i in range(len(args))) + ')'}
                       for name, (args, result) in signatures.items()}
        cfg['calls']['character::addHealingEfficiency'] = {'args': ['f64'], 'result': 'void',
                                                          'cpp': 'h.add_healing({recv}, {arg0})'}
        return cfg

    def nodes(self, program=None):
        fn = (program or self.program).method(OWNER, METHOD)[1]
        return [node for node, _, _ in F.walk(fn.body) if type(node).__name__ == 'IndexExpr' and
                F.symbol_path(node.recv) == 'typesDict']

    def lowerer(self, cfg=None, program=None):
        lowerer = T.Lowerer(program or self.program, OWNER, cfg if cfg is not None else self.config())
        lowerer.current_method = METHOD
        lowerer.locals['typesDict'] = LOGICAL
        return lowerer

    def test_actual_complete_method_keeps_producer_and_eight_fixed_i64_reads(self):
        cfg = self.config()
        ir = T.Lowerer(self.program, OWNER, cfg).lower(METHOD)
        producer = ir['body'][0]['value']
        self.assertEqual(producer.type, LOGICAL)
        self.assertEqual(producer.data['key'], 'gd_core/CoreItem.gd::countTypes')
        self.assertEqual(producer.children[0].data['key'], 'gd_core/CoreItem.gd::getAffectedItems')
        cpp = T.CppEmitter(cfg).method(ir)
        self.assertEqual(cpp.count('h.countTypes('), 1)
        self.assertEqual(cpp.count('rule_type_count_snapshot_at<'), 8)
        self.assertLess(cpp.index('h.countTypes('), cpp.index('rule_type_count_snapshot_at<'))
        self.assertIn('static_v1::type_counts::Snapshot', cpp)
        lowerer = self.lowerer(cfg)
        values = [lowerer.expr(node, '$.index') for node in self.nodes()]
        self.assertEqual({value.data['literal_type_key'] for value in values}, {22, 23, 24, 25})
        self.assertTrue(all(value.type == 'i64' and len(value.children) == 1 and
                            value.data['binding']['emits_signals'] == [] for value in values))

    def test_default_off_and_wrong_cpp_view_do_not_open_the_type(self):
        for change in ('absent', 'off', 'wrong_cpp'):
            cfg = self.config()
            if change == 'absent':
                cfg.pop('type_count_snapshot')
            elif change == 'off':
                cfg['type_count_snapshot']['enabled'] = False
            else:
                cfg['views'][LOGICAL]['cpp'] = 'GdVal'
            with self.subTest(change=change), self.assertRaises(T.Unsupported):
                T.cpp_type(cfg, LOGICAL)
            if change != 'wrong_cpp':
                with self.subTest(change=change), self.assertRaises(T.Unsupported):
                    self.lowerer(cfg).expr(self.nodes()[0], '$.disabled')

    def test_changed_source_method_enum_and_index_identity_are_rejected(self):
        mutations = [lambda p: p.update(domain='generic_dictionary'),
                     lambda p: p['methods'][OWNER + '::' + METHOD].update(effective_source_sha256='bad'),
                     lambda p: p['methods'][OWNER + '::' + METHOD].update(method_ast_sha256='bad'),
                     lambda p: p['methods'][OWNER + '::' + METHOD].update(index_ast_sha256=[]),
                     lambda p: p['enum'].update(effective_source_sha256='bad'),
                     lambda p: p['enum'].update(enum_ast_sha256='bad')]
        for mutate in mutations:
            cfg = self.config()
            mutate(cfg['type_count_snapshot'])
            with self.subTest(mutate=mutate), self.assertRaises(T.Unsupported):
                self.lowerer(cfg).expr(self.nodes()[0], '$.identity')
        lowerer = self.lowerer()
        lowerer.current_method = 'getDescription'
        with self.assertRaises(T.Unsupported):
            lowerer.expr(self.nodes()[0], '$.cold_method')
        with self.assertRaisesRegex(T.Unsupported, 'certified Source local node'):
            self.lowerer().expr(copy.deepcopy(self.nodes()[0]), '$.foreign_ast')

    def test_literal_nonenum_dynamic_and_wrong_enum_values_stay_closed(self):
        # Refresh only the synthetic node hashes, so rejection demonstrates
        # the fixed-key shape gate rather than merely a stale hash failure.
        node = self.nodes()[0]
        original = node.key
        parser = self.program.parser
        for spelling in ('24', 'true', 'dynamicKey'):
            text = 'extends Reference\nfunc probe():\n\tvar value=typesDict[' + spelling + ']\n'
            parsed = parser.Parser(parser.lex_gdscript(text, 'test.gd'), 'test.gd').parse_class()
            replacement = next(n for n, _, _ in F.walk(parsed.funcs[0].body) if type(n).__name__ == 'IndexExpr').key
            try:
                node.key = replacement
                cfg = self.config()
                proof = cfg['type_count_snapshot']['methods'][OWNER + '::' + METHOD]
                proof['method_ast_sha256'] = digest(self.program.method(OWNER, METHOD)[1])
                proof['index_ast_sha256'] = [digest(n) for n in self.nodes()]
                with self.subTest(spelling=spelling), self.assertRaisesRegex(T.Unsupported, 'literal Source CoreConst.Type'):
                    self.lowerer(cfg).expr(node, '$.bad_key')
            finally:
                node.key = original
        for value in (T.Value('i64', 'literal', data=30), T.Value('i64', 'literal', data=0),
                      T.Value('f64', 'literal', data=24.0), T.Value('bool', 'literal', data=True)):
            lowerer = self.lowerer()
            lowerer.enum = lambda name: value
            with self.subTest(value=value), self.assertRaisesRegex(T.Unsupported, 'Source Int enum slot'):
                lowerer.expr(node, '$.enum')

    def test_local_field_and_global_enum_shadowing_are_rejected(self):
        lowerer = self.lowerer()
        lowerer.locals['CoreConst'] = 'i64'
        with self.assertRaisesRegex(T.Unsupported, 'unshadowed'):
            lowerer.expr(self.nodes()[0], '$.local_shadow')
        child = 'gd_core_items/ChildSnapshot.gd'
        sources = dict(self.program.sources)
        sources[child] = 'extends RainbowOrb\nvar CoreConst:int\n'
        program = F.Program(self.program.parser, sources, self.program.identities)
        lowerer = self.lowerer(program=program)
        lowerer.leaf = child
        with self.assertRaisesRegex(T.Unsupported, 'unshadowed'):
            lowerer.expr(self.nodes(program)[0], '$.field_shadow')
        program.by_tree['gd_core_items']['CoreConst'] = OWNER
        lowerer = self.lowerer(program=program)
        with self.assertRaisesRegex(T.Unsupported, 'unshadowed'):
            lowerer.expr(self.nodes(program)[0], '$.global_shadow')

    def test_snapshot_has_no_truth_iteration_size_write_or_helper_return_domain(self):
        statements = ('if typesDict:\n\t\tpass', 'for key in typesDict:\n\t\tpass',
                      'typesDict.size()', 'typesDict[CoreConst.Type.Holy]=1', 'return typesDict')
        for body in statements:
            parser = self.program.parser
            text = 'extends Reference\nfunc probe():\n\t' + body + '\n'
            parsed = parser.Parser(parser.lex_gdscript(text, 'test.gd'), 'test.gd').parse_class()
            with self.subTest(body=body), self.assertRaises(T.Unsupported):
                self.lowerer().statements(parsed.funcs[0].body, '$.unsupported')


if __name__ == '__main__':
    unittest.main()
