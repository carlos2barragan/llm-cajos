# Habla con llm-cajos v2: escribe el inicio de un cuento (en inglés) y él lo termina.
# Uso:  python -m cajos.laboratorio.hablar_cuentos
import torch
from tokenizers import Tokenizer

from ..rutas import DATOS, MODELOS
from .modelo_gpt_v2 import GPT, Config

dispositivo = "cuda" if torch.cuda.is_available() else "cpu"

tok = Tokenizer.from_file(str(DATOS / "tinystories" / "tokenizer.json"))
id_fin = tok.token_to_id("<|endoftext|>")
ckpt = torch.load(MODELOS / "llm_cajos_v2.pt", map_location=dispositivo)
modelo = GPT(Config(**ckpt["cfg"])).to(dispositivo)
modelo.load_state_dict(ckpt["modelo"])
modelo.eval()

TEMPERATURA = 0.8

print("📖 llm-cajos v2 listo. Escribe el inicio de un cuento en inglés (o 'salir').")
print("   Ejemplo: Once upon a time, there was a brave cat")
while True:
    inicio = input("\nTú > ").strip()
    if inicio.lower() == "salir":
        break
    idx = torch.tensor([tok.encode(inicio or "Once upon a time").ids], device=dispositivo)
    with torch.autocast(device_type="cuda", dtype=torch.bfloat16, enabled=dispositivo == "cuda"):
        salida = modelo.generar(idx, 500, temperatura=TEMPERATURA, top_k=40, id_fin=id_fin)
    print("\nllm-cajos >", tok.decode(salida[0].tolist()).replace("<|endoftext|>", ""))
