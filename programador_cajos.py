# cajos programador: interfaz pixel-art (sapito en el pantano) y flujo minimalista estilo Claude Code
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
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

os.environ["TORCH_LOGS"] = "-all"

MAX_RESULTADO = 6000
MAX_PASOS = 12
PUERTO_SERVIDOR = 8765
URL_SERVIDOR = f"http://127.0.0.1:{PUERTO_SERVIDOR}"
IGNORAR = {".git", ".venv", "venv", "node_modules", "__pycache__", ".idea", ".vscode", "dist", "build", ".cajos_backups"}
ARCHIVO_CONSUMO = Path.home() / ".cajos_consumo.json"
ARCHIVO_MODELOS = Path.home() / ".cajos_modelos.json"

MODELOS_BASE = [
    ("Qwen/Qwen2.5-Coder-7B-Instruct", "Qwen 2.5 Coder 7B (principal, 4-bit)"),
    ("Qwen/Qwen2.5-Coder-3B-Instruct", "Qwen 2.5 Coder 3B (ultrarrápido)"),
    ("cajos", "cajos (tu modelo propio con LoRA)"),
]

COMANDOS_LECTURA_GIT = re.compile(
    r"^\s*git\s+(status|diff|log|show|branch|rev-parse)(\s|$)"
)

os.system("")
NEGRITA, FIN = "\033[1m", "\033[0m"


# ---------------------------------------------------------------- sistema de temas (Oscuro / Claro / Violeta)

TEMAS = {
    "oscuro": {
        "nombre": "Oscuro",
        "primario": "\033[38;5;75m",
        "acento": "\033[38;5;114m",
        "mascota": "\033[38;5;82m",
        "aviso": "\033[38;5;221m",
        "error": "\033[38;5;203m",
        "tenue": "\033[38;5;244m",
        "texto": "\033[97m",
        "diff_add": "\033[48;5;22m\033[97m",
        "diff_del": "\033[48;5;52m\033[97m",
    },
    "claro": {
        "nombre": "Claro",
        "primario": "\033[38;5;25m",
        "acento": "\033[38;5;28m",
        "mascota": "\033[38;5;34m",
        "aviso": "\033[38;5;130m",
        "error": "\033[38;5;160m",
        "tenue": "\033[38;5;240m",
        "texto": "\033[30m",
        "diff_add": "\033[48;5;194m\033[30m",
        "diff_del": "\033[48;5;224m\033[30m",
    },
    "violeta": {
        "nombre": "Violeta",
        "primario": "\033[38;5;141m",
        "acento": "\033[38;5;183m",
        "mascota": "\033[38;5;177m",
        "aviso": "\033[38;5;219m",
        "error": "\033[38;5;204m",
        "tenue": "\033[38;5;103m",
        "texto": "\033[38;5;255m",
        "diff_add": "\033[48;5;23m\033[97m",
        "diff_del": "\033[48;5;53m\033[97m",
    },
}

T = TEMAS["oscuro"].copy()


def aplicar_tema(clave):
    T.clear()
    T.update(TEMAS.get(clave, TEMAS["oscuro"]))


# ---------------------------------------------------------------- registro de consumo y modelos

def registrar_consumo(tokens_in, tokens_out):
    hoy = datetime.now().strftime("%Y-%m-%d")
    datos = {}
    if ARCHIVO_CONSUMO.exists():
        try:
            datos = json.loads(ARCHIVO_CONSUMO.read_text(encoding="utf-8"))
        except Exception:
            datos = {}
    dia = datos.get(hoy, {"in": 0, "out": 0})
    dia["in"] += int(tokens_in)
    dia["out"] += int(tokens_out)
    datos[hoy] = dia
    ARCHIVO_CONSUMO.write_text(json.dumps(datos, indent=2), encoding="utf-8")


def obtener_resumen_consumo():
    if not ARCHIVO_CONSUMO.exists():
        return {"diario": (0, 0), "semanal": (0, 0), "mensual": (0, 0)}
    try:
        datos = json.loads(ARCHIVO_CONSUMO.read_text(encoding="utf-8"))
    except Exception:
        return {"diario": (0, 0), "semanal": (0, 0), "mensual": (0, 0)}

    ahora = datetime.now().date()
    d_in = d_out = s_in = s_out = m_in = m_out = 0
    for fecha_str, vals in datos.items():
        try:
            fecha = datetime.strptime(fecha_str, "%Y-%m-%d").date()
        except ValueError:
            continue
        dias_diff = (ahora - fecha).days
        if dias_diff < 0:
            continue
        tin, tout = vals.get("in", 0), vals.get("out", 0)
        if dias_diff == 0:
            d_in += tin
            d_out += tout
        if dias_diff < 7:
            s_in += tin
            s_out += tout
        if dias_diff < 30:
            m_in += tin
            m_out += tout
    return {
        "diario": (d_in, d_out),
        "semanal": (s_in, s_out),
        "mensual": (m_in, m_out),
    }


def cargar_lista_modelos():
    lista = list(MODELOS_BASE)
    if ARCHIVO_MODELOS.exists():
        try:
            extras = json.loads(ARCHIVO_MODELOS.read_text(encoding="utf-8"))
            for repo, etiqueta in extras:
                if not any(m[0] == repo for m in lista):
                    lista.append((repo, etiqueta))
        except Exception:
            pass
    return lista


def guardar_modelo_extra(repo, etiqueta):
    extras = []
    if ARCHIVO_MODELOS.exists():
        try:
            extras = json.loads(ARCHIVO_MODELOS.read_text(encoding="utf-8"))
        except Exception:
            extras = []
    if not any(m[0] == repo for m in extras):
        extras.append([repo, etiqueta])
        ARCHIVO_MODELOS.write_text(json.dumps(extras, indent=2, ensure_ascii=False), encoding="utf-8")


# ---------------------------------------------------------------- arte pixel-art: CAJOS + Sapito en el pantano

def mostrar_banner_carga():
    """Aparece inmediatamente al ejecutar 'cajos' en color morado mientras conecta o carga el modelo."""
    morado = "\033[38;5;141m"
    morado_osc = "\033[38;5;99m"
    ten = T["tenue"]
    borde = f"{morado_osc}{'─' * 66}{FIN}"

    print(f"\n  {borde}")
    print(f"    {morado}{NEGRITA} ██████╗ █████╗      ██╗ ██████╗ ███████╗{FIN}")
    print(f"    {morado}{NEGRITA}██╔════╝██╔══██╗     ██║██╔═══██╗██╔════╝{FIN}")
    print(f"    {morado}{NEGRITA}██║     ███████║     ██║██║   ██║███████╗{FIN}")
    print(f"    {morado}{NEGRITA}██║     ██╔══██║██   ██║██║   ██║╚════██║{FIN}")
    print(f"    {morado}{NEGRITA}╚██████╗██║  ██║╚█████╔╝╚██████╔╝███████║{FIN}")
    print(f"    {morado_osc} ╚═════╝╚═╝  ╚═╝ ╚════╝  ╚═════╝ ╚══════╝{FIN}   {ten}programador · v2.0{FIN}")
    print(f"  {borde}")


