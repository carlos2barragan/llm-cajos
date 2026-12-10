# Banco de pruebas de cajos programador con el modelo REAL (usa la GPU; tarda varios minutos).
# Cada tarea se crea en una carpeta temporal, el agente la resuelve y una comprobación que él no ve la puntúa.
# Uso (desde la raíz del repo):  python -m scripts.evaluar_agente [nombre ...] [--registro CARPETA]
import re
import subprocess
import sys
import tempfile
import time
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

from cajos.programador.agente import Agente
from cajos.programador.herramientas import Herramientas, sin_cd
from cajos.programador.proveedores import Enrutador

# Lo único que el agente puede ejecutar sin una persona delante: python o consultas de git, sin encadenar.
# `type` y `dir` quedan fuera: con rutas absolutas leerían fuera de la carpeta de prueba.
PERMITIDOS = re.compile(r"^\s*(python|py|pytest|git (status|diff|log))\b[^&|;<>`]*$", re.I)


class HerramientasDePrueba(Herramientas):
    """Para carpetas desechables sin una persona delante: sin publicar en git ni salir a la red."""

    def git_sync(self, message=""):
        return "ERROR_GIT: git_sync está desactivado en las pruebas (no se publica nada)."

    def fetch_url(self, url):
        return "Error: sin acceso a la red en las pruebas."

    def run_command(self, command):
        command = sin_cd(command, self.raiz)
        if not PERMITIDOS.match(command) or re.search(r"\bpip\b|\s-c\s", command):
            return "ERROR (código 1): comando no permitido en la evaluación. Usa python <archivo> o python -m unittest."
        return super().run_command(command)


def _relleno(n):
    """Funciones sin relación para que un archivo sea largo de verdad."""
    return "".join(f'def auxiliar_{i}(valor):\n    """Auxiliar número {i} del módulo."""\n'
                   f"    resultado = valor * {i}\n    return resultado + {i}\n\n\n" for i in range(n))


TAREAS = {
    "arreglar_bug": {
        "archivos": {
            "carrito.py": "def total(precios, descuento=0):\n    suma = 0\n    for i in range(1, len(precios)):\n"
                          "        suma += precios[i]\n    return suma - descuento\n",
            "test_carrito.py": "import unittest\nfrom carrito import total\n\n\nclass T(unittest.TestCase):\n"
                               "    def test_total(self):\n        self.assertEqual(total([10, 20, 30]), 60)\n",
        },
        "pedido": "las pruebas fallan, arréglalo",
        "comprobar": "from carrito import total\nassert total([10,20,30])==60\nassert total([5])==5\n"
                     "assert total([5,5], 0.1) is not None\nassert total([])==0\n",
    },
    "archivo_largo": {
        "archivos": {"util.py": _relleno(60) + "def es_par(n):\n    return n % 2 == 1\n\n\n" + _relleno(0)},
        "pedido": "la función es_par de util.py devuelve lo contrario, corrígela",
        "comprobar": "import util\nassert util.es_par(2) and not util.es_par(3)\nassert util.auxiliar_5(2)==15\n",
    },
    "renombrar": {
        "archivos": {
            "modelo.py": "def calc(a, b):\n    return a * b\n",
            "informe.py": "from modelo import calc\n\n\ndef informe(x, y):\n    return f'Area: {calc(x, y)}'\n",
            "main.py": "import modelo\nfrom informe import informe\n\nprint(informe(2, 3))\nprint(modelo.calc(4, 5))\n",
        },
        "pedido": "renombra la función calc a calcular_area en todo el proyecto",
        "comprobar": "import modelo, informe, subprocess, sys\nassert hasattr(modelo,'calcular_area') and not hasattr(modelo,'calc')\n"
                     "r=subprocess.run([sys.executable,'main.py'],capture_output=True,text=True)\n"
                     "assert r.stdout.split()==['Area:','6','20'], r.stdout+r.stderr\n",
    },
    "modulo_nuevo": {
        "archivos": {"README.md": "# Utilidades\n"},
        "pedido": "crea duracion.py con una función parsear(texto) que convierta '1h30m', '45s', '2m5s' en segundos (int). "
                  "Debe lanzar ValueError si el texto está vacío o no tiene ese formato. Añade pruebas en test_duracion.py",
        "comprobar": "from duracion import parsear\nassert parsear('1h30m')==5400\nassert parsear('45s')==45\n"
                     "assert parsear('2m5s')==125\n"
                     "for malo in ['', 'abc', '10', '5m3x', 'h']:\n"
                     "    try:\n        parsear(malo)\n    except ValueError:\n        continue\n"
                     "    raise AssertionError('aceptó '+repr(malo))\n"
                     "import os\nassert os.path.exists('test_duracion.py')\n",
    },
    "opcion_cli": {
        "archivos": {
            "saluda.py": "import argparse\n\n\ndef main(argv=None):\n    p = argparse.ArgumentParser()\n"
                         "    p.add_argument('nombre')\n    a = p.parse_args(argv)\n    print(f'Hola, {a.nombre}')\n\n\n"
                         "if __name__ == '__main__':\n    main()\n",
        },
        "pedido": "añade a saluda.py una opción --veces N (por defecto 1) que repita el saludo, y --gritar que lo ponga en mayúsculas",
        "comprobar": "import subprocess, sys\n"
                     "def r(*a):\n    return subprocess.run([sys.executable,'saluda.py',*a],capture_output=True,text=True).stdout.split('\\n')[:-1]\n"
                     "assert r('Ana')==['Hola, Ana']\nassert r('Ana','--veces','2')==['Hola, Ana']*2\n"
                     "assert r('Ana','--gritar')==['HOLA, ANA']\n",
    },
    "varios_archivos_largos": {
        "archivos": {
            "inventario.py": _relleno(40) + "def stock_total(productos):\n    return sum(p['stock'] for p in productos)\n\n\n" + _relleno(0),
            "precios.py": _relleno(40) + "def precio_con_iva(precio, iva=21):\n    return precio + iva\n\n\n" + _relleno(0),
            "pedidos.py": _relleno(40) + "def importe(lineas):\n    return sum(l['precio'] for l in lineas)\n\n\n" + _relleno(0),
        },
        "pedido": "hay dos bugs: precio_con_iva (precios.py) suma el iva como si fuera euros y es un porcentaje; "
                  "importe (pedidos.py) ignora la cantidad de cada línea (clave 'cantidad'). Corrige los dos y no toques lo demás.",
        "comprobar": "from precios import precio_con_iva\nfrom pedidos import importe\nimport inventario\n"
                     "assert abs(precio_con_iva(100)-121)<1e-9\nassert abs(precio_con_iva(50,10)-55)<1e-9\n"
                     "assert importe([{'precio':2,'cantidad':3},{'precio':1,'cantidad':1}])==7\n"
                     "assert inventario.stock_total([{'stock':2}])==2\n",
    },
}


