"""Read-only Source/production-slice checks;no Program/Compiler/Native."""
import re,unittest
from pathlib import Path
import frontend as F
from source_identifier_projection import cpp_function
G=Path(__file__).parent
PINS={'native_sim_cpp/gd_core/CoreGrid.gd': '7a5b537c596f871fbc9bae325ba3f649c741b23608ee9289344624b798b8b8e3', 'native_sim_cpp/gd_core/CoreItem.gd': 'f017b566fb04f147eda6b810400218abd0410e8c358c64ad07a6571356ab3d7d', 'native_sim_cpp/gd_core_items/Exclusive/Chess/ChessPiece.gd': 'd421aab50bdafb1a9a8425a4ef3684837a6858738471877d6c054aeebe8306c5', 'native_sim_cpp/gd_core_items/Exclusive/ChessBoard.gd': 'b2037700cd6d55feaf83e217e22b4e2bdd93ef7d92d8c1c69cf4181aa62310b7', 'native_sim_cpp/static_v1/runtime/battle_state.hpp': '35c6f5c63685d77bf76005b9ffcbb46000fb190fe096401fd35c669cbe8c5fd5', 'native_sim_cpp/static_v1/runtime/lifecycle.hpp': '44edd7c9324d3d25b4c4e411aeb2fbe2c44e98081ee12cff27e094468103070a', 'native_sim_cpp/static_v1/runtime/growing_list.hpp': '59457187f877bca23e99273dc8a45effc65ef404d87a4e00605874508212a375', 'native_sim_cpp/static_v1/runtime/geometry_runtime.hpp': '7a0a34ca33ad2678f3e145f7ed27e88c579ebf96e33c1b031e0441bff24bbb28', 'native_sim_cpp/static_v1/generator/chess_cells_types.hpp': '5512c6ec7d4483ceeca10422236f7a28cb9d83a5d5ce60b5ebafc4b2f0a926d6'}
class ChessSpatialTextTests(unittest.TestCase):
 def test_exact_CoreGrid_and_canonical_storage_identities(self):
  for path,sha in PINS.items():self.assertEqual(F.sha((F.ROOT/path).read_bytes()),sha,path)
  gd=(F.NATIVE/'gd_core/CoreGrid.gd').read_text(encoding='utf8')
  self.assertIn('clearItemCells(item)\n\taddItemCells(item, newCells)\n\titem.occupiedCells = newCells',gd)
  clear=gd.split('func clearItemCells(item)',1)[1].split('\nfunc ',1)[0]
  self.assertNotIn('occupiedCells.clear',clear);self.assertIn('filledCells.get(cell, null) == item',clear)
  self.assertIn('func isBag() -> bool:\n\treturn false',(F.NATIVE/'gd_core/CoreItem.gd').read_text(encoding='utf8'))
 def test_real_frozen_reference_bodies_and_shared_component(self):
  cpp=(G.parent/'tests/chess_spatial_tests.cpp').read_text(encoding='utf8')
  for key,marker in {'eq':'bool gd_eq(','find':'int32_t GdDict::find_index(','get':'GdVal GdDict::get('}.items():
   f=cpp_function('native_sim_cpp/versions/1.1.10/gd_rt.cpp',marker);f=f[f.index('{'):]
   actual=cpp.split('// BEGIN_SPATIAL_FROZEN_BODY '+key+'\n',1)[1].split('\n// END_SPATIAL_FROZEN_BODY '+key,1)[0]
   self.assertEqual(actual,f,key)
  self.assertIn('#include "chess_cells_tests.cpp"',cpp)
  self.assertIn('RefMap',cpp);self.assertIn('16CSR',cpp);self.assertIn('fail_list_allocation=true',cpp)
  self.assertIn('volatile F64 origin_x=1.0,offset_x=-1.0',cpp)
 def test_only_five_private_APIs_no_mirror_or_geometry_rebuild(self):
  s=(G/'chess_spatial_atoms.inc').read_text(encoding='utf8')
  names=re.findall(r'^(?:chess_cells::CellChoice|EntityId|bool|void) (rule_chess_\w+)\(',s,re.M)
  self.assertEqual(names,['rule_chess_occupied_first','rule_chess_grid_item','rule_chess_grid_empty_truth','rule_chess_grid_clear','rule_chess_grid_move_one'])
  clear=s.split('void rule_chess_grid_clear',1)[1].split('void rule_chess_grid_move_one',1)[0]
  self.assertNotIn('item.occupied=',clear);self.assertIn('map[n].entity==actor',clear)
  move=s.split('void rule_chess_grid_move_one',1)[1]
  self.assertLess(move.index('rule_chess_grid_clear(grid,actor)'),move.index('battle::spatial_set'))
  self.assertLess(move.index('battle::spatial_set'),move.index('storage.cells.push_back(point)'))
  self.assertLess(move.index('storage.cells.push_back(point)'),move.index('item.occupied={offset,1}'))
  self.assertIn('if(!battle::spatial_set',move);self.assertIn('catch(const std::bad_alloc&)',move)
  query=s.split('static I64 rule_chess_map_find',1)[1].split('void rule_chess_grid_clear',1)[0]
  self.assertIn('const volatile std::uint64_t source_hash=chess_cells::hash(point)',query)
  self.assertNotIn('int16_t',query);self.assertNotIn('round(',query)
  for forbidden in ('cached_points','fresh_points','rule_can_affect','setState','onItemAdded','generated_chess_cells','std::vector<'):
   self.assertNotIn(forbidden,s)
if __name__=='__main__':unittest.main(verbosity=2)
