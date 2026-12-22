"""Probabilidad de aprobar un test respondiendo al azar."""
from math import ceil, comb


def prob_minimo(n, k, p):
    """P(X >= k) cuando X sigue una binomial B(n, p)."""
    return sum(comb(n, i) * p**i * (1 - p)**(n - i)
               for i in range(k, n + 1))


def tabla(p=0.25, corte=0.5):
    print(f"{'n':>4} {'mínimo':>7} {'probabilidad':>13} {'1 de cada':>12}")
    for n in (10, 20, 30, 40, 50, 100):
        k = ceil(n * corte)
        prob = prob_minimo(n, k, p)
        print(f"{n:>4} {k:>7} {prob:>13.6%} {1 / prob:>12.0f}")


if __name__ == "__main__":
    print("Cuatro opciones, sin penalización, corte del 50 %")
    tabla()
