"""Actual Main/Source Ring bridge checks; no Native or corpus scan.

Only the two real Ring registrations are generated, once per test process.
Generated C++ is inspected as text; Runtime packed-entry acceptance and battle
equivalence remain the centrally managed component/DLL obligations.
"""
import copy
import json
from pathlib import Path
import re
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import state_layout as S
import compile_rules as C
import ring_bridge_policy as R

HERE=Path(__file__).resolve().parent
OWNER=R.OWNER
INNER=OWNER+'::RingEffect'
OBSERVER_SECTIONS=('fields','attributes','field_source_bindings','attribute_source_bindings',
    'calls','static_calls','literal_calls','literal_methods','entry_points','entries',
    'helper_signatures','timer_factories','literal_callback_fanouts','literal_bus_connections')

def walk_ir(value):
    if isinstance(value,dict):
        yield value
        for child in value.values():yield from walk_ir(child)
    elif isinstance(value,(list,tuple)):
        for child in value:yield from walk_ir(child)

def cpp_body(cpp,name):
    """Select an emitted definition, skipping any forward declaration."""
    match=re.search(r'\b'+re.escape(name)+r'\([^;\n]*\)\s*\{',cpp)
    if match is None:raise AssertionError('generated definition missing: '+name)
    start=match.end()-1;depth=0
    for end in range(start,len(cpp)):
        if cpp[end]=='{':depth+=1
        elif cpp[end]=='}':
            depth-=1
            if depth==0:return cpp[match.start():end+1]
    raise AssertionError('generated definition unbalanced: '+name)

class RingBridgeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program=F.load_program()
        cls.main=json.loads((HERE/'host_contract.json').read_bytes())
        cls.generated=None

    def config(self):
        # Keep the real Main's actual bindings/signatures/typed families. Only
        # the derived bridge certificate is rebuilt from the same real Source.
        cfg=copy.deepcopy(self.main)
        cfg[R.POLICY]=R.make_policy(self.program)
        return json.loads(json.dumps(cfg))

    def source_variant(self,source):
        inputs=dict(self.program.sources);inputs[OWNER]=source
        return F.Program(self.program.parser,inputs,self.program.identities)

    def build_two(self):
        if type(self).generated is None:
            cfg=self.config();cfg['target_item_ids']=[273,459]
            type(self).generated=C.build(self.program,cfg)
        return type(self).generated

    def test_main_json_roundtrip_and_exact_current_certificate(self):
        # This assertion also catches a stale Main after a helper hash refresh;
        # rebuilding the certificate in config() must not hide that defect.
        actual=R.make_policy(self.program)
        self.assertEqual(self.main[R.POLICY],json.loads(json.dumps(actual)))
        cfg=json.loads(json.dumps(self.main))
        self.assertEqual(R.validate(self.program,cfg),actual)
        C.Compiler(self.program,cfg)
        self.assertEqual(cfg['views']['effect_ref'],{'cpp':'ring_effects::EffectRef'})
        self.assertEqual(cfg['entry_points']['setCraftedEffects'],
                         {'args':['packed_ring_effect_view'],'result':'void'})
        self.assertEqual(cfg['views']['packed_ring_effect_view']['cpp'],
                         'std::span<const abi::PackedEffect>')

    def test_constructor_enum_name_member_and_inner_init_shadows_rejected(self):
        source=self.program.sources[OWNER]
        variants={
            'outer_enum_name':source.replace('extends Item\n',
                'extends Item\nenum RingEffect { Shadow = 0 }\n',1),
            'outer_enum_member':source.replace('extends Item\n',
                'extends Item\nenum OtherEnum { RingEffect = 0 }\n',1),
            'inner_init':source.replace('class RingEffect:\n',
                'class RingEffect:\n\tfunc _init():\n\t\ttriggerType = 2\n\t\tstackType = 999\n\n',1)}
        for name,modified in variants.items():
            self.assertNotEqual(modified,source)
            with self.subTest(name=name),self.assertRaises(T.Unsupported):
                # Rebuilding a policy cannot certify the changed constructor.
                R.make_policy(self.source_variant(modified))

    def test_initializer_alias_reflection_and_new_table_readers_rejected(self):
        source=self.program.sources[OWNER]
        for initializer in ('stackToTypes','self.stackToTypes','get("stackToTypes")'):
            changed=source.replace('var effects: Array',
                'var projectedAlias = '+initializer+'\nvar effects: Array',1)
            with self.subTest(initializer=initializer),self.assertRaises(T.Unsupported):
                R.make_policy(self.source_variant(changed))
        for tail in ('\nfunc observeTable():\n\treturn stackToTypes\n',
                     '\nfunc mutateTable():\n\tstackToTypes[101] = 0\n'):
            with self.subTest(tail=tail),self.assertRaises(T.Unsupported):
                R.make_policy(self.source_variant(source+tail))

    def test_literal_static_entry_and_all_contract_observer_inventory_rejected(self):
        for section in OBSERVER_SECTIONS:
            cfg=self.config()
            cfg.setdefault(section,{})['fixture::observer']={
                'source_field':OWNER+'::stackToTypes','args':[],'result':'i64'}
            with self.subTest(section=section),self.assertRaisesRegex(T.Unsupported,'contract observer'):
                R.validate(self.program,cfg)

    def test_default_off_foreign_owner_leaf_and_cloned_factory_are_not_admitted(self):
        fn=self.program.method(OWNER,'randEffects')[1]
        factory=next(n for n,_,_ in F.walk(fn) if type(n).__name__=='CallExpr' and
                     F.symbol_path(n.callee)=='RingEffect.new')
        for mode in ('absent','disabled'):
            cfg=self.config()
            if mode=='absent':cfg.pop(R.POLICY)
            else:cfg[R.POLICY]['enabled']=False
            lowerer=T.Lowerer(self.program,OWNER,cfg);lowerer.current_method='randEffects'
            with self.subTest(mode=mode),self.assertRaises(T.Unsupported):
                R.lower(lowerer,factory,'$.actual_factory')
        cfg=self.config()
        foreign=T.Lowerer(self.program,'gd_core_items/Banana.gd',cfg)
        self.assertIsNone(R.lower(foreign,factory,'$.foreign'))
        with self.assertRaises(T.Unsupported):foreign.expr(factory,'$.foreign')
        lowerer=T.Lowerer(self.program,OWNER,cfg);lowerer.current_method='randEffects'
        with self.assertRaisesRegex(T.Unsupported,'actual Source allocation sites'):
            R.lower(lowerer,copy.deepcopy(factory),'$.clone')
        lowerer.leaf='gd_core_items/Item.gd'
        with self.assertRaisesRegex(T.Unsupported,'actual leaf'):
            R.lower(lowerer,factory,'$.wrong_leaf')

    def test_real_annotated_fields_initialize_fresh_headers_not_null(self):
        cfg=self.config();fields=[OWNER+'::'+name for name in R.FIELDS]
        candidates=T.field_candidates(self.program,contract=cfg,owner_scope={OWNER})
        plan=S.plan_layout(self.program,{273:OWNER,459:OWNER},fields,
                           candidates=candidates,contract=cfg)
        self.assertEqual(plan.fields[OWNER+'::effects'].initial_kind,'Array')
        self.assertEqual(plan.fields[OWNER+'::effectDict'].initial_kind,'Dict')
        self.assertEqual(plan.fields[OWNER+'::effects'].initial_value.op,'ring_empty')
        self.assertEqual(plan.fields[OWNER+'::effectDict'].initial_value.op,'ring_empty')
        self.assertEqual(plan.fields[OWNER+'::ringTypes'].initial_value.op,'array_literal')
        cpp=plan.initialization_cpp(OWNER)
        self.assertEqual(cpp.count('h.rule_ring_effect_array_empty()'),1)
        self.assertEqual(cpp.count('h.rule_ring_effect_map_empty()'),1)
        self.assertIn('h.rule_int_array_empty()',cpp)
        allocated=plan.allocate_actual([273,459,273])
        self.assertEqual(allocated['initialized_objects'],3)
        self.assertEqual(allocated['local_slots'],[0,1,2])

    def test_effect_foreach_uses_stable_capture_and_its_own_namespace(self):
        report,cpp=self.build_two()
        for name in ('onCombatStart','doCooldownEffect','onDamaged','onOppoDamaged'):
            fn=next(row for row in report['methods'] if row['owner']==OWNER and row['name']==name)
            loops=[row for row in walk_ir(fn['body']) if row.get('op')=='for_view' and
                   row.get('view',{}).get('ring_array_capture') is True]
            self.assertEqual(len(loops),1,name)
            self.assertEqual(loops[0]['sequence']['type'],'effect_array')
            self.assertEqual(loops[0]['view']['element'],'effect_ref')
            body=cpp_body(cpp,fn['cpp_name'])
            self.assertEqual(body.count('h.rule_ring_effect_array_capture('),1,name)
            self.assertIn('ring_effects::captured_at_assume_in_range(',body)
            self.assertRegex(body,r'const std::uint32_t t\d+ = t\d+\.length;')
            self.assertIn('ring_effects::EffectRef v_effect = ',body)
            self.assertNotIn('arrays::captured_at_assume_in_range(',body)
            self.assertNotIn('h.rule_array_capture(',body)

    def test_stack_type_table_is_exact_source_int_output(self):
        cfg=self.config();source_field=self.program.fields(OWNER)['stackToTypes'][1]
        literal=T.Lowerer(self.program,OWNER,{})
        entries=[]
        for key,val in source_field.init.pairs:
            left,right=literal.expr(key,'$.key'),literal.expr(val,'$.value')
            self.assertEqual((left.type,right.type),('i64','i64'))
            entries.append([left.data,right.data])
        self.assertEqual(cfg[R.POLICY]['stack_to_types'],entries)
        self.assertEqual(sorted(entries),[[101,26],[102,22],[103,24],[104,26],[105,23],
                                        [106,22],[107,27],[108,26],[109,25],[110,28]])
        self.assertNotIn(100,[key for key,value in entries])
        self.assertEqual((HERE/'ring_type_table.hpp').read_text(encoding='utf-8'),R.table_header(entries))
        compiler=C.Compiler(self.program,cfg);lowerer=C.SessionLowerer(compiler,OWNER,OWNER)
        lowerer.current_method='sortEffects';lowerer.locals['effect']='effect_ref'
        node=next(n.init for n,_,_ in F.walk(self.program.method(OWNER,'sortEffects')[1])
                  if type(n).__name__=='VarStmt' and n.name=='newType')
        result=lowerer.expr(node,'$.actual_newType')
        self.assertEqual(result.type,'i64')
        code='\n'.join(T.CppEmitter(compiler.contract).expr(result,'')[0])
        self.assertEqual(code.count('h.rule_ring_stack_type('),1)
        self.assertLess(code.index('h.rule_ring_effect_stack('),code.index('h.rule_ring_stack_type('))

    def test_shared_is_buff_is_generated_only_in_exact_ring_caller_context(self):
        cfg=self.config();compiler=C.Compiler(self.program,cfg)
        core='gd_core/CoreConst.gd';fn=self.program.method(core,'isBuff')[1]
        self.assertFalse(R.core_method_allowed(compiler,OWNER,core,'isBuff',['i64'],fn))
        compiler.active.add((OWNER,OWNER,'giveStacksFromEffect',('effect_ref','event')))
        self.assertTrue(R.core_method_allowed(compiler,OWNER,core,'isBuff',['i64'],fn))
        for leaf,owner,name,args in [('gd_core_items/Banana.gd',core,'isBuff',['i64']),
            (OWNER,core,'isBuff',['f64']),(OWNER,core,'other',['i64'])]:
            self.assertFalse(R.core_method_allowed(compiler,leaf,owner,name,args,fn))
        changed=copy.deepcopy(fn);changed.body[0].expr.left.op='>'
        with self.assertRaises(T.Unsupported):
            R.core_method_allowed(compiler,OWNER,core,'isBuff',['i64'],changed)
        report,cpp=self.build_two()
        selected=[row for row in report['source_methods'] if row['owner']==core and row['name']=='isBuff']
        self.assertEqual(len(selected),1)
        self.assertFalse(selected[0]['host_atom'])
        self.assertEqual(selected[0]['leaf'],OWNER)

    def test_two_actual_rules_close_source_without_native_or_cold_entry_claim(self):
        report,cpp=self.build_two()
        self.assertEqual([row['item_id'] for row in report['items']],[273,459])
        self.assertEqual(set(report['body_closed_item_ids']),{273,459},
                         [(row['item_id'],row['blocked']) for row in report['items']])
        self.assertFalse(report['native_passed'])
        self.assertIn('h.rule_ring_effect_new()',cpp)
        self.assertIn('h.rule_ring_effect_dict_append(',cpp)
        print(json.dumps({'scope':'actual Main/Source target273+459 only;one pure generation',
            'body_closed_item_ids':report['body_closed_item_ids'],'native_passed':False,
            'runtime_cold_entry_certified':False}))

if __name__=='__main__':unittest.main()
