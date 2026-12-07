# Piezas comunes de llm-cajos (Fase 5 en adelante): cargar el modelo, armar la
# conversación y generar respuestas token a token. Las usan chat_cajos.py
# (terminal) y app_cajos.py (navegador), y fase5_finetune.py toma de aquí las
# constantes para que entrenamiento y uso nunca se desincronicen.
from pathlib import Path
from threading import Thread

carpeta = Path(__file__).parent
MODELO_BASE = "Qwen/Qwen2.5-1.5B-Instruct"
SISTEMA = "Eres un asistente útil."   # neutro: la identidad la aprende con LoRA
RUTA_LORA = carpeta / "llm_cajos_lora"


def cargar_cajos(dispositivo="cuda"):
    """Qwen + el adaptador LoRA de cajos, fusionado. Devuelve (modelo, tokenizer)."""
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    from peft import PeftModel
    tok = AutoTokenizer.from_pretrained(RUTA_LORA)
    base = AutoModelForCausalLM.from_pretrained(MODELO_BASE, dtype=torch.bfloat16).to(dispositivo)
    # merge_and_unload: suma las matrices de LoRA a los pesos originales una sola vez.
    # Con el adaptador separado se calculan aparte en cada token: medido, 7,5 vs 14,3 tokens/s.
    modelo = PeftModel.from_pretrained(base, RUTA_LORA).merge_and_unload()
    modelo.eval()
    return modelo, tok


def cargar_buscador():
    """El buscador RAG si existe el índice; si no, None (cajos responde de memoria)."""
    from rag import Buscador, RUTA_INDICE
    if not RUTA_INDICE.exists():
        print("⚠️  No hay índice RAG. Ejecuta rag_indexar.py para activarlo.")
        return None
    return Buscador()


def cargar_pintor():
    """SD-Turbo para dibujar, o None si no se puede cargar."""
    from imagenes import Pintor
    try:
        return Pintor()
    except Exception as e:   # sin internet la primera vez, o sin espacio en la GPU
        print(f"⚠️  No se pudo cargar SD-Turbo, cajos no podrá dibujar: {e}")
        return None


def generar_en_vivo(modelo, tok, mensajes, temperatura=0.4, max_tokens=500, herramientas=None):
    """Genera la respuesta en otro hilo y la va entregando trozo a trozo (streaming).
    Con `herramientas` (esquemas JSON) la plantilla de Qwen le explica al modelo cómo llamarlas."""
    from transformers import TextIteratorStreamer
    prompt = tok.apply_chat_template(mensajes, tools=herramientas, tokenize=False, add_generation_prompt=True)
    ids = tok(prompt, return_tensors="pt").to(modelo.device)
    streamer = TextIteratorStreamer(tok, skip_prompt=True, skip_special_tokens=True)

    def _generar():
        try:
            modelo.generate(
                **ids,
                streamer=streamer,
                max_new_tokens=max_tokens,
                do_sample=True,
                temperature=temperatura,
                top_p=0.9,
                repetition_penalty=1.1,
                pad_token_id=tok.eos_token_id,
            )
        except Exception as e:
            streamer.on_finalized_text(f"\n[Error interno de generación: {e}]", stream_end=True)

    Thread(target=_generar, daemon=True).start()
    yield from streamer
