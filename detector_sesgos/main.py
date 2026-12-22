"""Detector de sesgos para una pregunta con cuatro respuestas. Python 3.10+.

Sin argumentos pide la pregunta por teclado. También acepta un archivo TXT:
    python main.py ejemplos/pregunta_sesgada.txt -o informe.txt
"""
import argparse
import sys
from pathlib import Path

from informe import generar
from pregunta import LETRAS, crear_pregunta, leer_txt
from reglas import analizar

EJEMPLO = Path(__file__).parent / "ejemplos" / "pregunta_sesgada.txt"


def pedir_pregunta():
    print("Escribe la pregunta (o pulsa Intro para ver un ejemplo).")
    enunciado = input("Pregunta: ")
    if not enunciado.strip():
        return leer_txt(EJEMPLO)
    opciones = [input(f"{letra}) ") for letra in LETRAS]
    return crear_pregunta(enunciado, opciones, input("Correcta (A/B/C/D): "))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Detecta sesgos en una pregunta tipo test")
    parser.add_argument("archivo", nargs="?", type=Path, help="TXT con una pregunta")
    parser.add_argument("-o", "--salida", type=Path, help="guardar el informe en este archivo")
    args = parser.parse_args(argv)
    try:
        if args.archivo and args.salida and args.archivo.resolve() == args.salida.resolve():
            raise ValueError("La salida no puede sobrescribir la pregunta")
        pregunta = leer_txt(args.archivo) if args.archivo else pedir_pregunta()
        texto = generar(pregunta, analizar(pregunta))
        print("\n" + texto)
        if args.salida:
            args.salida.write_text(texto, encoding="utf-8")
            print(f"Informe guardado en {args.salida}")
    except (OSError, ValueError, EOFError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
