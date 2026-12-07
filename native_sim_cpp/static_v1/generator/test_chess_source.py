"""Text/selected-parser checks only; no Program or Compiler is constructed."""
import copy
import importlib
import json
import sys
import types
import unittest

import chess_source_policy as P
import frontend as F
import typed_pass as T


def main_contract():
    return json.loads((F.ROOT / 'native_sim_cpp/static_v1/generator/host_contract.json').read_bytes())


class ChessSourceTextTests(unittest.TestCase):
    def test_raw_and_real_normalized_baseline(self):
        raw = main_contract()
        P.guard_contract(raw)
        normalized = T.normalize_contract(copy.deepcopy(raw))
        P.guard_contract(normalized)

    def test_complete_owned_aliases_and_plain_remaps_reject(self):
        raw = main_contract()
        for owner, names in P._STATIC['owned_fields'].items():
            for name in names:
                c = copy.deepcopy(raw)
                c.setdefault('fields', {})[owner + '::' + name] = {'type': 'i64', 'cpp': '0'}
                with self.subTest(field=owner + '::' + name), self.assertRaises(T.Unsupported):
                    P.guard_contract(c)
        for section in P.SECTIONS:
            for name in ('_readyInit', 'prepare', 'onPrepare', 'findPieceToCapture', 'onPieceCaptured'):
                c = copy.deepcopy(raw)
                c.setdefault(section, {})['newChessAlias'] = {
                    'source_method': P.BOARD + '::' + name,
                    'args': [], 'result': 'void', 'cpp': 'h.fake(self)'}
                with self.subTest(section=section, method=name), self.assertRaises(T.Unsupported):
                    P.guard_contract(c)
        for name in ('prepare', 'trigger', 'doCooldownEffect'):
            c = copy.deepcopy(raw)
            c['entry_points'][name] = {'method': 'onPieceCaptured', 'args': [], 'result': 'void'}
            with self.subTest(entry=name), self.assertRaises(T.Unsupported):
                P.guard_contract(c)

    def test_canonical_transport_protocol_and_normalized_cpp_reject(self):
        raw = main_contract()
        for section, key, expected in P._STATIC['rows']:
            for mode in ('missing', 'extra'):
                c = copy.deepcopy(raw)
                if mode == 'missing':
                    del c[section][key]
                else:
                    row = c[section][key]
                    if isinstance(row, list):
                        row[0]['unreviewed'] = True
                    else:
                        row['unreviewed'] = True
                with self.subTest(section=section, key=key, mode=mode), self.assertRaises(T.Unsupported):
                    P.guard_contract(c)
        for key in P._STATIC['protocol']:
            c = copy.deepcopy(raw)
            c[key] = {'unreviewed': True}
            with self.subTest(protocol=key), self.assertRaises(T.Unsupported):
                P.guard_contract(c)
        for section, key, row in P._STATIC['rows']:
            if section in ('fields', 'attributes'):
                c = T.normalize_contract(copy.deepcopy(raw))
                c[section][key]['cpp'] = 'unreviewed_field_load(self)'
                with self.assertRaises(T.Unsupported):
                    P.guard_contract(c)
                break

    def test_actual_selected_parser_nodes_fields_names_and_source_bytes(self):
        P.check_static()
        recipe = json.loads((F.RECIPE / 'recipe.json').read_bytes())
        patcher = F.module('_chess_test_patch_reader', F.NATIVE / 'tools/rebuild_native_1110.py')
        row = recipe['generator']
        raw = patcher.apply_bound_patch((F.ROOT / row['repository_path']).read_bytes(),
                                       (F.RECIPE / row['patch']).read_bytes(), row)
        parser = types.ModuleType('_chess_test_selected_parser')
        parser.__file__ = str(F.ROOT / row['repository_path'])
        sys.modules[parser.__name__] = parser
        exec(compile(raw, parser.__file__, 'exec'), parser.__dict__)
        adapt = {row['path']: row for row in recipe['gd_adaptations']}
        selected = {}
        for owner, expected in P._STATIC['classes'].items():
            raw = (F.NATIVE / owner).read_bytes()
            self.assertEqual(F.sha(raw), recipe['repository_gd_sha256'][owner])
            if owner in adapt:
                row = adapt[owner]
                raw = patcher.apply_bound_patch(raw, (F.RECIPE / row['patch']).read_bytes(), row)
            decl = parser.Parser(parser.lex_gdscript(raw.decode(), owner), owner).parse_class()
            self.assertEqual(P.digest(decl), expected['ast'])
            self.assertEqual([f.name for f in decl.funcs], expected['methods'])
            self.assertEqual(P._STATIC['binding_methods'][owner], expected['methods'])
            if owner not in P.OWNERS:
                continue
            self.assertEqual(F.serialize(decl.vars), P._STATIC['fields'][owner])
            for fn in decl.funcs:
                for node, path, _ in F.walk(fn):
                    tag = P.classify(owner, fn.name, node)
                    if tag is not None:
                        key = owner + '::' + fn.name + ':' + path
                        selected[key] = {'ast': P.digest(node), 'location': {
                            'owner': owner, 'method': fn.name, 'walk_path': path,
                            'path': P.lower_path(path), 'tag': tag}}
        self.assertEqual(selected, P._STATIC['nodes'])
        self.assertEqual(len(selected), 7)
        self.assertEqual(len(P.KINDS), 13)
        self.assertEqual(P.lower_path('$.body[1].branches[0][0]'), '$.body[1].branches[0].condition')
        self.assertEqual(P.lower_path('$.body[1].branches[0][1][0]'), '$.body[1].branches[0].body[0]')
        for owner, values in P._STATIC['name_truth'].items():
            self.assertEqual({row['contains_White'] for row in values}, {'White' in values[0]['descriptor_name']})

    def test_private_schemas_and_missing_off_are_not_admission(self):
        raw = main_contract()
        for key, expected in P.ENTRIES.items():
            c = copy.deepcopy(raw)
            c['entry_points'][key] = copy.deepcopy(expected)
            P.guard_contract(c)
            c['entry_points'][key]['args'] = ['i64']
            with self.assertRaises(T.Unsupported):
                P.guard_contract(c)
        for proof in (None, {}, {'enabled': False}):
            c = copy.deepcopy(raw)
            if proof is not None:
                c[P.POLICY] = proof
            with self.assertRaises(T.Unsupported):
                P.validate(None, c)
        self.assertIsNone(P.field_candidate(None, {}, 'foreign::field'))
        self.assertIsNone(P.initializer(None, {}, 'foreign::field', 'i64'))
        with self.assertRaises(T.Unsupported):
            P.field_candidate(None, {}, P.PIECE + '::moveCells')
        with self.assertRaises(T.Unsupported):
            P.initializer(None, {}, P.PIECE + '::moveCells', 'item_array')
        schema = P.projection_schema()
        self.assertEqual(schema['payload_domains']['element']['source_tags'], ['Null', 'Vector2'])
        self.assertIn('pending', schema['payload_domains']['element']['storage'])
        schema['entries'].clear()
        self.assertTrue(P.ENTRIES)

    def test_BinExpr_predicates_and_normalized_receiver_delta(self):
        import test_chess_protocol as Q
        program, _, rows = Q.source_fixture()
        case = Q.ChessProtocolTextTests(); case.main = main_contract(); case.p = program; case.nodes = {}; case.authority = rows
        for tag in ('white_name','state_is_vector'):
            row = next(r for r in rows.values() if r['tag'] == tag)
            self.assertEqual(type(row['node']).__name__, 'BinExpr')
            lowerer = case.lowerer(row, locals={'state':'bool'} if tag == 'state_is_vector' else {})
            lowerer.session._chess_nodes = rows
            value = P.lower(lowerer,row['node'],row['path'])
            self.assertEqual(value.type,'bool')
            self.assertFalse(value.data)
        self.assertEqual(P.lower_path('$.body[0].expr.callee.recv.args[0]'), '$.body[0].expr.recv.args[0]')
        case.test_real_Parser_and_Lowerer_nested_receiver_authority_delta()


if __name__ == '__main__':
    unittest.main(verbosity=2)
