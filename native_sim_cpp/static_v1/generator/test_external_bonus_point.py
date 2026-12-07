"""Read-only byte/Source/receipt checks;no Program,CDLL,compiler or Native run."""
import hashlib,json,re,unittest,zipfile
from pathlib import Path
import frontend as F
from source_identifier_projection import cpp_function
G=Path(__file__).parent

def sha(value):return hashlib.sha256(value).hexdigest()
def digest(value):return sha(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode())
def normalized(value):return re.sub(r'\s+','',value)

class ExternalBonusPointTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.contract=json.loads((G/'external_bonus_point_contract.json').read_bytes())
        cls.cpp=(F.ROOT/cls.contract['component']['path']).read_text(encoding='utf8')
    def test_actual_whole_helper_slice_and_inverse_old_body(self):
        c=self.contract
        for row in c['functions']:
            self.assertEqual(sha(cpp_function(row['path'],row['marker']).encode()),row['sha256'],row['marker'])
        actual=self.cpp.split('// BEGIN ACTUAL_HELPER\n',1)[1].split('\n// END ACTUAL_HELPER',1)[0]
        self.assertEqual(actual,cpp_function(c['functions'][0]['path'],c['functions'][0]['marker']))
        self.assertEqual(sha(actual.encode()),c['repair']['helper_after'])
        point='        if(retain_visual_rng) {\n            visual::Point point{};\n            const auto status=visuals.next_item_label_position(s,self,point);\n            const volatile F64 x=point.x,y=point.y;\n            (void)x;(void)y;\n            checked_visual(status);\n        }'
        self.assertEqual(actual.count(point),1)
        inverse=actual.replace(point,'        if(retain_visual_rng)checked_visual(visuals.item_label(s,self));')
        self.assertEqual(sha(inverse.encode()),c['repair']['helper_before'])
        self.assertLess(actual.index('bonus_min_damage=numeric::add'),actual.index('bonus_max_damage=numeric::add'))
        self.assertLess(actual.index('bonus_max_damage=numeric::add'),actual.index('removable_damage=numeric::add'))
        self.assertLess(actual.index('removable_damage=numeric::add'),actual.index('next_item_label_position'))
        self.assertLess(actual.index('(void)x;(void)y'),actual.index('checked_visual(status)'))
        self.assertEqual(actual.count('next_item_label_position'),1)
    def test_complete_Source_snapshot_and_bindings(self):
        c=self.contract
        for row in c['source_files']+c['frozen_cpp']:
            self.assertEqual(sha((F.ROOT/row['path']).read_bytes()),row['sha256'],row['path'])
        found={name:[]for name in c['complete_declaration_inventory']}
        for tree in ('gd_core','gd_core_items'):
            for path in (F.NATIVE/tree).rglob('*.gd'):
                text=path.read_text(encoding='utf8')
                for name in found:
                    if re.search(r'^func\s+'+name+r'\(',text,re.M):found[name].append(path.relative_to(F.NATIVE).as_posix())
        self.assertEqual({k:sorted(v)for k,v in found.items()},c['complete_declaration_inventory'])
        main=json.loads((G/'host_contract.json').read_bytes())
        for section,key,row in c['canonical_existing_bindings']:
            actual=main.get(section,{}).get(key)
            if section=='calls'and key=='item::addBonusDamage':
                self.assertIn(actual,(row,row+c['proposed_merge']['calls'][key]))
            else:self.assertEqual(actual,row,(section,key))
        core=(F.NATIVE/'gd_core/CoreItem.gd').read_text(encoding='utf8')
        body=core.split('func addBonusDamage(',1)[1].split('\nfunc ',1)[0]
        self.assertIn('removable: bool = true',body)
        self.assertLess(body.index('bonusMinDam +='),body.index('bonusMaxDam +='))
        self.assertLess(body.index('bonusMaxDam +='),body.index('removableDam +='))
        self.assertLess(body.index('removableDam +='),body.index('snapshotItemTooltipStat'))
        self.assertEqual(body.count('snapshotItemTooltipStat'),2)
        self.assertLess(body.rindex('snapshotItemTooltipStat'),body.index('spawnLabel'))
        pinned={row['marker']for row in c['functions']}
        self.assertIn('EntityId rule_gem_core_get_item(',pinned)
        self.assertIn('bool rule_base_is_weapon(',pinned)
    def test_original_I64_reference_and_failure_evidence_unchanged(self):
        c=self.contract
        for row in (c['reference']['old_cpp'],c['reference']['old_contract'],c['reference']['old_test']):
            self.assertEqual(sha((F.ROOT/row['path']).read_bytes()),row['sha256'])
        for marker,expected in c['reference']['unchanged_functions'].items():
            old=cpp_function(c['reference']['old_cpp']['path'],marker)
            new=cpp_function(c['component']['path'],marker)
            self.assertEqual(old,new,marker);self.assertEqual(sha(new.encode()),expected)
            self.assertNotIn('volatile',re.sub(r'//[^\n]*','',new))
        failure=c['historical_failure']
        record=json.loads((F.ROOT/failure['gate']).read_bytes())['components'][failure['component_key']][failure['record_key']]
        self.assertEqual(digest(record),failure['record_sha256'])
        self.assertFalse(record['passed']);self.assertEqual(record['result'],{'passed':False,'checks':153})
        self.assertIn('xor=00000020',record['run']['output'])
        self.assertEqual(sha((F.ROOT/failure['source_archive']).read_bytes()),failure['source_archive_sha256'])
    def test_passed_managed_receipt_and_actual_archive_binding(self):
        component=self.contract['component'];expected=component['record']
        self.assertEqual(component['receipt_gate'],'output/_v1110/static_v1/wave1/gate.json')
        record=json.loads((F.ROOT/component['receipt_gate']).read_bytes())['components'][component['component_key']][component['record_key']]
        self.assertEqual(record,expected);self.assertEqual(digest(record),component['record_sha256'])
        self.assertTrue(record['passed']);self.assertTrue(record['result']['passed'])
        self.assertEqual(record['result']['checks'],34260)
        self.assertEqual(record['compile']['exit_code'],0);self.assertEqual(record['run']['exit_code'],0)
        self.assertEqual(json.loads(record['run']['output']),record['result'])
        self.assertEqual(record['identity']['sources'][component['path']],component['sha256'])
        self.assertEqual(sha((F.ROOT/component['path']).read_bytes()),component['sha256'])
        self.assertEqual(sha((F.ROOT/record['source_archive']).read_bytes()),record['source_archive_sha256'])
        self.assertEqual(sha((F.ROOT/record['artifact']).read_bytes()),record['exe_sha256'])
        with zipfile.ZipFile(F.ROOT/record['source_archive'])as archive:
            for path,expected_sha in record['identity']['sources'].items():
                self.assertEqual(sha(archive.read(path)),expected_sha,path)
                self.assertEqual(sha((F.ROOT/path).read_bytes()),expected_sha,path)
    def test_independent_fullCSR_and_real_labels_not_synthetic_flags(self):
        text=self.cpp
        self.assertIn('for(unsigned mode=0;mode<16;++mode)',text)
        self.assertIn('for(unsigned sticky:{0u,5u})',text)
        self.assertIn('((mode&4u)?0x8000u:0u)',text)
        self.assertIn('((mode&8u)?0x40u:0u)',text)
        self.assertNotIn('0x20u',text)
        self.assertIn('check(acsr==bcsr',text);self.assertIn('check((acsr&sticky)==sticky',text)
        self.assertIn('for(bool retain:{false,true})',text)
        self.assertIn('for(bool busy:{false,true})',text)
        self.assertIn('actual_shared_scalar(a,amount,removable)',text)
        self.assertIn('reference_shared_scalar(b,amount,removable)',text)
        self.assertIn('direct_shared_case(amount)',text)
        self.assertIn('for(bool amount:{false,true})',text)
        self.assertIn('for(F64 amount:{F64{0},F64{1},F64{-1}})',text)
        self.assertIn('rng_equal(a.s.rng.core,b.s.rng.core)',text)
        self.assertIn('rng_equal(a.s.rng.math,b.s.rng.math)',text)
        self.assertIn('for(unsigned n=0;n<5;++n)',text)
        self.assertIn('buff_label_timestamps',text)
        reference=cpp_function(self.contract['component']['path'],'void reference_entry(')
        self.assertLess(reference.index('bonus_min_damage='),reference.index('bonus_max_damage='))
        self.assertLess(reference.index('removable_damage='),reference.index('readonly_actors+=2'))
        self.assertLess(reference.index('readonly_actors+=2'),reference.index('source_label'))
        self.assertIn('return rng.randf_range(from,to)',cpp_function(self.contract['component']['path'],'F64 source_range_return('))
    def test_proposed_I64_wrapper_preserves_after_ANF_Null_default(self):
        c=self.contract
        self.assertEqual(c['proposed_merge']['calls']['item::addBonusDamage'],[{'args':['i64'],'cpp':'h.rule_external_add_bonus_damage({recv}, {arg0}, true)','result':'void'}])
        wrapper=self.cpp.split('// BEGIN PROPOSED_WRAPPER\n',1)[1].split('\n// END PROPOSED_WRAPPER',1)[0]
        self.assertEqual(normalized(wrapper),normalized(c['proposed_wrapper']))
        self.assertLess(wrapper.index('receiver==no_entity'),wrapper.index('rule_add_bonus_damage'))
        self.assertNotIn('as_float',wrapper);self.assertNotIn('double',wrapper)
        self.assertIn('h.caller==0xABu',self.cpp)
        self.assertIn('after==csr',self.cpp)
    def test_legacy_external_F64_onearg_is_separate_unmodified(self):
        c=self.contract
        row=next(row for section,key,row in c['canonical_existing_bindings']if section=='calls'and key=='item::addBonusDamage')
        one=next(r for r in row if r['args']==['f64'])
        self.assertEqual(one['cpp'],'h.add_bonus_damage({recv}, {arg0})')
        legacy=next(r for r in c['functions']if r['marker'].lstrip().startswith('void add_bonus_damage('))
        body=cpp_function(legacy['path'],legacy['marker'])
        self.assertEqual(sha(body.encode()),legacy['sha256'])
        self.assertIn('visuals.item_label',body);self.assertNotIn('volatile',body)
        self.assertNotIn('next_item_label_position',body)
    def test_installed_I64_wrapper_when_available(self):
        marker='void rule_external_add_bonus_damage(EntityId receiver,I64 amount,bool removable)'
        path='native_sim_cpp/static_v1/generator/host_methods.inc'
        if marker not in (F.ROOT/path).read_text(encoding='utf8'):
            self.skipTest('Root I64 wrapper not installed;managed Point component is not an installed275 pass')
        self.assertEqual(normalized(cpp_function(path,marker)),normalized(self.contract['proposed_wrapper']))

if __name__=='__main__':unittest.main()
