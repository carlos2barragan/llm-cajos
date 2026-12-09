# Tests de cajos.programador sin cargar ningún modelo: las herramientas, el permiso,
# la lectura de <tool_call> y el bucle agente con un "modelo" falso.
# Uso (desde la raíz del repo):  python -m unittest discover -s tests -t .
import re
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

from cajos.programador.agente import Agente, ImpresorEnVivo
from cajos.programador.herramientas import Herramientas, OperacionCancelada, extraer_llamadas


def silencio():
    return redirect_stdout(StringIO())


def sin_ansi(texto):
    return re.sub(r"\x1b\[[0-9;]*m", "", texto)


class TestHerramientas(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.raiz = Path(self.tmp.name)
        (self.raiz / "app.py").write_text("def suma(a, b):\n    return a - b\n", encoding="utf-8")
        self.respuestas = []
        self.h = Herramientas(self.raiz, preguntar=lambda _: self.respuestas.pop(0))

    def tearDown(self):
        self.tmp.cleanup()

    def test_leer_con_numeros_de_linea(self):
        r = self.h.read_file("app.py")
        self.assertIn("   2|     return a - b", r)
        self.assertIn("líneas 1-2 de 2", r)

    def test_no_sale_del_proyecto(self):
        r = self.h.ejecutar("read_file", {"path": "../fuera.txt"})
        self.assertIn("fuera del proyecto", r)
        r = self.h.ejecutar("write_file", {"path": str(self.raiz.parent / "x.txt"), "content": "hola"})
        self.assertIn("fuera del proyecto", r)
        self.assertFalse((self.raiz.parent / "x.txt").exists())

    def test_editar_con_permiso(self):
        self.respuestas = ["s"]
        with silencio():
            r = self.h.edit_file("app.py", "return a - b", "return a + b")
        self.assertEqual(r, "Editado app.py (+1 agregadas, -1 eliminadas).")
        self.assertIn("return a + b", (self.raiz / "app.py").read_text(encoding="utf-8"))

    def test_editar_rechazado_no_toca_el_archivo(self):
        self.respuestas = ["n"]
        with silencio(), self.assertRaises(OperacionCancelada):
            self.h.edit_file("app.py", "return a - b", "return a + b")
        self.assertIn("return a - b", (self.raiz / "app.py").read_text(encoding="utf-8"))

    def test_editar_texto_inexistente_o_repetido(self):
        self.assertIn("no aparece", self.h.edit_file("app.py", "nada", "x"))
        (self.raiz / "b.py").write_text("x = 1\nx = 1\n", encoding="utf-8")
        self.assertIn("aparece 2 veces", self.h.edit_file("b.py", "x = 1", "x = 2"))

    def test_todo_aprueba_el_resto_de_la_sesion(self):
        self.respuestas = ["t"]
        with silencio():
            self.h.write_file("nuevo.py", "print(1)\n")
            self.h.write_file("otro.py", "print(2)\n")   # ya no pregunta: la lista está vacía
        self.assertTrue((self.raiz / "otro.py").exists())

    def test_comando_con_y_sin_permiso(self):
        self.respuestas = ["n", "s"]
        with silencio():
            with self.assertRaises(OperacionCancelada):
                self.h.run_command("echo hola")
            r = self.h.run_command("echo hola")
        self.assertIn("ÉXITO (código 0", r)
        self.assertIn("hola", r)

    def test_buscar_y_listar(self):
        self.assertIn("app.py:2:", self.h.search("return"))
        (self.raiz / "__pycache__").mkdir()
        self.assertRegex(self.h.list_dir("."), r"^app\.py  \(\d+ bytes\)$")   # __pycache__ no aparece

    def test_herramienta_desconocida_o_argumentos_malos(self):
        self.assertIn("no existe la herramienta", self.h.ejecutar("borrar_todo", {}))
        self.assertIn("argumentos", self.h.ejecutar("read_file", {"ruta": "app.py"}))


class TestLlamadas(unittest.TestCase):
    def test_extraer_llamada(self):
        texto = 'Voy a mirar.\n<tool_call>\n{"name": "read_file", "arguments": {"path": "a.py"}}\n</tool_call>'
        limpio, llamadas = extraer_llamadas(texto)
        self.assertEqual(limpio, "Voy a mirar.")
        self.assertEqual(llamadas, [{"name": "read_file", "arguments": {"path": "a.py"}}])

    def test_sin_cierre_argumentos_en_texto_y_basura(self):
        _, ll = extraer_llamadas('<tool_call>{"name": "list_dir", "arguments": "{\\"path\\": \\".\\"}"}} extra')
        self.assertEqual(ll, [{"name": "list_dir", "arguments": {"path": "."}}])

    def test_llamada_suelta_en_bloque_de_codigo(self):
        texto = ('Paso 1:\n```python\n{"name": "read_file", "arguments": {"path": "app.py"}}\n```\n'
                 'Paso 2:\n```python\n{"name": "edit_file", "arguments": {}}\n```')
        limpio, ll = extraer_llamadas(texto)
        self.assertEqual(limpio, "Paso 1:")
        self.assertEqual(ll, [{"name": "read_file", "arguments": {"path": "app.py"}}])   # solo la primera

    def test_json_que_no_es_herramienta_no_cuenta(self):
        texto = 'Tu config:\n```json\n{"name": "mi-app", "version": "1.0"}\n```'
        self.assertEqual(extraer_llamadas(texto), (texto, []))

    def test_json_roto(self):
        _, ll = extraer_llamadas("<tool_call>{nombre: mal}</tool_call>")
        self.assertEqual(ll[0]["name"], "_invalida")

    def test_impresor_esconde_la_llamada_aunque_llegue_partida(self):
        salida = StringIO()
        with redirect_stdout(salida):
            imp = ImpresorEnVivo()
            for trozo in ["Hola, ", "voy <tool", "_call>{\"name\"", ": 1}</tool_call>"]:
                imp(trozo)
            imp.terminar()
        self.assertEqual(sin_ansi(salida.getvalue()), "  ● Hola, voy")

    def test_impresor_esconde_la_llamada_en_bloque_json(self):
        salida = StringIO()
        with redirect_stdout(salida):
            imp = ImpresorEnVivo()
            for trozo in ["Lo leo.\n``", "`json\n{\n  \"na", "me\": \"read_file\", \"arguments\": {}}\n```"]:
                imp(trozo)
            imp.terminar()
        self.assertEqual(sin_ansi(salida.getvalue()), "  ● Lo leo.")

    def test_impresor_muestra_json_normal_y_texto_largo(self):
        salida = StringIO()
        texto = "Ejemplo:\n```json\n{\"name\": \"mi-app\"}\n```\n" + "x" * 200
        with redirect_stdout(salida):
            imp = ImpresorEnVivo()
            for i in range(0, len(texto), 7):
                imp(texto[i:i + 7])
            imp.terminar()
        self.assertEqual(sin_ansi(salida.getvalue()), "  ● " + texto + "\n")


class TestAgente(unittest.TestCase):
    def test_bucle_usa_la_herramienta_y_contesta(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "app.py").write_text("print('hola')\n", encoding="utf-8")
            guion = iter([
                ['<tool_call>{"name": "read_file", "arguments": {"path": "app.py"}}</tool_call>'],
                ["app.py imprime hola."],
            ])
            vistos = []

            def generar(mensajes):
                vistos.append(list(mensajes))
                return next(guion)

            agente = Agente(generar, Herramientas(tmp))
            with silencio():
                respuesta = agente.turno("¿qué hace app.py?")
        self.assertEqual(respuesta, "app.py imprime hola.")
        self.assertEqual(vistos[1][-1]["role"], "tool")
        self.assertIn("print('hola')", vistos[1][-1]["content"])
        self.assertIn("app.py", agente.mensajes[0]["content"])   # el listado va en el prompt de sistema


if __name__ == "__main__":
    unittest.main()
