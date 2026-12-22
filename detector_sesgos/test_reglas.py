"""Pruebas: python -m unittest -v"""
import tempfile
import unittest
from pathlib import Path

from main import main
from pregunta import crear_pregunta, leer_txt
from reglas import analizar

EJEMPLOS = Path(__file__).parent / "ejemplos"


def detectadas(enunciado, opciones, letra):
    return {h.regla.nombre for h in analizar(crear_pregunta(enunciado, opciones, letra))}


class PruebasReglas(unittest.TestCase):
    def comprobar(self, nombre, mala, buena):
        """La regla debe saltar con la pregunta mala y callar con la buena."""
        self.assertIn(nombre, detectadas(*mala))
        self.assertNotIn(nombre, detectadas(*buena))

    BASE = ("¿Qué técnica autentica un mensaje?",
            ("Compresión", "HMAC", "Codificación", "Indexación"), "B")

    def test_ejemplos(self):
        nombres = {h.regla.nombre for h in analizar(leer_txt(EJEMPLOS / "pregunta_sesgada.txt"))}
        self.assertEqual(nombres, {"Longitud de la clave", "Términos absolutos", "Respuesta comodín"})
        self.assertEqual(analizar(leer_txt(EJEMPLOS / "pregunta_revisada.txt")), [])

    def test_longitud(self):
        larga = ("¿Qué?", ("uno", "una explicación larguísima y detallada", "dos", "tres"), "B")
        self.comprobar("Longitud de la clave", larga, self.BASE)
        corta = ("¿Qué?", ("explicación bastante larga", "sí", "descripción bastante larga",
                           "definición bastante larga"), "B")
        self.assertIn("Longitud de la clave", detectadas(*corta))

    def test_absolutos(self):
        ops = ("Nunca falla", "Falla con carga alta", "Falla al arrancar", "Falla al cerrar")
        self.comprobar("Términos absolutos", ("¿Qué?", ops, "B"), ("¿Qué?", ops, "A"))

    def test_comodin(self):
        for texto in ("Todas las anteriores", "Ninguna de las anteriores", "A y B son correctas"):
            self.comprobar("Respuesta comodín", ("¿Qué?", ("x", "y", "z", texto), "A"), self.BASE)
        self.assertNotIn("Términos absolutos",
                         detectadas("¿Qué?", ("x", "y", "z", "Todas las anteriores"), "A"))

    def test_eco(self):
        ops = ("git clone", "git commit", "git fetch", "git status")
        self.comprobar("Eco léxico", ("¿Qué comando crea un commit?", ops, "B"),
                       ("¿Qué comando guarda los cambios?", ops, "B"))

    def test_concordancia(self):
        ops = ("índice", "tabla", "vista", "consulta")
        self.comprobar("Concordancia gramatical",
                       ("Para acelerar búsquedas se crea un", ops, "A"),
                       ("¿Qué acelera las búsquedas?", ops, "A"))
        self.assertNotIn("Concordancia gramatical", detectadas(
            "Windows es un", ("sistema operativo", "programa", "virus", "agua"), "A"))

    def test_formato(self):
        self.comprobar("Formato distinto",
                       ("¿Qué?", ("Uno", "Dos (2)", "Tres", "Cuatro"), "B"), self.BASE)

    def test_convergencia(self):
        ops = ("copia datos archivos remotos", "copia datos archivos",
               "copia datos remotos", "datos archivos remotos")
        self.comprobar("Convergencia", ("¿Qué?", ops, "A"), self.BASE)

    def test_claridad(self):
        self.comprobar("Enunciado negativo", ("¿Cuál NO es?", self.BASE[1], "B"), self.BASE)
        for texto in ("¿Cuál de las siguientes es correcta?",
                      "¿Cuál de las siguientes afirmaciones es verdadera?"):
            self.comprobar("Enunciado genérico", (texto, self.BASE[1], "B"), self.BASE)
        self.comprobar("Expresiones vagas",
                       ("¿Qué?", ("Falla a veces", "b", "c", "d"), "B"), self.BASE)
        self.comprobar("Carga textual", ("palabra " * 71, self.BASE[1], "B"), self.BASE)

    def test_solapadas(self):
        self.comprobar("Respuestas solapadas", ("¿Qué?", ("Hola", "hola", "x", "y"), "A"), self.BASE)
        # Dos cifras distintas son respuestas distintas.
        self.assertNotIn("Respuestas solapadas", detectadas(
            "¿Qué?", ("más de 18 años", "más de 21 años", "x", "y"), "A"))

    def test_entradas_invalidas(self):
        for datos in (("", ("a", "b", "c", "d"), "A"), ("¿?", ("a", "", "c", "d"), "A"),
                      ("¿?", ("a", "b", "c", "d"), "E"), ("¿?", ("a", "b", "c", "d"), "AB")):
            with self.assertRaises(ValueError):
                crear_pregunta(*datos)

    def test_dos_preguntas_en_un_archivo(self):
        with tempfile.TemporaryDirectory() as d:
            ruta = Path(d) / "dos.txt"
            bloque = (EJEMPLOS / "pregunta_revisada.txt").read_text(encoding="utf-8")
            ruta.write_text(bloque * 2, encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "una sola pregunta"):
                leer_txt(ruta)

    def test_no_sobrescribe_la_entrada(self):
        ruta = str(EJEMPLOS / "pregunta_revisada.txt")
        self.assertEqual(main([ruta, "-o", ruta]), 2)


if __name__ == "__main__":
    unittest.main()
