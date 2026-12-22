"""Simula exámenes de cuatro opciones con distintos perfiles."""
import random
from statistics import mean, pstdev


def examen(n, sabe, descarta, fallo, rng):
    """Devuelve la nota sobre 10 de un examen simulado.

    sabe:     proporción de preguntas que se conocen
    descarta: opciones descartadas con acierto en las demás
    """
    puntos = 0.0
    for _ in range(n):
        if rng.random() < sabe or rng.random() < 1 / (4 - descarta):
            puntos += 1
        else:
            puntos -= fallo
    return 10 * puntos / n


def resumen(nombre, sabe, descarta, n=40, fallo=1/3, veces=20_000):
    rng = random.Random(2026)
    notas = [examen(n, sabe, descarta, fallo, rng) for _ in range(veces)]
    aprueba = sum(x >= 5 - 1e-9 for x in notas) / veces
    print(f"{nombre:<34} {mean(notas):>5.2f} {pstdev(notas):>5.2f} "
          f"{aprueba:>8.2%}")


if __name__ == "__main__":
    print(f"{'Perfil':<34} {'media':>5} {'desv.':>5} {'aprueba':>8}")
    resumen("Nada, azar puro", 0.0, 0)
    resumen("Nada, descarta 1 siempre", 0.0, 1)
    resumen("Nada, descarta 2 siempre", 0.0, 2)
    resumen("Sabe 40 %, resto al azar", 0.4, 0)
    resumen("Sabe 40 %, descarta 1 en el resto", 0.4, 1)
    resumen("Sabe 60 %, resto al azar", 0.6, 0)
    resumen("Sabe 60 %, descarta 1 en el resto", 0.6, 1)
