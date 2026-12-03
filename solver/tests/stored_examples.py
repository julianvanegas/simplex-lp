"""Problemas de referencia del Solver con la respuesta que debe dar la API a cada uno.

Las respuestas las mantiene el desarrollador: si el motor cambia a propósito, se actualizan a mano.
"""

import json
from pathlib import Path

EXAMPLES_PATH = Path(__file__).resolve().parent / "data" / "examples.json"
EXAMPLES: list[dict] = json.loads(EXAMPLES_PATH.read_text(encoding="utf-8"))["examples"]
