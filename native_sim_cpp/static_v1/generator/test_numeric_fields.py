"""Opt-in Int/Float field IR/layout components; no native compiler/DLL/battle.

The existing numeric_value C++ matrix is reused, not duplicated here. Real
Source probes below lower only the indicated expressions/writers and retain
all unrelated full-item blockers.
"""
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


def ast_sha(value):
    return F.sha(json.dumps(F.serialize(value), sort_keys=True, separators=(',', ':')).encode())


def test_policy(program, owner, name):
    """Synthetic unit-test policy only; never changes the real Source policy."""
    decl = next(v for v in program.classes[owner].decl.vars if v.name == name)
    writers = {}
    for fn in program.classes[owner].decl.funcs:
        writes = [ast_sha(n) for n, _, _ in F.walk(fn.body) if type(n).__name__ == 'AssignStmt' and
                  type(n.target).__name__ == 'IdentExpr' and n.target.name == name]
        if writes:
            writers[owner + '::' + fn.name] = {'method_ast_sha256': ast_sha(fn), 'writes': writes}
    return {'numeric_evolution': {'enabled': True, 'domain': 'source_unannotated_int_float_fields',
        'same_cpp_host_joins': True, 'fields': {owner + '::' + name: {
            'effective_source_sha256': F.sha(program.sources[owner].encode()),
            'field_ast_sha256': ast_sha(decl), 'writers': writers}}}}


def local_policy(program, owner, method, name):
    """Synthetic Source-local certificate for rejecting type-unsafe writers."""
    fn = program.method(owner, method)[1]
    decl = next(n for n, _, _ in F.walk(fn.body) if type(n).__name__ == 'VarStmt' and n.name == name)
    writers = [ast_sha(n) for n, _, _ in F.walk(fn.body) if type(n).__name__ == 'AssignStmt' and
               type(n.target).__name__ == 'IdentExpr' and n.target.name == name]
    return {'numeric_evolution': {'enabled': True, 'domain': 'source_unannotated_int_float_fields',
        'same_cpp_host_joins': True, 'fields': {}, 'locals': {owner + '::' + method + '::' + name: {
            'initial_type': 'i64', 'effective_source_sha256': F.sha(program.sources[owner].encode()),
            'method_ast_sha256': ast_sha(fn), 'declaration_ast_sha256': ast_sha(decl), 'writers': writers}}}}


class NumericFieldsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program = F.load_program()
        cls.contract = json.loads((Path(__file__).parent / 'numeric_fields_contract.json').read_bytes())
        cls.keys = list(cls.contract['numeric_evolution']['fields'])

    def synthetic(self, body, declaration='var counter=0\n'):
        owner = 'gd_core_items/Leaf.gd'
        program = F.Program(self.program.parser, {owner: 'extends Reference\n' + declaration + body}, {})
        contract = test_policy(program, owner, 'counter')
        contract['fields'] = {owner + '::counter': {'type': T.EVOLVING_NUMERIC, 'cpp': 'h.counter'}}
        contract['entries'] = {owner + '::run': {'args': [], 'result': 'void'}}
        return program, owner, contract

    def lower(self, body, args=(), result='void', declaration='var counter=0\n'):
        program, owner, contract = self.synthetic(body, declaration)
        contract['entries'] = {owner + '::run': {'args': list(args), 'result': result}}
        ir = T.Lowerer(program, owner, contract).lower('run')
        return contract, ir, T.CppEmitter(contract).method(ir)

    def test_default_off_preserves_old_scalar_path(self):
        p, owner, contract = self.synthetic('func run():\n\tcounter += 0.5\n')
        old = copy.deepcopy(contract)
        old.pop('numeric_evolution')
        old['fields'][owner + '::counter']['type'] = 'i64'
        with self.assertRaisesRegex(T.Unsupported, 'compound assignment would change'):
            T.Lowerer(p, owner, old).lower('run')
        with self.assertRaisesRegex(T.Unsupported, 'opt-in'):
            T.cpp_type({}, T.EVOLVING_NUMERIC)
        self.assertEqual(T.field_candidates(p, contract={})[0]['inferred_type'], 'i64')
        self.assertNotIn(T.EVOLVING_NUMERIC, T.NUMERIC)

    def test_real_three_fields_select_two_tag_storage_without_discharge(self):
        owners = {base for key in self.keys for base in self.program.lineage(key.rsplit('::', 1)[0])}
        candidates = T.field_candidates(self.program, contract=self.contract, owner_scope=owners)
        selected = {row['owner'] + '::' + row['field']: row for row in candidates}
        items = {i: key.rsplit('::', 1)[0] for i, key in enumerate(self.keys)}
        plan = S.plan_layout(self.program, items, self.keys, candidates=candidates, contract=self.contract)
        for key in self.keys:
            self.assertEqual(selected[key]['inferred_type'], T.EVOLVING_NUMERIC)
            self.assertEqual(plan.fields[key].initial_kind, 'Int')
            value = plan.fields[key].initial_value
            self.assertEqual((value.op, value.children[0].type, value.children[0].data), ('number_wrap', 'i64', 0))
        self.assertTrue(plan.unresolved())
        self.assertIn('numeric_value::Value', plan.declarations_cpp())
        self.assertIn('ActiveStorage<', plan.declarations_cpp())
        for leaf in items.values():
            self.assertIn('Value::from_int', plan.initialization_cpp(leaf))

    def test_reset_and_float_write_keep_explicit_tags(self):
        _, ir, cpp = self.lower('func run():\n\tcounter = 0\n\tcounter += 0.5\n\tcounter = 0\n')
        self.assertEqual(ir['body'][0]['value'].op, 'number_wrap')
        self.assertEqual(ir['body'][1]['target'].type, T.EVOLVING_NUMERIC)
        self.assertIsNone(ir['body'][1]['coerce'])
        self.assertEqual(cpp.count('Value::from_int'), 2)
        self.assertIn('Value::from_float(numeric_value::add(', cpp)
        self.assertNotIn('numeric_value::as_float', cpp)

    def test_int_update_and_alias_copy_do_not_eagerly_convert(self):
        _, ir, cpp = self.lower('func run(amount:int):\n\tvar before=counter\n\tcounter += amount\n\treturn before\n', ['i64'], T.EVOLVING_NUMERIC)
        self.assertEqual(ir['body'][0]['value'].type, T.EVOLVING_NUMERIC)
        self.assertIn('numeric_value::Value v_before', cpp)
        self.assertIn('numeric_value::add(', cpp)
        self.assertNotIn('Value::from_float', cpp)
        self.assertNotIn('as_float', cpp)

    def test_annotated_conversion_is_explicit_after_two_tag_expression(self):
        _, _, cpp = self.lower('func run():\n\tvar value:int=counter\n\treturn float(value)\n', result='f64')
        self.assertIn('numeric_value::as_int(', cpp)
        self.assertIn('numeric::as_float(', cpp)

    def test_arithmetic_compare_truth_and_unary_use_active_tag_visitor(self):
        _, _, cpp = self.lower('func run():\n\tif counter > 2:\n\t\tcounter -= 1\n\treturn -counter\n', result=T.EVOLVING_NUMERIC)
        for op in ('gt', 'sub', 'neg'):
            self.assertIn('numeric_value::' + op + '(', cpp)
        _, _, truth = self.lower('func run():\n\treturn bool(counter)\n', result='bool')
        self.assertIn('numeric_value::truth(', truth)

    def test_null_bool_identity_and_unknown_writers_are_rejected(self):
        for rhs in ('null', 'true', 'self', 'unknown()'):
            with self.subTest(rhs=rhs), self.assertRaises(T.Unsupported):
                self.lower('func run():\n\tcounter = ' + rhs + '\n')
        for expression in ('counter + true', 'counter == null', 'counter & 1'):
            with self.subTest(expression=expression), self.assertRaises(T.Unsupported):
                self.lower('func run():\n\treturn ' + expression + '\n', result=T.EVOLVING_NUMERIC)

    def test_source_or_writer_mutation_invalidates_explicit_policy(self):
        p, owner, contract = self.synthetic('func run():\n\tcounter += 0.5\n')
        T.numeric_field_policy(p, contract)
        changed = F.Program(p.parser, {owner: p.sources[owner] + 'func extra():\n\tcounter=null\n'}, {})
        with self.assertRaisesRegex(T.Unsupported, 'identity differs'):
            T.numeric_field_policy(changed, contract)
        contract['numeric_evolution']['fields'][owner + '::counter']['effective_source_sha256'] = F.sha(changed.sources[owner].encode())
        with self.assertRaisesRegex(T.Unsupported, 'writer set'):
            T.numeric_field_policy(changed, contract)
        with self.assertRaisesRegex(T.Unsupported, 'writer set'):
            T.Lowerer(changed, owner, contract).lower('run')

    def test_unannotated_explicit_initial_value_is_required(self):
        for declaration in ('var counter\n', 'var counter=true\n', 'var counter:int=0\n'):
            p, _, contract = self.synthetic('func run():\n\tpass\n', declaration)
            with self.subTest(declaration=declaration), self.assertRaisesRegex(T.Unsupported, 'unannotated explicit'):
                T.numeric_field_policy(p, contract)

    def test_host_join_requires_full_unique_same_semantics(self):
        contract = self.contract
        rows = [{'args': [tag], 'cpp': 'h.use({arg0})', 'result': 'event', 'emits_signals': ['used'],
                 'dispatches': ['character']} for tag in ('i64', 'f64')]
        joined = T.join_numeric_bindings(contract, rows, [T.EVOLVING_NUMERIC], 'test')
        self.assertIn('numeric_value::visit', joined['cpp'])
        self.assertEqual(joined['result'], 'event')
        for bad in (rows[:1], rows + [rows[0]]):
            with self.assertRaisesRegex(T.Unsupported, 'complete unique'):
                T.join_numeric_bindings(contract, bad, [T.EVOLVING_NUMERIC], 'test')
        for attribute, value in [('result', 'void'), ('dispatches', []), ('emits_signals', []), ('cpp', 'h.other({arg0})')]:
            bad = copy.deepcopy(rows); bad[1][attribute] = value
            with self.subTest(attribute=attribute), self.assertRaisesRegex(T.Unsupported, 'identical'):
                T.join_numeric_bindings(contract, bad, [T.EVOLVING_NUMERIC], 'test')
        with self.assertRaisesRegex(T.Unsupported, 'Null'):
            T.join_numeric_bindings(contract, rows, [T.EVOLVING_NUMERIC, None], 'test')
        self.assertIsNone(T.join_numeric_bindings({}, rows, [T.EVOLVING_NUMERIC], 'test'))

    def test_host_join_visits_pre_evaluated_arguments(self):
        p, owner, contract = self.synthetic('func run():\n\tconsume(counter)\n')
        contract['calls'] = {'builtin::consume': [
            {'args': [tag], 'cpp': 'h.use({arg0})', 'result': 'void', 'emits_signals': []} for tag in ('i64', 'f64')]}
        ir = T.Lowerer(p, owner, contract).lower('run')
        cpp = T.CppEmitter(contract).method(ir)
        self.assertIn('numeric_value::visit', cpp)
        self.assertEqual(cpp.count('h.counter'), 1)
        self.assertEqual(ir['body'][0]['value'].data['binding']['numeric_join'], [0])

    def test_two_joined_arguments_require_all_four_tag_combinations(self):
        rows = [{'args': [a, b], 'cpp': 'h.use({arg0}, {arg1})', 'result': 'void',
                 'emits_signals': []} for a in ('i64', 'f64') for b in ('i64', 'f64')]
        types = [T.EVOLVING_NUMERIC, T.EVOLVING_NUMERIC]
        joined = T.join_numeric_bindings(self.contract, rows, types, 'two')
        self.assertEqual(joined['numeric_join'], [0, 1])
        self.assertEqual(joined['cpp'].count('numeric_value::visit'), 2)
        for removed in range(4):
            with self.subTest(removed=removed), self.assertRaisesRegex(T.Unsupported, 'complete unique'):
                T.join_numeric_bindings(self.contract, rows[:removed] + rows[removed + 1:], types, 'two')

    def test_leaf_compiler_uses_the_same_complete_host_join(self):
        p, owner, contract = self.synthetic('func run():\n\tconsume(counter)\n')
        contract['calls'] = {'builtin::consume': [
            {'args': [tag], 'cpp': 'h.use({arg0})', 'result': 'void', 'emits_signals': [],
             'dispatches': []} for tag in ('i64', 'f64')]}
        compiler = C.Compiler(p, contract)
        selected = compiler.select_binding('builtin::consume', [T.EVOLVING_NUMERIC])
        self.assertEqual(selected['numeric_join'], [0])
        call = next(n for n, _, _ in F.walk(p.method(owner, 'run')[1].body) if type(n).__name__ == 'CallExpr')
        values, bound = compiler.bound_arguments(T.Lowerer(p, owner, contract), 'builtin::consume', call.args, '$call')
        self.assertEqual(values[0].type, T.EVOLVING_NUMERIC)
        self.assertEqual(bound['numeric_join'], [0])
        bad = copy.deepcopy(contract)
        bad['calls']['builtin::consume'] = bad['calls']['builtin::consume'][:1]
        with self.assertRaisesRegex(T.Unsupported, 'complete unique'):
            C.Compiler(p, bad).select_binding('builtin::consume', [T.EVOLVING_NUMERIC])

    def test_real_armored_bonus_block_writer_and_read(self):
        owner = 'gd_core_items/Exclusive/ArmoredWisdomPuppy.gd'
        key = owner + '::bonusBlock'
        contract = copy.deepcopy(self.contract)
        contract['fields'] = {key: {'type': T.EVOLVING_NUMERIC, 'cpp': 'h.bonus_block'},
            owner + '::cold': {'type': 'i64', 'cpp': 'h.cold'}}
        contract['calls'] = {}
        for name, args, result in [('getBlock', [], 'i64'), ('giveBlock', ['i64'], 'event'),
                                    ('cleanseCold', ['i64'], 'i64'), ('activate', [], 'event')]:
            actual = self.program.method(owner, name)[0] + '::' + name
            rows = [{'args': args, 'result': result, 'cpp': 'h.' + name + '(' + ','.join('{arg' + str(i) + '}' for i in range(len(args))) + ')', 'emits_signals': []}]
            if name == 'giveBlock':
                rows.append(dict(rows[0], args=['f64']))
            contract['calls'][actual] = rows
        contract['param_pos'] = 'h.p({index})'
        ir = T.Lowerer(self.program, owner, contract).lower('doCooldownEffect')
        cpp = T.CppEmitter(contract).method(ir)
        self.assertIn('numeric_value::visit', cpp)
        self.assertIn('Value::from_float(numeric_value::add(', cpp)

    def test_real_armored_leaf_compiler_method_and_ready_proof(self):
        contract = json.loads((Path(__file__).parent / 'host_contract.json').read_bytes())
        contract['numeric_evolution'] = copy.deepcopy(self.contract['numeric_evolution'])
        owner = 'gd_core_items/Exclusive/ArmoredWisdomPuppy.gd'
        compiler = C.Compiler(self.program, contract)
        compiler.compile(owner, owner, 'doCooldownEffect', [], 'void')
        compiler.entry(owner, '_readyInit')
        compiler.finalize_scalars(owner)
        field = compiler.scalar_plans[owner].fields[owner + '::bonusBlock']
        self.assertEqual((field.type, field.initial_kind), (T.EVOLVING_NUMERIC, 'Int'))
        self.assertTrue(compiler.scalar_proofs[owner])

    def test_real_bismuth_numeric_prefix_does_not_open_while_or_map(self):
        owner = 'gd_core_items/Exclusive/BismuthCube.gd'
        contract = copy.deepcopy(self.contract)
        contract['fields'] = {owner + '::buffCounter': {'type': T.EVOLVING_NUMERIC, 'cpp': 'h.counter'},
            owner + '::buffsNeeded': {'type': 'f64', 'cpp': 'h.needed'}}
        lowerer = T.Lowerer(self.program, owner, contract)
        lowerer.locals = {'amount': 'i64', 'event': 'event'}
        fn = self.program.method(owner, 'onBuffsChanged')[1]
        nodes = [n for n, _, _ in F.walk(fn.body) if type(n).__name__ == 'AssignStmt' and
                 type(n.target).__name__ == 'IdentExpr' and n.target.name == 'buffCounter']
        ir = lowerer.statements(nodes, '$numeric_prefix')
        cpp = '\n'.join(T.CppEmitter(contract).statements(ir, '    '))
        self.assertIn('numeric_value::add(', cpp)
        self.assertIn('Value::from_float(numeric_value::sub(', cpp)
        loop = next(n for n, _, _ in F.walk(fn.body) if type(n).__name__ == 'WhileStmt')
        with self.assertRaisesRegex(T.Unsupported, 'WhileStmt'):
            lowerer.statements([loop], '$actual_while')

    def test_real_pine_update_uses_float_min_and_tagged_accumulator(self):
        owner = 'gd_core_items/Exclusive/PineProtector.gd'
        contract = copy.deepcopy(self.contract)
        contract['fields'] = {owner + '::damblockIncrease': {'type': T.EVOLVING_NUMERIC, 'cpp': 'h.increase'},
            owner + '::maxblock': {'type': 'f64', 'cpp': 'h.maximum'}, owner + '::damblock2': {'type': 'f64', 'cpp': 'h.step'}}
        heal_key = self.program.method(owner, 'heal')[0] + '::heal'
        contract['calls'] = {'builtin::min': {'args': ['f64', 'f64'], 'result': 'f64', 'cpp': 'numeric::min({arg0}, {arg1})'},
                             heal_key: {'args': [], 'result': 'event', 'cpp': 'h.heal()', 'emits_signals': []}}
        contract['entries'] = {owner + '::onItemActivated': {'args': ['event'], 'result': 'void'}}
        ir = T.Lowerer(self.program, owner, contract).lower('onItemActivated')
        cpp = T.CppEmitter(contract).method(ir)
        self.assertIn('numeric::min(', cpp)
        self.assertIn('numeric_value::sub(', cpp)
        self.assertIn('Value::from_float(numeric_value::add(', cpp)

    def test_source_bound_local_join_keeps_int_initial_and_conditional_float_write(self):
        owner = 'gd_core_items/TestLocal.gd'
        text = 'extends Reference\nfunc run(flag:bool):\n\tvar total=0\n\tif flag:\n\t\ttotal+=0.5\n\treturn total\n'
        program = F.Program(self.program.parser, {owner: text}, {})
        contract = local_policy(program, owner, 'run', 'total')
        contract['entries'] = {owner + '::run': {'args': ['bool'], 'result': T.EVOLVING_NUMERIC}}
        ir = T.Lowerer(program, owner, contract).lower('run')
        self.assertEqual((ir['body'][0]['value'].op, ir['body'][0]['value'].children[0].type), ('number_wrap', 'i64'))
        branch = ir['body'][1]
        self.assertEqual(branch['else'], []) # False path preserves the initial Int;no Float work.
        self.assertEqual(branch['branches'][0][1][0]['target'].type, T.EVOLVING_NUMERIC)
        cpp = T.CppEmitter(contract).method(ir)
        self.assertIn('numeric_value::Value v_total', cpp)
        self.assertLess(cpp.index('Value::from_int'), cpp.index('if ('))
        self.assertLess(cpp.index('if ('), cpp.index('Value::from_float'))
        self.assertNotIn('F64 v_total', cpp)
        no_policy = copy.deepcopy(contract);no_policy['numeric_evolution'].pop('locals')
        with self.assertRaisesRegex(T.Unsupported, 'compound assignment would change'):
            T.Lowerer(program, owner, no_policy).lower('run')

    def test_local_policy_rejects_bool_null_unknown_writes_and_changed_source(self):
        owner = 'gd_core_items/TestLocal.gd'
        for rhs in ('true', 'null', 'unknown()'):
            text = 'extends Reference\nfunc run(flag:bool):\n\tvar total=0\n\tif flag:\n\t\ttotal=' + rhs + '\n'
            program = F.Program(self.program.parser, {owner: text}, {})
            contract = local_policy(program, owner, 'run', 'total')
            contract['entries'] = {owner + '::run': {'args': ['bool'], 'result': 'void'}}
            with self.subTest(rhs=rhs), self.assertRaises(T.Unsupported):
                T.Lowerer(program, owner, contract).lower('run')
        real = copy.deepcopy(self.contract)
        key = 'gd_core_items/ProtectivePurse.gd::onCombatStart::totalBlock'
        self.assertEqual(T.numeric_local_policy(self.program, real, 'gd_core_items/ProtectivePurse.gd', 'onCombatStart')['totalBlock']['initial_type'], 'i64')
        real['numeric_evolution']['locals'][key]['writers'] = []
        with self.assertRaisesRegex(T.Unsupported, 'writer identity differs'):
            T.numeric_local_policy(self.program, real, 'gd_core_items/ProtectivePurse.gd', 'onCombatStart')
        self.assertEqual(T.numeric_local_policy(self.program, self.contract, 'gd_core_items/ProtectivePurse.gd', '_readyInit'), {})

    def test_actual_protective_purse_method_ready_and_both_branch_cpp_tags(self):
        owner = 'gd_core_items/ProtectivePurse.gd'
        contract = json.loads((Path(__file__).parent / 'host_contract.json').read_bytes())
        contract['numeric_evolution'] = copy.deepcopy(self.contract['numeric_evolution'])
        compiler = C.Compiler(self.program, contract)
        ir = compiler.compile(owner, owner, 'onCombatStart', [], 'void')
        compiler.entry(owner, '_readyInit')
        compiler.finalize_scalars(owner)
        declaration = next(stmt for stmt in ir['body'] if stmt['op'] == 'let' and stmt['name'] == 'totalBlock')
        self.assertEqual(declaration['value'].op, 'number_wrap')
        self.assertEqual(declaration['value'].children[0].type, 'i64')
        branch = next(stmt for stmt in ir['body'] if stmt['op'] == 'if')
        update = branch['branches'][0][1][0]
        self.assertEqual((update['op'], update['target'].type, update['value'].type), ('compound_assign', T.EVOLVING_NUMERIC, 'f64'))
        self.assertEqual(branch['else'], [])
        give = next(stmt['value'] for stmt in ir['body'] if stmt['op'] == 'eval' and
                    stmt['value'].op == 'call' and stmt['value'].data['key'].endswith('::giveBlock'))
        self.assertEqual(give.data['binding']['numeric_join'], [0])
        cpp = T.CppEmitter(compiler.contract).method(ir)
        self.assertIn('numeric_value::Value v_totalBlock', cpp)
        self.assertLess(cpp.index('Value::from_int'), cpp.index('if ('))
        self.assertLess(cpp.index('if ('), cpp.index('Value::from_float'))
        self.assertLess(cpp.index('Value::from_float'), cpp.index('numeric_value::visit'))
        self.assertNotIn('F64 v_totalBlock', cpp)


if __name__ == '__main__':
    unittest.main()
