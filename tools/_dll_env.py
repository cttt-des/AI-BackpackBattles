"""让 gd_core_py 在「PGO 插桩版 pyd」状态下可导入：注册 pgort DLL 目录。

插桩版 pyd 链接了 pgort140.dll，它躺在 gd_core_py/ 里；Python 3.8+ 不再搜索
包目录，必须显式 add_dll_directory。
"""
import os
import sys

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

os.add_dll_directory(os.path.join(_ROOT, "gd_core_py"))