def mostrar_sapito_pantano():
    """Escena pixel-art del sapito verde en un pantano morado nocturno con luciérnagas."""
    sapo = "\033[38;5;82m"
    sapo_osc = "\033[38;5;34m"
    ojo = "\033[97m"
    pupila = "\033[30m"
    pantano = "\033[38;5;99m"
    niebla = "\033[38;5;141m"
    luciernaga = "\033[38;5;227m"
    borde = f"{pantano}{'─' * 66}{FIN}"

    print(f"\n  {borde}")
    print(f"     {luciernaga}✦{FIN}            {niebla}▄███▄{FIN}                        {luciernaga}✦{FIN}")
    print(f"               {pantano}▄▄█████████▄▄{FIN}      {sapo_osc}║{FIN}               {niebla}▄███▄{FIN}")
    print(f"        {sapo}▄██▄{FIN}   {sapo}▄██▄{FIN}               {sapo_osc}║{FIN}   {luciernaga}✦{FIN}      {pantano}▄▄█████████▄▄{FIN}")
    print(f"       {sapo}█{ojo}▀{pupila}▄{ojo}▀{sapo}█████{ojo}▀{pupila}▄{ojo}▀{sapo}█{FIN}             {sapo_osc}║{FIN}")
    print(f"       {sapo}█████████████{FIN}        {sapo_osc}║{FIN}   {sapo_osc}║{FIN}")
    print(f"       {sapo}██{sapo_osc}▀▀▀▀▀▀▀▀▀{sapo}██{FIN}        {sapo_osc}║{FIN}   {sapo_osc}║{FIN}        {luciernaga}✦{FIN}")
    print(f"      {sapo}██{FIN}  {sapo}███████{FIN}  {sapo}██{FIN}       {sapo_osc}║{FIN}   {sapo_osc}║{FIN}")
    print(f"    {sapo_osc}▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄{FIN}   {pantano}≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈{FIN}")
    print(f"  {pantano}≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈{FIN}")
    print(f"  {borde}\n")


def mostrar_cabecera_compacta(modelo_str, raiz):
    """Dibuja el sapito pixel-art compacto junto a la info del proyecto."""
    sapo = "\033[38;5;82m"
    sapo_osc = "\033[38;5;34m"
    ojo = "\033[97m"
    txt = T["texto"]
    ten = T["tenue"]
    pri = T["primario"]
    print()
    print(f"    {sapo}▄██▄{FIN}   {sapo}▄██▄{FIN}    {txt}{NEGRITA}cajos programador{FIN} {ten}({T['nombre']}){FIN}")
    print(f"   {sapo}█{ojo}▀{sapo}█████{ojo}▀{sapo}█{FIN}   {pri}{modelo_str}{FIN}")
    print(f"   {sapo}██{sapo_osc}▀▀▀▀▀▀▀{sapo}██{FIN}   {ten}{raiz}{FIN}")
    print(f"  {sapo_osc}▄▄▄▄▄▄▄▄▄▄▄▄▄{FIN}")
    print()


# ---------------------------------------------------------------- selector interactivo con flechas

def elegir_opcion(pregunta, opciones):
    """Selector visual con flechas ↑/↓, Enter o teclas rápidas (t/n) en Windows."""
    if not sys.stdin.isatty() or os.name != "nt":
        r = input(f"  {T['aviso']}❯ {pregunta} [Enter] sí / [t] sesión / [n] cancelar: {FIN}").strip().lower()
        return 1 if r.startswith("t") else 2 if r.startswith("n") else 0

    import msvcrt
    indice = 0
    print(f"  {T['texto']}{pregunta}{FIN} {T['tenue']}(↑/↓ · Enter · o pulsa [t] sesión){FIN}\n")

    def _dibujar(primera=False):
        if not primera:
            print(f"\033[{len(opciones)}A", end="")
        for i, texto in enumerate(opciones):
            if i == indice:
                print(f"\r  {T['primario']}{NEGRITA}❯ {i + 1}. {texto}{FIN}          ")
            else:
                print(f"\r    {T['tenue']}{i + 1}. {texto}{FIN}          ")

    _dibujar(primera=True)
    while True:
        tecla = msvcrt.getwch()
        if tecla in ("\r", "\n"):
            print()
            return indice
        if tecla.lower() == "t" and len(opciones) >= 2:
            print()
            return 1
        if tecla.lower() == "n":
            print()
            return len(opciones) - 1
        if tecla == "\x03":
            raise KeyboardInterrupt
        if tecla in ("\x00", "\xe0"):
            flecha = msvcrt.getwch()
            if flecha == "H":
                indice = (indice - 1) % len(opciones)
                _dibujar()
            elif flecha == "P":
                indice = (indice + 1) % len(opciones)
                _dibujar()


def confirmar_pantano_y_tema(raiz):
    """Muestra el sapito en el pantano, pregunta si el proyecto es de confiar y deja elegir tema."""
    mostrar_sapito_pantano()
    print(f"  {T['tenue']}Carpeta:{FIN} {T['texto']}{NEGRITA}{raiz}{FIN}\n")

    eleccion_proj = elegir_opcion(
        "¿Es este un proyecto de confiar?",
        [
            "Sí, es un proyecto de confiar · Continuar",
            "No, salir ahora",
        ],
    )
    if eleccion_proj != 0:
        print(f"  {T['aviso']}Operación cancelada. El sapito volvió al pantano sin tocar nada.{FIN}")
        sys.exit(0)

    eleccion_tema = elegir_opcion(
        "Elige el tema visual para el código y la terminal:",
        [
            "Modo Oscuro  · Cian y verde suave (recomendado para fondo negro)",
            "Modo Claro   · Azul marino y alto contraste (para fondo blanco)",
            "Modo Violeta · Lavanda y orquídea neón",
        ],
    )
    claves = ["oscuro", "claro", "violeta"]
    aplicar_tema(claves[eleccion_tema])


# ---------------------------------------------------------------- indicador visual en vivo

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
            print(f"\r  {T['mascota']}{frames[i % len(frames)]} {self.etiqueta}{FIN} {T['tenue']}({dt:.1f}s{extra}){FIN}   ", end="", flush=True)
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


def _es_comando_lectura_git(command):
    """Verifica si todos los subcomandos encadenados con && son de solo lectura en Git."""
    partes = [p.strip() for p in command.split("&&")]
    if not partes:
        return False
    for parte in partes:
        if any(op in parte for op in ("|", ";", ">", "<")):
            return False
        if not COMANDOS_LECTURA_GIT.match(parte):
            return False
    return True


