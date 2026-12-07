"""Actual Source/defaults and canonical virtual-dispatch contract boundaries."""
import copy
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import consume_dispatch_policy as P

class ConsumeDispatchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program=globals().get('_PROGRAM')or F.load_program()
        cls.main=json.loads((Path(__file__).parent/'host_contract.json').read_bytes())
        cls.fragment=globals().get('_FRAGMENT')or P.make_fragment(cls.program,cls.main)

    def config(self):
        c=copy.deepcopy(self.main)
        for k in self.fragment['remove_calls']:c['calls'].pop(k,None)
        for section in ('entry_points','calls','source_bindings','dependency_source_bindings'):
            c.setdefault(section,{}).update(copy.deepcopy(self.fragment[section]))
        c[P.POLICY]=copy.deepcopy(self.fragment[P.POLICY]);return c

    def test_production_roundtrip_source_order_and_complete_mro(self):
        c=json.loads(json.dumps(self.config()));P.validate(self.program,c)
        fn,_=P.shape(self.program)
        self.assertEqual([p.default.kind for p in fn.params],['null','bool'])
        self.assertIs(fn.params[1].default.val,True)
        self.assertEqual(len(c[P.POLICY]['runtime_resolution']),519)
        self.assertEqual({r[3]for r in c[P.POLICY]['runtime_resolution']},{P.CORE,P.POTION})
        self.assertEqual(F.symbol_path(fn.body[0].expr.callee),'activate')
        self.assertEqual(F.symbol_path(fn.body[1].target),'consumed')

    def test_only_five_original_default_specializations(self):
        s=SimpleNamespace(program=self.program,contract=self.config())
        fn=self.program.method(P.CORE,'consume')[1]
        for args in P.SPECIALIZATIONS:
            self.assertTrue(P.core_method_allowed(s,P.POTION,P.CORE,'consume',list(args),fn))
        for args in (['bool'],['i64'],['damage_result','i64'],['damage_result','bool','bool']):
            with self.subTest(args=args),self.assertRaises(T.Unsupported):
                P.core_method_allowed(s,P.POTION,P.CORE,'consume',args,fn)
        self.assertFalse(P.core_method_allowed(s,P.POTION,P.POTION,'activate',[],fn))
        with self.assertRaises(T.Unsupported):P.core_method_allowed(s,P.POTION,P.CORE,'consume',[],copy.deepcopy(fn))

    def test_missing_off_source_mro_and_field_drift(self):
        for mode in ('missing','off','source','class','field','entry','old_binding'):
            c=self.config();p=self.program
            if mode=='missing':c.pop(P.POLICY)
            elif mode=='off':c[P.POLICY]['enabled']=False
            elif mode=='source':
                p=copy.copy(p);p.sources=dict(p.sources);p.sources[P.POTION]+='\n# drift\n'
            elif mode=='class':
                p=copy.copy(p);p.by_name=dict(p.by_name);p.by_name['Potion']=P.LEGACY
            elif mode=='field':c['fields'][P.CORE+'::consumed']['cpp']='h.fake()'
            elif mode=='entry':c['entry_points']['consume']['args']=['null','bool']
            else:c['calls'][P.KEY]={'args':[],'result':'void','cpp':'h.fake()'}
            with self.subTest(mode=mode),self.assertRaises(T.Unsupported):P.validate(p,c)

    def test_remake_cannot_authorize_host_alias_or_entry_remap(self):
        for section in ('calls','literal_methods','literal_calls','helper_signatures','entries','static_calls','entry_points'):
            for target in (P.KEY,P.CORE+'::activate',P.POTION+'::activate'):
                for spelling in ('source_method','owner_method'):
                    c=self.config();row={'args':[],'result':'void','cpp':'h.fake()'}
                    if spelling=='source_method':row['source_method']=target
                    else:row['owner'],row['method']=target.rsplit('::',1)
                    c.setdefault(section,{})['item::foreign']=row
                    with self.subTest(section=section,target=target,spelling=spelling),self.assertRaises(T.Unsupported):
                        P.make_policy(self.program,c)
        c=self.config();c['calls'][P.AFTER][0].pop('dispatches')
        with self.assertRaises(T.Unsupported):P.make_policy(self.program,c)

    def test_override_or_ast_clone_drift_not_authorizable(self):
        p=copy.copy(self.program);p.classes=dict(p.classes)
        info=copy.deepcopy(p.classes[P.POTION]);info.decl.funcs.append(copy.deepcopy(p.method(P.CORE,'consume')[1]));p.classes[P.POTION]=info
        with self.assertRaises(T.Unsupported):P.make_policy(p,self.config())

    def test_remake_cannot_replace_actual_context_bus_transport(self):
        P.validate(self.program,self.config())
        for section,key in P.LIVE_BINDINGS:
            c=self.config();c[section][key]['cpp']='h.fake()'
            with self.subTest(key=key),self.assertRaises(T.Unsupported):P.make_policy(self.program,c)
        p=copy.copy(self.program);p.classes=dict(p.classes);info=copy.deepcopy(p.classes[P.CORE])
        fn=next(f for f in info.decl.funcs if f.name=='consume');fn.body.reverse();p.classes[P.CORE]=info
        with self.assertRaises(T.Unsupported):P.make_policy(p,self.config())

    def test_normal_compiler_minimal_closure_and_defaults(self):
        import compile_rules as C
        c=self.config();compiler=C.Compiler(self.program,c,automatic_scalar_state=True)
        runtime=list(json.loads(F.RUNTIME.read_bytes())['items'].values())
        for leaf in (runtime[516]['script'].removeprefix('res://'),runtime[257]['script'].removeprefix('res://')):
            for args in P.SPECIALIZATIONS:
                actual_args=list(args)
                if args and args[0]=='null':
                    lowerer=C.SessionLowerer(compiler,leaf,P.CORE)
                    source_args=[self.program.parser.LitExpr('null',None)]
                    if len(args)==2:source_args.append(self.program.parser.LitExpr('bool',True))
                    values=compiler.helper_arguments(lowerer,self.program.method(P.CORE,'consume')[1],P.KEY,source_args,'actual_null_call')
                    actual_args=[v.type for v in values]
                    self.assertEqual(actual_args,['damage_result',*(['bool']if len(args)==2 else[])])
                ir=compiler.compile(leaf,P.CORE,'consume',actual_args,'void')
                self.assertEqual(ir['result'],'void')
                emitted=T.CppEmitter(compiler.contract).method(ir)
                self.assertEqual(ir['body'][-1]['target'].data,P.CORE+'::consumed')
                self.assertEqual((ir['body'][-1]['value'].type,ir['body'][-1]['value'].op,ir['body'][-1]['value'].data),('bool','literal',True))
                self.assertLess(emitted.index('activate'),emitted.index('.consumed ='))
        names={(m['owner'],m['name'])for m in compiler.order}
        self.assertIn((P.POTION,'activate'),names)
        self.assertNotIn(P.KEY,compiler.host_calls)
        self.assertIn(P.CORE+'::activate',compiler.host_calls)

    def test_component_contains_normal_generated_methods(self):
        import compile_rules as C
        compiler=C.Compiler(self.program,self.config(),automatic_scalar_state=True)
        runtime=list(json.loads(F.RUNTIME.read_bytes())['items'].values())
        cpp=(Path(__file__).parent.parent/'tests/consume_dispatch_tests.cpp').read_text(encoding='utf8')
        for kind in (516,257):
            leaf=runtime[kind]['script'].removeprefix('res://')
            ir=compiler.compile(leaf,P.CORE,'consume',['damage_result','bool'],'void')
            self.assertIn('table['+str(kind)+'] = &'+ir['cpp_name']+'<H>;',cpp)
        for ir in compiler.order:
            self.assertIn(T.CppEmitter(compiler.contract).method(ir),cpp)
        self.assertIn('EventBus bus;',cpp)
        self.assertIn('s.fight_ended||!good',cpp)
        self.assertIn('#include "../generator/consume_dispatch_atoms.inc"',cpp)

    def test_atoms_only_dispatch_and_original_after_effect(self):
        text=(Path(__file__).parent/'consume_dispatch_atoms.inc').read_text(encoding='utf8')
        self.assertIn('generated::dispatch_consume<Runtime>',text)
        self.assertNotIn('rule_activate(',text);self.assertNotIn('118',text)
        self.assertLess(text.index('set_cooldown_active'),text.index('show_cooldown'))
        self.assertLess(text.index('show_cooldown'),text.index('if(consume_item)'))

if __name__=='__main__':unittest.main()
