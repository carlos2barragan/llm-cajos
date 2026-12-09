# Fase 4 (paso 2) - Entrenar llm-cajos v2 con TinyStories
#
# Novedades de entrenamiento "profesional":
#  - Learning rate con WARMUP + COSENO: empieza suave, sube, y va bajando al final
#    para "asentar" lo aprendido.
#  - GRADIENT ACCUMULATION: sumamos varios mini-lotes antes de actualizar, para
#    simular un lote grande sin que se nos llene la VRAM.
#  - CHECKPOINTS con REANUDACIÓN: si cortas el entrenamiento (Ctrl+C, apagón...)
#    vuelve a ejecutar el script y continúa donde se quedó.
#
# Uso:  python -m cajos.laboratorio.fase4_entrenar            (entrena / reanuda)
#       python -m cajos.laboratorio.fase4_entrenar --prueba   (solo mide la velocidad)
import math
import sys
import time
import numpy as np
import torch
from tokenizers import Tokenizer
from .modelo_gpt_v2 import GPT, Config
from ..rutas import DATOS, MODELOS, RESULTADOS
from .utiles import autocast_bf16 as autocast, evaluar, graficar_curva

torch.manual_seed(1337)
torch.backends.cuda.matmul.allow_tf32 = True
dispositivo = "cuda"
carpeta_datos = DATOS / "tinystories"
ruta_ckpt = MODELOS / "llm_cajos_v2.pt"

# ---- Hiperparámetros ----
MINI_LOTE = 32          # secuencias por pasada (lo que cabe en VRAM)
ACUMULAR = 4            # mini-lotes por actualización -> lote efectivo 128 x 512 = 65k tokens
PASOS = 6000
LR_MAX = 1e-3
LR_MIN = 1e-4
CALENTAMIENTO = 300     # pasos de warmup
EVAL_CADA = 250
MUESTRA_CADA = 1000

tok = Tokenizer.from_file(str(carpeta_datos / "tokenizer.json"))
id_fin = tok.token_to_id("<|endoftext|>")
cfg = Config(tam_vocab=tok.get_vocab_size())

# memmap: el archivo se lee del disco a trozos, no hace falta cargar 1 GB en RAM
datos = {p: np.memmap(carpeta_datos / f"{p}.bin", dtype=np.uint16, mode="r") for p in ["train", "valid"]}

def obtener_lote(parte):
    d = datos[parte]
    ix = np.random.randint(0, len(d) - cfg.tam_contexto - 1, MINI_LOTE)
    x = torch.from_numpy(np.stack([d[i:i + cfg.tam_contexto] for i in ix]).astype(np.int64))
    y = torch.from_numpy(np.stack([d[i + 1:i + 1 + cfg.tam_contexto] for i in ix]).astype(np.int64))
    return x.pin_memory().to(dispositivo, non_blocking=True), y.pin_memory().to(dispositivo, non_blocking=True)

def lr_en(paso):
    if paso < CALENTAMIENTO:
        return LR_MAX * (paso + 1) / CALENTAMIENTO
    progreso = (paso - CALENTAMIENTO) / max(1, PASOS - CALENTAMIENTO)
    return LR_MIN + 0.5 * (LR_MAX - LR_MIN) * (1 + math.cos(math.pi * min(progreso, 1.0)))

modelo = GPT(cfg).to(dispositivo)
print(f"🧠 llm-cajos v2: {sum(p.numel() for p in modelo.parameters())/1e6:.1f} millones de parámetros", flush=True)
print(f"📚 Datos: {len(datos['train'])/1e6:.0f} M tokens de entreno, {len(datos['valid'])/1e6:.1f} M de validación", flush=True)

# Weight decay solo a las matrices (no a sesgos ni LayerNorm)
decae = [p for p in modelo.parameters() if p.dim() >= 2]
no_decae = [p for p in modelo.parameters() if p.dim() < 2]
optimizador = torch.optim.AdamW(
    [{"params": decae, "weight_decay": 0.1}, {"params": no_decae, "weight_decay": 0.0}],
    lr=LR_MAX, betas=(0.9, 0.95), fused=True,
)