class Herramientas:
    """Lo que el modelo puede hacer. Todas las rutas quedan dentro del proyecto."""

    def __init__(self, raiz, preguntar=None):
        self.raiz = Path(raiz).resolve()
        self.preguntar = preguntar
        self.aprobar_todo = False
        self.registro_turno = []

    def limpiar_registro_turno(self):
        self.registro_turno = []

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

        eleccion = elegir_opcion(f"¿{accion}?", [
            "Sí, aplicar este cambio",
            "Sí, aprobar toda la sesión",
            "No, cancelar proceso",
        ])
        if eleccion == 0:
            return True
        if eleccion == 1:
            self.aprobar_todo = True
            return True
        raise OperacionCancelada("Operación cancelada por el usuario.")

    def mostrar_diff_claude(self, viejo, nuevo, nombre):
        """Muestra vista previa en vivo estilo Claude Code con líneas agregadas, eliminadas y números de línea."""
        viejo_lineas = viejo.splitlines()
        nuevo_lineas = nuevo.splitlines()
        matcher = difflib.SequenceMatcher(None, viejo_lineas, nuevo_lineas)

        agregadas = 0
        eliminadas = 0
        bloques = []

        for tag, i1, i2, j1, j2 in matcher.get_opcodes():
            if tag == "equal":
                continue
            eliminadas += (i2 - i1)
            agregadas += (j2 - j1)
            ctx_antes = max(0, i1 - 2)
            ctx_despues = min(len(viejo_lineas), i2 + 2)
            bloques.append((tag, ctx_antes, i1, i2, j1, j2, ctx_despues))

        ten = T["tenue"]
        print(f"  {ten}┌─ Vista previa en {T['texto']}{NEGRITA}{nombre}{FIN} {ten}({T['acento']}+{agregadas} agregadas{ten} · {T['error']}-{eliminadas} eliminadas{ten}){FIN}")
        for tag, ctx_antes, i1, i2, j1, j2, ctx_despues in bloques:
            for idx in range(ctx_antes, i1):
                print(f"  {ten}│ {idx + 1:4} │   {viejo_lineas[idx]}{FIN}")
            for idx in range(i1, i2):
                print(f"  {ten}│ {idx + 1:4} │ {T['diff_del']} - {viejo_lineas[idx]} {FIN}")
            for idx in range(j1, j2):
                print(f"  {ten}│ {idx + 1:4} │ {T['diff_add']} + {nuevo_lineas[idx]} {FIN}")
            for idx in range(i2, ctx_despues):
                print(f"  {ten}│ {idx + 1:4} │   {viejo_lineas[idx]}{FIN}")
            print(f"  {ten}├──────────────────────────────────────────────────────────{FIN}")
        print(f"  {ten}└─ Total en {nombre}: {T['acento']}+{agregadas}{ten} / {T['error']}-{eliminadas} líneas{FIN}")
        return agregadas, eliminadas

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
        inicio = time.perf_counter()
        lineas = p.read_text(encoding="utf-8", errors="replace").splitlines()
        desde = max(int(start_line or 1), 1)
        hasta = min(int(end_line or len(lineas)), len(lineas))
        cuerpo = "\n".join(f"{i:4}| {lineas[i - 1]}" for i in range(desde, hasta + 1))
        dt = time.perf_counter() - inicio
        rango = f" (líneas {desde}-{hasta})" if (start_line != 1 or end_line is not None) else ""
        print(f"  {T['primario']}● Read({NEGRITA}{self.relativa(p)}{rango}{FIN}{T['primario']}){FIN}")
        print(f"  {T['tenue']}  ⎿ Leídas {hasta - desde + 1} de {len(lineas)} líneas ({dt:.1f}s){FIN}")
        return (
            f"Archivo: {self.relativa(p)} (líneas {desde}-{hasta} de {len(lineas)})\n"
            f"[CONTENIDO DEL ARCHIVO: usa estas líneas para investigar y modificar el código. "
            f"No respondas con un resumen si el usuario pidió realizar cambios. "
            f"Localiza el bloque exacto y utiliza edit_file para modificarlo.]\n"
            f"{cuerpo}"
        )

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
        print(f"  {T['primario']}● Search({NEGRITA}{pattern}{FIN}{T['primario']}){FIN}")
        print(f"  {T['tenue']}  ⎿ {len(hallazgos)} coincidencias encontradas{FIN}")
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
            print(f"  {T['error']}✗ Sintaxis inválida en {self.relativa(p)}: {error_sintaxis}{FIN}")
            return error_sintaxis
        existia = p.exists()
        viejo = p.read_text(encoding="utf-8", errors="replace") if existia else ""
        print(f"  {T['primario']}● {'Write' if existia else 'Create'}({self.relativa(p)}){FIN}")
        agregadas, eliminadas = self.mostrar_diff_claude(viejo, content, self.relativa(p))
        self.permiso(f"Guardar {self.relativa(p)}")
        self._respaldar(p)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
        accion = "Sobrescrito" if existia else "Creado"
        self.registro_turno.append(f"{accion} {self.relativa(p)} (+{agregadas} / -{eliminadas} líneas)")
        print(f"  {T['acento']}✓ {accion} {self.relativa(p)}{FIN}")
        return f"{accion} {self.relativa(p)} (+{agregadas} agregadas, -{eliminadas} eliminadas)."

    def edit_file(self, path, old_text, new_text):
        p = self.ruta(path)
        viejo = p.read_text(encoding="utf-8")
        veces = viejo.count(old_text) if old_text else 0
        if veces == 0:
            print(f"  {T['error']}✗ No se encontró el bloque exacto en {self.relativa(p)}{FIN}")
            return "Error: old_text no aparece en el archivo. Usa read_file y copia el texto exacto."
        if veces > 1:
            return f"Error: old_text aparece {veces} veces. Incluye más líneas alrededor para que sea único."
        nuevo = viejo.replace(old_text, new_text, 1)
        error_sintaxis = self._validar_python(p, nuevo)
        if error_sintaxis:
            print(f"  {T['error']}✗ Error de sintaxis detectado antes de guardar{FIN}")
            return error_sintaxis
        print(f"  {T['primario']}● Update({self.relativa(p)}){FIN}")
        agregadas, eliminadas = self.mostrar_diff_claude(viejo, nuevo, self.relativa(p))
        self.permiso(f"Aplicar el cambio en {self.relativa(p)}")
        self._respaldar(p)
        p.write_text(nuevo, encoding="utf-8")
        self.registro_turno.append(f"Editado {self.relativa(p)} (+{agregadas} / -{eliminadas} líneas)")
        print(f"  {T['acento']}✓ Editado {self.relativa(p)}{FIN}")
        return f"Editado {self.relativa(p)} (+{agregadas} agregadas, -{eliminadas} eliminadas)."

    def git_sync(self, message=""):
        """Inspecciona y sincroniza Git sin shell. Primera llamada sin mensaje = diagnóstico;
        segunda llamada con mensaje = commit + push. También sube commits locales pendientes.
        """
        def git(*args, timeout=60):
            return subprocess.run(
                ["git", *args], cwd=self.raiz, capture_output=True,
                text=True, encoding="utf-8", errors="replace", timeout=timeout,
                shell=False,
            )

        def salida(r):
            return (r.stdout or "").strip()

        # Detectar el repositorio real; self.raiz puede ser una subcarpeta del repo.
        raiz_repo = git("rev-parse", "--show-toplevel")
        if raiz_repo.returncode != 0:
            return "ERROR_GIT: Esta carpeta no pertenece a un repositorio Git. " + (raiz_repo.stderr or "").strip()
        raiz_real = Path(salida(raiz_repo)).resolve()

        rama = git("branch", "--show-current")
        nombre_rama = salida(rama)
        if not nombre_rama:
            return "ERROR_GIT: HEAD está separado (detached HEAD). Cambia a una rama antes de hacer commit/push."

        remoto = git("remote", "get-url", "origin")
        if remoto.returncode != 0:
            return "ERROR_GIT: No existe un remoto llamado 'origin'. Configúralo con git remote add origin URL."

        estado = git("status", "--porcelain=v1", "--untracked-files=all")
        if estado.returncode != 0:
            return "ERROR_GIT: No se pudo consultar git status: " + (estado.stderr or "").strip()
        lineas_estado = [line for line in salida(estado).splitlines() if line.strip()]

        if lineas_estado and not message.strip():
            detalle = "\n".join(lineas_estado[:100])
            if len(lineas_estado) > 100:
                detalle += f"\n... y {len(lineas_estado) - 100} archivos más."
            return (
                f"CAMBIOS_DETECTADOS: {len(lineas_estado)} entradas en {raiz_real}\n"
                f"Rama: {nombre_rama}\n{detalle}\n\n"
                "No se ha modificado nada todavía. Ahora llama otra vez a git_sync con un mensaje "
                "de commit descriptivo en el argumento message."
            )

        # Si el árbol está limpio, comprobar si hay commits locales que todavía no se han subido.
        if not lineas_estado:
            upstream = git("rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}")
            if upstream.returncode == 0:
                pendientes = git("rev-list", "--count", "@{u}..HEAD")
                if pendientes.returncode == 0 and salida(pendientes) == "0":
                    return (
                        f"GIT_LIMPIO: No hay cambios ni commits pendientes de subir. "
                        f"Repositorio: {raiz_real}; rama: {nombre_rama}."
                    )
            # Sin upstream o con commits ahead: intentar publicar HEAD.
            self.permiso(f"Hacer push de los commits locales de la rama {nombre_rama} a origin")
            push = git("push", "-u", "origin", "HEAD", timeout=120)
            if push.returncode != 0:
                return "ERROR_PUSH: " + ((push.stderr or push.stdout).strip() or "Git push falló sin mensaje.")
            detalle_push = salida(push) or "Everything up-to-date"
            self.registro_turno.append(f"Push de commits locales: {nombre_rama} → origin")
            return f"PUSH_OK: {detalle_push}\nRama: {nombre_rama}; repositorio: {raiz_real}."

        # Hay cambios de trabajo. No permitir commit sin mensaje para evitar mensajes vacíos.
        if not message.strip():
            return "CAMBIOS_DETECTADOS: Hay cambios, pero falta el mensaje de commit."

        self.permiso(f"Hacer commit de {len(lineas_estado)} entradas y push de la rama {nombre_rama}")

        agregar = git("add", "-A")
        if agregar.returncode != 0:
            return "ERROR_GIT_ADD: " + (agregar.stderr or agregar.stdout).strip()

        # Revalidar tras staging para evitar decir que se hizo commit si no hay nada staged.
        staged = git("diff", "--cached", "--name-status")
        if staged.returncode != 0:
            return "ERROR_GIT: No se pudieron revisar los cambios preparados: " + (staged.stderr or "").strip()
        if not salida(staged):
            return "SIN_CAMBIOS_PARA_COMMIT: Git no detecta cambios preparados después de git add -A."

        commit = git("commit", "-m", message.strip())
        if commit.returncode != 0:
            return "ERROR_COMMIT: " + ((commit.stderr or commit.stdout).strip() or "Git commit falló sin mensaje.")

        push = git("push", "-u", "origin", "HEAD", timeout=120)
        if push.returncode != 0:
            return (
                "COMMIT_OK_PUSH_ERROR: El commit se creó correctamente, pero el push falló. "
                "No vuelvas a crear otro commit; corrige el error y ejecuta git_sync otra vez.\n"
                + ((push.stderr or push.stdout).strip() or "Git push falló sin mensaje.")
            )

        commit_hash = git("rev-parse", "--short", "HEAD")
        resumen_commit = salida(commit).splitlines()[0] if salida(commit) else "Commit creado"
        self.registro_turno.append(f"Commit {salida(commit_hash)} y push de {nombre_rama} a origin")
        return (
            f"COMMIT_Y_PUSH_OK: {resumen_commit}\n"
            f"Hash: {salida(commit_hash)}\nRama: {nombre_rama}\n"
            f"Repositorio: {raiz_real}\n{salida(push) or 'Push completado.'}"
        )

    def run_command(self, command):
        command = re.sub(r"""(git\s+commit\s+.*?-m\s+)'([^']*)'""", r'\1"\2"', command)
        es_lectura = _es_comando_lectura_git(command)
        print(f"  {T['primario']}● Bash({NEGRITA}{command}{FIN}{T['primario']}){FIN}")
        if not es_lectura:
            self.permiso("Ejecutar este comando")
        with Temporizador(f"Ejecutando: {command[:40]}") as t:
            try:
                r = subprocess.run(command, shell=True, cwd=self.raiz, capture_output=True, timeout=120,
                                   text=True, encoding="utf-8", errors="replace")
            except subprocess.TimeoutExpired:
                print(f"  {T['error']}✗ Tiempo agotado (>120s){FIN}")
                return "Error: el comando tardó más de 120 s y se canceló."
        salida = (r.stdout + r.stderr).strip() or "(sin salida)"
        if r.returncode == 0:
            resumen = salida.splitlines()[0][:80] if salida != "(sin salida)" else "sin salida"
            if not es_lectura:
                self.registro_turno.append(f"Comando: `{command}`")
            print(f"  {T['tenue']}  ⎿ {resumen} ({t.segundos:.1f}s){FIN}")
            return f"ÉXITO (código 0, {t.segundos:.1f}s):\n{salida}"
        else:
            print(f"  {T['error']}  ⎿ Error código {r.returncode} ({t.segundos:.1f}s){FIN}")
            for linea in salida.splitlines()[-6:]:
                print(f"     {T['error']}│ {linea}{FIN}")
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
            print(f"  {T['error']}✗ Error en {nombre}: {e}{FIN}")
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
    esquema("git_sync", "Diagnostica Git y realiza commit/push de forma fiable. Primera llamada sin message inspecciona; segunda llamada con message hace commit y push. Si no hay cambios, detecta commits locales pendientes y los sube.",
            {"message": ("string", "Mensaje descriptivo del commit; omitir o dejar vacío para diagnosticar primero")}, []),
    esquema("run_command", "Ejecuta comandos en Windows cmd.exe (git, python, etc.).",
            {"command": ("string", "El comando exacto a ejecutar")}, ["command"]),
]
NOMBRES = [e["function"]["name"] for e in ESQUEMAS]


