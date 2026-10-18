# Fase 5 - Fine-tuning con LoRA: convertir un modelo real (Qwen) en llm-cajos
#
# Ya no entrenamos desde cero. Partimos de Qwen2.5-1.5B-Instruct: ~1.500 millones
# de parámetros, entrenado por Alibaba con BILLONES de tokens. Ya sabe español,
# conversar y mucho del mundo. Solo le enseñamos QUIÉN ES y CÓMO HABLA.
#
# LoRA: congelamos los 1.500M de pesos originales y añadimos matrices pequeñitas
# (A y B) al lado de algunas capas. Solo entrenamos esas -> ~1% de parámetros.
#     salida = W·x  +  (B·A)·x      W congelada, A y B se entrenan
#
# Historial de intentos:
#  v1: Qwen 0.5B, 4 épocas, LR 2e-4 -> memorizó de más, soltaba chino, inventaba.
#  v2: Qwen 1.5B, 3 épocas, LR 1e-4 -> sin chino, pero fantaseaba sobre su vida.
#  v3: + replay (40 preguntas generales) -> mejor, pero seguía adornando datos.
#  v4: + datos ampliados (cada dato repetido de varias formas, ejemplos de
#      "no lo sé", explicaciones técnicas corregidas) + replay de ~100 preguntas.
import json
import random
import time
from pathlib import Path
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer
from peft import LoraConfig, get_peft_model
from cajos import MODELO_BASE, SISTEMA, RUTA_LORA   # los mismos que usan el chat y la app

torch.manual_seed(1337)
random.seed(1337)
carpeta_datos = Path(__file__).parent / "datos"
EPOCAS = 3
LR = 1e-4

# Preguntas que NO están en los datos: sirven de "examen" para ver si generaliza
EXAMEN = [
    "Hola, ¿quién eres tú?",
    "¿Quién te construyó y dónde funcionas?",
    "¿Cómo se llama la persona que te hizo?",
    "¿Eres un producto de Microsoft?",
    "Explícame en pocas palabras cómo funciona LoRA",
    "¿Cómo genera imágenes Stable Diffusion?",
    "¿Qué día de la semana es hoy?",
    "¿Cuál es la capital de Japón?",
    "Cuéntame un chiste de programadores",
]

tok = AutoTokenizer.from_pretrained(MODELO_BASE)
tok.padding_side = "left"   # para generar en lotes, el relleno va a la izquierda
modelo = AutoModelForCausalLM.from_pretrained(MODELO_BASE, dtype=torch.bfloat16).to("cuda")

def mensajes(pregunta, respuesta=None):
    m = [{"role": "system", "content": SISTEMA}, {"role": "user", "content": pregunta}]
    if respuesta is not None:
        m.append({"role": "assistant", "content": respuesta})
    return m

@torch.no_grad()
def responder_lote(preguntas, max_tokens=200, temperatura=0.4):
    """Genera respuestas para varias preguntas a la vez (mucho más rápido que de una en una)."""
    modelo.eval()
    prompts = [tok.apply_chat_template(mensajes(p), tokenize=False, add_generation_prompt=True) for p in preguntas]
    ids = tok(prompts, return_tensors="pt", padding=True).to("cuda")
    salida = modelo.generate(**ids, max_new_tokens=max_tokens, do_sample=True, temperature=temperatura,
                             top_p=0.9, repetition_penalty=1.1, pad_token_id=tok.eos_token_id)
    return [tok.decode(s[ids["input_ids"].shape[1]:], skip_special_tokens=True).strip() for s in salida]

def examen(titulo):
    print("\n" + "=" * 60 + f"\n{titulo}\n" + "=" * 60, flush=True)
    torch.manual_seed(0)
    for p, r in zip(EXAMEN, responder_lote(EXAMEN)):
        print(f"\n🧑 {p}\n🤖 {r}", flush=True)

examen("ANTES del fine-tuning (Qwen original)")

# ---- Datos de personalidad: todos los archivos personalidad*.jsonl ----
def leer_jsonl(ruta):
    return [json.loads(l) for l in ruta.read_text(encoding="utf-8").splitlines() if l.strip()]

ejemplos = []
for ruta in sorted(carpeta_datos.glob("personalidad*.jsonl")):
    ejemplos += leer_jsonl(ruta)
