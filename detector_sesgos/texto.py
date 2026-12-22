"""Herramientas para comparar textos en español."""
import re
import unicodedata

# Palabras frecuentes que no aportan información al comparar.
VACIAS = set("para como cómo cuál cuáles sobre entre desde siguiente siguientes "
             "esta este esto tiene permite qué donde dónde cuando cuándo "
             "consiste puede pueden debe deben".split())


def normal(texto: str) -> str:
    """Minúsculas, espacios simples y tildes en una única codificación."""
    return " ".join(unicodedata.normalize("NFC", texto).casefold().split())


def palabras(texto: str) -> list[str]:
    """Palabras y números, sin signos de puntuación."""
    return re.findall(r"\w+", normal(texto))


def raices(texto: str) -> set[str]:
    """Primeras 6 letras de cada palabra larga: 'índice' e 'índices' coinciden.

    Es una aproximación, no un análisis morfológico.
    """
    return {p[:6] for p in palabras(texto)
            if len(p) > 4 and p.isalpha() and p not in VACIAS}


def longitud(texto: str) -> int:
    return len(" ".join(texto.split()))


def jaccard(a: set, b: set) -> float:
    """Elementos comunes / elementos totales: 0 = nada en común, 1 = iguales."""
    union = a | b
    return len(a & b) / len(union) if union else 0.0
