"""Engineer relay Source closure only;no C++/DLL execution or whole-corpus scan."""
import copy
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import compile_rules as C

OWNER='gd_core_items/Exclusive/EngineerBox.gd'
PROBE='gd_core_items/EngineerRelayProbe.gd'

def merge(base,fragment):
    result=copy.deepcopy(base)
    for key,value in fragment.items():
        if isinstance(value,dict):result.setdefault(key,{}).update(copy.deepcopy(value))
        elif key=='cpp_member_includes':
            combined=result.get(key,[])+copy.deepcopy(value)
            result[key]=[row for i,row in enumerate(combined) if row not in combined[:i]]
        elif key not in ('schema_version','scope','fragment_only','native_passed','automatic_admission','host_effects_closed','runtime_dynamic_fallback'):
            result[key]=copy.deepcopy(value)
    return result

class EngineerBoxClosureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parser,cls.sources,cls.identities=F.load_inputs()
        cls.program=F.Program(cls.parser,cls.sources,cls.identities)
        here=Path(__file__).resolve().parent
        cls.fragment=json.loads((here/'engineer_box_atoms_contract.json').read_bytes())
        cls.contract=merge(json.loads((here/'host_contract.json').read_bytes()),cls.fragment)

    def probe(self,text):
        return F.Program(self.parser,dict(self.sources,**{PROBE:'extends CoreItem\n'+text}),self.identities)

    def test_presence_is_source_inheritance_not_ir_success(self):
        presence=self.fragment['engineer_box_closure']['presence']
        self.assertEqual(presence['registered_ids'],[33,84,99,102,198,258,277])
        self.assertEqual(len(presence['declaring_owners']),7)
        self.assertNotIn(158,presence['registered_ids'])
        C.Compiler(self.program,self.contract)

    def test_callback_seed_closes_item_array_without_numeric_guess(self):
        key=OWNER+'::queuedEmitters'
        def candidate(contract):
            return next(row for row in T.field_candidates(self.program,contract=contract,
                owner_scope=self.program.lineage(OWNER)) if row['owner']+'::'+row['field']==key)
        self.assertEqual(candidate(self.contract)['inferred_type'],'item_array')
        without=copy.deepcopy(self.contract);without['helper_signatures'].pop(OWNER+'::onItemInsideEmittedCharge')
        self.assertIsNone(candidate(without)['inferred_type'])

    def test_actual_158_entry_callback_and_lifecycle_closure(self):
        c=C.Compiler(self.program,self.contract)
        for name in self.contract['entry_points']:c.entry(OWNER,name)
        c.placement_tail(OWNER);c.audit_initializers(OWNER);c.finalize_scalars(OWNER);c.finalize_runtime_dependencies(OWNER)
        fields=c.scalar_plans[OWNER].fields
        self.assertEqual(fields[OWNER+'::queuedEmitters'].type,'item_array')
        self.assertEqual(fields[OWNER+'::queuedEmitters'].initial_kind,'Array')
        self.assertEqual(fields[OWNER+'::chargeTimer'].type,'timer')
        self.assertEqual(fields[OWNER+'::chargeSpeed'].type,'f64')
        callbacks={row['name']:row for row in c.callback_order if row['leaf']==OWNER}
        self.assertEqual(callbacks['onItemInsideEmittedCharge']['provided'],['item'])
        self.assertEqual(callbacks['onChargeTimerTimeout']['provided'],[])
        self.assertEqual(len(c.pruned_engineer_guards),1)
        self.assertIsNone(c.entry(OWNER,'emitCharge'))

    def test_external_sender_entries_are_actual_receiver_kind_f64(self):
        c=C.Compiler(self.program,self.contract)
        for owner in self.fragment['engineer_box_closure']['presence']['declaring_owners']:
            ir=c.entry(owner,'emitCharge')
            self.assertEqual(ir['result'],'void')
            self.assertEqual([row['type'] for row in ir['params']],['f64'])

    def test_literal_bus_connect_preserves_argument_order_payload_and_self(self):
        p=self.probe('func run(item):\n\tctx.bus.connectEvent(item,"charge_emitted",self,"changed")\nfunc changed(item):\n\tpass\n')
        c=C.Compiler(p,self.contract);ir=c.compile(PROBE,PROBE,'run',['item'])
        value=next(row['value'] for row in ir['body'] if row['op']=='eval')
        self.assertEqual(T.evaluation_indices(value),[1,2,0])
        self.assertEqual([row.type for row in value.children],['core_bus','item','item'])
        self.assertEqual(value.data['binding']['registered_signal'],'charge_emitted')
        self.assertEqual(c.callback_order[0]['provided'],['item'])
        cpp=T.CppEmitter(c.contract).method(ir)
        self.assertLess(cpp.index('= v_item;'),cpp.index('h.rule_item_context('))
        self.assertIn(', 114, ',cpp)

    def test_literal_bus_dynamic_signal_method_foreign_receiver_and_shadow_reject(self):
        for call,params,args in [
            ('ctx.bus.connectEvent(item,"unknown",self,"changed")','item',['item']),
            ('ctx.bus.connectEvent(item,key,self,"changed")','item,key',['item','item']),
            ('ctx.bus.connectEvent(item,"charge_emitted",self,key)','item,key',['item','item']),
            ('ctx.bus.connectEvent(item,"charge_emitted",item,"changed")','item',['item']),
            ('ctx.bus.connectEvent(character(),"charge_emitted",self,"changed")','item',['item']),
            ('ctx.bus.connectEvent(item,"charge_emitted",self,"changed")','item,ctx',['item','context'])]:
            p=self.probe('func run('+params+'):\n\t'+call+'\nfunc changed(item):\n\tpass\n')
            with self.subTest(call=call),self.assertRaises(T.Unsupported):C.Compiler(p,self.contract).compile(PROBE,PROBE,'run',args)

    def test_literal_null_emitter_is_reserved_null_not_combat(self):
        p=self.probe('func run():\n\tctx.bus.connectEvent(null,"charge_emitted",self,"changed")\nfunc changed(item):\n\tpass\n')
        c=C.Compiler(p,self.contract);ir=c.compile(PROBE,PROBE,'run',[])
        value=next(row['value'] for row in ir['body'] if row['op']=='eval')
        self.assertEqual((value.children[1].type,value.children[1].data),('item','no_entity'))
        self.assertEqual(value.data['binding']['emitter_domain'],'null')
        self.assertIn('h.rule_engineer_bus_connect(',T.CppEmitter(c.contract).method(ir))

    def test_inherited_connection_checks_actual_leaf_context_shadow(self):
        p=self.probe('func run(item):\n\tctx.bus.connectEvent(item,"charge_emitted",self,"changed")\nfunc changed(item):\n\tpass\n')
        leaf='gd_core_items/EngineerRelayChild.gd'
        p=F.Program(self.parser,dict(p.sources,**{leaf:'extends EngineerRelayProbe\nvar ctx\n'}),self.identities)
        with self.assertRaisesRegex(T.Unsupported,'actual leaf shadows'):
            C.Compiler(p,self.contract).compile(leaf,PROBE,'run',['item'])

    def test_has_method_unknown_key_and_dynamic_name_reject(self):
        for expression,params,args in [('item.has_method("unknown")','item',['item']),
                                       ('item.has_method(key)','item,key',['item','item'])]:
            p=self.probe('func run('+params+'):\n\treturn '+expression+'\n')
            with self.subTest(expression=expression),self.assertRaises(T.Unsupported):C.Compiler(p,self.contract).compile(PROBE,PROBE,'run',args)

    def test_disabled_guard_does_not_globalize_context_null_or_false(self):
        contract=copy.deepcopy(self.contract)
        contract.pop('engineer_box_closure');contract.pop('literal_bus_connections')
        c=C.Compiler(self.program,contract)
        with self.assertRaisesRegex(T.Unsupported,'identity equality'):c.entry(OWNER,'onPrepare')
        self.assertFalse(c.pruned_engineer_guards)

    def test_guard_source_ast_domain_and_frozen_cpp_changes_reject(self):
        for mode in ('if_ast','domain','cpp','signature','signal','presence','entry','emit_metadata'):
            contract=copy.deepcopy(self.contract);cfg=contract['engineer_box_closure']
            if mode=='if_ast':cfg['fixed_false_if']['if_ast_sha256']='0'*64
            if mode=='domain':cfg['execution_domain']='any_context'
            if mode=='cpp':cfg['frozen_cpp'][0]['sha256']='0'*64
            if mode=='signature':contract['helper_signatures'][OWNER+'::onItemInsideEmittedCharge']['args']=['i64']
            if mode=='signal':contract['literal_bus_connections']['core_bus::connectEvent']['signals']=['blocked']
            if mode=='presence':cfg['presence']['registered_ids'].append(158)
            if mode=='entry':contract['entry_points']['emitCharge']['optional']=False
            if mode=='emit_metadata':contract['calls']['item::emitCharge']['emits_signals']=[]
            with self.subTest(mode=mode),self.assertRaises(T.Unsupported):C.Compiler(self.program,contract)

    def test_exact_source_guard_cannot_follow_changed_owner_or_ctx_shadow(self):
        for text in (self.sources[OWNER].replace('if ctx != null and ctx.eb_relay_mirrored:','if ctx == null and ctx.eb_relay_mirrored:'),
                     self.sources[OWNER].replace('func onPrepare():','func onPrepare(ctx):')):
            p=F.Program(self.parser,dict(self.sources,**{OWNER:text}),self.identities)
            with self.assertRaises(T.Unsupported):C.Compiler(p,self.contract)

if __name__=='__main__':unittest.main()
