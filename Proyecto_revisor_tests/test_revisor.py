"""Pruebas reproducibles: python -m unittest -v test_revisor.py."""
import tempfile
import unittest
from pathlib import Path
from revisor_test import Item, cargar, informe, revisar

HERE = Path(__file__).parent

class RevisorTests(unittest.TestCase):
    def test_formatos_equivalentes(self):
        a = cargar(HERE / "ejemplo_test.txt")
        b = cargar(HERE / "ejemplo_test.csv")
        self.assertEqual(a, b)
        self.assertEqual(informe(a), informe(b))

    def test_resultado_caso(self):
        self.assertIn("Ítems: 5 | Con avisos: 4 | Avisos: 11",
                      informe(cargar(HERE / "ejemplo_test.txt")))
        self.assertIn("Ítems: 5 | Con avisos: 1 | Avisos: 1",
                      informe(cargar(HERE / "ejemplo_revisado.txt")))

    def test_pistas(self):
        it = Item(1, "¿Qué algoritmo calcula una huella digital?",
                  ("Nunca", "Algoritmo criptográfico que genera huellas de longitud fija",
                   "Otra cosa", "Todas las anteriores"), 1)
        tipos = {a.tipo for a in revisar(it)}
        self.assertTrue({"Longitud", "Absolutos", "Comodín",
                         "Eco léxico"} <= tipos)

    def test_repetidas(self):
        it = Item(1, "¿Qué opción?", ("Hola", "hola", "Adiós", "Gracias"), 0)
        self.assertIn("Opciones repetidas", {a.tipo for a in revisar(it)})

    def test_solapamiento_y_convergencia(self):
        it = Item(1, "¿Qué opción?",
                  ("copia datos archivos remotos", "copia datos archivos",
                   "copia datos remotos", "datos archivos remotos"), 0)
        tipos = {a.tipo for a in revisar(it)}
        self.assertIn("Solapamiento léxico", tipos)
        self.assertIn("Convergencia", tipos)

    def test_vaguedad_y_carga(self):
        it = Item(1, "¿" + "contexto " * 71 + "?",
                  ("frecuentemente", "no", "sí", "tal vez"), 2)
        tipos = {a.tipo for a in revisar(it)}
        self.assertIn("Vaguedad", tipos)
        self.assertIn("Carga textual", tipos)

    def test_cruzada(self):
        a = Item(1, "¿Qué se utiliza?", ("Firma digital con clave privada",
                 "A", "B", "C"), 0)
        b = Item(2, "¿La firma digital con clave privada requiere qué?",
                 ("A", "B", "C", "D"), 1)
        self.assertIn("Pista cruzada", informe([a, b]))

    def test_patrones(self):
        items = [Item(i+1, "¿Qué?", ("a", "b", "c", "d"), k)
                 for i,k in enumerate([0,0,0,0,0,1,2,3,0,1,2,3])]
        dato = informe(items)
        self.assertIn("Revisar racha A", dato)
        self.assertIn("Revisar ciclos", dato)

    def test_clave_invalida_y_campo_ausente(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/"mal.txt"
            p.write_text("Pregunta: X\nA) a\nB) b\nC) c\nD) d\nCorrecta: E",
                         encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "correcta"):
                cargar(p)
            p.write_text("Pregunta: X\nA) a\nB) b\nCorrecta: A", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "faltan"):
                cargar(p)

    def test_csv_comillas_bom_multilinea(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/"test.csv"
            p.write_text('pregunta,a,b,c,d,correcta\n"¿Uno, dos?","a\nb",c,d,e,A\n',
                         encoding="utf-8-sig")
            self.assertEqual(cargar(p)[0].opciones[0], "a\nb")

    def test_csv_columnas_extra(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/"test.csv"
            p.write_text("pregunta;a;b;c;d;correcta\nX;a;b;c;d;A;extra",
                         encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "extras"):
                cargar(p)

    def test_vacio(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/"test.txt"
            p.touch()
            with self.assertRaisesRegex(ValueError, "no contiene"):
                cargar(p)

if __name__ == "__main__":
    unittest.main()
