"""Optional assembly comparison boundaries;no simulator or DLL is loaded."""
import ast
import copy
import ctypes
import gzip
import importlib.util
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('cpp_verify_assembly_tests', ROOT / 'tools/_cpp_verify_events.py')
V = importlib.util.module_from_spec(spec)
spec.loader.exec_module(V)
from tools.python_source_checks import undefined_global_names


def document():
    identity = dict(domain=0, side=-1, top=-1, slot=-1)
    value = dict(kind=3, flags=0, payload=[1 << 63, 0], identity=identity, reserved=0)
    rows = [dict(phase=phase, field=1, owner=dict(domain=1, side=0, top=-1, slot=-1),
                 index=-1, subindex=-1, key=copy.deepcopy(value), value=copy.deepcopy(value))
            for phase in (3, 1, 2)]
    return dict(schema_version=1, status=0, phase_mask=7, count=3, rows=rows)


def synthetic_witness():
    """Small pure ABI-shaped fixture,never claimed to be a native witness."""
    scalar_names = ('ctx_time', 'ctx_combat_time', 'frame_counter', 'combat_time',
        'activate_countdown', 'activated', 'fight_ended', 'ctx_fight_ended', 'pending_deferred',
        'result', 'timed_out', 'fatigue_counter', 'draw_seq', 'global_chain_open')
    snapshots = []
    for index in range(6):
        row = dict(version=1, byte_size=480, phase=index+1, ordinal=index, status=0, run_id=8,
                   mxcsr_entry=8064, mxcsr_before=8064, mxcsr_after=8064,
                   core_rng=dict(valid=1, kind=13), math_rng=dict(valid=1, kind=13))
        row.update({name: dict(valid=1, kind=2, payload=[0, 0]) for name in scalar_names})
        snapshots.append(row)
    return dict(result_abi_hex='00'*400, last_error=0, timed_out=0, formal_ev_capped=0,
                events=[{'raw': 'synthetic fixture'}],
                snapshots=dict(status=0, count=6, phase_mask=63, snapshots=snapshots),
                loaded=dict(path='never-loaded.dll', sha256='a'*64))


def synthetic_reference(capture):
    return {'production': dict(result_abi_hex=capture['result_abi_hex'], events=copy.deepcopy(capture['events'])),
            'oracle': {'snapshots': copy.deepcopy(capture['snapshots'])}}


def cache_fixture(directory):
    directory = Path(directory)
    context = V.ReferenceCache.__new__(V.ReferenceCache)
    context.directory = directory / 'references';context.directory.mkdir()
    context.args = SimpleNamespace(out=directory / 'out');context.args.out.mkdir()
    context.assembly_spec = dict(path='never-loaded.dll', sha256='a'*64, build_record_sha256='b'*64)
    context.assembly_reader = {name: name+'-identity' for name in
        ('schema_sha256', 'source_observer_sha256', 'reader_ast_sha256', 'reader_constants_ast_sha256',
         'validator_ast_sha256', 'comparison_ast_sha256')}
    context.candidate_identity = {'sha256': 'new-candidate-only'}
    context.candidate_assembly_rows = document();context.candidate_assembly_error = None
    context.assembly_calls = context.assembly_initialization_attempts = 0
    context.assembly_cache_hits = context.assembly_cache_created = context.assembly_cache_imported = 0
    context.assembly_certificates = {};context.assembly_legacy_records = None
    certificate_path = directory / 'raw-certificate.json'
    certificate_path.write_text('{"fixture":"synthetic-not-native"}', encoding='utf8')
    capture = synthetic_witness();reference = synthetic_reference(capture)
    certificate = dict(path=str(certificate_path.resolve()), sha256=V.file_sha256(certificate_path),
                       cache_key='raw-key', raw_sha256=V.json_sha256(reference))
    input_binding = dict(case_id='case', packed=[{'input': 1}], options_abi_hex='ab',
                         replay_initial={'seed': 1}, dependencies={'runtime': 'runtime-hash'})
    binding = V.assembly_cache_binding(context.assembly_spec, context.assembly_reader, input_binding, certificate)
    context.assembly_binding = lambda *a, **kw: (binding, certificate)
    context.import_assembly_reference = lambda *a, **kw: None
    context.assembly_simulator = lambda: (_ for _ in ()).throw(AssertionError('native loader forbidden in pure cache-hit test'))
    stored = V.assembly_cache_document(binding, certificate, document(), capture, {'source': 'pure test only'})
    return context, binding, certificate, capture, reference, stored


