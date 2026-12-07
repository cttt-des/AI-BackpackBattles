"""Registered Source-class masks and lexical Item-is guards;no Native calls."""
import copy
import json
from pathlib import Path
import sys
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import compile_rules as C


def source_item_class_contract():
    return json.loads((Path(__file__).resolve().parent / 'source_item_classes_contract.json').read_bytes())


class SourceItemClassTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parser, cls.sources, cls.identities = F.load_inputs()
        cls.base_program = F.Program(cls.parser, cls.sources, cls.identities)

    def program(self, text, extra=None):
        sources = dict(self.sources)
        sources['gd_core_items/ItemIsProbe.gd'] = text
        sources.update(extra or {})
        return F.Program(self.parser, sources, self.identities)

    def compile(self, text, args=('item',), *, contract=None, extra=None,
                leaf='gd_core_items/ItemIsProbe.gd', owner=None, name='run'):
        p = self.program(text, extra)
        compiler = C.Compiler(p, source_item_class_contract() if contract is None else contract)
        ir = compiler.compile(leaf, owner or leaf, name, list(args))
        return ir, T.CppEmitter(compiler.contract).method(ir)

    def test_all519_source_lineages_and_cpp_fast_masks(self):
        data = T.source_item_class_data(self.base_program)
        self.assertEqual(len(data['masks']), 519)
        policy = source_item_class_contract()['source_item_classes']
        self.assertEqual(data['mask_sha256'], policy['mask_sha256'])
        header = (F.ROOT / policy['header']['path']).read_text(encoding='utf8')
        self.assertEqual(header, T.source_item_classes_header(self.base_program))
        for bit, source in enumerate(T.SOURCE_ITEM_CLASSES.values()):
            for row in data['rows']:
                self.assertEqual(bool(row['mask'] & (1 << bit)), source in self.base_program.lineage(row['script']))

    def test_five_item_predicates_bool_and_one_operand_evaluation(self):
        for name in T.SOURCE_ITEM_CLASSES:
            ir, cpp = self.compile('extends Item\nfunc run(item:CoreItem):\n\treturn item is ' + name + '\n')
            self.assertEqual(ir['result'], 'bool')
            self.assertEqual(cpp.count('rule_source_item_is<source_item_classes::Class::' + name + '>'), 1)
            self.assertNotIn('descriptor', cpp)
            self.assertNotIn('hasType', cpp)

    def test_wrong_domains_and_unknown_classes_stay_unsupported(self):
        for arg_type, annotation in [('character', 'CoreCharacter'), ('event', 'CoreEvent'), ('i64', 'int')]:
            with self.subTest(arg_type=arg_type), self.assertRaises(T.Unsupported):
                self.compile('extends Item\nfunc run(value:' + annotation + '):\n\treturn value is Card\n', [arg_type])
        with self.assertRaises(T.Unsupported):
            self.compile('extends Item\nfunc run(item:CoreItem):\n\treturn item is RangerCollar\n')

    def test_local_parameter_field_const_inner_and_enum_shadows_reject(self):
        cases = [
            ('extends Item\nfunc run(item:CoreItem,Card:int):\n\treturn item is Card\n', ['item', 'i64']),
            ('extends Item\nfunc run(item:CoreItem):\n\tvar Card=1\n\treturn item is Card\n', ['item']),
            ('extends Item\nfunc run(item:CoreItem):\n\tvar answer=item is Card\n\tvar Card=1\n\treturn answer\n', ['item']),
            ('extends Item\nvar Card:int\nfunc run(item:CoreItem):\n\treturn item is Card\n', ['item']),
            ('extends Item\nconst Card=1\nfunc run(item:CoreItem):\n\treturn item is Card\n', ['item']),
            ('extends Item\nclass Card:\n\textends Reference\nfunc run(item:CoreItem):\n\treturn item is Card\n', ['item']),
            ('extends Item\nenum Card{Value}\nfunc run(item:CoreItem):\n\treturn item is Card\n', ['item']),
            ('extends Item\nenum {Card=1}\nfunc run(item:CoreItem):\n\treturn item is Card\n', ['item']),
        ]
        for text, args in cases:
            with self.subTest(text=text), self.assertRaises(T.Unsupported):
                self.compile(text, args)

    def test_actual_leaf_shadow_cannot_borrow_base_method_proof(self):
        base = 'gd_core_items/ItemIsBase.gd'
        with self.assertRaises(T.Unsupported):
            self.compile('extends "res://' + base + '"\nvar Card:int\n',
                extra={base: 'extends Item\nfunc run(item:CoreItem):\n\treturn item is Card\n'}, owner=base)

    def test_source_header_class_ast_and_mask_auth_fail_closed(self):
        for tamper in ['header', 'runtime', 'mask', 'class_ast', 'class_source', 'cpp', 'unknown_class']:
            contract = source_item_class_contract(); policy = contract['source_item_classes']
            if tamper == 'header': policy['header']['sha256'] = '0' * 64
            elif tamper == 'runtime': policy['runtime_sha256'] = '0' * 64
            elif tamper == 'mask': policy['mask_sha256'] = '0' * 64
            elif tamper == 'class_ast': policy['class_ast_sha256']['Card'] = '0' * 64
            elif tamper == 'class_source': policy['class_source_sha256']['Card'] = '0' * 64
            elif tamper == 'cpp': policy['cpp_sha256'][next(iter(policy['cpp_sha256']))] = '0' * 64
            else: policy['classes']['NotAClass'] = 'gd_core_items/Item.gd'
            with self.subTest(tamper=tamper), self.assertRaises(T.Unsupported):
                self.compile('extends Item\nfunc run(item:CoreItem):\n\treturn item is Card\n', contract=contract)


if __name__ == '__main__':
    unittest.main()
