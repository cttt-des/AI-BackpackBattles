# -*- coding: utf-8 -*-
"""纯 Python 臂的导入屏蔽器（测量用，不改任何产物）。

用法（子进程内，必须在 import gd_core_py.** 之前）：
    GD_PURE_PY=1 python -X utf8 -c "import tools._purepy_arm; ..."

原理：CPython 的 FileFinder 按 loader 顺序取第一个命中的扩展，ExtensionFileLoader
排在 SourceFileLoader 之前，所以同名 .pyd 总是赢。本模块往 sys.meta_path 最前插
一个 finder：GD_PURE_PY=1 时，对 gd_core_py 包内的模块只返回 .py 源码 spec。
"""
from __future__ import annotations

import importlib.util as _ilu
import os
import sys

ENV = "GD_PURE_PY"
_TARGET = "gd_core_py"


class _PurePyFinder:
    """对 gd_core_py.* 屏蔽扩展加载，只走 .py 源码。"""

    def find_spec(self, fullname, path=None, target=None):
        if os.environ.get(ENV) != "1":
            return None
        if not (fullname == _TARGET or fullname.startswith(_TARGET + ".")):
            return None
        search = sys.path if path is None else path
        tail = fullname.rsplit(".", 1)[-1]
        for base in search:
            if not base or not os.path.isdir(base):
                continue
            pkg_dir = os.path.join(base, tail)
            init_py = os.path.join(pkg_dir, "__init__.py")
            if os.path.isdir(pkg_dir) and os.path.exists(init_py):
                spec = _ilu.spec_from_file_location(
                    fullname, init_py,
                    submodule_search_locations=[pkg_dir])
                return spec
            mod_py = os.path.join(base, tail + ".py")
            if os.path.exists(mod_py):
                return _ilu.spec_from_file_location(fullname, mod_py)
        return None


if not any(isinstance(f, _PurePyFinder) for f in sys.meta_path):
    sys.meta_path.insert(0, _PurePyFinder())
