"""Pure exact-Source transport checks;not a normal Compiler whole/target."""
import copy
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import random_stacks_policy as P

class RandomStacksTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program=globals().get('_PROGRAM')or F.load_program()
        cls.main=json.loads((Path(__file__).parent/'host_contract.json').read_bytes())
        cls.fragment=globals().get('_FRAGMENT')or P.make_fragment(cls.program,cls.main)

    def config(self):
        cfg=copy.deepcopy(self.main)
        for section in ('calls','views'):cfg.setdefault(section,{}).update(copy.deepcopy(self.fragment[section]))
        cfg[P.POLICY]=copy.deepcopy(self.fragment[P.POLICY]);return cfg

    def lowerer(self,owner=P.ARMOR,cfg=None):
        cfg=cfg or self.config();canonical={'type':'i64','storage':'rule','cpp':'actual_generated_count',
          'state':'actual_generated_state','member':'movedDebuffs'}
        session=SimpleNamespace(host_calls=set(),automatic_scalar_state=True,
          scalar_binding=lambda *args:canonical,require_host_dependencies=lambda *args:None)
        lowerer=SimpleNamespace(owner=owner,leaf=owner,current_method='doCooldownEffect',program=self.program,
          contract=cfg,session=session,locals={'cleansedDebuffs':'stack_picks','debuff':'i64','event':'event',
          'useEvents':'use_one_buff_result'},used_fields={P.FIELD:dict(canonical,annotation_scalar='i64')},require_phase=lambda *args:None)
        def expr(node,path):
            result=P.lower(lowerer,node,path)
            if result is not None:return result
            name=F.symbol_path(node);kind=type(node).__name__
            if name=='movedDebuffs':return T.Value('i64','field',data=P.FIELD)
            if name=='self':return T.Value('item','self')
            if name in lowerer.locals:return T.Value(lowerer.locals[name],'local',data=name)
            if kind=='LitExpr'and node.kind=='int':return T.Value('i64','literal',data=node.val)
            if kind=='CallExpr':
                name=F.symbol_path(node.callee)
                if name=='CoreConst.getDebuffs':
                    return T.Value('i64_enum_view','call',[],{'key':'static::'+name,'receiver':False,
                      'binding':cfg['static_calls'][name]})
                if name in ('character','opponent'):
                    return T.Value('character','call',[],{'key':P.CORE+'::'+name,'receiver':False,
                      'binding':cfg['calls'][P.CORE+'::'+name]})
            raise AssertionError('fixture has no generic expression fallback:'+str(name))
        lowerer.expr=expr;return lowerer

    def test_factory_roundtrip_and_all_seven_actual_nodes(self):
        # Exercise the actual persisted contract representation, not only an
        # in-memory factory object (JSON cannot preserve Python tuples).
        cfg=json.loads(json.dumps(self.config()));P.validate(self.program,cfg)
        selected=P.nodes(self.program)
        self.assertEqual(set(selected),{'pick','picks_index','loss','amount','use','present','first'})
        expected={'pick':'stack_picks','picks_index':'i64','loss':'event','amount':'i64',
                  'use':'use_one_buff_result','present':'bool','first':'event'}
        for name,node in selected.items():
            owner=P.GHOST if name in ('use','present','first')else P.ARMOR
            value=P.lower(self.lowerer(owner,cfg),node,'actual')
            self.assertEqual(value.type,expected[name])
            # Only the emitter exterior supplies a printable canonical-field
            # expression. It is not a Host field admitted by the policy.
            emit_cfg=copy.deepcopy(cfg)
            emit_cfg.setdefault('fields',{})[P.FIELD]={'type':'i64','cpp':'fixture_count'}
            lines,_=T.CppEmitter(emit_cfg).expr(value,'    ')
            self.assertTrue(lines)
            if name=='loss':self.assertEqual(T.evaluation_indices(value),[1,2,3,0])
        self.assertNotIn('emits_signals',P.USE_BINDING)
        self.assertEqual(P.VIEWS['stack_picks']['iteration'],'snapshot_length')

    def test_original_guard_tail_order_and_no_general_dict_array(self):
        armor=self.program.method(P.ARMOR,'doCooldownEffect')[1]
        ghost=self.program.method(P.GHOST,'doCooldownEffect')[1]
        self.assertEqual(F.symbol_path(armor.body[-1].expr.callee),'activate')
        self.assertEqual(F.symbol_path(ghost.body[-1].expr.callee),'activate')
        self.assertEqual(armor.body[1].body[1].branches[0][1][0].init.op,'-')
        self.assertEqual(ghost.body[1].branches[0][0].op,'!=')
        self.assertEqual(F.symbol_path(ghost.body[1].branches[0][1][0].expr.args[0].callee),'getP_m')
        self.assertNotIn('int_dict',T.DICT_FAMILIES)
        self.assertNotIn('event_array',T.ARRAY_FAMILIES)
        with self.assertRaises(T.Unsupported):T.validate_view_index_binding('stack_picks',P.VIEWS['stack_picks'],'generic')

    def test_missing_off_foreign_clone_and_shadow_reject(self):
        selected=P.nodes(self.program)
        for which in ('pick','use'):
            owner=P.ARMOR if which=='pick'else P.GHOST
            for mode in ('missing','off','foreign_owner','foreign_leaf','clone','shadow'):
                with self.subTest(which=which,mode=mode):
                    cfg=self.config();lowerer=self.lowerer(owner,cfg);node=selected[which]
                    if mode=='missing':cfg.pop(P.POLICY)
                    if mode=='off':cfg[P.POLICY]['enabled']=False
                    if mode=='foreign_owner':lowerer.owner=P.CORE
                    if mode=='foreign_leaf':lowerer.leaf='gd_core_items/Item.gd'
                    if mode=='clone':node=copy.deepcopy(node)
                    if mode=='shadow':lowerer.locals['CoreConst']='item'
                    with self.assertRaises(T.Unsupported):P.lower(lowerer,node,'negative')

    def test_self_super_foreign_core_shape_cannot_fall_through(self):
        selected=P.nodes(self.program)
        parser=self.program.parser
        for which in ('pick','use'):
            owner=P.ARMOR if which=='pick'else P.GHOST
            name='pickRandomStacks'if which=='pick'else'useRandomBuffs'
            for spelling in ('self.'+name+'(1)', '.'+name+'(1)',name+'(1)'):
                decl=parser.Parser(parser.lex_gdscript('func probe():\n\t'+spelling+'\n','probe'),'probe').parse_class()
                node=decl.funcs[0].body[0].expr
                for mode in ('current','missing','off'):
                    cfg=self.config()
                    if mode=='missing':cfg.pop(P.POLICY)
                    if mode=='off':cfg[P.POLICY]['enabled']=False
                    lowerer=self.lowerer(P.CORE,cfg)
                    with self.subTest(which=which,spelling=spelling,mode=mode),self.assertRaises(T.Unsupported):
                        P.lower(lowerer,node,'foreign')

    def test_all_owned_state_and_host_alias_tables_reject_before_remake(self):
        cfg=self.config()
        for owner in (P.ARMOR,P.GHOST):
            for field in self.program.classes[owner].decl.vars:
                bad=copy.deepcopy(cfg);bad.setdefault('fields',{})[owner+'::'+field.name]={'type':'bool','cpp':'false'}
                with self.subTest(field=owner+'::'+field.name),self.assertRaises(T.Unsupported):P.make_policy(self.program,bad)
        protected=[P.ARMOR+'::doCooldownEffect',P.GHOST+'::doCooldownEffect',P.PICK,P.USE,P.EVENT+'::getAmount']
        for section in ('calls','literal_methods','entries','helper_signatures','entry_points'):
            for target in protected:
                bad=copy.deepcopy(cfg);key='probe_alias'
                bad.setdefault(section,{})[key]={'args':[],'result':'void','source_method':target,
                  'owner':target.rsplit('::',1)[0],'method':target.rsplit('::',1)[1],'cpp':'h.skip()'}
                with self.subTest(section=section,target=target),self.assertRaises(T.Unsupported):P.make_policy(self.program,bad)
        P.validate(self.program,cfg) # canonical virtual cooldown dispatch remains allowed

    def test_source_producer_writer_ast_and_enum_drift_reject(self):
        cfg=self.config()
        for owner,method in ((P.CORE,'pickRandomStacks'),(P.CORE,'useRandomBuffs'),
          (P.CHAR,'useStacks'),(P.EVENT,'setParam'),('gd_core/CoreCombatLog.gd','createEvent_Stack')):
            bad=copy.copy(self.program);bad.classes=dict(self.program.classes)
            info=copy.copy(bad.classes[owner]);info.decl=copy.deepcopy(info.decl);bad.classes[owner]=info
            fn=next(f for f in info.decl.funcs if f.name==method);fn.body=[]
            with self.subTest(owner=owner,method=method),self.assertRaises(T.Unsupported):P.make_policy(bad,cfg)
        for name in P.ENUM_DIGESTS:
            bad=copy.deepcopy(cfg);bad['static_calls'][name]['cpp']='h.wrong_enum()'
            with self.assertRaises(T.Unsupported):P.make_policy(self.program,bad)
        # A foreign synthetic AST writer cannot inherit the Source byte hash.
        bad=copy.copy(self.program);bad.classes=dict(self.program.classes)
        info=copy.copy(bad.classes['gd_core_items/AceofSpades.gd']);info.decl=copy.deepcopy(info.decl)
        parser=self.program.parser
        decl=parser.Parser(parser.lex_gdscript('func new_writer(event):\n\tevent.setParam("amount", 1.5)\n','probe'),'probe').parse_class()
        info.decl.funcs.append(decl.funcs[0]);bad.classes[info.key]=info
        with self.assertRaises(T.Unsupported):P.make_policy(bad,cfg)

    def test_wrong_local_tags_private_view_and_loss_amount_scope_reject(self):
        cfg=self.config();selected=P.nodes(self.program)
        for which,local,wrong in (('present','useEvents','event'),('first','useEvents','item_array'),
          ('picks_index','cleansedDebuffs','float_dict'),('amount','event','i64')):
            owner=P.GHOST if which in ('present','first')else P.ARMOR
            lowerer=self.lowerer(owner,cfg);lowerer.locals[local]=wrong
            with self.subTest(which=which),self.assertRaises(T.Unsupported):P.lower(lowerer,selected[which],'wrong_tag')
        for view in P.VIEWS:
            bad=copy.deepcopy(cfg);bad['views'][view]['cpp']='arbitrary::Header'
            with self.assertRaises(T.Unsupported):P.make_policy(self.program,bad)
        lowerer=self.lowerer();lowerer.session.automatic_scalar_state=False
        with self.assertRaises(T.Unsupported):P.lower(lowerer,selected['pick'],'no_canonical_state')

    def test_private_producers_and_tree_resolution_cannot_be_injected(self):
        cfg=self.config();P.validate(self.program,cfg)
        for section in ('calls','static_calls','literal_methods','fields','attributes'):
            bad=copy.deepcopy(cfg)
            bad.setdefault(section,{})['foreign::value']={'args':[],'result':'stack_picks',
                'type':'stack_picks','cpp':'foreign_value'}
            with self.subTest(section=section),self.assertRaises(T.Unsupported):P.make_policy(self.program,bad)
        for name,target in (('CoreConst',P.CORE),('Ghost',P.ARMOR)):
            bad=copy.copy(self.program);bad.by_tree=copy.deepcopy(self.program.by_tree)
            bad.by_tree['gd_core_items'][name]=target
            with self.subTest(name=name),self.assertRaises(T.Unsupported):P.make_policy(bad,cfg)
        for method in P.METHODS:
            with self.assertRaises(T.Unsupported):P.guard_core_compile(P.CORE,method)
        self.assertIsNone(P.guard_core_compile(P.CORE,'activate'))
        for target in (P.CHAR+'::loseStacks',P.CHAR+'::useStacks'):
            bad=copy.deepcopy(cfg)
            bad.setdefault('literal_methods',{})['probe_alias']={'source_method':target,'args':[],'result':'event','cpp':'h.fake()'}
            with self.assertRaises(T.Unsupported):P.make_policy(self.program,bad)

    def test_foreign_host_private_view_argument_rejects_before_remake(self):
        cfg=self.config()
        cfg['calls']['foreign::sink']={'args':['stack_picks'],'result':'void','cpp':'h.foreign_sink({arg0})'}
        with self.assertRaisesRegex(T.Unsupported,'foreign arguments'):
            P.make_policy(self.program,cfg)

    def test_foreign_entry_private_view_argument_rejects_before_remake(self):
        cfg=self.config()
        cfg['entry_points']['foreign_entry']={'args':['use_one_buff_result'],'result':'void'}
        with self.assertRaisesRegex(T.Unsupported,'foreign arguments'):
            P.make_policy(self.program,cfg)

    def test_actual_annotation_wrapper_preserves_all_canonical_keys(self):
        node=P.nodes(self.program)['pick']
        lowerer=self.lowerer()
        self.assertEqual(P.lower(lowerer,node,'actual_int_annotation').type,'stack_picks')
        for key,value in (('foreign_extra',True),('cpp','foreign_state'),('state','foreign_state'),
          ('member','foreign_member'),('annotation_scalar','f64')):
            bad=self.lowerer();bad.used_fields[P.FIELD][key]=value
            with self.subTest(key=key),self.assertRaisesRegex(T.Unsupported,'canonical state'):
                P.lower(bad,node,'foreign_binding')

if __name__=='__main__':unittest.main()
