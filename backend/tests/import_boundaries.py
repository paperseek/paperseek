import ast
from graphlib import CycleError, TopologicalSorter
from importlib.util import resolve_name
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "backend" / "src"
PACKAGES = {
    "paperseek_core": SOURCE,
    "paperseek_app": SOURCE,
    "paperseek_community": SOURCE,
    "paperseek_mcp": ROOT / "integrations" / "mcp" / "src",
}
LAYERS = tuple(PACKAGES)
DATABASES = {"sqlite3", "sqlalchemy", "alembic", "supabase", "psycopg"}


def imported_modules(node: ast.AST, package: str):
    if isinstance(node, ast.Import):
        for alias in node.names:
            yield alias.name
    elif isinstance(node, ast.ImportFrom):
        base = resolve_name("." * node.level + (node.module or ""), package)
        yield base
        for alias in node.names:
            yield f"{base}.{alias.name}"


class ImportBoundaryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.modules = {}
        for name, source in PACKAGES.items():
            paths = sorted((source / name).rglob("*.py"))
            if not paths:
                raise AssertionError(f"No sources found for {name}")
            for path in paths:
                module = ".".join(path.relative_to(source).with_suffix("").parts).removesuffix(".__init__")
                package = ".".join(path.parent.relative_to(source).parts)
                tree = ast.parse(path.read_text(encoding="utf-8-sig"), filename=str(path))
                cls.modules[module] = (path.relative_to(ROOT), package, tree)

    def test_dependencies_point_inward(self):
        violations = []
        for module, (path, package, tree) in self.modules.items():
            layer = module.split(".", 1)[0]
            forbidden = set(LAYERS[LAYERS.index(layer) + 1:])
            if layer == "paperseek_core":
                forbidden.update({"fastapi", "starlette"})
            if layer in {"paperseek_core", "paperseek_app"}:
                forbidden.update(DATABASES)
            if layer == "paperseek_mcp" and module != "paperseek_mcp.application":
                forbidden.add("paperseek_community")
            for node in ast.walk(tree):
                roots = {name.split(".", 1)[0] for name in imported_modules(node, package)}
                for dependency in sorted(roots & forbidden):
                    violations.append(f"{path}:{node.lineno} imports {dependency}")
        self.assertEqual(violations, [], "\n".join(violations))

    def test_unconditional_module_imports_are_acyclic(self):
        graph = TopologicalSorter()
        for module, (_, package, tree) in self.modules.items():
            for node in tree.body:
                for name in imported_modules(node, package):
                    if name in self.modules and name != module:
                        graph.add(module, name)
        try:
            graph.prepare()
        except CycleError as error:
            self.fail("Import cycle: " + " -> ".join(error.args[1]))


if __name__ == "__main__":
    unittest.main()