# ---------------------------------------------------------------- llamadas del modelo

LLAMADA = re.compile(r"<tool_call>\s*(.*?)\s*(?:</tool_call>|$)", re.S)
SUELTA = re.compile(r'\{\s*"name"\s*:\s*"(' + "|".join(NOMBRES) + r')"')


def _parsear_objeto_llamada(fragmento):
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
        bash = re.search(r"```(?:bash|sh|cmd|powershell)?\s*\n(.*?)\n```", texto, re.S)
        if bash:
            cmds = " && ".join(l.strip() for l in bash.group(1).splitlines() if l.strip() and not l.strip().startswith("#"))
            if cmds:
                limpio = texto[:bash.start()].strip()
                return limpio, [{"name": "run_command", "arguments": {"command": cmds}}]
        return texto.strip(), []
    llamada = _parsear_objeto_llamada(texto[m.start():])
    limpio = re.sub(r"```\w*\s*$", "", texto[:m.start()]).strip()
    return limpio, [llamada]


INICIO_LLAMADA = re.compile(r'<tool_call>|(?:```\w*\s*)?' + SUELTA.pattern)
RESERVA = 60


class ImpresorEnVivo:
    """Imprime la respuesta con el punto minimalista '● ' estilo Claude Code (sin decir 'cajos >')."""

    def __init__(self, temporizador=None):
        self.pendiente = ""
        self.callado = False
        self.temporizador = temporizador
        self.imprimio_algo = False

    def _detener_reloj(self):
        if self.temporizador and not self.imprimio_algo:
            self.temporizador.__exit__()
            print(f"  {T['texto']}{NEGRITA}●{FIN} {T['texto']}", end="", flush=True)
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
        if self.temporizador and not self.imprimio_algo:
            self.temporizador.__exit__()
        if not self.callado and self.pendiente.strip():
            if not self.imprimio_algo:
                print(f"  {T['texto']}{NEGRITA}●{FIN} {T['texto']}", end="", flush=True)
                self.imprimio_algo = True
            print(self.pendiente.rstrip() + FIN)