paso_inicial, historial, mejor_valid = 0, {"paso": [], "entreno": [], "valid": []}, float("inf")
if ruta_ckpt.exists() and "--prueba" not in sys.argv:
    ckpt = torch.load(ruta_ckpt, map_location=dispositivo)
    modelo.load_state_dict(ckpt["modelo"])
    optimizador.load_state_dict(ckpt["optimizador"])
    paso_inicial, historial, mejor_valid = ckpt["paso"] + 1, ckpt["historial"], ckpt["mejor_valid"]
    print(f"🔁 Reanudando desde el paso {paso_inicial}", flush=True)

def guardar(paso):
    torch.save({"modelo": modelo.state_dict(), "optimizador": optimizador.state_dict(),
                "cfg": cfg.__dict__, "paso": paso, "historial": historial, "mejor_valid": mejor_valid},
               ruta_ckpt)

def cuento(inicio="Once upon a time", n=250):
    modelo.eval()
    idx = torch.tensor([tok.encode(inicio).ids], device=dispositivo)
    with autocast():
        salida = modelo.generar(idx, n, temperatura=0.8, top_k=40, id_fin=id_fin)
    modelo.train()
    return tok.decode(salida[0].tolist()).replace("<|endoftext|>", "")

# ---- Modo prueba: medir velocidad con 20 pasos ----
if "--prueba" in sys.argv:
    for i in range(25):
        if i == 5:
            torch.cuda.synchronize(); t0 = time.time()
        for _ in range(ACUMULAR):
            x, y = obtener_lote("train")
            with autocast():
                _, loss = modelo(x, y)
            (loss / ACUMULAR).backward()
        optimizador.step(); optimizador.zero_grad(set_to_none=True)
    torch.cuda.synchronize()
    seg = (time.time() - t0) / 20
    print(f"⏱️  {seg:.2f} s por paso | {MINI_LOTE*ACUMULAR*cfg.tam_contexto/seg/1000:.0f}k tokens/s", flush=True)
    print(f"   {PASOS} pasos tardarían ~{seg*PASOS/60:.0f} min", flush=True)
    print(f"   VRAM máxima usada: {torch.cuda.max_memory_allocated()/1024**3:.1f} GB", flush=True)
    sys.exit()

# ---- Entrenamiento ----
t0 = time.time()
for paso in range(paso_inicial, PASOS + 1):
    if paso % EVAL_CADA == 0:
        l = evaluar(modelo, obtener_lote, ["train", "valid"], 20, autocast)
        historial["paso"].append(paso); historial["entreno"].append(l["train"]); historial["valid"].append(l["valid"])
        mejor_valid = min(mejor_valid, l["valid"])
        print(f"paso {paso:5d} | loss entreno {l['train']:.3f} | valid {l['valid']:.3f} | "
              f"lr {lr_en(paso):.1e} | {(time.time()-t0)/60:.1f} min", flush=True)
        guardar(paso)
        if paso % MUESTRA_CADA == 0:
            print("   📝 muestra:", cuento(n=120).replace("\n", " "), flush=True)
    if paso == PASOS:
        break

    for g in optimizador.param_groups:
        g["lr"] = lr_en(paso)
    for _ in range(ACUMULAR):
        x, y = obtener_lote("train")
        with autocast():
            _, loss = modelo(x, y)
        (loss / ACUMULAR).backward()
    torch.nn.utils.clip_grad_norm_(modelo.parameters(), 1.0)
    optimizador.step()
    optimizador.zero_grad(set_to_none=True)

print(f"\n✅ Entrenamiento terminado en {(time.time()-t0)/60:.1f} min. Mejor loss valid: {mejor_valid:.3f}", flush=True)

graficar_curva(historial, "llm-cajos v2 · Fase 4 · TinyStories", RESULTADOS / "fase4_curva_loss.png")

for inicio in ["Once upon a time", "Tom and his dog", "The little dragon was sad because"]:
    print(f"\n===== llm-cajos v2: '{inicio}' =====", flush=True)
    print(cuento(inicio, 400), flush=True)
