# habilidades.py: las skills de cajos. Cada una es una carpeta con un SKILL.md: cabecera (name, description)
# y debajo las instrucciones. El modelo las ve en su prompt y las carga con usar_habilidad; tú las lanzas con /nombre.
# Se buscan en tres sitios y, si el nombre se repite, gana el último: incluidas -> usuario -> proyecto.
import re
from dataclasses import dataclass
from pathlib import Path

from ..rutas import SKILLS_INCLUIDAS

NOMBRE_VALIDO = re.compile(r"[a-z0-9][a-z0-9-]{0,40}")
# Comandos del chat: una skill no puede llamarse como ellos.
RESERVADOS = {"ayuda", "help", "modelo", "modo", "nube", "consumo", "tema", "nuevo", "recordar", "estado", "status",
              "apagar", "salir", "exit", "skills", "habilidades", "tareas"}
MAX_INSTRUCCIONES = 5000
MAX_INDICE = 1500


@dataclass
class Habilidad:
    nombre: str
    descripcion: str
    cuerpo: str
    origen: str   # "incluida", "usuario" o "proyecto"


def _leer(archivo, origen):
    texto = archivo.read_text(encoding="utf-8-sig", errors="replace").replace("\r\n", "\n")
    datos, cuerpo = {}, texto
    cabecera = re.match(r"---\n(.*?)\n---[ \t]*\n?(.*)", texto, re.S)
    if cabecera:
        clave = None
        for linea in cabecera.group(1).splitlines():
            par = re.match(r"([A-Za-z_-]+):\s*(.*)", linea)
            if par:
                clave = par[1].lower()
                datos[clave] = "" if par[2].strip() in (">", "|", ">-", "|-") else par[2].strip()
            elif clave and linea.startswith((" ", "\t")):
                datos[clave] = f"{datos[clave]} {linea.strip()}".strip()
        cuerpo = cabecera.group(2)
    cuerpo = cuerpo.strip()
    descripcion = datos.get("description") or (cuerpo.splitlines() or [""])[0].lstrip("# ")
    nombre = (datos.get("name") or archivo.parent.name).strip("\"' ").lower()
    return Habilidad(nombre, descripcion.strip("\"' "), cuerpo, origen)


def cargar_habilidades(raiz):
    """Todas las skills disponibles para el proyecto, por nombre. Se releen cada vez: una recién creada ya sirve."""
    carpetas = (("incluida", SKILLS_INCLUIDAS),
                ("usuario", Path.home() / ".cajos" / "skills"),
                ("proyecto", Path(raiz) / ".cajos" / "skills"))
    skills = {}
    for origen, carpeta in carpetas:
        for archivo in sorted(carpeta.glob("*/SKILL.md")):
            try:
                h = _leer(archivo, origen)
            except OSError:
                continue
            if NOMBRE_VALIDO.fullmatch(h.nombre) and h.nombre not in RESERVADOS and h.cuerpo:
                skills[h.nombre] = h
    return skills


def indice(skills):
    """Lista corta para el prompt: el contexto local es pequeño, las instrucciones se cargan solo si hacen falta."""
    filas, usado = [], 0
    for h in skills.values():
        fila = f"- {h.nombre}: {h.descripcion[:150]}"
        usado += len(fila) + 1
        if usado > MAX_INDICE:
            filas.append("- … hay más skills (el usuario las ve con /skills)")
            break
        filas.append(fila)
    return "\n".join(filas)


def instrucciones(habilidad, argumentos=""):
    cuerpo = habilidad.cuerpo
    if "$ARGUMENTS" in cuerpo:
        cuerpo = cuerpo.replace("$ARGUMENTS", argumentos)
    elif argumentos:
        cuerpo += f"\n\nArgumentos: {argumentos}"
    if len(cuerpo) > MAX_INSTRUCCIONES:
        cuerpo = cuerpo[:MAX_INSTRUCCIONES] + "\n… (skill recortada: es demasiado larga)"
    return f"SKILL {habilidad.nombre}: sigue estas instrucciones.\n{cuerpo}"


def guia_de_comando(raiz, texto):
    """Las instrucciones de la skill si el texto es `/nombre argumentos`; None si no es una skill."""
    if not texto.startswith("/"):
        return None
    nombre, _, argumentos = texto[1:].partition(" ")
    habilidad = cargar_habilidades(raiz).get(nombre.lower())
    return instrucciones(habilidad, argumentos.strip()) if habilidad else None
