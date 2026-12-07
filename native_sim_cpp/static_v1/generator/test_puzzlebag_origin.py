"""Exact PuzzlebagT Event provenance/caller/field proofs; no Native tests."""
import copy
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import compile_rules as C
import source_origin_policy as P

HERE=Path(__file__).resolve().parent

def values(value):
    if isinstance(value,T.Value):
        yield value
        for child in value.children:yield from values(child)
    elif isinstance(value,dict):
        for child in value.values():yield from values(child)
    elif isinstance(value,(tuple,list)):
        for child in value:yield from values(child)

class PuzzlebagOriginTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program=F.load_program()
        cls.main=json.loads((HERE/'host_contract.json').read_bytes())
        cls.fragment=json.loads((HERE/'puzzlebag_origin_contract.json').read_bytes())

    def config(self):
        cfg=copy.deepcopy(self.main)
        cfg['typed_dicts']['fields'].update(copy.deepcopy(self.fragment['typed_dicts']['fields']))
        cfg[P.PUZZLE_SECTION]=copy.deepcopy(self.fragment[P.PUZZLE_SECTION])
        return cfg

    def lowerer(self,cfg=None):
        compiler=C.Compiler(self.program,self.config() if cfg is None else cfg)
        lowerer=C.SessionLowerer(compiler,P.PUZZLE,P.PUZZLE)
        lowerer.current_method='onBuffChanged'
        lowerer.locals.update(amount='i64',event='event')
        return compiler,lowerer

    def node(self,program=None):
        return P._puzzle_shape(program or self.program)[0]

    def test_actual_callback_keeps_short_circuit_saved_alias_and_refund_math(self):
        compiler=C.Compiler(self.program,self.config())
        ir=compiler.compile(P.PUZZLE,P.PUZZLE,'onBuffChanged',['i64','event'],'void')
        calls=[v for v in values(ir['body']) if v.op=='call' and
               v.data.get('key')=='item_array::source_origin_in']
        self.assertEqual(len(calls),1)
        membership=calls[0]
        self.assertTrue(membership.data['args_before_receiver'])
        self.assertEqual(membership.children[0].op,'field')
        self.assertEqual(membership.children[0].data,P.PUZZLE_FIELD)
        self.assertEqual(membership.children[1].data['key'],'event::origin')
        self.assertEqual(membership.children[1].children[0].data,'event')
        cpp=T.CppEmitter(compiler.contract).method(ir)
        self.assertLess(cpp.index('numeric::lt'),cpp.index('h.rule_event_used_param('))
        self.assertLess(cpp.index('h.rule_event_used_param('),cpp.index('h.rule_event_origin('))
        self.assertLess(cpp.index('h.rule_event_origin('),cpp.index('h.rule_source_origin_in_items('))
        self.assertIn('numeric::mul',cpp);self.assertIn('numeric::round',cpp)
        self.assertIn('numeric::as_int',cpp)
        self.assertNotIn('rule_source_origin_ref(',cpp)
        self.assertNotIn('rule_origin_as_item',cpp)
        self.assertNotIn('rule_affected_inside(',cpp) # saved header, no new query
        gain=next(v for v in values(ir['body']) if v.op=='call' and
                  v.data.get('key')=='gd_core/CoreItem.gd::giveStacks')
        self.assertEqual(gain.children[-1].type,'event')
        self.assertEqual(gain.children[-1].data,'event')

    def test_original_mecha_and_piercing_consumers_and_proofs_remain_independent(self):
        cfg=self.config()
        self.assertEqual(cfg[P.SECTION],self.main[P.SECTION])
        compiler=C.Compiler(self.program,cfg)
        mecha=compiler.compile(P.MECHA,P.MECHA,'onOpponentDamaged',['damage_result'],'void')
        cpp=T.CppEmitter(compiler.contract).method(mecha)
        self.assertIn('rule_source_origin_ref(',cpp)
        self.assertIn('rule_source_origin_in_items(',cpp)
        self.assertNotIn('rule_event_origin(',cpp)
        piercing=compiler.compile(P.PIERCING,P.PIERCING,'onItemAttacks',['damage_result'],'void')
        self.assertIn('rule_source_origin_remove_block_item_signal(',T.CppEmitter(compiler.contract).method(piercing))
        # Removing old inventories must still fail even with the new policy.
        cfg[P.SECTION]['primitive_files']=[]
        with self.assertRaisesRegex(T.Unsupported,'proof inventory'):
            C.Compiler(self.program,cfg).compile(P.MECHA,P.MECHA,'onOpponentDamaged',['damage_result'],'void')

    def test_json_roundtrip_and_complete_event_factory_cache_inventory(self):
        cfg=json.loads(json.dumps(self.config()))
        expected=P.validate_puzzlebag(self.program,cfg)
        self.assertEqual(expected,self.fragment[P.PUZZLE_SECTION])
        self.assertEqual(expected['registered_kinds'],[348])
        writes=expected['origin_writers']
        self.assertEqual([(r[0],r[1]) for r in writes if r[0]==P.EVENT],[(P.EVENT,'_init')])
        self.assertEqual(len(writes),4) # three mutable DamageSource writers stay allowed
        self.assertEqual(len(expected['saved_array_writers']),1)
        self.assertEqual(set(expected['origin_domains']),{
            'Item identity (including Gem object)','Character0','Character1','Null','enum/stack tag'})
        for row in expected['primitive_files']:
            self.assertEqual(F.sha((F.ROOT/row['path']).read_bytes()),row['sha256'])
        self.assertFalse(self.fragment['native_passed'])
        self.assertFalse(self.fragment['automatic_admission'])
        self.assertEqual(self.fragment['mandatory_runtime_integration'][0]['status'],
                         'PENDING;not certified by this Source membership seam')

    def test_wrong_caller_leaf_method_clone_shadow_or_payload_rejected(self):
        for change in ('owner','leaf','method','clone','field_local','event_type','amount_type'):
            _,lowerer=self.lowerer();node=self.node()
            left=lowerer.expr(node.left,'$.left');right=lowerer.expr(node.right,'$.right')
            if change=='owner':lowerer.owner=P.MECHA
            elif change=='leaf':lowerer.leaf='gd_core_items/Item.gd'
            elif change=='method':lowerer.current_method='onPrepare'
            elif change=='clone':node=copy.deepcopy(node)
            elif change=='field_local':lowerer.locals['affectedInside']='item_array'
            elif change=='event_type':lowerer.locals['event']='damage_result'
            else:lowerer.locals['amount']='f64'
            with self.subTest(change=change),self.assertRaises(T.Unsupported):
                P._puzzle_membership(lowerer,node,left,right,'$.wrong')

    def test_changed_actual_source_bytes_new_writer_or_field_declaration_rejected(self):
        original=self.program.sources[P.PUZZLE]
        variants={
            'comment':(P.PUZZLE,original+'\n# actual byte drift\n'),
            'field_tag':(P.PUZZLE,original.replace('var affectedInside: Array','var affectedInside',1)),
            'field_local':(P.PUZZLE,original.replace('func onBuffChanged(amount, event):',
                'func onBuffChanged(amount, event):\n\tvar affectedInside = []',1)),
            'new_event_writer':(P.EVENT,self.program.sources[P.EVENT]+'\nfunc rewriteOrigin(value):\n\torigin = value\n')}
        for name,(owner,modified) in variants.items():
            sources=dict(self.program.sources);sources[owner]=modified
            program=F.Program(self.program.parser,sources,self.program.identities)
            with self.subTest(name=name),self.assertRaises(T.Unsupported):
                P.validate_puzzlebag(program,self.config())
        # Stale identities metadata cannot conceal a changed unrelated source.
        sources=dict(self.program.sources);sources['gd_core_items/Banana.gd']+='\n# foreign byte drift\n'
        program=F.Program(self.program.parser,sources,self.program.identities)
        with self.assertRaisesRegex(T.Unsupported,'proof differs'):
            P.validate_puzzlebag(program,self.config())

    def test_proof_removal_binding_and_producer_drift_rejected(self):
        for change in ('disabled','primitive_missing','runtime_missing','method_missing','field_missing',
                       'origin_getter','origin_field','array_getter','bag_prepare','fanout','used_getter',
                       'carry_missing','carry_writer'):
            cfg=self.config();policy=cfg[P.PUZZLE_SECTION]
            if change=='disabled':policy['enabled']=False
            elif change=='primitive_missing':policy['primitive_files'].pop()
            elif change=='runtime_missing':policy['runtime_functions'].pop()
            elif change=='method_missing':policy['methods'].pop(next(iter(policy['methods'])))
            elif change=='field_missing':policy['fields'].pop(P.PUZZLE_FIELD)
            elif change=='origin_getter':cfg['attributes']['event::origin']['type']='item'
            elif change=='origin_field':cfg['attribute_source_bindings']['event::origin']['field_ast_sha256']='0'*64
            elif change=='array_getter':cfg['calls'][P.BAG+'::getAffectedItemsInside']['cpp']='h.fresh_query({self})'
            elif change=='bag_prepare':cfg['calls'][P.BAG+'::prepare']['dispatches']=[]
            elif change=='fanout':cfg['literal_callback_fanouts']['gd_core/CoreItem.gd::connectToCharacterBuffs']['payload'][0]='f64'
            elif change=='used_getter':cfg['event_used_param']['cpp']='h.always_used({recv})'
            elif change=='carry_missing':cfg['typed_dicts']['fields'].pop(P.PUZZLE_CARRY)
            else:cfg['typed_dicts']['fields'][P.PUZZLE_CARRY]['writers'].pop(P.PUZZLE+'::onBuffChanged')
            with self.subTest(change=change),self.assertRaises(T.Unsupported):
                P.validate_puzzlebag(self.program,cfg)

    def test_host_injected_or_modified_saved_field_binding_is_rejected(self):
        for change in ('host_slot','used_binding'):
            cfg=self.config()
            if change=='host_slot':cfg.setdefault('fields',{})[P.PUZZLE_FIELD]={
                'type':'item_array','cpp':'h.fake_inside()','storage':'host'}
            _,lowerer=self.lowerer(cfg);node=self.node()
            left=lowerer.expr(node.left,'$.left');right=lowerer.expr(node.right,'$.right')
            if change=='used_binding':lowerer.used_fields[P.PUZZLE_FIELD]['cpp']='h.fake_inside()'
            with self.subTest(change=change),self.assertRaisesRegex(T.Unsupported,'field binding'):
                P.membership(lowerer,node,left,right,'$.membership')

    def test_new_policy_does_not_open_writable_origins_or_foreign_event_arrays(self):
        cfg=self.config();cfg['attributes']['event::origin']['write']={'coerce':'i64','cpp':'h.retarget({value})'}
        with self.assertRaises(T.Unsupported):P.make_puzzlebag_policy(self.program,cfg)
        cfg=self.config();cfg.setdefault('calls',{})['event::setOrigin']={
            'args':['item'],'result':'void','cpp':'h.retarget({recv},{arg0})'}
        with self.assertRaisesRegex(T.Unsupported,'mutation'):
            P.make_puzzlebag_policy(self.program,cfg)
        _,lowerer=self.lowerer();node=self.node()
        right=lowerer.expr(node.right,'$.right')
        source_origin=T.Value('origin','call',[],{'key':'damage_source::origin'})
        with self.assertRaisesRegex(T.Unsupported,'exact Event-origin'):
            P.membership(lowerer,node,source_origin,right,'$.foreign_producer')

    def test_real_callback_rejects_host_or_foreign_carry_even_when_proof_is_remade(self):
        canonical=C.Compiler(self.program,self.config()).scalar_binding(P.PUZZLE,P.PUZZLE_CARRY)
        foreign=copy.deepcopy(canonical)
        foreign.update(state='ScalarState_Foreign',member='foreignCarry',
                       leaf_tag='ScalarLeaf_Foreign',cpp='h.foreign_carry()')
        for name,binding in (
                ('host',{'type':'float_dict','cpp':'h.fake_carry()','storage':'host'}),
                ('foreign_declaring_slot',foreign)):
            cfg=self.config();cfg.setdefault('fields',{})[P.PUZZLE_CARRY]=binding
            with self.subTest(name=name,entry='real_callback'),self.assertRaisesRegex(T.Unsupported,'carry field binding'):
                C.Compiler(self.program,cfg).compile(P.PUZZLE,P.PUZZLE,'onBuffChanged',['i64','event'],'void')
            with self.subTest(name=name,entry='remake_proof'),self.assertRaisesRegex(T.Unsupported,'carry field binding'):
                P.make_puzzlebag_policy(self.program,cfg)

    def test_actual_target348_source_generation_only_once(self):
        cfg=self.config();cfg['target_item_ids']=[348]
        report,cpp=C.build(self.program,cfg)
        self.assertEqual(report['body_closed_item_ids'],[348],report['items'][0]['blocked'])
        self.assertFalse(report['native_passed'])
        self.assertIn('rule_source_origin_in_items(',cpp)
        print(json.dumps({'scope':'actual348 Source only;one targeted generation',
            'body_closed_item_ids':report['body_closed_item_ids'],'native_passed':False,
            'shared_unplaced_bag_and_nullable_observer':'pending'}))

if __name__=='__main__':unittest.main()
