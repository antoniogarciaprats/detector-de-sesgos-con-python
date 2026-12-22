"""Reglas de detección.

Cada función recibe una Pregunta y devuelve una lista de evidencias (textos).
Lista vacía = no se ha detectado nada. El catálogo REGLAS, al final del archivo,
une cada función con su significado y su propuesta de mejora.
"""
import re
from collections.abc import Callable
from dataclasses import dataclass
from itertools import combinations
from statistics import mean

from pregunta import LETRAS, Pregunta
from texto import jaccard, longitud, normal, palabras, raices

# --- Umbrales: decisiones de diseño ajustables, NO límites científicos ---
RATIO_LONGITUD = 1.5
MIN_CARACTERES = 15
MAX_PALABRAS_ENUNCIADO = 70
MAX_MEDIA_OPCIONES = 25
SIMILITUD = 0.75
MIN_CONVERGENCIA = 0.75
VENTAJA_CONVERGENCIA = 0.20

ABSOLUTOS = set("siempre nunca jamás todos todas ningún ninguna ninguno "
                "exclusivamente únicamente solamente imposible".split())
COMODIN = re.compile(
    r"\b(?:todas?|todos?|ninguna?|ninguno)\s+(?:de\s+)?(?:(?:las|los)\s+)?anteriores\b"
    r"|^(?:ambas|(?:las\s+)?(?:respuestas\s+|opciones\s+)?[abcd]\s+y\s+[abcd])"
    r"(?:\s+son\s+(?:correctas|ciertas|verdaderas))?\.?$", re.I)
NEGACION = re.compile(r"\b(no|excepto|salvo|incorrect[ao]s?|fals[ao]s?)\b", re.I)
VAGO = re.compile(r"\b(frecuentemente|habitualmente|generalmente|normalmente|"
                  r"raramente|a veces|mucho|poco)\b", re.I)
GENERICO = re.compile(
    r"^(?:¿?\s*)?(?:cu[aá]l de las siguientes(?: opciones| afirmaciones| respuestas)?|"
    r"señala la (?:opción|afirmación|respuesta)|elige la (?:opción|respuesta))"
    r"\s+(?:es\s+)?(?:correcta|verdadera|falsa|incorrecta)[?.: ]*$", re.I)


# ---------------------------------------------------------------- PISTAS
def longitud_clave(p: Pregunta) -> list[str]:
    largos = [longitud(o) for o in p.opciones]
    clave = largos[p.clave]
    otros = [largos[i] for i in p.distractores]
    media = mean(otros)
    detalle = f"{LETRAS[p.clave]} tiene {clave} caracteres; los distractores, {media:.1f} de media"
    if clave > max(otros) and clave > RATIO_LONGITUD * media and clave - media >= MIN_CARACTERES:
        return [f"{detalle}: es la más larga"]
    if clave < min(otros) and clave * RATIO_LONGITUD < media and media - clave >= MIN_CARACTERES:
        return [f"{detalle}: es la más corta"]
    return []


def absolutos(p: Pregunta) -> list[str]:
    if ABSOLUTOS & set(palabras(p.correcta)):
        return []  # Si la clave también los usa, no sirven para distinguirla.
    avisos = []
    for i in p.distractores:
        halladas = ABSOLUTOS & set(palabras(p.opciones[i]))
        # "Todas las anteriores" ya lo cuenta la regla del comodín.
        if halladas and not COMODIN.search(p.opciones[i]):
            avisos.append(f"{LETRAS[i]} usa «{', '.join(sorted(halladas))}» y la clave no")
    return avisos


def comodin(p: Pregunta) -> list[str]:
    return [f"{LETRAS[i]}: «{o}»" for i, o in enumerate(p.opciones) if COMODIN.search(o)]


def eco_lexico(p: Pregunta) -> list[str]:
    eco = [raices(p.enunciado) & raices(o) for o in p.opciones]
    if eco[p.clave] and not any(eco[i] for i in p.distractores):
        return [f"Solo {LETRAS[p.clave]} repite raíces del enunciado: "
                f"{', '.join(sorted(eco[p.clave]))}"]
    return []


