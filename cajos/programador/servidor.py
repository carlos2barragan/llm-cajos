# cajos/programador/servidor.py: mantiene el modelo cargado en la GPU y sirve respuestas en streaming por HTTP local.
import argparse
import gc
import json
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

os.environ["TORCH_LOGS"] = "-all"
os.environ["TF_CPP_MIN_LOG_LEVEL"] = "3"

import torch
from ..chat.nucleo import generar_en_vivo
from .herramientas import ESQUEMAS
from .modelo_hf import MODELO_POR_DEFECTO, cargar_modelo

HOST = "127.0.0.1"
PUERTO = 8765

MODELO = None
TOK = None
NOMBRE_CARGADO = ""


class ManejadorCajos(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def do_GET(self):
        if self.path == "/salud":
            limite = getattr(TOK, "model_max_length", 32768)
            if limite > 131072:
                limite = 32768
            datos = json.dumps({
                "ok": True,
                "modelo": NOMBRE_CARGADO,
                "limite_contexto": limite,
            }).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(datos)))
            self.end_headers()
            self.wfile.write(datos)
        else:
            self.send_error(404)

    def do_POST(self):
        global MODELO, TOK, NOMBRE_CARGADO

        if self.path == "/generar":
            largo = int(self.headers.get("Content-Length", 0))
            cuerpo = json.loads(self.rfile.read(largo).decode("utf-8"))
            mensajes = cuerpo["mensajes"]
            temperatura = cuerpo.get("temperatura", 0.2)
            max_tokens = cuerpo.get("max_tokens", 1500)

            self.send_response(200)
            self.send_header("Content-Type", "application/x-ndjson; charset=utf-8")
            self.end_headers()

            gen = generar_en_vivo(
                MODELO, TOK, mensajes,
                temperatura=temperatura,
                max_tokens=max_tokens,
                herramientas=ESQUEMAS,
            )
            try:
                for trozo in gen:
                    linea = (json.dumps({"trozo": trozo}, ensure_ascii=False) + "\n").encode("utf-8")
                    self.wfile.write(linea)
                    self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError):
                gen.close()
            except Exception as e:
                err = (json.dumps({"error": str(e)}, ensure_ascii=False) + "\n").encode("utf-8")
                self.wfile.write(err)
                self.wfile.flush()

        elif self.path == "/contar_tokens":
            largo = int(self.headers.get("Content-Length", 0))
            cuerpo = json.loads(self.rfile.read(largo).decode("utf-8"))
            if "mensajes" in cuerpo:
                texto = TOK.apply_chat_template(cuerpo["mensajes"], tokenize=False)
                total = len(TOK.encode(texto))
            else:
                total = len(TOK.encode(cuerpo.get("texto", "")))
            resp = json.dumps({"tokens": total}).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(resp)))
            self.end_headers()
            self.wfile.write(resp)

        elif self.path == "/cambiar_modelo":
            largo = int(self.headers.get("Content-Length", 0))
            cuerpo = json.loads(self.rfile.read(largo).decode("utf-8"))
            nuevo = cuerpo.get("modelo", "").strip()
            if not nuevo:
                self.send_error(400, "Falta el nombre del modelo")
                return

            print(f"\n🔄 Cambiando modelo en VRAM: {NOMBRE_CARGADO} → {nuevo}…")
            MODELO = None
            TOK = None
            gc.collect()
            if torch.cuda.is_available():
                torch.cuda.empty_cache()

            MODELO, TOK = cargar_modelo(nuevo)
            NOMBRE_CARGADO = nuevo
            limite = getattr(TOK, "model_max_length", 32768)
            if limite > 131072:
                limite = 32768
            print(f"✅ Modelo activo actualizado: {NOMBRE_CARGADO}")

            resp = json.dumps({
                "ok": True,
                "modelo": NOMBRE_CARGADO,
                "limite_contexto": limite,
            }).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(resp)))
            self.end_headers()
            self.wfile.write(resp)

        elif self.path == "/apagar":
            resp = json.dumps({"ok": True}).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(resp)))
            self.end_headers()
            self.wfile.write(resp)
            self.wfile.flush()
            print("\n🛑 Apagado remoto recibido desde el cliente. Liberando VRAM…")
            threading.Thread(target=self.server.shutdown, daemon=True).start()

        else:
            self.send_error(404)


def main():
    global MODELO, TOK, NOMBRE_CARGADO
    ap = argparse.ArgumentParser(description="Servidor local en GPU para cajos programador")
    ap.add_argument("--modelo", default=MODELO_POR_DEFECTO, help="Modelo a mantener en VRAM")
    ap.add_argument("--puerto", type=int, default=PUERTO, help=f"Puerto local (por defecto {PUERTO})")
    a = ap.parse_args()

    print(f"🧠 Cargando {a.modelo} en GPU (solo se hace una vez)…")
    MODELO, TOK = cargar_modelo(a.modelo)
    NOMBRE_CARGADO = a.modelo

    servidor = ThreadingHTTPServer((HOST, a.puerto), ManejadorCajos)
    print(f"✅ Servidor cajos activo en http://{HOST}:{a.puerto} (Modelo: {NOMBRE_CARGADO})")
    print("   Ya puedes abrir cualquier terminal y escribir 'cajos' para entrar al instante.")
    print("   Pulsa Ctrl+C aquí (o escribe /apagar en el chat) para liberar la VRAM.")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\n👋 Servidor apagado.")
    finally:
        servidor.server_close()


if __name__ == "__main__":
    main()