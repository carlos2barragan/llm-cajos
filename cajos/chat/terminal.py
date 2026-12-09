# Chat con llm-cajos (Fase 5): Qwen + tu adaptador LoRA, con memoria de la conversación,
# RAG (base de conocimiento propia y tus documentos) y dibujos con SD-Turbo.
# Uso:  python -m cajos.chat.terminal
import os
from .nucleo import SISTEMA, cargar_cajos, cargar_buscador, cargar_pintor, generar_en_vivo
from .rag import prompt_con_contexto, titulos_usados
from .imagenes import es_pedido_de_dibujo, escribir_prompt

modelo, tok = cargar_cajos()
buscador = cargar_buscador()
pintor = cargar_pintor()
usar_rag = buscador is not None

historial = [{"role": "system", "content": SISTEMA}]
print("🤖 llm-cajos listo. Escribe tu mensaje. Empieza con 'dibuja…' para pedir una imagen.")
print("   Comandos: 'salir', 'nuevo' (borrar memoria), 'rag' (activar/desactivar documentos)")
print(f"   RAG: {'activado' if usar_rag else 'no disponible (ejecuta python -m cajos.chat.rag_indexar)'}")
while True:
    texto = input("\nTú > ").strip()
    comando = texto.lower()
    if comando == "salir":
        break
    if comando == "nuevo":
        historial = historial[:1]
        print("🧹 Conversación reiniciada.")
        continue
    if comando == "rag" and buscador:
        usar_rag = not usar_rag
        print(f"📚 RAG {'activado' if usar_rag else 'desactivado'}")
        continue
    if not texto:
        continue

    if pintor and es_pedido_de_dibujo(texto):
        print("🎨 Pensando cómo dibujarlo…")
        prompt_en = escribir_prompt(modelo, tok, texto)
        ruta, segundos = pintor.dibujar(prompt_en)
        print(f"llm-cajos > Se lo pedí así a SD-Turbo: {prompt_en} ({segundos:.1f} s)")
        print(f"   🖼️  Guardado en {ruta}")
        os.startfile(ruta)   # lo abre en el visor de imágenes de Windows
        continue

    resultados = buscador.buscar(texto) if usar_rag else []
    # Al modelo le pasamos la pregunta con el contexto; en el historial guardamos solo
    # la pregunta original para no llenar la memoria con fragmentos viejos.
    mensajes = historial + [{"role": "user", "content": prompt_con_contexto(texto, resultados)}]
    print("llm-cajos > ", end="", flush=True)
    respuesta = ""
    for trozo in generar_en_vivo(modelo, tok, mensajes, max_tokens=400):   # streaming, como ChatGPT
        print(trozo, end="", flush=True)
        respuesta += trozo
    print()
    if resultados:
        print("   📚 Fuentes: " + ", ".join(titulos_usados(resultados)))
    historial.append({"role": "user", "content": texto})
    historial.append({"role": "assistant", "content": respuesta.strip()})
