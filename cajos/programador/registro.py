# Registro local del consumo de tokens y de la lista de modelos de Hugging Face del usuario.
import json
from datetime import datetime
from pathlib import Path

ARCHIVO_CONSUMO = Path.home() / ".cajos_consumo.json"
ARCHIVO_MODELOS = Path.home() / ".cajos_modelos.json"

MODELOS_BASE = [
    ("Qwen/Qwen2.5-Coder-7B-Instruct", "Qwen 2.5 Coder 7B (4-bit)"),
    ("Qwen/Qwen2.5-Coder-3B-Instruct", "Qwen 2.5 Coder 3B (ultrarrápido)"),
    ("cajos", "cajos (tu modelo propio con LoRA)"),
]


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
    vacio = {"diario": (0, 0), "semanal": (0, 0), "mensual": (0, 0)}
    if not ARCHIVO_CONSUMO.exists():
        return vacio
    try:
        datos = json.loads(ARCHIVO_CONSUMO.read_text(encoding="utf-8"))
    except Exception:
        return vacio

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
    return {"diario": (d_in, d_out), "semanal": (s_in, s_out), "mensual": (m_in, m_out)}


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
