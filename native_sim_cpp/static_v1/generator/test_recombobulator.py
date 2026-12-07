"""Two target-only pure Source/IR checks;Native is separately scheduled."""
import copy
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import compile_rules as C
import recombobulator_policy as R

ORIGINAL=C.SessionLowerer.statements
def hook(lowerer,body,path,*,nested=False):
    result=R.lower_statements(lowerer,body,path)
    return result if result is not None else ORIGINAL(lowerer,body,path,nested=nested)


class RecombTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program=F.load_program();root=Path(__file__).parent
        cls.main=json.loads((root/'host_contract.json').read_bytes())
        cls.fragment=json.loads((root/'recombobulator_contract.json').read_bytes())

    def config(self):
        cfg=copy.deepcopy(self.main)
        for section in ('entry_points','calls','attributes','source_bindings','attribute_source_bindings'):
            cfg.setdefault(section,{}).update(copy.deepcopy(self.fragment[section]))
        cfg[R.POLICY]=copy.deepcopy(self.fragment[R.POLICY])
        # This is the real existing dependency mechanism;no invented metadata.
        cfg['calls'][R.CORE+'::prepare']['dispatches']=[R.ENTRY,'onPrepare']
        return cfg

    def test_real_override_retains_super_raw_query_and_precise_publish(self):
        with patch.object(C.SessionLowerer,'statements',hook):
            compiler=C.Compiler(self.program,self.config())
            ir=compiler.entry(R.OWNER,R.ENTRY)
        self.assertEqual([s['op']for s in ir['body']],['eval','let','eval'])
        self.assertEqual(ir['body'][0]['value'].data['key'],R.CORE+'::'+R.ENTRY)
        self.assertEqual(ir['body'][1]['value'].data['key'],R.CORE+'::getItemsInAffectedCells_cached')
        self.assertEqual(ir['body'][2]['value'].data['key'],'projection::recomb_publish_primary')
        cpp=T.CppEmitter(compiler.contract).method(ir)
        self.assertLess(cpp.index('rule_cache_affected_items_for_combat'),cpp.index('rule_items_in_affected_cells_cached'))
        self.assertLess(cpp.index('rule_items_in_affected_cells_cached'),cpp.index('rule_recomb_publish_primary'))
        self.assertTrue(compiler.recombobulator_cache_audit['source_super_and_query_retained'])

    def test_prepare_dependency_and_both_actual_kinds_close(self):
        cfg=self.config();cfg['target_item_ids']=[432,486]
        with patch.object(C.SessionLowerer,'statements',hook):report,cpp=C.build(self.program,cfg)
        self.assertEqual(report['body_closed_item_ids'],[432,486],report['items'])
        for row in report['items']:self.assertTrue(row['entries'][R.ENTRY])
        self.assertFalse(report['native_passed'])
        self.assertIn('rule_item_can_start_new_recipe',cpp)
        self.assertIn('rule_item_bonded_base_ref',cpp)
        self.assertIn('rule_query_affected_gold',json.dumps(F.serialize(cfg)))
        print(json.dumps({'scope':'two actual Recomb Source/cache entries;Runtime dispatch integration still required',
                          'body_closed_item_ids':[432,486],'native_passed':False}))

    def test_bonded_field_is_null_readonly_and_assignment_rejects(self):
        R.validate(self.program,self.config())
        sources=dict(self.program.sources);probe='gd_core_items/RecombWriteProbe.gd'
        sources[probe]='extends Item\nfunc run(item):\n\titem.bondedBaseItem = self\n'
        program=F.Program(self.program.parser,sources,self.program.identities)
        with self.assertRaises(T.Unsupported):C.Compiler(program,self.config()).compile(probe,probe,'run',['item'],'void')
        atoms=(F.ROOT/R.ATOMS).read_text(encoding='utf8')
        self.assertIn('if(self==no_entity)',atoms)
        self.assertIn('values.is_null()',atoms)

    def test_default_off_derived_foreign_body_and_path_do_not_project(self):
        compiler=C.Compiler(self.program,self.config());lowerer=C.SessionLowerer(compiler,R.OWNER,R.OWNER)
        lowerer.current_method=R.ENTRY;body=R.owned(self.program,R.OWNER,R.ENTRY).body
        self.assertIsNone(R.lower_statements(lowerer,copy.deepcopy(body),'$.body'))
        self.assertIsNone(R.lower_statements(lowerer,body,'$.other'))
        lowerer.leaf='gd_core_items/Other.gd';self.assertIsNone(R.lower_statements(lowerer,body,'$.body'))
        lowerer.leaf=R.OWNER;lowerer.contract.pop(R.POLICY);self.assertIsNone(R.lower_statements(lowerer,body,'$.body'))

    def test_contract_runtime_source_drift_and_field_shadow_reject(self):
        for change in ('binding','field','method','runtime'):
            cfg=self.config()
            if change=='binding':cfg['calls'][R.CORE+'::getItemsInAffectedCells_cached']['cpp']='h.wrong()'
            elif change=='field':cfg['attributes']['item::bondedBaseItem']['readonly']=False
            elif change=='method':cfg[R.POLICY]['methods'][R.OWNER+'::'+R.ENTRY]='0'*64
            else:cfg[R.POLICY]['refs'][0]['sha256']='0'*64
            with self.subTest(change=change),self.assertRaises(T.Unsupported):R.validate(self.program,cfg)
        compiler=C.Compiler(self.program,self.config());lowerer=C.SessionLowerer(compiler,R.OWNER,R.OWNER)
        lowerer.current_method=R.ENTRY;lowerer.locals['cachedAffectedItems']='item_array'
        with self.assertRaises(T.Unsupported):R.lower_statements(lowerer,R.owned(self.program,R.OWNER,R.ENTRY).body,'$.body')
        lowerer.locals.clear();lowerer.locals['CoreConst']='i64'
        with self.assertRaises(T.Unsupported):R.lower_statements(lowerer,R.owned(self.program,R.OWNER,R.ENTRY).body,'$.body')

    def test_other_registered_class_cannot_override_recipe_or_shadow_bond(self):
        owner='gd_core_items/Exclusive/HogusBogus.gd'
        for suffix in ('\nfunc canStartNewRecipe():\n\treturn true\n',
                       '\nvar bondedBaseItem = 123\n','\n# actual source content changed\n'):
            sources=dict(self.program.sources);sources[owner]+=suffix
            program=F.Program(self.program.parser,sources,self.program.identities)
            with self.subTest(suffix=suffix),self.assertRaises(T.Unsupported):R.validate(program,self.config())


if __name__=='__main__':unittest.main()