class AssemblyCacheTests(unittest.TestCase):
    def test_fixed_abi_equal_fast_path_and_original_difference_paths(self):
        left=V.canonical_assembly_rows(document())
        with mock.patch.object(V,'nested_first_difference',side_effect=AssertionError('equal fixed ABI must avoid recursive comparison')):
            self.assertIsNone(V.assembly_rows_first_difference(left,copy.deepcopy(left)))
        for target in ('owner','kind','flags','payload','identity','reserved','index'):
            candidate=copy.deepcopy(document());row=candidate['rows'][0]
            if target=='owner':row['owner']['side']=1
            elif target=='kind':row['value']['kind']=2
            elif target=='flags':row['value']['flags']=1
            elif target=='payload':row['value']['payload'][0]^=1
            elif target=='identity':row['value']['identity']['top']=17
            elif target=='reserved':row['value']['reserved']=1
            else:row['index']=0
            right=V.canonical_assembly_rows(candidate)
            expected=V.nested_first_difference(left,right)
            self.assertIsNotNone(expected)
            self.assertEqual(V.assembly_rows_first_difference(left,right),expected,target)

    def test_container_subclasses_keep_original_strict_type_differences(self):
        class Dictionary(dict):pass
        class Array(list):pass
        left=V.canonical_assembly_rows(document())
        for target in ('owner','key','value','payload','identity'):
            candidate=copy.deepcopy(document());row=candidate['rows'][0]
            if target in ('owner','key','value'):row[target]=Dictionary(row[target])
            elif target=='payload':row['value']['payload']=Array(row['value']['payload'])
            else:row['key']['identity']=Dictionary(row['key']['identity'])
            right=V.canonical_assembly_rows(candidate)
            self.assertEqual(left,right) # Python equality alone would lose this type difference.
            expected=V.nested_first_difference(left,right)
            self.assertIsNotNone(expected)
            self.assertEqual(V.assembly_rows_first_difference(left,right),expected,target)

    def test_both_exact_prior_namespaces_reuse_and_selected_corruption_fails(self):
        for previous in V.ASSEMBLY_PRIOR_COMPARISON_SHA256S:
            with self.subTest(previous=previous),tempfile.TemporaryDirectory() as directory:
                context,binding,cert,capture,reference,stored=cache_fixture(directory)
                binding['reader']=V.assembly_reader_identity()
                prior=V.assembly_prior_comparison_binding(binding,previous)
                self.assertEqual(prior['reader']['comparison_ast_sha256'],previous)
                stored=V.assembly_cache_document(prior,cert,document(),capture,{})
                artifact=V.write_assembly_artifact(context.directory,'assembly--case','reference--'+V.json_sha256(prior),stored)
                before=Path(artifact['path']).read_bytes()
                result=context.compare_assembly('case',{},[],[],False,0,reference)
                self.assertTrue(result['passed'],result)
                self.assertEqual(result['comparison_compatibility']['prior_comparison_sha256'],previous)
                self.assertEqual(result['new_reference_native_battles'],0)
                self.assertEqual(Path(artifact['path']).read_bytes(),before)
        with tempfile.TemporaryDirectory() as directory:
            context,binding,cert,capture,reference,_=cache_fixture(directory)
            binding['reader']=V.assembly_reader_identity()
            for index,previous in enumerate(V.ASSEMBLY_PRIOR_COMPARISON_SHA256S):
                prior=V.assembly_prior_comparison_binding(binding,previous)
                stored=V.assembly_cache_document(prior,cert,document(),capture,{})
                if index==0:stored['assembly_reference_cache']['source_sha256']='corrupt'
                V.write_assembly_artifact(context.directory,'assembly--case','reference--'+V.json_sha256(prior),stored)
            result=context.compare_assembly('case',{},[],[],False,0,reference)
            self.assertFalse(result['passed'])
            self.assertEqual(result['comparison_compatibility']['prior_comparison_sha256'],V.ASSEMBLY_PRIOR_COMPARISON_SHA256S[0])
            self.assertEqual(result['new_reference_native_battles'],0)
        self.assertIsNone(V.assembly_prior_comparison_binding({'reader':V.assembly_reader_identity()},'unknown'))

    def test_additional_prior_whitelist_stamp_is_fingerprinted(self):
        current=V.assembly_reader_identity();original=V.Path.read_bytes
        def changed_source(path):
            raw=original(path)
            if path.resolve()==Path(V.__file__).resolve():
                old=V.ASSEMBLY_PRIOR_COMPARISON_SHA256S[0].encode()
                self.assertEqual(raw.count(old),1)
                return raw.replace(old,b'0'*64)
            return raw
        with mock.patch.object(V.Path,'read_bytes',changed_source):changed=V.assembly_reader_identity()
        self.assertNotEqual(changed['comparison_ast_sha256'],current['comparison_ast_sha256'])
        for previous in V.ASSEMBLY_PRIOR_COMPARISON_SHA256S:
            self.assertIsNone(V.assembly_prior_comparison_binding({'reader':changed},previous))

    def test_local_reuse_hit_import_and_new_preserve_checks(self):
        # Exercise all branches without loading a simulator. Only the mock
        # endpoint supplies data;the actual cache validators/comparator run.
        for branch in ('hit', 'import', 'new'):
            with self.subTest(branch=branch), tempfile.TemporaryDirectory() as directory:
                context, binding, cert, capture, reference, stored = cache_fixture(directory)
                if branch == 'hit':
                    V.write_assembly_artifact(context.directory, 'assembly--case',
                        'reference--'+V.json_sha256(binding), stored)
                elif branch == 'import':
                    context.import_assembly_reference = lambda *a, **kw: stored
                else:
                    context.assembly_simulator = lambda: SimpleNamespace(lib=object())
                    context.observer = SimpleNamespace(read_snapshots=lambda lib: copy.deepcopy(capture['snapshots']),
                        read_assembly_rows=lambda lib: document())
                    context.raw = SimpleNamespace(debug_rows=lambda lib: copy.deepcopy(capture['events']))
                class Result:
                    timed_out = formal_ev_capped = 0
                    def __bytes__(self): return bytes.fromhex(capture['result_abi_hex'])
                with mock.patch.object(V, 'canonical_assembly_rows', wraps=V.canonical_assembly_rows) as canonical, \
                     mock.patch.object(V, 'assembly_witness_difference', wraps=V.assembly_witness_difference) as witness, \
                     mock.patch.object(V, 'runtime_resource_guard'), \
                     mock.patch.object(V, 'run_cpp_fixture', return_value=Result()), \
                     mock.patch.object(V, 'loaded_identity', return_value=capture['loaded']), \
                     mock.patch.object(V, 'native_last_error', return_value=0):
                    result = context.compare_assembly('case', {'native_activation_order': {}}, [None, None],
                        [], False, 0, reference)
                self.assertTrue(result['passed'], result)
                self.assertEqual(result['reference_validation'],
                    {'result_400B_first': None, 'raw_events_first': None, 'phase_first': None})
                self.assertEqual(result['canonical_sha256'],
                    {'reference': stored['assembly_reference_cache']['canonical_sha256'],
                     'candidate': stored['assembly_reference_cache']['canonical_sha256']})
                self.assertEqual(canonical.call_count, 3 if branch == 'new' else 2)
                self.assertEqual(witness.call_count, 1)
                self.assertEqual(result['new_reference_native_battles'], int(branch == 'new'))

    def test_exact_prior_comparison_is_reused_without_rewriting_or_native(self):
        with tempfile.TemporaryDirectory() as directory:
            context, binding, cert, capture, reference, stored = cache_fixture(directory)
            binding['reader'] = V.assembly_reader_identity()
            self.assertEqual(binding['reader']['comparison_ast_sha256'], V.ASSEMBLY_LOCAL_REUSE_COMPARISON_SHA256)
            prior = V.assembly_prior_comparison_binding(binding)
            self.assertIsNotNone(prior)
            stored = V.assembly_cache_document(prior, cert, document(), capture, {})
            artifact = V.write_assembly_artifact(context.directory, 'assembly--case',
                'reference--'+V.json_sha256(prior), stored)
            old_bytes = Path(artifact['path']).read_bytes()
            result = context.compare_assembly('case', {}, [], [], False, 0, reference)
            self.assertTrue(result['passed'], result)
            self.assertTrue(result['reference_cache']['reused'])
            self.assertTrue(result['comparison_compatibility']['reference_only'])
            self.assertEqual(result['reference_cache']['cache_key'], V.json_sha256(prior))
            self.assertEqual(result['new_reference_native_battles'], 0)
            self.assertEqual(Path(artifact['path']).read_bytes(), old_bytes)
            self.assertEqual(len(list(context.directory.glob('*.gz'))), 1)
            # Even a rehashed bad witness is rejected;the prior namespace is
            # not permission to trust old candidate outcomes or damaged data.
            stored['published_witness']['events'][0]['raw'] = 'forged'
            stored['assembly_reference_cache']['witness_sha256'] = V.json_sha256(stored['published_witness'])
            Path(artifact['path']).unlink()
            V.write_assembly_artifact(context.directory, 'assembly--case', 'reference--'+V.json_sha256(prior), stored)
            context.args.out = Path(directory)/'bad';context.args.out.mkdir()
            result = context.compare_assembly('case', {}, [], [], False, 0, reference)
            self.assertFalse(result['passed']);self.assertEqual(result['new_reference_native_battles'], 0)

    def test_prior_comparison_compatibility_has_no_wildcard_dimensions(self):
        current = V.assembly_reader_identity()
        binding = {'reader': current, 'input': {'actual': 1}, 'certificate': {'sha256': 'unchanged'}}
        prior = V.assembly_prior_comparison_binding(binding)
        self.assertEqual(prior['input'], binding['input'])
        self.assertEqual(prior['certificate'], binding['certificate'])
        self.assertEqual(prior['reader'], V.ASSEMBLY_PRIOR_COMPARISON_READER)
        for dimension in current:
            changed = copy.deepcopy(binding);changed['reader'][dimension] = 'unknown'
            self.assertIsNone(V.assembly_prior_comparison_binding(changed), dimension)
        changed = copy.deepcopy(binding);changed['reader']['extra'] = 'not-accepted'
        self.assertIsNone(V.assembly_prior_comparison_binding(changed))

    def test_prior_whitelist_values_change_identity_and_deny_inherited_compatibility(self):
        current = V.assembly_reader_identity()
        original = V.Path.read_bytes
        def changed_source(path):
            raw = original(path)
            if path.resolve() == Path(V.__file__).resolve():
                old = V.ASSEMBLY_PRIOR_COMPARISON_READER['comparison_ast_sha256'].encode()
                self.assertEqual(raw.count(old), 1)
                return raw.replace(old, b'0' * 64)
            return raw
        with mock.patch.object(V.Path, 'read_bytes', changed_source):
            changed = V.assembly_reader_identity()
        self.assertNotEqual(changed['comparison_ast_sha256'], current['comparison_ast_sha256'])
        self.assertEqual({k: v for k, v in changed.items() if k != 'comparison_ast_sha256'},
                         {k: v for k, v in current.items() if k != 'comparison_ast_sha256'})
        self.assertIsNone(V.assembly_prior_comparison_binding({'reader': changed}))

    def test_roundtrip_and_candidate_is_always_compared(self):
        with tempfile.TemporaryDirectory() as directory:
            context, binding, cert, capture, reference, stored = cache_fixture(directory)
            artifact = V.write_assembly_artifact(context.directory, 'assembly--case',
                'reference--'+V.json_sha256(binding), stored)
            first = context.compare_assembly('case', {}, [], [], False, 0, reference)
            self.assertTrue(first['passed']);self.assertTrue(first['reference_cache']['reused'])
            self.assertEqual(first['new_reference_native_battles'], 0)
            self.assertEqual(first['reference_rows']['artifact'], artifact)
            self.assertFalse((context.args.out/'case.assembly.reference.json.gz').exists())
            context.args.out = Path(directory)/'new-candidate';context.args.out.mkdir()
            context.candidate_identity = {'sha256': 'different-new-candidate'}
            context.candidate_assembly_rows = copy.deepcopy(document())
            context.candidate_assembly_rows['rows'][0]['value']['payload'][0] += 1
            second = context.compare_assembly('case', {}, [], [], False, 0, reference)
            self.assertFalse(second['passed']);self.assertTrue(second['reference_certified'])
            self.assertEqual(second['new_reference_native_battles'], 0)
            self.assertEqual(context.assembly_cache_hits, 2)

    def test_identity_dimensions_invalidate_and_case_name_alone_is_insufficient(self):
        with tempfile.TemporaryDirectory() as directory:
            context, binding, cert, capture, reference, stored = cache_fixture(directory)
            mutations = [lambda x: x.update(reference_dll_sha256='new-dll'),
                lambda x: x.update(reference_build_record_sha256='new-build'),
                lambda x: x['reader'].update(schema_sha256='new-schema'),
                lambda x: x['reader'].update(reader_ast_sha256='new-reader'),
                lambda x: x['reader'].update(reader_constants_ast_sha256='new-phase-table'),
                lambda x: x['reader'].update(comparison_ast_sha256='new-comparison'),
                lambda x: x['input'].update(packed=[{'input': 2}]),
                lambda x: x['input'].update(options_abi_hex='cd'),
                lambda x: x['input'].update(replay_initial={'seed': 2}),
                lambda x: x['input']['dependencies'].update(runtime='new-runtime'),
                lambda x: x['certificate'].update(sha256='new-certificate')]
            for mutate in mutations:
                changed = copy.deepcopy(binding);mutate(changed)
                self.assertNotEqual(V.json_sha256(binding), V.json_sha256(changed))
                with self.assertRaisesRegex(ValueError, 'binding'):
                    V.validate_assembly_cache(stored, changed, cert, reference)

    def test_hashes_witness_and_status_fail_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            context, binding, cert, capture, reference, stored = cache_fixture(directory)
            for target in ('source', 'witness'):
                bad = copy.deepcopy(stored)
                if target == 'source':bad['rows'][0]['value']['payload'][0] += 1
                else:bad['published_witness']['events'][0]['raw'] = 'changed'
                with self.subTest(target=target), self.assertRaisesRegex(ValueError, 'hash'):
                    V.validate_assembly_cache(bad, binding, cert, reference)
            bad = copy.deepcopy(stored);bad['published_witness']['events'][0]['raw'] = 'changed'
            bad['assembly_reference_cache']['witness_sha256'] = V.json_sha256(bad['published_witness'])
            with self.assertRaisesRegex(ValueError, 'published raw witnesses'):
                V.validate_assembly_cache(bad, binding, cert, reference)
            bad = V.assembly_cache_document(binding, cert, document(), capture, {})
            bad['assembly_reference_cache']['binding']['input']['packed'][0]['input'] = True
            with self.assertRaisesRegex(ValueError, 'binding'):
                V.validate_assembly_cache(bad, binding, cert, reference)
            bad_reference = copy.deepcopy(reference)
            bad_reference['production']['events'][0]['raw'] = 'different certificate witness'
            with self.assertRaisesRegex(ValueError, 'certificate raw witness'):
                V.validate_assembly_cache(stored, binding, cert, bad_reference)

    def test_corrupt_existing_record_never_falls_back_to_native(self):
        with tempfile.TemporaryDirectory() as directory:
            context, binding, cert, capture, reference, stored = cache_fixture(directory)
            path = context.directory / ('assembly--case.assembly.reference--'+V.json_sha256(binding)+'.json.gz')
            path.write_bytes(b'broken gzip')
            check = context.compare_assembly('case', {}, [], [], False, 0, reference)
            self.assertFalse(check['passed']);self.assertIn('error', check)
            self.assertEqual(context.assembly_calls, 0)
            self.assertEqual(path.read_bytes(), b'broken gzip')

    def test_actual_inputs_and_published_certificate_are_rechecked(self):
        with tempfile.TemporaryDirectory() as directory:
            context, binding, cert, capture, reference, stored = cache_fixture(directory)
            del context.assembly_binding
            paths = [Path(directory)/'fight.json', Path(directory)/'align.json']
            for path in paths:path.write_bytes(b'input')
            fx = {'replay_initial': {'seed': 1}}
            packed = [{'input': 1}]
            original = dict(case_id='case', fixture_sha256=V.json_sha256(fx), packed=copy.deepcopy(packed),
                options_abi_hex=b'options'.hex(), replay_initial=fx['replay_initial'],
                source_inputs={str(p.resolve()): V.file_sha256(p) for p in paths})
            context.raw = SimpleNamespace(packed=lambda side: side)
            context._options = lambda *a, **kw: b'options'
            context.assembly_certificates['case'] = {'input': original, 'certificate': cert}
            context.assembly_binding('case', fx, paths, packed, False, 0)
            packed[0]['input'] = 2
            with self.assertRaisesRegex(ValueError, 'inputs changed'):
                context.assembly_binding('case', fx, paths, packed, False, 0)
            Path(cert['path']).write_bytes(b'corrupt certificate')
            with self.assertRaisesRegex(ValueError, 'certificate changed'):
                context.assembly_binding('case', fx, paths, packed, False, 0)

    def test_immutable_legacy_import_uses_reference_not_old_candidate(self):
        with tempfile.TemporaryDirectory() as directory:
            context, binding, cert, capture, reference, stored = cache_fixture(directory)
            del context.import_assembly_reference
            legacy = Path(directory)/'legacy';legacy.mkdir()
            artifact = V.write_assembly_artifact(legacy, 'case', 'reference', dict(document(), published_witness=capture))
            check = dict(executed=True, reference_certified=True,
                reference=context.assembly_spec, reference_validation=dict(result_400B_first=None, raw_events_first=None, phase_first=None),
                reference_rows={'artifact': artifact}, canonical_sha256={'reference': V.json_sha256(V.canonical_assembly_rows(document()))},
                reference_result_sha256=V.hashlib.sha256(bytes.fromhex(capture['result_abi_hex'])).hexdigest(),
                reference_events_sha256=V.json_sha256(capture['events']),
                reference_phases_sha256=V.json_sha256(V.normalized_snapshots(capture['snapshots'])))
            path = legacy/'case.json';path.write_text(json.dumps({'assembly_check': check,
                'reference_cache': {'sha256': cert['sha256']}, 'candidate_loaded': {'sha256': 'irrelevant-old-candidate'}}))
            context.assembly_legacy_records = {'case': [dict(path=str(path), sha256=V.file_sha256(path))]}
            result = context.import_assembly_reference('case', binding, cert, reference)
            V.validate_assembly_cache(result, binding, cert, reference)
            self.assertNotIn('candidate_loaded', result['assembly_reference_cache']['binding'])
            imported = context.compare_assembly('case', {}, [], [], False, 0, reference)
            self.assertTrue(imported['passed']);self.assertTrue(imported['reference_cache']['imported'])
            self.assertEqual(context.assembly_cache_imported, 1)
            self.assertEqual(imported['new_reference_native_battles'], 0)
            context.args.out = Path(directory)/'second-imported';context.args.out.mkdir()
            reused = context.compare_assembly('case', {}, [], [], False, 0, reference)
            self.assertTrue(reused['passed']);self.assertTrue(reused['reference_cache']['reused'])
            self.assertEqual(context.assembly_cache_hits, 1)
            self.assertEqual(reused['new_reference_native_battles'], 0)
            check['reference_certified'] = False
            path.write_text(json.dumps({'assembly_check': check, 'reference_cache': {'sha256': cert['sha256']}}))
            context.assembly_legacy_records['case'][0]['sha256'] = V.file_sha256(path)
            with self.assertRaisesRegex(ValueError, 'Uncertified'):
                context.import_assembly_reference('case', binding, cert, reference)

    def test_strict_cache_json_and_comparison_identity(self):
        for raw in (b'{"x":1,"x":2}', b'{"x":NaN}'):
            with self.assertRaises(ValueError):V.assembly_cache_json(raw)
        identity = V.assembly_reader_identity()
        base = {k: identity[k] for k in
                ('schema_sha256', 'source_observer_sha256', 'reader_ast_sha256', 'validator_ast_sha256')}
        self.assertEqual(V.json_sha256(base), V.ASSEMBLY_IMPORT_READER_SHA256)
        self.assertEqual(identity['reader_constants_ast_sha256'], V.ASSEMBLY_IMPORT_CONSTANTS_SHA256)
        self.assertEqual(len(identity['comparison_ast_sha256']), 64)

    def test_import_index_pins_complete_receipt_inventory(self):
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory);proof = directory/'evidence';proof.mkdir()
            (proof/'plan.json').write_text(json.dumps({'runner_sha256': V.ASSEMBLY_IMPORT_RUNNER_SHA256}))
            (proof/'summary.json').write_text('{"pure_fixture":true}')
            (proof/'case.json').write_text('{"pure_fixture":true}')
            spec = dict(directory='evidence', count=1,
                plan_sha256=V.file_sha256(proof/'plan.json'),
                summary_sha256=V.file_sha256(proof/'summary.json'),
                records_sha256=V.json_sha256({'case.json': V.file_sha256(proof/'case.json')}))
            identity = V.assembly_reader_identity()
            with mock.patch.object(V, 'ROOT', directory), mock.patch.object(V, 'ASSEMBLY_REFERENCE_IMPORTS', (spec,)):
                self.assertEqual(set(V.assembly_import_index(identity)), {'case'})
                changed = dict(identity, reader_constants_ast_sha256='changed')
                self.assertEqual(V.assembly_import_index(changed), {})
                (proof/'unlisted.json').write_text('{}')
                with self.assertRaisesRegex(ValueError, 'per-case receipts changed'):
                    V.assembly_import_index(identity)
                (proof/'unlisted.json').unlink()
                (proof/'case.json').write_text('{"changed":true}')
                with self.assertRaisesRegex(ValueError, 'per-case receipts changed'):
                    V.assembly_import_index(identity)


