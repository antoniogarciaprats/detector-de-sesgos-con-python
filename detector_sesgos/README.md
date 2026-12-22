# Detector de sesgos en una pregunta tipo test

Analiza una pregunta con cuatro respuestas y avisa de las pistas de redacción que
permiten acertarla sin saber, o que la hacen confusa. Python 3.10+, sin instalar nada.

## Ponerlo en marcha en PyCharm

1. Descomprime el ZIP y usa **File > Open** sobre la carpeta `detector_sesgos`.
2. Elige un intérprete 3.10 o superior en **Settings > Project > Python Interpreter**.
3. Abre `main.py` y pulsa el triángulo verde. Escribe tu pregunta en la consola,
   o pulsa Intro para ver el ejemplo.
4. Para leer un archivo, en **Run > Edit Configurations** añade como parámetros:
   `ejemplos/pregunta_sesgada.txt -o informe.txt`
5. Pruebas: abre `test_reglas.py` y pulsa el triángulo verde.

## Formato del archivo

    Pregunta: ¿Qué técnica autentica un mensaje?
    A) Compresión
    B) HMAC
    C) Codificación
    D) Indexación
    Correcta: B

## Archivos

| Archivo | Función |
|---|---|
| `main.py` | Pide o lee la pregunta y muestra el informe |
| `pregunta.py` | Clase `Pregunta`, validación y lectura del TXT |
| `texto.py` | Normalizar, extraer palabras y raíces, medir parecido |
| `reglas.py` | Doce reglas, umbrales y significado de cada sesgo |
| `informe.py` | Redacta el informe |
| `test_reglas.py` | Pruebas automáticas |

## Añadir una regla

Escribe en `reglas.py` una función que reciba una `Pregunta` y devuelva una lista de
evidencias (vacía si no hay nada). Después añade una `Regla(...)` a la lista `REGLAS`.

## Límites

- Los umbrales son orientativos, no están validados científicamente.
- No sabe si la respuesta marcada es cierta ni si los distractores son creíbles.
- La concordancia gramatical se estima por la terminación de la primera palabra.
- Con una sola pregunta no se pueden estudiar las posiciones de las claves, las rachas
  ni las pistas entre preguntas. Para eso sirve `revisor_test.py`.
