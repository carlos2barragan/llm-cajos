# cajos programador: agente de código en la terminal. Modelo local (Ollama) + nube gratuita cuando hace falta.
# Aquí solo viven los comandos del chat y main(); el resto está en agente.py, arranque.py, herramientas.py,
# proveedores.py, interfaz.py, registro.py y modelo_hf.py.
import argparse
import os
import shutil
import subprocess
import sys
import traceback
from datetime import datetime
from pathlib import Path

os.environ["TORCH_LOGS"] = "-all"

from .agente import MAX_TOKENS_RESPUESTA, Agente  # noqa: E402
from .arranque import _es_ollama, configurar_nube, descripcion_activa, elegir_modelo, preparar_enrutador  # noqa: E402
from .habilidades import cargar_habilidades, guia_de_comando  # noqa: E402
from .herramientas import ESQUEMAS, Herramientas, anotar_memoria  # noqa: E402
from .interfaz import (  # noqa: E402
    FIN, NEGRITA, T, confirmar_pantano_y_tema, elegir_opcion, recordar_tema,
    Temporizador, leer_entrada_claude, mostrar_banner_carga, mostrar_cabecera_compacta,
)
from .modelo_hf import MODELO_POR_DEFECTO, cargar_modelo  # noqa: E402
from .proveedores import MODOS  # noqa: E402
from .registro import cargar_lista_modelos, guardar_modelo_extra, obtener_resumen_consumo  # noqa: E402


# ---------------------------------------------------------------- comandos del chat

def comando_modelo(enr):
    prov = enr.activo()
    if prov.tipo == "cajos_hf":
        modelos = cargar_lista_modelos()
        opciones = [etiqueta for _, etiqueta in modelos] + ["+ Añadir otro modelo de Hugging Face..."]
        eleccion = elegir_opcion("Selecciona el modelo a cargar en GPU:", opciones)
        if eleccion == len(modelos):
            repo = input(f"  {T['primario']}❯ ID de Hugging Face (ej. Qwen/Qwen2.5-Coder-14B-Instruct): {FIN}").strip()
            if not repo:
                print(f"  {T['aviso']}● Cancelado.{FIN}")
                return
            etiqueta = input(f"  {T['tenue']}❯ Nombre corto para el menú (Enter para usar el ID): {FIN}").strip() or repo
            guardar_modelo_extra(repo, etiqueta)
            nuevo = repo
        else:
            nuevo = modelos[eleccion][0]
        with Temporizador(f"Cambiando servidor a {nuevo}"):
            prov.cambiar_modelo(nuevo)
        prov.cfg["modelo"] = nuevo
    else:
        if not elegir_modelo(prov):
            return
    enr.guardar()


def comando_modo(enr):
    opciones = [
        "local  · todo en tu PC (privado, sin límites)",
        "auto   · local primero y sube a la nube si falla (recomendado)",
        "nube   · siempre la nube (más inteligente, con límites gratis)",
    ]
    actual = MODOS.index(enr.modo)
    eleccion = elegir_opcion(f"Modo actual: {MODOS[actual]}. ¿Cuál quieres?", opciones)
    enr.cfg["modo"] = MODOS[eleccion]
    if enr.cfg["modo"] != "local" and not enr.proveedor(enr.cfg["nube"]).tiene_clave():
        if not configurar_nube(enr):
            enr.cfg["modo"] = "local"
            print(f"  {T['aviso']}Sin nube configurada: me quedo en modo local.{FIN}")
    enr.guardar()


def atender_extension(agente, raiz, texto):
    """/skills, /tareas y /nombre-de-skill. Devuelve False si el texto no es ninguna extensión."""
    if texto == "/tareas":
        if agente.h.tareas:
            agente.h.mostrar_tareas()
        else:
            print(f"  {T['tenue']}No hay ningún plan en curso.{FIN}")
        return True
    if texto in ("/skills", "/habilidades"):
        print(f"  {T['primario']}{NEGRITA}Skills{FIN} {T['tenue']}(crea más con /crear-skill){FIN}")
        for h in cargar_habilidades(raiz).values():
            print(f"    {T['acento']}/{h.nombre}{FIN} {T['tenue']}({h.origen}) {h.descripcion[:90]}{FIN}")
        return True
    guia = guia_de_comando(raiz, texto)
    if guia is None:
        return False
    agente.turno(texto, guia=guia)
    return True


