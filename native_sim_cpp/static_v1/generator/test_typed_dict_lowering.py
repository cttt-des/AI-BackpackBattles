"""Sealed Dict AST/IR/layout components only; no native build or battle.

The 3182-check typed_dicts library component is reused. These tests exercise
compiler transport/order rather than mirroring its storage algorithms.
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


def digest(node):
    return F.sha(json.dumps(F.serialize(node), sort_keys=True, separators=(',', ':')).encode())


def synthetic_policy(program, owner, family):
    decl = next(v for v in program.classes[owner].decl.vars if v.name == 'mapping')
    writers = {}
    for fn in program.classes[owner].decl.funcs:
        assignments = []
        for node, _, _ in F.walk(fn.body):
            if type(node).__name__ != 'AssignStmt':
                continue
            target = node.target.recv if type(node.target).__name__ == 'IndexExpr' else node.target
            if F.symbol_path(target) in ('mapping', 'self.mapping'):
                assignments.append(digest(node))
        if assignments:
            writers[owner + '::' + fn.name] = {'method_ast_sha256': digest(fn), 'writes': assignments}
    return {'enabled': True, 'domain': 'source_item_item_and_i64_f64', 'fields': {owner + '::mapping': {
        'family': family, 'effective_source_sha256': F.sha(program.sources[owner].encode()),
        'field_ast_sha256': digest(decl), 'writers': writers}}}


def merged_contract():
    root = Path(__file__).parent
    result = json.loads((root / 'host_contract.json').read_bytes())
    runtime = json.loads((root / 'dict_atoms_contract.json').read_bytes())
    policy = json.loads((root / 'typed_dicts_contract.json').read_bytes())
    for name in ('views', 'attributes', 'attribute_source_bindings'):
        result.setdefault(name, {}).update(runtime.get(name, {}))
    result['typed_dicts'] = policy['typed_dicts']
    result.setdefault('source_bindings', {}).update(policy['dependency_source_bindings'])
    return result


class TypedDictLoweringTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program = F.load_program()
        cls.policy = json.loads((Path(__file__).parent / 'typed_dicts_contract.json').read_bytes())

    def synthetic(self, body, family='float_dict', args=(), result='void', extra=None):
        owner = 'gd_core_items/Leaf.gd'
        p = F.Program(self.program.parser, {owner: 'extends Reference\nvar mapping:Dictionary\n' + body}, {})
        contract = {'typed_dicts': synthetic_policy(p, owner, family),
            'typed_arrays': {'enabled': True}, 'fields': {owner + '::mapping': {'type': family, 'cpp': 'h.mapping'}},
            'entries': {owner + '::run': {'args': list(args), 'result': result}}}
        if extra:
            contract.update(extra)
        return p, owner, contract

    def lower(self, body, **kwargs):
        p, owner, contract = self.synthetic(body, **kwargs)
        ir = T.Lowerer(p, owner, contract).lower('run')
        return p, contract, ir, T.CppEmitter(contract).method(ir)

    def test_default_off_and_unknown_dictionary_fields_stay_closed(self):
        p, owner, contract = self.synthetic('func run():\n\tmapping[101]=0.0\n')
        contract.pop('typed_dicts')
        with self.assertRaises(T.Unsupported):
            T.Lowerer(p, owner, contract).lower('run')
        with self.assertRaises(T.Unsupported):
            S.plan_layout(p, {1: owner}, [owner + '::mapping'], contract={})
        with self.assertRaises(T.Unsupported):
            T.cpp_type({}, 'float_dict')

    def test_exact_real_field_is_fresh_empty_once_not_seven_zeros(self):
        owner = 'gd_core_items/Exclusive/AmuletofAgility.gd'
        key = owner + '::usedStacks'
        contract = self.policy
        candidates = T.field_candidates(self.program, contract=contract, owner_scope=self.program.lineage(owner))
        plan = S.plan_layout(self.program, {6: owner}, [key], candidates=candidates, contract=contract)
        field = plan.fields[key]
        self.assertEqual((field.type, field.initial_kind, field.initial_value.op), ('float_dict', 'Dict', 'dict_empty'))
        cpp = plan.initialization_cpp(owner)
        self.assertEqual(cpp.count('rule_float_dict_empty'), 1)
        self.assertNotIn('rule_dict_set', cpp)
        self.assertNotIn('F64{0', cpp)
        self.assertTrue(plan.unresolved()) # no fabricated reachable-body/lifecycle proof
        self.assertIn('dicts::FloatDict', plan.declarations_cpp())

    def test_empty_literal_requires_expected_family_and_ref_assignment_aliases(self):
        _, _, ir, cpp = self.lower('func run():\n\tmapping={}\n\tvar alias=mapping\n\tmapping=alias\n')
        self.assertEqual(ir['body'][0]['value'].op, 'dict_empty')
        self.assertEqual(ir['body'][1]['value'].op, 'field')
        self.assertEqual(cpp.count('rule_float_dict_empty'), 1)
        self.assertIn('dicts::FloatDict v_alias', cpp)
        for text in ('func run():\n\tvar arbitrary={}\n', 'func run():\n\tmapping={1:0.0}\n'):
            with self.subTest(text=text), self.assertRaises(T.Unsupported):
                self.lower(text)

    def test_missing_item_lookup_is_typed_null_and_float_lookup_is_checked_host(self):
        _, _, _, item = self.lower('func run(key):\n\treturn mapping[key]\n', family='item_dict', args=['item'], result='item')
        _, _, _, floating = self.lower('func run(key:int):\n\treturn mapping[key]\n', args=['i64'], result='f64')
        self.assertIn('const EntityId', item)
        self.assertIn('const F64', floating)
        self.assertIn('h.rule_dict_lookup', item)
        self.assertIn('h.rule_dict_lookup', floating)
        self.assertNotIn('F64{0', floating) # missing must not be rewritten to zero

    def test_item_null_key_value_and_default_preserve_the_identity_domain(self):
        _, _, _, cpp = self.lower('func run():\n\tmapping[null]=null\n\treturn mapping.get(null,self)\n', family='item_dict', result='item')
        self.assertIn('no_entity', cpp)
        self.assertIn('h.rule_dict_set', cpp)
        self.assertIn('h.rule_dict_get_or', cpp)

    def test_exact_key_value_and_default_tags_do_not_coerce(self):
        for text in ('func run():\n\tmapping[true]=0.0\n', 'func run():\n\tmapping[1.0]=0.0\n',
                     'func run():\n\tmapping[1]=0\n', 'func run():\n\tmapping[1]=null\n',
                     'func run():\n\tmapping.get(1,0)\n', 'func run():\n\tmapping.get(1,null)\n'):
            with self.subTest(text=text), self.assertRaises(T.Unsupported):
                self.lower(text)
        with self.assertRaises(T.Unsupported):
            self.lower('func run():\n\tmapping[self]=1\n', family='item_dict')

    def test_contains_in_and_get_default_use_only_fixed_families(self):
        _, _, _, cpp = self.lower('func run(key:int):\n\tif key in mapping:\n\t\treturn mapping.get(key,0.0)\n\treturn 1.0\n', args=['i64'], result='f64')
        self.assertIn('h.rule_dict_contains', cpp)
        self.assertIn('h.rule_dict_get_or', cpp)
        with self.assertRaises(T.Unsupported):
            self.lower('func run():\n\treturn true in mapping\n', result='bool')

    def test_compound_write_rejects_calls_but_plain_set_keeps_source_order(self):
        effects = {'calls': {'builtin::rhs': {'args': [], 'result': 'f64', 'cpp': 'h.change_same_dict()'}}}
        with self.assertRaisesRegex(T.Unsupported, 'pure numeric/local/direct scalar'):
            self.lower('func run(key:int):\n\tmapping[key]+=rhs()\n', args=['i64'], extra=effects)
        # Even a call labelled readonly is not a direct scalar-expression proof.
        readonly = copy.deepcopy(effects)
        readonly['calls']['builtin::rhs']['ready_effect'] = 'readonly_no_dispatch'
        with self.assertRaisesRegex(T.Unsupported, 'pure numeric/local/direct scalar'):
            self.lower('func run(key:int):\n\tmapping[key]-=rhs()\n', args=['i64'], extra=readonly)
        for expression in ('rhs()*2.0', 'mapping.get(key)'):
            with self.subTest(expression=expression), self.assertRaisesRegex(T.Unsupported, 'pure numeric/local/direct scalar'):
                self.lower('func run(key:int):\n\tmapping[key]+=' + expression + '\n', args=['i64'], extra=effects)
        _, _, ir, cpp = self.lower('func run(key:int):\n\tmapping[key]=rhs()\n', args=['i64'], extra=effects)
        write = ir['body'][0]['value']
        self.assertEqual((write.op, write.data['operator']), ('dict_write', None))
        self.assertLess(cpp.index('h.mapping'), cpp.index('h.change_same_dict()'))
        self.assertLess(cpp.index('h.change_same_dict()'), cpp.index('h.rule_dict_set'))
        self.assertNotIn('h.rule_dict_lookup', cpp)
        self.assertEqual(cpp.count('h.mapping'), 1)
        self.assertNotIn('auto&', cpp)
        self.assertTrue(T.Lowerer(self.program, next(iter(self.program.classes)), {}).mutation_effects(write)['unknown'])

    def test_subtract_int_keeps_current_float_value_without_early_int_coercion(self):
        _, _, _, cpp = self.lower('func run(key:int,amount:int):\n\tmapping[key]-=amount\n', args=['i64', 'i64'])
        self.assertIn('const F64', cpp)
        self.assertIn('numeric::sub(', cpp)
        self.assertNotIn('as_int', cpp)
        with self.assertRaises(T.Unsupported):
            self.lower('func run():\n\tmapping[1]*=2.0\n')

    def test_no_array_index_writes_general_dict_equality_truth_or_raw_returns(self):
        for text in ('func run():\n\treturn mapping\n', 'func run():\n\tif mapping:\n\t\tpass\n',
                     'func run():\n\treturn mapping==mapping\n', 'func run():\n\tmapping.unknown()\n'):
            with self.subTest(text=text), self.assertRaises(T.Unsupported):
                self.lower(text, result='float_dict' if 'return mapping\n' in text else 'void')
        with self.assertRaises(T.Unsupported):
            self.lower('func run(array):\n\tarray[0]=1\n', args=['i64_array'])

    def test_keys_and_foreach_take_fresh_snapshot_then_captured_array_iteration(self):
        _, _, _, cpp = self.lower('func run():\n\tvar snapshot=mapping.keys()\n\tfor key in mapping:\n\t\tmapping.erase(key)\n')
        self.assertEqual(cpp.count('h.rule_dict_keys'), 2)
        self.assertIn('h.rule_array_capture', cpp)
        self.assertIn('captured_at_assume_in_range', cpp)
        self.assertIn('h.rule_dict_erase', cpp)

    def test_null_ref_and_empty_ref_are_distinct_constructions(self):
        _, _, ir, cpp = self.lower('func run():\n\tmapping=null\n\tmapping={}\n')
        self.assertEqual([s['value'].op for s in ir['body']], ['dict_null', 'dict_empty'])
        self.assertEqual(cpp.count('rule_float_dict_empty'), 1)

    def test_expected_empty_host_argument_is_unique_and_pre_evaluated(self):
        p, owner, contract = self.synthetic('func run():\n\tconsume({})\n')
        contract['calls'] = {'builtin::consume': {'args': ['float_dict'], 'result': 'void', 'cpp': 'h.consume({arg0})'}}
        compiler_contract = copy.deepcopy(contract)
        compiler_contract.pop('typed_arrays') # unrelated synthetic feature lacks its real Source certificate
        compiler = C.Compiler(p, compiler_contract)
        call = p.method(owner, 'run')[1].body[0].expr
        values, _ = compiler.bound_arguments(T.Lowerer(p, owner, contract), 'builtin::consume', call.args, '$call')
        self.assertEqual((values[0].type, values[0].op), ('float_dict', 'dict_empty'))
        ambiguous = [contract['calls']['builtin::consume'], dict(contract['calls']['builtin::consume'], args=['item_dict'])]
        with self.assertRaisesRegex(T.Unsupported, 'one explicit family'):
            T.bound_value_arguments(T.Lowerer(p, owner, contract), ambiguous, call.args, '$call')

    def test_source_declaration_and_all_index_writers_are_bound(self):
        p, owner, contract = self.synthetic('func run():\n\tmapping[101]=0.0\n')
        T.dict_field_policy(p, contract)
        changed = F.Program(p.parser, {owner: p.sources[owner] + 'func extra():\n\tmapping[101]=true\n'}, {})
        with self.assertRaisesRegex(T.Unsupported, 'identity differs'):
            T.dict_field_policy(changed, contract)
        contract['typed_dicts']['fields'][owner + '::mapping']['effective_source_sha256'] = F.sha(changed.sources[owner].encode())
        with self.assertRaisesRegex(T.Unsupported, 'writer set'):
            T.dict_field_policy(changed, contract)

    def test_real_agility_prepare_loop_writes_float_zero_after_registration(self):
        owner = 'gd_core_items/Exclusive/AmuletofAgility.gd'
        contract = merged_contract()
        compiler = C.Compiler(self.program, contract)
        lowerer = C.SessionLowerer(compiler, owner, owner)
        fn = self.program.method(owner, 'onPrepare')[1]
        self.assertEqual(F.symbol_path(fn.body[0].expr.callee), 'connectToCharacterBuffs')
        self.assertEqual(type(fn.body[1]).__name__, 'ForStmt')
        ir = lowerer.statements([fn.body[1]], '$actual_prepare_loop')
        emit_contract = dict(lowerer.contract, fields={**lowerer.contract.get('fields', {}), **lowerer.used_fields})
        cpp = '\n'.join(T.CppEmitter(emit_contract).statements(ir, '    '))
        self.assertIn('h.rule_dict_set', cpp)
        self.assertIn('F64{0.0}', cpp)
        self.assertNotIn('rule_float_dict_empty', cpp)

    def test_real_agility_handler_branch_retains_refund_order_without_erasing_guard(self):
        owner = 'gd_core_items/Exclusive/AmuletofAgility.gd'
        contract = merged_contract()
        compiler = C.Compiler(self.program, contract)
        lowerer = C.SessionLowerer(compiler, owner, owner)
        lowerer.locals = {'amount': 'i64', 'event': 'event', 'used': 'i64', 'buffType': 'i64', 'toRefund': 'i64'}
        fn = self.program.method(owner, 'onBuffChanged')[1]
        branch = fn.body[0].branches[0][1]
        # The separate Event getter/Bool-used Host atoms are not fabricated by
        # this compiler test. Lower the three actual Dict/refund statements
        # with their Source-derived I64 locals supplied as input.
        statements = [branch[2], branch[3], branch[4].branches[0][1][0]]
        ir = lowerer.statements(statements, '$actual_dict_refund_statements')
        emit_contract = dict(lowerer.contract, fields={**lowerer.contract.get('fields', {}), **lowerer.used_fields})
        cpp = '\n'.join(T.CppEmitter(emit_contract).statements(ir, '    '))
        self.assertEqual(cpp.count('h.rule_dict_set'), 2)
        self.assertIn('numeric::round', cpp)
        self.assertLess(cpp.index('h.rule_dict_set'), cpp.index('numeric::round'))
        # This partial expression probe does NOT remove Source's used condition
        # from the actual callback or certify Event producer coherence.
        self.assertEqual(type(fn.body[0].branches[0][0]).__name__, 'BinExpr')

    def test_event_used_literal_adapter_is_exact_source_bound_and_default_off(self):
        owner = 'gd_core_items/Exclusive/AmuletofAgility.gd'
        source = 'gd_core/CoreEvent.gd'
        method = self.program.method(source, 'getParam')[1]
        policy = {'enabled': True, 'source': source, 'method': 'getParam',
            'effective_source_sha256': F.sha(self.program.sources[source].encode()),
            'method_ast_sha256': digest(method), 'cpp': 'h.rule_event_used_param({recv})'}
        lowerer = T.Lowerer(self.program, owner, {'event_used_param': policy})
        lowerer.locals = {'event': 'event', 'amount': 'i64'}
        condition = self.program.method(owner, 'onBuffChanged')[1].body[0].branches[0][0]
        value = lowerer.expr(condition.right, '$actual_used_condition')
        self.assertEqual((value.type, value.data['source_literal_arguments']), ('bool', ['used', False]))
        self.assertEqual(len(value.children), 1)
        cpp = '\n'.join(T.CppEmitter(lowerer.contract).expr(value, '    ')[0])
        self.assertIn('h.rule_event_used_param', cpp)
        self.assertNotIn('false', cpp) # Host owns absent false; no Null Event projection invented here
        with self.assertRaises(T.Unsupported):
            disabled = T.Lowerer(self.program, owner, {})
            disabled.locals = lowerer.locals
            disabled.expr(condition.right, '$off')
        for args in ('"used",true', '"other",false', '"used",0', '"used"', 'amount,false'):
            leaf = 'gd_core_items/TestEventQuery.gd'
            ast = F.Program(self.program.parser, {leaf: 'extends Reference\nfunc run():\n\tevent.getParam(' + args + ')\n'}, {})
            call = ast.method(leaf, 'run')[1].body[0].expr
            with self.subTest(args=args), self.assertRaisesRegex(T.Unsupported, 'pure literals'):
                lowerer.expr(call, '$bad_used_query')
        bad = copy.deepcopy(policy);bad['method_ast_sha256'] = '0' * 64
        stale = T.Lowerer(self.program, owner, {'event_used_param': bad});stale.locals = lowerer.locals
        with self.assertRaisesRegex(T.Unsupported, 'exact Source'):
            stale.expr(condition.right, '$stale')


if __name__ == '__main__':
    unittest.main()
