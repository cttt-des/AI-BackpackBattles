"""Installed Combat service bridges;pure Source/typing checks only."""
import copy
import json
from pathlib import Path
import unittest
import frontend as F
import compile_rules as C
import typed_pass as T
from source_identifier_projection import cpp_function


class CombatServiceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program=F.load_program()
        root=Path(__file__).parent
        cls.main=json.loads((root/'host_contract.json').read_bytes())
        cls.fragment=json.loads((root/'combat_service_contract.json').read_bytes())

    def config(self):
        cfg=copy.deepcopy(self.main)
        for key in ('views','attributes','attribute_source_bindings','calls','source_bindings','dependency_source_bindings'):
            cfg.setdefault(key,{}).update(copy.deepcopy(self.fragment[key]))
        return cfg

    def test_two_actual_consumers_close_without_runtime_claim(self):
        cfg=self.config();cfg['target_item_ids']=[303,338]
        report,_=C.build(self.program,cfg)
        self.assertEqual(report['body_closed_item_ids'],[303,338],report['items'])
        self.assertFalse(report['native_passed'])

    def test_source_and_unchanged_frame_are_bound(self):
        C.Compiler(self.program,self.config())
        for ref in self.fragment['primitive_files']:
            self.assertEqual(F.sha((F.ROOT/ref['path']).read_bytes()),ref['sha256'])
        for ref in self.fragment['runtime_functions']:
            self.assertEqual(F.sha(cpp_function(ref['path'],ref['marker']).encode()),ref['sha256'])
        for key in ('combat_service::hasFatigueStarted','gd_core/CoreCombat.gd::startFatigue',
                    'gd_core/CoreHooks.gd::playFatigueAnimation'):
            bad=self.config()
            bad['source_bindings'][key]['method_ast_sha256']='0'*64
            with self.subTest(key=key),self.assertRaises(T.Unsupported):C.Compiler(self.program,bad)
        # Source distinguishes starting fatigue from having dealt its first tick.
        fn=self.program.method('gd_core/CoreCombat.gd','hasFatigueStarted')[1]
        self.assertEqual(F.symbol_path(fn.body[0].expr.left),'fatigue_counter')

    def test_only_numeric_time_is_admitted_at_float_boundary(self):
        owner='gd_core_items/CombatServiceProbe.gd'
        sources=dict(self.program.sources)
        sources[owner]='extends Item\nfunc run(amount):\n\tctx.combat.advanceTime(amount)\n'
        program=F.Program(self.program.parser,sources,self.program.identities)
        for typ in ('i64','f64','bool'):
            compiler=C.Compiler(program,self.config())
            ir=compiler.compile(owner,owner,'run',[typ],'void')
            cpp=T.CppEmitter(compiler.contract).method(ir)
            self.assertIn('rule_combat_advance_time(',cpp)
            self.assertIn('numeric::as_float(',cpp)
        for typ in ('item','event','descriptor'):
            with self.subTest(typ=typ),self.assertRaises(T.Unsupported):
                C.Compiler(program,self.config()).compile(owner,owner,'run',[typ],'void')


if __name__=='__main__':unittest.main()
