#!/usr/bin/env python3
"""Auditoría estática de tests de cuatro alternativas. Python 3.10+."""
import argparse
import csv
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from dataclasses import dataclass
from itertools import combinations, groupby
from pathlib import Path
from statistics import mean

LETRAS = "ABCD"
CAMPOS = ("pregunta", "a", "b", "c", "d", "correcta")
ABSOLUTOS = set("siempre nunca jamás todos todas ningún ninguna ninguno "
                "exclusivamente únicamente imposible".split())
VACIAS = set("para como cómo cuál cuáles sobre entre desde siguiente "
             "siguientes esta este esto tiene permite qué donde dónde "
             "cuando cuándo consiste puede pueden debe deben".split())
COMODIN = re.compile(
    r"\b(?:todas?|todos?|ninguna?|ninguno)\s+(?:de\s+)?"
    r"(?:(?:las|los)\s+)?anteriores\b", re.I)
NEGACION = re.compile(r"\b(no|excepto|incorrect[ao]s?|fals[ao]s?)\b", re.I)
VAGO = re.compile(r"\b(frecuentemente|habitualmente|generalmente|"
                  r"normalmente|raramente|a veces|mucho|poco)\b", re.I)
VACIO = re.compile(r"^(?:¿?\s*)?(?:cu[aá]l de las siguientes|"
                   r"señala la (?:opción|afirmación)|elige la opción)"
                   r"\s+(?:es\s+)?(?:correcta|verdadera|falsa|incorrecta)[?.: ]*$", re.I)
# Umbrales de diseño, NO puntos de corte validados empíricamente.
RATIO_LONGITUD = 1.5
MIN_CARACTERES = 15
MAX_PALABRAS_ENUNCIADO = 70
MAX_MEDIA_OPCIONES = 25
SIMILITUD = 0.75
MIN_FRASE = 4
RACHA = 4

@dataclass(frozen=True)
class Item:
    numero: int
    pregunta: str
    opciones: tuple[str, str, str, str]
    clave: int

@dataclass(frozen=True)
class Aviso:
    tipo: str
    categoria: str
    evidencia: str
    propuesta: str

def normal(texto):
    return " ".join(unicodedata.normalize("NFC", texto).casefold().split())

def palabras(texto):
    return re.findall(r"[^\W\d_]+", normal(texto), flags=re.UNICODE)

def raices(texto):
    # Prefijos aproximados; no constituyen un análisis morfológico.
    return {p[:6] for p in palabras(texto) if len(p) > 4 and p not in VACIAS}

def validar(datos, numero):
    faltan = [c for c in CAMPOS if not datos.get(c, "").strip()]
    if faltan:
        raise ValueError(f"Ítem {numero}: faltan campos {', '.join(faltan)}")
    clave = datos["correcta"].strip().upper()
    if clave not in tuple(LETRAS):
        raise ValueError(f"Ítem {numero}: correcta debe ser A, B, C o D")
    return Item(numero, datos["pregunta"].strip(),
                tuple(datos[l].strip() for l in "abcd"), LETRAS.index(clave))

def leer_csv(ruta):
    """Admite coma o punto y coma; comillas CSV y UTF-8 con/sin BOM."""
    with ruta.open(encoding="utf-8-sig", newline="") as f:
        cabecera = f.readline()
        f.seek(0)
        delimitador = ";" if cabecera.count(";") > cabecera.count(",") else ","
        lector = csv.DictReader(f, delimiter=delimitador, strict=True)
        campos = [normal(c) for c in (lector.fieldnames or [])]
        if len(campos) != len(CAMPOS) or set(campos) != set(CAMPOS):
            raise ValueError("CSV: cabecera obligatoria pregunta,a,b,c,d,correcta")
        lector.fieldnames = campos
        items = []
        for n, fila in enumerate(lector, 1):
            if None in fila or any(v is None for v in fila.values()):
                raise ValueError(f"CSV, fila lógica {n}: columnas incompletas o extras")
            items.append(validar(fila, n))
        return items

