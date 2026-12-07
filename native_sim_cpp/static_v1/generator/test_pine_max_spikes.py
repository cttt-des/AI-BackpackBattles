"""Shared maxSpikes declaration,Null-before-ready proof and exact numeric tags."""
import copy
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import state_layout as S
import compile_rules as C

HERE=Path(__file__).resolve().parent
BASE='gd_core_items/SpikedShield.gd'
PINE='gd_core_items/Exclusive/PineProtector.gd'
WALL='gd_core_items/Exclusive/SpikedWall.gd'
KEY=BASE+'::maxSpikes'

def digest(value):return F.sha(json.dumps(F.serialize(value),sort_keys=True,separators=(',',':')).encode())

def merge(main,fragment):
    result=copy.deepcopy(main)
    result['numeric_evolution']['fields'].update(copy.deepcopy(fragment['numeric_evolution']['fields']))
    additions=fragment['calls']['builtin::min']
    current=result['calls']['builtin::min']
    result['calls']['builtin::min']=current+[copy.deepcopy(row) for row in additions if row not in current]
    return result

class PineMaxSpikesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p=F.load_program()
        cls.fragment=json.loads((HERE/'pine_max_spikes_contract.json').read_bytes())
        cls.main=json.loads((HERE/'host_contract.json').read_bytes())
        cls.cfg=merge(cls.main,cls.fragment)

    def test_complete_declaring_owner_writers_and_cpp_references(self):
        proof=self.fragment['numeric_evolution']['fields'][KEY]
        decl=next(row for row in self.p.classes[BASE].decl.vars if row.name=='maxSpikes')
        self.assertIsNone(decl.init);self.assertIsNone(decl.type_ann)
        self.assertEqual(digest(decl),proof['field_ast_sha256'])
        self.assertEqual(set(proof['writers']),{BASE+'::_readyInit',PINE+'::onPrepare'})
        self.assertEqual(T.numeric_field_policy(self.p,self.cfg,{BASE})[KEY],proof)
        for ref in self.fragment['source_dependencies']['frozen_cpp']:
            self.assertEqual(F.sha((F.ROOT/ref['path']).read_bytes()),ref['sha256'])
        actual=[(i,row['script'].removeprefix('res://')) for i,(_,row) in enumerate(json.loads(F.RUNTIME.read_bytes())['items'].items())
                if BASE in self.p.lineage(row['script'].removeprefix('res://'))]
        self.assertEqual(actual,[(320,PINE),(424,BASE),(426,WALL)])

    def test_null_initialization_keeps_one_shared_declaring_type_and_obligations(self):
        candidates=T.field_candidates(self.p,contract=self.cfg,owner_scope={BASE,PINE,WALL})
        plan=S.plan_layout(self.p,{320:PINE,424:BASE,426:WALL},[KEY],candidates=candidates,contract=self.cfg)
        field=plan.fields[KEY]
        self.assertEqual(field.type,T.EVOLVING_NUMERIC)
        self.assertEqual(field.initial_kind,'Null')
        self.assertIsNone(field.initial_value)
        self.assertIn('initialized_before_read',{row.kind for row in plan.obligations(PINE)})
        for owner in (BASE,PINE,WALL):
            self.assertNotIn('maxSpikes =',plan.initialization_cpp(owner))
        self.assertIn('numeric_value::Value maxSpikes',plan.declarations_cpp())

    def test_ready_int_then_pine_prepare_float_writers_keep_both_tags(self):
        c=C.Compiler(self.p,self.cfg)
        ready=c.compile(PINE,BASE,'_readyInit',[],'void')
        prepare=c.compile(PINE,PINE,'onPrepare',[],'void')
        writes=[]
        for ir in (ready,prepare):
            value=next(row['value'] for row in ir['body'] if row['op']=='assign' and row['target'].data==KEY)
            self.assertEqual(value.op,'number_wrap');writes.append(value.children[0].type)
        self.assertEqual(writes,['i64','f64'])
        # The second writer remains after affected-item callbacks are registered.
        self.assertEqual(prepare['body'][-1]['target'].data,KEY)

    def test_before_block_keeps_cap_tag_and_annotated_int_assignment_before_give(self):
        c=C.Compiler(self.p,self.cfg)
        ir=c.compile(BASE,BASE,'beforeBlock',[],'void')
        cpp=T.CppEmitter(c.contract).method(ir)
        self.assertEqual(ir['body'][1]['value'].type,T.EVOLVING_NUMERIC)
        branch=ir['body'][2]['branches'][0][1]
        self.assertEqual(branch[0]['value'].type,T.EVOLVING_NUMERIC)
        self.assertEqual(branch[1]['target'].type,'i64')
        self.assertEqual(branch[1]['coerce'],'i64')
        self.assertIn('numeric_value::binary(',cpp)
        self.assertLess(cpp.index('numeric_value::as_int('),cpp.index('numeric_value::visit('))
        self.assertNotIn('numeric_value::as_float(',cpp)

    def test_builtin_min_matrix_remains_exact_and_only_one_narrow_overload_added(self):
        original=self.fragment['source_dependencies']['builtin_min_original_bindings']
        expected=[{'args':[a,b],'cpp':'numeric::min({arg0}, {arg1})','emits_signals':[],
                   'ready_effect':'readonly_no_dispatch','result':'i64' if a==b=='i64' else 'f64'}
                  for a in ('i64','f64','bool') for b in ('i64','f64','bool')]
        self.assertEqual(original,expected)
        scalar=[row for row in self.main['calls']['builtin::min'] if T.EVOLVING_NUMERIC not in row['args']]
        self.assertEqual(scalar,original)
        self.assertEqual([row['args'] for row in self.fragment['calls']['builtin::min']],[[T.EVOLVING_NUMERIC,'i64']])

    def test_source_null_optin_and_ready_assignment_cannot_be_forged(self):
        cfg=copy.deepcopy(self.cfg);proof=cfg['numeric_evolution']['fields'][KEY]
        proof.pop('initialization')
        with self.assertRaisesRegex(T.Unsupported,'unannotated explicit'):
            T.numeric_field_policy(self.p,cfg,{BASE})
        for field,value in [('result','f64'),('write_ast_sha256','0'*64),('method','onPrepare')]:
            cfg=copy.deepcopy(self.cfg);cfg['numeric_evolution']['fields'][KEY]['ready_assignment'][field]=value
            with self.subTest(field=field),self.assertRaisesRegex(T.Unsupported,'ready Int assignment'):
                T.numeric_field_policy(self.p,cfg,{BASE})
        cfg=copy.deepcopy(self.cfg);cfg['numeric_evolution']['fields'][KEY]['writers'].pop(PINE+'::onPrepare')
        with self.assertRaisesRegex(T.Unsupported,'writer set'):
            T.numeric_field_policy(self.p,cfg,{BASE})

    def test_source_null_still_cannot_be_read_before_ready_assignment(self):
        owner='gd_core_items/NullNumericProbe.gd'
        for prefix,accepted in [('',True),('\tvar premature=counter\n',False)]:
            text='extends Reference\nvar counter\nfunc _readyInit():\n'+prefix+'\tcounter=int(1)\n'
            p=F.Program(self.p.parser,{owner:text},{})
            fn=p.method(owner,'_readyInit')[1]
            decl=p.classes[owner].decl.vars[0]
            write=fn.body[-1]
            proof={'initialization':'source_null_until_ready','effective_source_sha256':F.sha(text.encode()),
                'field_ast_sha256':digest(decl),'writers':{owner+'::_readyInit':{'method_ast_sha256':digest(fn),'writes':[digest(write)]}},
                'ready_assignment':{'method':'_readyInit','write_ast_sha256':digest(write),'result':'i64'}}
            cfg={'numeric_evolution':{'enabled':True,'domain':'source_unannotated_int_float_fields',
                  'same_cpp_host_joins':True,'fields':{owner+'::counter':proof}},
                  'entry_points':{'_readyInit':{'args':[],'result':'void'}}}
            c=C.Compiler(p,cfg);c.entry(owner,'_readyInit')
            if accepted:c.finalize_scalars(owner)
            else:
                with self.assertRaisesRegex(T.Unsupported,'source Null before assignment'):c.finalize_scalars(owner)

    def test_targeted_siblings_remain_closed_and_only_known_pine_bridge_may_remain(self):
        cfg=copy.deepcopy(self.cfg);cfg['target_item_ids']=[320,424,426]
        report,_=C.build(self.p,cfg)
        self.assertTrue({424,426}<=set(report['body_closed_item_ids']))
        pine=next(row for row in report['items'] if row['item_id']==320)
        self.assertTrue(not pine['blocked'] or pine['blocked']==[{'entry':'prepare','node_path':'$.body[0].expr.args[0]',
                         'reason':'non-scalar literal outside static parameter key'}])
        print(json.dumps({'scope':'shared maxSpikes3targets only','body_closed_item_ids':report['body_closed_item_ids'],
            'remaining':{row['item_id']:row['blocked'] for row in report['items']},'native_passed':False}))

if __name__=='__main__':unittest.main()
