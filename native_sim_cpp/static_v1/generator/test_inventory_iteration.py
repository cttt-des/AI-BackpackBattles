"""21 explicit foreach sequences. Inject existing _PROGRAM; no F.load."""
import copy,json,re
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import inventory_iteration_policy as P

def transport_ir(receiver=None):
    receiver=receiver or T.Value('inventory','local',data='inventory')
    seq=T.Value('item_view','call',[receiver],{'key':'projection::inventory_iteration',
      'receiver':True,'binding':copy.deepcopy(P.BINDING)})
    observe=T.Value('void','call',[T.Value('item','local',data='item')],
      {'key':'component::observe','receiver':False,'binding':{'args':['item'],'result':'void','cpp':'h.observe({arg0})'}})
    return [{'op':'for_view','sequence':seq,'name':'item','body':[{'op':'eval','value':observe}],
      'view':copy.deepcopy(P.VIEWS['item_view']),'reuse_local':False}]

class InventoryIterationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if globals().get('_PROGRAM')is None:raise RuntimeError('Inject Root-coordinated existing Program')
        cls.program=_PROGRAM;cls.main=json.loads(Path(__file__).with_name('host_contract.json').read_bytes())
        cls.fragment=globals().get('_FRAGMENT')or P.make_fragment(cls.program,cls.main)

    def cfg(self):
        c=copy.deepcopy(self.main);c[P.POLICY]=copy.deepcopy(self.fragment[P.POLICY]);return c

    def lowerer(self,row=None,cfg=None):
        row=row or P.TARGETS[0];owner=row['source'];n=P.nodes(self.program)[P.node_key(row)]['seq'];trace=[]
        l=SimpleNamespace(program=self.program,owner=owner,leaf=row['allowed_leaf'],current_method=row['method'],
          locals={},contract=self.cfg()if cfg is None else cfg,used_fields={P.FIELD:copy.deepcopy(P.INVENTORY)},
          session=SimpleNamespace(require_host_dependencies=lambda *args:None),require_phase=lambda *args:None)
        def expr(node,path):
            trace.append(node);self.assertIs(node,n.callee.recv)
            return T.Value('inventory','field',data=P.FIELD)
        l.expr=expr;return l,n,trace

    def test_roundtrip_21_exact_for_nodes_original_three_preserved_no_public_API(self):
        c=json.loads(json.dumps(self.cfg()));P.validate(self.program,c)
        self.assertEqual(len(P.nodes(self.program)),21)
        self.assertEqual(P.make_policy(self.program,c),self.fragment[P.POLICY])
        for section in ('calls','fields','attributes','views','entry_points'):self.assertNotIn(section,self.fragment)
        self.assertEqual(P.BINDING['result'],'item_view');self.assertEqual(P.BINDING['emits_signals'],[])
        for row in P.TARGETS:
            l,n,trace=self.lowerer(row,c);value=P.lower(l,n,row['compiler_seq_path'])
            self.assertEqual(trace,[n.callee.recv]);self.assertEqual(value.data['binding'],P.BINDING)
            self.assertEqual(value.children[0].data,P.FIELD)
        self.assertEqual([r['seq_path']for r in P.TARGETS if r['source']==P.UK],['$.body[2].seq','$.body[6].seq'])

    def test_preanalysis_recovers_only_original_sequence_position(self):
        for row in P.TARGETS:
            l,n,_=self.lowerer(row)
            self.assertEqual(P.preanalysis_sequence_path(l,n),row['compiler_seq_path'])
            self.assertIsNone(P.preanalysis_sequence_path(l,copy.deepcopy(n)))
            with self.assertRaises(T.Unsupported):P.lower(l,n,'$nullable.sequence')
            l.leaf=P.CORE;self.assertIsNone(P.preanalysis_sequence_path(l,n))
            l.leaf=l.owner;l.current_method='_readyInit';self.assertIsNone(P.preanalysis_sequence_path(l,n))

    def test_missing_off_clone_shadow_owner_scope_and_observer_reject(self):
        for row in P.TARGETS[:3]:
            for mode in ('missing','off','clone','owner','leaf','method','path','shadow','proof','receiver'):
                c=self.cfg();l,n,_=self.lowerer(row,c);path=row['compiler_seq_path']
                if mode=='missing':c.pop(P.POLICY)
                elif mode=='off':c[P.POLICY]['enabled']=False
                elif mode=='clone':n=copy.deepcopy(n)
                elif mode=='owner':l.owner=P.CORE
                elif mode=='leaf':l.leaf=P.ITEM
                elif mode=='method':l.current_method='_readyInit'
                elif mode=='path':path='$.body[0].val'
                elif mode=='shadow':l.locals['inventory']='inventory'
                elif mode=='proof':c[P.POLICY]['domain']='foreign'
                else:l.used_fields[P.FIELD]['cpp']='h.foreign_inventory()'
                with self.subTest(source=row['source'],mode=mode),self.assertRaises(T.Unsupported):P.lower(l,n,path)
        for path in ('$.return','$.body[4].val','$.body[4].seq.recv'):
            l,n,_=self.lowerer()
            with self.assertRaises(T.Unsupported):P.lower(l,n,path)

    def test_foreign_ordinary_calls_and_source_body_not_rewritten(self):
        l,n,_=self.lowerer();l.owner=P.CORE;l.current_method='changeAllItemsCritRate'
        # Shared/base calls retain ordinary behavior even with target leaf147.
        self.assertIsNone(P.lower(l,copy.deepcopy(n),'foreign'))
        # Different owner/receiver/materialized consumers remain ordinary.
        owner='gd_core_items/Exclusive/TimeDilator.gd'
        l.owner=l.leaf=owner;l.current_method='onPrepare'
        materialized=next(n for n,_,_ in F.walk(self.program.method(owner,'onPrepare')[1])
          if type(n).__name__=='CallExpr'and type(n.callee).__name__=='AttrExpr'and n.callee.attr=='getItems')
        self.assertIsNone(P.lower(l,materialized,'materialized'))
        for row in P.TARGETS[3:10]:
            for mode in ('clone','off','missing','owner'):
                c=self.cfg();lowerer,node,_=self.lowerer(row,c)
                if mode=='clone':node=copy.deepcopy(node)
                elif mode=='off':c[P.POLICY]['enabled']=False
                elif mode=='missing':c.pop(P.POLICY)
                else:lowerer.owner=P.CORE
                with self.subTest(added=row['source'],mode=mode),self.assertRaises(T.Unsupported):
                    P.lower(lowerer,node,row['compiler_seq_path'])
        # New11 include three nested branches and methods other than prepare.
        # Pin both path namespaces; neither F.walk path nor a forged method
        # can authorize the call at a different compiler position.
        self.assertEqual(sum(r['seq_path']!=r['compiler_seq_path']for r in P.TARGETS),3)
        for index,row in enumerate(P.TARGETS[10:]):
            lowerer,node,_=self.lowerer(row)
            bad_path=row['seq_path']if row['seq_path']!=row['compiler_seq_path']else row['compiler_seq_path']+'.observer'
            if index%3==0:lowerer.current_method='_readyInit';bad_path=row['compiler_seq_path']
            elif index%3==1:lowerer.locals['inventory']='inventory';bad_path=row['compiler_seq_path']
            with self.subTest(added11=row['source'],method=row['method']),self.assertRaises(T.Unsupported):
                P.lower(lowerer,node,bad_path)
        for mode in ('source','for_body','alias','class','tree_const','tree_grid'):
            p=copy.copy(self.program)
            if mode=='source':p.sources=dict(p.sources);p.sources[P.EAT]+='\n'
            elif mode in ('for_body','alias'):
                p.classes=dict(p.classes);info=copy.deepcopy(p.classes[P.EAT]);p.classes[P.EAT]=info
                fn=next(f for f in info.decl.funcs if f.name=='onPrepare')
                if mode=='for_body':fn.body[4].body=[]
                else:fn.body[4].seq.callee.recv.name='foreign_inventory'
            elif mode=='class':p.by_name=dict(p.by_name);p.by_name['CoreGrid']=P.EAT
            else:
                p.by_tree={tree:dict(names)for tree,names in p.by_tree.items()}
                p.by_tree['gd_core_items']['CoreConst'if mode=='tree_const'else'CoreGrid']=P.EAT
            with self.subTest(mode=mode),self.assertRaises(T.Unsupported):P.make_policy(p,self.cfg())

    def test_Host_alias_fields_entry_getter_and_view_schema_reject(self):
        for owner,method in sorted(P.ALLOWED_METHODS):
            for section in ('calls','literal_methods','literal_calls','static_calls','entries','helper_signatures','entry_points'):
                c=self.cfg();c.setdefault(section,{})['foreign_alias']={'source_method':owner+'::'+method,
                  'args':[],'result':'void','cpp':'h.fake()'}
                with self.subTest(owner=owner,method=method,section=section),self.assertRaises(T.Unsupported):P.make_policy(self.program,c)
        for section in ('calls','literal_methods','literal_calls','static_calls','entries','helper_signatures','entry_points'):
            for row in ({'source_method':P.EAT+'::onPrepare','args':[],'result':'void','cpp':'h.fake()'},
              {'args':['inventory'],'result':'item_view','cpp':'h.'+P.PRIVATE+'({arg0})'}):
                c=self.cfg();c.setdefault(section,{})['foreign_alias']=row
                with self.subTest(section=section,row=row),self.assertRaises(T.Unsupported):P.make_policy(self.program,c)
        for owner,names in P.OWN_FIELDS.items():
            for name in names:
                c=self.cfg();c['fields'][owner+'::'+name]={'type':'i64','cpp':'0'}
                with self.subTest(field=name),self.assertRaises(T.Unsupported):P.make_policy(self.program,c)
        for mode in ('field','getter','view','entry'):
            c=self.cfg()
            if mode=='field':c['fields'][P.FIELD]['cpp']='h.fake()'
            elif mode=='getter':c['calls']['inventory::getItems']['cpp']='h.'+P.PRIVATE+'({recv})'
            elif mode=='view':c['views']['item_view']['iteration']='live_length'
            else:c['entry_points']['foreign']={'method':'onPrepare','args':[],'result':'void'}
            with self.subTest(mode=mode),self.assertRaises(T.Unsupported):P.make_policy(self.program,c)

    def test_unchanged_for_view_emission_size_capture_live_index_and_component(self):
        lines=T.CppEmitter(self.cfg()).statements(transport_ir(),'        ');text='\n'.join(lines)
        self.assertEqual(text.count('h.'+P.PRIVATE+'('),1)
        self.assertEqual(text.count('.size()'),1);self.assertIn('std::size_t',text)
        self.assertIn('h.observe(',text);self.assertIn(' = v_item;',text)
        self.assertLess(text.index('.size()'),text.index('for ('))
        component=(Path(__file__).parents[1]/'tests/inventory_iteration_tests.cpp').read_text(encoding='utf8')
        found=re.search(r'// BEGIN GENERATED_FOR_VIEW\n(.*?)\n// END GENERATED_FOR_VIEW',component,re.S)
        self.assertIsNotNone(found);self.assertEqual(found.group(1),text)
        for marker,label in (('struct RuleItemView {','ITEM_VIEW'),('RuleItemView rule_inventory_items(InventoryRef inventory)','ORDINARY_GETTER')):
            path='native_sim_cpp/static_v1/generator/'+('host_methods.inc'if label=='ITEM_VIEW'else'inventory_atoms.inc')
            found=re.search(r'// BEGIN '+label+r'\n(.*?)\n// END '+label,component,re.S)
            self.assertIsNotNone(found);self.assertEqual(found.group(1),P.cpp_function(path,marker))
        self.assertIn('#include "../generator/inventory_iteration_atoms.inc"',component)

    def test_private_getter_has_one_guard_same_span_and_no_generic_change(self):
        text=(Path(__file__).parent/'inventory_iteration_atoms.inc').read_text(encoding='utf8')
        self.assertEqual(text.count('if('),1);self.assertIn('if(inventory.side<0)return {};',text)
        self.assertIn('std::span<const EntityId>(items.values,items.count)',text)
        for token in ('rule_inventory_items(','.assign(','.push(','.reserve(','new ','stop('):self.assertNotIn(token,text)
        ordinary=P.cpp_function('native_sim_cpp/static_v1/generator/inventory_atoms.inc','RuleItemView rule_inventory_items(InventoryRef inventory)')
        self.assertIn('stop(Domain::unsupported,750)',ordinary)
        self.assertEqual(P.python_loop_functions(),P.PYTHON_LOOPS)

if __name__=='__main__':unittest.main()
