"""Source-bound Float chance modifier checks;no Native execution."""
import copy
import json
from pathlib import Path
import re
import struct
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import compile_rules as C


BASE=Path(__file__).resolve().parent
def fragment():return json.loads((BASE/'chance_bonus_atoms_contract.json').read_bytes())


class ChanceBonusTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parser,cls.sources,cls.identities=F.load_inputs()
        cls.program=F.Program(cls.parser,cls.sources,cls.identities)

    def test_source_float_destination_and_snapshot_order(self):
        owner,fn=self.program.method('gd_core/CoreItem.gd','addBonusChance')
        self.assertEqual(owner,'gd_core/CoreItem.gd')
        self.assertIsNone(fn.params[0].type_ann)
        var=next(v for v in self.program.classes[owner].decl.vars if v.name=='bonusChancePercent_mult')
        self.assertEqual((var.type_ann,var.init.kind,var.init.val),('float','float',0.0))
        ast=F.serialize(fn)
        self.assertEqual(ast['body'][0]['op'],'+=')
        self.assertEqual([F.symbol_path(stmt.expr.args[1]) for stmt in fn.body[1:]],
                         ['CoreConst.ItemStat.Chance','CoreConst.ItemStat.Chance2'])
        stat=next(e for e in self.program.classes['gd_core/CoreConst.gd'].decl.enums if e.name=='ItemStat')
        self.assertEqual((dict(stat.members)['Chance'],dict(stat.members)['Chance2']),(7,8))

    def test_only_actual_core_definition_and_authenticated_proofs(self):
        definitions=[path for path,text in self.sources.items() if re.search(r'^func addBonusChance\(',text,re.M)]
        self.assertEqual(definitions,['gd_core/CoreItem.gd'])
        data=fragment();C.Compiler(self.program,data)
        self.assertEqual(data['host_implementation']['sha256'],F.sha((BASE/'chance_bonus_atoms.inc').read_bytes()))
        for key,row in data['calls'].items():
            self.assertEqual((row['args'],row['result'],row['emits_signals']),(['f64'],'void',[]))
            self.assertEqual(row['dispatches'],['character'])
        changed=copy.deepcopy(data);changed['source_bindings']['item::addBonusChance']['method_ast_sha256']='0'*64
        with self.assertRaises(T.Unsupported):C.Compiler(self.program,changed)

    def test_cpp_preserves_one_live_add_and_two_separate_snapshots(self):
        text=(BASE/'chance_bonus_atoms.inc').read_text(encoding='utf8')
        self.assertIn('numeric::as_float(numeric::add(value,amount))',text)
        self.assertEqual(text.count('rule_log_snapshot_tooltip('),2)
        self.assertLess(text.index('numeric::add('),text.index('receiver,I64{7},true'))
        self.assertLess(text.index('receiver,I64{7},true'),text.index('receiver,I64{8},true'))
        self.assertNotIn('finite(',text)
        self.assertNotRegex(text,r'(?<![A-Za-z_])add_bonus_chance\(')
        self.assertNotIn('/100',text)

    def test_float_sequence_model_does_not_overwrite_or_round_to_f32(self):
        value=0.0
        for amount in [0.1,0.2,-0.05,2**-40]:
            before=value;value=float(before+amount)
            self.assertEqual(struct.pack('<d',value),struct.pack('<d',before+amount))
        self.assertNotEqual(value,struct.unpack('<f',struct.pack('<f',value))[0])

    def compile(self,expression,args=()):
        data=json.loads((BASE/'host_contract.json').read_bytes());new=fragment();leaf='gd_core_items/ChanceBonusProbe.gd'
        for key in ('calls','source_bindings','dependency_source_bindings'):
            data.setdefault(key,{}).update(new[key])
        sources=dict(self.sources);sources[leaf]='extends Item\nfunc run'+('(other:CoreItem)' if args else '()')+':\n\t'+expression+'\n'
        p=F.Program(self.parser,sources,self.identities);c=C.Compiler(p,data)
        ir=c.compile(leaf,leaf,'run',list(args));return T.CppEmitter(c.contract).method(ir)

    def test_fixed_f64_local_external_and_refused_forms(self):
        self.assertIn('h.rule_item_add_bonus_chance(self,',self.compile('addBonusChance(0.5)'))
        self.assertIn('h.rule_item_add_bonus_chance(',self.compile('other.addBonusChance(0.5)',['item']))
        for expression in ['addBonusChance(1)','addBonusChance(true)','addBonusChance(null)',
                           'addBonusChance()','addBonusChance(0.5,null)']:
            with self.subTest(expression=expression),self.assertRaises(T.Unsupported):self.compile(expression)


if __name__=='__main__':unittest.main()
