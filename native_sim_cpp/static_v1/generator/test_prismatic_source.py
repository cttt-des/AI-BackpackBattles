"""TEXT DRAFT. Root must inject its existing Program for Program tests.

No loader/factory runs at import;no normal Compiler/target/Native is used.
IR unit doubles cover only the six private expression boundaries,not a whole
leaf,collector dispatch,or publication reachability proof by simulation.
"""
import copy,json,types,unittest
from pathlib import Path
from unittest.mock import patch
import frontend as F
import typed_pass as T
import prismatic_source_policy as P
G=Path(P.__file__).parent

class PrismaticTextTests(unittest.TestCase):
    def main(self):return json.loads((G/'host_contract.json').read_bytes())
    def test_current_raw_Main_and_canonical_missing_or_changed_metadata(self):
        main=self.main();P.guard_contract(main)
        for section,key,row in P._STATIC['bindings']:
            bad=copy.copy(main);bad[section]=dict(main.get(section,{}));bad[section].pop(key)
            with self.subTest(section=section,key=key,mode='missing'),self.assertRaises(T.Unsupported):P.guard_contract(bad)
            bad=copy.copy(main);bad[section]=dict(main.get(section,{}));altered=copy.deepcopy(row)
            target=altered[0]if isinstance(altered,list)else altered;target['review_extra_metadata']=True;bad[section][key]=altered
            with self.subTest(section=section,key=key,mode='extra'),self.assertRaises(T.Unsupported):P.guard_contract(bad)
    def test_Host_alias_entry_cold_and_field_injection_rejected(self):
        main=self.main()
        for section in P.SECTIONS:
            for owner,methods in P._STATIC['protected_methods'].items():
                for method in methods:
                    for form in ('qualified','source_method','owner','bare','item'):
                        bad=copy.copy(main);bad[section]=dict(main.get(section,{}));key=owner+'::'+method;row={'args':[],'result':'void','cpp':'h.review_reenter_before_publication()'}
                        if form=='source_method':key='review_foreign';row['source_method']=owner+'::'+method
                        elif form=='owner':key='review_foreign';row.update(owner=owner,method=method)
                        elif form=='bare':key=method
                        elif form=='item':key='item::'+method
                        bad[section][key]=row
                        with self.subTest(section=section,owner=owner,method=method,form=form),self.assertRaises(T.Unsupported):P.guard_contract(bad)
        for method in P._STATIC['classes'][P.OWNER]['methods']:
            bad=copy.copy(main);bad['entry_points']=dict(main['entry_points']);bad['entry_points']['review_entry']={'method':method,'args':[],'result':'void'}
            with self.assertRaises(T.Unsupported):P.guard_contract(bad)
        for section in ('fields','attributes'):
            for field in P._STATIC['own_fields']:
                bad=copy.copy(main);bad[section]=dict(main.get(section,{}));bad[section][P.OWNER+'::'+field]={'type':'i64','cpp':'h.review_fake_field()'}
                with self.assertRaises(T.Unsupported):P.guard_contract(bad)
        for key in ('ceil','builtin::ceil','math::ceil',P.OWNER+'::ceil'):
            bad=copy.copy(main);bad['calls']=dict(main['calls']);bad['calls'][key]={'args':['f64'],'result':'f64','cpp':'h.review_reenter_before_publication()'}
            with self.subTest(intrinsic_alias=key),self.assertRaises(T.Unsupported):P.guard_contract(bad)
        bad=copy.deepcopy(main);bad['views'][P.FAMILY]={'cpp':'ForeignSnapshot'}
        with self.assertRaises(T.Unsupported):P.guard_contract(bad)
    def test_dynamic_writer_and_parameter_transport_before_remake(self):
        main=self.main();P.guard_contract(main)
        for key in (P.CORE+'::addDynamicType',P.CORE+'::removeDynamicType','item::addDynamicType','item::removeDynamicType'):
            bad=copy.copy(main);bad['calls']=dict(main['calls']);row=copy.deepcopy(main['calls'][key])
            for variant in row if isinstance(row,list)else[row]:variant['cpp']='(h.review_Sword_attack_before_publication(),void())'
            bad['calls'][key]=row
            with self.subTest(writer=key),self.assertRaises(T.Unsupported):P.guard_contract(bad)
        for key,expected in P._STATIC['param_protocol'].items():
            bad=copy.copy(main);bad[key]=False if type(expected)is bool else 'h.review_ready_parameter_reentry()'
            with self.subTest(parameter=key),self.assertRaises(T.Unsupported):P.guard_contract(bad)
        for token in ('speed','lifesteal','dam','debuffs'):
            bad=copy.deepcopy(main);bad['param_keys'][token]='cold'
            for mode,value in (('raw',bad),('normalized',T.normalize_contract(bad))):
                with self.subTest(parameter_token=token,mode=mode),self.assertRaises(T.Unsupported):P.guard_contract(value)
        bad=copy.copy(main);bad['mutable_param_layout_authenticated']=1
        with self.assertRaises(T.Unsupported):P.guard_contract(bad)
        for key in P._STATIC['dynamic_runtime_dependencies']:
            bad=copy.copy(main);bad['runtime_table_dependencies']=dict(main['runtime_table_dependencies'])
            value=copy.deepcopy(main['runtime_table_dependencies'][key]);value['cpp']='h.review_preserve_args_but_attack()'
            bad['runtime_table_dependencies'][key]=value
            with self.subTest(dispatch_dependency=key),self.assertRaises(T.Unsupported):P.guard_contract(bad)
    def test_exact_independent_six_paths_and_fresh_EMPTY_contract(self):
        expected=[('onPrepare','$.body[0].val'),('onPrepare','$.body[1].branches[0].condition.left'),
          ('onPrepare','$.body[1].branches[0].body[0].expr.args[0].left.left'),
          ('onPreDealDamage_early','$.body[0].branches[0].body[0].expr.args[0].right'),
          ('onPreDealDamage_early','$.body[0].branches[0].body[1].branches[0].condition.args[0].right'),
          ('onPreDealDamage_late','$.body[0].expr.args[0].args[0].right')]
        self.assertEqual([(r['method'],P.lower_path(r['path']))for r in P._STATIC['nodes'].values()],expected)
        self.assertEqual([r['key']for r in P._STATIC['nodes'].values()if r['kind']=='count'],
          ['CoreConst.Type.Magic','CoreConst.Type.Magic','CoreConst.Type.Holy','CoreConst.Type.Dark','CoreConst.Type.Vampiric'])
        self.assertEqual(P.INITIAL_KIND,'FreshEmptyDictionaryUnobservableUntilPublished')
        ctor=next(r for r in P._STATIC['frozen_functions']if '::init_fields('in r['marker'])
        self.assertIn('GdDict::create',P.cpp_function(ctor['path'],ctor['marker']))
    def test_existing_integer_index_emitter_only_has_no_new_math(self):
        cfg=self.main();field=T.Value(P.FAMILY,'constant',data='type_counts::Snapshot{}')
        binding={'args':[],'result':'i64','cpp':'h.template rule_type_count_snapshot_at<23>({recv})'}
        value=T.Value('i64','call',[field],{'key':'projection::prismatic_count_at','receiver':True,'binding':binding})
        lines,result=T.CppEmitter(cfg).expr(value,'');code='\n'.join(lines)
        self.assertIn('rule_type_count_snapshot_at<23>',code);self.assertNotIn('numeric::',code)
        self.assertNotIn('F64',code);self.assertNotIn('stop(',code);self.assertIsNotNone(result)
    def test_static_protocol_type_and_observer_pins_are_real(self):
        P.check_static()
        for suffix in ('catalog/catalog.hpp','runtime/startup_runtime.hpp','runtime/lifecycle.hpp','runtime/assembly_observation.hpp'):
            self.assertTrue(any(path.endswith(suffix)for path in P._STATIC['files']))
        source=(F.NATIVE/P.OWNER).read_text(encoding='utf8')
        self.assertIn('var affectedTypes: Dictionary',source);self.assertNotIn('var affectedTypes = null',source)
        self.assertIn('heal(ceil(damageRes.damage * getP_m("lifesteal") / 100.0 * affectedTypes[CoreConst.Type.Vampiric]))',source)
        self.assertEqual(P._STATIC['count_binding'],self.main()['calls'][P.CORE+'::countTypes'])

class PrismaticExistingProgramTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program=globals().get('_PROGRAM')
        if cls.program is None:raise unittest.SkipTest('Root existing Program/factory permission pending;never load another Program')
        cls.main=globals().get('_MAIN')or json.loads((G/'host_contract.json').read_bytes())
        cls.fragment=globals().get('_FRAGMENT')or P.make_fragment(cls.program,cls.main)
        cls.cfg=copy.deepcopy(cls.main);cls.cfg[P.POLICY]=cls.fragment[P.POLICY]
        cls.selected=P.validate(cls.program,cls.cfg)
    def test_true_raw_normalize_and_JSON_roundtrip_without_Main_snapshot(self):
        self.assertEqual(json.loads(json.dumps(self.fragment)),self.fragment)
        self.assertEqual(P.make_policy(self.program,self.cfg),self.cfg[P.POLICY])
        normalized=T.normalize_contract(self.cfg);P.validate(self.program,normalized)
        unrelated=copy.deepcopy(self.cfg);unrelated['review_unrelated_note']='metadata permitted'
        unrelated.setdefault('calls',{})['foreign::review_unrelated']={'args':[],'result':'i64','cpp':'I64{0}'}
        self.assertEqual(P.make_policy(self.program,unrelated),self.cfg[P.POLICY])
        self.assertEqual(len(self.selected['selected']),6)
        self.assertEqual(P.field_candidate(self.program,self.cfg,P.FIELD)['inferred_type'],P.FAMILY)
        initial=P.initializer(self.program,self.cfg,P.FIELD,P.FAMILY)
        self.assertEqual((initial.type,initial.op,initial.data),(P.FAMILY,'constant','type_counts::Snapshot{}'))
        self.assertIsNone(P.field_candidate(self.program,self.cfg,P.OWNER+'::holyDam'))
    def lowerer(self,row,cfg=None,**changes):
        # Unit IR fixture;this does not pretend to execute the real collector.
        binding={'type':P.FAMILY,'cpp':'h.review_published_snapshot()'};effects=[]
        session=types.SimpleNamespace(_prismatic_source_nodes=self.selected,automatic_scalar_state=True,host_calls=set(),
          scalar_binding=lambda leaf,key:binding,require_host_dependencies=lambda *args:effects.append(args))
        def expr(node,path):
            if row['kind']=='publish':return T.Value('item_array','local',data='original_evaluated_argument')
            return T.Value(P.FAMILY,'field',data=P.FIELD)
        data=dict(owner=P.OWNER,leaf=P.OWNER,current_method=row['method'],program=self.program,contract=cfg or self.cfg,
          locals={},session=session,used_fields={P.FIELD:binding},expr=expr,require_phase=lambda *args:None)
        data.update(changes);return types.SimpleNamespace(**data)
    def test_all_actual_Sourcebinding_dependencies_and_guard_only_absence(self):
        actual=P.source_binding_inventory(self.program)
        self.assertEqual(actual,P._STATIC['source_binding_specs'])
        self.assertEqual(set(self.fragment['source_bindings']),{P.POLICY+'::'+key for key in actual})
        for key,row in actual.items():
            owner,method=key.rsplit('::',1);resolved=self.program.method(owner,method)
            self.assertIsNotNone(resolved);self.assertEqual(resolved[0],row['source'])
        absent=P.CORE+'::canAffect_global'
        self.assertEqual(set(P._STATIC['guard_only_absent_Source']),{absent})
        self.assertIsNone(self.program.method(P.CORE,'canAffect_global'))
        for section in P.SECTIONS:
            bad=copy.copy(self.cfg);bad[section]=dict(self.cfg.get(section,{}));bad[section][absent]={'args':['item'],'result':'bool','cpp':'true'}
            with self.subTest(section=section),self.assertRaises(T.Unsupported):P.guard_contract(bad)
        # Only the one literal guard-only absence may be skipped.
        original=self.program.method
        def missing(owner,method):
            if (owner,method)==(P.CORE,'prepare'):return None
            return original(owner,method)
        with patch.object(self.program,'method',missing),self.assertRaises(T.Unsupported):P.source_binding_inventory(self.program)
    def test_six_private_expression_IR_leaves_all_Source_bodies_unchanged(self):
        before={n:P.digest(self.program.method(P.OWNER,n)[1])for n in P._STATIC['classes'][P.OWNER]['methods']}
        seen=[]
        for row in self.selected['selected'].values():
            l=self.lowerer(row);value=P.lower(l,row['node'],row['lower_path'])
            if row['kind']=='publish':
                self.assertEqual(value.type,P.FAMILY);self.assertEqual(value.data['binding'],P._STATIC['count_binding'])
                self.assertEqual(value.children[0].data,'original_evaluated_argument')
            else:
                self.assertEqual(value.type,'i64');self.assertEqual(value.children[0].data,P.FIELD)
                slot=P._STATIC['slots'][row['key'].rsplit('.',1)[-1]]
                self.assertEqual(value.data['binding']['cpp'],'h.template rule_type_count_snapshot_at<'+str(slot)+'>({recv})')
                self.assertEqual(value.data['binding']['emits_signals'],[]);seen.append(slot)
        self.assertEqual(seen,[23,23,22,25,24])
        self.assertEqual(before,{n:P.digest(self.program.method(P.OWNER,n)[1])for n in before})
    def test_off_missing_clone_path_shadow_and_foreign_node_reject(self):
        for row in self.selected['selected'].values():
            for mode in ('off','missing','clone','path','owner','leaf','shadow'):
                cfg=copy.deepcopy(self.cfg);l=self.lowerer(row,cfg);node=row['node'];path=row['lower_path']
                if mode=='off':cfg[P.POLICY]['enabled']=False
                elif mode=='missing':cfg.pop(P.POLICY)
                elif mode=='clone':node=copy.deepcopy(node)
                elif mode=='path':path='$.foreign'
                elif mode=='owner':l.owner=P.CORE
                elif mode=='leaf':l.leaf=P.CORE
                else:l.locals={'affectedTypes':'i64'}
                with self.subTest(kind=row['kind'],mode=mode),self.assertRaises(T.Unsupported):P.lower(l,node,path)
        for mode in ('off','missing'):
            cfg=copy.deepcopy(self.cfg)
            if mode=='off':cfg[P.POLICY]['enabled']=False
            else:cfg.pop(P.POLICY)
            with self.assertRaises(T.Unsupported):P.initializer(self.program,cfg,P.FIELD,P.FAMILY)
    def test_Source_AST_tree_getter_writer_or_qualification_change_rejected(self):
        for mode in ('source','class','tree','getter','unrelated_AST'):
            program=copy.copy(self.program)
            if mode=='source':program.sources=dict(self.program.sources);program.sources[P.OWNER]+='\n# changed\n'
            elif mode=='tree':
                program.by_tree={k:dict(v)for k,v in self.program.by_tree.items()};program.by_tree['gd_core_items']['PrismaticSword']=P.CORE
            else:
                program.classes=dict(self.program.classes)
                owner=P.OWNER if mode=='class'else('gd_core_items/Exclusive/MagicRing.gd'if mode=='getter'else'gd_core_items/Exclusive/AmuletoftheWild.gd')
                program.classes[owner]=copy.deepcopy(program.classes[owner]);program.classes[owner].decl.funcs[0].name='review_drift'
            with self.subTest(mode=mode),self.assertRaises(T.Unsupported):P.nodes(program)
    def test_frozen_protocol_cpp_pin_and_literal_enum_drift_rejected(self):
        actual=P.cpp_function
        def altered(path,marker):
            text=actual(path,marker)
            return text+'\n// changed caller\n'if '::fn_onPrepare('in marker else text
        with patch.object(P,'cpp_function',altered),self.assertRaises(T.Unsupported):P.check_static()
        program=copy.copy(self.program);program.classes=dict(self.program.classes);program.classes[P.CONST]=copy.deepcopy(program.classes[P.CONST])
        enum=next(e for e in program.classes[P.CONST].decl.enums if e.name=='Type');enum.members=list(enum.members);enum.members[23]=('Magic',22)
        with self.assertRaises(T.Unsupported):P.nodes(program)

if __name__=='__main__':unittest.main()