def evaluar(nombre, tarea, registro):
    with tempfile.TemporaryDirectory(prefix="cajos_eval_") as tmp:
        raiz = Path(tmp)
        for ruta, contenido in tarea["archivos"].items():
            (raiz / ruta).write_text(contenido, encoding="utf-8")
        h = HerramientasDePrueba(raiz, preguntar=lambda _: "s")   # carpeta desechable: se aprueba todo
        enr = Enrutador()
        enr.cfg["modo"] = "local"   # nunca sale a la nube
        salida, inicio = StringIO(), time.time()
        try:
            with redirect_stdout(salida):
                Agente(herramientas=h, enrutador=enr).turno(tarea["pedido"])
        except Exception as e:
            salida.write(f"\nEXCEPCIÓN: {type(e).__name__}: {e}")
        segundos = time.time() - inicio
        (raiz / "_comprobar.py").write_text(tarea["comprobar"], encoding="utf-8")
        try:
            r = subprocess.run([sys.executable, "_comprobar.py"], cwd=raiz, capture_output=True, text=True, timeout=60)
            bien, motivo = r.returncode == 0, (r.stderr.strip().splitlines() or [""])[-1]
        except subprocess.TimeoutExpired:
            bien, motivo = False, "la comprobación no terminó"
        if registro:
            (registro / f"{nombre}.log").write_text(salida.getvalue() + f"\n== {bien} {motivo}\n", encoding="utf-8")
        return bien, segundos, motivo


def main(argv):
    registro = None
    if "--registro" in argv:
        i = argv.index("--registro")
        registro = Path(argv[i + 1])
        registro.mkdir(parents=True, exist_ok=True)
        argv = argv[:i] + argv[i + 2:]
    nombres = argv or list(TAREAS)
    aciertos = 0
    for nombre in nombres:
        bien, segundos, motivo = evaluar(nombre, TAREAS[nombre], registro)
        aciertos += bien
        print(f"{'OK   ' if bien else 'FALLA'} {nombre:24} {segundos:6.0f}s  {'' if bien else motivo[:100]}", flush=True)
    print(f"\n{aciertos}/{len(nombres)} tareas resueltas")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main(sys.argv[1:])
