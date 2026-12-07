"""Pure reader/CLI identity checks;hash real DLL files but NEVER load them.

Successful build authentication is not diagnostic/gameplay equivalence proof.
No old gate,cache,receipt,shared verifier or Native input is written here.
"""
import ast
import contextlib
import copy
import ctypes
import importlib.util
import io
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))


class VerifyObserverVariantTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        blocker=patch.object(ctypes,'CDLL',side_effect=AssertionError('DLL loading forbidden in pure identity tests'))
        blocker.start();cls.addClassCleanup(blocker.stop)
        spec=importlib.util.spec_from_file_location('cpp_verify_observer_variant_under_test',ROOT/'tools/_cpp_verify_events.py')
        cls.V=importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.V)
        from tools import static_assembly_observer_variants as S
        cls.S=S
        cls.before=json.loads((ROOT/'output/_v1110/static_v1/wave2/artifacts/assembly_reader_before_bag_variant.json').read_bytes())
        cls.strict_path=Path(cls.before['strict_reference']['path'])
        cls.strict_gate=Path(cls.before['strict_reference']['gate_path'])
        cls.new_gate=ROOT/'output/_v1110/static_v1/wave2/gate.json'

    def gate_bytes(self,gate_path,document):
        original=Path.read_bytes;target=Path(gate_path).resolve()
        raw=json.dumps(document,ensure_ascii=False,sort_keys=True).encode('utf-8')
        def reader(path):return raw if path.resolve()==target else original(path)
        return patch.object(Path,'read_bytes',reader)

    def new_build(self):
        document=json.loads(self.new_gate.read_bytes())
        matches=[(key,row) for key,row in document.get('components',{}).get('assembly_oracle',{}).items()
                 if row.get('passed') is True and row.get('diagnostic_only') is True and
                 row.get('patch',{}).get('assembly_observer_variant',{}).get('name')=='bag-socket-null-v1' and
                 row.get('link',{}).get('exit_code')==0 and (ROOT/row.get('artifact','missing')).is_file()]
        if not matches:self.skipTest('New variant build incomplete;no synthetic successful record is substituted')
        self.assertEqual(len(matches),1,'test requires one current real successful variant build')
        key,row=matches[0]
        return document,key,row,ROOT/row['artifact']

    def test_reader_and_strict_record_survive_gate_metadata_evolution(self):
        self.assertEqual(self.V.assembly_reader_identity(),self.before['reader'])
        self.assertEqual(self.V.assembly_reader_identity('strict-v1'),self.before['reader'])
        current = self.V.assembly_reference_identity(self.strict_path)
        self.assertEqual({key:value for key,value in current.items() if key != 'gate_sha256'},
                         {key:value for key,value in self.before['strict_reference'].items() if key != 'gate_sha256'})
        self.assertEqual(current['gate_sha256'],self.V.file_sha256(self.strict_gate))
        self.assertEqual(self.V.assembly_reference_identity(self.strict_path,self.strict_gate,observer_variant='strict-v1'),
                         current)
        producer=self.V.producer_audit()
        for field in ('producer_ast','prior_runner_sha256','prior_default_producer_ast_verified'):
            self.assertEqual(producer[field],self.before['producer'][field])

    def test_old_cache_binding_is_identical_and_new_namespace_is_distinct(self):
        current=self.V.assembly_reference_identity(self.strict_path)
        reader=self.V.assembly_reader_identity()
        input_binding={'actual_abi':'same unchanged input'}
        certificate={'sha256':'certificate','cache_key':'raw-key','raw_sha256':'raw'}
        old=self.V.assembly_cache_binding(self.before['strict_reference'],self.before['reader'],input_binding,certificate)
        now=self.V.assembly_cache_binding(current,reader,input_binding,certificate)
        self.assertEqual(old,now)
        self.assertEqual(self.V.json_sha256(old),self.V.json_sha256(now))
        variant=self.V.assembly_reader_identity('bag-socket-null-v1')
        self.assertEqual(set(reader),set(variant))
        self.assertEqual([key for key in reader if reader[key]!=variant[key]],['source_observer_sha256'])
        self.assertEqual(variant['source_observer_sha256'],self.S.observer_variant('bag-socket-null-v1')['composite_source_sha256'])
        new=self.V.assembly_cache_binding(current,variant,input_binding,certificate)
        self.assertNotEqual(self.V.json_sha256(now),self.V.json_sha256(new))
        self.assertIsNone(self.V.assembly_prior_comparison_binding(new))
        # New composite reader must stop BEFORE opening any legacy import.
        with patch.object(Path,'read_bytes',side_effect=AssertionError('New namespace must not read old imports')):
            self.assertEqual(self.V.assembly_import_index(variant),{})

    def test_unknown_selectors_and_old_dll_bag_label_reject(self):
        for name in ('unknown','STRICT-v1','../strict-v1','bag-socket-null-v1\n',None,False,Path('strict-v1')):
            with self.subTest(name=str(name)),self.assertRaises(ValueError):self.V.assembly_reader_identity(name)
            with self.subTest(reference=str(name)),self.assertRaises(ValueError):
                self.V.assembly_reference_identity(self.strict_path,self.strict_gate,observer_variant=name)
        with self.assertRaises(ValueError):
            self.V.assembly_reference_identity(self.strict_path,self.strict_gate,observer_variant='bag-socket-null-v1')
        # Wave2 may legitimately retain the SAME authenticated strict record.
        # A wrong gate means no matching proof,not an arbitrary path label.
        wrong=json.loads(self.new_gate.read_bytes())
        wrong['components']['assembly_oracle']={}
        with self.gate_bytes(self.new_gate,wrong),self.assertRaises(ValueError):
            self.V.assembly_reference_identity(self.strict_path,self.new_gate)

    def test_real_new_build_authentication_is_only_identity_not_semantics(self):
        document,key,row,path=self.new_build()
        actual=self.V.assembly_reference_identity(path,self.new_gate,observer_variant='bag-socket-null-v1')
        self.assertEqual(actual['sha256'],row['exe_sha256'])
        self.assertEqual(actual['build_record'],key)
        self.assertEqual(actual['build_record_sha256'],self.V.json_sha256(row))
        self.assertEqual(actual['source_observer_sha256'],self.S.observer_variant('bag-socket-null-v1')['source_observer_sha256'])
        self.assertIs(actual['diagnostic_only'],True)
        self.assertIs(actual['build_record_is_semantic_proof'],False)
        with self.assertRaises(ValueError):self.V.assembly_reference_identity(path,self.new_gate)
        with self.assertRaises(ValueError):self.V.assembly_reference_identity(path,self.strict_gate,observer_variant='bag-socket-null-v1')

    def test_critical_new_build_record_tampering_and_ambiguity_reject(self):
        document,key,row,path=self.new_build()
        # First authenticate the real record;each below is a one-field negative
        # mutation in memory,not a fabricated successful build or gate edit.
        self.V.assembly_reference_identity(path,self.new_gate,observer_variant='bag-socket-null-v1')
        paths=[('passed',),('diagnostic_only',),('exe_sha256',),('link','exit_code'),
            ('patch','baseline_dll_sha256'),
            ('identity','sources','assembly_schema.hpp'),('identity','sources','assembly_oracle.hpp'),
            ('identity','sources','assembly_bag_socket_null_guard.inc'),
            ('identity','sources','assembly_observer_variant_selector.py'),
            ('patch','assembly_observer_variant','name'),('patch','assembly_observer_variant','utility_sha256'),
            ('patch','assembly_observer_variant','staged_utility')]
        for field in ('variant','header_sha256','base_header_sha256','source_observer_sha256','composite_source_sha256','proof'):
            paths.append(('patch','assembly_observer_variant','selection',field))
        for chain in paths:
            changed=copy.deepcopy(document);target=changed['components']['assembly_oracle'][key]
            for part in chain[:-1]:target=target[part]
            target[chain[-1]]=False if chain[-1] in ('passed','diagnostic_only') else 1 if chain[-1]=='exit_code' else 'tampered'
            with self.subTest(chain=chain),self.gate_bytes(self.new_gate,changed),self.assertRaises(ValueError):
                self.V.assembly_reference_identity(path,self.new_gate,observer_variant='bag-socket-null-v1')
        changed=copy.deepcopy(document);changed['components']['assembly_oracle']['duplicate-record']=copy.deepcopy(row)
        with self.gate_bytes(self.new_gate,changed),self.assertRaises(ValueError):
            self.V.assembly_reference_identity(path,self.new_gate,observer_variant='bag-socket-null-v1')

    def test_real_variant_source_file_tampering_rejects_without_loading(self):
        document,key,row,path=self.new_build();original=Path.read_bytes
        for relative in (self.S.BAG_SOCKET_NULL_HEADER,self.S.BAG_SOCKET_NULL_GUARD,
                         'tools/static_assembly_observer_variants.py',self.S.ASSEMBLY_SCHEMA):
            target=(ROOT/relative).resolve()
            def altered(p):
                raw=original(p);return raw+b'\n// tamper\n' if p.resolve()==target else raw
            with self.subTest(relative=relative),patch.object(Path,'read_bytes',altered),self.assertRaises(ValueError):
                self.V.assembly_reference_identity(path,self.new_gate,observer_variant='bag-socket-null-v1')

    def test_cli_errors_stop_before_native_or_run_entry(self):
        bad=[['--assembly-observer-variant','unknown'],
             ['--assembly-observer-variant','bag-socket-null-v1'],
             ['--assembly-reference-gate',str(self.new_gate)],
             ['--assembly-reference-dll',str(self.strict_path)]]
        for args in bad:
            with self.subTest(args=args),patch.object(sys,'argv',['_cpp_verify_events.py',*args]),\
                    contextlib.redirect_stderr(io.StringIO()),self.assertRaises(SystemExit) as result:
                self.V.main()
            self.assertEqual(result.exception.code,2)

    def test_all_three_reference_calls_forward_same_explicit_selection(self):
        tree=ast.parse((ROOT/'tools/_cpp_verify_events.py').read_bytes())
        calls=[node for node in ast.walk(tree) if isinstance(node,ast.Call) and
               isinstance(node.func,ast.Name) and node.func.id=='assembly_reference_identity']
        self.assertEqual(len(calls),3)
        for call in calls:
            self.assertEqual(len(call.args),2)
            self.assertIn('assembly_reference_gate',ast.unparse(call.args[1]))
            keywords={kw.arg:ast.unparse(kw.value) for kw in call.keywords}
            self.assertIn('assembly_observer_variant',keywords['observer_variant'])


if __name__=='__main__':unittest.main()