# ---------------------------------------------------------------- el agente

SISTEMA = """Eres cajos, un agente de programación senior que trabaja directamente en el proyecto, con un flujo de terminal inspirado en Claude Code.
Proyecto: {raiz}
Sistema: Windows (cmd.exe). Archivos de la raíz del proyecto:
{listado}

REGLA PRINCIPAL: cuando el usuario pide un cambio, haz el cambio en los archivos. No te limites a explicar cómo hacerlo ni entregues código para que el usuario lo copie.

FLUJO DE TRABAJO:
1. INVESTIGAR: identifica el archivo y lee únicamente las partes necesarias con read_file o search. No supongas cómo está escrito el código.
2. MODIFICAR: usa edit_file para cambios puntuales y write_file solo cuando crear o reescribir el archivo completo sea necesario. Respeta el estilo y la arquitectura existentes.
3. MOSTRAR CAMBIOS: las herramientas muestran el diff en la terminal. No vuelvas a copiar el diff completo en tu respuesta.
4. VERIFICAR: ejecuta una prueba o comprobación pertinente con run_command cuando sea posible. Si no puedes verificar, dilo claramente.
5. RESPONDER: termina con un resumen breve: qué hiciste, archivos modificados y resultado de las pruebas. No escribas ensayos ni repitas el código.

REGLAS:
- Si el usuario pide revisar o explicar, lee primero el archivo y responde con un máximo de 5 puntos concretos. No vuelques el archivo.
- Si el usuario pide corregir, mejorar, crear, modificar o refactorizar, ejecuta los cambios con las herramientas disponibles.
- Nunca afirmes que cambiaste, guardaste o probaste algo si la herramienta no confirmó esa acción.
- No inventes herramientas ni llamadas. Usa exactamente las herramientas disponibles.
- Para cambios pequeños, conserva intacto todo lo que no sea necesario modificar.
- En Windows cmd.exe, usa comillas dobles ("...") para argumentos con espacios.

FORMATO DE RESPUESTA FINAL:
Hecho: [resultado en una frase].
Archivos: [nombres y cambios principales].
Pruebas: [resultado real o “no ejecutadas”].

GIT:
- Para commit/push usa SIEMPRE git_sync; no ejecutes comandos Git manuales para este flujo.
- Primera llamada: git_sync sin argumento message.
- Si devuelve CAMBIOS_DETECTADOS, redacta un mensaje corto y descriptivo y vuelve a llamar git_sync con message.
- Si devuelve GIT_LIMPIO, informa que no hay cambios ni commits pendientes.
- Solo afirma que hubo commit y push si devuelve COMMIT_Y_PUSH_OK. Si devuelve error, explica el error real.
"""


def leer_memoria(raiz):
    f = Path(raiz) / "CAJOS.md"
    return "\n\nInstrucciones del proyecto (CAJOS.md):\n" + f.read_text(encoding="utf-8")[:3000] if f.exists() else ""


