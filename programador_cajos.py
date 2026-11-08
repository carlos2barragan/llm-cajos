# cajos programador: un asistente de código en la terminal, al estilo de Claude Code,
# con tu propio modelo. Lee y busca en los archivos del proyecto, los edita y ejecuta
# comandos; todo lo que cambia algo te pide permiso antes.
#
# Uso:
#   python programador_cajos.py                    # proyecto = carpeta actual
#   python programador_cajos.py C:\ruta\proyecto   # otro proyecto
#   python programador_cajos.py --modelo cajos     # tu LoRA (1.5B: charla, pero casi no usa herramientas)
#   cajos-code.bat                                 # lo mismo desde cualquier carpeta
#
# Cómo funciona (el "bucle agente"): el modelo responde; si en su respuesta pide una
# herramienta con <tool_call>{...}</tool_call>, la ejecutamos, le devolvemos el resultado
# y vuelve a pensar, hasta que contesta sin pedir nada más.
import argparse
import difflib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

MAX_RESULTADO = 6000      # caracteres de cada resultado que ve el modelo (su memoria es corta)
MAX_PASOS = 12            # herramientas seguidas por cada mensaje tuyo, para que no entre en bucle
IGNORAR = {".git", ".venv", "venv", "node_modules", "__pycache__", ".idea", ".vscode", "dist", "build"}

os.system("")  # activa los colores ANSI en la consola clásica de Windows
GRIS, VERDE, ROJO, AMARILLO, CIAN, FIN = "\033[90m", "\033[32m", "\033[31m", "\033[33m", "\033[36m", "\033[0m"


# ---------------------------------------------------------------- herramientas

class Herramientas:
    """Lo que el modelo puede hacer. Todas las rutas quedan dentro del proyecto."""

    def __init__(self, raiz, preguntar=input):
        self.raiz = Path(raiz).resolve()
        self.preguntar = preguntar      # se sustituye en los tests
        self.aprobar_todo = False

    # --- utilidades

    def ruta(self, texto):
        """Convierte la ruta que da el modelo en una ruta real, sin dejarle salir del proyecto."""
        p = Path(texto or ".")
        p = (p if p.is_absolute() else self.raiz / p).resolve()   # resolve() también sigue symlinks
        if p != self.raiz and self.raiz not in p.parents:
            raise PermissionError(f"{texto} está fuera del proyecto ({self.raiz})")
        return p

    def relativa(self, p):
        return p.relative_to(self.raiz).as_posix() or "."

    def permiso(self, accion):
        """Pide confirmación: s = sí, n = no, t = sí a todo durante esta sesión."""
        if self.aprobar_todo:
            return True
        r = self.preguntar(f"{AMARILLO}¿{accion}? [s]í / [n]o / [t]odo: {FIN}").strip().lower()
        if r.startswith("t"):
            self.aprobar_todo = True
        return r.startswith(("s", "y", "t"))

    def mostrar_diff(self, viejo, nuevo, nombre):
        lineas = difflib.unified_diff(viejo.splitlines(), nuevo.splitlines(), f"a/{nombre}", f"b/{nombre}", lineterm="")
        for l in lineas:
            color = VERDE if l.startswith("+") else ROJO if l.startswith("-") else CIAN if l.startswith("@@") else GRIS
            print(f"{color}{l}{FIN}")

    # --- lo que ve el modelo

    def read_file(self, path, start_line=1, end_line=None):
        p = self.ruta(path)
        lineas = p.read_text(encoding="utf-8", errors="replace").splitlines()
        desde = max(int(start_line or 1), 1)
        hasta = min(int(end_line or len(lineas)), len(lineas))
        cuerpo = "\n".join(f"{i:4}| {lineas[i - 1]}" for i in range(desde, hasta + 1))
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
        """Busca un texto o regex en los archivos de texto del proyecto (como grep)."""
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
                continue   # binarios y archivos ilegibles
            for n, linea in enumerate(texto.splitlines(), 1):
                if rx.search(linea):
                    hallazgos.append(f"{self.relativa(f)}:{n}: {linea.strip()[:200]}")
                    if len(hallazgos) >= 100:
                        return "\n".join(hallazgos) + "\n(… hay más, afina la búsqueda)"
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
        viejo = p.read_text(encoding="utf-8", errors="replace") if p.exists() else ""
        print(f"{CIAN}✏️  {'Sobrescribir' if p.exists() else 'Crear'} {self.relativa(p)}{FIN}")
        self.mostrar_diff(viejo, content, self.relativa(p))
        if not self.permiso(f"Guardar {self.relativa(p)}"):
            return "El usuario rechazó el cambio. Pregúntale qué quiere hacer distinto."
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
        return f"Guardado {self.relativa(p)} ({len(content.splitlines())} líneas)."

    def edit_file(self, path, old_text, new_text):
        """Cambia un trozo exacto del archivo por otro. old_text debe aparecer una sola vez."""
        p = self.ruta(path)
        viejo = p.read_text(encoding="utf-8")
        veces = viejo.count(old_text) if old_text else 0
        if veces == 0:
            return "Error: old_text no aparece en el archivo. Usa read_file y copia el texto exacto."
        if veces > 1:
            return f"Error: old_text aparece {veces} veces. Incluye más líneas alrededor para que sea único."
        nuevo = viejo.replace(old_text, new_text, 1)
        print(f"{CIAN}✏️  Editar {self.relativa(p)}{FIN}")
        self.mostrar_diff(viejo, nuevo, self.relativa(p))
        if not self.permiso(f"Aplicar el cambio en {self.relativa(p)}"):
            return "El usuario rechazó el cambio. Pregúntale qué quiere hacer distinto."
        p.write_text(nuevo, encoding="utf-8")
        return f"Editado {self.relativa(p)}."

    def run_command(self, command):
        print(f"{CIAN}💻 {command}{FIN}")
        if not self.permiso("Ejecutar este comando"):
            return "El usuario no dejó ejecutar el comando."
        try:
            r = subprocess.run(command, shell=True, cwd=self.raiz, capture_output=True, timeout=120,
                               text=True, encoding="utf-8", errors="replace")
        except subprocess.TimeoutExpired:
            return "Error: el comando tardó más de 120 s y se canceló."
        salida = (r.stdout + r.stderr).strip() or "(sin salida)"
        print(f"{GRIS}{recortar(salida, 1500)}{FIN}")
        return f"Código de salida {r.returncode}\n{salida}"

    def ejecutar(self, nombre, argumentos):
        """Llama a una herramienta por su nombre y convierte cualquier fallo en un texto para el modelo."""
        funcion = getattr(self, nombre, None) if nombre in NOMBRES else None
        if funcion is None:
            return f"Error: no existe la herramienta {nombre}. Disponibles: {', '.join(NOMBRES)}"
        try:
            return recortar(str(funcion(**argumentos)), MAX_RESULTADO)
        except TypeError as e:
            return f"Error en los argumentos de {nombre}: {e}"
        except Exception as e:   # archivo inexistente, fuera del proyecto, permisos…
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
    esquema("run_command", "Ejecuta un comando de Windows (cmd) en la carpeta del proyecto, p. ej. python test.py o git status.",
            {"command": ("string", "El comando a ejecutar")}, ["command"]),
]
NOMBRES = [e["function"]["name"] for e in ESQUEMAS]


