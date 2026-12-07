"""Pure exact-source/delta checks. No DLL load,compilation or Native execution."""
import ast
import ctypes
import hashlib
import json
from pathlib import Path
import re
import sys
from types import SimpleNamespace as N
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools import static_assembly_observer_variants as V


def production_guard_expression():
    """Mechanically interpret the pinned C++ predicate for pure guard cases.

    Central C++ component includes the same production .inc directly;this
    parser is not a replacement for C++ execution or DLL equivalence evidence.
    """
    raw = (ROOT/V.BAG_SOCKET_NULL_GUARD).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == V.BAG_SOCKET_NULL_GUARD_SHA256
    matches = re.findall(r'\breturn\s+(.*?);', raw.decode(), re.S)
    assert len(matches) == 1
    expr = matches[0].replace('static_cast<std::int32_t>(schema::Domain::gem)', '3')
    expr = expr.replace('GdVal::Kind::Bool', '1').replace('GdVal::Kind::Null', '0')
    expr = expr.replace('3u', '3').replace('&&', ' and ').replace('!', ' not ')
    tree = ast.parse('('+expr.strip()+')', mode='eval')
    allowed = (ast.Expression, ast.BoolOp, ast.And, ast.Compare, ast.Eq, ast.GtE,
               ast.UnaryOp, ast.Not, ast.Attribute, ast.Name, ast.Load, ast.Constant)
    assert all(isinstance(n, allowed) for n in ast.walk(tree))
    return compile(tree, '<actual pinned production guard>', 'eval')


def shape(**change):
    args = dict(bag=True, domain=3, slot=0, phase=3, placed_kind=1,
                placed=False, inventory_kind=0, inside_kind=0, gem_class=False)
    args.update(change)
    return {'binding': N(bag=args['bag'], gem=args['gem_class'],
                         identity=N(domain=args['domain'],slot=args['slot'])),
            'source': N(f_placed=N(kind=args['placed_kind'],b=args['placed']),
                        f_inventory=N(kind=args['inventory_kind'])),
            'bag': N(f_cachedInsideItems=N(kind=args['inside_kind'])), 'phase': args['phase']}


class ObserverVariantsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.loader = patch.object(ctypes, 'CDLL', side_effect=AssertionError('No DLL loading in pure tests'))
        cls.loader.start();cls.addClassCleanup(cls.loader.stop)

    def test_default_is_exact_old_single_header_identity(self):
        default = V.observer_variant()
        self.assertEqual(default, V.observer_variant('strict-v1'))
        self.assertEqual(default['source_observer_sha256'], V.STRICT_HEADER_SHA256)
        self.assertEqual(default['composite_source_sha256'], V.STRICT_HEADER_SHA256)
        self.assertEqual(default['path'], str((ROOT/V.STRICT_HEADER).resolve()))
        self.assertEqual(default['auxiliary_files'], [])
        self.assertEqual(len(default['files']), 1)
        self.assertEqual(default['proof']['hunk_count'], 0)

    def test_variant_exact_two_hunks_and_old_generic_array_unchanged(self):
        actual = V.observer_variant(V.BAG_SOCKET_NULL_VARIANT)
        base = (ROOT/V.STRICT_HEADER).read_bytes()
        variant = (ROOT/V.BAG_SOCKET_NULL_HEADER).read_bytes()
        expected = base
        for before, after in V.ALLOWED_HUNKS:
            self.assertEqual(base.count(before), 1)
            expected = expected.replace(before, after, 1)
        self.assertEqual(variant, expected)
        self.assertEqual(actual['proof']['hunk_count'], 2)
        self.assertTrue(actual['proof']['exact_reconstruction'])
        self.assertEqual(variant.count(b'bag_socket_null_inside_allowed('), 1)
        self.assertIn(b'else\n            array(owner,Field::ItemBagInside,bag->f_cachedInsideItems);', variant)
        for line in base.splitlines(keepends=True):
            if b'inline void array(' in line or b'if(source.kind!=GdVal::Kind::Arr||!source.arr)' in line:
                self.assertIn(line, variant)
            if b'array(owner,Field::ItemBagAffectedInside' in line:
                self.assertIn(line, variant)
        with self.assertRaises(ValueError):V._exact_delta(base, variant+b'// arbitrary change\n')
        with self.assertRaises(ValueError):V._exact_delta(base, variant.replace(b'schema::invalid_shape', b'schema::capacity', 1))

    def test_each_guard_failure_takes_unchanged_strict_callsite(self):
        predicate = production_guard_expression()
        self.assertTrue(eval(predicate, {'__builtins__': {}}, shape()))
        self.assertTrue(eval(predicate, {'__builtins__': {}}, shape(slot=7)))
        # Actor Domain::gem is essential;actual Gem inheritance flag is not.
        self.assertTrue(eval(predicate, {'__builtins__': {}}, shape(gem_class=False)))
        failures = [dict(bag=False),dict(domain=2),dict(domain=0),dict(slot=-1),
                    dict(phase=0),dict(phase=1),dict(phase=2),dict(phase=4),
                    dict(placed_kind=0),dict(placed_kind=2),dict(placed_kind=3),
                    dict(placed=True),dict(inventory_kind=9),dict(inventory_kind=7),
                    dict(inside_kind=7),dict(inside_kind=2),dict(inside_kind=3)]
        for failed in failures:
            with self.subTest(failed=failed):
                self.assertFalse(eval(predicate, {'__builtins__': {}}, shape(**failed)))
        # This exact finite callsite is what makes every false result retain
        # strict array() validation;no Python substitute emits rows here.
        self.assertIn(V.CALL_AFTER, (ROOT/V.BAG_SOCKET_NULL_HEADER).read_bytes())

    def test_variant_composite_pins_header_and_auxiliary_independently(self):
        variant = V.observer_variant(V.BAG_SOCKET_NULL_VARIANT)
        files = variant['files']
        self.assertEqual({row['staged_name'] for row in files},
                         {'assembly_oracle.hpp','assembly_bag_socket_null_guard.inc'})
        self.assertEqual(variant['auxiliary_files'], files[1:])
        for row in files:
            self.assertEqual(hashlib.sha256(Path(row['path']).read_bytes()).hexdigest(),row['sha256'])
        identity = {'variant':V.BAG_SOCKET_NULL_VARIANT,
                    'files':{row['staged_name']:row['sha256'] for row in files}}
        digest = hashlib.sha256(json.dumps(identity,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
        self.assertEqual(variant['source_observer_sha256'],digest)
        self.assertNotEqual(digest,variant['header_sha256'])
        self.assertNotEqual(digest,V.STRICT_HEADER_SHA256)
        self.assertEqual(variant['schema']['sha256'],V.ASSEMBLY_SCHEMA_SHA256)

    def test_names_and_paths_fail_before_any_file_read(self):
        invalid = [None,False,0,{},Path(V.STRICT_HEADER),V.STRICT_HEADER,
                   '../strict-v1','STRICT-v1','bag-socket-null-v1\n','', 'unknown']
        with patch.object(Path,'read_bytes',side_effect=AssertionError('Invalid selector must not read files')):
            for name in invalid:
                with self.subTest(name=str(name)),self.assertRaises(ValueError):V.observer_variant(name)
        with self.assertRaises(TypeError):V.observer_variant(path=V.BAG_SOCKET_NULL_HEADER)

    def test_file_tamper_or_missing_does_not_fallback(self):
        original = Path.read_bytes
        for relative in (V.STRICT_HEADER,V.BAG_SOCKET_NULL_HEADER,V.BAG_SOCKET_NULL_GUARD,V.ASSEMBLY_SCHEMA):
            target = (ROOT/relative).resolve()
            def altered(path):
                raw=original(path)
                return raw+b'\n// tamper\n' if path.resolve()==target else raw
            with self.subTest(relative=relative),patch.object(Path,'read_bytes',altered),self.assertRaises(ValueError):
                V.observer_variant(V.BAG_SOCKET_NULL_VARIANT)
        target=(ROOT/V.BAG_SOCKET_NULL_GUARD).resolve()
        def missing(path):
            if path.resolve()==target:raise FileNotFoundError('Guard missing')
            return original(path)
        with patch.object(Path,'read_bytes',missing):
            self.assertEqual(V.observer_variant()['header_sha256'],V.STRICT_HEADER_SHA256)
            with self.assertRaises(FileNotFoundError):V.observer_variant(V.BAG_SOCKET_NULL_VARIANT)

    def test_old_header_schema_and_no_coercion_are_pinned(self):
        for relative,expected in ((V.STRICT_HEADER,V.STRICT_HEADER_SHA256),(V.ASSEMBLY_SCHEMA,V.ASSEMBLY_SCHEMA_SHA256)):
            self.assertEqual(hashlib.sha256((ROOT/relative).read_bytes()).hexdigest(),expected)
        guard=(ROOT/V.BAG_SOCKET_NULL_GUARD).read_text()
        body=guard[guard.index('inline bool'):]
        for forbidden in ('native_scalar_truth','as_bool','as_float','get_prop','call_method','native_inline_call', 'rng'):
            self.assertNotIn(forbidden,body)


if __name__ == '__main__':unittest.main()
