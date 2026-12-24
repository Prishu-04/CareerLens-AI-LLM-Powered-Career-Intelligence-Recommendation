"""Enforce Clean Architecture dependency direction from Python imports."""

import ast
from pathlib import Path

SOURCE_ROOT = Path(__file__).parents[2] / "src" / "careerlens"
FORBIDDEN_DOMAIN_ROOTS = {"fastapi", "pydantic", "sqlalchemy", "asyncpg", "redis"}
FORBIDDEN_APPLICATION_ROOTS = {
    "fastapi",
    "pydantic",
    "sqlalchemy",
    "asyncpg",
    "redis",
    "careerlens.adapters",
}


def imported_modules(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    imports: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imports.add(node.module)
    return imports


def matches_forbidden(module: str, forbidden: set[str]) -> bool:
    return any(module == root or module.startswith(f"{root}.") for root in forbidden)


def test_domain_does_not_import_framework_or_adapter_modules() -> None:
    domain_files = (SOURCE_ROOT / "domain").rglob("*.py")
    violations = {
        f"{path.relative_to(SOURCE_ROOT)} imports {module}"
        for path in domain_files
        for module in imported_modules(path)
        if matches_forbidden(module, FORBIDDEN_DOMAIN_ROOTS)
        or module.startswith("careerlens.adapters")
        or module.startswith("careerlens.application")
    }
    assert not violations, "Domain dependency violations:\n" + "\n".join(sorted(violations))


def test_application_does_not_import_concrete_adapters_or_frameworks() -> None:
    application_files = (SOURCE_ROOT / "application").rglob("*.py")
    violations = {
        f"{path.relative_to(SOURCE_ROOT)} imports {module}"
        for path in application_files
        for module in imported_modules(path)
        if matches_forbidden(module, FORBIDDEN_APPLICATION_ROOTS)
    }
    assert not violations, "Application dependency violations:\n" + "\n".join(
        sorted(violations)
    )
