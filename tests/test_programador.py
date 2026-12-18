# Tests de cajos.programador sin cargar ningún modelo: las herramientas, el permiso,
# la lectura de <tool_call> y el bucle agente con un "modelo" falso.
# Uso (desde la raíz del repo):  python -m unittest discover -s tests -t .
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import unittest
from contextlib import redirect_stdout
from io import StringIO
from unittest import mock
from pathlib import Path

from cajos.programador.agente import (
    CIERRE_REVISION, MAX_INSPECCION_REVISION, MIN_INSPECCION, Agente, ImpresorEnVivo, enriquecer_orden,
)
from cajos.programador.arranque import elegir_instalado
from cajos.programador.cli import atender_extension
from cajos.programador.habilidades import cargar_habilidades, guia_de_comando
from cajos.programador.herramientas import Herramientas, OperacionCancelada, es_configuracion, extraer_llamadas
from cajos.programador.proveedores import ErrorProveedor, ProveedorOpenAI
from cajos.programador.vision_proyecto import detectar_pruebas
from scripts.evaluar_agente import HerramientasDePrueba
from scripts.observar_agente import copiar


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


class TestArranqueSinPreguntas(unittest.TestCase):
    """`cajos` solo pregunta si confías en una carpeta NUEVA; el resto se recuerda."""

    def setUp(self):
        from unittest import mock
        self.tmp = tempfile.TemporaryDirectory()
        self.ui = Path(self.tmp.name, "ui.json")
        self.proyecto = Path(self.tmp.name, "proyecto")
        self.proyecto.mkdir()
        self.preguntas = []
        self.parches = [
            mock.patch("cajos.programador.interfaz.ARCHIVO_UI", self.ui),
            mock.patch("cajos.programador.interfaz.mostrar_sapito_pantano", lambda: None),
            mock.patch("cajos.programador.interfaz.elegir_opcion",
                       lambda pregunta, opciones: self.preguntas.append(pregunta) or 0),
        ]
        for p in self.parches:
            p.start()

    def tearDown(self):
        for p in self.parches:
            p.stop()
        self.tmp.cleanup()

    def test_carpeta_nueva_pregunta_una_vez_y_luego_la_recuerda(self):
        from cajos.programador.interfaz import confirmar_pantano_y_tema
        with silencio():
            confirmar_pantano_y_tema(self.proyecto)
            confirmar_pantano_y_tema(self.proyecto)
        self.assertEqual(self.preguntas, ["¿Es este un proyecto de confiar?"])   # una sola pregunta, y ninguna de tema

    def test_el_tema_guardado_se_aplica_sin_preguntar(self):
        from cajos.programador.interfaz import T, TEMAS, confirmar_pantano_y_tema, recordar_tema
        with silencio():
            recordar_tema("violeta")
            T.clear()
            T.update(TEMAS["oscuro"])
            confirmar_pantano_y_tema(self.proyecto)
        self.assertEqual(T["primario"], TEMAS["violeta"]["primario"])
        recordar_tema("oscuro")