n_personalidad = len(ejemplos)

# ---- REPLAY: preguntas generales respondidas por el PROPIO modelo original ----
# Si solo le damos ejemplos donde habla de sí mismo, aprende que su "estilo" es
# fantasear sobre su vida e inventa datos. Con el repaso no olvida responder normal.
# Se guardan en disco y solo se generan las que falten.
ruta_replay = carpeta_datos / "replay_qwen.jsonl"
replay = leer_jsonl(ruta_replay) if ruta_replay.exists() else []
ya_hechas = {e["pregunta"] for e in replay}
generales = [l.strip() for l in (carpeta_datos / "preguntas_generales.txt").read_text(encoding="utf-8").splitlines() if l.strip()]
pendientes = [p for p in generales if p not in ya_hechas]
if pendientes:
    print(f"\n🔁 Generando {len(pendientes)} respuestas de repaso con el modelo original...", flush=True)
    for i in range(0, len(pendientes), 8):
        lote = pendientes[i:i + 8]
        for p, r in zip(lote, responder_lote(lote, max_tokens=300, temperatura=0.3)):
            replay.append({"pregunta": p, "respuesta": r})
        print(f"   {min(i + 8, len(pendientes))}/{len(pendientes)}", flush=True)
    ruta_replay.write_text("\n".join(json.dumps(e, ensure_ascii=False) for e in replay) + "\n", encoding="utf-8")
ejemplos += replay
print(f"\n📚 {n_personalidad} ejemplos de personalidad + {len(replay)} de repaso = {len(ejemplos)}", flush=True)

# ---- Tokenizar ----
# Truco importante: el loss solo se calcula sobre la RESPUESTA. No queremos que
# el modelo aprenda a escribir preguntas, sino a responderlas. Las posiciones de
# la pregunta se marcan con -100, que PyTorch ignora en el cross-entropy.
datos = []
for e in ejemplos:
    prompt = tok.apply_chat_template(mensajes(e["pregunta"]), tokenize=False, add_generation_prompt=True)
    completo = tok.apply_chat_template(mensajes(e["pregunta"], e["respuesta"]), tokenize=False)
    ids_prompt = tok(prompt)["input_ids"]
    ids = tok(completo)["input_ids"]
    etiquetas = [-100] * len(ids_prompt) + ids[len(ids_prompt):]
    datos.append((torch.tensor(ids), torch.tensor(etiquetas)))

# ---- Añadir LoRA ----
config_lora = LoraConfig(
    r=16,               # "rango": tamaño de las matrices pequeñas
    lora_alpha=32,      # cuánto pesan los cambios de LoRA
    lora_dropout=0.05,
    target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
    task_type="CAUSAL_LM",
)
modelo = get_peft_model(modelo, config_lora)
entrenables = sum(p.numel() for p in modelo.parameters() if p.requires_grad)
totales = sum(p.numel() for p in modelo.parameters())
print(f"🔧 LoRA: entrenamos {entrenables/1e6:.1f}M de {totales/1e6:.0f}M parámetros ({100*entrenables/totales:.1f}%)", flush=True)

optimizador = torch.optim.AdamW([p for p in modelo.parameters() if p.requires_grad], lr=LR)

# ---- Entrenar (lote de 1 ejemplo; EPOCAS vueltas al dataset) ----
t0 = time.time()
modelo.train()
for epoca in range(EPOCAS):
    random.shuffle(datos)
    total = 0.0
    for ids, etiquetas in datos:
        salida = modelo(input_ids=ids[None].to("cuda"), labels=etiquetas[None].to("cuda"))
        salida.loss.backward()
        optimizador.step()
        optimizador.zero_grad(set_to_none=True)
        total += salida.loss.item()
    print(f"época {epoca+1}/{EPOCAS} | loss medio {total/len(datos):.3f} | {time.time()-t0:.0f} s", flush=True)

# Solo se guardan las matrices LoRA: unos pocos MB en vez de 3 GB
modelo.save_pretrained(RUTA_LORA)
tok.save_pretrained(RUTA_LORA)
print("💾 Adaptador LoRA guardado en llm_cajos_lora/", flush=True)

examen("DESPUÉS del fine-tuning (llm-cajos)")