INTENCIONES = [
    (re.compile(r"\b(commit\w*|comit\w*|push\w*|pushe\w*|subir|sube|github)\b", re.I),
     '\n[INSTRUCCIÓN GIT OBLIGATORIA:\n'
     '1) Llama directamente a <tool_call>{"name": "git_sync", "arguments": {}}</tool_call>.\n'
     '2) Si devuelve CAMBIOS_DETECTADOS, crea un mensaje descriptivo y llama a <tool_call>{"name": "git_sync", "arguments": {"message": "feat: descripción breve"}}</tool_call>.\n'
     '3) Si devuelve GIT_LIMPIO, informa que no hay cambios ni commits locales pendientes. Si devuelve PUSH_OK o COMMIT_Y_PUSH_OK, informa el resultado exacto. Nunca concluyas que no hay cambios sin leer la respuesta de git_sync.]'),

    (re.compile(r"\b(test\w*|pruebas?|comprueba)\b", re.I),
     '\n[INSTRUCCIÓN: No escribas bloques de código. Emite directamente: <tool_call>{"name": "run_command", "arguments": {"command": "python -m unittest test_programador.py"}}</tool_call>]'),
    (re.compile(r"\b(qué cambi\w*|que cambi\w*|últimos cambios|ultimos cambios|qué se hizo|que se hizo|estado git|diferencias)\b", re.I),
     '\n[INSTRUCCIÓN: Emite directamente: <tool_call>{"name": "run_command", "arguments": {"command": "git status -s && git show --stat HEAD"}}</tool_call>]'),
    (re.compile(r"\b(revisa\w*|analiza\w*|explica\w*|audita\w*|lee\w*)\b", re.I),
     '\n[INSTRUCCIÓN: Investiga el archivo con read_file y responde con un máximo de 5 puntos breves. No copies el código ni hagas un análisis extenso. Si el usuario solicita corregir o mejorar algo, ejecuta las modificaciones con edit_file o write_file.]'),
    (re.compile(r"\b(reorganiza\w*|crea\w*|edita\w*|modifica\w*|cambia\w*|mueve\w*|refactor\w*|elimina\w*|borra\w*|arregla\w*)\b", re.I),
     '\n[INSTRUCCIÓN: Prohibido escribir bloques de código inventados en el chat. Llama directamente a la herramienta correspondiente usando <tool_call>{"name": "...", "arguments": {...}}</tool_call>.]'),
]


def enriquecer_orden(texto):
    extra = ""
    for patron, guia in INTENCIONES:
        if patron.search(texto):
            extra += guia
    return texto + extra


class Agente:
    def __init__(self, generar, herramientas, contador_tokens=None, limite_contexto=32768):
        self.generar = generar
        self.h = herramientas
        self.contador_tokens = contador_tokens
        self.limite_contexto = limite_contexto
        self.reiniciar()

    def _contar_tokens_mensajes(self, mensajes):
        if self.contador_tokens:
            try:
                return self.contador_tokens({"mensajes": mensajes})
            except Exception:
                pass
        return sum(len(str(m.get("content", ""))) for m in mensajes) // 4

    def _contar_tokens_texto(self, texto):
        if self.contador_tokens:
            try:
                return self.contador_tokens({"texto": texto})
            except Exception:
                pass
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

    def _turno_git_directo(self, texto):
        """Ejecuta commit/push de forma determinista; no depende de que el LLM encadene herramientas."""
        patron_git = re.compile(
            r"\b(commit\w*|comit\w*|push\w*|pushe\w*|subir|sube|github)\b",
            re.I,
        )
        if not patron_git.search(texto):
            return False

        inicio = time.perf_counter()
        self.mensajes.append({"role": "user", "content": texto})
        print(f"  {T['tenue']}● Ejecutando sincronización Git directa...{FIN}")

        try:
            resultado = self.h.ejecutar("git_sync", {})
            print(f"  {T['texto']}● <tool_response>{FIN}")
            print(resultado)

            if resultado.startswith("CAMBIOS_DETECTADOS:"):
                # La intención explícita del usuario autoriza preparar commit y push;
                # git_sync conserva la confirmación interactiva antes de modificar/publicar.
                resultado = self.h.ejecutar(
                    "git_sync",
                    {"message": "chore: sincroniza cambios del proyecto"},
                )
                print(f"  {T['texto']}● <tool_response>{FIN}")
                print(resultado)

        except OperacionCancelada:
            resultado = "Operación Git cancelada por el usuario."
            print(f"  {T['error']}✗ {resultado}{FIN}")
        except Exception as e:
            resultado = f"ERROR_GIT: {type(e).__name__}: {e}"
            print(f"  {T['error']}✗ {resultado}{FIN}")

        self.mensajes.append({
            "role": "assistant",
            "content": f"Resultado de la operación Git solicitada: {resultado}",
        })
        print(
            f"{T['tenue']}  Operación Git ({time.perf_counter() - inicio:.1f}s){FIN}"
        )
        return True

    def turno(self, texto):
        self._compactar_memoria()
        self.h.limpiar_registro_turno()
        if self._turno_git_directo(texto):
            return ""
        orden = enriquecer_orden(texto)
        requiere_herramienta = "[INSTRUCCIÓN" in orden
        uso_herramienta = False
        self.mensajes.append({"role": "user", "content": orden})

        inicio_turno = time.perf_counter()
        tok_in_turno = 0
        tok_out_turno = 0
        reloj = None

        try:
            for _ in range(MAX_PASOS):
                tok_in = self._contar_tokens_mensajes(self.mensajes)
                tok_in_turno += tok_in
                self.total_entrada += tok_in

                reloj = Temporizador("Pensando", contar_tokens=True)
                reloj.__enter__()
                impresor, respuesta = ImpresorEnVivo(reloj), ""
                try:
                    for trozo in self.generar(self.mensajes):
                        reloj.tokens += 1
                        impresor(trozo)
                        respuesta += trozo
                except KeyboardInterrupt:
                    impresor.terminar()
                    reloj = None
                    tok_out = self._contar_tokens_texto(respuesta)
                    tok_out_turno += tok_out
                    self.total_salida += tok_out
                    print(f"\n  {T['aviso']}(interrumpido){FIN}")
                    self._imprimir_resumen_turno(tok_in_turno, tok_out_turno, time.perf_counter() - inicio_turno)
                    return ""

                impresor.terminar()
                reloj = None

                tok_out = self._contar_tokens_texto(respuesta)
                tok_out_turno += tok_out
                self.total_salida += tok_out

                limpio, llamadas = extraer_llamadas(respuesta)

                if not llamadas:
                    if requiere_herramienta and not uso_herramienta:
                        self.mensajes.append({"role": "assistant", "content": respuesta.strip()})
                        self.mensajes.append({"role": "user", "content": "ERROR: No ejecutaste ninguna herramienta. Emite <tool_call> ahora."})
                        continue
                    if limpio and not impresor.imprimio_algo:
                        print(f"  {T['texto']}{NEGRITA}●{FIN} {T['texto']}{limpio}{FIN}")
                    self.mensajes.append({"role": "assistant", "content": respuesta.strip()})
                    self._imprimir_resumen_turno(tok_in_turno, tok_out_turno, time.perf_counter() - inicio_turno)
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
                            print(f"  {T['error']}✗ Proceso cancelado por ti.{FIN}")
                            self.mensajes.append({"role": "tool", "content": "El usuario canceló toda la operación."})
                            self._imprimir_resumen_turno(tok_in_turno, tok_out_turno, time.perf_counter() - inicio_turno)
                            return ""
                    self.mensajes.append({"role": "tool", "content": resultado})

            print(f"  {T['aviso']}(me detengo tras {MAX_PASOS} pasos; dime si sigo){FIN}")
            self._imprimir_resumen_turno(tok_in_turno, tok_out_turno, time.perf_counter() - inicio_turno)
            return ""
        finally:
            if reloj is not None:
                reloj.__exit__()

    def _imprimir_resumen_turno(self, tok_in, tok_out, segundos):
        registrar_consumo(tok_in, tok_out)
        if self.h.registro_turno:
            print(f"\n  {T['primario']}{NEGRITA}Cambios realizados{FIN}")
            for item in self.h.registro_turno:
                print(f"    {T['acento']}•{FIN} {T['texto']}{item}{FIN}")

        ctx_actual = self._contar_tokens_mensajes(self.mensajes)
        pct = min(100, int((ctx_actual / self.limite_contexto) * 100))
        color_ctx = T["error"] if pct >= 80 else T["aviso"] if pct >= 55 else T["tenue"]
        print(
            f"{T['tenue']}  {tok_in:,} in · {tok_out:,} out ({segundos:.1f}s) · "
            f"Sesión {self.total_entrada + self.total_salida:,} tok · "
            f"{color_ctx}Contexto {ctx_actual:,}/{self.limite_contexto:,} ({pct}%){FIN}"
        )


