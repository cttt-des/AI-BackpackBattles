"""Laboratory draft text tests;Program suite requires existing _PROGRAM only.
No Program/factory/target/Native is created by the text suite.
"""
import copy,json,re,types,unittest
from pathlib import Path
import frontend as F
import typed_pass as T
import laboratory_policy as P
G=Path(P.__file__).parent

class LaboratoryTextTests(unittest.TestCase):
    def test_source_initial_EMPTY_and_exact15_Int_constants(self):
        source=(F.NATIVE/P.OWNER).read_text(encoding='utf8')
        self.assertEqual(F.sha(source.encode()),P._STATIC['source_sha256'])
        self.assertIn('var typesDict: Dictionary\n',source)
        self.assertNotIn('var typesDict = null',source)
        entries={k:int(v)for k,v in re.findall(r'"(\w+)":\s*(\d+)',source.split('const params = {',1)[1].split('}',1)[0])}
        self.assertEqual(entries,P._STATIC['params']);self.assertEqual(len(entries),15)
        business=source.split('func doCooldownEffect():',1)[1].split('\nfunc ',1)[0]
        keys=re.findall(r'params\["(\w+)"\]',business)
        self.assertEqual(len(keys),20)
        self.assertEqual([k for k in re.findall(r'typesDict\[CoreConst.Type\.(\w+)\]',business)],list(P.TYPE_KEYS))
        self.assertIn('if phase == 5:\n\t\tonAfterEffectFinished()\n\telse:\n\t\tactivate()',business)
        self.assertNotIn('getState()',source)
    def test_actual_source_constructor_and_no_synthetic_zero_Dict(self):
        P.check_static()
        ctor=next(row for row in P._STATIC['functions']if '::init_fields('in row['marker'])
        code=P.cpp_function(ctor['path'],ctor['marker'])
        line=next(line for line in code.splitlines()if 'f_typesDict ='in line)
        self.assertIn('GdDict::create',line)
        self.assertIn('FreshEmptyDictionaryUnobservableUntilPublished',Path(P.__file__).read_text(encoding='utf8'))
        self.assertEqual(P.FAMILY,'type_counts_snapshot')
        self.assertNotIn('bewitchment::Counts',Path(P.__file__).read_text(encoding='utf8'))
    def test_real_precombat_active_before_publisher_and_readonly_gap(self):
        host=P.cpp_function('native_sim_cpp/static_v1/generator/host_methods.inc','void rule_base_pre_combat_start(')
        self.assertLess(host.index('activate_cooldown'),host.index('dispatch_onPreCombatStart'))
        self.assertLess(host.index('snapshot_cooldown'),host.index('dispatch_onPreCombatStart'))
        src=(F.NATIVE/P.OWNER).read_text(encoding='utf8')
        pub=src.split('func onPreCombatStart():',1)[1].split('\nfunc ',1)[0]
        self.assertLess(pub.index('setState(0)'),pub.index('typesDict = countTypes(getAffectedItems())'))
        for row in P._STATIC['functions']:
            if 'CoreHooks::fn_snapshotItem'in row['marker']:
                hook=P.cpp_function(row['path'],row['marker'])
                self.assertNotIn('gd::call',hook);self.assertNotIn('emit',hook)
        advance=P.cpp_function('native_sim_cpp/static_v1/generator/cooldown_more_atoms.inc','void rule_cooldown_more_advance(')
        self.assertLess(advance.index('if(!item.cooldown_active)return'),advance.index('trigger(self)'))
    def test_current_Main_and_all_Host_alias_field_guards(self):
        main=json.loads((G/'host_contract.json').read_bytes());P.guard_contract(main)
        targets=[o+'::'+name for o,names in P._STATIC['protected_methods'].items()for name in names]
        for section in P.SECTIONS:
            for target in targets:
                owner,method=target.rsplit('::',1)
                for form in ('qualified','source_method','owner','bare','item'):
                    cfg=copy.deepcopy(main);key=target;row={'args':[],'result':'void','cpp':'h.skip_source({self})'}
                    if form=='source_method':key='foreign_leaf';row['source_method']=target
                    elif form=='owner':key='foreign_leaf';row.update(owner=owner,method=method)
                    elif form=='bare':key=method
                    elif form=='item':key='item::'+method
                    cfg.setdefault(section,{})[key]=row
                    with self.subTest(section=section,target=target,form=form):
                        with self.assertRaises(T.Unsupported):P.guard_contract(cfg)
        for method in P._STATIC['own_methods']:
            cfg=copy.deepcopy(main);cfg['entry_points']['foreign_entry']={'method':method,'args':[],'result':'void'}
            with self.assertRaises(T.Unsupported):P.guard_contract(cfg)
        for section in ('fields','attributes'):
            for field in P._STATIC['own_fields']:
                cfg=copy.deepcopy(main);cfg.setdefault(section,{})[P.OWNER+'::'+field]={'type':'i64','cpp':'h.fake_field'}
                with self.assertRaises(T.Unsupported):P.guard_contract(cfg)
    def test_draft_metadata_and_existing_helpers_only(self):
        c=json.loads((G/'laboratory_contract.json').read_bytes())
        self.assertFalse(c[P.POLICY]['enabled']);self.assertFalse(c['native_passed'])
        self.assertEqual(c['work']['Program'],0);self.assertEqual(c['work']['Native'],0)
        self.assertEqual(P.ENGINEER['cpp'],'h.rule_perpetuum_engineer_truth({arg0})')
        self.assertEqual(P._STATIC['count_binding']['cpp'],'h.rule_count_types_snapshot({self}, {arg0})')
        self.assertEqual(P._STATIC['snapshot_view'],{'cpp':'static_v1::type_counts::Snapshot'})
        self.assertNotIn('laboratory_',P.ENGINEER['cpp'])