# ---------------------------------------------------------------- llamadas del modelo

LLAMADA = re.compile(r"<tool_call>\s*(.*?)\s*(?:</tool_call>|$)", re.S)


def extraer_llamadas(texto):
    """Saca las llamadas a herramientas de la respuesta del modelo. Devuelve (texto_limpio, llamadas)."""
    llamadas = []
    for bloque in LLAMADA.findall(texto):
        try:
            datos = json.loads(bloque)
        except json.JSONDecodeError:
            # los modelos pequeños a veces añaden basura detrás del JSON: nos quedamos con el primer objeto
            try:
                datos, _ = json.JSONDecoder().raw_decode(bloque[bloque.find("{"):])
            except (json.JSONDecodeError, ValueError):
                llamadas.append({"name": "_invalida", "arguments": {}, "crudo": bloque})
                continue
        argumentos = datos.get("arguments") or {}
        if isinstance(argumentos, str):   # a veces vienen como texto JSON
            try:
                argumentos = json.loads(argumentos)
            except json.JSONDecodeError:
                argumentos = {}
        llamadas.append({"name": datos.get("name", ""), "arguments": argumentos})
    if llamadas:
        return texto.split("<tool_call>")[0].strip(), llamadas
    return extraer_llamadas_sueltas(texto)


SUELTA = re.compile(r'\{\s*"name"\s*:\s*"(' + "|".join(NOMBRES) + r')"')


def extraer_llamadas_sueltas(texto):
    """Los modelos pequeños a veces escriben la llamada sin <tool_call>, p. ej. dentro de ```json.
    Aceptamos solo la primera, con el nombre de una herramienta real: el resto del plan suele ser inventado."""
    m = SUELTA.search(texto)
    if not m:
        return texto.strip(), []
    try:
        datos, _ = json.JSONDecoder().raw_decode(texto[m.start():])
    except json.JSONDecodeError:
        return texto.strip(), []
    argumentos = datos.get("arguments") if isinstance(datos.get("arguments"), dict) else {}
    limpio = re.sub(r"```\w*\s*$", "", texto[:m.start()]).strip()
    return limpio, [{"name": datos["name"], "arguments": argumentos}]


INICIO_LLAMADA = re.compile(r'<tool_call>|(?:```\w*\s*)?' + SUELTA.pattern)
RESERVA = 60   # caracteres que se guardan sin imprimir por si ahí empieza una llamada partida en trozos


