"""Read-only,hash-bound 1.1.10 GDScript frontend for the static backend.

Reuses the frozen parser,not its dynamic C++ emitter. Adapted input bytes are
reconstructed in memory;no old source,recipe or generated output is rewritten.
"""
from __future__ import annotations
import argparse
import dataclasses
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import types

ROOT = Path(__file__).resolve().parents[3]
NATIVE = ROOT / "native_sim_cpp"
RECIPE = NATIVE / "generation/1.1.10"
RUNTIME = ROOT / "backpack_native/gd_core_runtime.json"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    sys.modules[name] = result
    spec.loader.exec_module(result)
    return result


def load_inputs():
    """Exact 663 preimages/16 adaptations and patched parser source,all in RAM."""
    recipe_bytes = (RECIPE / "recipe.json").read_bytes()
    recipe = json.loads(recipe_bytes)
    require(sha(recipe_bytes) == json.loads((RECIPE / "recipe.lock.json").read_bytes())["recipe_sha256"], "recipe lock mismatch")
    expected = recipe["repository_gd_sha256"]
    actual = {path.relative_to(NATIVE).as_posix() for tree in ("gd_core", "gd_core_items") for path in (NATIVE / tree).rglob("*.gd")}
    require(actual == set(expected) and len(actual) == 663, "frozen GD input inventory changed")
    replay = module("static_v1_exact_patch_reader", NATIVE / "tools/rebuild_native_1110.py")
    patches = {row["path"]: row for row in recipe["gd_adaptations"]}
    sources, identities = {}, {}
    for path in sorted(expected):
        raw = (NATIVE / path).read_bytes()
        require(sha(raw) == expected[path], "GD preimage changed:" + path)
        if path in patches:
            row = patches[path]
            raw = replay.apply_bound_patch(raw, (RECIPE / row["patch"]).read_bytes(), row)
        sources[path] = raw.decode("utf-8")
        identities[path] = {"repository_sha256": expected[path], "effective_sha256": sha(raw), "adapted": path in patches}
    gen = recipe["generator"]
    path = ROOT / gen["repository_path"]
    raw = replay.apply_bound_patch(path.read_bytes(), (RECIPE / gen["patch"]).read_bytes(), gen)
    parser = types.ModuleType("static_v1_frozen_gd_parser")
    parser.__file__ = str(path)
    sys.modules[parser.__name__] = parser
    exec(compile(raw, str(path), "exec"), parser.__dict__)
    return parser, sources, {"recipe_sha256": sha(recipe_bytes), "parser_effective_sha256": sha(raw),
        "target_dll_sha256": recipe["target_dll_sha256"], "sources": identities}


def walk(node, path="$", parent=None):
    """Stable structural node paths provide diagnostics without invented spans."""
    if dataclasses.is_dataclass(node):
        yield node, path, parent
        for field in dataclasses.fields(node):
            yield from walk(getattr(node, field.name), path + "." + field.name, node)
    elif isinstance(node, (list, tuple)):
        for index, value in enumerate(node):
            yield from walk(value, f"{path}[{index}]", parent)


def serialize(node):
    if dataclasses.is_dataclass(node):
        return {"node": type(node).__name__, **{field.name: serialize(getattr(node, field.name)) for field in dataclasses.fields(node)}}
    if isinstance(node, (tuple, list)):
        return [serialize(value) for value in node]
    if isinstance(node, dict):
        return {key: serialize(value) for key, value in node.items()}
    if isinstance(node, float) and (node != node or abs(node) == float("inf")):
        return {"nonfinite_literal": repr(node)}
    return node


def symbol_path(node):
    kind = type(node).__name__
    if kind == "IdentExpr":
        return node.name
    if kind == "AttrExpr":
        return symbol_path(node.recv) + "." + node.attr
    if kind == "CallExpr":
        return symbol_path(node.callee) + "()"
    if kind == "IndexExpr":
        return symbol_path(node.recv) + "[]"
    return "<" + kind + ">"


@dataclasses.dataclass
class ClassInfo:
    key: str
    source: str
    decl: object
    outer: str | None = None
    base: str | None = None


