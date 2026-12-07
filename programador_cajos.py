# cajos programador: asistente de código en la terminal al estilo Claude Code
import argparse
import ast
import difflib
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from datetime import datetime
from pathlib import Path

MAX_RESULTADO = 4000
MAX_PASOS = 12
IGNORAR = {".git", ".venv", "venv", "node_modules", "__pycache__", ".idea", ".vscode", "dist", "build", ".cajos_backups"}

os.system("")
GRIS, VERDE, ROJO, AMARILLO, CIAN, NEGRITA, FIN = (
    "\033[90m", "\033[32m", "\033[31m", "\033[33m", "\033[36m", "\033[1m", "\033[0m"
)


# ---------------------------------------------------------------- selector interactivo con flechas

def elegir_opcion(pregunta, opciones):
    """Selector visual con flechas ↑/↓ y Enter en Windows (fallback a input si no es TTY)."""
    if not sys.stdin.isatty() or os.name != "nt":
        r = input(f"{AMARILLO}  ❯ ¿{pregunta}? [Enter] sí / [t] sesión / [n] cancelar: {FIN}").strip().lower()
        return 1 if r.startswith("t") else 2 if r.startswith("n") else 0

    import msvcrt
    indice = 0
    print(f"{AMARILLO}  ❯ ¿{pregunta}?{FIN} {GRIS}(↑/↓ mover · Enter confirmar){FIN}")

    def _dibujar(primera=False):
        if not primera:
            print(f"\033[{len(opciones)}A", end="")
        for i, texto in enumerate(opciones):
            if i == indice:
                print(f"\r    {VERDE}{NEGRITA}● {texto}{FIN}          ")
            else:
                print(f"\r    {GRIS}○ {texto}{FIN}          ")

    _dibujar(primera=True)
    while True:
        tecla = msvcrt.getwch()
        if tecla in ("\r", "\n"):
            return indice
        if tecla == "\x03":  # Ctrl+C
            raise KeyboardInterrupt
        if tecla in ("\x00", "\xe0"):
            flecha = msvcrt.getwch()
            if flecha == "H":      # Arriba
                indice = (indice - 1) % len(opciones)
                _dibujar()
            elif flecha == "P":    # Abajo
                indice = (indice + 1) % len(opciones)
                _dibujar()


# ---------------------------------------------------------------- indicador visual estilo Claude Code

class Temporizador:
    """Muestra en una sola línea el estado actual, segundos y tokens generados."""

    def __init__(self, etiqueta, contar_tokens=False):
        self.etiqueta = etiqueta
        self.contar_tokens = contar_tokens
        self.tokens = 0
        self.inicio = time.perf_counter()
        self._parar = threading.Event()
        self._hilo = threading.Thread(target=self._animar, daemon=True)

    def _animar(self):
        frames = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"]
        i = 0
        while not self._parar.is_set():
            dt = time.perf_counter() - self.inicio
            extra = f" · {self.tokens} tok" if self.contar_tokens and self.tokens > 0 else ""
            print(f"\r{CIAN}{frames[i % len(frames)]} {self.etiqueta}{FIN} {GRIS}({dt:.1f}s{extra}){FIN}   ", end="", flush=True)
            i += 1
            time.sleep(0.1)

    def __enter__(self):
        self._hilo.start()
        return self

    def __exit__(self, *_):
        self._parar.set()
        self._hilo.join(timeout=0.2)
        print("\r" + " " * 70 + "\r", end="", flush=True)

    @property
    def segundos(self):
        return time.perf_counter() - self.inicio


# ---------------------------------------------------------------- herramientas

class OperacionCancelada(Exception):
    """El usuario canceló toda la operación actual."""


