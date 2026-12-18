# proveedores.py: de dónde sale la inteligencia de cajos.
#
#   local  -> Ollama / llama.cpp / LM Studio en tu PC (rápido, privado, sin límites)
#   nube   -> Groq, Gemini, OpenRouter, Cerebras, xAI... cualquier API compatible con OpenAI
#   hf     -> el servidor.py antiguo (transformers) para tu LoRA "cajos"
#
# El Enrutador decide a quién preguntar según el modo (local | auto | nube). En "auto" cajos empieza
# con el modelo local y escala a la nube cuando el local falla. Sin dependencias: solo la biblioteca estándar.
import copy
import http.client
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

from ..rutas import RAIZ

ARCHIVO_CONFIG = Path.home() / ".cajos_proveedores.json"
PUERTO_SERVIDOR = 8765
URL_SERVIDOR = f"http://127.0.0.1:{PUERTO_SERVIDOR}"

PROVEEDORES_POR_DEFECTO = {
    "local": {
        "etiqueta": "Ollama local", "tipo": "openai", "url": "http://127.0.0.1:11434/v1",
        "modelo": "qwen3.5:9b", "clave_env": "", "contexto": 16384,
        "nube": False, "muletas": True, "timeout": 600,
    },
    "gemini": {
        "etiqueta": "Google Gemini (gratis)", "tipo": "openai",
        "url": "https://generativelanguage.googleapis.com/v1beta/openai",
        "modelo": "gemini-flash-latest", "clave_env": "GEMINI_API_KEY", "contexto": 128000,
        "nube": True, "muletas": False, "timeout": 120,
    },
    "groq": {
        "etiqueta": "Groq (gratis)", "tipo": "openai", "url": "https://api.groq.com/openai/v1",
        "modelo": "llama-3.3-70b-versatile", "clave_env": "GROQ_API_KEY", "contexto": 32768,
        "nube": True, "muletas": False, "timeout": 120,
    },
    "openrouter": {
        "etiqueta": "OpenRouter (modelos :free)", "tipo": "openai", "url": "https://openrouter.ai/api/v1",
        "modelo": "", "clave_env": "OPENROUTER_API_KEY", "contexto": 65536,
        "nube": True, "muletas": False, "timeout": 120,
    },
    "cerebras": {
        "etiqueta": "Cerebras (gratis)", "tipo": "openai", "url": "https://api.cerebras.ai/v1",
        "modelo": "", "clave_env": "CEREBRAS_API_KEY", "contexto": 65536,
        "nube": True, "muletas": False, "timeout": 120,
    },
    "hf": {
        "etiqueta": "Servidor HF propio", "tipo": "cajos_hf", "url": URL_SERVIDOR,
        "modelo": "Qwen/Qwen2.5-Coder-7B-Instruct", "clave_env": "", "contexto": 32768,
        "nube": False, "muletas": True, "timeout": 180,
    },
}
CONFIG_POR_DEFECTO = {"modo": "local", "local": "local", "nube": "gemini", "proveedores": PROVEEDORES_POR_DEFECTO}
MODOS = ("local", "auto", "nube")


class ErrorProveedor(Exception):
    """Fallo al hablar con un proveedor. `recuperable` = tiene sentido probar con otro."""

    def __init__(self, mensaje, recuperable=False, codigo=None):
        super().__init__(mensaje)
        self.recuperable = recuperable
        self.codigo = codigo


# ---------------------------------------------------------------- configuración

