"""Source/ABI authorization; one in-memory target260/383 generation, no Native."""
import copy
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import compile_rules as C
import affected_nocache_policy as P

ORIGINAL = C.SessionLowerer._expr
def hook(lowerer, node, path):
    value = P.lower(lowerer, node, path)
    return ORIGINAL(lowerer, node, path) if value is None else value


class AffectedNocacheTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program = F.load_program()
        here = Path(__file__).parent
        cls.main = json.loads((here/'host_contract.json').read_bytes())
        cls.fragment = json.loads((here/'affected_nocache_contract.json').read_bytes())

    def config(self):
        cfg = copy.deepcopy(self.main)
        cfg['calls'].update(copy.deepcopy(self.fragment['calls']))
        cfg['source_bindings'].update(copy.deepcopy(self.fragment['source_bindings']))
        cfg['source_bindings'].update(copy.deepcopy(self.fragment['dependency_source_bindings']))
        cfg[P.POLICY] = copy.deepcopy(self.fragment[P.POLICY])
        return json.loads(json.dumps(cfg))

    def variant(self, owner, text):
        sources = dict(self.program.sources);sources[owner] = text
        return F.Program(self.program.parser, sources, self.program.identities)

    def test_one_real_target_generation_keeps_both_business_leaves(self):
        cfg = self.config();cfg['target_item_ids'] = [260, 383]
        with patch.object(C.SessionLowerer, '_expr', hook):
            report, header = C.build(self.program, cfg)
        self.assertEqual(report['body_closed_item_ids'], [260, 383],
                         [(row['item_id'],row['blocked']) for row in report['items']])
        self.assertIn('rule_affected_items_nocache(self)', header)
        self.assertIn('rule_affected_items_nocache(self,', header)
        self.assertIn('rule_modifier_price(', header)
        self.assertIn('h.add_speed(', header)
        self.assertIn('rule_base_affected_items(', header)

    def test_production_json_roundtrip_and_runtime_proof(self):
        cfg = self.config()
        P.validate(self.program, cfg)
        self.assertEqual(cfg[P.POLICY], P.make_policy(self.program))
        C.Compiler(self.program, cfg)
        for broken in ('off', 'missing', 'binding', 'runtime'):
            changed = copy.deepcopy(cfg)
            if broken == 'off':changed[P.POLICY]['enabled'] = False
            elif broken == 'missing':changed.pop(P.POLICY)
            elif broken == 'binding':changed['calls'][P.KEY][0]['cpp'] = 'h.no_filter({self})'
            else:changed[P.POLICY]['refs'][0]['sha256'] = '0'*64
            with self.subTest(broken=broken), self.assertRaises(T.Unsupported):
                P.validate(self.program, changed)

    def test_foreign_clone_external_and_null_receiver_calls_fail_pre_lower(self):
        owner = 'gd_core_items/Exclusive/LittleMimic.gd'
        cases = [
            (owner, '\nfunc probe():\n\treturn getAffectedItems_nocache()\n', []),
            (owner, '\nfunc probe():\n\treturn self.getAffectedItems_nocache()\n', []),
            (owner, '\nfunc probe(other):\n\treturn other.getAffectedItems_nocache()\n', ['item']),
            (owner, '\nfunc probe():\n\treturn null.getAffectedItems_nocache()\n', []),
            ('gd_core_items/NocacheProbe.gd', 'extends Item\nfunc probe():\n\treturn getAffectedItems_nocache()\n', []),
        ]
        for src, tail, args in cases:
            program = self.variant(src, self.program.sources[src]+tail if src in self.program.sources else tail)
            with self.subTest(tail=tail), patch.object(C.SessionLowerer, '_expr', hook), self.assertRaises(T.Unsupported):
                C.Compiler(program, self.config()).compile(src, src, 'probe', args, 'item_array')

    def test_wrong_group_tags_or_changed_counter_cannot_regenerate_authority(self):
        owner = 'gd_core_items/Exclusive/Scale.gd';source = self.program.sources[owner]
        for argument in ('null', 'false', '1.0', '4', 'CoreConst.Affected.Primary'):
            changed = source.replace('getAffectedItems_nocache(color)', 'getAffectedItems_nocache('+argument+')')
            self.assertNotEqual(source, changed)
            with self.subTest(argument=argument), self.assertRaises(T.Unsupported):
                P.make_policy(self.variant(owner, changed))

    def test_virtual_geometry_shadow_and_core_filter_changes_reject(self):
        owner = 'gd_core_items/Exclusive/Scale.gd'
        for text in ('\nfunc getAffectedPoints(color):\n\treturn []\n',
                     '\nvar getItemsInAffectedCells\n'):
            with self.subTest(text=text), self.assertRaises(T.Unsupported):
                P.make_policy(self.variant(owner, self.program.sources[owner]+text))
        core = self.program.sources[P.CORE]
        changed = core.replace('func getAffectedItems_nocache(color = CoreConst.Affected.Primary) -> Array:\n',
                               'func getAffectedItems_nocache(color = CoreConst.Affected.Primary) -> Array:\n\treturn []\n')
        with self.assertRaises(T.Unsupported):P.make_policy(self.variant(P.CORE, changed))

    def test_default_group_and_candidate_before_predicate_source_shape(self):
        fn = self.program.method(P.CORE, P.METHOD)[1]
        self.assertEqual(F.symbol_path(fn.params[0].default), 'CoreConst.Affected.Primary')
        self.assertEqual(len(fn.body), 3)
        self.assertEqual(type(fn.body[0]).__name__, 'VarStmt')
        self.assertEqual(F.symbol_path(fn.body[1].seq.callee), 'getItemsInAffectedCells')
        atom = (Path(__file__).parent/'affected_nocache_atoms.inc').read_text()
        self.assertLess(atom.index('generated_item_arrays.make_empty()'), atom.index('geometry::fresh_points('))
        self.assertLess(atom.index('geometry::items_in_points('), atom.index('rule_can_affect('))
        self.assertNotIn('geometry::cached_points(', atom)
        self.assertNotIn('generated_affected_arrays.', atom)
        self.assertIn('item.placed?item.side:std::uint8_t{0}', atom)


if __name__ == '__main__':unittest.main()