def _genero_numero(opcion: str):
    """Estima género y número de la primera palabra; None = no se sabe."""
    lista = palabras(opcion)
    if not lista or not lista[0].isalpha():
        return None, None
    w = lista[0]
    numero = None if w.endswith(("is", "us")) else ("p" if w.endswith("s") else "s")
    base = w[:-1] if numero == "p" else w
    if base.endswith("ma") or base in {"mapa", "día", "mano", "foto", "moto", "radio"}:
        genero = None  # el sistema, el programa, la mano...
    elif base.endswith(("a", "ción", "sión", "cione", "sione", "dad", "dade")):
        genero = "f"
    elif base.endswith("o"):
        genero = "m"
    else:
        genero = None
    return genero, numero


def concordancia(p: Pregunta) -> list[str]:
    m = re.search(r"\b(un|una|unos|unas|el|la|los|las)[\s:.…_]*$", p.enunciado, re.I)
    if not m:
        return []
    art = m.group(1).lower()
    genero = "f" if art in {"una", "unas", "la", "las"} else "m"
    numero = "p" if art.endswith("s") else "s"

    def encaja(opcion):
        g, n = _genero_numero(opcion)
        if art in {"el", "un"} and re.match(r"h?[aá]", normal(opcion)):
            g = None  # el agua, un arma
        return g in (None, genero) and n in (None, numero)

    fallan = [LETRAS[i] for i in p.distractores if not encaja(p.opciones[i])]
    if fallan and encaja(p.correcta):
        return [f"El enunciado acaba en «{art}» y no parece concordar con: {', '.join(fallan)}"]
    return []


def formato(p: Pregunta) -> list[str]:
    rasgos = {
        "termina en punto": lambda o: o.endswith("."),
        "empieza por mayúscula": lambda o: o[0].isupper(),
        "contiene cifras": lambda o: any(c.isdigit() for c in o),
        "contiene paréntesis": lambda o: "(" in o,
    }
    avisos = []
    for nombre, tiene in rasgos.items():
        valores = [tiene(o) for o in p.opciones]
        if valores.count(valores[p.clave]) == 1:
            avisos.append(f"{LETRAS[p.clave]} es la única que "
                          f"{'' if valores[p.clave] else 'no '}{nombre}")
    return avisos


def convergencia(p: Pregunta) -> list[str]:
    r = [raices(o) for o in p.opciones]
    suma = [sum(jaccard(r[i], r[j]) for j in range(4) if j != i) for i in range(4)]
    mejor = max(suma[i] for i in p.distractores)
    if suma[p.clave] >= MIN_CONVERGENCIA and suma[p.clave] - mejor >= VENTAJA_CONVERGENCIA:
        return [f"Parecido de {LETRAS[p.clave]} con las demás: {suma[p.clave]:.2f}; "
                f"el mejor distractor: {mejor:.2f}"]
    return []


# ------------------------------------------------- CLARIDAD E INTEGRIDAD
def negacion(p: Pregunta) -> list[str]:
    m = NEGACION.search(p.enunciado)
    if not m:
        return []
    avisos = [f"El enunciado contiene «{m.group(0)}»"]
    dobles = [LETRAS[i] for i, o in enumerate(p.opciones) if "no" in palabras(o)]
    if dobles:
        avisos.append(f"Posible doble negación con: {', '.join(dobles)}")
    return avisos


def generico(p: Pregunta) -> list[str]:
    return ["El enunciado no plantea ningún problema concreto"] if GENERICO.match(p.enunciado) else []


def vaguedad(p: Pregunta) -> list[str]:
    return [f"{LETRAS[i]} usa «{m.group(0)}»" for i, o in enumerate(p.opciones)
            if (m := VAGO.search(o))]


def carga_textual(p: Pregunta) -> list[str]:
    enunciado = len(p.enunciado.split())
    media = mean(len(o.split()) for o in p.opciones)
    if enunciado > MAX_PALABRAS_ENUNCIADO or media > MAX_MEDIA_OPCIONES:
        return [f"Enunciado: {enunciado} palabras; respuestas: {media:.1f} de media"]
    return []


