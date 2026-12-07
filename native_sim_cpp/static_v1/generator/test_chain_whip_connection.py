"""Existing-Program injection only;no F.load_program or Native loader.
Root supplies _PROGRAM and optionally _MAIN/_FRAGMENT after coordinating p.
These authenticate metadata/call scope,not integrated validator or whole82.
"""
import copy,json,types,unittest
from pathlib import Path
import frontend as F
import typed_pass as T
import chain_whip_connection_policy as P

class ChainWhipConnectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program=globals().get('_PROGRAM')
        if cls.program is None:raise RuntimeError('inject existing immutable _PROGRAM;do not create another Program for this suite')
        cls.main=copy.deepcopy(globals().get('_MAIN')or json.loads((Path(P.__file__).parent/'host_contract.json').read_bytes()))
        cls.fragment=copy.deepcopy(globals().get('_FRAGMENT')or P.make_fragment(cls.program,cls.main))
        cls.cfg=copy.deepcopy(cls.main)
        for key in ('literal_callback_fanouts','source_bindings'):cls.cfg.setdefault(key,{}).update(cls.fragment[key])
        cls.cfg[P.POLICY]=cls.fragment[P.POLICY]
        cls.selected=P.validate(cls.program,cls.cfg)
    def lowerer(self,**changes):
        data={'owner':P.OWNER,'leaf':P.OWNER,'current_method':P.METHOD,'program':self.program,'contract':self.cfg,
          'locals':{},'session':types.SimpleNamespace(_chain_whip_nodes=self.selected)}
        data.update(changes);return types.SimpleNamespace(**data)
    def reject(self,lowerer=None,node=None,path=P.PATH):
        node=self.selected['call']if node is None else node
        with self.assertRaises(T.Unsupported):P.authorize_fanout(lowerer or self.lowerer(),P.KEY,node.args,path,node)
    def test_roundtrip_and_exact_seven_order(self):
        loaded=json.loads(json.dumps(self.fragment));self.assertEqual(loaded,self.fragment)
        self.assertEqual(loaded[P.POLICY],P.make_policy(self.program,self.cfg))
        self.assertEqual(loaded['literal_callback_fanouts'][P.KEY],P.fanout())
        self.assertEqual(P.fanout()['ordered_types'],list(range(101,108)))
        self.assertEqual(P.fanout()['ordered_signals'],P.SIGNALS)
        self.assertEqual(P.fanout()['payload'],['i64','event'])
        self.assertEqual(P.fanout()['getter_entry'],'opponent')
        self.assertFalse(loaded['validation']['shared_validator_acceptance'])
    def test_original_callback_and_two_fresh_getters_not_rewritten(self):
        call=self.selected['call'];self.assertTrue(P.authorize_fanout(self.lowerer(),P.KEY,call.args,P.PATH,call))
        fn=self.selected['helper'];hc=fn.body[0].body[0].expr
        getters=[n for n,_,_ in F.walk(hc)if type(n).__name__=='CallExpr'and F.symbol_path(n.callee)=='opponent']
        self.assertEqual(len(getters),2);self.assertIsNot(getters[0],getters[1]);self.assertIs(hc.args[0],getters[0])
        callback=self.selected['callback'];checks=[n for n,_,_ in F.walk(callback)if type(n).__name__=='IsExpr']
        self.assertEqual(len(checks),1);self.assertEqual(checks[0].type_name,'Item')
        origins=[n for n,_,_ in F.walk(callback)if type(n).__name__=='CallExpr'and F.symbol_path(n.callee)=='event.getOrigin']
        self.assertEqual(len(origins),2)
        # Authentication returns a Bool;it neither changes original nodes nor
        # returns a replacement callback/amount arithmetic/whole leaf IR.
        self.assertIs(self.program.method(P.OWNER,P.CALLBACK)[1],callback)
        self.assertIs(self.program.method(P.OWNER,P.METHOD)[1].body[1].expr,call)
    def test_missing_off_foreign_super_clone_path_shadow_and_EvilHat(self):
        for mode in ('missing','off','missing_preset'):
            cfg=copy.deepcopy(self.cfg)
            if mode=='missing':cfg.pop(P.POLICY,None);cfg['literal_callback_fanouts'].pop(P.KEY)
            elif mode=='missing_preset':cfg['literal_callback_fanouts'].pop(P.KEY)
            else:cfg[P.POLICY]['enabled']=False
            self.reject(self.lowerer(contract=cfg))
        for change in ({'owner':P.CORE},{'leaf':P.EVIL},{'current_method':'_readyInit'},{'locals':{'opponent':'i64'}},
                       {'locals':{'connectToOpponentBuffs':'i64'}},{'locals':{'Item':'i64'}}):self.reject(self.lowerer(**change))
        self.reject(node=copy.deepcopy(self.selected['call']));self.reject(path='$.body[0].expr')
        supercall=type('SuperCallExpr',(),{})();supercall.method='connectToOpponentBuffs';supercall.args=self.selected['call'].args
        self.reject(node=supercall)
        evil=self.program.method(P.EVIL,P.METHOD)[1]
        call=next(n for n,_,_ in F.walk(evil)if type(n).__name__=='CallExpr'and F.symbol_path(n.callee)=='connectToOpponentBuffs')
        self.reject(self.lowerer(owner=P.EVIL,leaf=P.EVIL),call)
        self.assertFalse(P.authorize_fanout(self.lowerer(),P.CORE+'::connectToCharacterBuffs',[],P.PATH,None))
    def test_complete_owned_and_parent_Host_aliases_and_fields(self):
        targets=[o+'::'+m for o,ms in P.OWN_METHODS.items()for m in ms]
        for section in P.SECTIONS:
            for target in targets:
                for form in ('qualified','source_method','owner','bare','item'):
                    cfg=copy.deepcopy(self.cfg);owner,method=target.rsplit('::',1)
                    row={'args':[],'result':'void','cpp':'h.foreign_skip({self})'};key=target
                    if form=='source_method':key='foreign_bridge';row['source_method']=target
                    elif form=='owner':key='foreign_bridge';row.update(owner=owner,method=method)
                    elif form=='bare':key=method
                    elif form=='item':key='item::'+method
                    cfg.setdefault(section,{})[key]=row
                    with self.subTest(section=section,target=target,form=form):
                        with self.assertRaises(T.Unsupported):P.guard_contract(cfg)
        for target in targets:
            cfg=copy.deepcopy(self.cfg);cfg['entry_points']['foreign_entry']={'method':target.rsplit('::',1)[1],'args':[],'result':'void'}
            with self.assertRaises(T.Unsupported):P.guard_contract(cfg)
        for section in ('fields','attributes'):
            cfg=copy.deepcopy(self.cfg);cfg.setdefault(section,{})[P.OWNER+'::buffsPurged']={'cpp':'h.injected_counter','type':'f64'}
            with self.assertRaises(T.Unsupported):P.guard_contract(cfg)
        cfg=copy.deepcopy(self.cfg);cfg['callback_connect']['cpp']='h.skip({self})'
        with self.assertRaises(T.Unsupported):P.guard_contract(cfg)
        P.guard_contract(self.cfg)
    def test_source_AST_resolution_and_schema_drift(self):
        altered=copy.copy(self.program);altered.sources=dict(self.program.sources);altered.sources[P.OWNER]+='\n# changed\n'
        with self.assertRaises(T.Unsupported):P.nodes(altered)
        altered=copy.copy(self.program);altered.classes=dict(self.program.classes)
        altered.classes[P.OWNER]=copy.deepcopy(self.program.classes[P.OWNER]);altered.classes[P.OWNER].decl.vars[0].init.val=1
        with self.assertRaises(T.Unsupported):P.nodes(altered)
        altered=copy.copy(self.program);altered.by_tree={k:dict(v)for k,v in self.program.by_tree.items()}
        altered.by_tree['gd_core_items']['CoreConst']=P.OWNER
        with self.assertRaises(T.Unsupported):P.nodes(altered)
        for mutate in ('order','payload','getter','cpp'):
            cfg=copy.deepcopy(self.cfg);row=cfg['literal_callback_fanouts'][P.KEY]
            if mutate=='order':row['ordered_types'].reverse()
            elif mutate=='payload':row['payload']=['f64','event']
            elif mutate=='getter':row['getter_entry']='character'
            else:row['cpp']='h.skip({self})'
            with self.assertRaises(T.Unsupported):P.guard_contract(cfg)
    def test_old_three_presets_and_primitive_identity_preserved(self):
        for key,row in self.main.get('literal_callback_fanouts',{}).items():
            self.assertEqual(self.cfg['literal_callback_fanouts'][key],row)
            self.assertFalse(P.authorize_fanout(self.lowerer(),key,[],P.PATH,None))
        self.assertEqual(set(self.fragment['literal_callback_fanouts']),{P.KEY})
        for path,marker,expected in P.FUNCTIONS:self.assertEqual(F.sha(P.cpp_function(path,marker).encode()),expected)
        primitive=P.cpp_function(P.FUNCTIONS[0][0],P.FUNCTIONS[0][1])
        self.assertIn('second==no_entity',primitive);self.assertIn('rule_entity_emitter(first)',primitive)
        self.assertIn('battle::Phase::Prepare',primitive)
        # Existing primitive gives first Null its reserved identity;second Null
        # rejects851. No new component/Native proof is manufactured here.

