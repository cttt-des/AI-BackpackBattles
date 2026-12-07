"""Default Buff fraction Source/caller closure;no Native or battle acceptance."""
import copy
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
import frontend as F
import compile_rules as C
import typed_pass as T

HERE=Path(__file__).resolve().parent

def merged(base,fragment):
    result=copy.deepcopy(base)
    for key in ('calls','source_bindings'):
        result.setdefault(key,{}).update(copy.deepcopy(fragment[key]))
    includes=result.get('cpp_member_includes',[])+fragment['cpp_member_includes']
    result['cpp_member_includes']=[row for index,row in enumerate(includes) if row not in includes[:index]]
    return result

class BuffFractionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p=F.load_program()
        cls.fragment=json.loads((HERE/'buff_fraction_contract.json').read_bytes())
        cls.cfg=merged(json.loads((HERE/'host_contract.json').read_bytes()),cls.fragment)

    def test_source_dependencies_and_frozen_sorter_are_bound(self):
        for key,row in self.fragment['source_bindings'].items():
            with self.subTest(key=key):
                owner,fn=self.p.method(row['source'],row['method'])
                self.assertEqual(owner,row['source'])
                path=self.p.classes[owner].source
                self.assertEqual(F.sha(self.p.sources[path].encode()),row['effective_source_sha256'])
                self.assertEqual(F.sha(json.dumps(F.serialize(fn),sort_keys=True,separators=(',',':')).encode()),row['method_ast_sha256'])
                for ref in row['frozen_cpp']:
                    self.assertEqual(F.sha((F.ROOT/ref['path']).read_bytes()),ref['sha256'])
        C.Compiler(self.p,self.cfg) # Also execute production binding validation.

    def test_actual_two_cooldown_callers_lower_their_own_source(self):
        for owner in self.fragment['actual_callers']:
            with self.subTest(owner=owner):
                c=C.Compiler(self.p,copy.deepcopy(self.cfg))
                ir=c.compile(owner,owner,'doCooldownEffect',[],'void')
                cpp=T.CppEmitter(c.contract).method(ir)
                self.assertEqual(cpp.count('h.rule_multiply_buffs_limit_default('),1)
                calls=[value for stmt in ir['body'] if stmt['op']=='eval'
                       for value in [stmt['value']] if value.op=='call' and value.data['key'].endswith('multiplyBuffsLimit')]
                self.assertEqual(len(calls),1)
                self.assertEqual([arg.type for arg in calls[0].children],['f64','i64'])
                keys=[stmt['value'].data['key'] for stmt in ir['body']
                      if stmt['op']=='eval' and stmt['value'].op=='call']
                self.assertEqual(keys,['gd_core/CoreItem.gd::multiplyBuffsLimit','gd_core/CoreItem.gd::onAfterEffectFinished'])

    def test_only_default_two_argument_domain_is_exposed(self):
        calls=self.fragment['calls']
        self.assertEqual(set(calls),{'gd_core/CoreItem.gd::multiplyBuffsLimit'})
        row=calls['gd_core/CoreItem.gd::multiplyBuffsLimit']
        self.assertEqual(row['args'],['f64','i64'])
        self.assertEqual(row['dispatches'],['character'])
        self.assertNotIn('emits_signals',row) # Flush may publish an old logging queue.
        self.assertEqual(row['result'],'void')
        self.assertFalse(self.fragment['native_passed'])
        for name in ('multiplyBuffsLimit','getStackFraction','giveStacks'):
            self.assertEqual(self.fragment['override_audit'][name],['gd_core/CoreItem.gd'])

    def test_actual_targeted_whole_rule_closure(self):
        runtime=json.loads(F.RUNTIME.read_bytes())
        ids=[index for index,(_,row) in enumerate(runtime['items'].items())
             if row['script'].removeprefix('res://') in self.fragment['actual_callers']]
        self.assertEqual(len(ids),2)
        self.assertIn(272,ids)
        cfg=copy.deepcopy(self.cfg);cfg['target_item_ids']=ids
        report,_=C.build(self.p,cfg)
        magic=next(row for row in report['items'] if row['item_id']==272)
        self.assertEqual(magic['script'],'gd_core_items/Exclusive/MagicMirror.gd')
        self.assertEqual(magic['blocked'],[])
        self.assertIn(272,report['body_closed_item_ids'])
        print(json.dumps({'scope':'two actual Buff fraction Source callers only','body_closed_item_ids':report['body_closed_item_ids'],
                          'remaining':{row['item_id']:row['blocked'] for row in report['items']},'native_passed':False}))

    def test_dependency_drift_is_rejected_before_generation(self):
        cfg=copy.deepcopy(self.cfg)
        cfg['source_bindings']['gd_core/CoreItem.gd::getStackFraction']['method_ast_sha256']='0'*64
        with self.assertRaisesRegex(T.Unsupported,'Host source binding changed'):
            C.Compiler(self.p,cfg)

if __name__=='__main__':unittest.main()