def solapamiento(p: Pregunta) -> list[str]:
    avisos = []
    fichas = [set(palabras(o)) for o in p.opciones]
    for i, j in combinations(range(4), 2):
        par = f"{LETRAS[i]} y {LETRAS[j]}"
        parecido = jaccard(fichas[i], fichas[j])
        if normal(p.opciones[i]) == normal(p.opciones[j]):
            avisos.append(f"{par} son iguales sin contar mayúsculas ni espacios")
        elif min(len(fichas[i]), len(fichas[j])) >= 3 and parecido >= SIMILITUD:
            avisos.append(f"{par} comparten el {parecido:.0%} de sus palabras")
    return avisos


# -------------------------------------------------------------- CATÁLOGO
PISTA, CLARIDAD, INTEGRIDAD = "PISTA", "CLARIDAD", "INTEGRIDAD"


@dataclass(frozen=True)
class Regla:
    nombre: str
    tipo: str
    detectar: Callable[[Pregunta], list[str]]
    significado: str
    propuesta: str


REGLAS = [
    Regla("Longitud de la clave", PISTA, longitud_clave,
          "Quien redacta suele matizar la respuesta correcta para que sea indiscutible. "
          "Al destacar por tamaño, se puede elegir sin saber la materia.",
          "Pasa el contexto al enunciado y da un detalle parecido a las cuatro."),
    Regla("Términos absolutos", PISTA, absolutos,
          "«Siempre» o «nunca» suenan a falso, porque basta una excepción para "
          "desmentirlos. El alumno descarta esas opciones por el tono.",
          "Sustitúyelos por un error creíble, salvo que sean exactos por definición."),
    Regla("Respuesta comodín", PISTA, comodin,
          "«Todas» o «ninguna de las anteriores» depende de las demás opciones: "
          "con conocer dos de ellas, a menudo se deduce el resto.",
          "Escribe una cuarta respuesta concreta, independiente y plausible."),
    Regla("Eco léxico", PISTA, eco_lexico,
          "Solo la correcta repite palabras del enunciado, así que se puede "
          "acertar emparejando palabras.",
          "Usa un sinónimo en el enunciado o reparte el término entre las opciones."),
    Regla("Concordancia gramatical", PISTA, concordancia,
          "El artículo final del enunciado no encaja con algún distractor, "
          "que queda descartado por gramática.",
          "Termina el enunciado sin artículo o inclúyelo en cada respuesta."),
    Regla("Formato distinto", PISTA, formato,
          "La correcta tiene un rasgo visual que las demás no comparten y "
          "llama la atención antes de leer el contenido.",
          "Unifica puntuación, mayúsculas, cifras y paréntesis si el contenido lo permite."),
    Regla("Convergencia", PISTA, convergencia,
          "Los distractores se han creado variando la correcta, que acaba siendo "
          "la que más se parece a todas las demás.",
          "Reparte los elementos comunes para que ninguna opción sea el «centro»."),
    Regla("Enunciado negativo", CLARIDAD, negacion,
          "No revela la respuesta, pero alguien que sabe la materia puede fallar "
          "por no ver la negación.",
          "Pregunta en positivo; si no es posible, destaca la negación."),
    Regla("Enunciado genérico", CLARIDAD, generico,
          "La pregunta no se entiende sin leer las respuestas: evalúa cuatro "
          "afirmaciones sueltas en vez de un conocimiento concreto.",
          "Plantea el problema completo en el enunciado."),
    Regla("Expresiones vagas", CLARIDAD, vaguedad,
          "«A veces» o «mucho» significan cosas distintas para cada persona, "
          "y la respuesta se vuelve discutible.",
          "Indica la cantidad, la condición o el contexto exacto."),
    Regla("Carga textual", CLARIDAD, carga_textual,
          "Con tanto texto, la pregunta puede medir velocidad lectora.",
          "Elimina lo que no haga falta para resolverla."),
    Regla("Respuestas solapadas", INTEGRIDAD, solapamiento,
          "Si dos respuestas dicen casi lo mismo, o ambas son válidas o ambas se "
          "descartan juntas.",
          "Haz que sean excluyentes. En código, comprueba si la diferencia importa."),
]


@dataclass(frozen=True)
class Hallazgo:
    regla: Regla
    evidencias: list[str]


def analizar(p: Pregunta) -> list[Hallazgo]:
    """Aplica todas las reglas y conserva solo las que han encontrado algo."""
    resultados = ((r, r.detectar(p)) for r in REGLAS)
    return [Hallazgo(r, ev) for r, ev in resultados if ev]
