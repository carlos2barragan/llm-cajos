# Arranque: deja listos los proveedores (Ollama local, servidor HF y nube) antes de abrir el chat.
import getpass
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

from .interfaz import FIN, T, Temporizador, elegir_opcion
from .proveedores import ARCHIVO_CONFIG, Enrutador, cargar_config, guardar_config


def _coincide_modelo(modelo, instalados):
    return any(m == modelo or m == f"{modelo}:latest" or (":" not in modelo and m.startswith(modelo + ":"))
               for m in instalados)


# Modelos de Ollama por orden de preferencia para programar (el primero que tengas instalado).
PREFERIDOS = ("cajos-coder", "qwen3-coder", "qwen2.5-coder", "qwen3.5:9b", "qwen3.5:4b", "qwen3")


def elegir_instalado(instalados):
    """El mejor modelo que ya tienes instalado según PREFERIDOS, o None si ninguno es de una familia conocida
    (no se adivina: un modelo cualquiera, quizá enorme o de otro tipo, no debe arrancar solo)."""
    for pref in PREFERIDOS:
        for m in instalados:
            if m.lower().startswith(pref):
                return m
    return None


def _es_ollama(prov):
    return "11434" in prov.url


def _arrancar_ollama(prov):
    """Intenta abrir `ollama serve` con ajustes pensados para una GPU de 8 GB."""
    if not shutil.which("ollama"):
        return False
    entorno = dict(os.environ)
    entorno.setdefault("OLLAMA_CONTEXT_LENGTH", str(prov.contexto))
    entorno.setdefault("OLLAMA_FLASH_ATTENTION", "1")
    entorno.setdefault("OLLAMA_KV_CACHE_TYPE", "q8_0")
    flags = 0
    if os.name == "nt":
        flags = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW
    subprocess.Popen(["ollama", "serve"], env=entorno, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     stdin=subprocess.DEVNULL, creationflags=flags, close_fds=True)
    with Temporizador("Iniciando Ollama"):
        for _ in range(40):
            time.sleep(0.5)
            if prov.salud()["ok"]:
                return True
    return False


def pedir_clave(prov):
    """Pide la clave de API sin mostrarla. Devuelve True si quedó configurada."""
    env = prov.cfg.get("clave_env") or "CLAVE_API"
    print(f"  {T['aviso']}Falta la clave de {prov.etiqueta} (variable {env}).{FIN}")
    clave = getpass.getpass("  Pega la clave (no se verá; Enter para cancelar): ").strip()
    if not clave:
        return False
    guardar = elegir_opcion("¿Dónde la guardo?", [
        f"Solo esta sesión (mejor: ponla tú en la variable {env})",
        "En ~/.cajos_proveedores.json (texto plano en tu carpeta de usuario)",
    ])
    if guardar == 1:
        prov.cfg["clave"] = clave
    elif prov.cfg.get("clave_env"):
        os.environ[prov.cfg["clave_env"]] = clave
    else:
        prov.cfg["clave"] = clave
    return True


def elegir_modelo(prov):
    """Menú con los modelos que ofrece el proveedor (consultando su API) y opción de escribir uno a mano."""
    modelos = []
    try:
        modelos = prov.listar_modelos()
    except Exception as e:
        print(f"  {T['aviso']}No pude consultar la lista de modelos ({e}).{FIN}")
    if len(modelos) > 25:
        filtro = input(f"  {T['tenue']}Filtra la lista (ej. coder, free, 70b; Enter = primeros 25): {FIN}").strip().lower()
        if filtro:
            modelos = [m for m in modelos if filtro in m.lower()]
    opciones = modelos[:25] + ["Escribir el id a mano…"]
    eleccion = elegir_opcion(f"Modelo para {prov.etiqueta}:", opciones)
    if eleccion == len(opciones) - 1:
        nuevo = input(f"  {T['primario']}❯ id del modelo: {FIN}").strip()
    else:
        nuevo = opciones[eleccion]
    if nuevo:
        prov.cfg["modelo"] = nuevo
    return bool(nuevo)


def configurar_nube(enr):
    """Elige (o añade) el proveedor de la nube, su clave y su modelo."""
    nombres = enr.nombres(nube=True)
    etiquetas = []
    for n in nombres:
        p = enr.proveedor(n)
        etiquetas.append(f"{p.etiqueta}  {'✓ clave' if p.tiene_clave() else '· sin clave'}  {p.modelo or '(sin modelo)'}")
    etiquetas.append("+ Añadir otro servicio compatible con OpenAI (xAI, Mistral, DeepSeek, NVIDIA…)")
    eleccion = elegir_opcion("Proveedor de la nube:", etiquetas)
    if eleccion == len(nombres):
        nombre = input("  Nombre corto (ej. xai): ").strip().lower()
        url = input("  URL base (ej. https://api.x.ai/v1): ").strip()
        env = input("  Variable de entorno de la clave (ej. XAI_API_KEY): ").strip()
        if not (nombre and url):
            print(f"  {T['aviso']}Cancelado.{FIN}")
            return False
        enr.cfg["proveedores"][nombre] = {"etiqueta": nombre, "tipo": "openai", "url": url, "modelo": "", "clave_env": env,
                                          "contexto": 65536, "nube": True, "muletas": False, "timeout": 120}
    else:
        nombre = nombres[eleccion]
    prov = enr.proveedor(nombre)
    if not prov.tiene_clave() and not pedir_clave(prov):
        print(f"  {T['aviso']}Sin clave no puedo usar {prov.etiqueta}.{FIN}")
        return False
    if not prov.modelo or elegir_opcion("¿Cambiar el modelo?", [f"Dejar {prov.modelo}", "Elegir otro"]) == 1:
        elegir_modelo(prov)
    enr.cfg["nube"] = nombre
    enr.guardar()
    print(f"  {T['acento']}● Nube lista: {prov.etiqueta} · {prov.modelo}{FIN}")
    return True


