"""Modelo de datos: una pregunta, cuatro respuestas y una clave."""
import re
from dataclasses import dataclass
from pathlib import Path

LETRAS = "ABCD"


@dataclass(frozen=True)
class Pregunta:
    enunciado: str
    opciones: tuple[str, str, str, str]
    clave: int  # Índice de la respuesta correcta: A=0, B=1, C=2, D=3

    @property
    def correcta(self) -> str:
        """Texto de la respuesta correcta."""
        return self.opciones[self.clave]

    @property
    def distractores(self) -> list[int]:
        """Índices de las tres respuestas incorrectas."""
        return [i for i in range(4) if i != self.clave]


def crear_pregunta(enunciado, opciones, letra) -> Pregunta:
    """Valida los datos antes de construir la pregunta."""
    enunciado = enunciado.strip()
    opciones = tuple(o.strip() for o in opciones)
    letra = letra.strip().upper()
    if not enunciado:
        raise ValueError("El enunciado está vacío")
    if len(opciones) != 4 or not all(opciones):
        raise ValueError("Hacen falta cuatro respuestas con texto")
    if letra not in tuple(LETRAS):
        raise ValueError("La respuesta correcta debe ser A, B, C o D")
    return Pregunta(enunciado, opciones, LETRAS.index(letra))


def leer_txt(ruta: Path) -> Pregunta:
    """Lee el mismo formato TXT del revisor original, con una sola pregunta."""
    datos = {}
    lineas = ruta.read_text(encoding="utf-8-sig").splitlines()
    for n, linea in enumerate(lineas, 1):
        linea = linea.strip()
        if not linea:
            continue
        m = (re.fullmatch(r"(pregunta|correcta)\s*:\s*(.*)", linea, re.I)
             or re.fullmatch(r"([abcd])[.)]\s*(.*)", linea, re.I))
        if not m:
            raise ValueError(f"Línea {n}: etiqueta desconocida")
        campo = m.group(1).lower()
        if campo in datos:
            raise ValueError(f"Línea {n}: '{campo}' repetido. "
                             "Este programa analiza una sola pregunta por archivo")
        datos[campo] = m.group(2)
    return crear_pregunta(datos.get("pregunta", ""),
                          [datos.get(c, "") for c in "abcd"],
                          datos.get("correcta", ""))
