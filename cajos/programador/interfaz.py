# interfaz.py: todo lo visual de cajos programador (colores ANSI, banners, selectores, reloj).
# No contiene lógica del agente: solo dibuja en la terminal y lee teclas.
import json
import os
import sys
import threading
import time
from pathlib import Path

os.system("")   # activa los colores ANSI en la consola de Windows
# Con la salida redirigida Windows usa cp1252, que no tiene "●" ni "✓": se sustituyen en vez de romper la herramienta.
for _flujo in (sys.stdout, sys.stderr):
    if hasattr(_flujo, "reconfigure"):
        _flujo.reconfigure(errors="replace")
NEGRITA, FIN = "\033[1m", "\033[0m"
AYUDA_COMANDOS = "/ayuda · /skills · /tareas · /modelo · /modo · /nube · /consumo · /tema · /nuevo · /apagar · /salir   ·   !texto = usar la nube"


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


# Preferencias que se recuerdan entre sesiones para que `cajos` arranque sin hacer preguntas repetidas.
ARCHIVO_UI = Path.home() / ".cajos_ui.json"


def leer_ui():
    try:
        datos = json.loads(ARCHIVO_UI.read_text(encoding="utf-8"))
        return datos if isinstance(datos, dict) else {}
    except (OSError, ValueError):
        return {}


def guardar_ui(**cambios):
    datos = leer_ui()
    datos.update(cambios)
    try:
        ARCHIVO_UI.write_text(json.dumps(datos, indent=2, ensure_ascii=False), encoding="utf-8")
    except OSError:
        pass   # sin permisos de escritura: se volverá a preguntar, pero no es un error


def recordar_tema(clave):
    """Aplica el tema y lo guarda para las próximas sesiones."""
    aplicar_tema(clave)
    guardar_ui(tema=clave)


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
    print(f"    {morado_osc} ╚═════╝╚═╝  ╚═╝ ╚════╝  ╚═════╝ ╚══════╝{FIN}   {ten}programador · v3.0{FIN}")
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

def elegir_opcion(pregunta, opciones, atajos=False, cancelar=None):
    """Selector visual con flechas ↑/↓ y Enter. Las teclas 1-9 saltan a esa opción.
    Con atajos=True (menús de permiso de 3 opciones) también sirven [t] = sesión y [n] = cancelar.
    Con `cancelar` (índice de la opción segura), sin consola solo Enter, "s"/"sí" o el número aprueban."""
    if not sys.stdin.isatty() or os.name != "nt":
        if atajos and len(opciones) == 3:
            r = input(f"  {T['aviso']}❯ {pregunta} [Enter] sí / [t] sesión / [n] cancelar: {FIN}").strip().lower()
            return 1 if r.startswith("t") else 2 if r.startswith("n") else 0
        for i, texto in enumerate(opciones, 1):
            print(f"    {i}. {texto}")
        r = input(f"  {T['aviso']}❯ {pregunta} [1-{len(opciones)}, Enter = 1]: {FIN}").strip()
        if r.isdigit() and 1 <= int(r) <= len(opciones):
            return int(r) - 1
        if cancelar is not None and r.lower() not in ("", "s", "si", "sí", "y"):
            return cancelar
        return 0

    import msvcrt
    indice = 0
    ayuda = "↑/↓ · Enter" + (" · [t] sesión · [n] cancelar" if atajos and len(opciones) == 3 else "")
    print(f"  {T['texto']}{pregunta}{FIN} {T['tenue']}({ayuda}){FIN}\n")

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
        if tecla.isdigit() and 1 <= int(tecla) <= len(opciones):
            print()
            return int(tecla) - 1
        if atajos and len(opciones) == 3:
            if tecla.lower() == "t":
                print()
                return 1
            if tecla.lower() == "n":
                print()
                return 2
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
    """Aplica el tema guardado (oscuro la primera vez; se cambia con /tema) y pregunta si el proyecto es de confiar
    solo la primera vez que entras en una carpeta: después la recuerda y `cajos` arranca sin preguntas."""
    ui = leer_ui()
    aplicar_tema(ui.get("tema") or "oscuro")
    clave_carpeta = str(Path(raiz).resolve()).lower()
    confiables = [str(c).lower() for c in ui.get("confiables", [])]
    if clave_carpeta in confiables:
        return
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

    guardar_ui(confiables=sorted(set(confiables) | {clave_carpeta}))
    print(f"  {T['tenue']}Carpeta recordada: no volveré a preguntar aquí. Cambia el tema cuando quieras con /tema.{FIN}")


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


# ---------------------------------------------------------------- barra de entrada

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
    print(f"  {ten}{AYUDA_COMANDOS}{FIN}\n")
    return texto