class TestRevisionDeProyecto(unittest.TestCase):
    def test_project_overview_describe_el_proyecto(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp)
            (raiz / "app.py").write_text("def a():\n    return 1  # TODO: simplificar\n", encoding="utf-8")
            (raiz / "roto.py").write_text("def f(:\n", encoding="utf-8")
            (raiz / "tests").mkdir()
            (raiz / "tests" / "test_app.py").write_text("import unittest\n", encoding="utf-8")
            (raiz / ".env").write_text("CLAVE=1\n", encoding="utf-8")
            with silencio():
                r = Herramientas(raiz).project_overview()
        self.assertIn("Python (3 archivos)", r)
        self.assertIn("python -m unittest discover -s tests", r)
        self.assertIn("roto.py:1", r)                      # error de sintaxis localizado
        self.assertIn("app.py:2 TODO", r)                  # deuda anotada con su línea
        self.assertIn("ARCHIVOS SENSIBLES: .env", r)       # solo el nombre, nunca el contenido
        self.assertNotIn("CLAVE=1", r)

    def test_project_overview_ejecuta_las_pruebas_y_encuentra_problemas(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp)
            (raiz / "tests").mkdir()
            (raiz / "tests" / "test_ok.py").write_text(
                "import unittest\nclass T(unittest.TestCase):\n    def test_a(self):\n        self.assertTrue(True)\n",
                encoding="utf-8")
            (raiz / "mala.py").write_text(
                "import subprocess\n"
                "def f(x, lista=[]):\n"
                "    try:\n        subprocess.run(x, shell=True)\n    except:\n        pass\n"
                "RUTA = 'C:\\\\Users\\\\yo\\\\datos'\n", encoding="utf-8")
            with silencio():
                r = Herramientas(raiz).project_overview()
        self.assertIn("RESULTADO DE LAS PRUEBAS: OK · Ran 1 test", r)
        self.assertIn("mala.py:4 subprocess con shell=True", r)
        self.assertIn("mala.py:5 'except:' sin tipo", r)
        self.assertIn("mala.py:2 f(): argumento por defecto mutable", r)
        self.assertIn("mala.py:7 ruta absoluta fija", r)

    def test_project_overview_no_ejecuta_comandos_que_no_son_de_pruebas(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp)
            (raiz / ".cajos.json").write_text('{"verificar": "echo hola > marca.txt"}', encoding="utf-8")
            with silencio():
                r = Herramientas(raiz).project_overview()
            self.assertNotIn("RESULTADO DE LAS PRUEBAS", r)
            self.assertFalse((raiz / "marca.txt").exists())

    def test_revisar_el_proyecto_pide_inspeccion_real(self):
        orden = enriquecer_orden("revisa el proyecto")
        self.assertIn("project_overview", orden)
        self.assertIn("No edites nada", orden)
        self.assertNotIn("máximo de 5 puntos", orden)
        self.assertIn("project_overview", enriquecer_orden("Analiza todo el código por favor"))
        self.assertIn("MEJORA", enriquecer_orden("mejora el proyecto"))

    def test_revisar_un_archivo_no_activa_la_guia_de_proyecto(self):
        self.assertNotIn("project_overview", enriquecer_orden("revisa app.py"))
        self.assertEqual(enriquecer_orden("hola"), "hola")

    def test_elegir_modelo_instalado(self):
        self.assertEqual(elegir_instalado(["qwen3.5:4b", "cajos-coder:latest", "qwen3.5:9b"]), "cajos-coder:latest")
        self.assertIsNone(elegir_instalado(["llama3:8b", "nomic-embed-text"]))   # familia desconocida: no se adivina
        self.assertIsNone(elegir_instalado([]))

    def test_el_limite_de_tiempo_mata_el_arbol_de_procesos_sin_colgarse(self):
        import sys
        import time
        from cajos.programador.herramientas import ejecutar_con_limite
        import subprocess
        inicio = time.time()
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(subprocess.TimeoutExpired):
                ejecutar_con_limite(f'"{sys.executable}" -c "import time; time.sleep(60)"', tmp, 1)
        self.assertLess(time.time() - inicio, 15)

    def test_project_overview_con_pruebas_que_se_cuelgan_no_se_bloquea(self):
        from unittest import mock
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp)
            (raiz / "tests").mkdir()
            (raiz / "tests" / "test_lenta.py").write_text(
                "import time, unittest\nclass T(unittest.TestCase):\n    def test_a(self):\n        time.sleep(60)\n",
                encoding="utf-8")
            with mock.patch("cajos.programador.herramientas.TIMEOUT_PRUEBAS_OVERVIEW", 2), silencio():
                r = Herramientas(raiz).project_overview()
        self.assertIn("no terminaron en 2s", r)

    def test_archivos_sensibles_se_comprueban_con_git_no_solo_con_env(self):
        import subprocess
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp)
            subprocess.run(["git", "init", "-q"], cwd=raiz, check=True)
            (raiz / ".env").write_text("A=1\n", encoding="utf-8")            # sin ignorar
            (raiz / "server.key").write_text("k\n", encoding="utf-8")        # ignorado por un patrón que NO es .env
            (raiz / "credentials.json").write_text("{}\n", encoding="utf-8")  # ya versionado
            (raiz / ".gitignore").write_text("*.key\n", encoding="utf-8")
            subprocess.run(["git", "add", "-f", "credentials.json"], cwd=raiz, check=True)
            with silencio():
                r = Herramientas(raiz).project_overview()
        self.assertIn("YA ESTÁN EN GIT (en el historial)!: credentials.json", r)
        self.assertIn("git NO los ignora (se subirían con el próximo add): .env", r)
        self.assertNotIn("server.key,", r.split("git NO los ignora")[1].split("\n")[0] + ",")   # el .key sí está protegido

    def test_una_respuesta_retenida_no_se_pierde_al_interrumpir(self):
        def generar(mensajes):
            yield "Resumen parcial de la revisión"
            raise KeyboardInterrupt

        with tempfile.TemporaryDirectory() as tmp:
            agente = Agente(generar, Herramientas(tmp))
            salida = StringIO()
            with redirect_stdout(salida):
                agente.turno("revisa el proyecto")
        self.assertIn("Resumen parcial de la revisión", sin_ansi(salida.getvalue()))
        self.assertIn("(interrumpido)", salida.getvalue())

    def test_no_opina_sin_inspeccionar_y_luego_contesta(self):
        with tempfile.TemporaryDirectory() as tmp:
            lecturas = []
            for i in range(MIN_INSPECCION):   # archivos distintos: repetir la misma llamada lo corta el agente
                Path(tmp, f"m{i}.py").write_text("print('hola')\n", encoding="utf-8")
                lecturas.append(['<tool_call>{"name": "read_file", "arguments": {"path": "m%d.py"}}</tool_call>' % i])
            guion = iter([["Todo bien, es un proyecto en Python."]] + lecturas
                         + [["Hallazgo importante: app.py:1 no tiene pruebas."]])
            vistos = []

            def generar(mensajes):
                vistos.append(list(mensajes))
                return next(guion)

            agente = Agente(generar, Herramientas(tmp))
            with silencio():
                respuesta = agente.turno("revisa el proyecto")
        self.assertEqual(respuesta, "Hallazgo importante: app.py:1 no tiene pruebas.")
        self.assertIn("Todavía no has inspeccionado", vistos[1][-1]["content"])   # primera opinión rechazada

    def test_la_revision_se_cierra_antes_de_agotar_el_contexto(self):
        with tempfile.TemporaryDirectory() as tmp:
            lecturas = []
            for i in range(MAX_INSPECCION_REVISION):
                Path(tmp, f"m{i}.py").write_text("print('hola')\n", encoding="utf-8")
                lecturas.append(['<tool_call>{"name": "read_file", "arguments": {"path": "m%d.py"}}</tool_call>' % i])
            guion = iter(lecturas + [["Informe final."]])
            vistos = []

            def generar(mensajes):
                vistos.append(list(mensajes))
                return next(guion)

            agente = Agente(generar, Herramientas(tmp))
            with silencio():
                respuesta = agente.turno("revisa el proyecto")
        self.assertEqual(respuesta, "Informe final.")
        self.assertEqual(vistos[-1][-1]["content"], CIERRE_REVISION)   # se le ordena escribir el informe ya

    def test_la_compactacion_respeta_el_resumen_del_proyecto(self):
        with tempfile.TemporaryDirectory() as tmp:
            agente = Agente(lambda m: iter([""]), Herramientas(tmp), limite_contexto=2000)
            resumen = "PROYECTO: demo\n" + "dato importante. " * 200
            agente.mensajes.append({"role": "tool", "tool_call_id": "1", "content": resumen})
            agente.mensajes.append({"role": "tool", "tool_call_id": "2", "content": "x" * 3000})
            for _ in range(10):
                agente.mensajes.append({"role": "assistant", "content": "ok"})
            agente._compactar_memoria()
        self.assertEqual(agente.mensajes[1]["content"], resumen)
        self.assertIn("compactado", agente.mensajes[2]["content"])

    def test_respuesta_vacia_se_reintenta(self):
        with tempfile.TemporaryDirectory() as tmp:
            guion = iter([[""], ["Aquí está el resultado."]])
            agente = Agente(lambda m: next(guion), Herramientas(tmp))
            with silencio():
                respuesta = agente.turno("¿qué hay en esta carpeta?")
        self.assertEqual(respuesta, "Aquí está el resultado.")