class Herramientas:
    """Lo que el modelo puede hacer. Todas las rutas quedan dentro del proyecto."""

    def __init__(self, raiz, preguntar=None):
        self.raiz = Path(raiz).resolve()
        self.preguntar = preguntar
        self.aprobar_todo = False

    def ruta(self, texto):
        p = Path(texto or ".")
        p = (p if p.is_absolute() else self.raiz / p).resolve()
        if p != self.raiz and self.raiz not in p.parents:
            raise PermissionError(f"{texto} está fuera del proyecto ({self.raiz})")
        return p

    def relativa(self, p):
        return p.relative_to(self.raiz).as_posix() or "."

    def permiso(self, accion):
        if self.aprobar_todo:
            return True
        if self.preguntar is not None:
            r = self.preguntar(f"¿{accion}?").strip().lower()
            if r.startswith("t"):
                self.aprobar_todo = True
            if r == "" or r.startswith(("s", "y", "t")):
                return True
            raise OperacionCancelada("Operación cancelada por el usuario.")

        eleccion = elegir_opcion(accion, [
            "Sí, ejecutar este paso",
            "Sí, aprobar toda la sesión",
            "No, cancelar proceso",
        ])
        if eleccion == 0:
            return True
        if eleccion == 1:
            self.aprobar_todo = True
            return True
        raise OperacionCancelada("Operación cancelada por el usuario.")

    def mostrar_diff(self, viejo, nuevo, nombre):
        lineas = difflib.unified_diff(viejo.splitlines(), nuevo.splitlines(), f"a/{nombre}", f"b/{nombre}", lineterm="")
        for l in lineas:
            color = VERDE if l.startswith("+") else ROJO if l.startswith("-") else CIAN if l.startswith("@@") else GRIS
            print(f"  {color}{l}{FIN}")

    def _respaldar(self, p):
        if not p.exists():
            return
        carpeta_bak = self.raiz / ".cajos_backups"
        carpeta_bak.mkdir(exist_ok=True)
        marca = datetime.now().strftime("%Y%m%d_%H%M%S")
        shutil.copy2(p, carpeta_bak / f"{p.stem}_{marca}{p.suffix}.bak")

    def _validar_python(self, p, contenido):
        if p.suffix != ".py":
            return None
        try:
            ast.parse(contenido)
            return None
        except SyntaxError as e:
            return f"Error de sintaxis Python en línea {e.lineno}: {e.msg}. Corrige el código antes de guardar."

    def read_file(self, path, start_line=1, end_line=None):
        p = self.ruta(path)
        lineas = p.read_text(encoding="utf-8", errors="replace").splitlines()
        desde = max(int(start_line or 1), 1)
        hasta = min(int(end_line or len(lineas)), len(lineas))
        cuerpo = "\n".join(f"{i:4}| {lineas[i - 1]}" for i in range(desde, hasta + 1))
        print(f"  {GRIS}✓ Leído {self.relativa(p)} ({hasta - desde + 1} líneas){FIN}")
        return f"{self.relativa(p)} (líneas {desde}-{hasta} de {len(lineas)})\n{cuerpo}"

    def list_dir(self, path="."):
        p = self.ruta(path)
        filas = []
        for hijo in sorted(p.iterdir(), key=lambda h: (h.is_file(), h.name.lower())):
            if hijo.name in IGNORAR:
                continue
            filas.append(hijo.name + "/" if hijo.is_dir() else f"{hijo.name}  ({hijo.stat().st_size} bytes)")
        return "\n".join(filas) or "(carpeta vacía)"

    def search(self, pattern, path="."):
        try:
            rx = re.compile(pattern, re.I)
        except re.error:
            rx = re.compile(re.escape(pattern), re.I)
        base = self.ruta(path)
        archivos = [base] if base.is_file() else self._recorrer(base)
        hallazgos = []
        for f in archivos:
            try:
                texto = f.read_text(encoding="utf-8")
            except (UnicodeDecodeError, OSError):
                continue
            for n, linea in enumerate(texto.splitlines(), 1):
                if rx.search(linea):
                    hallazgos.append(f"{self.relativa(f)}:{n}: {linea.strip()[:200]}")
                    if len(hallazgos) >= 100:
                        return "\n".join(hallazgos) + "\n(… hay más, afina la búsqueda)"
        print(f"  {GRIS}✓ Búsqueda '{pattern}': {len(hallazgos)} coincidencias{FIN}")
        return "\n".join(hallazgos) or "Sin resultados."

    def _recorrer(self, carpeta):
        for raiz, dirs, archivos in os.walk(carpeta):
            dirs[:] = [d for d in dirs if d not in IGNORAR]
            for a in archivos:
                f = Path(raiz) / a
                if f.stat().st_size < 1_000_000:
                    yield f

    def write_file(self, path, content):
        p = self.ruta(path)
        error_sintaxis = self._validar_python(p, content)
        if error_sintaxis:
            print(f"  {ROJO}✗ Sintaxis inválida en {self.relativa(p)}: {error_sintaxis}{FIN}")
            return error_sintaxis
        viejo = p.read_text(encoding="utf-8", errors="replace") if p.exists() else ""
        print(f"  {CIAN}● {'Sobrescribir' if p.exists() else 'Crear'} {self.relativa(p)}{FIN}")
        self.mostrar_diff(viejo, content, self.relativa(p))
        self.permiso(f"Guardar {self.relativa(p)}")
        self._respaldar(p)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
        print(f"  {VERDE}✓ Guardado {self.relativa(p)}{FIN}")
        return f"Guardado {self.relativa(p)} ({len(content.splitlines())} líneas)."

    def edit_file(self, path, old_text, new_text):
        p = self.ruta(path)
        viejo = p.read_text(encoding="utf-8")
        veces = viejo.count(old_text) if old_text else 0
        if veces == 0:
            print(f"  {ROJO}✗ No se encontró el bloque exacto en {self.relativa(p)}{FIN}")
            return "Error: old_text no aparece en el archivo. Usa read_file y copia el texto exacto."
        if veces > 1:
            return f"Error: old_text aparece {veces} veces. Incluye más líneas alrededor para que sea único."
        nuevo = viejo.replace(old_text, new_text, 1)
        error_sintaxis = self._validar_python(p, nuevo)
        if error_sintaxis:
            print(f"  {ROJO}✗ Error de sintaxis detectado antes de guardar{FIN}")
            return error_sintaxis
        print(f"  {CIAN}● Editar {self.relativa(p)}{FIN}")
        self.mostrar_diff(viejo, nuevo, self.relativa(p))
        self.permiso(f"Aplicar el cambio en {self.relativa(p)}")
        self._respaldar(p)
        p.write_text(nuevo, encoding="utf-8")
        print(f"  {VERDE}✓ Editado {self.relativa(p)}{FIN}")
        return f"Editado {self.relativa(p)}."

    def run_command(self, command):
        # En Windows cmd.exe, git commit -m '...' rompe los espacios si no lleva comillas dobles
        command = re.sub(r"""(git\s+commit\s+.*?-m\s+)'([^']*)'""", r'\1"\2"', command)
        print(f"  {CIAN}● Comando:{FIN} {NEGRITA}{command}{FIN}")
        self.permiso("Ejecutar este comando")
        with Temporizador(f"Ejecutando: {command[:40]}") as t:
            try:
                r = subprocess.run(command, shell=True, cwd=self.raiz, capture_output=True, timeout=120,
                                   text=True, encoding="utf-8", errors="replace")
            except subprocess.TimeoutExpired:
                print(f"  {ROJO}✗ Tiempo agotado (>120s){FIN}")
                return "Error: el comando tardó más de 120 s y se canceló."
        salida = (r.stdout + r.stderr).strip() or "(sin salida)"
        if r.returncode == 0:
            resumen = salida.splitlines()[0][:80] if salida != "(sin salida)" else "sin salida"
            print(f"  {VERDE}✓ Listo{FIN} {GRIS}({t.segundos:.1f}s) → {resumen}{FIN}")
            return f"ÉXITO (código 0, {t.segundos:.1f}s):\n{salida}"
        else:
            print(f"  {ROJO}✗ Falló con código {r.returncode}{FIN} {GRIS}({t.segundos:.1f}s){FIN}")
            for linea in salida.splitlines()[-6:]:
                print(f"    {ROJO}│ {linea}{FIN}")
            return (
                f"ERROR (código {r.returncode}, {t.segundos:.1f}s):\n{salida}\n\n"
                "[Instrucción: El comando falló. Analiza la causa real (en Windows cmd.exe usa comillas dobles para textos con espacios), explícaselo brevemente al usuario y vuelve a ejecutar el comando corregido.]"
            )

    def ejecutar(self, nombre, argumentos):
        funcion = getattr(self, nombre, None) if nombre in NOMBRES else None
        if funcion is None:
            return f"Error: no existe la herramienta {nombre}. Disponibles: {', '.join(NOMBRES)}"
        try:
            return recortar(str(funcion(**argumentos)), MAX_RESULTADO)
        except OperacionCancelada:
            raise
        except TypeError as e:
            return f"Error en los argumentos de {nombre}: {e}"
        except Exception as e:
            print(f"  {ROJO}✗ Error en {nombre}: {e}{FIN}")
            return f"Error: {type(e).__name__}: {e}"