# ---------------------------------------------------------------- arranque y conexión al servidor

MODELO_POR_DEFECTO = "Qwen/Qwen2.5-Coder-7B-Instruct"


def cargar_modelo(nombre):
    import torch
    dispositivo = "cuda" if torch.cuda.is_available() else "cpu"
    if nombre == "cajos":
        from cajos import cargar_cajos
        return cargar_cajos(dispositivo)
    from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
    tok = AutoTokenizer.from_pretrained(nombre)

    usar_4bit = False
    if dispositivo == "cuda" and any(t in nombre.lower() for t in ("7b", "8b", "9b", "12b", "14b", "15b", "16b")):
        vram_gb = torch.cuda.get_device_properties(0).total_memory / (1024 ** 3)
        usar_4bit = vram_gb <= 10.5

    if usar_4bit:
        bnb_config = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_compute_dtype=torch.float16,
            bnb_4bit_use_double_quant=True,
        )
        modelo = AutoModelForCausalLM.from_pretrained(
            nombre,
            quantization_config=bnb_config,
            attn_implementation="eager",
            device_map="auto",
        )
    else:
        modelo = AutoModelForCausalLM.from_pretrained(
            nombre,
            dtype=torch.float16,
            attn_implementation="eager",
            device_map=dispositivo,
        )
    modelo.eval()
    return modelo, tok


def servidor_activo():
    try:
        with urllib.request.urlopen(f"{URL_SERVIDOR}/salud", timeout=0.4) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception:
        return None


def iniciar_servidor_segundo_plano(modelo):
    """Lanza servidor_cajos.py oculto en segundo plano usando el mismo Python del entorno virtual."""
    carpeta_cajos = Path(__file__).resolve().parent
    script_srv = carpeta_cajos / "servidor_cajos.py"
    if not script_srv.exists():
        return False

    py_exe = Path(sys.executable)
    pythonw = py_exe.with_name("pythonw.exe")
    ejecutable = str(pythonw if pythonw.exists() else py_exe)

    flags = 0
    if os.name == "nt":
        flags = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW

    log_srv = Path.home() / ".cajos_servidor.log"
    with open(log_srv, "a", encoding="utf-8") as f_log:
        subprocess.Popen(
            [ejecutable, str(script_srv), "--modelo", modelo],
            cwd=str(carpeta_cajos),
            stdout=f_log,
            stderr=f_log,
            stdin=subprocess.DEVNULL,
            creationflags=flags,
            close_fds=True,
        )
    return True


def conectar_servidor(max_tokens):
    def generar_remoto(mensajes):
        datos = json.dumps({
            "mensajes": mensajes,
            "temperatura": 0.2,
            "max_tokens": max_tokens,
        }).encode("utf-8")
        req = urllib.request.Request(
            f"{URL_SERVIDOR}/generar",
            data=datos,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=180) as resp:
            for linea in resp:
                if not linea.strip():
                    continue
                evento = json.loads(linea.decode("utf-8"))
                if "error" in evento:
                    raise RuntimeError(evento["error"])
                if "trozo" in evento:
                    yield evento["trozo"]

    def contar_remoto(payload):
        datos = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            f"{URL_SERVIDOR}/contar_tokens",
            data=datos,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=2) as resp:
            return json.loads(resp.read().decode("utf-8"))["tokens"]

    return generar_remoto, contar_remoto


def cambiar_modelo_servidor(nuevo_modelo):
    datos = json.dumps({"modelo": nuevo_modelo}).encode("utf-8")
    req = urllib.request.Request(
        f"{URL_SERVIDOR}/cambiar_modelo",
        data=datos,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=300) as resp:
        return json.loads(resp.read().decode("utf-8"))


def apagar_servidor():
    try:
        req = urllib.request.Request(f"{URL_SERVIDOR}/apagar", data=b"{}", method="POST")
        with urllib.request.urlopen(req, timeout=2) as resp:
            return json.loads(resp.read().decode("utf-8")).get("ok", False)
    except Exception:
        return False


def leer_entrada_claude():
    """Dibuja la barra de entrada minimalista con '>' entre líneas horizontales."""
    ten = T["tenue"]
    txt = T["texto"]
    linea = f"  {ten}{'─' * 62}{FIN}"
    print(f"\n{linea}")
    texto = input(f"  {txt}{NEGRITA}>{FIN} {txt}").strip()
    if os.name == "nt":
        import msvcrt
        extra = []
        while msvcrt.kbhit():
            ch = msvcrt.getwch()
            if ch not in ("\r", "\n"):
                extra.append(ch)
            else:
                extra.append(" ")
        if extra:
            texto = (texto + " " + "".join(extra)).strip()
    print(f"{FIN}{linea}")
    print(f"  {ten}/modelo · /consumo · /tema · /nuevo · /apagar · /salir{FIN}\n")
    return texto


