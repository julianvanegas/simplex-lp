"""Regla de dependencias entre capas: cada una solo importa las que tiene permitidas."""

import ast
from pathlib import Path

import pytest

APP = Path(__file__).resolve().parents[1] / "app"

# Capa → capas del proyecto que puede importar (además de sí misma).
ALLOWED = {
    "domain": set(),
    "application": {"domain"},
    "infrastructure": {"application"},
    "api": {"application", "domain"},
}

# Paquetes externos prohibidos: solo la API conoce HTTP y solo la infraestructura llama a Groq.
WEB = {"fastapi", "pydantic", "starlette"}
CLIENTS = {"httpx", "groq", "openai"}
FORBIDDEN_EXTERNAL = {
    "domain": WEB | CLIENTS,
    "application": WEB | CLIENTS,
    "infrastructure": WEB,
    "api": CLIENTS,
}


def _project_imports(path: Path) -> tuple[set[str], set[str]]:
    """Capas del proyecto y paquetes externos que importa un módulo."""
    layer_depth = len(path.relative_to(APP).parts) - 1
    layers, external = set(), set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.ImportFrom) and node.level:
            parts = (node.module or "").split(".")
            if node.level > layer_depth:  # Sale de la capa: ..otra_capa
                layers.add(parts[0])
        elif isinstance(node, ast.ImportFrom) and node.module:
            top = node.module.split(".")[0]
            if top == "app":
                layers.add(node.module.split(".")[1])
            else:
                external.add(top)
        elif isinstance(node, ast.Import):
            external.update(alias.name.split(".")[0] for alias in node.names)
    return layers, external


MODULES = [(layer, path) for layer in ALLOWED for path in sorted((APP / layer).rglob("*.py"))]


@pytest.mark.parametrize(("layer", "path"), MODULES, ids=[str(p.relative_to(APP)) for _, p in MODULES])
def test_layer_only_imports_allowed_layers(layer, path):
    layers, external = _project_imports(path)
    assert layers - {layer} <= ALLOWED[layer], f"{path.name} importa {sorted(layers - {layer})}"
    assert not external & FORBIDDEN_EXTERNAL[layer], f"{path.name} importa {sorted(external)}"


def test_every_layer_has_modules():
    assert {layer for layer, _ in MODULES} == set(ALLOWED)