def recortar(texto, limite):
    return texto if len(texto) <= limite else texto[:limite] + f"\n… (recortado, {len(texto) - limite} caracteres más)"


def esquema(nombre, descripcion, propiedades, requeridos):
    return {"type": "function", "function": {"name": nombre, "description": descripcion, "parameters": {
        "type": "object", "properties": {k: {"type": t, "description": d} for k, (t, d) in propiedades.items()},
        "required": requeridos}}}


ESQUEMAS = [
    esquema("read_file", "Lee un archivo del proyecto con números de línea.",
            {"path": ("string", "Ruta relativa al proyecto"), "start_line": ("integer", "Primera línea (opcional)"),
             "end_line": ("integer", "Última línea (opcional)")}, ["path"]),
    esquema("list_dir", "Lista los archivos y carpetas de una carpeta del proyecto.",
            {"path": ("string", "Carpeta relativa al proyecto, '.' para la raíz")}, []),
    esquema("search", "Busca un texto o expresión regular en todos los archivos del proyecto.",
            {"pattern": ("string", "Texto o regex a buscar"), "path": ("string", "Carpeta o archivo donde buscar (opcional)")},
            ["pattern"]),
    esquema("write_file", "Crea un archivo nuevo o lo reemplaza entero con el contenido dado.",
            {"path": ("string", "Ruta relativa al proyecto"), "content": ("string", "Contenido completo del archivo")},
            ["path", "content"]),
    esquema("edit_file", "Reemplaza un trozo exacto de un archivo. Lee el archivo antes para copiar old_text tal cual.",
            {"path": ("string", "Ruta relativa al proyecto"), "old_text": ("string", "Texto exacto que hay ahora"),
             "new_text": ("string", "Texto que lo sustituye")}, ["path", "old_text", "new_text"]),
    esquema("run_command", "Ejecuta comandos en Windows cmd.exe (git, python, etc.).",
            {"command": ("string", "El comando exacto a ejecutar")}, ["command"]),
]
NOMBRES = [e["function"]["name"] for e in ESQUEMAS]


