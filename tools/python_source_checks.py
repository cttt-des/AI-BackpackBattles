"""Pure Python source checks shared by maintained validation tools and tests."""
import ast
import builtins
import symtable


def undefined_global_names(source, filename="<source>"):
    """Whole-file F821 global-name check using Python's own lexical scopes."""
    table = symtable.symtable(source, filename, "exec")
    known = {s.get_name() for s in table.get_symbols() if s.is_assigned() or s.is_imported() or s.is_namespace()}
    known.update(vars(builtins))
    known.update(("__file__", "__package__", "__spec__", "__loader__", "__builtins__", "__doc__", "__annotations__", "__cached__"))
    missing = set()
    def visit(scope):
        for symbol in scope.get_symbols():
            if symbol.is_referenced() and symbol.is_global() and symbol.get_name() not in known:
                missing.add(symbol.get_name())
        for child in scope.get_children():
            visit(child)
    visit(table)
    tree = ast.parse(source, filename)
    return sorted((name, min(n.lineno for n in ast.walk(tree) if isinstance(n, ast.Name) and n.id == name and isinstance(n.ctx, ast.Load)))
                  for name in missing)
