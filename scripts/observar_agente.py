# Observa a cajos programador trabajando sobre una COPIA de un proyecto: cada consulta al modelo y cada
# herramienta, con lo que tarda, y la respuesta final. El proyecto original no se toca.
# Uso (desde la raíz del repo):  python -m scripts.observar_agente CARPETA "pedido" [--registro ARCHIVO] [--comprobar SCRIPT]
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

from cajos.programador.agente import Agente
from cajos.programador.herramientas import es_sensible
from cajos.programador.proveedores import Enrutador

from .evaluar_agente import HerramientasDePrueba

NO_COPIAR = {".venv", "venv", "node_modules", "__pycache__", ".pytest_cache", "dist", "build", ".cajos_backups"}


def copiar(origen, destino):
    """Copia el proyecto sin dependencias, archivos con secretos ni pesos y datasets grandes. El historial de git
    no se copia (guardaría los secretos que estuvieran versionados): se crea una foto nueva solo con lo copiado."""
    def sobra(carpeta, nombre):
        ruta = Path(carpeta, nombre)
        grande = ruta.is_file() and ruta.stat().st_size > 5_000_000
        return nombre == ".git" or nombre in NO_COPIAR or es_sensible(nombre) or grande

    shutil.copytree(origen, destino, ignore=lambda c, nombres: [n for n in nombres if sobra(c, n)])
    if (Path(origen) / ".git").exists():
        git = ["git", "-c", "user.name=cajos", "-c", "user.email=cajos@local", "-c", "core.autocrlf=false"]
        for orden in (["init", "-q"], ["add", "-A"], ["commit", "-q", "--no-verify", "--allow-empty", "-m", "copia"]):
            subprocess.run(git + orden, cwd=destino, capture_output=True, check=True)


def revisar_resultado(raiz, python, comprobar, anotar):
    """Qué dejó cambiado en la copia y si pasa la comprobación que él no vio."""
    def correr(*orden):
        r = subprocess.run(orden, cwd=raiz, capture_output=True, text=True, encoding="utf-8", errors="replace",
                           timeout=300)
        return r.returncode, (r.stdout + r.stderr).strip()

    diff = correr("git", "diff", "--stat", "-p")[1]
    anotar(f"\nCAMBIOS EN LA COPIA:\n{diff[:6000] or '(ninguno)'}")
    nuevos = correr("git", "ls-files", "--others", "--exclude-standard")[1]
    if nuevos:
        anotar(f"Archivos nuevos:\n{nuevos[:600]}")
    if comprobar:
        shutil.copy(comprobar, raiz / "_comprobar.py")
        codigo, salida = correr(str(python), "_comprobar.py")
        anotar(f"\nCOMPROBACIÓN (código {codigo}):\n" + "\n".join(salida.splitlines()[-8:]))


def observar(proyecto, pedido, anotar, comprobar=None):
    with tempfile.TemporaryDirectory(prefix="cajos_obs_") as tmp:
        raiz = Path(tmp) / proyecto.name
        copiar(proyecto, raiz)
        venv = proyecto / ".venv" / "Scripts"
        if venv.is_dir():   # las pruebas de la copia usan las dependencias del proyecto original
            os.environ["PATH"] = str(venv) + os.pathsep + os.environ["PATH"]
        inicio, consultas = time.time(), []

        def marca():
            return f"[{time.time() - inicio:6.1f}s]"

        class Cronometro(Enrutador):
            def generar(self, mensajes, herramientas=None, max_tokens=1500):
                t, texto, razon, llamadas = time.time(), 0, 0, []
                tokens = sum(len(str(m.get("content", ""))) for m in mensajes) // 3
                primero = None
                try:
                    for tipo, dato in super().generar(mensajes, herramientas, max_tokens):
                        primero = primero or time.time() - t
                        texto += len(dato) if tipo == "texto" else 0
                        razon += len(dato) if tipo == "razonamiento" else 0
                        if tipo == "llamada":
                            llamadas.append(dato["name"])
                        elif tipo == "cortado":
                            llamadas.append("(CORTADA)")
                        yield (tipo, dato)
                finally:
                    consultas.append(time.time() - t)
                    anotar(f"{marca()} MODELO #{len(consultas)}: {consultas[-1]:.1f}s (primer trozo {primero or 0:.1f}s) · "
                           f"~{tokens} tok de entrada · razona {razon} car. · escribe {texto} car. · pide {llamadas or 'nada'}")

        class Trazadas(HerramientasDePrueba):
            def ejecutar(self, nombre, argumentos):
                t = time.time()
                resultado = super().ejecutar(nombre, argumentos)
                args = json.dumps(argumentos, ensure_ascii=False)[:110]
                anotar(f"{marca()} HERRAMIENTA {nombre} {args} → {time.time() - t:.1f}s, {len(resultado)} car.: "
                       f"{(resultado.splitlines() or [''])[0][:110]}")
                return resultado

        enr = Cronometro()
        enr.cfg["modo"] = "local"   # el código no sale de este equipo
        respuesta = ""
        try:
            with redirect_stdout(StringIO()):
                respuesta = Agente(herramientas=Trazadas(raiz, preguntar=lambda _: "s"), enrutador=enr).turno(pedido)
        except Exception as e:
            anotar(f"{marca()} EXCEPCIÓN {type(e).__name__}: {e}")
        total = time.time() - inicio
        anotar(f"\nTOTAL {total:.1f}s · {len(consultas)} consultas al modelo ({sum(consultas):.1f}s) · "
               f"resto {total - sum(consultas):.1f}s\n\nRESPUESTA:\n{respuesta or '(sin respuesta)'}")
        if (raiz / ".git").is_dir():
            python = venv / "python.exe"
            revisar_resultado(raiz, python if python.exists() else sys.executable, comprobar, anotar)


def main(argv):
    registro = comprobar = None
    if "--comprobar" in argv:
        i = argv.index("--comprobar")
        comprobar = Path(argv[i + 1]).resolve()
        argv = argv[:i] + argv[i + 2:]
    if "--registro" in argv:
        i = argv.index("--registro")
        registro = Path(argv[i + 1])
        registro.parent.mkdir(parents=True, exist_ok=True)
        registro.write_text("", encoding="utf-8")
        argv = argv[:i] + argv[i + 2:]
    if len(argv) != 2:
        raise SystemExit('Uso: python -m scripts.observar_agente CARPETA "pedido" [--registro ARCHIVO] [--comprobar SCRIPT]')
    consola = sys.stdout

    def anotar(linea):
        print(linea, file=consola, flush=True)
        if registro:
            with registro.open("a", encoding="utf-8") as f:
                f.write(linea + "\n")

    anotar(f"PROYECTO: {argv[0]}\nPEDIDO: {argv[1]}\n")
    observar(Path(argv[0]).resolve(), argv[1], anotar, comprobar)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main(sys.argv[1:])