class ImpresorEnVivo:
    """Imprime el streaming del modelo, pero esconde las llamadas a herramientas (las mostramos nosotros)."""

    def __init__(self):
        self.pendiente = ""
        self.callado = False

    def __call__(self, trozo):
        if self.callado:
            return
        self.pendiente += trozo
        m = INICIO_LLAMADA.search(self.pendiente)
        if m:
            print(self.pendiente[:m.start()].rstrip(), end="", flush=True)
            self.callado = True
            return
        seguro = len(self.pendiente) - RESERVA
        if seguro > 0:
            print(self.pendiente[:seguro], end="", flush=True)
            self.pendiente = self.pendiente[seguro:]

    def terminar(self):
        if not self.callado:
            print(self.pendiente, end="", flush=True)
        print()


# ---------------------------------------------------------------- el agente

SISTEMA = """Eres cajos, un asistente de programación que trabaja en la terminal del usuario.
Proyecto: {raiz}
Sistema: Windows. Archivos de la raíz del proyecto:
{listado}

Reglas:
- Responde en español, breve y directo. Usa bloques ```lenguaje para el código.
- Para mirar el proyecto usa list_dir, search y read_file. No inventes el contenido de un archivo: léelo.
- Para cambiar código usa edit_file (cambios pequeños) o write_file (archivos nuevos). Lee el archivo antes de editarlo.
- Para probar algo usa run_command. El usuario aprueba cada cambio y cada comando.
- Llama a una herramienta cada vez y espera su resultado. Cuando termines, explica qué hiciste."""


def leer_memoria(raiz):
    """Como CLAUDE.md: si el proyecto tiene CAJOS.md, sus instrucciones van al prompt."""
    f = Path(raiz) / "CAJOS.md"
    return "\n\nInstrucciones del proyecto (CAJOS.md):\n" + f.read_text(encoding="utf-8")[:3000] if f.exists() else ""


class Agente:
    def __init__(self, generar, herramientas):
        self.generar = generar            # función(mensajes) -> iterador de trozos de texto
        self.h = herramientas
        self.reiniciar()

    def reiniciar(self):
        listado = recortar(self.h.list_dir("."), 1500)
        sistema = SISTEMA.format(raiz=self.h.raiz, listado=listado) + leer_memoria(self.h.raiz)
        self.mensajes = [{"role": "system", "content": sistema}]

    def turno(self, texto):
        """Un mensaje del usuario: piensa, usa herramientas las veces que haga falta y contesta."""
        self.mensajes.append({"role": "user", "content": texto})
        for _ in range(MAX_PASOS):
            print(f"{VERDE}cajos >{FIN} ", end="", flush=True)
            impresor, respuesta = ImpresorEnVivo(), ""
            for trozo in self.generar(self.mensajes):
                impresor(trozo)
                respuesta += trozo
            impresor.terminar()
            limpio, llamadas = extraer_llamadas(respuesta)
            if not llamadas:
                self.mensajes.append({"role": "assistant", "content": respuesta.strip()})
                return respuesta.strip()
            self.mensajes.append({"role": "assistant", "content": limpio, "tool_calls": [
                {"type": "function", "function": {"name": l["name"], "arguments": l["arguments"]}} for l in llamadas]})
            for l in llamadas:
                if l["name"] == "_invalida":
                    resultado = "Error: la llamada no era JSON válido. Formato: {\"name\": ..., \"arguments\": {...}}"
                else:
                    args = ", ".join(f"{k}={recortar(str(v), 60)!r}" for k, v in l["arguments"].items())
                    print(f"{GRIS}🔧 {l['name']}({args}){FIN}")
                    resultado = self.h.ejecutar(l["name"], l["arguments"])
                self.mensajes.append({"role": "tool", "content": resultado})
        print(f"{AMARILLO}(me detengo tras {MAX_PASOS} pasos; dime si sigo){FIN}")
        return ""


# ---------------------------------------------------------------- arranque

# Por defecto un Qwen especializado en código de 3B: cabe en 8 GB de VRAM y sí sabe usar
# herramientas. Con 1.5B (cajos o el Qwen base) se probó y habla de editar pero nunca edita.
MODELO_POR_DEFECTO = "Qwen/Qwen2.5-Coder-3B-Instruct"


def cargar_modelo(nombre):
    """'cajos' = tu Qwen 1.5B + LoRA. Cualquier otro nombre = un modelo instruct de Hugging Face."""
    import torch
    dispositivo = "cuda" if torch.cuda.is_available() else "cpu"
    if nombre == "cajos":
        from cajos import cargar_cajos
        return cargar_cajos(dispositivo)
    from transformers import AutoModelForCausalLM, AutoTokenizer
    tok = AutoTokenizer.from_pretrained(nombre)
    modelo = AutoModelForCausalLM.from_pretrained(nombre, dtype=torch.bfloat16, device_map=dispositivo)
    modelo.eval()
    return modelo, tok


AYUDA = """Comandos: /ayuda, /nuevo (borra la conversación), /salir
Escribe lo que necesites: "explícame main.py", "añade un test para suma()", "ejecuta los tests"…
Cuando cajos quiera cambiar algo o ejecutar un comando te preguntará: s (sí), n (no), t (sí a todo)."""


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

    agente = Agente(generar, Herramientas(raiz))
    print(f"🤖 {CIAN}cajos programador{FIN} en {raiz}\n{GRIS}{AYUDA}{FIN}")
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