# ---------------------------------------------------------------- llamadas del modelo

LLAMADA = re.compile(r"<tool_call>\s*(.*?)\s*(?:</tool_call>|$)", re.S)
SUELTA = re.compile(r'\{\s*"name"\s*:\s*"(' + "|".join(NOMBRES) + r')"')


def _parsear_objeto_llamada(fragmento):
    """Intenta parsear el JSON de una herramienta; repara comillas dobles internas en run_command."""
    try:
        datos, _ = json.JSONDecoder().raw_decode(fragmento)
        argumentos = datos.get("arguments") or {}
        if isinstance(argumentos, str):
            try:
                argumentos = json.loads(argumentos)
            except json.JSONDecodeError:
                argumentos = {}
        return {"name": datos.get("name", ""), "arguments": argumentos if isinstance(argumentos, dict) else {}}
    except (json.JSONDecodeError, ValueError):
        m_nombre = SUELTA.search(fragmento)
        cmd = re.search(r'"command"\s*:\s*"(.*)"\s*\}\s*\}', fragmento, re.S)
        if m_nombre and m_nombre.group(1) == "run_command" and cmd:
            return {"name": "run_command", "arguments": {"command": cmd.group(1)}}
        return {"name": "_invalida", "arguments": {}, "crudo": fragmento}