class AssemblyTests(unittest.TestCase):
    def test_sort_preserves_complete_words_and_identities(self):
        left = document()
        right = copy.deepcopy(left)
        right['rows'].reverse()
        self.assertEqual(V.canonical_assembly_rows(left), V.canonical_assembly_rows(right))
        right['rows'][0]['value']['payload'][0] += 1
        self.assertNotEqual(V.canonical_assembly_rows(left), V.canonical_assembly_rows(right))
        right = copy.deepcopy(left)
        right['rows'][0]['value']['identity']['top'] = 5
        self.assertNotEqual(V.canonical_assembly_rows(left), V.canonical_assembly_rows(right))

    def test_duplicates_status_mask_missing_phase_fail_closed(self):
        bad = document()
        bad['rows'].append(copy.deepcopy(bad['rows'][0]));bad['count'] += 1
        with self.assertRaisesRegex(ValueError, 'Duplicate'):
            V.canonical_assembly_rows(bad)
        for key, value in [('status', 16), ('phase_mask', 3), ('count', 4)]:
            bad = document();bad[key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                V.canonical_assembly_rows(bad)
        bad = document();bad['rows'][0]['phase'] = 1;bad['rows'][0]['index'] = 1
        with self.assertRaisesRegex(ValueError, 'omit'):
            V.canonical_assembly_rows(bad)

    def test_build_record_is_identity_only_and_must_match(self):
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory);dll = directory / 'diagnostic.dll';dll.write_bytes(b'not-loaded-test-image')
            row = dict(passed=True, diagnostic_only=True, exe_sha256=V.file_sha256(dll),
                link={'exit_code': 0}, patch={'baseline_dll_sha256': V.PRODUCTION_SHA256},
                identity={'sources': {name: V.file_sha256(ROOT / 'native_sim_cpp/static_v1/runtime' / name)
                                      for name in ('assembly_schema.hpp', 'assembly_oracle.hpp')}})
            gate = directory / 'gate.json'
            gate.write_text(json.dumps({'components': {'assembly_oracle': {'one': row}}}))
            result = V.assembly_reference_identity(dll, gate)
            self.assertFalse(result['build_record_is_semantic_proof'])
            row['passed'] = False
            gate.write_text(json.dumps({'components': {'assembly_oracle': {'one': row}}}))
            with self.assertRaisesRegex(ValueError, 'successful'):
                V.assembly_reference_identity(dll, gate)

    def test_reference_requires_result_events_and_old_phases(self):
        capture = dict(result_abi_hex='00' * 400, last_error=0, timed_out=0, formal_ev_capped=0,
                       events=[{'raw': 1}], snapshots={'snapshots': [{'run_id': 8, 'phase': 1}]})
        reference = {'production': dict(result_abi_hex='00' * 400, events=[{'raw': 1}]),
                     'oracle': {'snapshots': {'snapshots': [{'run_id': 1, 'phase': 1}]}}}
        with mock.patch.object(V, 'validate_snapshots') as validation:
            self.assertTrue(all(x is None for x in V.assembly_witness_difference(reference, capture).values()))
            validation.assert_called_once_with(capture['snapshots'])
            capture['events'][0]['raw'] = 2
            self.assertIsNotNone(V.assembly_witness_difference(reference, capture)['raw_events_first'])
            capture['result_abi_hex'] = '01' + '00' * 399
            self.assertIsNotNone(V.assembly_witness_difference(reference, capture)['result_400B_first'])
            capture['snapshots']['snapshots'][0]['phase'] = 2
            self.assertIsNotNone(V.assembly_witness_difference(reference, capture)['phase_first'])

    def test_gzip_is_durable_exclusive_and_not_embedded(self):
        with tempfile.TemporaryDirectory() as directory:
            value = document()
            result = V.write_assembly_artifact(directory, 'case', 'candidate', value)
            self.assertEqual(json.loads(gzip.decompress(Path(result['path']).read_bytes())), value)
            self.assertNotIn('rows', result)
            with self.assertRaises(FileExistsError):
                V.write_assembly_artifact(directory, 'case', 'candidate', value)

    def test_disabled_path_never_calls_new_api_and_old_producers_unchanged(self):
        old = {'old': 'snapshot'}
        observer = SimpleNamespace(read_snapshots=lambda lib: old,
            read_assembly_rows=lambda lib: self.fail('new API touched without flag'))
        context = SimpleNamespace(candidate_observed=True, observer=observer, assembly_spec=None)
        self.assertIs(V.ReferenceCache.read_candidate(context, SimpleNamespace(lib=object())), old)
        self.assertEqual(V.assembly_summary(context, []), {})
        self.assertEqual(V.producer_audit()['producer_ast'], V.PRIOR_PRODUCER_AST)
        self.assertTrue(V.producer_audit()['prior_default_producer_ast_verified'])

    def test_no_undefined_globals(self):
        checker = undefined_global_names
        self.assertTrue(checker('def x():\n return transport.strict_json(1)\n'))
        self.assertEqual(checker((ROOT / 'tools/_cpp_verify_events.py').read_text(encoding='utf8')), [])


