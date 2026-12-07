"""Exact ManaOrb public-CABI diagnostic pruning;not a general constant folder."""
import copy
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import compile_rules as C


OWNER = 'gd_core_items/ManaOrb.gd'


def mana_orb_diagnostic_contract(program):
    """Explicit source/ABI proof fragment;ROOT merges only after source review."""
    fn = program.method(OWNER, 'onPrepare')[1]
    stmt = fn.body[0]
    recipe = json.loads((F.RECIPE / 'recipe.json').read_bytes())
    paths = ['native_sim_cpp/versions/1.1.10/gen/shards/shard_00.cpp',
             'native_sim_cpp/versions/1.1.10/gen/shards/shard_03.cpp',
             'native_sim_cpp/versions/1.1.10/native_inline_dispatch.hpp',
             'native_sim_cpp/versions/1.1.10/engine_wrapper.cpp']
    return {'source_dead_diagnostics': {'enabled': True,
        'execution_domain': 'fresh_public_cabi_diagnostics_disabled',
        'reference_dll_sha256': recipe['target_dll_sha256'],
        'parser_effective_sha256': recipe['generator']['after_sha256'],
        'entries': [{'owner': OWNER, 'method': 'onPrepare', 'node_path': '$.body[0]',
            'if_ast_sha256': F.sha(json.dumps(F.serialize(stmt), sort_keys=True, separators=(',', ':'), allow_nan=False).encode()),
            'effective_source_sha256': F.sha(program.sources[program.classes[OWNER].source].encode('utf8')),
            'receiver_field': 'gd_core/CoreItem.gd::ctx',
            'reason': 'Fresh public-CABI exact CoreContext/CoreRng:CoreRng.init_fields sets oracle_trace=false and _stacktrace=false;'
                      '_init compares the frozen empty environment value with empty literal17,leaving _stacktrace=false;'
                      'no public-CABI setter enables either flag. This does not certify external/mutated contexts.',
            'required_frozen_cpp': [{'path': path, 'sha256': F.sha((F.ROOT / path).read_bytes())} for path in paths]}]}}


class SourceDeadDiagnosticTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parser, cls.sources, cls.identities = F.load_inputs()

    def program(self, diagnostic='unknown_diagnostic("UI string")', condition='ctx.rng.oracle_trace and ctx.rng._stacktrace',
                tail='after()', extra=None):
        sources = {'gd_core/CoreItem.gd': 'extends Reference\nvar ctx\n',
            OWNER: 'extends CoreItem\nfunc onPrepare():\n\tif ' + condition + ':\n\t\t' + diagnostic + '\n\t' + tail + '\n'}
        sources.update(extra or {})
        return F.Program(self.parser, sources, {})

    def contract(self, program):
        c = mana_orb_diagnostic_contract(program)
        c['calls'] = {'builtin::after': {'args': [], 'result': 'void', 'cpp': 'h.after()'}}
        return c

    def test_exact_if_skipped_remaining_ast_and_audit_preserved(self):
        p = self.program(); c = self.contract(p)
        original = F.serialize(p.method(OWNER, 'onPrepare')[1])
        compiler = C.Compiler(p, c)
        ir = compiler.compile(OWNER, OWNER, 'onPrepare', [])
        cpp = T.CppEmitter(compiler.contract).method(ir)
        self.assertNotIn('unknown_diagnostic', cpp)
        self.assertIn('h.after()', cpp)
        self.assertEqual(len(ir['body']), 1)
        self.assertEqual(original, F.serialize(p.method(OWNER, 'onPrepare')[1]))
        audit = list(compiler.pruned_diagnostics.values())
        self.assertEqual(len(audit), 1)
        self.assertEqual((audit[0]['leaf'], audit[0]['node_path'], audit[0]['execution_domain']),
                         (OWNER, '$.body[0]', 'fresh_public_cabi_diagnostics_disabled'))
        self.assertEqual(audit[0]['if_ast_sha256'], c['source_dead_diagnostics']['entries'][0]['if_ast_sha256'])

    def test_no_switch_or_disabled_switch_does_not_prune(self):
        p = self.program()
        for mode in ('missing', 'disabled'):
            c = self.contract(p)
            if mode == 'missing': del c['source_dead_diagnostics']
            else: c['source_dead_diagnostics']['enabled'] = False
            compiler = C.Compiler(p, c)
            with self.subTest(mode=mode), self.assertRaises(T.Unsupported):
                compiler.compile(OWNER, OWNER, 'onPrepare', [])
            self.assertFalse(compiler.pruned_diagnostics)

    def test_complete_if_and_effective_source_drift_reject(self):
        p = self.program(); c = self.contract(p)
        for changed in (self.program(diagnostic='unknown_diagnostic("changed")'),
                        self.program(tail='after()\n\tafter()')):
            with self.subTest(source=changed.sources[OWNER]), self.assertRaises(T.Unsupported):
                C.Compiler(changed, c)
        row = c['source_dead_diagnostics']['entries'][0]
        row['if_ast_sha256'] = '0' * 64
        with self.assertRaisesRegex(T.Unsupported, 'If AST proof'):
            C.Compiler(p, c)

    def test_unproven_domain_wildcards_missing_hashes_and_cpp_drift_reject(self):
        p = self.program()
        for mode in ('domain', 'owner', 'method', 'path_only', 'missing_cpp', 'cpp_hash'):
            c = self.contract(p); config = c['source_dead_diagnostics']; row = config['entries'][0]
            if mode == 'domain': config['execution_domain'] = 'any_context'
            if mode == 'owner': row['owner'] = '*'
            if mode == 'method': row['method'] = '*'
            if mode == 'path_only': del row['if_ast_sha256']
            if mode == 'missing_cpp': row['required_frozen_cpp'].pop()
            if mode == 'cpp_hash': row['required_frozen_cpp'][0]['sha256'] = '0' * 64
            with self.subTest(mode=mode), self.assertRaises(T.Unsupported): C.Compiler(p, c)

    def test_different_guard_is_not_a_general_constant_fold(self):
        for condition in ('true', 'ctx.rng.oracle_trace or ctx.rng._stacktrace', 'ctx.rng.oracle_trace and true'):
            p = self.program(condition=condition)
            with self.subTest(condition=condition), self.assertRaises(T.Unsupported): C.Compiler(p, self.contract(p))

    def test_context_shadow_and_derived_leaf_are_not_certified(self):
        p = self.program(diagnostic='var ctx = self')
        with self.assertRaisesRegex(T.Unsupported, 'receiver'):
            C.Compiler(p, self.contract(p))
        p = self.program(extra={'gd_core_items/Derived.gd': 'extends ManaOrb\nvar ctx\n'})
        compiler = C.Compiler(p, self.contract(p))
        with self.assertRaises(T.Unsupported): compiler.compile('gd_core_items/Derived.gd', OWNER, 'onPrepare', [])
        self.assertFalse(compiler.pruned_diagnostics)

    def test_real_mana_orb_method_probe_and_locked_reference_identity(self):
        p = F.Program(self.parser, self.sources, self.identities)
        c = json.loads((Path(__file__).resolve().parent / 'host_contract.json').read_text(encoding='utf8'))
        c.update(mana_orb_diagnostic_contract(p))
        bad = copy.deepcopy(c); bad['source_dead_diagnostics']['reference_dll_sha256'] = '0' * 64
        with self.assertRaises(T.Unsupported): C.Compiler(p, bad)
        bad = copy.deepcopy(c); bad['source_dead_diagnostics']['parser_effective_sha256'] = '0' * 64
        with self.assertRaises(T.Unsupported): C.Compiler(p, bad)
        compiler = C.Compiler(p, c)
        ir = compiler.compile(OWNER, OWNER, 'onPrepare', [])
        cpp = T.CppEmitter(compiler.contract).method(ir)
        self.assertEqual(ir['result'], 'void')
        self.assertEqual(len(compiler.pruned_diagnostics), 1)
        self.assertIn('rule_connect_for_combat', cpp)
        self.assertNotIn('trace_diag', cpp)
        self.assertNotIn('_cells', cpp)


if __name__ == '__main__': unittest.main()