def leer_txt(ruta):
    """Bloques: Pregunta:, A), B), C), D), Correcta:. Un campo por línea."""
    items, datos = [], {}
    for linea, contenido in enumerate(
            ruta.read_text(encoding="utf-8-sig").splitlines(), 1):
        texto = contenido.strip()
        if not texto:
            continue
        m = re.fullmatch(r"(pregunta|correcta)\s*:\s*(.*)", texto, re.I)
        op = re.fullmatch(r"([abcd])[.)]\s*(.*)", texto, re.I)
        if not (m or op):
            raise ValueError(f"TXT, línea {linea}: etiqueta desconocida")
        campo, valor = (m or op).groups()
        campo = campo.lower()
        if campo == "pregunta" and datos:
            items.append(validar(datos, len(items) + 1))
            datos = {}
        if not datos and campo != "pregunta":
            raise ValueError(f"TXT, línea {linea}: empieza con Pregunta:")
        if campo in datos:
            raise ValueError(f"TXT, línea {linea}: campo repetido {campo}")
        datos[campo] = valor
    if datos:
        items.append(validar(datos, len(items) + 1))
    return items

def cargar(ruta):
    lectores = {".csv": leer_csv, ".txt": leer_txt}
    ext = ruta.suffix.lower()
    if ext not in lectores:
        raise ValueError("Utiliza .csv o .txt")
    items = lectores[ext](ruta)
    if not items:
        raise ValueError("El archivo no contiene preguntas")
    return items

def jaccard(a, b):
    union = a | b
    return len(a & b) / len(union) if union else 0.0

def revisar(item):
    avisos = []
    def add(tipo, categoria, evidencia, propuesta):
        avisos.append(Aviso(tipo, categoria, evidencia, propuesta))

    p, ops, k = item.pregunta, item.opciones, item.clave
    otros = [i for i in range(4) if i != k]
    largos = [len(" ".join(o.split())) for o in ops]
    media = mean(largos[i] for i in otros)
    if (largos[k] > RATIO_LONGITUD * media
        and largos[k] > max(largos[i] for i in otros)
        and largos[k] - media >= MIN_CARACTERES):
        add("Longitud", "Pista potencial",
            f"{LETRAS[k]}: {largos[k]} caracteres; media distractores: {media:.1f}.",
            "Acorta la clave o mueve el contexto común al enunciado; "
            "da a las cuatro opciones detalle comparable.")

    for i, o in enumerate(ops):
        absolutos = ABSOLUTOS & set(palabras(o))
        if i != k and absolutos and not ABSOLUTOS & set(palabras(ops[k])):
            add("Absolutos", "Pista potencial",
                f"{LETRAS[i]}: {', '.join(sorted(absolutos))}; clave sin absolutos.",
                "Sustituye el absoluto innecesario por una alternativa plausible; "
                "conserva los absolutos que sean verdaderos por definición.")
        if COMODIN.search(o):
            add("Comodín", "Pista / claridad", f"{LETRAS[i]}: {o}",
                "Escribe una alternativa concreta e independiente; "
                "redefine la pregunta si es necesario.")
        if VAGO.search(o):
            add("Vaguedad", "Claridad", f"{LETRAS[i]}: {o}",
                "Concreta el criterio, contexto o frecuencia si es relevante.")

    eco = [raices(p) & raices(o) for o in ops]
    if eco[k] and not any(eco[i] for i in otros):
        add("Eco léxico", "Pista potencial",
            f"Solo {LETRAS[k]} comparte prefijos: {', '.join(sorted(eco[k]))}.",
            "Reformula la pista o emplea terminología técnica comparable "
            "en todas las alternativas.")

    if NEGACION.search(p):
        add("Negación", "Claridad", f"Marcador: {NEGACION.search(p).group(0)}.",
            "Formula en positivo si conserva el objetivo; si no, "
            "destaca el marcador negativo y evita dobles negaciones.")
    if VACIO.fullmatch(p.strip()):
        add("Enunciado genérico", "Claridad", p,
            "Expresa el problema completo y el criterio de respuesta "
            "en el enunciado.")
    if (len(p.split()) > MAX_PALABRAS_ENUNCIADO
        or mean(len(o.split()) for o in ops) > MAX_MEDIA_OPCIONES):
        add("Carga textual", "Claridad",
            f"Enunciado: {len(p.split())} palabras; "
            f"media alternativas: {mean(len(o.split()) for o in ops):.1f}.",
            "Elimina detalles irrelevantes y evita repetir contexto; "
            "mantén la información necesaria para resolver el caso.")

    # Coincidencia superficial: no implica equivalencia semántica.
    tokens = [set(palabras(o)) for o in ops]
    for i, j in combinations(range(4), 2):
        sim = jaccard(tokens[i], tokens[j])
        if normal(ops[i]) == normal(ops[j]):
            add("Opciones repetidas", "Integridad",
                f"{LETRAS[i]} y {LETRAS[j]} coinciden al normalizar.",
                "Comprueba si son equivalentes (mayúsculas pueden importar "
                "en código); sustituye una si duplican el significado.")
        elif min(len(tokens[i]), len(tokens[j])) >= 3 and sim >= SIMILITUD:
            add("Solapamiento léxico", "Revisión manual",
                f"{LETRAS[i]}/{LETRAS[j]}: Jaccard {sim:.2f}.",
                "Comprueba si ambas pueden ser válidas; delimita condiciones "
                "y usa alternativas mutuamente excluyentes.")

    r = [raices(o) for o in ops]
    puntuacion = [sum(jaccard(r[i], r[j]) for j in range(4) if j != i)
                  for i in range(4)]
    if (puntuacion[k] >= 0.75
        and puntuacion[k] - max(puntuacion[i] for i in otros) >= 0.20):
        add("Convergencia", "Revisión manual",
            f"Suma similitudes de {LETRAS[k]}: {puntuacion[k]:.2f}; "
            f"resto máximo: {max(puntuacion[i] for i in otros):.2f}.",
            "Evita que la clave concentre elementos compartidos "
            "por los distractores; comprueba el significado.")
    return avisos