def main():
    ap = argparse.ArgumentParser(description="cajos programador: asistente de código en la terminal")
    ap.add_argument("proyecto", nargs="?", default=".", help="carpeta del proyecto (por defecto, la actual)")
    ap.add_argument("--modelo", help="modelo del proveedor local (ej. qwen3.5:9b) o 'cajos' / un repo de Hugging Face para el servidor HF")
    ap.add_argument("--proveedor", help="nombre del proveedor a usar (ver ~/.cajos_proveedores.json)")
    ap.add_argument("--modo", choices=MODOS, help="local = solo tu PC · auto = local y escala a la nube · nube = solo nube")
    ap.add_argument("--max-tokens", type=int, default=MAX_TOKENS_RESPUESTA, help="longitud máxima de cada respuesta")
    ap.add_argument("--local", action="store_true", help="carga un modelo de Hugging Face directamente en este proceso (sin servidor)")
    a = ap.parse_args()

    raiz = Path(a.proyecto).resolve()
    if not raiz.is_dir():
        sys.exit(f"No existe la carpeta {raiz}")

    mostrar_banner_carga()

    enr = None
    if a.local:
        nombre = a.modelo or MODELO_POR_DEFECTO
        print(f"  {T['tenue']}Cargando {'cajos (Qwen2.5-1.5B + LoRA)' if nombre == 'cajos' else nombre} en GPU…{FIN}")
        modelo, tok = cargar_modelo(nombre)
        from ..chat.nucleo import generar_en_vivo

        def generar(mensajes):
            return generar_en_vivo(modelo, tok, mensajes, temperatura=0.2, max_tokens=a.max_tokens, herramientas=ESQUEMAS)

        def contador_tokens(payload):
            if "mensajes" in payload:
                return len(tok.encode(tok.apply_chat_template(payload["mensajes"], tokenize=False)))
            return len(tok.encode(payload.get("texto", "")))

        limite_ctx = getattr(tok, "model_max_length", 32768)
        if limite_ctx > 131072:
            limite_ctx = 32768
        modelo_str = f"{nombre} · GPU directa"
    else:
        enr = preparar_enrutador(a)
        generar = contador_tokens = None
        limite_ctx = enr.activo().contexto
        modelo_str = descripcion_activa(enr)

    confirmar_pantano_y_tema(raiz)

    agente = Agente(generar, Herramientas(raiz), contador_tokens=contador_tokens, limite_contexto=limite_ctx,
                    enrutador=enr, max_tokens=a.max_tokens)
    mostrar_cabecera_compacta(modelo_str, raiz)

    while True:
        try:
            texto = leer_entrada_claude()
        except (EOFError, KeyboardInterrupt):
            break
        if texto in ("/salir", "salir", "/exit"):
            break
        if texto == "/apagar":
            if enr is None:
                print(f"  {T['aviso']}● Modo directo: se libera la VRAM al cerrar cajos.{FIN}")
                break
            prov = enr.proveedor(enr.cfg["local"])
            if prov.tipo == "cajos_hf":
                if prov.apagar():
                    print(f"  {T['acento']}● Servidor apagado y VRAM liberada.{FIN}")
                    break
                print(f"  {T['aviso']}● El servidor ya estaba apagado.{FIN}")
            elif _es_ollama(prov) and shutil.which("ollama"):
                subprocess.run(["ollama", "stop", prov.modelo], capture_output=True)
                print(f"  {T['acento']}● Modelo descargado de la VRAM.{FIN}")
                break
            else:
                print(f"  {T['aviso']}● Cierra tu servidor de modelos para liberar la VRAM.{FIN}")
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
            if enr is None:
                print(f"  {T['aviso']}● En modo --local cierra y vuelve a abrir con --modelo OTRO.{FIN}")
                continue
            comando_modelo(enr)
            modelo_str = descripcion_activa(enr)
            mostrar_cabecera_compacta(modelo_str, raiz)
            continue
        if texto == "/modo":
            if enr is None:
                print(f"  {T['aviso']}● El modo --local no usa proveedores.{FIN}")
                continue
            comando_modo(enr)
            modelo_str = descripcion_activa(enr)
            mostrar_cabecera_compacta(modelo_str, raiz)
            continue
        if texto == "/nube":
            if enr is None:
                print(f"  {T['aviso']}● El modo --local no usa proveedores.{FIN}")
                continue
            configurar_nube(enr)
            modelo_str = descripcion_activa(enr)
            mostrar_cabecera_compacta(modelo_str, raiz)
            continue
        if texto == "/tema":
            eleccion = elegir_opcion("Selecciona el tema visual:", [
                "Modo Oscuro",
                "Modo Claro",
                "Modo Violeta",
            ])
            recordar_tema(["oscuro", "claro", "violeta"][eleccion])
            mostrar_cabecera_compacta(modelo_str, raiz)
            continue
        if texto == "/nuevo":
            agente.reiniciar()
            print(f"  {T['acento']}● Conversación reiniciada.{FIN}")
            continue
        if texto.startswith("/recordar"):
            nota = texto[len("/recordar"):].strip()
            if not nota:
                print(f"  {T['tenue']}Uso: /recordar texto que quieres que cajos tenga siempre presente en este proyecto{FIN}")
                continue
            anotar_memoria(raiz, nota)
            agente.reiniciar()
            print(f"  {T['acento']}● Anotado en CAJOS.md y conversación reiniciada.{FIN}")
            continue
        if texto in ("/estado", "/status"):
            ctx = agente._contar_tokens_mensajes(agente.mensajes)
            pct = min(100, int((ctx / agente.limite_contexto) * 100))
            print(
                f"  {T['tenue']}● Contexto: {ctx:,} / {agente.limite_contexto:,} tokens ({pct}%) · "
                f"Sesión: {agente.total_entrada:,} in + {agente.total_salida:,} out{FIN}"
            )
            if enr is not None:
                print(f"  {T['tenue']}● {descripcion_activa(enr)}{FIN}")
            continue
        if texto == "/deshacer":
            print(f"  {T['aviso']}{agente.h.deshacer()}{FIN}")
            continue
        if texto in ("/auto", "/auto off"):
            activar = texto == "/auto"
            agente.h.aprobar_todo = agente.h.auto_revertir = activar
            print(f"  {T['aviso']}Modo autónomo {'ACTIVADO: aplica cambios sin preguntar (la configuración sigue preguntando) y deshace el turno si la verificación final falla. /deshacer lo revierte a mano.' if activar else 'desactivado.'}{FIN}")
            continue
        if texto in ("/ayuda", "/help"):
            print(f"  {T['tenue']}Comandos: /modelo, /modo, /nube, /consumo, /tema, /nuevo, /recordar, /estado, /auto, /deshacer, /apagar, /salir{FIN}")
            print(f"  {T['tenue']}/skills lista las skills; /nombre argumentos lanza una (ej. /depurar el login falla). /tareas muestra el plan en curso.{FIN}")
            print(f"  {T['tenue']}Empieza un mensaje con ! para que ese turno lo resuelva la nube (ej. !refactoriza el servidor).{FIN}")
            print(f"  {T['tenue']}Verificación automática: crea .cajos.json en tu proyecto con {{\"verificar\": \"comando de tests\"}}.{FIN}")
            continue
        if texto:
            try:
                if not atender_extension(agente, raiz, texto):
                    agente.turno(texto)
            except KeyboardInterrupt:
                print(f"\n  {T['aviso']}(interrumpido){FIN}")
            except Exception as e:   # un fallo en un turno no debe cerrar cajos ni perder la sesión
                agente.cerrar_llamadas_pendientes()
                registro = _guardar_error()
                print(f"\n  {T['error']}✗ Error inesperado: {type(e).__name__}: {e}{FIN}")
                print(f"  {T['tenue']}cajos sigue abierto; puedes repetir la petición. Detalle en {registro}{FIN}")
    print(f"  {T['tenue']}🐸 Hasta luego.{FIN}")


def _guardar_error():
    """Añade el traceback a ~/.cajos_errores.log para poder diagnosticar el fallo después."""
    ruta = Path.home() / ".cajos_errores.log"
    try:
        with open(ruta, "a", encoding="utf-8") as f:
            f.write(f"\n=== {datetime.now():%Y-%m-%d %H:%M:%S} ===\n{traceback.format_exc()}")
    except OSError:
        return "(no se pudo guardar el registro)"
    return ruta

