# Fase 3 - Entrenar el GPT de llm-cajos con el Quijote
import time
from pathlib import Path
import torch
from modelo_gpt import GPT, Config
from utiles_entreno import autocast_bf16 as autocast, evaluar, graficar_curva

torch.manual_seed(1337)
dispositivo = "cuda"
carpeta = Path(__file__).parent

# ---- Hiperparámetros (los "ajustes" del entrenamiento) ----
TAM_LOTE = 64
PASOS = 5000
EVAL_CADA = 250
LR = 3e-4  # learning rate: cuánto ajustamos los pesos en cada paso

# ---- Tokenizer por caracteres (igual que en la Fase 2) ----
texto = (carpeta / "datos" / "quijote.txt").read_text(encoding="utf-8")
letras = sorted(set(texto))
letra_a_num = {c: i for i, c in enumerate(letras)}
num_a_letra = {i: c for i, c in enumerate(letras)}
codificar = lambda s: [letra_a_num[c] for c in s]
decodificar = lambda ns: "".join(num_a_letra[n] for n in ns)

datos = torch.tensor(codificar(texto), dtype=torch.long)
n = int(0.9 * len(datos))
datos_entreno, datos_valid = datos[:n], datos[n:]

cfg = Config(tam_vocab=len(letras))

def obtener_lote(parte):
    d = datos_entreno if parte == "entreno" else datos_valid
    ix = torch.randint(len(d) - cfg.tam_contexto - 1, (TAM_LOTE,))
    x = torch.stack([d[i:i + cfg.tam_contexto] for i in ix])
    y = torch.stack([d[i + 1:i + cfg.tam_contexto + 1] for i in ix])
    return x.to(dispositivo, non_blocking=True), y.to(dispositivo, non_blocking=True)

modelo = GPT(cfg).to(dispositivo)
print(f"🧠 llm-cajos tiene {sum(p.numel() for p in modelo.parameters())/1e6:.2f} millones de parámetros", flush=True)

optimizador = torch.optim.AdamW(modelo.parameters(), lr=LR)

def muestra(n=200):
    modelo.eval()
    inicio = torch.tensor([codificar("—")], device=dispositivo)
    with autocast():
        salida = modelo.generar(inicio, n, temperatura=0.8, top_k=40)
    modelo.train()
    return decodificar(salida[0].tolist())

historial = {"paso": [], "entreno": [], "valid": []}
mejor_valid = float("inf")
t0 = time.time()

for paso in range(PASOS + 1):
    if paso % EVAL_CADA == 0:
        l = evaluar(modelo, obtener_lote, ["entreno", "valid"], 40, autocast)
        historial["paso"].append(paso)
        historial["entreno"].append(l["entreno"])
        historial["valid"].append(l["valid"])
        mins = (time.time() - t0) / 60
        print(f"paso {paso:5d} | loss entreno {l['entreno']:.3f} | valid {l['valid']:.3f} | {mins:.1f} min", flush=True)
        # Guardamos el mejor modelo (el de menor error en validación)
        if l["valid"] < mejor_valid:
            mejor_valid = l["valid"]
            torch.save({"modelo": modelo.state_dict(), "cfg": cfg.__dict__, "letras": letras},
                       carpeta / "llm_cajos.pt")
        if paso % 1000 == 0:
            print("   📝 muestra:", muestra(150).replace("\n", " "), flush=True)

    x, y = obtener_lote("entreno")
    with autocast():
        _, loss = modelo(x, y)
    optimizador.zero_grad(set_to_none=True)
    loss.backward()
    torch.nn.utils.clip_grad_norm_(modelo.parameters(), 1.0)  # evita "saltos" bruscos
    optimizador.step()

print(f"\n✅ Entrenamiento terminado en {(time.time()-t0)/60:.1f} min. Mejor loss valid: {mejor_valid:.3f}", flush=True)
print("💾 Modelo guardado en llm_cajos.pt", flush=True)

graficar_curva(historial, "llm-cajos · Fase 3 · GPT", carpeta / "fase3_curva_loss.png")

print("\n===== llm-cajos escribe (modelo final) =====", flush=True)
print(muestra(800), flush=True)