def extraer_llamadas(texto):
    llamadas = []
    for bloque in LLAMADA.findall(texto):
        inicio = bloque.find("{")
        llamadas.append(_parsear_objeto_llamada(bloque[inicio:] if inicio != -1 else bloque))
    if llamadas:
        return texto.split("<tool_call>")[0].strip(), llamadas
    return extraer_llamadas_sueltas(texto)


def extraer_llamadas_sueltas(texto):
    m = SUELTA.search(texto)
    if not m:
        return texto.strip(), []
    llamada = _parsear_objeto_llamada(texto[m.start():])
    limpio = re.sub(r"```\w*\s*$", "", texto[:m.start()]).strip()
    return limpio, [llamada]


INICIO_LLAMADA = re.compile(r'<tool_call>|(?:```\w*\s*)?' + SUELTA.pattern)
RESERVA = 60


class ImpresorEnVivo:
    """Imprime el streaming del modelo y oculta las llamadas JSON internas."""

    def __init__(self, temporizador=None):
        self.pendiente = ""
        self.callado = False
        self.temporizador = temporizador
        self.imprimio_algo = False

    def _detener_reloj(self):
        if self.temporizador and not self.imprimio_algo:
            self.temporizador.__exit__()
            self.imprimio_algo = True

    def __call__(self, trozo):
        if self.callado:
            return
        self.pendiente += trozo
        m = INICIO_LLAMADA.search(self.pendiente)
        if m:
            texto_previo = self.pendiente[:m.start()].rstrip()
            if texto_previo:
                self._detener_reloj()
                print(texto_previo, end="", flush=True)
            self.callado = True
            return
        seguro = len(self.pendiente) - RESERVA
        if seguro > 0:
            self._detener_reloj()
            print(self.pendiente[:seguro], end="", flush=True)
            self.pendiente = self.pendiente[seguro:]

    def terminar(self):
        self._detener_reloj()
        if not self.callado and self.pendiente.strip():
            print(self.pendiente.rstrip(), end="", flush=True)
            print()


# ---------------------------------------------------------------- el agente

SISTEMA = """Eres cajos, un ingeniero de software senior en la terminal con herramientas reales: read_file, list_dir, search, edit_file, write_file y run_command.
Proyecto: {raiz}
Sistema: Windows (cmd.exe). Archivos de la raíz del proyecto:
{listado}

Cómo debes razonar y trabajar:
- Piensa paso a paso antes de actuar: lee los archivos relevantes con read_file antes de proponer o aplicar cambios.
- Habla de forma natural, directa y técnica en español (como Claude Code), sin plantillas robóticas.
- NUNCA digas que ejecutaste algo o cambiaste un archivo si no llamaste primero a la herramienta correspondiente.
- En Windows cmd.exe, usa SIEMPRE comillas dobles ("...") para argumentos con espacios (ej: git commit -m "mensaje").
- Si un comando falla, lee el error real, corrige el comando y vuelve a ejecutarlo tú mismo en lugar de pedirle al usuario que lo haga.
- Para tareas de varios pasos (revisar, editar, probar, commit y push), ejecuta todos los pasos seguidos hasta terminar."""


def leer_memoria(raiz):
    f = Path(raiz) / "CAJOS.md"
    return "\n\nInstrucciones del proyecto (CAJOS.md):\n" + f.read_text(encoding="utf-8")[:3000] if f.exists() else ""


INTENCIONES = [
    (re.compile(r"\b(commit\w*|comit\w*|push\w*|pushe\w*|subir|sube|github)\b", re.I),
     '\n[OBLIGATORIO: Completa toda la operación Git usando run_command paso a paso sin detenerte hasta hacer el push: 1) "git status" y "git diff --stat"; 2) "git add . && git commit -m \\"Actualización del proyecto\\""; 3) "git push -u origin HEAD".]'),
    (re.compile(r"\b(test\w*|pruebas?|comprueba)\b", re.I),
     "\n[OBLIGATORIO: Usa run_command para ejecutar 'python -m unittest test_programador.py' y si falla algún test, explica exactamente cuál falló y por qué.]"),
    (re.compile(r"\b(qué cambié|que cambie|estado git|diferencias)\b", re.I),
     "\n[OBLIGATORIO: Usa run_command con 'git status' y 'git diff' y resume los cambios reales.]"),
]


