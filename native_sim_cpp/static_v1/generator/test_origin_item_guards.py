"""Positive Item guards of stable OriginRef values;no Native/full-corpus scan."""
import copy
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import compile_rules as C


def origin_item_guard_contract(program):
    """Explicit class/immutable-read proof fragment for Root's reviewed merge."""
    recipe = json.loads((F.RECIPE / 'recipe.json').read_bytes())
    frozen = ['native_sim_cpp/versions/1.1.10/gd_rt.cpp',
        'native_sim_cpp/versions/1.1.10/native_inline_dispatch.hpp',
        'native_sim_cpp/versions/1.1.10/gen/shards/shard_01.cpp',
        'native_sim_cpp/versions/1.1.10/gen/shards/shard_03.cpp',
        'native_sim_cpp/versions/1.1.10/gen/shards/shard_14.cpp',
        'native_sim_cpp/versions/1.1.10/gen/hdrs/Gd__gd_core_items__Item.hpp']
    runtime = ['native_sim_cpp/static_v1/generator/origin_ref.hpp', 'native_sim_cpp/static_v1/generator/origin_atoms.inc']
    refs = lambda paths: [{'path': path, 'sha256': F.sha((F.ROOT / path).read_bytes())} for path in paths]
    return {'identity_equal': {'character': {'cpp': '({arg0} == {arg1})', 'emits_signals': [],
        'ready_effect': 'readonly_no_dispatch',
        'scope': 'fresh per-battle Character object EntityId0/1;no_entity is Null;object identity,not numeric truth'}},
        'origin_item_guards': {'enabled': True, 'class_symbol': 'Item', 'class_source': 'gd_core_items/Item.gd',
        'class_cpp_meta': 'META_Gd__gd_core_items__Item', 'narrow_methods': ['character'],
        'is_cpp': 'h.rule_origin_is({arg0}, static_v1::OriginClass::item)',
        'narrow_cpp': 'h.rule_origin_as_item_assume_guard({arg0})'},
        'origin_item_guard_source': {'reference_dll_sha256': recipe['target_dll_sha256'],
            'parser_effective_sha256': recipe['generator']['after_sha256'],
            'scope': 'positive_item_same_origin_value_or_readonly_event_local',
            'class_effective_source_sha256': F.sha(program.sources['gd_core_items/Item.gd'].encode()),
            'frozen_cpp': refs(frozen), 'runtime_cpp': refs(runtime)}}


class OriginItemGuardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parser, cls.sources, cls.identities = F.load_inputs()

    def program(self, text, extra=None):
        sources = {'gd_core_items/Item.gd': 'extends Reference\nclass_name Item\n',
                   'gd_core_items/Leaf.gd': 'extends Item\n' + text}
        sources.update(extra or {})
        return F.Program(self.parser, sources, {})

    def contract(self, p):
        c = origin_item_guard_contract(p)
        c.update({'views': {'origin': {'cpp': 'static_v1::OriginRef'}},
            'attributes': {'event::origin': {'type': 'origin', 'readonly': True,
                'cpp': 'h.rule_event_origin({recv})', 'ready_effect': 'readonly_no_dispatch'}},
            'calls': {'event::getOrigin': {'args': [], 'result': 'origin', 'cpp': 'h.rule_event_origin({recv})'},
                'item::character': {'args': [], 'result': 'character', 'cpp': 'h.character({recv})', 'ready_effect': 'readonly_no_dispatch'},
                'builtin::other_event': {'args': [], 'result': 'event', 'cpp': 'h.other_event()'},
                'builtin::write': {'args': [], 'result': 'void', 'cpp': 'h.write()'},
                'builtin::character': {'args': [], 'result': 'character', 'cpp': 'h.own_character()', 'ready_effect': 'readonly_no_dispatch'}},
            'identity_equal': {'character': {'cpp': '({arg0} == {arg1})', 'ready_effect': 'readonly_no_dispatch'}}})
        return c

    def lower(self, text, args=None, contract=None, extra=None):
        p = self.program(text, extra)
        c = C.Compiler(p, contract or self.contract(p))
        ir = c.compile('gd_core_items/Leaf.gd', 'gd_core_items/Leaf.gd', 'run', args or ['event'])
        return c, ir, T.CppEmitter(c.contract).method(ir)

    def test_and_rhs_keeps_two_source_origin_reads_and_real_item_dispatch(self):
        _, ir, cpp = self.lower('func run(event:CoreEvent)->bool:\n\treturn event.getOrigin() is Item and event.getOrigin().character()==character()\n')
        self.assertEqual(cpp.count('h.rule_event_origin('), 2)
        self.assertIn('h.rule_origin_is(', cpp)
        self.assertIn('h.rule_origin_as_item_assume_guard(', cpp)
        self.assertIn('h.character(', cpp)
        self.assertLess(cpp.index('h.rule_origin_is('), cpp.index('h.rule_origin_as_item_assume_guard('))
        self.assertEqual(ir['result'], 'bool')

    def test_if_true_branch_and_saved_origin_value_are_supported(self):
        _, _, cpp = self.lower('func run(event:CoreEvent)->CoreCharacter:\n\tvar origin=event.origin\n\tif origin is Item:\n\t\treturn origin.character()\n\treturn null\n')
        self.assertEqual(cpp.count('h.rule_event_origin('), 1)
        self.assertIn('h.rule_origin_as_item_assume_guard(', cpp)

    def test_attribute_and_getter_read_share_only_the_same_event_local(self):
        _, _, cpp = self.lower('func run(event:CoreEvent)->bool:\n\treturn event.origin is Item and event.getOrigin().character()==character()\n')
        self.assertEqual(cpp.count('h.rule_event_origin('), 2)
        with self.assertRaises(T.Unsupported):
            self.lower('func run(event:CoreEvent,other:CoreEvent)->bool:\n\treturn event.origin is Item and other.origin.character()==character()\n', ['event','event'])

    def test_unguarded_or_not_false_branch_and_join_do_not_narrow(self):
        bodies = ['return event.origin.character()',
            'return event.origin is Item or event.origin.character()==character()',
            'if not(event.origin is Item):\n\t\treturn event.origin.character()\n\treturn null',
            'if event.origin is Item:\n\t\tpass\n\telse:\n\t\treturn event.origin.character()\n\treturn null',
            'if event.origin is Item:\n\t\tpass\n\treturn event.origin.character()']
        for body in bodies:
            with self.subTest(body=body), self.assertRaises(T.Unsupported): self.lower('func run(event:CoreEvent):\n\t' + body + '\n')

    def test_rebinding_unknown_write_and_loop_backedge_invalidate_proof(self):
        bodies = ['event=other_event()\n\t\treturn event.origin.character()',
                  'write()\n\t\treturn event.origin.character()',
                  'var origin=event.origin\n\t\torigin=other_event().origin\n\t\treturn origin.character()',
                  'for origin in []:\n\t\t\treturn event.origin.character()']
        for body in bodies:
            with self.subTest(body=body), self.assertRaises(T.Unsupported):
                self.lower('func run(event:CoreEvent):\n\tif event.origin is Item:\n\t\t' + body + '\n')
        with self.assertRaises(T.Unsupported):
            self.lower('func run(event:CoreEvent)->bool:\n\treturn other_event().origin is Item and other_event().origin.character()==character()\n')
        with self.assertRaises(T.Unsupported):
            self.lower('func run(event:CoreEvent,other:CoreEvent):\n\tif event.origin is Item:\n\t\tevent=other\n\t\treturn event.origin.character()\n', ['event','event'])
        with self.assertRaises(T.Unsupported):
            self.lower('func run(event:CoreEvent,other:CoreEvent):\n\tvar origin=event.origin\n\tif origin is Item:\n\t\torigin=other.origin\n\t\treturn origin.character()\n', ['event','event'])

    def test_other_classes_methods_and_class_shadows_remain_rejected(self):
        for expression in ('event.origin is CoreItem', 'event.origin is Object', 'event.origin.isEmpty()',
                           '(event.origin is Item) and event.origin.addSpeed(1.0)'):
            with self.subTest(expression=expression), self.assertRaises(T.Unsupported):
                self.lower('func run(event:CoreEvent):\n\treturn ' + expression + '\n')
        for declaration in ('var Item=0\n', 'enum Item {X}\n'):
            with self.subTest(declaration=declaration), self.assertRaises(T.Unsupported):
                self.lower(declaration + 'func run(event:CoreEvent):\n\treturn event.origin is Item\n')
        with self.assertRaises(T.Unsupported):
            self.lower('func run(event:CoreEvent,Item:int):\n\treturn event.origin is Item\n', ['event','i64'])

    def test_explicit_source_proof_and_readonly_origin_contract_required(self):
        text = 'func run(event:CoreEvent):\n\treturn event.origin is Item\n'
        for change in ('off','cpp_meta','source_hash','cpp_hash','writable'):
            p = self.program(text); c = self.contract(p)
            if change == 'off': c['origin_item_guards']['enabled'] = False
            if change == 'cpp_meta': c['origin_item_guards']['class_cpp_meta'] = 'META_Gd__gd_core__Item'
            if change == 'source_hash': c['origin_item_guard_source']['class_effective_source_sha256'] = '0'*64
            if change == 'cpp_hash': c['origin_item_guard_source']['runtime_cpp'][0]['sha256'] = '0'*64
            if change == 'writable': c['attributes']['event::origin']['readonly'] = False
            with self.subTest(change=change), self.assertRaises(T.Unsupported):
                self.lower(text, contract=c)

    def test_actual_four_source_methods_and_evil_hat_int_loop_boundary(self):
        p = F.Program(self.parser, self.sources, self.identities)
        c = json.loads((Path(__file__).resolve().parent/'host_contract.json').read_text(encoding='utf8'))
        fragment = json.loads((Path(__file__).resolve().parent/'origin_atoms_contract.json').read_text(encoding='utf8'))
        for key in ('views','attributes','calls','source_bindings','attribute_source_bindings'):
            c.setdefault(key,{}).update(copy.deepcopy(fragment.get(key,{})))
        guard = origin_item_guard_contract(p)
        c.setdefault('identity_equal',{}).update(guard.pop('identity_equal'))
        c.update(guard)
        compiler = C.Compiler(p,c)
        methods = [('gd_core_items/Gems/CorruptedCrystal.gd','onOpponentDebuffsChanged'),
            ('gd_core_items/Exclusive/ChainWhip.gd','onOpponentBuffsChanged'),
            ('gd_core_items/Exclusive/EvilHat.gd','onOpponentBuffsChanged')]
        for owner,name in methods:
            with self.subTest(method=owner+'::'+name):
                ir = compiler.compile(owner,owner,name,['i64','event'])
                cpp = T.CppEmitter(compiler.contract).method(ir)
                self.assertIn('rule_origin_as_item_assume_guard',cpp)
                self.assertEqual(cpp.count('rule_event_origin('),2)
        owner='gd_core_items/ManaPotion.gd'; name='onManaChanged'
        fn=p.method(owner,name)[1]
        lowerer=C.SessionLowerer(compiler,owner,owner)
        lowerer.locals={'amount':'i64','event':'event'}
        guard=lowerer.expr(fn.body[1].branches[0][0],'$.body[1].condition')
        code,_=T.CppEmitter(compiler.contract).expr(guard,'')
        self.assertEqual('\n'.join(code).count('rule_event_origin('),2)
        self.assertIn('rule_origin_as_item_assume_guard','\n'.join(code))
        try:
            compiler.compile(owner,owner,name,['i64','event'])
        except T.Unsupported as error:
            self.assertTrue(any(gap in str(error) for gap in
                ('descriptor.activationAni','literal item signal emit','item::triggerPotion','activate.params[3].default')))
            # Independent named animation/emission/dispatch/default gaps,not an Origin success.
        owner='gd_core_items/Exclusive/EvilHat.gd'
        with self.assertRaisesRegex(T.Unsupported,'for-loop'):
            compiler.compile(owner,owner,'onDebuffsChanged',['i64','event'])


if __name__ == '__main__': unittest.main()
