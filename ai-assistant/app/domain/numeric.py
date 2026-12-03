"""Lectura de números en textos en español o inglés, siempre como fracciones exactas."""

from __future__ import annotations

import re
from fractions import Fraction
from typing import Literal

Language = Literal["es", "en"]

NUMBER = r"\d+(?:\.\d+)?"

WORDS: dict[Language, dict[str, Fraction]] = {
    "en": {"one": Fraction(1), "two": Fraction(2), "three": Fraction(3), "four": Fraction(4),
           "five": Fraction(5), "ten": Fraction(10), "twice": Fraction(2), "double": Fraction(2),
           "triple": Fraction(3), "half": Fraction(1, 2), "third": Fraction(1, 3), "quarter": Fraction(1, 4)},
    "es": {"uno": Fraction(1), "dos": Fraction(2), "tres": Fraction(3), "cuatro": Fraction(4),
           "cinco": Fraction(5), "diez": Fraction(10), "doble": Fraction(2), "triple": Fraction(3),
           "mitad": Fraction(1, 2), "medio": Fraction(1, 2), "tercio": Fraction(1, 3),
           "tercera": Fraction(1, 3), "cuarto": Fraction(1, 4), "cuarta": Fraction(1, 4)},
}


def normalize(text: str, language: Language) -> str:
    """Deja los números con punto decimal y sin separador de miles: "1.500" → "1500", "1,500" → "1500"."""
    def plain(match: re.Match) -> str:
        number = match[0]
        if "." in number and "," in number:
            decimal = max(".,", key=number.rfind)
            return number.replace("," if decimal == "." else ".", "").replace(decimal, ".")
        thousands = "." if language == "es" else ","
        if re.fullmatch(rf"[1-9]\d{{0,2}}(?:{re.escape(thousands)}\d{{3}})+", number):
            return number.replace(thousands, "")
        return number.replace(",", ".")

    text = re.sub(r"\s*(?:por\s?ciento|percent)", "%", text, flags=re.IGNORECASE)
    return re.sub(r"\d+(?:[.,]\d+)+", plain, text)


def values_in_text(text: str, language: Language) -> set[Fraction]:
    """Todos los valores que menciona el texto. Un porcentaje cuenta como fracción: 30 % → 0,3."""
    text = normalize(text, language).lower()
    values: set[Fraction] = set()
    for match in re.finditer(rf"({NUMBER})\s*(%)?", text):
        value = Fraction(match[1])
        values.add(value / 100 if match[2] else value)
    for numerator, denominator in re.findall(r"(\d+)\s*/\s*(\d+)", text):
        if int(denominator):
            values.add(Fraction(int(numerator), int(denominator)))
    words = WORDS[language]
    values.update(words[word] for word in re.findall(r"[a-záéíóúñ]+", text) if word in words)
    return values


def parse_answer(text: str, language: Language) -> Fraction | None:
    """Valor de una respuesta del usuario: "30", "$30", "30 %", "1.500", "1/3". None si no es un número."""
    text = normalize(text.strip(), language).lower().replace("$", "").strip().rstrip(".")
    if match := re.fullmatch(rf"(-?\s*{NUMBER})\s*(%)?", text):
        value = Fraction(match[1].replace(" ", ""))
        return value / 100 if match[2] else value
    if (match := re.fullmatch(r"(\d+)\s*/\s*(\d+)", text)) and int(match[2]):
        return Fraction(int(match[1]), int(match[2]))
    return WORDS[language].get(text)


SENSE_WORDS: dict[str, tuple[str, ...]] = {
    "max": ("max", "maximizar", "maximiza", "maximize", "maximise", "maximo", "máximo", "maximum"),
    "min": ("min", "minimizar", "minimiza", "minimize", "minimise", "minimo", "mínimo", "minimum"),
}


def parse_sense(text: str) -> str | None:
    """Sentido del objetivo ("maximizar", "max", "minimize"…) → "max" o "min"; None si no se entiende o es ambiguo."""
    words = set(re.findall(r"[a-záéíóúñ]+", text.lower()))
    found = [sense for sense, options in SENSE_WORDS.items() if words & set(options)]
    return found[0] if len(found) == 1 else None