def cargar_config():
    cfg = copy.deepcopy(CONFIG_POR_DEFECTO)
    if ARCHIVO_CONFIG.exists():
        try:
            usuario = json.loads(ARCHIVO_CONFIG.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            usuario = {}
        for clave in ("modo", "local", "nube"):
            if clave in usuario:
                cfg[clave] = usuario[clave]
        for nombre, datos in (usuario.get("proveedores") or {}).items():
            cfg["proveedores"].setdefault(nombre, {}).update(datos)
    for nombre, p in cfg["proveedores"].items():
        p.setdefault("etiqueta", nombre)
        p.setdefault("tipo", "openai")
        p.setdefault("modelo", "")
        p.setdefault("clave_env", "")
        p.setdefault("contexto", 32768)
        p.setdefault("nube", False)
        p.setdefault("muletas", not p["nube"])
        p.setdefault("timeout", 120)
    if cfg["modo"] not in MODOS:
        cfg["modo"] = "local"
    return cfg


def guardar_config(cfg):
    try:
        ARCHIVO_CONFIG.write_text(json.dumps(cfg, indent=2, ensure_ascii=False), encoding="utf-8")
    except OSError:
        pass


# ---------------------------------------------------------------- formatos de mensajes

def _args_dict(argumentos):
    if isinstance(argumentos, dict):
        return argumentos
    if isinstance(argumentos, str):
        try:
            datos = json.loads(argumentos)
            return datos if isinstance(datos, dict) else {}
        except ValueError:
            return {}
    return {}


def a_openai(mensajes):
    """Convierte la conversación interna al formato OpenAI: ids en las llamadas y argumentos como texto JSON."""
    salida, pendientes, n = [], [], 0
    for m in mensajes:
        rol = m.get("role")
        if rol == "assistant" and m.get("tool_calls"):
            llamadas = []
            for tc in m["tool_calls"]:
                f = tc.get("function", {})
                n += 1
                cid = tc.get("id") or f"call_{n}"
                args = f.get("arguments")
                if not isinstance(args, str):
                    args = json.dumps(args or {}, ensure_ascii=False)
                llamadas.append({"id": cid, "type": "function", "function": {"name": f.get("name", ""), "arguments": args}})
                pendientes.append(cid)
            salida.append({"role": "assistant", "content": m.get("content") or "", "tool_calls": llamadas})
        elif rol == "tool":
            cid = m.get("tool_call_id")
            if cid in pendientes:
                pendientes.remove(cid)
            elif not cid:
                cid = pendientes.pop(0) if pendientes else f"call_{n}"
            salida.append({"role": "tool", "tool_call_id": cid, "content": str(m.get("content", ""))})
        else:
            salida.append({"role": rol, "content": m.get("content") or ""})
    return salida


def a_qwen(mensajes):
    """Formato de la plantilla de Qwen en transformers: argumentos como diccionario y sin ids."""
    salida = []
    for m in mensajes:
        if m.get("role") == "assistant" and m.get("tool_calls"):
            salida.append({"role": "assistant", "content": m.get("content") or "", "tool_calls": [
                {"type": "function", "function": {"name": tc["function"]["name"],
                                                    "arguments": _args_dict(tc["function"].get("arguments"))}}
                for tc in m["tool_calls"]]})
        elif m.get("role") == "tool":
            salida.append({"role": "tool", "content": str(m.get("content", ""))})
        else:
            salida.append({k: v for k, v in m.items() if k != "tool_call_id"})
    return salida


class FiltroPensamiento:
    """Quita el bloque <think>...</think> de los modelos que razonan, aunque llegue partido en trozos."""
    ABRE, CIERRA = "<think>", "</think>"

    def __init__(self):
        self.buf = ""
        self.dentro = False
        self.emitio = False

    def procesar(self, trozo):
        self.buf += trozo
        salida = []
        while True:
            if not self.dentro and not self.emitio:
                # Algunos modelos arrancan "ya pensando": solo traen </think>.
                j, k = self.buf.find(self.CIERRA), self.buf.find(self.ABRE)
                if j != -1 and (k == -1 or j < k):
                    self.buf = self.buf[j + len(self.CIERRA):]
                    continue
            marca = self.CIERRA if self.dentro else self.ABRE
            i = self.buf.find(marca)
            if i != -1:
                if not self.dentro:
                    salida.append(self.buf[:i])
                self.buf = self.buf[i + len(marca):]
                self.dentro = not self.dentro
                continue
            retener = 0
            for k in range(min(len(marca) - 1, len(self.buf)), 0, -1):
                if marca.startswith(self.buf[-k:]):
                    retener = k
                    break
            if not self.dentro:
                salida.append(self.buf[:len(self.buf) - retener])
            self.buf = self.buf[len(self.buf) - retener:] if retener else ""
            break
        texto = "".join(salida)
        if texto.strip():
            self.emitio = True
        return texto

    def terminar(self):
        resto = "" if self.dentro else self.buf
        self.buf = ""
        return resto


# ---------------------------------------------------------------- proveedores

class Proveedor:
    tipo = "base"

    def __init__(self, nombre, cfg):
        self.nombre = nombre
        self.cfg = cfg

    modelo = property(lambda s: s.cfg.get("modelo", ""))
    etiqueta = property(lambda s: s.cfg.get("etiqueta", s.nombre))
    url = property(lambda s: s.cfg.get("url", "").rstrip("/"))
    contexto = property(lambda s: int(s.cfg.get("contexto", 32768)))
    nube = property(lambda s: bool(s.cfg.get("nube")))
    muletas = property(lambda s: bool(s.cfg.get("muletas", not s.nube)))

    def clave(self):
        env = self.cfg.get("clave_env", "")
        return (os.environ.get(env, "") if env else "") or self.cfg.get("clave", "")

    def tiene_clave(self):
        return not self.cfg.get("clave_env") or bool(self.clave())

    def disponible(self):
        """Listo para usarse: tiene clave (si la necesita) y un modelo elegido."""
        return self.tiene_clave() and bool(self.modelo)

    def generar(self, mensajes, herramientas=None, max_tokens=1500, temperatura=None):
        raise NotImplementedError

    def salud(self):
        return {"ok": False, "modelos": [], "error": "no implementado"}

    def listar_modelos(self):
        return []


class ProveedorFuncion(Proveedor):
    """Envuelve una función generar(mensajes) -> trozos de texto (modo --local y pruebas)."""
    tipo = "funcion"

    def __init__(self, funcion, nombre="directo"):
        super().__init__(nombre, {"etiqueta": "GPU directa", "modelo": nombre, "nube": False, "muletas": True})
        self.funcion = funcion

    def disponible(self):
        return True

    def generar(self, mensajes, herramientas=None, max_tokens=1500, temperatura=None):
        for trozo in self.funcion(mensajes):
            yield ("texto", trozo)


class ProveedorOpenAI(Proveedor):
    """Cualquier servidor con el formato /v1/chat/completions: Ollama, llama.cpp, Groq, Gemini, OpenRouter..."""
    tipo = "openai"

    def _cabeceras(self, stream=True):
        h = {"Content-Type": "application/json"}
        if stream:
            h["Accept"] = "text/event-stream"
        clave = self.clave()
        if clave:
            h["Authorization"] = f"Bearer {clave}"
        return h

    def _texto_error(self, error):
        if isinstance(error, dict):
            return str(error.get("message") or json.dumps(error, ensure_ascii=False))[:400]
        return str(error)[:400]

    def _error_http(self, e):
        try:
            cuerpo = e.read().decode("utf-8", errors="replace")
        except Exception:
            cuerpo = ""
        mensaje = cuerpo[:400]
        try:
            datos = json.loads(cuerpo)
            if isinstance(datos, list) and datos:
                datos = datos[0]
            if isinstance(datos, dict) and datos.get("error"):
                mensaje = self._texto_error(datos["error"])
            elif isinstance(datos, dict) and datos.get("message"):
                mensaje = str(datos["message"])[:400]
        except ValueError:
            pass
        pista = ""
        if e.code in (401, 403):
            pista = f" (revisa la clave {self.cfg.get('clave_env') or 'de API'})"
        elif e.code == 404 and not self.nube:
            pista = f" (¿modelo sin descargar? ejecuta: ollama pull {self.modelo})"
        elif e.code == 429:
            pista = " (límite del plan gratuito; espera un poco o cambia de proveedor)"
        elif e.code == 413:
            pista = " (la petición es demasiado grande para este plan; usa /nuevo o un modelo con más cupo)"
        recuperable = e.code in (401, 403, 404, 408, 413, 429) or e.code >= 500
        return ErrorProveedor(f"{self.etiqueta}: HTTP {e.code}: {mensaje}{pista}", recuperable, e.code)

    def _error_conexion(self, e):
        if self.nube:
            return ErrorProveedor(f"{self.etiqueta}: sin conexión ({e})", recuperable=True)
        return ErrorProveedor(
            f"No se pudo conectar con {self.url}. ¿Está corriendo Ollama? Abre otra terminal y ejecuta: ollama serve",
            recuperable=True)

    def listar_modelos(self, timeout=5):
        req = urllib.request.Request(f"{self.url}/models", headers=self._cabeceras(stream=False))
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            datos = json.loads(resp.read().decode("utf-8"))
        ids = [str(m.get("id", "")) for m in (datos.get("data") or datos.get("models") or []) if isinstance(m, dict)]
        return sorted(i[7:] if i.startswith("models/") else i for i in ids if i)

    def salud(self):
        try:
            return {"ok": True, "modelos": self.listar_modelos(timeout=3), "error": ""}
        except urllib.error.HTTPError as e:
            # Algunos servidores no exponen /models; si responde algo, está vivo.
            return {"ok": e.code in (401, 403, 404, 405), "modelos": [], "error": f"HTTP {e.code}"}
        except (urllib.error.URLError, OSError, ValueError) as e:
            return {"ok": False, "modelos": [], "error": str(e)}

    def generar(self, mensajes, herramientas=None, max_tokens=1500, temperatura=None):
        if not self.modelo:
            raise ErrorProveedor(f"{self.etiqueta}: no hay modelo elegido (usa /modelo o /nube)", recuperable=True)
        cuerpo = {
            "model": self.modelo,
            "messages": a_openai(mensajes),
            "stream": True,
            "max_tokens": int(max_tokens),
            "temperature": temperatura if temperatura is not None else self.cfg.get("temperatura", 0.2),
        }
        if herramientas:
            cuerpo["tools"] = herramientas
        if "presence_penalty" in self.cfg:   # sin configurar manda el Modelfile del modelo
            cuerpo["presence_penalty"] = self.cfg["presence_penalty"]
        if not self.nube:
            cuerpo["stream_options"] = {"include_usage": True}   # tokens reales, para no estimar a ojo el contexto
        if self.cfg.get("razonamiento"):
            cuerpo["reasoning_effort"] = self.cfg["razonamiento"]
        req = urllib.request.Request(
            f"{self.url}/chat/completions", data=json.dumps(cuerpo).encode("utf-8"),
            headers=self._cabeceras(), method="POST")
        try:
            resp = urllib.request.urlopen(req, timeout=self.cfg.get("timeout", 120))
        except urllib.error.HTTPError as e:
            raise self._error_http(e)
        except (urllib.error.URLError, ConnectionError) as e:
            raise self._error_conexion(e)
        except OSError as e:   # incluye tiempos de espera agotados
            raise ErrorProveedor(f"{self.etiqueta}: {e}", recuperable=True)

        filtro = FiltroPensamiento()
        cortado = False
        acum = {}   # índice -> {"id", "name", "args"}
        try:
            for crudo in resp:
                linea = crudo.decode("utf-8", errors="replace").strip()
                if not linea or linea.startswith(":"):
                    continue
                if linea.startswith("data:"):
                    linea = linea[5:].strip()
                if linea == "[DONE]":
                    break
                try:
                    evento = json.loads(linea)
                except ValueError:
                    continue
                if isinstance(evento, list):
                    evento = evento[0] if evento else {}
                if isinstance(evento, dict) and evento.get("error"):
                    raise ErrorProveedor(f"{self.etiqueta}: {self._texto_error(evento['error'])}", recuperable=True)
                if (evento.get("usage") or {}).get("prompt_tokens"):
                    yield ("uso", evento["usage"]["prompt_tokens"])
                for eleccion in (evento.get("choices") or []):
                    cortado = cortado or eleccion.get("finish_reason") == "length"
                    delta = eleccion.get("delta") or {}
                    razon = delta.get("reasoning_content") or delta.get("reasoning")
                    if razon:
                        yield ("razonamiento", razon)
                    texto = delta.get("content")
                    if texto:
                        visible = filtro.procesar(texto)
                        if visible:
                            yield ("texto", visible)
                    for tc in (delta.get("tool_calls") or []):
                        f = tc.get("function") or {}
                        idx = tc.get("index")
                        if idx is None:
                            idx = len(acum) if f.get("name") else max(acum, default=0)
                        elif f.get("name") and idx in acum and acum[idx]["name"]:
                            idx = max(acum) + 1   # un nombre nuevo en un índice ya usado = otra llamada
                        actual = acum.setdefault(idx, {"id": "", "name": "", "args": ""})
                        if tc.get("id"):
                            actual["id"] = tc["id"]
                        if f.get("name"):
                            actual["name"] = f["name"]
                        argumentos = f.get("arguments")
                        if isinstance(argumentos, dict):
                            actual["args"] = json.dumps(argumentos, ensure_ascii=False)
                        elif argumentos:
                            actual["args"] += argumentos
        except (OSError, http.client.HTTPException) as e:
            # Ollama se reinicia, se queda sin VRAM o corta la conexión a mitad de la respuesta.
            raise ErrorProveedor(f"{self.etiqueta}: se cortó la conexión a mitad de la respuesta "
                                 f"({type(e).__name__}: {e})", recuperable=True)
        finally:
            resp.close()

        resto = filtro.terminar()
        if resto:
            yield ("texto", resto)
        for idx in sorted(acum):
            c = acum[idx]
            if not c["name"]:
                continue
            crudo_args = (c["args"] or "").strip() or "{}"
            try:
                argumentos = json.loads(crudo_args)
            except ValueError:
                argumentos = None
            if not isinstance(argumentos, dict):
                yield ("llamada", {"id": c["id"], "name": "_invalida", "arguments": {}, "crudo": c["args"]})
            else:
                yield ("llamada", {"id": c["id"], "name": c["name"], "arguments": argumentos})
        if cortado:
            yield ("cortado", None)


class ProveedorCajosHF(Proveedor):
    """El servidor HF antiguo (servidor.py) (transformers): solo devuelve texto; las llamadas se leen del texto."""
    tipo = "cajos_hf"

    def disponible(self):
        return True

    def salud(self):
        try:
            with urllib.request.urlopen(f"{self.url}/salud", timeout=0.4) as resp:
                info = json.loads(resp.read().decode("utf-8"))
            return {"ok": bool(info.get("ok")), "modelos": [info.get("modelo", "")], "error": "", "info": info}
        except Exception as e:
            return {"ok": False, "modelos": [], "error": str(e)}

    def iniciar(self):
        """Lanza cajos.programador.servidor oculto en segundo plano con el mismo Python del entorno virtual."""
        script = Path(__file__).resolve().parent / "servidor.py"
        if not script.exists():
            return None
        py = Path(sys.executable)
        pythonw = py.with_name("pythonw.exe")
        ejecutable = str(pythonw if pythonw.exists() else py)
        flags = 0
        if os.name == "nt":
            flags = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW
        with open(Path.home() / ".cajos_servidor.log", "a", encoding="utf-8") as log:
            return subprocess.Popen(
                [ejecutable, "-m", "cajos.programador.servidor", "--modelo", self.modelo, "--puerto", str(self.url.rsplit(":", 1)[-1])],
                cwd=str(RAIZ), stdout=log, stderr=log, stdin=subprocess.DEVNULL,
                creationflags=flags, close_fds=True)

    def cambiar_modelo(self, nuevo):
        datos = json.dumps({"modelo": nuevo}).encode("utf-8")
        req = urllib.request.Request(f"{self.url}/cambiar_modelo", data=datos,
                                     headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=300) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def apagar(self):
        try:
            req = urllib.request.Request(f"{self.url}/apagar", data=b"{}", method="POST")
            with urllib.request.urlopen(req, timeout=2) as resp:
                return json.loads(resp.read().decode("utf-8")).get("ok", False)
        except Exception:
            return False

    def generar(self, mensajes, herramientas=None, max_tokens=1500, temperatura=None):
        datos = json.dumps({
            "mensajes": a_qwen(mensajes),
            "temperatura": temperatura if temperatura is not None else self.cfg.get("temperatura", 0.2),
            "max_tokens": int(max_tokens),
            "herramientas": herramientas or [],
        }).encode("utf-8")
        req = urllib.request.Request(f"{self.url}/generar", data=datos,
                                     headers={"Content-Type": "application/json"}, method="POST")
        try:
            resp = urllib.request.urlopen(req, timeout=self.cfg.get("timeout", 180))
        except (urllib.error.URLError, OSError) as e:
            raise ErrorProveedor(f"No se pudo hablar con el servidor local de cajos: {e}", recuperable=True)
        try:
            for linea in resp:
                if not linea.strip():
                    continue
                try:
                    evento = json.loads(linea.decode("utf-8", errors="replace"))
                except ValueError:
                    continue
                if not isinstance(evento, dict):
                    continue
                if "error" in evento:
                    raise ErrorProveedor(str(evento["error"]))
                if "trozo" in evento:
                    yield ("texto", evento["trozo"])
        except (OSError, http.client.HTTPException) as e:
            raise ErrorProveedor(f"Se cortó la conexión con el servidor local de cajos ({type(e).__name__}: {e})",
                                 recuperable=True)
        finally:
            resp.close()


def construir_proveedor(nombre, cfg_prov):
    return ProveedorCajosHF(nombre, cfg_prov) if cfg_prov.get("tipo") == "cajos_hf" else ProveedorOpenAI(nombre, cfg_prov)


# ---------------------------------------------------------------- enrutador

class Enrutador:
    """Elige a qué proveedor preguntar y salta al siguiente si uno falla antes de responder."""

    def __init__(self, cfg=None):
        self.cfg = cfg or cargar_config()
        self._cache = {}
        self.escalado = False       # el modo auto ya subió a la nube en este turno
        self.forzar_nube = False    # el usuario escribió !texto
        self.ultimo = None          # proveedor que contestó (o intentó contestar) la última vez

    def guardar(self):
        guardar_config(self.cfg)

    def proveedor(self, nombre):
        datos = self.cfg["proveedores"][nombre]
        actual = self._cache.get(nombre)
        if actual is None or actual.cfg is not datos:
            actual = self._cache[nombre] = construir_proveedor(nombre, datos)
        return actual

    def nombres(self, nube=None):
        return [n for n, d in self.cfg["proveedores"].items() if nube is None or bool(d.get("nube")) == nube]

    @property
    def modo(self):
        return self.cfg.get("modo", "local")

    def nubes_disponibles(self):
        principal = self.cfg["nube"]
        lista = [principal] if principal in self.cfg["proveedores"] else []
        lista += [n for n in self.nombres(nube=True) if n != principal]
        return [n for n in lista if self.proveedor(n).disponible()]

    def orden(self):
        local = self.cfg["local"]
        nubes = self.nubes_disponibles()
        if self.forzar_nube and nubes:
            return nubes
        if self.modo == "local":
            return [local]
        if self.modo == "nube":
            return nubes or [self.cfg["nube"]]
        return (nubes + [local]) if self.escalado else ([local] + nubes)

    def activo(self):
        return self.proveedor(self.orden()[0])

    def generar(self, mensajes, herramientas=None, max_tokens=1500):
        errores = []
        for nombre in self.orden():
            prov = self.proveedor(nombre)
            if not prov.disponible():
                motivo = "falta la clave de API" if not prov.tiene_clave() else "no tiene modelo elegido"
                errores.append(f"{prov.etiqueta}: {motivo}")
                continue
            self.ultimo = prov
            emitio = False
            try:
                for evento in prov.generar(mensajes, herramientas, max_tokens):
                    emitio = True
                    yield evento
                return
            except ErrorProveedor as e:
                if emitio or not e.recuperable:
                    raise
                errores.append(str(e))
        raise ErrorProveedor(" | ".join(errores) or "No hay ningún proveedor disponible. Usa /nube o /modelo.")
