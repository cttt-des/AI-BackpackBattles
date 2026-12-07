"""Exact Ranger Source-node projection and four-leaf typed closure only."""
import copy
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import compile_rules as C
import ranger_extension_policy as R

HERE=Path(__file__).resolve().parent

class RangerExtensionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p=F.load_program()
        cls.fragment=json.loads((HERE/'ranger_extension_contract.json').read_bytes())
        cls.main=json.loads((HERE/'host_contract.json').read_bytes())
        cls.cfg=copy.deepcopy(cls.main);cls.cfg[R.POLICY]=cls.fragment[R.POLICY]

    def test_actual_source_recipe_ownership_and_runtime_references(self):
        self.assertEqual(R.make_policy(self.p),self.fragment[R.POLICY])
        validated=R.validate(self.p,self.fragment[R.POLICY])
        self.assertEqual(len(validated['pair']),2)
        self.assertEqual(set(self.fragment[R.POLICY]['no_rotate_recipes'].values()),{'None'})
        for leaf in R.LEAVES.values():
            self.assertEqual(self.p.method(leaf,'prepare')[0],R.OWNER)
        self.assertEqual(self.p.method(R.OWNER,'prepare',start_at_base=True)[0],'gd_core/CoreItem.gd')

    def test_lowered_source_keeps_count_guard_local_query_stamina_and_last_super(self):
        c=C.Compiler(self.p,self.cfg)
        ir=c.compile(R.LEAVES[2],R.OWNER,'prepare',[],'void')
        self.assertEqual([row['op'] for row in ir['body']],['let','if','assign','if','eval'])
        self.assertEqual(ir['body'][0]['name'],'numAces')
        guard=ir['body'][1]['branches'][0][0]
        self.assertEqual(guard.op,'binary');self.assertEqual(guard.data,'and')
        self.assertEqual(guard.children[1].data['key'],'projection::ranger_has_group8')
        pair=ir['body'][1]['branches'][0][1]
        self.assertEqual(len(pair),1)
        self.assertEqual(pair[0]['value'].data['key'],'projection::ranger_apply_group8_and_cache')
        self.assertEqual(ir['body'][2]['target'].data,R.OWNER+'::affectedItems')
        self.assertEqual(ir['body'][2]['value'].data['key'],'gd_core/CoreItem.gd::getAffectedItems')
        self.assertEqual(ir['body'][-1]['value'].data['key'],'gd_core/CoreItem.gd::prepare')
        cpp=T.CppEmitter(c.contract).method(ir)
        operations=['h.rule_item_count_all_descriptor_items(', 'h.rule_ranger_has_group8(',
            'h.rule_ranger_apply_group8_and_cache(', 'h.rule_base_affected_items(',
            'h.rule_more_change_stamina_factor(', 'h.rule_base_prepare(']
        positions=[cpp.index(operation) for operation in operations]
        self.assertEqual(positions,sorted(positions))
        self.assertNotIn('affectedTileCells',cpp)

    def test_projection_off_leaves_real_dictionary_blocker(self):
        cfg=copy.deepcopy(self.main);cfg.pop(R.POLICY,None)
        c=C.Compiler(self.p,cfg)
        with self.assertRaisesRegex(T.Unsupported,'base/identity field requires an explicit Host storage binding'):
            c.compile(R.LEAVES[2],R.OWNER,'prepare',[],'void')

    def test_changed_group_key_pair_order_or_intervening_observer_are_rejected(self):
        source=self.p.sources[R.OWNER]
        cases=[source.replace('affectedTileCells.has(8)','affectedTileCells.has(7)'),
            source.replace('affectedTileCells[8]','affectedTileCells[7]'),
            source.replace('\t\tcacheAffectedCells()','\t\tonPrepare()\n\t\tcacheAffectedCells()'),
            source.replace('\t.prepare()','\t.prepare()\n\tactivate()')]
        for changed in cases:
            sources=dict(self.p.sources);sources[R.OWNER]=changed
            p=F.Program(self.p.parser,sources,self.p.identities)
            with self.subTest(changed=changed),self.assertRaises(T.Unsupported):
                R.validate(p,self.fragment[R.POLICY])

    def test_policy_does_not_open_generic_cell_dictionary_or_other_leaf(self):
        cfg=copy.deepcopy(self.cfg)
        self.assertNotIn(R.FIELD,cfg.get('fields',{}))
        self.assertNotIn('gd_core/CoreItem.gd::cacheAffectedCells',cfg.get('calls',{}))
        self.assertFalse(any('affectedTileCells' in key for key in cfg.get('attributes',{})))
        bad=copy.deepcopy(self.fragment[R.POLICY]);bad['no_rotate_recipes']['2']='LineUpOne'
        with self.assertRaisesRegex(T.Unsupported,'contract differs'):R.validate(self.p,bad)

    def test_four_targets_close_geometry_and_report_actual_remaining_vampiric_blocker(self):
        cfg=copy.deepcopy(self.cfg);cfg['target_item_ids']=list(R.LEAVES)
        report,_=C.build(self.p,cfg)
        self.assertTrue({2,229,271}<=set(report['body_closed_item_ids']))
        vamp=next(row for row in report['items'] if row['item_id']==488)
        self.assertFalse(any('affectedTileCells' in row['node_path'] or 'cacheAffectedCells' in row['reason'] for row in vamp['blocked']))
        print(json.dumps({'scope':'four actual Ranger leaves Source only','body_closed_item_ids':report['body_closed_item_ids'],
            'remaining':{row['item_id']:row['blocked'] for row in report['items']},'native_passed':False}))

if __name__=='__main__':unittest.main()
