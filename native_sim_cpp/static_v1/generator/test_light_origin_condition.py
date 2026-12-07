"""Light's one Source Boolean consumer;Source/IR only,no Native validation."""
import copy
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import compile_rules as C

HERE = Path(__file__).resolve().parent
OWNER = 'gd_core_items/Exclusive/AmuletofLight.gd'
KEY = 'light_origin_condition'
PATH = '$.body[0].branches[0].condition'


def call_names(node):
    if isinstance(node, T.Value):
        if node.op == 'call':
            yield node.data['key']
        for child in node.children:
            yield from call_names(child)
    elif isinstance(node, dict):
        for child in node.values():
            yield from call_names(child)
    elif isinstance(node, (tuple, list)):
        for child in node:
            yield from call_names(child)


class LightOriginConditionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program = F.load_program()
        cls.fragment = json.loads((HERE / 'light_origin_condition_atoms_contract.json').read_bytes())
        cls.contract = json.loads((HERE / 'host_contract.json').read_bytes())
        cls.contract[KEY] = copy.deepcopy(cls.fragment[KEY])

    def compiler(self, contract=None, program=None):
        return C.Compiler(program or self.program, self.contract if contract is None else contract)

    def probe(self, body, leaf='LightOriginProbe'):
        source = 'gd_core_items/' + leaf + '.gd'
        return F.Program(self.program.parser, dict(self.program.sources, **{source: 'extends Item\n' + body}),
            self.program.identities), source

    def test_actual_condition_preserves_both_rng_and_effect_branches(self):
        original = F.serialize(self.program.method(OWNER, 'onItemActivated')[1])
        compiler = self.compiler()
        ir = compiler.compile(OWNER, OWNER, 'onItemActivated', ['event'])
        outer = next(stmt for stmt in ir['body'] if stmt['op'] == 'if')
        condition, yes = outer['branches'][0]
        self.assertEqual(condition.type, 'bool')
        self.assertEqual(condition.data['binding']['cpp'], 'h.rule_light_origin_has_holy({arg0})')
        self.assertEqual(condition.children[0].type, 'origin')
        self.assertEqual(condition.children[0].data['key'], 'event::origin')
        self.assertEqual(len(outer['else']), 1)
        names = lambda body: list(call_names(body))
        self.assertIn('gd_core/CoreItem.gd::rollChance2', names(yes))
        self.assertNotIn('gd_core/CoreItem.gd::rollChance', names(yes))
        self.assertIn('gd_core/CoreItem.gd::rollChance', names(outer['else']))
        for branch in (yes, outer['else']):
            self.assertIn('gd_core/CoreItem.gd::giveRegeneration', names(branch))
            self.assertIn('gd_core/CoreItem.gd::miniActivate', names(branch))
        cpp = T.CppEmitter(compiler.contract).method(ir)
        self.assertEqual(cpp.count('h.rule_event_origin('), 1)
        self.assertEqual(cpp.count('h.rule_light_origin_has_holy('), 1)
        self.assertIn('else {', cpp)
        self.assertEqual(F.serialize(self.program.method(OWNER, 'onItemActivated')[1]), original)
        self.assertIsNotNone(compiler.required_entries[OWNER]['hasType'])
        self.assertEqual(len(compiler.lowered_light_origin_conditions), 1)

    def test_registered_callback_and_external_nullable_event_compile_independently(self):
        compiler = self.compiler()
        callback = compiler.callback(OWNER, 'onItemActivated', ['event'], '$test.activated')
        external = compiler.entry(OWNER, 'onItemActivated_external')
        self.assertEqual(callback['payload'], ['event'])
        self.assertEqual(external['params'][0]['type'], 'event')
        self.assertNotEqual(callback['cpp_name'], external['cpp_name'])
        # Both contexts contain the SAME real condition and else,without a
        # special activated-only type fact or a fabricated nonnull parameter.
        external_cpp = T.CppEmitter(compiler.contract).method(external)
        self.assertIn('h.rule_light_origin_has_holy', external_cpp)
        self.assertIn('else {', external_cpp)
        self.assertNotIn('assume_guard', external_cpp)
        audit = next(iter(compiler.lowered_light_origin_conditions.values()))
        self.assertEqual(audit['external_null_semantics'], 'false condition;original else executes')
        self.assertFalse(audit['raw_origin_method_bound'])
        program, leaf = self.probe('func run(item):\n\titem.onItemActivated(null)\n')
        c = self.compiler(program=program)
        ir = c.compile(leaf, leaf, 'run', ['item'])
        cpp = T.CppEmitter(c.contract).method(ir)
        self.assertIn('h.rule_external_on_item_activated', cpp)
        self.assertIn('no_event', cpp)

    def test_null_stack_character_projection_and_live_item_dispatch_are_source_scoped(self):
        # This audits the C++ body,not a Python arithmetic mirror or a claim
        # that any C++ execution has occurred. Root runs the actual component.
        text = (HERE / 'light_origin_condition_atoms.inc').read_text(encoding='utf8')
        self.assertIn('value.kind!=events::OriginKind::entity', text)
        self.assertIn('value.entity==no_entity', text)
        self.assertIn('value.entity<EntityId{2})return false;', text)
        self.assertIn('return rule_has_type(value.entity,I64{22});', text)
        self.assertNotIn('s.meta(', text)
        self.assertNotIn('numeric::truth', text)
        self.assertEqual(self.fragment[KEY]['consumer']['nonitem_result'], False)
        self.assertNotIn('origin::hasType', self.contract.get('calls', {}))

    def test_default_off_does_not_create_a_generic_origin_method(self):
        for mode in ('absent', 'disabled'):
            contract = copy.deepcopy(self.contract)
            if mode == 'absent': contract.pop(KEY)
            else: contract[KEY]['enabled'] = False
            compiler = self.compiler(contract)
            with self.subTest(mode=mode), self.assertRaises(T.Unsupported):
                compiler.compile(OWNER, OWNER, 'onItemActivated', ['event'])
            self.assertFalse(compiler.lowered_light_origin_conditions)
        for body in ('return event.origin.hasType(CoreConst.Type.Holy)',
                     'if event.origin.hasType(CoreConst.Type.Holy):\n\t\tpass',
                     'return event.origin.hasType(CoreConst.Type.Holy) == true',
                     'return event.origin.canActivate()'):
            program, leaf = self.probe('func run(event):\n\t' + body + '\n')
            with self.subTest(body=body), self.assertRaises(T.Unsupported):
                self.compiler(program=program).compile(leaf, leaf, 'run', ['event'])

    def test_exact_method_path_argument_and_complete_source_identity_are_required(self):
        for field, value in [('owner', '*'), ('method', '*'), ('lowering_path', '$.body[1]'),
                ('condition_ast_path', '$.body[0]'), ('argument_symbol', 'CoreConst.Type.Dark'),
                ('argument_i64', 0), ('projection', 'raw_result'), ('nonitem_result', True)]:
            contract = copy.deepcopy(self.contract); contract[KEY]['consumer'][field] = value
            with self.subTest(field=field), self.assertRaises(T.Unsupported): self.compiler(contract)
        for field in ('reference_dll_sha256', 'recipe_sha256', 'parser_effective_sha256', 'condition_ast_sha256'):
            contract = copy.deepcopy(self.contract); contract[KEY][field] = '0' * 64
            with self.subTest(field=field), self.assertRaises(T.Unsupported): self.compiler(contract)
        for field in ('effective_source_sha256', 'method_ast_sha256'):
            contract = copy.deepcopy(self.contract)
            contract[KEY]['source_methods'][OWNER + '::onItemActivated'][field] = '0' * 64
            with self.subTest(source=field), self.assertRaises(T.Unsupported): self.compiler(contract)

    def test_cpp_origin_domain_enum_and_virtual_table_proof_drift_reject(self):
        for mode in ('cpp', 'runtime', 'missing_cpp', 'duplicate_cpp', 'origin_mutable',
                'origin_type', 'table', 'enum', 'missing_character', 'source_proof', 'domain'):
            contract = copy.deepcopy(self.contract); policy = contract[KEY]
            if mode == 'cpp': policy['frozen_cpp'][0]['sha256'] = '0' * 64
            if mode == 'runtime': policy['runtime_cpp'][-1]['sha256'] = '0' * 64
            if mode == 'missing_cpp': policy['frozen_cpp'].pop()
            if mode == 'duplicate_cpp': policy['frozen_cpp'].append(copy.deepcopy(policy['frozen_cpp'][0]))
            if mode == 'origin_mutable': contract['attributes']['event::origin']['readonly'] = False
            if mode == 'origin_type': contract['views']['origin']['cpp'] = 'EntityId'
            if mode == 'table': contract['entry_points']['hasType']['args'] = ['f64']
            if mode == 'enum': policy['enum_source']['enum_ast_sha256'] = '0' * 64
            if mode == 'missing_character': policy['character_missing_method']['method'] = 'other'
            if mode == 'source_proof': policy['source_methods'].pop('gd_core/CoreItem.gd::hasType')
            if mode == 'domain': policy['execution_domain'] = 'generic_origin_objects'
            with self.subTest(mode=mode), self.assertRaises(T.Unsupported): self.compiler(contract)

    def test_receiver_shadow_phase_and_changed_condition_remain_rejected(self):
        compiler = self.compiler()
        node = self.program.method(OWNER, 'onItemActivated')[1].body[0].branches[0][0]
        for mode in ('local_class', 'field_class', 'wrong_event_type', 'phase', 'changed_ast'):
            lowerer = C.SessionLowerer(compiler, OWNER, OWNER); lowerer.current_method = 'onItemActivated'
            lowerer.locals['event'] = 'event'
            expr = node
            if mode == 'local_class': lowerer.locals['CoreConst'] = 'item'
            if mode == 'field_class': lowerer.fields = dict(lowerer.fields, CoreConst=('unproven', None))
            if mode == 'wrong_event_type': lowerer.locals['event'] = 'i64'
            if mode == 'phase': lowerer.phase = 'init_fields'
            if mode == 'changed_ast':
                expr = copy.deepcopy(node); expr.args[0].attr = 'Dark'
            with self.subTest(mode=mode), self.assertRaises(T.Unsupported):
                compiler.lower_light_origin_condition(lowerer, expr, PATH)
        lowerer = C.SessionLowerer(compiler, OWNER, OWNER); lowerer.current_method = 'onItemActivated'
        lowerer.locals['event'] = 'event'
        self.assertIsNone(compiler.lower_light_origin_condition(lowerer, node, '$.body[0].return'))
        lowerer.leaf = 'unproven_derived_leaf'
        self.assertIsNone(compiler.lower_light_origin_condition(lowerer, node, PATH))


if __name__ == '__main__': unittest.main()
