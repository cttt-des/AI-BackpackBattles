"""Frozen text/slice checks only; C++ execution belongs to Root managed lane."""
import json,re,unittest
from pathlib import Path
import frontend as F
from source_identifier_projection import cpp_function
G=Path(__file__).parent
PINS={'native_sim_cpp/versions/1.1.10/gd_rt.hpp': '06fa03f13b844179debf66160dae988a4632b3a8f1dbd256204ddb8561b357f1', 'native_sim_cpp/versions/1.1.10/gd_rt.cpp': '4b1ed4ea1fff8b3fd4d4d9d20fcb95ff7bf50f7ee5da2dfe422ed3aa86e76167', 'native_sim_cpp/gd_core/CoreRng.gd': '110661a3ac8b4a233624a144365340e763d818c7c986cf9e99b25931365c5d80', 'native_sim_cpp/gd_core_items/Exclusive/Chess/ChessPiece.gd': 'd421aab50bdafb1a9a8425a4ef3684837a6858738471877d6c054aeebe8306c5', 'native_sim_cpp/gd_core_items/Exclusive/ChessBoard.gd': 'b2037700cd6d55feaf83e217e22b4e2bdd93ef7d92d8c1c69cf4181aa62310b7', 'native_sim_cpp/static_v1/generator/item_array_more_atoms.inc': 'd7bde8a7aa6bd6b1ba700af89995e369dce8c74d3ae58c91bf388d546150509b', 'native_sim_cpp/versions/1.1.10/engine_wrapper.cpp': 'e79389c751de59867441d19ef42c54cf67b4f00c38f34d5929f8c2bea5c0fac5', 'native_sim_cpp/versions/1.1.10/native_targeted_timers.hpp': 'a2305bab3cda69e38c7f843d3b8e5bda5be94a2f35359c157f88178159738f4f', 'native_sim_cpp/versions/1.1.10/native_active_cooldowns.hpp': 'd25a012e2c61e77c03085f7320423f227bcfacdd4654ac4f3daeca73835d72cc', 'native_sim_cpp/versions/1.1.10/gen/shards/shard_02.cpp': 'cd1a04c7102c76daf56dda7347168c0b86eaf55e35df1fd0fc7622c2f355a281'}
SEAM={'before_sha256': '2a8885c69c4420c4613cea14b12392f630ae57d7095765da78344aedc5eb1f75', 'exact_before': 'template<class T> concept Element = std::is_same_v<T,EntityId> || std::is_same_v<T,I64>;', 'exact_after': 'template<class T> struct ElementExtension : std::false_type {};\ntemplate<class T> concept Element = std::is_same_v<T,EntityId> || std::is_same_v<T,I64> || ElementExtension<T>::value;', 'proposed_after_sha256': 'ee76b382e776d4d531470e91fcb0a8c1e68ba8e906480b8c5186287fca60b218', 'Root_owned': True, 'existing_Store_and_missing_element_bodies_unchanged': True}
SLICES={'sub':'GdVal gd_sub_slow(','mul':'GdVal gd_mul_slow(','div':'GdVal gd_div(',
        'neg':'GdVal gd_neg_slow(','hash':'uint64_t gd_val_hash(',
        'splitmix':'static uint64_t splitmix64(','shuffle':'void shuffle_array(',
        'typeof':'int64_t gd_typeof('}
class ChessCellsTextTests(unittest.TestCase):
 def test_actual_frozen_sources_and_array_seam_is_exact(self):
  for path,sha in PINS.items():self.assertEqual(F.sha((F.ROOT/path).read_bytes()),sha,path)
  raw=(G/'typed_arrays.hpp').read_bytes()
  if F.sha(raw)==SEAM['before_sha256']:
   self.assertEqual(raw.decode().count(SEAM['exact_before']),1)
  else:
   # Allow Root whitespace choice for this single authorized trait seam only.
   text=raw.decode();pattern=r'template<class T>\s*struct ElementExtension\s*:\s*std::false_type\s*\{\s*\};\s*template<class T>\s*concept Element\s*=\s*std::is_same_v<T,EntityId>\s*\|\|\s*std::is_same_v<T,I64>\s*\|\|\s*ElementExtension<T>::value;'
   restored,n=re.subn(pattern,SEAM['exact_before'],text)
   self.assertEqual(n,1);self.assertEqual(F.sha(restored.encode()),SEAM['before_sha256'])
 def test_actual_cpp_reference_bodies_equal_frozen(self):
  cpp=(G.parent/'tests/chess_cells_tests.cpp').read_text(encoding='utf8')
  for key,marker in SLICES.items():
   expected=cpp_function('native_sim_cpp/versions/1.1.10/gd_rt.cpp',marker)
   expected=expected[expected.index('{'):]
   actual=cpp.split('// BEGIN_FROZEN_BODY '+key+'\n',1)[1].split('\n// END_FROZEN_BODY '+key,1)[0]
   self.assertEqual(actual,expected,key)
  gd=(F.NATIVE/'versions/1.1.10/gd_rt.cpp').read_text(encoding='utf8')
  for line in ('if (a.kind == GdVal::Kind::Vec2 && b.kind == GdVal::Kind::Vec2) return GdVal::from_vec2(a.v2 + b.v2);',
               'auto rnd = [](double d) { return d >= 0.0 ? std::floor(d + 0.5) : -std::floor(-d + 0.5); };',
               'return GdVal::from_vec2(rnd(v.x), rnd(v.y));'):
   self.assertIn(line,cpp);self.assertIn(line,gd)
 def test_finite_payload_no_null_float_adapter_and_actual_math_route(self):
  header=(G/'chess_cells_types.hpp').read_text(encoding='utf8');atoms=(G/'chess_cells_atoms.inc').read_text(encoding='utf8')
  self.assertIn('sizeof(CellChoice)==24',header)
  self.assertIn('ElementExtension<chess_cells::CellChoice>',header)
  self.assertIn('missing_element<chess_cells::CellChoice>',header)
  self.assertIn('Status::ok,chess_cells::CellChoice::null()',header)
  self.assertIn('inline F64 x(Vector2 value)',header);self.assertIn('inline F64 y(Vector2 value)',header)
  self.assertNotRegex(header,r'F64\s+[xy]\(CellChoice')
  self.assertIn('math_shuffle(values,s.rng.math)',atoms)
  self.assertNotIn('s.rng.core',atoms);self.assertNotIn('setState',atoms)
  self.assertNotIn('EntityId',header);self.assertNotIn('int16',header)
  self.assertIn('if(!a.is_vector())return {};\n    const F64 scale=static_cast<F64>(b);',header)
  self.assertIn('return {cells,cells.is_null()?0u:cells.node->length};',header)
  for marker in ('private no-timer-watch producer proof','Math RNG state','strict16CSR/sticky','old capture reads current slots'):
   self.assertIn(marker,header+atoms+(G.parent/'tests/chess_cells_tests.cpp').read_text(encoding='utf8'))
if __name__=='__main__':unittest.main(verbosity=2)