def main():
    ap = argparse.ArgumentParser(description="cajos programador: asistente de código en la terminal")
    ap.add_argument("proyecto", nargs="?", default=".", help="carpeta del proyecto (por defecto, la actual)")
    ap.add_argument("--modelo", default=MODELO_POR_DEFECTO,
                    help=f"modelo de Hugging Face o 'cajos' para tu LoRA (por defecto {MODELO_POR_DEFECTO})")
    ap.add_argument("--max-tokens", type=int, default=1500, help="longitud máxima de cada respuesta")
    ap.add_argument("--local", action="store_true", help="fuerza carga directa sin usar el servidor")
    a = ap.parse_args()

    raiz = Path(a.proyecto).resolve()
    if not raiz.is_dir():
        sys.exit(f"No existe la carpeta {raiz}")

    # 1. Banner gigante CAJOS en morado mientras carga o conecta
    mostrar_banner_carga()

    info_srv = None if a.local else servidor_activo()
    if not a.local and not (info_srv and info_srv.get("ok")):
        if iniciar_servidor_segundo_plano(a.modelo):
            with Temporizador("Iniciando servidor en GPU por primera vez"):
                for _ in range(120):
                    time.sleep(0.5)
                    info_srv = servidor_activo()
                    if info_srv and info_srv.get("ok"):
                        break

    if info_srv and info_srv.get("ok"):
        with Temporizador("Conectando al servidor local en GPU"):
            time.sleep(0.35)
        generar, contador_tokens = conectar_servidor(a.max_tokens)
        limite_ctx = info_srv.get("limite_contexto", 32768)
        modelo_str = f"{info_srv.get('modelo')} · Servidor local"
    else:
        print(f"  {T['tenue']}Cargando {'cajos (Qwen2.5-1.5B + LoRA)' if a.modelo == 'cajos' else a.modelo} en GPU…{FIN}")
        modelo, tok = cargar_modelo(a.modelo)
        from cajos import generar_en_vivo

        def generar(mensajes):
            return generar_en_vivo(modelo, tok, mensajes, temperatura=0.2, max_tokens=a.max_tokens, herramientas=ESQUEMAS)

        def contador_tokens(payload):
            if "mensajes" in payload:
                return len(tok.encode(tok.apply_chat_template(payload["mensajes"], tokenize=False)))
            return len(tok.encode(payload.get("texto", "")))

        limite_ctx = getattr(tok, "model_max_length", 32768)
        if limite_ctx > 131072:
            limite_ctx = 32768
        modelo_str = f"{a.modelo} · GPU directa"

    # 2. Sapito en el pantano morado/verde preguntando si el proyecto es de confiar
    confirmar_pantano_y_tema(raiz)

    agente = Agente(generar, Herramientas(raiz), contador_tokens=contador_tokens, limite_contexto=limite_ctx)
    mostrar_cabecera_compacta(modelo_str, raiz)

    while True:
        try:
            texto = leer_entrada_claude()
        except (EOFError, KeyboardInterrupt):
            break
        if texto in ("/salir", "salir", "/exit"):
            break
        if texto == "/apagar":
            if apagar_servidor():
                print(f"  {T['acento']}● Servidor apagado y VRAM liberada.{FIN}")
                break
            print(f"  {T['aviso']}● El servidor ya estaba apagado o estás en modo directo.{FIN}")
            continue
        if texto == "/consumo":
            r = obtener_resumen_consumo()
            ses_in, ses_out = agente.total_entrada, agente.total_salida
            d_in, d_out = r["diario"]
            s_in, s_out = r["semanal"]
            m_in, m_out = r["mensual"]
            print(f"  {T['primario']}{NEGRITA}📊 Consumo de Tokens{FIN}")
            print(f"    {T['texto']}Sesión actual : {ses_in + ses_out:,} tok {T['tenue']}({ses_in:,} in · {ses_out:,} out){FIN}")
            print(f"    {T['texto']}Hoy (diario)  : {d_in + d_out:,} tok {T['tenue']}({d_in:,} in · {d_out:,} out){FIN}")
            print(f"    {T['texto']}Últimos 7 días: {s_in + s_out:,} tok {T['tenue']}({s_in:,} in · {s_out:,} out){FIN}")
            print(f"    {T['texto']}Últimos 30 d. : {m_in + m_out:,} tok {T['tenue']}({m_in:,} in · {m_out:,} out){FIN}")
            continue
        if texto == "/modelo":
            modelos_disponibles = cargar_lista_modelos()
            opciones_menu = [etiqueta for _, etiqueta in modelos_disponibles] + [
                "+ Añadir otro modelo de Hugging Face..."
            ]
            eleccion = elegir_opcion("Selecciona el modelo a cargar en GPU:", opciones_menu)

            if eleccion == len(modelos_disponibles):
                repo = input(f"  {T['primario']}❯ ID de Hugging Face (ej. Qwen/Qwen2.5-Coder-14B-Instruct): {FIN}").strip()
                if not repo:
                    print(f"  {T['aviso']}● Cancelado.{FIN}")
                    continue
                etiqueta = input(f"  {T['tenue']}❯ Nombre corto para el menú (Enter para usar el ID): {FIN}").strip() or repo
                guardar_modelo_extra(repo, etiqueta)
                nuevo_nombre = repo
            else:
                nuevo_nombre = modelos_disponibles[eleccion][0]

            if info_srv and info_srv.get("ok"):
                with Temporizador(f"Cambiando servidor a {nuevo_nombre}"):
                    res = cambiar_modelo_servidor(nuevo_nombre)
                agente.limite_contexto = res.get("limite_contexto", 32768)
                modelo_str = f"{res.get('modelo')} · Servidor local"
            else:
                with Temporizador(f"Cargando {nuevo_nombre} en GPU"):
                    modelo, tok = cargar_modelo(nuevo_nombre)
                from cajos import generar_en_vivo
                agente.generar = lambda msgs: generar_en_vivo(
                    modelo, tok, msgs, temperatura=0.2, max_tokens=a.max_tokens, herramientas=ESQUEMAS
                )
                modelo_str = f"{nuevo_nombre} · GPU directa"
            mostrar_cabecera_compacta(modelo_str, raiz)
            continue
        if texto == "/tema":
            eleccion = elegir_opcion("Selecciona el tema visual:", [
                "Modo Oscuro",
                "Modo Claro",
                "Modo Violeta",
            ])
            aplicar_tema(["oscuro", "claro", "violeta"][eleccion])
            mostrar_cabecera_compacta(modelo_str, raiz)
            continue
        if texto == "/nuevo":
            agente.reiniciar()
            print(f"  {T['acento']}● Conversación reiniciada.{FIN}")
            continue
        if texto in ("/estado", "/status"):
            ctx = agente._contar_tokens_mensajes(agente.mensajes)
            pct = min(100, int((ctx / agente.limite_contexto) * 100))
            print(
                f"  {T['tenue']}● Contexto: {ctx:,} / {agente.limite_contexto:,} tokens ({pct}%) · "
                f"Sesión: {agente.total_entrada:,} in + {agente.total_salida:,} out{FIN}"
            )
            continue
        if texto in ("/ayuda", "/help"):
            print(f"  {T['tenue']}Comandos: /modelo, /consumo, /tema, /nuevo, /estado, /apagar, /salir{FIN}")
            continue
        if texto:
            agente.turno(texto)
    print(f"  {T['tenue']}🐸 Hasta luego.{FIN}")


if __name__ == "__main__":
    main()