class ChainWhipParameterGuardTests(unittest.TestCase):
    """Independent no-Program counterexamples for the real Host bypass."""
    def cfg(self):return json.loads((Path(P.__file__).parent/'host_contract.json').read_bytes())
    def test_intrinsic_absence_and_all_alias_forms(self):
        main=self.cfg();P.guard_contract(main)
        for method in ('getP1','getP3','getP'):
            for section in P.SECTIONS:
                for form in ('core','bare','item','foreign','source_method','owner'):
                    cfg=copy.deepcopy(main);key=P.CORE+'::'+method
                    row={'args':[],'result':'f64','cpp':'F64{0.0}'}
                    if form=='bare':key=method
                    elif form=='item':key='item::'+method
                    elif form=='foreign':key='foreign_descriptor::'+method
                    elif form=='source_method':key='foreign_alias';row['source_method']=P.CORE+'::'+method
                    elif form=='owner':key='foreign_alias';row.update(owner=P.CORE,method=method)
                    cfg.setdefault(section,{})[key]=row
                    with self.subTest(method=method,section=section,form=form),self.assertRaises(T.Unsupported):P.guard_contract(cfg)
        # This exact injection was accepted before the fix and selected by
        # normal SessionLowerer before generic positional parameter lowering.
        cfg=copy.deepcopy(main);cfg['calls'][P.CORE+'::getP3']={'args':[],'result':'f64','cpp':'F64{0.0}'}
        with self.assertRaises(T.Unsupported):P.guard_contract(cfg)
    def test_descriptor_rows_and_emitter_protocol_are_canonical(self):
        for section,key,row in P.PARAM_CANONICAL_ROWS:
            cfg=self.cfg();cfg[section].pop(key)
            with self.subTest(missing=(section,key)),self.assertRaises(T.Unsupported):P.guard_contract(cfg)
            cfg=self.cfg();cfg[section][key]=dict(row,cpp='F64{0.0}')
            with self.subTest(changed=(section,key)),self.assertRaises(T.Unsupported):P.guard_contract(cfg)
        for key in P.PARAM_PRODUCERS:
            cfg=self.cfg();cfg.pop(key)
            with self.subTest(missing=key),self.assertRaises(T.Unsupported):P.guard_contract(cfg)
            cfg=self.cfg();cfg[key]=False if key=='mutable_param_layout_authenticated'else'F64{0.0}'
            with self.subTest(changed=key),self.assertRaises(T.Unsupported):P.guard_contract(cfg)
    def test_unrelated_Main_change_is_not_a_global_snapshot(self):
        cfg=self.cfg();cfg['unrelated_note']='new metadata'
        cfg.setdefault('calls',{})['unrelated::method']={'args':[],'result':'i64','cpp':'I64{0}'}
        P.guard_contract(cfg)

if __name__=='__main__':unittest.main()