def asegurar_local(enr):
    """Comprueba que el modelo local responde; si no, intenta arrancarlo, descargarlo o pasar a la nube."""
    prov = enr.proveedor(enr.cfg["local"])
    if prov.tipo == "cajos_hf":
        if not prov.salud()["ok"]:
            proceso = prov.iniciar()
            if proceso:
                with Temporizador("Iniciando servidor en GPU"):
                    while proceso.poll() is None:
                        time.sleep(0.5)
                        if prov.salud()["ok"]:
                            break
            if not prov.salud()["ok"]:
                sys.exit(f"El servidor no arrancó. Revisa {Path.home() / '.cajos_servidor.log'}")
        return

    estado = prov.salud()
    if not estado["ok"] and _es_ollama(prov):
        _arrancar_ollama(prov)
        estado = prov.salud()
    if not estado["ok"]:
        print(f"  {T['error']}✗ No encuentro el modelo local en {prov.url}.{FIN}")
        print(f"  {T['tenue']}Instala Ollama (https://ollama.com), ábrelo y ejecuta: ollama pull {prov.modelo}{FIN}")
        if enr.modo == "auto" and enr.nubes_disponibles():
            print(f"  {T['aviso']}Sigo solo con la nube esta sesión.{FIN}")
            enr.cfg["modo"] = "nube"
            return
        sys.exit(1)

    if prov.modelo and estado["modelos"] and not _coincide_modelo(prov.modelo, estado["modelos"]):
        alternativo = None if getattr(enr, "modelo_explicito", False) else elegir_instalado(estado["modelos"])
        if alternativo:
            # No se guarda al arrancar: tu elección de modelo no se sobrescribe sola. Para fijar otro, usa /modelo.
            print(f"  {T['aviso']}{prov.modelo} no está descargado: esta sesión uso {alternativo} (fíjalo con /modelo).{FIN}")
            prov.cfg["modelo"] = alternativo
            return
        if _es_ollama(prov) and shutil.which("ollama"):
            r = elegir_opcion(f"El modelo {prov.modelo} no está descargado.", [
                f"Descargarlo ahora (ollama pull {prov.modelo})", "Elegir uno de los que ya tengo", "Salir"])
            if r == 0:
                subprocess.run(["ollama", "pull", prov.modelo])
                estado = prov.salud()
            elif r == 1:
                elegir_modelo(prov)
                enr.guardar()
            else:
                sys.exit(0)
        else:
            elegir_modelo(prov)
            enr.guardar()


def verificar_nube(enr):
    nube = enr.proveedor(enr.cfg["nube"])
    if nube.tiene_clave():
        return
    if enr.modo == "nube":
        if not configurar_nube(enr):
            sys.exit("Modo nube sin clave. Configúrala con /nube o define la variable de entorno.")
    else:
        print(f"  {T['tenue']}Sin clave para la nube: cajos trabajará solo en local. Usa /nube cuando quieras activarla.{FIN}")


def preparar_enrutador(a):
    cfg = cargar_config()
    if not ARCHIVO_CONFIG.exists():
        guardar_config(cfg)
    if a.modo:
        cfg["modo"] = a.modo
    if a.proveedor:
        if a.proveedor not in cfg["proveedores"]:
            sys.exit(f"Proveedor desconocido: {a.proveedor}. Disponibles: {', '.join(cfg['proveedores'])}")
        if cfg["proveedores"][a.proveedor].get("nube"):
            cfg["nube"] = a.proveedor
            if not a.modo and cfg["modo"] == "local":
                cfg["modo"] = "nube"
        else:
            cfg["local"] = a.proveedor
    if a.modelo:
        if a.modelo == "cajos" or "/" in a.modelo:
            cfg["local"] = "hf"
            cfg["proveedores"]["hf"]["modelo"] = a.modelo
        else:
            cfg["proveedores"][cfg["local"]]["modelo"] = a.modelo
    enr = Enrutador(cfg)
    enr.modelo_explicito = bool(a.modelo)   # si pides un modelo concreto y falta, se te ofrece descargarlo
    if enr.modo in ("local", "auto"):
        asegurar_local(enr)
    if enr.modo in ("nube", "auto"):
        verificar_nube(enr)
    return enr


def descripcion_activa(enr):
    p = enr.activo()
    extra = ""
    if enr.modo == "auto":
        nubes = enr.nubes_disponibles()
        extra = f" → escala a {enr.proveedor(nubes[0]).etiqueta}" if nubes else " (sin nube configurada)"
    return f"{p.modelo or 'sin modelo'} · {p.etiqueta} · modo {enr.modo}{extra}"
