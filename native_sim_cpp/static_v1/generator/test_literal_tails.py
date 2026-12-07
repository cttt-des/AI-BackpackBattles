"""Static literal key plus fixed typed tails; no Native execution."""
import copy
import json
from pathlib import Path
import re
import sys
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import compile_rules as C


def param_literal_tail_bindings(keys):
    result = {}
    for method, helper in [('modifyParam', 'rule_modify_param'), ('modifyParam_add', 'rule_modify_param_add')]:
        cpp = 'h.template ' + helper + '<catalog::ParamGroup::{key}>({recv}, {arg0})'
        result['item::' + method] = {'keys': dict(keys), 'phase': 'after_setup', 'result': 'void',
            'source_method': 'gd_core/CoreItem.gd::' + method,
            'tail_evaluation': 'source_arguments_before_receiver', 'requires_mutable_param_layout': True,
            'tail_overloads': [
                *[{'args': [typ], 'result': 'void', 'cpp': cpp, 'emits_signals': []} for typ in ('i64', 'f64', 'bool')],
                {'args': ['null'], 'result': 'void', 'cpp': cpp.replace('{arg0}', 'F64{{0.0}}'), 'emits_signals': [],
                 'null_tail': {'0': 'float_zero_after_nonnull_receiver'}}]}
    return result


def param_literal_tail_contract(program):
    """Explicit fragment for ROOT; neither writes nor enables the main contract."""
    header = (F.ROOT / 'native_sim_cpp/static_v1/catalog/catalog.hpp').read_text(encoding='utf-8')
    block = header.split('enum class ParamGroup : std::uint16_t {', 1)[1].split('};', 1)[0]
    tokens = {int(value): name for name, value in re.findall(r'\b([A-Za-z_]\w*)\s*=\s*(\d+)', block) if int(value) != 65535}
    name_block = header.split('kGroupNames{{', 1)[1].split('}};', 1)[0]
    names = re.findall(r'"((?:[^"\\]|\\.)*)"', name_block)
    assert len(names) == len(tokens) == 201
    keys = {json.loads('"' + name + '"'): tokens[i] for i, name in enumerate(names)}
    refs = ['native_sim_cpp/versions/1.1.10/gen/shards/shard_00.cpp', 'native_sim_cpp/versions/1.1.10/gd_rt.hpp']
    source_bindings = {}
    for method in ('modifyParam', 'modifyParam_add'):
        owner = 'gd_core/CoreItem.gd'; fn = program.method(owner, method)[1]
        source_bindings['item::' + method] = {'source': owner, 'method': method,
            'effective_source_sha256': F.sha(program.sources[owner].encode()),
            'method_ast_sha256': F.sha(json.dumps(F.serialize(fn), sort_keys=True, separators=(',', ':'), allow_nan=False).encode()),
            'frozen_cpp': [{'path': path, 'sha256': F.sha((F.ROOT / path).read_bytes())} for path in refs],
            'scope': 'Source String literal group key;Float amount coercion only inside nonnull callee;actual Sparse ParamGroup runtime'}
    return {'literal_methods': param_literal_tail_bindings(keys), 'source_bindings': source_bindings}


class LiteralTailTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parser, _, _ = F.load_inputs()

    def program(self, text):
        return F.Program(self.parser, {'gd_core/CoreItem.gd': 'extends Reference\n'
            'func modifyParam(paramName:String,amount:float):\n\tpass\n'
            'func modifyParam_add(paramName:String,amount:float):\n\tpass\n',
            'gd_core_items/Leaf.gd': 'extends CoreItem\n' + text}, {})

    def contract(self):
        return {'mutable_param_layout_authenticated': True, 'literal_methods': param_literal_tail_bindings({'dur': 'dur', 'heal': 'heal'})}

    def compile(self, text, args=None, contract=None):
        c = C.Compiler(self.program(text), self.contract() if contract is None else contract)
        ir = c.compile('gd_core_items/Leaf.gd', 'gd_core_items/Leaf.gd', 'run', args or [])
        return c, ir, T.CppEmitter(c.contract).method(ir)

    def test_fixed_numeric_tail_preserves_raw_tag_until_callee(self):
        for typ, ann in [('i64', 'int'), ('f64', 'float'), ('bool', 'bool')]:
            _, ir, cpp = self.compile('func run(item:CoreItem,amount:' + ann + '):\n\titem.modifyParam("dur",amount)\n', ['item', typ])
            value = ir['body'][-1]['value']
            with self.subTest(typ=typ):
                self.assertEqual(value.children[-1].type, typ)
                self.assertTrue(value.data['args_before_receiver'])
                self.assertNotIn('numeric::as_float', cpp)
                self.assertIn('rule_modify_param<catalog::ParamGroup::dur>', cpp)
                self.assertIn('volatile ' + T.CPP_TYPES[typ], cpp)

    def test_literal_null_is_only_explicit_float_zero_selector(self):
        _, ir, cpp = self.compile('func run(item:CoreItem):\n\titem.modifyParam_add("dur",null)\n', ['item'])
        self.assertEqual(ir['body'][-1]['value'].children[-1].op, 'null_selector')
        self.assertIn('F64{0.0}', cpp)
        self.assertNotIn('numeric::as_float', cpp)
        for expression in ('int(null)', 'float(null)', 'null + 1'):
            with self.subTest(expression=expression), self.assertRaises(T.Unsupported):
                self.compile('func run(item:CoreItem):\n\titem.modifyParam("dur",' + expression + ')\n', ['item'])

    def test_tail_argument_effects_precede_receiver_and_run_once(self):
        contract = self.contract(); contract['calls'] = {
            'builtin::receiver': {'args': [], 'result': 'item', 'cpp': 'h.receiver()'},
            'builtin::amount': {'args': [], 'result': 'i64', 'cpp': 'h.amount()'}}
        _, ir, cpp = self.compile('func run():\n\treceiver().modifyParam("dur",amount())\n', contract=contract)
        self.assertLess(cpp.index('h.amount()'), cpp.index('h.receiver()'))
        self.assertEqual(cpp.count('h.amount()'), 1)
        self.assertEqual(cpp.count('h.receiver()'), 1)
        self.assertLess(cpp.index('h.receiver()'), cpp.index('h.template rule_modify_param'))

    def test_floating_argument_helper_has_separate_fp_clone_before_receiver(self):
        contract = self.contract(); contract['calls'] = {'builtin::receiver': {'args': [], 'result': 'item', 'cpp': 'h.receiver()'}}
        c, ir, cpp = self.compile('func amount():\n\treturn 1.0 / 3.0\nfunc run():\n\treceiver().modifyParam("dur",amount())\n', contract=contract)
        fp = next(row for row in c.order if row['name'] == 'amount' and row['source_fp_context'])
        self.assertTrue(fp['preserve_source_fp'])
        self.assertIn('volatile F64', T.CppEmitter(c.contract).method(fp))
        self.assertLess(cpp.index(fp['cpp_name']), cpp.index('h.receiver()'))

    def test_self_implicit_and_explicit_use_source_bound_literal_method(self):
        for call in ('modifyParam("dur",1)', 'self.modifyParam("dur",1)', '.modifyParam("dur",1)'):
            text = 'func run():\n\t' + call + '\n'
            if call.startswith('.'):
                # A leaf's lexical super is CoreItem in this fixture.
                pass
            with self.subTest(call=call):
                _, _, cpp = self.compile(text)
                self.assertIn('rule_modify_param<catalog::ParamGroup::dur>', cpp)
        with self.assertRaises(T.Unsupported):
            self.compile('func run(modifyParam:int):\n\tmodifyParam("dur",1)\n', ['i64'])

    def test_dynamic_unknown_keys_tail_domains_arity_and_authentication_reject(self):
        for call, args in [('item.modifyParam(key,1)', ['item', 'item']), ('item.modifyParam("unknown",1)', ['item']),
                           ('item.modifyParam("dur",item)', ['item']), ('item.modifyParam("dur")', ['item']),
                           ('item.modifyParam("dur",1,2)', ['item'])]:
            text = 'func run(item:CoreItem' + (',key:CoreItem' if len(args) == 2 else '') + '):\n\t' + call + '\n'
            with self.subTest(call=call), self.assertRaises(T.Unsupported): self.compile(text, args)
        contract = self.contract(); contract['mutable_param_layout_authenticated'] = False
        with self.assertRaisesRegex(T.Unsupported, 'authenticated mutable'):
            self.compile('func run(item:CoreItem):\n\titem.modifyParam("dur",1)\n', ['item'], contract)

    def test_bad_order_generic_types_and_unproven_null_selector_are_rejected(self):
        for mutate in ('order', 'generic', 'null'):
            contract = self.contract(); binding = contract['literal_methods']['item::modifyParam']
            if mutate == 'order': binding['tail_evaluation'] = 'receiver_first'
            if mutate == 'generic': binding['tail_overloads'][0]['args'] = ['value']
            if mutate == 'null': del binding['tail_overloads'][-1]['null_tail']
            with self.subTest(mutate=mutate), self.assertRaises(T.Unsupported):
                self.compile('func run(item:CoreItem):\n\titem.modifyParam("dur",null)\n', ['item'], contract)


if __name__ == '__main__': unittest.main()
