"""Focused Source-node checks; no Native runs or whole-kind generation."""
import copy
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import current_affected_projection as P
import frontend as F
import typed_pass as T


def policy(program):
    owner, field = P.FIELD.split('::')
    decl = next(row for row in program.classes[owner].decl.vars if row.name == field)
    cfg = {'enabled': True, 'domain': 'source_locked_primary_current_affected_nodes',
           'field': P.FIELD, 'primary': 0, 'field_source_sha256': F.sha(program.sources[owner].encode()),
           'field_ast_sha256': P.digest(decl), 'methods': {},
           'runtime_cpp': [{'path': P.RUNTIME, 'sha256': F.sha((F.ROOT / P.RUNTIME).read_bytes())}]}
    for key in sorted(P.METHODS):
        owner, name = key.split('::')
        fn = program.method(owner, name)[1]
        cfg['methods'][key] = {'effective_source_sha256': F.sha(program.sources[owner].encode()),
                               'method_ast_sha256': P.digest(fn),
                               'nodes': [{'operation': P.operation(n)[0], 'node_ast_sha256': P.digest(n)}
                                         for n, _, _ in F.walk(fn.body) if P.operation(n)]}
    return cfg


class CurrentAffectedProjectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program = F.load_program()
        cls.config = policy(cls.program)

    def lowerer(self, key, cfg=None):
        owner, name = key.split('::')
        lowerer = T.Lowerer(self.program, owner, {P.POLICY: cfg or self.config})
        lowerer.current_method = name
        lowerer.session = SimpleNamespace(host_calls=set())
        lowerer.locals['item'] = 'item'
        return lowerer

    def test_both_actual_source_methods_keep_membership_and_live_erase(self):
        for key in sorted(P.METHODS):
            lowerer = self.lowerer(key)
            nodes = P.validate(self.program, self.config)[key]
            for node, _, _ in F.walk(self.program.method(*key.split('::'))[1].body):
                if id(node) not in nodes:
                    continue
                op = nodes[id(node)][0]
                value = P.lower(lowerer, node, '$.node')
                self.assertEqual(value.type, 'bool')
                self.assertEqual(value.children[0].type, 'item')
                self.assertEqual(value.children[1].data, 0)
                binding = value.data['binding']
                self.assertEqual(binding.get('ready_effect') == 'readonly_no_dispatch', op == 'contains')
                self.assertIn('rule_dynamic_current_affected_' + op, binding['cpp'])
                self.assertEqual(binding['emits_signals'], [])

    def test_unchanged_other_nodes_and_default_off_are_not_projected(self):
        key = sorted(P.METHODS)[0]
        lowerer = self.lowerer(key)
        fn = self.program.method(*key.split('::'))[1]
        literal = next(n for n, _, _ in F.walk(fn.body) if type(n).__name__ == 'LitExpr')
        self.assertIsNone(P.lower(lowerer, literal, '$.other'))
        lowerer.contract.pop(P.POLICY)
        node = next(n for n, _, _ in F.walk(fn.body) if P.operation(n))
        self.assertIsNone(P.lower(lowerer, node, '$.disabled'))

    def test_policy_cannot_widen_source_field_primary_nodes_or_runtime(self):
        mutations = [lambda p: p.update(primary=1), lambda p: p.update(field_source_sha256='bad'),
                     lambda p: p['runtime_cpp'][0].update(sha256='bad'),
                     lambda p: p['methods'][sorted(P.METHODS)[0]].update(method_ast_sha256='bad'),
                     lambda p: p['methods'][sorted(P.METHODS)[0]].update(nodes=[])]
        for change in mutations:
            cfg = copy.deepcopy(self.config)
            change(cfg)
            with self.subTest(cfg=cfg), self.assertRaises(T.Unsupported):
                P.validate(self.program, cfg)

    def test_shadowed_field_and_wrong_item_family_rejected(self):
        key = sorted(P.METHODS)[0]
        node = next(n for n, _, _ in F.walk(self.program.method(*key.split('::'))[1].body) if P.operation(n))
        lowerer = self.lowerer(key)
        lowerer.locals['currentAffectedItems'] = 'item_array'
        with self.assertRaisesRegex(T.Unsupported, 'shadowed'):
            P.lower(lowerer, node, '$.shadow')
        lowerer = self.lowerer(key)
        lowerer.locals['item'] = 'i64'
        with self.assertRaisesRegex(T.Unsupported, 'identity family'):
            P.lower(lowerer, node, '$.key')

    def test_primary_enum_must_still_resolve_source_zero(self):
        key = sorted(P.METHODS)[0]
        node = next(n for n, _, _ in F.walk(self.program.method(*key.split('::'))[1].body) if P.operation(n))
        lowerer = self.lowerer(key)
        lowerer.locals['CoreConst'] = 'item'
        with self.assertRaisesRegex(T.Unsupported, 'unshadowed Source Int zero'):
            P.lower(lowerer, node, '$.shadowed_enum')
        lowerer = self.lowerer(key)
        lowerer.enum = lambda unused: T.Value('i64', 'literal', data=1)
        with self.assertRaisesRegex(T.Unsupported, 'unshadowed Source Int zero'):
            P.lower(lowerer, node, '$.changed_enum')


if __name__ == '__main__':
    unittest.main()
