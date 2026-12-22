"""Valor esperado de responder una pregunta con penalización."""
from fractions import Fraction as F


def valor_esperado(p, acierto=F(1), fallo=F(1, 3)):
    """Puntos medios al responder con probabilidad p de acertar."""
    return p * acierto - (1 - p) * fallo


def umbral(acierto=F(1), fallo=F(1, 3)):
    """Probabilidad de acierto a partir de la cual compensa responder."""
    return fallo / (acierto + fallo)


if __name__ == "__main__":
    for fallo in (F(0), F(1, 4), F(1, 3), F(1, 2), F(1)):
        print(f"\nFallo resta {fallo} -> umbral {float(umbral(fallo=fallo)):.1%}")
        for descartadas in range(3):
            p = F(1, 4 - descartadas)
            ve = valor_esperado(p, fallo=fallo)
            decision = ("responder" if ve > 0
                        else "indiferente" if ve == 0 else "en blanco")
            print(f"  descarto {descartadas}: p={float(p):.3f} "
                  f"VE={float(ve):+.3f}  {decision}")
