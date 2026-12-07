"""Actual Rat ready/helper ownership; pure IR and adversarial contract tests.

Exercises the integrated production checker and its exact ready-helper exception;
the factory shape/count checks and actual compiled AST remain intact.
No Native execution, compiler invocation, or whole-item scan occurs here.
"""
import copy
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import frontend as F
import compile_rules as C
import typed_pass as T
import rat_source_factory_policy as R

HERE = Path(__file__).resolve().parent


class RatSourceFactoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = F.load_program()
        cls.fragment = json.loads((HERE / 'rat_source_factory_contract.json').read_bytes())
        cls.cfg = json.loads((HERE / 'host_contract.json').read_bytes())
        cls.cfg[R.POLICY] = copy.deepcopy(cls.fragment[R.POLICY])

    def compiler(self, program=None, contract=None):
        # Production hook is integrated;exercise real leaf/args forwarding.
        return C.Compiler(program or self.p, copy.deepcopy(contract or self.cfg))

    def changed(self, source, old, new):
        sources = dict(self.p.sources)
        self.assertIn(old, sources[source])
        sources[source] = sources[source].replace(old, new, 1)
        return F.Program(self.p.parser, sources, self.p.identities)

    @staticmethod
    def ready(compiler, leaf=R.OWNER):
        target = compiler.program.method(leaf, '_readyInit')
        return compiler.compile(leaf, target[0], '_readyInit', [], 'void')

    def test_actual_complete_source_policy_and_one_virtual_caller(self):
        self.assertEqual(R.make_policy(self.p), self.fragment[R.POLICY])
        self.assertTrue(R.validate(self.p, self.cfg))
        ready, helper, mentions, references = R.shapes(self.p)
        self.assertEqual(set(mentions), {R.OWNER, R.CHEF})
        self.assertEqual(len(references), 1)
        self.assertEqual(references[0]['method'], '_readyInit')
        self.assertEqual(self.p.method(R.CHEF, 'initRat')[0], R.CHEF)
        self.assertEqual(self.p.method(R.OWNER, 'initRat')[0], R.OWNER)
        self.assertEqual(helper.name, 'initRat')
        self.assertEqual(len(ready.body), 2)

    def test_actual_rat_keeps_helper_source_assignment_and_parameter_order(self):
        compiler = self.compiler()
        ready = self.ready(compiler)
        helper = next(ir for ir in compiler.order if ir['leaf'] == R.OWNER and ir['name'] == 'initRat')
        ready_cpp = T.CppEmitter(compiler.contract).method(ready)
        helper_cpp = T.CppEmitter(compiler.contract).method(helper)
        self.assertEqual(helper['owner'], R.OWNER)
        self.assertEqual([row['op'] for row in helper['body']], ['assign', 'assign', 'assign'])
        self.assertEqual(helper_cpp.count('h.rule_create_damage_source(self)'), 1)
        self.assertEqual(helper_cpp.count('h.rule_set_damage_source_item('), 1)
        self.assertIn('h.template field<Field::damage_source>(self) = ', helper_cpp)
        self.assertLess(helper_cpp.index('h.rule_create_damage_source('), helper_cpp.index('param'))
        self.assertEqual([row['target'].data for row in helper['body']],
                         [R.CORE + '::damageSource', R.OWNER + '::poison', R.OWNER + '::blind'])
        self.assertLess(helper_cpp.index('ParamKey::poison'), helper_cpp.index('ParamKey::blind'))
        self.assertNotIn('rule_create_damage_source', ready_cpp)
        parent = next(ir for ir in compiler.order if ir['leaf'] == R.OWNER and
                      ir['owner'] == R.FOREST and ir['name'] == '_readyInit')
        self.assertLess(ready_cpp.index(parent['cpp_name']), ready_cpp.index(helper['cpp_name']))
        self.assertEqual(self.p.method(R.OWNER, 'initRat')[1].name, 'initRat')

    def test_ratchef_actual_virtual_pass_does_not_allocate_rat_source(self):
        compiler = self.compiler()
        self.ready(compiler, R.CHEF)
        helpers = [ir for ir in compiler.order if ir['leaf'] == R.CHEF and ir['name'] == 'initRat']
        self.assertEqual(len(helpers), 1)
        self.assertEqual(helpers[0]['owner'], R.CHEF)
        text = '\n'.join(T.CppEmitter(compiler.contract).method(ir) for ir in compiler.order)
        self.assertNotIn('rule_create_damage_source', text)
        self.assertNotIn('rule_set_damage_source_item', text)
        self.assertNotIn(R.OWNER + '::poison', compiler.scalar_fields.get(R.CHEF, set()))

    def test_default_factory_rule_and_direct_helper_still_reject(self):
        disabled = copy.deepcopy(self.cfg)
        disabled.pop(R.POLICY)
        with self.assertRaisesRegex(T.Unsupported, 'factory requires one ready-owned'):
            self.ready(C.Compiler(self.p, disabled))
        with self.assertRaisesRegex(T.Unsupported, 'exact active zero-argument ready owner'):
            self.compiler().compile(R.OWNER, R.OWNER, 'initRat', [])
        compiler = self.compiler()
        helper = self.p.method(R.OWNER, 'initRat')[1]
        for active, leaf, args in ((set(), R.OWNER, []),
                ({(R.OWNER, R.OWNER, 'doCooldownEffect', (), False, False, False)}, R.OWNER, []),
                ({R.READY_TOKEN}, R.CHEF, []), ({R.READY_TOKEN}, R.OWNER, ['item'])):
            compiler.active = active
            with self.subTest(active=active, leaf=leaf, args=args), self.assertRaises(T.Unsupported):
                R.authorize(compiler, leaf, helper, R.HELPER, args)
        self.assertFalse(R.authorize(compiler, R.OWNER, helper, 'gd_core_items/Other.gd::initRat'))

    def test_source_changes_cannot_generalize_the_helper_or_allocate_twice(self):
        cases = [
            (R.OWNER, '\tinitRat()\n', '\tinitRat()\n\tinitRat()\n'),
            (R.OWNER, 'setItem(self)', 'setItem(opponent())'),
            (R.OWNER, 'damageSource = CoreDamageSource.new().setItem(self)',
             'var other = CoreDamageSource.new().setItem(self)'),
            (R.OWNER, '\tpoison = int(getP("poison"))',
             '\tdamageSource = CoreDamageSource.new().setItem(self)\n\tpoison = int(getP("poison"))'),
            (R.OWNER, '\tinitRat()\n', '\tinitRat()\n\nfunc escaped():\n\tinitRat()\n'),
            (R.CHEF, 'func initRat():\n\tpass', 'func initRat():\n\t.initRat()'),
            (R.FOREST, '\tpass', '\tdamageSource = CoreDamageSource.new().setItem(self)'),
        ]
        for source, old, new in cases:
            program = self.changed(source, old, new)
            with self.subTest(source=source, new=new), self.assertRaises(T.Unsupported):
                R.validate(program, self.cfg)
        for call in ('item.initRat()', 'item.call("initRat")'):
            sources = dict(self.p.sources)
            sources['gd_core_items/RatEscapeProbe.gd'] = 'extends Item\nfunc run(item):\n\t' + call + '\n'
            program = F.Program(self.p.parser, sources, self.p.identities)
            with self.subTest(call=call), self.assertRaisesRegex(T.Unsupported, 'another Source caller/reference'):
                R.make_policy(program)

    def test_contract_entries_callbacks_and_dynamic_reflection_cannot_expose_helper(self):
        additions = (
            ('entry_points', 'public_rat', {'method': 'initRat', 'args': [], 'result': 'void'}),
            ('calls', 'item::initRat', {'args': [], 'result': 'void', 'cpp': 'h.unrestricted()'}),
            ('helper_signatures', R.HELPER, {'args': [], 'result': 'void'}),
            ('timer_factories', 'probe', {'method': 'initRat'}),
            ('literal_methods', 'item::call', {'args': ['item'], 'result': 'void'}),
        )
        for section, key, value in additions:
            cfg = copy.deepcopy(self.cfg)
            cfg.setdefault(section, {})[key] = value
            with self.subTest(section=section), self.assertRaises(T.Unsupported):
                R.validate(self.p, cfg)
        for section, key in (('static_calls', 'CoreDamageSource.new'),
                             ('calls', 'damage_source::setItem'),
                             ('fields', R.CORE + '::damageSource')):
            cfg = copy.deepcopy(self.cfg)
            del cfg[section][key]
            with self.subTest(section=section), self.assertRaisesRegex(T.Unsupported, 'common cell contract changed'):
                R.validate(self.p, cfg)
        cfg = copy.deepcopy(self.cfg)
        cfg['cold_entry_obligations'] = []
        with self.assertRaisesRegex(T.Unsupported, 'one-ready-per-instance'):
            R.validate(self.p, cfg)

    def test_required_proof_inventory_cannot_be_removed(self):
        for field in ('sources', 'ready_methods', 'cpp_functions', 'cpp_refs', 'references'):
            cfg = copy.deepcopy(self.cfg)
            cfg[R.POLICY][field] = {} if field in ('sources', 'ready_methods') else []
            with self.subTest(field=field), self.assertRaisesRegex(T.Unsupported, 'complete Rat ready-helper'):
                R.validate(self.p, cfg)


if __name__ == '__main__':
    unittest.main()
