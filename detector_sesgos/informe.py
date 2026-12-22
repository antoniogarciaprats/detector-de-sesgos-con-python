"""Convierte los hallazgos en un informe legible."""
from textwrap import fill

from pregunta import LETRAS, Pregunta
from reglas import CLARIDAD, INTEGRIDAD, PISTA, Hallazgo

GRUPOS = [
    (PISTA, "PISTAS: ayudan a acertar sin saber"),
    (CLARIDAD, "CLARIDAD: pueden hacer fallar a quien sabe"),
    (INTEGRIDAD, "INTEGRIDAD: puede haber más de una respuesta válida"),
]


def _campo(titulo, texto):
    return fill(f"{titulo}: {texto}", 88, initial_indent="    ", subsequent_indent="      ")


def generar(p: Pregunta, hallazgos: list[Hallazgo]) -> str:
    lineas = ["ANÁLISIS DE SESGOS DE UNA PREGUNTA", "=" * 34, "", p.enunciado]
    lineas += [f"  {LETRAS[i]}) {o}{'  <- correcta' if i == p.clave else ''}"
               for i, o in enumerate(p.opciones)]
    lineas += ["", f"Reglas activadas: {len(hallazgos)}"]
    for tipo, titulo in GRUPOS:
        grupo = [h for h in hallazgos if h.regla.tipo == tipo]
        if not grupo:
            continue
        lineas += ["", titulo, "-" * len(titulo)]
        for h in grupo:
            lineas += ["", f"* {h.regla.nombre}"]
            lineas += [_campo("Evidencia", e) for e in h.evidencias]
            lineas += [_campo("Qué significa", h.regla.significado),
                       _campo("Qué hacer", h.regla.propuesta)]
    lineas += ["", "RECUERDA", "--------",
               "- Un aviso es un indicio para revisar, no un sesgo demostrado.",
               "- Sin avisos no significa pregunta perfecta: comprueba tú que la clave es",
               "  cierta y que los distractores son falsos pero creíbles.",
               "- Este informe contiene la respuesta correcta: no lo compartas con el alumnado."]
    return "\n".join(lineas) + "\n"
