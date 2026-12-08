"""Layering rules from ARCHITECTURE.md §3.2 that import-linter can't express."""

import ast
import sys
from pathlib import Path

import pytest

BACKEND = Path(__file__).resolve().parent.parent
VIEWS_DIR = BACKEND / "api" / "views"
SERVICE_FILES = sorted((BACKEND / "services").rglob("*.py"))
MAX_VIEW_LINES = 15
# The service functions the api layer may call (ARCHITECTURE.md §3.2).
API_ALLOWED_SERVICE_MODULES = {
    "services.infra.health",
    "services.planning.prepare",
    "services.planning.evaluate",
    "services.planning.heatmap",
    "services.planning.scenarios",
    "services.places.search",
}

VIEW_FILES = sorted(p for p in VIEWS_DIR.glob("*.py") if p.name != "__init__.py")


def _service_imports(tree: ast.Module) -> dict[str, str]:
    """Map each name imported from services.* to the module it came from."""
    return {
        alias.asname or alias.name: node.module
        for node in tree.body
        if isinstance(node, ast.ImportFrom) and node.module and node.module.startswith("services")
        for alias in node.names
    }


def _views(tree: ast.Module) -> list[ast.FunctionDef]:
    return [node for node in tree.body if isinstance(node, ast.FunctionDef)]


def test_there_are_views_to_check() -> None:
    assert VIEW_FILES


def _imported_modules(path: Path) -> list[str]:
    modules: list[str] = []
    for node in ast.walk(ast.parse(path.read_text())):
        if isinstance(node, ast.Import):
            modules += [a.name for a in node.names]
        elif isinstance(node, ast.ImportFrom):
            modules.append(node.module or "")
    return modules


@pytest.mark.parametrize("path", SERVICE_FILES, ids=lambda p: str(p.relative_to(BACKEND)))
def test_services_never_import_django_http(path: Path) -> None:
    # import-linter can't forbid a subpackage of an external package, so this lives here.
    for name in _imported_modules(path):
        assert not (name == "django.http" or name.startswith("django.http.")), name


DOMAIN_FILES = sorted((BACKEND / "services" / "domain").rglob("*.py"))


@pytest.mark.parametrize("path", DOMAIN_FILES, ids=lambda p: p.name)
def test_domain_imports_only_the_standard_library_and_itself(path: Path) -> None:
    for name in _imported_modules(path):
        top = name.split(".")[0]
        assert top in sys.stdlib_module_names or name.startswith("services.domain"), name


@pytest.mark.parametrize("path", VIEW_FILES, ids=lambda p: p.name)
def test_views_import_only_allowed_service_modules(path: Path) -> None:
    modules = set(_service_imports(ast.parse(path.read_text())).values())
    assert modules <= API_ALLOWED_SERVICE_MODULES, modules - API_ALLOWED_SERVICE_MODULES


@pytest.mark.parametrize("path", VIEW_FILES, ids=lambda p: p.name)
def test_views_are_short(path: Path) -> None:
    for view in _views(ast.parse(path.read_text())):
        assert view.end_lineno is not None
        length = view.end_lineno - view.lineno + 1
        assert length <= MAX_VIEW_LINES, f"{view.name} is {length} lines"


@pytest.mark.parametrize("path", VIEW_FILES, ids=lambda p: p.name)
def test_each_view_calls_exactly_one_service(path: Path) -> None:
    tree = ast.parse(path.read_text())
    service_names = _service_imports(tree).keys()
    for view in _views(tree):
        calls = [
            node.func.id
            for node in ast.walk(view)
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id in service_names
        ]
        assert len(calls) == 1, f"{view.name} calls {calls}"