class TestSeguridad(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.raiz = Path(self.tmp.name, "repo")
        self.raiz.mkdir()
        self.preguntas = []
        self.respuesta = "n"
        self.h = Herramientas(self.raiz, preguntar=lambda p: self.preguntas.append(p) or self.respuesta)

    def tearDown(self):
        self.tmp.cleanup()

    def _git(self, *args, cwd=None):
        return subprocess.run(["git", *args], cwd=cwd or self.raiz, capture_output=True, text=True, check=True).stdout

    def _repo_con_remoto(self):
        remoto = Path(self.tmp.name, "remoto.git")
        self._git("init", "-q", "--bare", str(remoto))
        self._git("init", "-q")
        self._git("config", "user.email", "t@t")
        self._git("config", "user.name", "t")
        (self.raiz / "credentials.json").write_text("{}\n", encoding="utf-8")
        self._git("add", "-A")
        self._git("commit", "-qm", "base")
        self._git("remote", "add", "origin", str(remoto))

    def test_git_sync_no_borra_del_repo_un_sensible_ya_versionado(self):
        self._repo_con_remoto()
        (self.raiz / "credentials.json").write_text('{"a": 1}\n', encoding="utf-8")
        (self.raiz / ".env").write_text("A=1\n", encoding="utf-8")
        (self.raiz / "app.py").write_text("x = 1\n", encoding="utf-8")
        self.respuesta = "s"
        with silencio():
            r = self.h.git_sync("feat: app")
        self.assertIn("COMMIT_Y_PUSH_OK", r)
        self.assertEqual(self._git("ls-files").split(), ["app.py", "credentials.json"])
        self.assertEqual(self._git("show", "HEAD:credentials.json"), "{}\n")
        self.assertTrue((self.raiz / ".env").exists())

    def test_git_sync_pregunta_aunque_la_sesion_este_aprobada(self):
        self._repo_con_remoto()
        (self.raiz / "app.py").write_text("x = 1\n", encoding="utf-8")
        self.h.aprobar_todo = True
        with silencio(), self.assertRaises(OperacionCancelada):
            self.h.git_sync("feat: app")
        self.assertEqual(len(self.preguntas), 1)
        self.assertEqual(self._git("log", "--format=%s").split(), ["base"])

    def test_comandos_que_cambian_cosas_piden_permiso(self):
        for comando in ("git status & echo x > a.txt", "python -m pytest & echo x", "git branch -D rama",
                        "git diff --output=a.txt", "git log --output a.txt", "git status\necho x"):
            with self.subTest(comando=comando), silencio(), self.assertRaises(OperacionCancelada):
                self.h.run_command(comando)
        with silencio():
            for comando in ("git status", "git branch -vv", "git diff --stat && git log -1"):
                self.h.run_command(comando)
        self.assertEqual(len(self.preguntas), 6)

    def test_la_configuracion_de_cajos_pregunta_siempre(self):
        self.h.aprobar_todo = True
        self.assertTrue(es_configuracion(".cajos.json::$DATA"))
        for ruta in (".cajos.json", "CAJOS.md", ".cajos/skills/x/SKILL.md", ".git/hooks/pre-commit"):
            with self.subTest(ruta=ruta), silencio(), self.assertRaises(OperacionCancelada):
                self.h.write_file(ruta, "x\n")
            self.assertFalse((self.raiz / ruta).exists())
        (self.raiz / "a.txt").write_text("x\n", encoding="utf-8")
        for metodo in (self.h.copy_file, self.h.move_file):
            with silencio(), self.assertRaises(OperacionCancelada):
                metodo("a.txt", ".cajos.json")
        with silencio():
            self.h.write_file("normal.txt", "x\n")   # el resto sigue aprobado
        self.assertEqual(len(self.preguntas), 6)

    def test_copias_de_seguridad_no_se_pisan(self):
        from unittest import mock
        (self.raiz / "a.txt").write_text("1\n", encoding="utf-8")
        self.respuesta = "t"
        reloj = mock.patch("cajos.programador.herramientas.datetime")
        with silencio(), reloj as parado:
            parado.now.return_value.strftime.return_value = "20260101_000000_000000"
            self.h.write_file("a.txt", "2\n")
            self.h.write_file("a.txt", "3\n")
        copias = sorted(p.read_text(encoding="utf-8") for p in (self.raiz / ".cajos_backups").iterdir())
        self.assertEqual(copias, ["1\n", "2\n"])

    def test_las_pruebas_corren_aunque_python_no_este_en_el_path(self):
        from unittest import mock
        with mock.patch.dict(os.environ, {"PATH": ""}), silencio():
            self.respuesta = "s"
            r = self.h.run_command('python -c "print(7)"')
        self.assertIn("ÉXITO", r)

    def test_el_diff_para_el_commit_oculta_claves(self):
        clave = "sk-" + "a" * 30
        self.h.resumen_git = lambda: "+TOKEN = '%s'" % clave
        vistos = []
        agente = Agente(lambda m: iter([""]), self.h)
        agente.enr = EnrutadorFalso(vistos)
        self.h.redactar = True
        with silencio():
            agente._mensaje_commit()
        self.assertNotIn(clave, vistos[0][-1]["content"])


class EnrutadorFalso:
    def __init__(self, vistos):
        self.vistos = vistos

    def generar(self, mensajes, herramientas=None, max_tokens=0):
        self.vistos.append(mensajes)
        yield ("texto", "feat: algo")


def crear_skill(base, nombre, cabecera, cuerpo):
    carpeta = Path(base, ".cajos", "skills", nombre)
    carpeta.mkdir(parents=True)
    (carpeta / "SKILL.md").write_text(f"---\n{cabecera}\n---\n{cuerpo}\n", encoding="utf-8")


class TestHabilidades(unittest.TestCase):
    def setUp(self):
        from unittest import mock
        self.tmp = tempfile.TemporaryDirectory()
        self.raiz = Path(self.tmp.name, "proyecto")
        self.casa = Path(self.tmp.name, "casa")
        self.raiz.mkdir()
        self.casa.mkdir()
        self.parche = mock.patch("pathlib.Path.home", return_value=self.casa)
        self.parche.start()

    def tearDown(self):
        self.parche.stop()
        self.tmp.cleanup()

    def test_incluidas_usuario_y_proyecto_con_prioridad(self):
        crear_skill(self.casa, "saludar", "name: saludar\ndescription: del usuario", "hola usuario")
        crear_skill(self.casa, "otra", "description: >\n  en varias\n  líneas", "x")
        crear_skill(self.raiz, "saludar", 'name: saludar\ndescription: "del proyecto"', "hola proyecto")
        crear_skill(self.raiz, "Mal Nombre", "description: x", "x")
        crear_skill(self.raiz, "ayuda", "description: pisa un comando", "x")
        skills = cargar_habilidades(self.raiz)
        for incluida in ("crear-skill", "depurar", "pruebas", "documentar"):
            self.assertEqual(skills[incluida].origen, "incluida")
            self.assertTrue(skills[incluida].descripcion)
        self.assertEqual((skills["saludar"].descripcion, skills["saludar"].origen), ("del proyecto", "proyecto"))
        self.assertEqual(skills["otra"].descripcion, "en varias líneas")
        self.assertNotIn("mal nombre", skills)
        self.assertNotIn("ayuda", skills)

    def test_el_modelo_las_ve_y_las_carga(self):
        crear_skill(self.raiz, "saludar", "description: saluda al equipo", "Di hola.")
        h = Herramientas(self.raiz)
        agente = Agente(lambda m: iter([""]), h)
        self.assertIn("- saludar: saluda al equipo", agente.mensajes[0]["content"])
        self.assertIn("Di hola.", h.ejecutar("usar_habilidad", {"nombre": "saludar"}))
        self.assertIn("saludar", h.ejecutar("usar_habilidad", {"nombre": "no-existe"}))

    def test_comando_con_barra(self):
        crear_skill(self.raiz, "saludar", "description: s", "Saluda a $ARGUMENTS ya.")
        crear_skill(self.raiz, "fija", "description: f", "Haz algo.")
        self.assertIn("Saluda a Ana ya.", guia_de_comando(self.raiz, "/saludar Ana"))
        self.assertIn("Argumentos: con tests", guia_de_comando(self.raiz, "/fija con tests"))
        self.assertIsNone(guia_de_comando(self.raiz, "/no-existe"))
        self.assertIsNone(guia_de_comando(self.raiz, "saludar"))

    def test_lanzar_una_skill_envia_sus_instrucciones_sin_muletas(self):
        vistos = []
        agente = Agente(lambda m: vistos.append(list(m)) or iter(["Hecho."]), Herramientas(self.raiz))
        with silencio():
            agente.turno("/saludar crea un saludo", guia="GUIA DE LA SKILL")
        self.assertEqual(vistos[0][-1]["content"], "/saludar crea un saludo\n\nGUIA DE LA SKILL")

    def test_cli_lista_y_lanza_skills(self):
        crear_skill(self.raiz, "saludar", "description: saluda", "Di hola.")
        turnos = []
        agente = Agente(lambda m: iter([""]), Herramientas(self.raiz))
        agente.turno = lambda texto, guia=None: turnos.append((texto, guia))
        salida = StringIO()
        with redirect_stdout(salida):
            self.assertTrue(atender_extension(agente, self.raiz, "/skills"))
            self.assertTrue(atender_extension(agente, self.raiz, "/saludar"))
            self.assertFalse(atender_extension(agente, self.raiz, "hola"))
            self.assertFalse(atender_extension(agente, self.raiz, "/no-existe"))
        self.assertIn("/saludar", salida.getvalue())
        self.assertIn("Di hola.", turnos[0][1])


class TestTareasYMemoria(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.raiz = Path(self.tmp.name)
        self.preguntas = []
        self.respuesta = "s"
        self.h = Herramientas(self.raiz, preguntar=lambda p: self.preguntas.append(p) or self.respuesta)
        self.agente = Agente(lambda m: iter([""]), self.h)

    def tearDown(self):
        self.tmp.cleanup()

    def test_lista_de_tareas(self):
        salida = StringIO()
        with redirect_stdout(salida):
            r = self.h.ejecutar("actualizar_tareas", {"tareas": "[x] leer\n[>] cambiar\n- probar\n\n"})
        self.assertEqual(r, "TAREAS:\n[x] leer\n[>] cambiar\n[ ] probar\n(1 de 3 hechas)")
        self.assertIn("☒ leer", sin_ansi(salida.getvalue()))
        self.assertEqual(self.h.tareas, [("x", "leer"), (">", "cambiar"), (" ", "probar")])
        with silencio():
            self.assertIn("(0 de 2 hechas)", self.h.ejecutar("actualizar_tareas", {"tareas": ["a", "b"]}))
        self.assertIn("Error", self.h.ejecutar("actualizar_tareas", {"tareas": "  "}))
        self.agente.reiniciar()
        self.assertEqual(self.h.tareas, [])

    def test_recordar_pregunta_siempre_y_entra_en_el_prompt(self):
        self.h.aprobar_todo = True
        with silencio():
            r = self.h.ejecutar("recordar", {"nota": "usar tabs\n en Go"})
            self.h.ejecutar("recordar", {"nota": "usar tabs en Go"})   # repetida: no se duplica
        self.assertIn("Anotado", r)
        self.assertEqual(len(self.preguntas), 1)
        texto = (self.raiz / "CAJOS.md").read_text(encoding="utf-8")
        self.assertEqual(texto.count("- usar tabs en Go"), 1)
        self.agente.reiniciar()
        self.assertIn("usar tabs en Go", self.agente.mensajes[0]["content"])

    def test_recordar_rechazado_o_con_secretos_no_escribe(self):
        self.assertIn("Error", self.h.ejecutar("recordar", {"nota": "la clave es sk-" + "a" * 30}))
        self.respuesta = "n"
        with silencio(), self.assertRaises(OperacionCancelada):
            self.h.recordar("algo")
        self.assertFalse((self.raiz / "CAJOS.md").exists())

    def test_las_notas_no_se_pierden_si_cajos_md_es_largo(self):
        (self.raiz / "CAJOS.md").write_text("# Reglas\n" + "regla larga.\n" * 500, encoding="utf-8")
        with silencio():
            self.h.recordar("nota-que-importa")
        self.agente.reiniciar()
        sistema = self.agente.mensajes[0]["content"]
        self.assertIn("nota-que-importa", sistema)
        self.assertIn("# Reglas", sistema)


class TestSubagente(unittest.TestCase):
    def test_investiga_con_contexto_limpio_y_sin_poder_modificar(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "app.py").write_text("x = 1\n", encoding="utf-8")
            guion = iter([
                ['<tool_call>{"name": "delegar", "arguments": {"tarea": "mira app.py"}}</tool_call>'],
                ['<tool_call>{"name": "write_file", "arguments": {"path": "nuevo.txt", "content": "x"}}</tool_call>'],
                ['<tool_call>{"name": "read_file", "arguments": {"path": "app.py"}}</tool_call>'],
                ["app.py:1 define x."],
                ["El subagente dice que app.py define x."],
            ])
            vistos = []

            def generar(mensajes):
                vistos.append(list(mensajes))
                return next(guion)

            h = Herramientas(tmp, preguntar=lambda p: "s")
            agente = Agente(generar, h)
            with silencio():
                respuesta = agente.turno("¿qué hay en app.py? SECRETO-DEL-PADRE")
            self.assertFalse(Path(tmp, "nuevo.txt").exists())
        self.assertEqual(respuesta, "El subagente dice que app.py define x.")
        self.assertEqual([m["role"] for m in vistos[1]], ["system", "user"])
        self.assertEqual(vistos[1][1]["content"], "mira app.py")           # contexto limpio y sin muletas
        self.assertIn("solo lectura", vistos[1][0]["content"])
        self.assertIn("no está disponible", vistos[2][-1]["content"])       # no pudo escribir
        self.assertEqual(vistos[4][-1]["content"], "INFORME DEL SUBAGENTE:\napp.py:1 define x.")
        self.assertGreater(agente.total_salida, 0)

    def test_el_subagente_solo_ofrece_herramientas_de_lectura(self):
        vistos = []

        class Enr:
            modo, escalado, forzar_nube, ultimo = "local", False, False, None

            def activo(self):
                return type("P", (), {"contexto": 8000, "muletas": True})()

            def generar(self, mensajes, herramientas=None, max_tokens=0):
                vistos.append([e["function"]["name"] for e in herramientas])
                if len(vistos) == 1:
                    yield ("llamada", {"id": "1", "name": "delegar", "arguments": {"tarea": "busca"}})
                else:
                    yield ("texto", "listo")

        with tempfile.TemporaryDirectory() as tmp:
            enr = Enr()
            agente = Agente(herramientas=Herramientas(tmp), enrutador=enr)
            enr.forzar_nube = True
            with silencio():
                agente._delegar("otra")
            self.assertTrue(enr.forzar_nube)   # delegar no deshace la elección del turno principal
            vistos.clear()
            with silencio():
                agente.turno("investiga")
        self.assertIn("delegar", vistos[0])
        self.assertEqual(vistos[1], ["read_file", "list_dir", "repo_map", "search"])


class TestCorreccionesDeVerificacion(unittest.TestCase):
    setUp = TestSeguridad.setUp
    tearDown = TestSeguridad.tearDown
    _git = TestSeguridad._git
    _repo_con_remoto = TestSeguridad._repo_con_remoto

    def test_dejar_de_versionar_un_sensible_si_se_sube(self):
        self._repo_con_remoto()
        self._git("rm", "-q", "--cached", "credentials.json")
        (self.raiz / ".gitignore").write_text("credentials.json\n", encoding="utf-8")
        self.respuesta = "s"
        with silencio():
            r = self.h.git_sync("chore: deja de versionar las credenciales")
        self.assertIn("COMMIT_Y_PUSH_OK", r)
        self.assertEqual(self._git("ls-files").split(), [".gitignore"])

    def test_sensibles_en_subcarpeta_o_con_acentos_no_se_suben(self):
        self._repo_con_remoto()
        sub = self.raiz / "sub"
        sub.mkdir()
        (sub / ".env").write_text("A=1\n", encoding="utf-8")
        (sub / "producción.pem").write_text("k\n", encoding="utf-8")
        (sub / "app.py").write_text("x = 1\n", encoding="utf-8")
        h = Herramientas(sub, preguntar=lambda p: "s")
        with silencio():
            r = h.git_sync("feat: sub")
        self.assertIn("COMMIT_Y_PUSH_OK", r)
        self.assertEqual(self._git("ls-files").split(), ["credentials.json", "sub/app.py"])

    def test_output_disfrazado_pide_permiso(self):
        for comando in ("git log -1 --out^put=.cajos.json", 'git log -1 --out"put"=a.txt', "git diff --outp=a.txt",
                        "git log -1 --out%NADA%put=a.txt"):
            with self.subTest(comando=comando), silencio(), self.assertRaises(OperacionCancelada):
                self.h.run_command(comando)

    def _delegar_y_seguir(self, llamada_del_subagente):
        guion = iter([['<tool_call>{"name": "delegar", "arguments": {"tarea": "mira"}}</tool_call>'],
                      llamada_del_subagente,
                      ['<tool_call>{"name": "write_file", "arguments": {"path": "despues.txt", "content": "x"}}</tool_call>'],
                      ["fin"]])

        def generar(mensajes):
            trozos = next(guion)
            if trozos is None:
                raise KeyboardInterrupt
            return iter(trozos)

        self.h.aprobar_todo = True
        agente = Agente(generar, self.h)
        with silencio():
            self.assertEqual(agente.turno("investiga"), "")
        self.assertFalse((self.raiz / "despues.txt").exists())
        self.assertEqual(agente.mensajes[-1]["role"], "tool")

    def test_cancelar_dentro_del_subagente_detiene_todo(self):
        (self.raiz / ".env").write_text("A=1\n", encoding="utf-8")
        self._delegar_y_seguir(['<tool_call>{"name": "read_file", "arguments": {"path": ".env"}}</tool_call>'])

    def test_ctrl_c_en_el_subagente_detiene_todo(self):
        self._delegar_y_seguir(None)

    def test_sin_menu_de_consola_solo_un_si_aprueba_lo_forzado(self):
        from unittest import mock
        h = Herramientas(self.raiz)
        for respuesta, aprueba in (("", True), ("1", True), ("s", True), ("n", False), ("no", False), ("2", False),
                                   ("x", False)):
            with self.subTest(respuesta=respuesta), silencio(), \
                    mock.patch("sys.stdin.isatty", return_value=False), mock.patch("builtins.input", return_value=respuesta):
                if aprueba:
                    self.assertTrue(h.permiso("Subir", forzar=True))
                else:
                    with self.assertRaises(OperacionCancelada):
                        h.permiso("Subir", forzar=True)

    def test_con_reglas_cortas_las_notas_usan_todo_el_sitio(self):
        notas = "".join(f"- nota {i:03}\n" for i in range(300))   # unos 3.300 caracteres
        (self.raiz / "CAJOS.md").write_text("# Reglas\n\n## Notas aprendidas\n" + notas, encoding="utf-8")
        self.assertIn("nota 100", Agente(lambda m: iter([""]), self.h).mensajes[0]["content"])


class TestInformeDeVerificacion(unittest.TestCase):
    def ejecutar_turno(self, cuerda, *respuestas):
        with tempfile.TemporaryDirectory() as temporal:
            raiz = Path(temporal)
            h = Herramientas(raiz, preguntar=lambda _: "s")
            h.aprobar_todo = True
            if cuerda is not None:
                (raiz / ".cajos.json").write_text(
                    json.dumps({"verificar": f'"{sys.executable}" -B -m unittest discover'}), encoding="utf-8")
                (raiz / "test_cambio.py").write_text(cuerda, encoding="utf-8")
            guion = iter(respuestas)
            agente = Agente(lambda _: iter([next(guion)]), h)
            with silencio() as salida, mock.patch("cajos.programador.agente.registrar_consumo"):
                informe = agente.turno("Ajusta el ejercicio", guia="")
            return informe, sin_ansi(salida.getvalue()), agente.mensajes

    @staticmethod
    def editar(valor):
        return '<tool_call>' + json.dumps(
            {"name": "write_file", "arguments": {"path": "ejercicio.py", "content": f"valor = {valor}\n"}}
        ) + '</tool_call>'

    PRUEBA = """import unittest
from ejercicio import valor

class TestEjercicio(unittest.TestCase):
    def test_valor(self):
        self.assertEqual(valor, 2)
"""

    def test_borrador_con_falso_ok_no_sale_y_puede_corregir(self):
        informe, consola, _ = self.ejecutar_turno(
            self.PRUEBA, self.editar(1), "BORRADOR: todo pasó", self.editar(2), "Ejercicio corregido.")
        self.assertNotIn("BORRADOR", consola)
        self.assertTrue(informe.startswith("Verificación automática: OK."))
        self.assertLess(consola.index("Verificación OK"), consola.index("Ejercicio corregido."))

    def test_dos_fallos_muestran_error_real_no_resumen_inventado(self):
        informe, consola, mensajes = self.ejecutar_turno(
            self.PRUEBA, self.editar(1), "BORRADOR uno", self.editar(0), "BORRADOR dos: pasó")
        self.assertNotIn("BORRADOR", consola)
        self.assertEqual(consola.count("Verificando("), 2)
        self.assertIn("Verificación automática fallida", informe)
        self.assertIn("AssertionError: 0 != 2", informe)
        self.assertEqual(mensajes[-1]["content"], informe)

    def test_configurada_pero_cero_pruebas_no_es_exito(self):
        informe, consola, _ = self.ejecutar_turno("", self.editar(2), "Ejercicio actualizado.")
        self.assertIn("sin comprobar", informe)
        self.assertIn("No se ejecutó ninguna prueba", consola)
        self.assertNotIn("Verificación OK", consola)

    def test_sin_pruebas_detectadas_no_afirma_exito(self):
        informe, _, _ = self.ejecutar_turno(None, self.editar(2), "Ejercicio actualizado.")
        self.assertIn("sin comprobar", informe)


class TestDeshacer(unittest.TestCase):
    def test_deshacer_restaura_editados_y_borra_creados(self):
        with tempfile.TemporaryDirectory() as t:
            raiz = Path(t)
            (raiz / "a.txt").write_text("original\n", encoding="utf-8")
            h = Herramientas(raiz, preguntar=lambda _: "s")
            h.aprobar_todo = True
            with silencio():
                h.write_file("a.txt", "cambiado\n")
                h.write_file("nuevo.txt", "hola\n")
                h.limpiar_registro_turno()          # el turno termina; /deshacer aún lo alcanza
                aviso = h.deshacer()
            self.assertEqual((raiz / "a.txt").read_text(encoding="utf-8"), "original\n")
            self.assertFalse((raiz / "nuevo.txt").exists())
            self.assertIn("Deshecho", aviso)
            self.assertIn("No hay cambios", h.deshacer())

    def test_reescribir_igual_no_escribe_y_avisa(self):
        with tempfile.TemporaryDirectory() as t:
            raiz = Path(t)
            (raiz / "a.txt").write_text("igual\n", encoding="utf-8")
            h = Herramientas(raiz, preguntar=lambda _: "n")   # si pidiera permiso, cancelaría
            with silencio():
                r = h.write_file("a.txt", "igual\n")
            self.assertTrue(r.startswith("Sin cambios"))
            self.assertFalse(h.hubo_ediciones())
            self.assertEqual(h.diario, [])

    def test_auto_revierte_si_la_verificacion_final_falla(self):
        with tempfile.TemporaryDirectory() as t:
            raiz = Path(t)
            (raiz / ".cajos.json").write_text(json.dumps(
                {"verificar": f'"{sys.executable}" -B -m unittest discover'}), encoding="utf-8")
            (raiz / "test_cambio.py").write_text(TestInformeDeVerificacion.PRUEBA, encoding="utf-8")
            (raiz / "ejercicio.py").write_text("valor = 2\n", encoding="utf-8")
            h = Herramientas(raiz, preguntar=lambda _: "s")
            h.aprobar_todo = h.auto_revertir = True
            guion = iter([TestInformeDeVerificacion.editar(1), "uno", TestInformeDeVerificacion.editar(0), "dos"])
            agente = Agente(lambda _: iter([next(guion)]), h)
            with silencio(), mock.patch("cajos.programador.agente.registrar_consumo"):
                informe = agente.turno("Rediseña", guia="")
            self.assertEqual((raiz / "ejercicio.py").read_text(encoding="utf-8"), "valor = 2\n")
            self.assertIn("quedó como estaba", informe)


class TestProgramaMejor(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.raiz = Path(self.tmp.name)
        self.h = Herramientas(self.raiz, preguntar=lambda _: "s")

    def tearDown(self):
        self.tmp.cleanup()

    def test_las_herramientas_no_revientan_con_la_salida_en_cp1252(self):
        (self.raiz / "a.py").write_text("x = 1\n", encoding="utf-8")
        codigo = ("from cajos.programador.herramientas import Herramientas;"
                  f"print(Herramientas(r'{self.raiz}').ejecutar('read_file', {{'path': 'a.py'}}).splitlines()[0])")
        r = subprocess.run([sys.executable, "-c", codigo], capture_output=True, cwd=Path(__file__).parents[1],
                           env={**os.environ, "PYTHONIOENCODING": "cp1252"})
        self.assertIn(b"Archivo: a.py", r.stdout, r.stderr)

    def test_un_turno_largo_se_compacta_antes_de_desbordar_el_contexto(self):
        (self.raiz / "grande.py").write_text("".join(f"valor_{i} = {i}\n" for i in range(900)), encoding="utf-8")
        llamadas = [[f'<tool_call>{{"name": "read_file", "arguments": {{"path": "grande.py", "start_line": {i}}}}}'
                     "</tool_call>"] for i in range(1, 9)]
        guion, tamanos = iter(llamadas + [["listo"]]), []

        def generar(mensajes):
            tamanos.append(agente._contar_tokens_mensajes(mensajes))
            return next(guion)

        agente = Agente(generar, self.h, limite_contexto=12000)
        with silencio():
            self.assertEqual(agente.turno("¿qué valores hay?"), "listo")
        self.assertLessEqual(max(tamanos), 12000 - 3000)   # deja sitio para la respuesta
        self.assertIn("¿qué valores hay?", agente.mensajes[1]["content"])   # la petición no se pierde

    def test_un_error_de_edicion_muestra_el_tramo_mas_parecido(self):
        (self.raiz / "a.py").write_text("import os\n\n\ndef suma(a, b):\n    total = a + b\n    return total\n",
                                        encoding="utf-8")
        with silencio():
            r = self.h.edit_file("a.py", "def suma(a, b):\n    resultado = a + b\n    return total", "x")
        self.assertTrue(r.startswith("Error: old_text no aparece"), r)
        self.assertIn("   5|     total = a + b", r)

    def test_sin_cajos_json_verifica_con_las_pruebas_del_proyecto(self):
        (self.raiz / "test_x.py").write_text("import unittest\n\n\nclass T(unittest.TestCase):\n"
                                             "    def test_x(self):\n        self.fail('roto')\n", encoding="utf-8")
        with silencio():
            self.assertIsNone(self.h.verificar())   # sin cambios de código no hay nada que verificar
            self.h.write_file("m.py", "y = 1\n")
            self.assertIn("roto", self.h.verificar())

    def test_sin_pruebas_que_ejecutar_no_es_un_fallo(self):
        (self.raiz / "test_vacio.py").write_text("x = 1\n", encoding="utf-8")
        with silencio():
            self.h.write_file("m.py", "y = 1\n")
            self.assertIsNone(self.h.verificar())

    def test_las_muletas_no_piden_llamadas_escritas_como_texto(self):
        for pedido in ("arregla el bug de app.py", "qué cambió ayer"):
            self.assertNotIn("<tool_call>", enriquecer_orden(pedido))

    def _enviado(self, cfg):
        capturado = {}

        class Respuesta(list):
            def close(self):
                pass

        def abrir(req, timeout=0):
            capturado.update(json.loads(req.data))
            return Respuesta([b'data: {"choices":[{"delta":{"content":"a"},"finish_reason":"length"}]}\n'])

        with mock.patch("urllib.request.urlopen", abrir):
            eventos = list(ProveedorOpenAI("p", {"url": "http://x/v1", "modelo": "m", **cfg}).generar([]))
        return capturado, eventos

    def test_la_penalizacion_se_puede_configurar_y_avisa_si_se_corta(self):
        cuerpo, eventos = self._enviado({"presence_penalty": 0})
        self.assertEqual(cuerpo["presence_penalty"], 0)
        self.assertEqual(eventos[-1], ("cortado", None))
        self.assertNotIn("presence_penalty", self._enviado({})[0])   # sin configurar manda el Modelfile

    def test_una_respuesta_cortada_pide_trocear_el_trabajo(self):
        pedidos = []

        class Enr:
            modo, forzar_nube, escalado, ultimo = "local", False, False, None
            vueltas = iter([[("texto", "def a("), ("cortado", None)], [("texto", "Hecho.")]])

            def activo(self):
                return ProveedorOpenAI("p", {"contexto": 16384, "muletas": False})

            def generar(self, mensajes, herramientas=None, max_tokens=0):
                pedidos.append(mensajes[-1]["content"])
                return next(self.vueltas)

        with silencio():
            self.assertEqual(Agente(herramientas=self.h, enrutador=Enr()).turno("¿seguimos?"), "Hecho.")
        self.assertIn("se cortó", pedidos[1])

    def test_compactar_recorta_solo_lo_necesario_empezando_por_lo_viejo(self):
        agente = Agente(lambda m: iter([""]), self.h, limite_contexto=16384)
        for i in range(8):
            agente.mensajes.append({"role": "tool", "tool_call_id": str(i), "content": f"lectura {i} " + "x" * 5000})
        agente.factor = (agente._presupuesto() + 1000) / agente._ocupado()   # sobran unos 1000 tokens
        agente._compactar_memoria()
        self.assertIn("compactado", agente.mensajes[1]["content"])
        self.assertEqual([len(m["content"]) > 5000 for m in agente.mensajes[-5:]], [True] * 5)

    def test_se_calibra_con_los_tokens_que_informa_el_modelo(self):
        class Enr:
            modo, forzar_nube, escalado, ultimo = "local", False, False, None

            def activo(self):
                return ProveedorOpenAI("p", {"contexto": 16384, "muletas": False})

            def generar(self, mensajes, herramientas=None, max_tokens=0):
                yield ("texto", "Hecho.")
                yield ("uso", 1_000_000)

        agente = Agente(herramientas=self.h, enrutador=Enr())
        with silencio():
            agente.turno("¿hola?")
        self.assertGreater(agente.factor, 1.4)

    def test_el_proveedor_local_pide_e_informa_el_uso_de_tokens(self):
        class Respuesta(list):
            def close(self):
                pass

        enviado = {}

        def abrir(req, timeout=0):
            enviado.update(json.loads(req.data))
            return Respuesta([b'data: {"choices":[],"usage":{"prompt_tokens":77}}\n'])

        with mock.patch("urllib.request.urlopen", abrir):
            eventos = list(ProveedorOpenAI("p", {"url": "http://x/v1", "modelo": "m"}).generar([]))
        self.assertEqual(eventos, [("uso", 77)])
        self.assertEqual(enviado["stream_options"], {"include_usage": True})

    def test_al_repetirse_no_calla_y_dice_que_quedo_roto(self):
        (self.raiz / "test_x.py").write_text("import unittest\nfrom m import y\n\n\nclass T(unittest.TestCase):\n"
                                             "    def test_x(self):\n        self.assertEqual(y(), 1)\n", encoding="utf-8")
        romper = ('<tool_call>{"name": "write_file", "arguments": {"path": "m.py", "content": "def y():\\n    return z\\n"}}'
                  "</tool_call>")
        leer = '<tool_call>{"name": "read_file", "arguments": {"path": "m.py"}}</tool_call>'
        guion = iter([[romper]] + [[leer]] * 12)
        with silencio():
            respuesta = Agente(lambda m: next(guion), self.h).turno("escribe m.py")
        self.assertIn("Me detuve", respuesta)
        self.assertIn("m.py", respuesta)
        self.assertIn("name 'z' is not defined", respuesta)

    def test_pytest_se_detecta_por_el_conftest_de_la_carpeta_de_pruebas(self):
        (self.raiz / "tests").mkdir()
        (self.raiz / "tests" / "conftest.py").write_text("", encoding="utf-8")
        (self.raiz / "tests" / "test_a.py").write_text("def test_a():\n    pass\n", encoding="utf-8")
        archivos = list(self.h._recorrer(self.raiz))
        self.assertEqual(detectar_pruebas(self.raiz, archivos)[0], "python -m pytest")

    def _turno_que_intenta_anotar(self, pedido):
        anotar = '<tool_call>{"name": "recordar", "arguments": {"nota": "dato"}}</tool_call>'
        guion = iter([[anotar]] + [["listo"]] * 6)
        with silencio():
            Agente(lambda m: next(guion), self.h).turno(pedido)
        return (self.raiz / "CAJOS.md").exists()

    def test_una_revision_no_puede_escribir(self):
        self.assertFalse(self._turno_que_intenta_anotar("revisa el proyecto"))
        self.assertIsNone(self.h.permitidas)   # solo vale para ese turno

    def test_si_ademas_pide_arreglar_la_revision_si_puede_escribir(self):
        self.assertTrue(self._turno_que_intenta_anotar("revisa el proyecto y corrige lo que veas"))

    def test_la_evaluacion_deja_probar_aunque_el_modelo_anteponga_cd(self):
        (self.raiz / "a.py").write_text("x = 1\n", encoding="utf-8")
        h = HerramientasDePrueba(self.raiz, preguntar=lambda _: "s")
        with silencio():
            self.assertIn("ÉXITO", h.run_command(f'cd "{h.raiz}" && python -m py_compile a.py'))

    def test_un_cd_a_la_propia_carpeta_no_pide_permiso(self):
        (self.raiz / "test_a.py").write_text("import unittest\n", encoding="utf-8")
        h = Herramientas(self.raiz, preguntar=lambda _: "n")
        with silencio():
            self.assertIn("código", h.run_command(f'cd "{h.raiz}" && python -m py_compile test_a.py'))
            with self.assertRaises(OperacionCancelada):
                h.run_command(f'cd "{h.raiz.parent}" && python -m py_compile test_a.py')

    def test_pedir_arreglos_junto_a_la_revision_no_quita_las_herramientas(self):
        for pedido in ("revisa el proyecto y arréglalo", "revisa el proyecto y soluciona los fallos",
                       "analiza el código e implementa lo que falte", "revisa el proyecto y repáralo"):
            with self.subTest(pedido=pedido):
                (self.raiz / "CAJOS.md").unlink(missing_ok=True)
                self.assertTrue(self._turno_que_intenta_anotar(pedido))

    def test_la_verificacion_respeta_su_limite_de_tiempo(self):
        (self.raiz / "test_lento.py").write_text("import time, unittest\n\n\nclass T(unittest.TestCase):\n"
                                                 "    def test_x(self):\n        time.sleep(25)\n", encoding="utf-8")
        with silencio(), mock.patch("cajos.programador.herramientas.TIMEOUT_VERIFICAR", 3):
            self.h.write_file("m.py", "y = 1\n")
            inicio = time.time()
            self.assertIsNone(self.h.verificar())   # no se pudo comprobar: no se le pide arreglar un fallo que no hay
        self.assertLess(time.time() - inicio, 15)

    def test_compactar_no_desactiva_la_deteccion_de_bucles(self):
        (self.raiz / "g.py").write_text("".join(f"v_{i} = {i}\n" for i in range(900)), encoding="utf-8")
        leer = lambda i: [f'<tool_call>{{"name": "read_file", "arguments": {{"path": "g.py", "start_line": {i}}}}}</tool_call>']
        guion, llamadas = iter([leer(i) for i in range(1, 8)] + [leer(1)] * 40), []

        def generar(mensajes):
            llamadas.append(1)
            return next(guion)

        with silencio():
            Agente(generar, self.h, limite_contexto=12000).turno("¿qué hay en g.py?")
        self.assertLess(len(llamadas), 20)

    def test_reescribir_lo_mismo_cuenta_como_repeticion(self):
        escribir = ('<tool_call>{"name": "write_file", "arguments": {"path": "m.py", "content": "y = 1\\n"}}'
                    "</tool_call>")
        llamadas = []

        def generar(mensajes):
            llamadas.append(1)
            return [escribir]

        with silencio():
            Agente(generar, self.h).turno("escribe m.py")
        self.assertLess(len(llamadas), 10)

    def test_una_respuesta_final_larga_cortada_no_se_repite(self):
        pedidos = []

        class Enr:
            modo, forzar_nube, escalado, ultimo = "local", False, False, None

            def activo(self):
                return ProveedorOpenAI("p", {"contexto": 16384, "muletas": False})

            def generar(self, mensajes, herramientas=None, max_tokens=0):
                pedidos.append(1)
                yield ("texto", "Informe. " * 100)
                yield ("cortado", None)

        with silencio():
            Agente(herramientas=self.h, enrutador=Enr()).turno("¿qué tal?")
        self.assertEqual(len(pedidos), 1)

    def test_la_copia_observada_no_lleva_secretos_ni_en_el_historial(self):
        origen = self.raiz / "origen"
        origen.mkdir()
        (origen / ".env").write_text("CLAVE=secreto-del-historial\n", encoding="utf-8")
        (origen / "a.py").write_text("x = 1\n", encoding="utf-8")
        git = ["git", "-c", "user.name=t", "-c", "user.email=t@t"]
        for orden in (["init", "-q"], ["add", "-A", "-f"], ["commit", "-qm", "x"]):
            subprocess.run(git + orden, cwd=origen, check=True, capture_output=True)
        copia = self.raiz / "copia"
        copiar(origen, copia)
        historial = subprocess.run(["git", "log", "-p"], cwd=copia, capture_output=True, text=True).stdout
        estado = subprocess.run(["git", "diff"], cwd=copia, capture_output=True, text=True).stdout
        self.assertIn("x = 1", historial)
        self.assertNotIn("secreto-del-historial", historial + estado)


class TestNoSeCae(unittest.TestCase):
    """Un corte de Ollama a mitad de una respuesta larga (p. ej. reescribiendo un CSS) cerraba cajos entero."""

    def test_corte_a_mitad_del_streaming_es_error_controlado(self):
        import socket
        import threading

        servidor = socket.socket()
        servidor.bind(("127.0.0.1", 0))
        servidor.listen()

        def atender():
            c, _ = servidor.accept()
            c.recv(65536)
            c.sendall(b"HTTP/1.1 200 OK\r\nContent-Type: text/event-stream\r\nTransfer-Encoding: chunked\r\n\r\n")
            linea = b'data: {"choices":[{"delta":{"content":"Voy a reescribir el CSS"}}]}\n\n'
            c.sendall(hex(len(linea))[2:].encode() + b"\r\n" + linea + b"\r\n")
            c.close()   # se corta sin terminar el chunked

        threading.Thread(target=atender, daemon=True).start()
        prov = ProveedorOpenAI("local", {"url": f"http://127.0.0.1:{servidor.getsockname()[1]}/v1",
                                         "modelo": "x", "timeout": 5})
        try:
            with self.assertRaises(ErrorProveedor) as ctx:
                list(prov.generar([{"role": "user", "content": "hola"}]))
        finally:
            servidor.close()
        self.assertTrue(ctx.exception.recuperable)

    def test_el_agente_reintenta_tras_un_corte(self):
        with tempfile.TemporaryDirectory() as tmp:
            intentos = []

            def generar(mensajes):
                intentos.append(1)
                if len(intentos) == 1:
                    def roto():
                        yield "empiezo a responder"
                        raise ErrorProveedor("se cortó la conexión", recuperable=True)
                    return roto()
                return iter(["Listo."])

            agente = Agente(generar, Herramientas(tmp))
            with silencio(), mock.patch("cajos.programador.agente.time.sleep"):
                respuesta = agente.turno("hola")
        self.assertEqual(respuesta, "Listo.")
        self.assertEqual(len(intentos), 2)
        self.assertNotIn("empiezo a responder", json.dumps(agente.mensajes, ensure_ascii=False))

    def test_cerrar_llamadas_pendientes_deja_la_conversacion_valida(self):
        with tempfile.TemporaryDirectory() as tmp:
            agente = Agente(lambda m: iter(["x"]), Herramientas(tmp))
            agente.mensajes.append({"role": "assistant", "content": "", "tool_calls": [
                {"id": "a", "type": "function", "function": {"name": "read_file", "arguments": {}}},
                {"id": "b", "type": "function", "function": {"name": "read_file", "arguments": {}}}]})
            agente.mensajes.append({"role": "tool", "tool_call_id": "a", "content": "ok"})
            agente.cerrar_llamadas_pendientes()
        respondidas = [m["tool_call_id"] for m in agente.mensajes if m["role"] == "tool"]
        self.assertEqual(sorted(respondidas), ["a", "b"])


if __name__ == "__main__":
    unittest.main()
