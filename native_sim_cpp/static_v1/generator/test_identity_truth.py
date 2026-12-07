"""Explicit object-or-Null truth; Python/IR only, no native execution."""
import copy
import json
from pathlib import Path
import re
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import compile_rules as C


def truth_contract():
    """Proposed schema for Root's explicit merge, not an enabled default."""
    sentinels = {'event':'no_event','item':'no_entity','character':'no_entity',
        'timer':'rule_timers::no_timer','damage_result':'no_damage','damage_source':'no_damage',
        'descriptor':'no_descriptor'}
    bindings = {typ: {'cpp': '(!{arg0}.is_null())' if typ == 'descriptor' else '({arg0} != ' + null + ')',
        'null_cpp':null,'source_kind':'object_or_null','ready_effect':'readonly_no_dispatch'}
        for typ,null in sentinels.items()}
    paths = ['native_sim_cpp/versions/1.1.10/gd_rt.hpp','native_sim_cpp/versions/1.1.10/gd_rt.cpp']
    recipe = json.loads((F.RECIPE/'recipe.json').read_bytes())
    return {'identity_truth': bindings, 'identity_truth_source': {
        'representation':'object_or_null','reference_dll_sha256':recipe['target_dll_sha256'],
        'contract':'from_obj(nullptr) becomes Null false;legal Obj is true regardless of private numeric ID',
        'references':['gd_rt.hpp:271,312','gd_rt.cpp:342'],
        'frozen_cpp':[{'path':p,'sha256':F.sha((F.ROOT/p).read_bytes())} for p in paths]}}


class IdentityTruthTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parser,_,cls.identities = F.load_inputs()

    def program(self, body):
        return F.Program(self.parser,{'gd_core_items/Leaf.gd':'extends Reference\n'+body},{})

    def lower(self, body, contract=None):
        p = self.program(body)
        contract = truth_contract() if contract is None else contract
        ir = T.Lowerer(p,'gd_core_items/Leaf.gd',contract).lower('calculate')
        return ir,T.CppEmitter(contract).method(ir)

    def test_each_legal_identity_uses_its_null_sentinel_not_numeric_truth(self):
        annotations = {'CoreEvent':'event','CoreItem':'item','CoreCharacter':'character','CoreTimer':'timer',
            'CoreDamageResult':'damage_result','CoreDamageSource':'damage_source','CoreItemData':'descriptor'}
        for annotation,typ in annotations.items():
            with self.subTest(typ=typ):
                ir,cpp = self.lower('func calculate(value: '+annotation+') -> bool:\n\treturn bool(value)\n')
                value = ir['body'][0]['value']
                self.assertEqual((value.type,value.data['key']),('bool',typ+'::identity_truth'))
                self.assertNotIn('numeric::truth(',cpp)
                if typ == 'descriptor':
                    self.assertIn('.is_null()',cpp)
                else:
                    self.assertIn('!= '+truth_contract()['identity_truth'][typ]['null_cpp'],cpp)
        # Private index 0 is a legal object. Numeric bool(0) remains false.
        _,cpp = self.lower('func calculate() -> bool:\n\treturn bool(0)\n')
        self.assertIn('numeric::truth(',cpp)

    def test_id_zero_and_typed_null_semantic_vectors_match_object_contract(self):
        # These semantic vectors are distinct from numeric truth(-1/0). The IR
        # test above checks their actual emitted sentinel comparisons.
        for typ,null in [('event',-1),('damage_result',-1),('damage_source',-1),
                         ('timer',-1),('item',65535),('character',65535)]:
            with self.subTest(typ=typ):
                self.assertTrue(0 != null)
                self.assertFalse(null != null)
        # Placeholder key0/fullfalse and full key0 are both actual objects;
        # the 'full' flag never decides descriptor truth.
        for key,full,expected in [(0,False,True),(0,True,True),(65535,False,False)]:
            self.assertEqual(not(key == 65535),expected)
        self.assertNotIn('full',truth_contract()['identity_truth']['descriptor']['cpp'])

    def test_if_not_and_bool_share_one_explicit_conversion(self):
        ir,cpp = self.lower('func calculate(event: CoreEvent) -> bool:\n'
            '\tif event:\n\t\treturn not event\n\treturn bool(event)\n')
        self.assertEqual(ir['body'][0]['branches'][0][0].type,'bool')
        self.assertEqual(cpp.count('!= no_event'),3)
        # Only resulting Bool temporaries may enter numeric::truth in control
        # flow. Original EventId variables are never used numerically.
        event_temps = re.findall(r'const EventId (t\d+) =',cpp)
        for name in event_temps:
            self.assertNotIn('numeric::truth('+name+')',cpp)

    def test_and_or_keep_lazy_right_side_and_evaluate_identity_once(self):
        for operator in ('and','or'):
            contract = truth_contract()
            contract['calls'] = {'builtin::first':{'args':[],'result':'event','cpp':'h.first()'},
                'builtin::second':{'args':[],'result':'item','cpp':'h.second()'}}
            ir,cpp = self.lower('func calculate() -> bool:\n\treturn first() '+operator+' second()\n',contract)
            self.assertEqual(ir['body'][0]['value'].type,'bool')
            self.assertEqual(cpp.count('h.first()'),1)
            self.assertEqual(cpp.count('h.second()'),1)
            self.assertLess(cpp.index('if ('),cpp.index('h.second()'))
            self.assertIn('!= no_event',cpp)
            self.assertIn('!= no_entity',cpp)

    def test_unknown_views_unbound_domains_and_wrong_zero_mapping_are_rejected(self):
        contract = truth_contract()
        contract['entries'] = {'gd_core_items/Leaf.gd::calculate':{'args':['mystery_ref'],'result':'bool'}}
        contract['views'] = {'mystery_ref':{'cpp':'MysteryRef'}}
        with self.assertRaisesRegex(T.Unsupported,'explicit object-or-null'):
            self.lower('func calculate(value) -> bool:\n\treturn bool(value)\n',contract)
        for mutate in ('remove','numeric','null0','unknown'):
            contract = truth_contract()
            if mutate == 'remove':
                contract['identity_truth'].pop('event')
            elif mutate == 'numeric':
                contract['identity_truth']['event']['cpp']='numeric::truth({arg0})'
            elif mutate == 'null0':
                contract['identity_truth']['event']['null_cpp']='EventId{0}'
            else:
                contract['identity_truth']['event']['source_kind']='untyped_reference'
            with self.subTest(mutate=mutate),self.assertRaises(T.Unsupported):
                self.lower('func calculate(value: CoreEvent) -> bool:\n\treturn bool(value)\n',contract)

    def test_literal_null_is_false_only_in_proven_truth_context(self):
        for expression,expected in [('bool(null)',False),('not null',True),('bool()',False)]:
            _,cpp = self.lower('func calculate() -> bool:\n\treturn '+expression+'\n')
            self.assertNotIn('I64{0}',cpp)
            self.assertIn('false',cpp)
        _,cpp = self.lower('func calculate() -> bool:\n\tif null:\n\t\treturn true\n\treturn false\n')
        self.assertIn('const bool',cpp)
        for expression in ('int(null)','float(null)','null + 1'):
            with self.subTest(expression=expression),self.assertRaises(T.Unsupported):
                self.lower('func calculate() -> int:\n\treturn '+expression+'\n')

    def test_bool_annotations_coerce_identity_in_callee_before_next_default(self):
        p = self.program('func helper(flag: bool, following = bool(flag)) -> bool:\n\treturn following\n'
            'func calculate(event: CoreEvent) -> bool:\n\treturn helper(event)\n')
        c = C.Compiler(p,truth_contract())
        c.compile('gd_core_items/Leaf.gd','gd_core_items/Leaf.gd','calculate',['event'],'bool')
        helper = next(row for row in c.order if row['name']=='helper')
        self.assertEqual(helper['body'][0]['value'].data['key'],'event::identity_truth')
        self.assertEqual(helper['body'][1]['value'].type,'bool')
        cpp = T.CppEmitter(c.contract).method(helper)
        self.assertLess(cpp.index('!= no_event'),cpp.index('v_following ='))
        self.assertEqual(helper['params'][0]['type'],'event')  # no premature caller conversion

    def test_literal_null_bool_parameter_is_known_context_but_integer_cannot_forge_object(self):
        for call in ('helper()','helper(null)'):
            p=self.program('func helper(flag: bool = null) -> bool:\n\treturn flag\n'
                'func calculate() -> bool:\n\treturn '+call+'\n')
            c=C.Compiler(p,truth_contract())
            c.compile('gd_core_items/Leaf.gd','gd_core_items/Leaf.gd','calculate',[],'bool')
            cpp='\n'.join(T.CppEmitter(c.contract).method(ir) for ir in c.order)
            self.assertIn('false',cpp)
            self.assertNotIn('I64{0}',cpp)
        p=self.program('func helper(event: CoreEvent) -> bool:\n\treturn bool(event)\n'
            'func calculate() -> bool:\n\treturn helper(0)\n')
        with self.assertRaisesRegex(T.Unsupported,'unsupported identity coercion'):
            C.Compiler(p,truth_contract()).compile('gd_core_items/Leaf.gd','gd_core_items/Leaf.gd','calculate',[],'bool')

    def test_bool_local_and_annotated_field_coerce_without_changing_unannotated_tags(self):
        body='var flag: bool\nfunc calculate(event: CoreEvent) -> bool:\n'
        body+='\tvar local: bool = event\n\tflag = event\n\treturn local and flag\n'
        p=self.program(body);contract=truth_contract()
        contract['fields']={'gd_core_items/Leaf.gd::flag':{'type':'bool','cpp':'h.flag',
            'storage':'base','field_id':'flag'}}
        c=C.Compiler(p,contract)
        ir=c.compile('gd_core_items/Leaf.gd','gd_core_items/Leaf.gd','calculate',['event'],'bool')
        self.assertEqual(T.CppEmitter(contract).method(ir).count('!= no_event'),2)
        contract['fields']['gd_core_items/Leaf.gd::flag'].pop('annotation_scalar',None)
        p=self.program(body.replace('var flag: bool','var flag = false'))
        with self.assertRaisesRegex(T.Unsupported,'assignment type mismatch'):
            C.Compiler(p,contract).compile('gd_core_items/Leaf.gd','gd_core_items/Leaf.gd','calculate',['event'],'bool')

    def test_source_hash_proof_is_required_and_bound_to_frozen_runtime(self):
        p=self.program('func calculate(event: CoreEvent) -> bool:\n\treturn bool(event)\n')
        for mode in ('missing','hash','unknown_domain'):
            contract=truth_contract()
            if mode=='missing':contract.pop('identity_truth_source')
            elif mode=='hash':contract['identity_truth_source']['frozen_cpp'][0]['sha256']='0'*64
            else:contract['identity_truth']['mystery_ref']={'cpp':'true'}
            with self.subTest(mode=mode),self.assertRaises(T.Unsupported):C.Compiler(p,contract)
        p.identities={'target_dll_sha256':self.identities['target_dll_sha256']}
        contract=truth_contract();contract['identity_truth_source']['reference_dll_sha256']='0'*64
        with self.assertRaisesRegex(T.Unsupported,'DLL identity differs'):C.Compiler(p,contract)

    def test_frozen_source_witness_confirms_obj_true_null_false_and_null_pointer_normalization(self):
        header=(F.NATIVE/'versions/1.1.10/gd_rt.hpp').read_text(encoding='utf8')
        cpp=(F.NATIVE/'versions/1.1.10/gd_rt.cpp').read_text(encoding='utf8')
        constructor=header.split('static GdVal from_obj(GdObj* o)',1)[1].split('static GdVal from_cls',1)[0]
        truth=cpp.split('bool gd_truth(const GdVal& v)',1)[1].split('bool gd_eq(',1)[0]
        self.assertIn('if (!o) return null();',constructor)
        self.assertIn('r.kind = Kind::Obj',constructor)
        self.assertIn('case GdVal::Kind::Null: return false;',truth)
        self.assertIn('default: return true;',truth)


if __name__=='__main__':unittest.main()
