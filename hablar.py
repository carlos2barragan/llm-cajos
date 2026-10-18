# Habla con llm-cajos: escribe un comienzo y él continúa al estilo del Quijote.
# Uso:  python hablar.py
from pathlib import Path
import torch
from modelo_gpt import GPT, Config

carpeta = Path(__file__).parent
dispositivo = "cuda" if torch.cuda.is_available() else "cpu"

ckpt = torch.load(carpeta / "llm_cajos.pt", map_location=dispositivo)
letras = ckpt["letras"]
letra_a_num = {c: i for i, c in enumerate(letras)}
modelo = GPT(Config(**ckpt["cfg"])).to(dispositivo)
modelo.load_state_dict(ckpt["modelo"])
modelo.eval()

TEMPERATURA = 0.8
LONGITUD = 400

print("🗡️  llm-cajos listo. Escribe un comienzo (o 'salir').")
while True:
    inicio = input("\nTú > ")
    if inicio.strip().lower() == "salir":
        break
    # Quitamos letras que el modelo no conoce
    inicio = "".join(c for c in inicio if c in letra_a_num) or "\n"
    idx = torch.tensor([[letra_a_num[c] for c in inicio]], device=dispositivo)
    with torch.autocast(device_type="cuda", dtype=torch.bfloat16, enabled=dispositivo == "cuda"):
        salida = modelo.generar(idx, LONGITUD, temperatura=TEMPERATURA, top_k=40)
    print("llm-cajos >", "".join(letras[i] for i in salida[0].tolist()))