class DirectedStorageOrderTests(unittest.TestCase):
    @staticmethod
    def handle(flags,order):
        buf=(ctypes.c_int32*max(1,len(order)))(*order)
        items=[SimpleNamespace(item_id=i,storage=flag,occupied_off=0,n_occupied=0,
            collision_off=0,n_collision=0) for i,flag in enumerate(flags)]
        return SimpleNamespace(_items_buf=items,_ao_buf=buf,side=SimpleNamespace(
            n_items=len(items),activation_order=buf,n_activation_order=len(order)))

    def test_storage_edit_preserves_identity_order_and_other_side(self):
        first=self.handle([0,0,0,0],[3,0,2,1]);other=self.handle([0],[0])
        V.apply_directed_packed_overrides([first,other],[dict(side='player',item_index=1,
            expect_item_id=1,fields=dict(storage=1))])
        self.assertEqual(list(first.side.activation_order[:first.side.n_activation_order]),[2,0,1])
        self.assertEqual(list(other.side.activation_order[:1]),[0])
        self.assertIs(first.side.activation_order,first._ao_buf)

    def test_partial_duplicate_order_and_empty_prefix_remain_valid(self):
        first=self.handle([0,1,0],[1,0,1]);other=self.handle([0],[0])
        V.apply_directed_packed_overrides([first,other],[dict(side='player',item_index=0,
            expect_item_id=0,fields=dict(storage=1))])
        self.assertEqual(list(first.side.activation_order[:first.side.n_activation_order]),[0,0])
        V.apply_directed_packed_overrides([first,other],[dict(side='player',item_index=2,
            expect_item_id=2,fields=dict(storage=1))])
        self.assertEqual(first.side.n_activation_order,0)


if __name__ == '__main__':
    unittest.main()