def enriquecer_orden(texto):
    extra = ""
    for patron, guia in INTENCIONES:
        if patron.search(texto):
            extra += guia
    return texto + extra


class Agente:
    def __init__(self, generar, herramientas, tok=None):
        self.generar = generar
        self.h = herramientas
        self.tok = tok
        self.limite_contexto = getattr(tok, "model_max_length", 32768) if tok else 32768
        if self.limite_contexto > 131072:
            self.limite_contexto = 32768
        self.reiniciar()

    def _contar_tokens_mensajes(self, mensajes):
        if self.tok:
            try:
                texto = self.tok.apply_chat_template(mensajes, tokenize=False)
                return len(self.tok.encode(texto))
            except Exception:
                pass
        return sum(len(str(m.get("content", ""))) for m in mensajes) // 4

    def _contar_tokens_texto(self, texto):
        if self.tok:
            return len(self.tok.encode(texto))
        return max(1, len(texto) // 4)

    def reiniciar(self):
        listado = recortar(self.h.list_dir("."), 1500)
        sistema = SISTEMA.format(raiz=self.h.raiz, listado=listado) + leer_memoria(self.h.raiz)
        self.mensajes = [{"role": "system", "content": sistema}]
        self.total_entrada = 0
        self.total_salida = 0

    def _compactar_memoria(self):
        if len(self.mensajes) <= 18:
            return
        for m in self.mensajes[1:-8]:
            if m["role"] == "tool" and len(m["content"]) > 600:
                m["content"] = m["content"][:500] + "\n… (resultado antiguo compactado)"

    def turno(self, texto):
        self._compactar_memoria()
        orden = enriquecer_orden(texto)
        requiere_herramienta = "[OBLIGATORIO:" in orden
        uso_herramienta = False
        self.mensajes.append({"role": "user", "content": orden})

        inicio_turno = time.perf_counter()
        tok_in_turno = 0
        tok_out_turno = 0

        for _ in range(MAX_PASOS):
            tok_in = self._contar_tokens_mensajes(self.mensajes)
            tok_in_turno += tok_in
            self.total_entrada += tok_in

            reloj = Temporizador("Pensando", contar_tokens=True)
            reloj.__enter__()
            impresor, respuesta = ImpresorEnVivo(reloj), ""
            for trozo in self.generar(self.mensajes):
                reloj.tokens += 1
                impresor(trozo)
                respuesta += trozo
            impresor.terminar()

            tok_out = self._contar_tokens_texto(respuesta)
            tok_out_turno += tok_out
            self.total_salida += tok_out

            limpio, llamadas = extraer_llamadas(respuesta)

            if not llamadas:
                if requiere_herramienta and not uso_herramienta:
                    self.mensajes.append({"role": "assistant", "content": respuesta.strip()})
                    self.mensajes.append({"role": "user", "content": "ERROR: No ejecutaste ninguna herramienta. Llama ahora a la herramienta correspondiente."})
                    continue
                if limpio:
                    print(f"{VERDE}cajos >{FIN} {limpio}")
                self.mensajes.append({"role": "assistant", "content": respuesta.strip()})
                self._imprimir_uso(tok_in_turno, tok_out_turno, time.perf_counter() - inicio_turno)
                return respuesta.strip()

            uso_herramienta = True
            self.mensajes.append({"role": "assistant", "content": limpio, "tool_calls": [
                {"type": "function", "function": {"name": l["name"], "arguments": l["arguments"]}} for l in llamadas]})
            for l in llamadas:
                if l["name"] == "_invalida":
                    resultado = "Error: JSON inválido. Asegúrate de cerrar todas las llaves."
                else:
                    try:
                        resultado = self.h.ejecutar(l["name"], l["arguments"])
                    except OperacionCancelada:
                        print(f"  {ROJO}✗ Proceso cancelado por ti.{FIN}")
                        self.mensajes.append({"role": "tool", "content": "El usuario canceló toda la operación."})
                        self._imprimir_uso(tok_in_turno, tok_out_turno, time.perf_counter() - inicio_turno)
                        return ""
                self.mensajes.append({"role": "tool", "content": resultado})

        print(f"{AMARILLO}(me detengo tras {MAX_PASOS} pasos; dime si sigo){FIN}")
        return ""

    def _imprimir_uso(self, tok_in, tok_out, segundos):
        ctx_actual = self._contar_tokens_mensajes(self.mensajes)
        pct = min(100, int((ctx_actual / self.limite_contexto) * 100))
        color_ctx = ROJO if pct >= 80 else AMARILLO if pct >= 55 else GRIS
        print(
            f"{GRIS}  📊 Turno: {tok_in:,} in · {tok_out:,} out ({segundos:.1f}s) | "
            f"Sesión: {self.total_entrada + self.total_salida:,} tok | "
            f"{color_ctx}Contexto: {ctx_actual:,}/{self.limite_contexto:,} ({pct}%){FIN}"
        )


# ---------------------------------------------------------------- arranque

MODELO_POR_DEFECTO = "Qwen/Qwen2.5-Coder-3B-Instruct"


def cargar_modelo(nombre):
    import torch
    dispositivo = "cuda" if torch.cuda.is_available() else "cpu"
    if nombre == "cajos":
        from cajos import cargar_cajos
        return cargar_cajos(dispositivo)
    from transformers import AutoModelForCausalLM, AutoTokenizer
    tok = AutoTokenizer.from_pretrained(nombre)
    modelo = AutoModelForCausalLM.from_pretrained(
        nombre,
        dtype=torch.float16,
        attn_implementation="eager",
        device_map=dispositivo,
    )
    modelo.eval()
    return modelo, tok


AYUDA = """Comandos: /ayuda, /estado, /nuevo (borra la conversación), /salir
Permisos: usa las flechas ↑/↓ y Enter para elegir."""


def main():
    ap = argparse.ArgumentParser(description="cajos programador: asistente de código en la terminal")
    ap.add_argument("proyecto", nargs="?", default=".", help="carpeta del proyecto (por defecto, la actual)")
    ap.add_argument("--modelo", default=MODELO_POR_DEFECTO,
                    help=f"modelo de Hugging Face o 'cajos' para tu LoRA (por defecto {MODELO_POR_DEFECTO})")
    ap.add_argument("--max-tokens", type=int, default=1500, help="longitud máxima de cada respuesta")
    a = ap.parse_args()

    raiz = Path(a.proyecto).resolve()
    if not raiz.is_dir():
        sys.exit(f"No existe la carpeta {raiz}")
    print(f"{GRIS}Cargando {'cajos (Qwen2.5-1.5B + LoRA)' if a.modelo == 'cajos' else a.modelo}…{FIN}")
    modelo, tok = cargar_modelo(a.modelo)

    from cajos import generar_en_vivo

    def generar(mensajes):
        return generar_en_vivo(modelo, tok, mensajes, temperatura=0.2, max_tokens=a.max_tokens, herramientas=ESQUEMAS)

    agente = Agente(generar, Herramientas(raiz), tok=tok)
    print(f"\n🤖 {CIAN}{NEGRITA}cajos programador{FIN} {GRIS}({raiz}){FIN}\n{GRIS}{AYUDA}{FIN}")
    while True:
        try:
            texto = input(f"\n{CIAN}Tú >{FIN} ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if texto in ("/salir", "salir", "/exit"):
            break
        if texto == "/nuevo":
            agente.reiniciar()
            print("🧹 Conversación reiniciada.")
            continue
        if texto == "/estado":
            ctx = agente._contar_tokens_mensajes(agente.mensajes)
            pct = min(100, int((ctx / agente.limite_contexto) * 100))
            print(
                f"{GRIS}📊 Contexto actual: {ctx:,} / {agente.limite_contexto:,} tokens ({pct}%) | "
                f"Total sesión: {agente.total_entrada:,} entrada + {agente.total_salida:,} salida{FIN}"
            )
            continue
        if texto in ("/ayuda", "/help"):
            print(AYUDA)
            continue
        if texto:
            try:
                agente.turno(texto)
            except KeyboardInterrupt:
                print(f"\n{AMARILLO}(interrumpido){FIN}")
    print("👋 Hasta luego.")


if __name__ == "__main__":
    main()