class Program:
    def __init__(self, parser, sources, identities):
        self.parser, self.sources, self.identities = parser, sources, identities
        self.classes, self.by_tree, self.by_name = {}, {"gd_core": {}, "gd_core_items": {}}, {}
        for path, source in sources.items():
            decl = parser.Parser(parser.lex_gdscript(source, path), path).parse_class()
            self._add(path, path, decl)
        for info in self.classes.values():
            ext = info.decl.extends
            if not ext or ext in parser.BUILTIN_TYPE_MAP:
                continue
            if ext.startswith('"'):
                target = ext.strip('"').removeprefix("res://")
            elif info.outer and info.outer + "::" + ext in self.classes:
                target = info.outer + "::" + ext
            else:
                target = self.by_tree[info.source.split("/")[0]].get(ext) or self.by_name.get(ext)
            require(target in self.classes, f"unresolved base:{info.key}:{ext}")
            info.base = target
        for key in self.classes:
            self.lineage(key)  # reject cycles before any semantic pass

    def _add(self, key, source, decl, outer=None):
        require(key not in self.classes, "duplicate class:" + key)
        self.classes[key] = ClassInfo(key, source, decl, outer)
        if outer is None:
            stem, tree = Path(source).stem, source.split("/")[0]
            if decl.name:
                self.by_tree[tree][decl.name] = key
                self.by_name[decl.name] = key
            self.by_tree[tree].setdefault(stem, key)
            self.by_name.setdefault(stem, key)
        for inner in decl.inner_classes:
            self._add(key + "::" + inner.name, source, inner, key)

    def lineage(self, key):
        result = []
        while key is not None:
            require(key not in result, "inheritance cycle:" + key)
            result.append(key)
            key = self.classes[key].base
        return result

    def method(self, key, name, start_at_base=False):
        for owner in self.lineage(key)[1 if start_at_base else 0:]:
            for fn in self.classes[owner].decl.funcs:
                if fn.name == name:
                    return owner, fn
        return None

    def fields(self, key):
        result = {}
        for owner in reversed(self.lineage(key)):
            result.update({var.name: (owner, var) for var in self.classes[owner].decl.vars})
        return result

    def method_facts(self, key, fn):
        calls, writes, nodes, callbacks = [], [], set(), []
        for node, path, parent in walk(fn):
            kind = type(node).__name__
            nodes.add(kind)
            if kind == "SuperCallExpr":
                target = self.method(key, node.method, start_at_base=True)
                calls.append({"node_path": path, "kind": "super", "name": node.method,
                    "resolved_owner": target[0] if target else None})
            elif kind == "CallExpr":
                name = symbol_path(node.callee)
                target = self.method(key, name) if type(node.callee).__name__ == "IdentExpr" else None
                calls.append({"node_path": path, "kind": "call", "name": name, "resolved_owner": target[0] if target else None})
                if name in ("connectForCombat", "createTimer", "createTimer2", "connect"):
                    callbacks.extend(arg.val for arg in node.args if type(arg).__name__ == "LitExpr" and arg.kind == "str")
            elif kind == "AssignStmt":
                writes.append({"node_path": path, "target": symbol_path(node.target), "op": node.op})
        return {"nodes": sorted(nodes), "calls": calls, "writes": writes, "callback_string_arguments": callbacks,
            "has_dynamic_container_operations": any(call["name"].split(".")[-1] in
                ("append", "push_back", "push_front", "erase", "remove", "resize", "insert", "clear") for call in calls)}


def load_program():
    return Program(*load_inputs())


def coverage(program, runtime_path=RUNTIME):
    raw = Path(runtime_path).read_bytes()
    runtime = json.loads(raw)
    groups, items = {}, []
    for item_id, (name, row) in enumerate(runtime["items"].items()):
        key = row["script"].removeprefix("res://")
        require(key in program.classes, "item script missing:" + key)
        groups.setdefault(key, []).append({"item_id": item_id, "name": name})
        items.append({"item_id": item_id, "name": name, "script": key, "lineage": program.lineage(key)})
    return {"schema_version": 1, "scope": "AST inventory only;not static rule closure or battle acceptance",
        "runtime_sha256": sha(raw), "recipe_sha256": program.identities["recipe_sha256"],
        "source_files": len(program.sources), "classes_including_inner": len(program.classes),
        "item_kinds": len(items), "unique_item_scripts": len(groups), "shared_scripts": {k: v for k, v in groups.items() if len(v) > 1},
        "ast_schema": {name: [field.name for field in dataclasses.fields(value)] for name, value in vars(program.parser).items()
            if isinstance(value, type) and dataclasses.is_dataclass(value)}, "items": items}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    result = coverage(load_program())
    with Path(args.output).open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(result, stream, indent=2, ensure_ascii=True, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    main()