def pistas_cruzadas(items, resultados):
    """Busca la clave completa como secuencia de tokens en otro enunciado."""
    indice = defaultdict(set)
    for it in items:
        w = palabras(it.pregunta)
        for i in range(len(w) - MIN_FRASE + 1):
            indice[tuple(w[i:i + MIN_FRASE])].add(it.numero)
    enunciados = {it.numero: palabras(it.pregunta) for it in items}
    for it in items:
        frase = palabras(it.opciones[it.clave])
        if (len(frase) < MIN_FRASE or len(raices(" ".join(frase))) < 2):
            continue
        candidatos = indice.get(tuple(frase[:MIN_FRASE]), set()) - {it.numero}
        for n in sorted(candidatos):
            w = enunciados[n]
            if any(w[i:i + len(frase)] == frase
                   for i in range(len(w) - len(frase) + 1)):
                resultados[it.numero].append(Aviso(
                    "Pista cruzada", "Revisión manual",
                    f"La clave aparece literalmente (por tokens) en enunciado {n}.",
                    "Reformula uno de los ítems o separa conceptos; "
                    "verifica si revela información realmente."))

def informe(items):
    resultados = {it.numero: revisar(it) for it in items}
    pistas_cruzadas(items, resultados)
    n = len(items)
    posiciones = Counter(it.clave for it in items)
    tipos = Counter(a.tipo for lista in resultados.values() for a in lista)
    afectados = sum(bool(lista) for lista in resultados.values())
    lines = ["AUDITORÍA DE TESTS | Revisión previa a la aplicación", "",
             f"Ítems: {n} | Con avisos: {afectados} | Avisos: {sum(tipos.values())}",
             "Los avisos son indicadores de revisión, no sesgos demostrados.",
             "No estiman la probabilidad real de que un alumno acierte.",
             "", "DISTRIBUCIÓN DE CLAVES"]
    lines += [f"{l}: {posiciones[i]} ({posiciones[i]/n:.1%})"
              for i, l in enumerate(LETRAS)]
    lines += ["Referencia uniforme: 25 % por letra, no una cuota obligatoria.",
              f"Mayor diferencia respecto al 25 %: "
              f"{100 * max(abs(posiciones[i]/n - .25) for i in range(4)):.1f} pp."]
    if n < 20:
        lines.append("Muestra corta: interpreta las frecuencias con especial cautela.")
    secuencia = "".join(LETRAS[it.clave] for it in items)
    lines += [f"Secuencia: {secuencia}"]
    inicio = 1
    for letra, grupo in groupby(secuencia):
        total = len(list(grupo))
        if total >= RACHA:
            lines.append(f"Revisar racha {letra} en ítems {inicio}-{inicio+total-1}.")
        inicio += total
    ciclos = [i+1 for i in range(n-7)
              if secuencia[i:i+4] == secuencia[i+4:i+8]
              and len(set(secuencia[i:i+4])) == 4]
    if ciclos:
        lines.append("Revisar ciclos de 4 letras repetidos desde: "
                     + ", ".join(map(str, ciclos)))
    lines += ["Las rachas pueden surgir por azar. No fuerces alternancias."
              " Reordena solo cuando el significado lo permita.", "",
              "LONGITUD: COMPROBACIÓN DESCRIPTIVA"]
    unicas = aciertos = 0
    for it in items:
        L = [len(" ".join(o.split())) for o in it.opciones]
        if L.count(max(L)) == 1:
            unicas += 1
            aciertos += L.index(max(L)) == it.clave
    if unicas:
        lines.append(f"Clave = alternativa única más larga: {aciertos}/{unicas} "
                     f"({aciertos/unicas:.1%}); empates excluidos: {n-unicas}.")
    else:
        lines.append("No hay alternativas únicas más largas.")
    lines += ["25 % es la referencia bajo elección uniforme independiente; "
              "la frecuencia observada no predice otro examen.", "",
              "RESUMEN POR TIPO"]
    lines += [f"- {tipo}: {cantidad}" for tipo, cantidad in tipos.most_common()]
    if not tipos:
        lines.append("Sin avisos automáticos por ítem.")
    lines += ["", "DETALLE POR ÍTEM"]
    for it in items:
        lines += ["", f"Ítem {it.numero}: {it.pregunta}"]
        lines += [f"  {LETRAS[i]}) {o}" + (" [CLAVE]" if i == it.clave else "")
                  for i, o in enumerate(it.opciones)]
        if not resultados[it.numero]:
            lines.append("  Sin avisos automáticos; requiere revisión docente.")
        for a in resultados[it.numero]:
            lines += [f"  - {a.tipo} [{a.categoria}]: {a.evidencia}",
                      f"    Acción: {a.propuesta}"]
    lines += ["", "REVISIÓN DOCENTE OBLIGATORIA",
              "- Valida la clave y la exactitud de todos los distractores.",
              "- Comprueba concordancia gramatical, plausibilidad, ambigüedad, "
              "solapamientos semánticos y pistas cruzadas no literales.",
              "- Respeta el orden lógico de opciones numéricas o cronológicas.",
              "- Verifica que las correcciones conservan objetivo y dificultad prevista.",
              "- Pilota el test y analiza dificultad, discriminación, distractores "
              "y fiabilidad con respuestas reales; aquí no se calculan.",
              "- Protege este informe: incluye las claves del examen."]
    return "\n".join(lines) + "\n"

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("entrada", type=Path, help="Test CSV o TXT con claves")
    parser.add_argument("-o", "--salida", type=Path, default=Path("informe.txt"))
    args = parser.parse_args()
    try:
        if args.entrada.resolve() == args.salida.resolve():
            raise ValueError("La salida no puede sobrescribir el examen")
        contenido = informe(cargar(args.entrada))
        args.salida.write_text(contenido, encoding="utf-8")
    except (OSError, UnicodeError, ValueError, csv.Error) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    print(f"Informe generado: {args.salida}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
