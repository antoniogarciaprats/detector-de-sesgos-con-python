"""Revisor automático de defectos de redacción en ítems tipo test."""
import re
from statistics import mean

ABSOLUTOS = {"siempre", "nunca", "jamás", "todos", "todas", "ningún",
             "ninguna", "ninguno", "exclusivamente", "únicamente",
             "imposible"}
VACIAS = {"cuál", "para", "como", "cómo", "sobre", "entre", "desde",
          "siguiente", "siguientes", "esta", "este", "tiene", "permite"}


def palabras(texto):
    return re.findall(r"[a-záéíóúüñ]+", texto.lower())


def raices(texto):
    """Primeras seis letras de cada palabra larga (raíz aproximada)."""
    return {w[:6] for w in palabras(texto)
            if len(w) > 4 and w not in VACIAS}


def revisar(enunciado, opciones, clave):
    avisos = []
    largos = [len(o) for o in opciones]
    otros = [n for i, n in enumerate(largos) if i != clave]
    if largos[clave] > 1.5 * mean(otros) and largos[clave] > max(otros):
        avisos.append("la clave es bastante más larga que el resto")
    for i, op in enumerate(opciones):
        abs_ = ABSOLUTOS & set(palabras(op))
        if abs_ and i != clave:
            avisos.append(f"absoluto en el distractor {'ABCD'[i]}: "
                          f"{', '.join(sorted(abs_))}")
        if re.search(r"(todas|ninguna) (de )?(las|los)? ?anteriores",
                     op.lower()):
            avisos.append(f"opción comodín en {'ABCD'[i]}")
    eco = [raices(enunciado) & raices(o) for o in opciones]
    if eco[clave] and not any(e for i, e in enumerate(eco) if i != clave):
        avisos.append("solo la clave repite términos del enunciado")
    if re.search(r"\b(no|excepto|incorrecta|falsa)\b", enunciado.lower()):
        avisos.append("enunciado negativo: destacar la negación")
    return avisos or ["sin avisos automáticos"]


if __name__ == "__main__":
    banco = [
        ("¿Qué caracteriza a una copia incremental?",
         ["Se guarda siempre en cinta",
          "Copia los datos que han cambiado desde la última copia "
          "realizada, sea completa o incremental",
          "Nunca se puede restaurar",
          "Borra el original"], 1),
        ("¿Qué utilidad muestra los permisos de un fichero en Linux?",
         ["cat", "ls -l", "pwd", "mkdir"], 1),
        ("¿Para qué sirve el cifrado de un disco?",
         ["Para acelerar el arranque",
          "Para que un disco cifrado no sea legible sin la clave",
          "Para ampliar la memoria",
          "Todas las anteriores"], 1),
        ("¿Cuál NO es un sistema gestor de bases de datos?",
         ["MySQL", "PostgreSQL", "Apache HTTP Server", "MariaDB"], 2),
    ]
    for num, item in enumerate(banco, 1):
        print(f"Ítem {num}: {item[0]}")
        for aviso in revisar(*item):
            print("   -", aviso)