class LaboratoryReadonlyDeltaTests(unittest.TestCase):
    def test_readonly_publication_dependency_rows_missing_aliases_and_real_normalize(self):
        main=json.loads((G/'host_contract.json').read_bytes())
        P.guard_contract(main);P.guard_contract(T.normalize_contract(main))
        # Use shallow outer/table copies:the policy is read-only and each
        # mutated row is deep-copied. Do not deep-copy the entire large Main
        # for hundreds of independent contract negatives.
        def cfg(section):
            value=copy.copy(main);value[section]=dict(main.get(section,{}));return value
        keys=(P.CORE+'::getAffectedItems',P.CORE+'::getTypes','item::getTypes',
              P.CORE+'::hasType','item::hasType','item::getAffectedItems',
              P.CORE+'::getItemsInAffectedCells_cached','i64_array::has')
        for key in keys:
            bad=cfg('calls');row=copy.deepcopy(main['calls'][key])
            for one in row if isinstance(row,list)else[row]:one['cpp']='h.reenter_laboratory_during_publication({self})'
            bad['calls'][key]=row
            with self.subTest(key=key,mode='cpp replacement'),self.assertRaises(T.Unsupported):P.guard_contract(bad)
            bad=cfg('calls');bad['calls'].pop(key)
            with self.subTest(key=key,mode='missing'),self.assertRaises(T.Unsupported):P.guard_contract(bad)
        for key in ('getTypes','hasType','getAffectedItems','canAffect'):
            for mode in ('cpp','missing','method-remap'):
                bad=cfg('entry_points')
                if mode=='missing':bad['entry_points'].pop(key)
                else:
                    row=copy.deepcopy(main['entry_points'][key]);row['cpp']='h.reenter({self})'
                    if mode=='method-remap':row['method']='trigger'
                    bad['entry_points'][key]=row
                with self.subTest(key=key,mode=mode),self.assertRaises(T.Unsupported):P.guard_contract(bad)
        targets=(P.CORE+'::getAffectedItems',P.CORE+'::getTypes',P.CORE+'::hasType',
                 P.CORE+'::canAffect_color',P.CORE+'::canAffect_global',P.CORE+'::getOwnOrPlayerInventory',
                 P.OWNER+'::canAffect','gd_core_items/Exclusive/MagicRing.gd::getTypes',
                 'gd_core_items/Exclusive/MagicRing.gd::hasType')
        for section in P.SECTIONS:
            for target in targets:
                owner,method=target.rsplit('::',1)
                for mode in ('qualified','source_method','owner','foreign-spelling'):
                    bad=cfg(section);key=target;row={'args':[],'result':'void','cpp':'h.reenter({self})'}
                    if mode=='source_method':key='foreign_bridge';row['source_method']=target
                    elif mode=='owner':key='foreign_bridge';row.update(owner=owner,method=method)
                    elif mode=='foreign-spelling':key='foreign::'+method
                    bad[section][key]=row
                    with self.subTest(section=section,target=target,mode=mode),self.assertRaises(T.Unsupported):P.guard_contract(bad)
        for section in ('fields','attributes'):
            for key in P._STATIC['readonly_field_keys']:
                bad=cfg(section);bad[section][key]={'type':'i64_array','cpp':'h.reenter_field({self})'}
                with self.subTest(section=section,field=key),self.assertRaises(T.Unsupported):P.guard_contract(bad)
        for row in P._STATIC['functions']:
            if any(word in row['marker']for word in ('rule_base_affected_items','rule_fresh_affected_items','rule_can_affect',
                'rule_dynamic_get_types','rule_dynamic_base_get_types','rule_dynamic_base_has_type','rule_ring_int_concat')):
                self.assertEqual(F.sha(P.cpp_function(row['path'],row['marker']).encode()),row['sha256'])
        # This confirms the existing limitation instead of falsely extending
        # the Engineer bridge's Null truth to the preceding4 hasType calls.
        raw=P.cpp_function('native_sim_cpp/static_v1/generator/host_methods.inc','bool rule_has_type(')
        self.assertNotIn('no_entity',raw)

class LaboratoryProgramTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program=globals().get('_PROGRAM')
        if cls.program is None:raise unittest.SkipTest('existing Program injection pending;no new Program loaded')
        cls.main=globals().get('_MAIN')or json.loads((G/'host_contract.json').read_bytes())
        cls.fragment=globals().get('_FRAGMENT')or P.make_fragment(cls.program,cls.main)
        cls.cfg=copy.deepcopy(cls.main);cls.cfg[P.POLICY]=cls.fragment[P.POLICY]
        cls.selected=P.validate(cls.program,cls.cfg)
    def test_roundtrip_and_all27_original_nodes(self):
        self.assertEqual(json.loads(json.dumps(self.fragment)),self.fragment)
        self.assertEqual(self.cfg[P.POLICY],P.make_policy(self.program,self.cfg))
        kinds=[row['kind']for row in self.selected['selected'].values()]
        self.assertEqual({kind:kinds.count(kind)for kind in set(kinds)},{'param':20,'count':4,'engineer':2,'publish':1})
        candidate=P.field_candidate(self.program,self.cfg,P.FIELD)
        self.assertEqual(candidate['initial_kind'],P.INITIAL_KIND)
        self.assertEqual(P.initializer(self.program,self.cfg,P.FIELD,P.FAMILY).data,'type_counts::Snapshot{}')
    def test_source_clone_writer_tree_negative(self):
        for mode in ('source','class','tree'):
            program=copy.copy(self.program)
            if mode=='source':program.sources=dict(self.program.sources);program.sources[P.OWNER]+='\n# changed\n'
            elif mode=='class':
                program.classes=dict(self.program.classes);program.classes[P.OWNER]=copy.deepcopy(program.classes[P.OWNER]);program.classes[P.OWNER].decl.vars[0].type_ann='float'
            else:program.by_tree={k:dict(v)for k,v in self.program.by_tree.items()};program.by_tree['gd_core_items']['CoreConst']=P.OWNER
            with self.assertRaises(T.Unsupported):P.nodes(program)
    def test_scope_off_missing_clone_path(self):
        row=next(row for row in self.selected['selected'].values()if row['kind']=='param')
        def lowerer(cfg=None,**changes):
            data={'owner':P.OWNER,'leaf':P.OWNER,'current_method':row['method'],'program':self.program,'contract':cfg or self.cfg,
              'locals':{},'session':types.SimpleNamespace(_laboratory_nodes=self.selected)};data.update(changes);return types.SimpleNamespace(**data)
        self.assertEqual(P.lower(lowerer(),row['node'],row['lower_path']).data,P._STATIC['params'][row['node'].key.val])
        # A cached Compiler is immutable;off/missing examples use fresh session.
        for mode in ('missing','off'):
            cfg=copy.deepcopy(self.cfg)
            if mode=='missing':cfg.pop(P.POLICY,None)
            else:cfg[P.POLICY]['enabled']=False
            l=lowerer(cfg,session=types.SimpleNamespace())
            with self.assertRaises(T.Unsupported):P.lower(l,row['node'],row['lower_path'])
        for change in ({'leaf':P.ITEM},{'current_method':'getDescription'},{'locals':{'params':'i64'}}):
            with self.assertRaises(T.Unsupported):P.lower(lowerer(**change),row['node'],row['lower_path'])
        with self.assertRaises(T.Unsupported):P.lower(lowerer(),copy.deepcopy(row['node']),row['lower_path'])
        with self.assertRaises(T.Unsupported):P.lower(lowerer(),row['node'],'$.wrong')

if __name__=='__main__':unittest.main()
