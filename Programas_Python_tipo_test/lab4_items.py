"""Análisis clásico de ítems a partir de una matriz de 0 y 1."""
import random
from math import exp
from statistics import mean, pstdev, pvariance


def datos_simulados(alumnos=60, seed=7):
    """Genera respuestas; el ítem 9 no discrimina y el 10 va al revés."""
    rng = random.Random(seed)
    dificultad = [-2, -1.2, -0.8, -0.4, 0, 0.3, 0.7, 1.2, 0, 0]
    pendiente = [1.3, 1.5, 1.6, 1.4, 1.8, 1.5, 1.6, 1.4, 0, -0.9]
    filas = []
    for _ in range(alumnos):
        nivel = rng.gauss(0, 1)
        filas.append([int(rng.random() < 1 / (1 + exp(-a * (nivel - b))))
                      for a, b in zip(pendiente, dificultad)])
    return filas


def correlacion(x, y):
    mx, my = mean(x), mean(y)
    cov = mean((a - mx) * (b - my) for a, b in zip(x, y))
    return cov / (pstdev(x) * pstdev(y))


def analizar(filas):
    totales = [sum(f) for f in filas]
    orden = sorted(range(len(filas)), key=lambda i: totales[i])
    g = round(0.27 * len(filas))
    bajo, alto = orden[:g], orden[-g:]
    print("ítem  dificultad  discriminación  r corregida")
    for j in range(len(filas[0])):
        col = [f[j] for f in filas]
        p = mean(col)
        d = mean(col[i] for i in alto) - mean(col[i] for i in bajo)
        resto = [t - c for t, c in zip(totales, col)]
        aviso = "  <- revisar" if d < 0.20 else ""
        print(f"{j + 1:>4} {p:>11.2f} {d:>15.2f} "
              f"{correlacion(col, resto):>12.2f}{aviso}")
    k = len(filas[0])
    pq = sum(mean(f[j] for f in filas) * (1 - mean(f[j] for f in filas))
             for j in range(k))
    kr20 = k / (k - 1) * (1 - pq / pvariance(totales))
    print(f"\nMedia {mean(totales):.2f} de {k}; KR-20 = {kr20:.2f}")
    return kr20


if __name__ == "__main__":
    filas = datos_simulados()
    analizar(filas)
    print("\nSin los ítems 9 y 10:")
    analizar([f[:8] for f in filas])
