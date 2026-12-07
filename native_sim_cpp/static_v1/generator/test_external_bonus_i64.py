"""Text-only Source/fragment/component checks. No Program or Native loader."""
import hashlib
import json
from pathlib import Path
import re
import unittest
import frontend as F
from source_identifier_projection import cpp_function

G=Path(__file__).parent

def sha(data):return hashlib.sha256(data).hexdigest()
def strip(text):return re.sub(r'\s+','',re.sub(r'/\*.*?\*/|//[^\n]*','',text,flags=re.S))

class ExternalBonusI64Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.contract=json.loads((G/'external_bonus_i64_contract.json').read_bytes())
        cls.cpp=(F.ROOT/'native_sim_cpp/static_v1/tests/external_bonus_i64_tests.cpp').read_text(encoding='utf8')

    def test_disabled_pending_and_exact_proposed_shape(self):
        self.assertFalse(self.contract['external_bonus_i64']['enabled'])
        rows=self.contract['proposed_merge']['calls']['item::addBonusDamage']
        self.assertEqual(rows,[{'args':['i64'],'cpp':'h.rule_external_add_bonus_damage({recv}, {arg0}, true)','result':'void'}])
        self.assertEqual(self.contract['external_bonus_i64']['native_runs'],0)
        self.assertFalse(self.contract['external_bonus_i64']['caller_FP_proven'])

    def test_real_helper_and_old_float_wrapper_unchanged(self):
        for row in self.contract['functions']:
            self.assertEqual(sha(cpp_function(row['path'],row['marker']).encode()),row['sha256'],row['marker'])
        actual=self.cpp.split('// BEGIN ACTUAL_HELPER\n',1)[1].split('\n// END ACTUAL_HELPER',1)[0]
        self.assertEqual(actual,cpp_function('native_sim_cpp/static_v1/generator/host_methods.inc','template<class N> void rule_add_bonus_damage('))
        self.assertEqual(sha(actual.encode()),'6e0515ba25f5f95372e30e96586d72dfbafd97724fcef3d982fc1cab0ee92660')

    def test_component_wrapper_matches_proposed_null_first_delegate(self):
        body=self.cpp.split('// BEGIN PROPOSED_WRAPPER\n',1)[1].split('\n// END PROPOSED_WRAPPER',1)[0]
        self.assertEqual(strip(body),strip(self.contract['proposed_wrapper']))
        self.assertNotIn('as_float',body);self.assertNotIn('double',body)
        self.assertLess(body.index('receiver==no_entity'),body.index('rule_add_bonus_damage('))

    def test_source_files_and_exact_declaration_inventory(self):
        for row in self.contract['source_files']:
            self.assertEqual(sha((F.ROOT/row['path']).read_bytes()),row['sha256'])
        found={k:[]for k in self.contract['complete_declaration_inventory']}
        for tree in ('gd_core','gd_core_items'):
            for path in (F.NATIVE/tree).rglob('*.gd'):
                text=path.read_text(encoding='utf8')
                for name in found:
                    if re.search(r'^func\s+'+name+r'\(',text,re.M):found[name].append(path.relative_to(F.NATIVE).as_posix())
        self.assertEqual({k:sorted(v)for k,v in found.items()},self.contract['complete_declaration_inventory'])
        core=(F.NATIVE/'gd_core/CoreItem.gd').read_text(encoding='utf8')
        body=core.split('func addBonusDamage(',1)[1].split('\nfunc ',1)[0]
        self.assertIn('removable: bool = true',body)
        self.assertLess(body.index('bonusMinDam +='),body.index('bonusMaxDam +='))
        self.assertLess(body.index('bonusMaxDam +='),body.index('removableDam +='))
        self.assertLess(body.index('removableDam +='),body.index('snapshotItemTooltipStat'))
        self.assertEqual(body.count('snapshotItemTooltipStat'),2)

    def test_all_canonical_character_and_producer_bindings_still_exact(self):
        main=json.loads((G/'host_contract.json').read_bytes())
        for section,key,row in self.contract['canonical_existing_bindings']:
            # The external row is permitted to append ONLY this one proposed
            # I64 shape after Root installs it. Existing F64 rows stay exact.
            actual=main.get(section,{}).get(key)
            if section=='calls'and key=='item::addBonusDamage':
                proposed=self.contract['proposed_merge']['calls'][key][0]
                self.assertIn(actual,(row,row+[proposed]))
            else:self.assertEqual(actual,row,(section,key))

    def test_independent_source_return_CSR_and_failure_capability(self):
        self.assertIn('__attribute__((noinline,noipa))\nF64 source_range_return',self.cpp)
        source_range=self.cpp.split('F64 source_range_return',1)[1].split('\n}',1)[0]
        self.assertIn('return rng.randf_range(from,to)',source_range)
        self.assertNotIn('volatile F64',self.cpp)
        self.assertNotIn('0x20u',self.cpp) # no synthetic precision or masked assertion
        self.assertIn('for(unsigned mode=0;mode<16;++mode)',self.cpp)
        self.assertIn('for(unsigned sticky:{0u,5u})',self.cpp)
        self.assertIn('check(acsr==bcsr',self.cpp)
        self.assertIn('rng_equal(a.s.rng.core,b.s.rng.core)',self.cpp)
        self.assertIn('buff_label_timestamps',self.cpp)

    def test_installed_i64_wrapper_when_available(self):
        host=(G/'host_methods.inc').read_text(encoding='utf8')
        marker='void rule_external_add_bonus_damage(EntityId receiver,I64 amount,bool removable)'
        if marker not in host:self.skipTest('Root has not installed proposed wrapper;not an integration pass')
        self.assertEqual(strip(cpp_function('native_sim_cpp/static_v1/generator/host_methods.inc',marker)),strip(self.contract['proposed_wrapper']))

if __name__=='__main__':unittest.main()
