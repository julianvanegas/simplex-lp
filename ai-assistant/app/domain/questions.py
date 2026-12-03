"""Preguntas de plantilla por los datos faltantes. Son el respaldo cuando no hay modelo que las redacte."""

from .numeric import Language
from .template import Gap

QUESTIONS: dict[Language, dict[str, str]] = {
    "es": {
        "sense": "¿Se busca que este valor sea lo más grande posible (maximizar) o lo más pequeño posible (minimizar)? → {expression}",
        "objective": "¿Cuánto aporta cada unidad de «{variable}» a lo que se quiere optimizar (ganancia, costo…)? → {expression}",
        "coefficient": "¿Cuánto usa o aporta cada unidad de «{variable}» en este límite? → {expression}",
        "limit": "¿Cuál es la cantidad disponible o exigida en este límite? → {expression}",
        "share": "¿Qué porcentaje del total se exige aquí? → {expression}",
    },
    "en": {
        "sense": "Should this value be as large as possible (maximize) or as small as possible (minimize)? → {expression}",
        "objective": "How much does each unit of '{variable}' add to what you want to optimize (profit, cost…)? → {expression}",
        "coefficient": "How much does each unit of '{variable}' use or add in this limit? → {expression}",
        "limit": "What amount is available or required in this limit? → {expression}",
        "share": "What percentage of the total is required here? → {expression}",
    },
}

RETRY_NOTICE: dict[Language, str] = {
    "es": "Necesito un número escrito con cifras, por ejemplo 30 o 25 %. ",
    "en": "I need a number written with digits, for example 30 or 25%. ",
}

SENSE_RETRY_NOTICE: dict[Language, str] = {
    "es": "Responde «maximizar» o «minimizar». ",
    "en": "Answer 'maximize' or 'minimize'. ",
}


def template_question(gap: Gap, language: Language) -> str:
    return QUESTIONS[language][gap.kind].format(variable=gap.variable, expression=gap.expression)


def with_retry_notice(question: str, gap: Gap, language: Language) -> str:
    """Antepone el aviso de que la respuesta anterior no servía."""
    notice = SENSE_RETRY_NOTICE if gap.kind == "sense" else RETRY_NOTICE
    return notice[language] + question


MEANINGS: dict[str, str] = {
    "sense": "whether the goal is to maximize or minimize this quantity",
    "objective": "the value per unit of '{variable}' in the quantity to optimize (profit, cost, time...)",
    "coefficient": "how much of this limit's resource one unit of '{variable}' uses or adds",
    "limit": "the total amount available or required in this limit",
    "share": "the percentage of the total required in this limit",
}


def gap_meaning(gap: Gap) -> str:
    """Qué tipo de dato falta, en inglés, para darle contexto al modelo pequeño."""
    return MEANINGS[gap.kind].format(variable=gap.variable)
