# Imágenes para llm-cajos con SD-Turbo (Stability AI), un modelo de DIFUSIÓN.
#
# Un LLM como cajos solo genera texto. Para imágenes usamos otro tipo de modelo:
# empieza con ruido aleatorio y lo va "limpiando" paso a paso, guiado por un texto
# (el prompt), hasta que aparece una imagen. SD-Turbo está "destilado": aprendió a
# hacer en 1 paso lo que Stable Diffusion normal hace en 20-50. Por eso es tan rápido.
#
# Licencia: Stability AI Community License. Gratis para uso personal; para usos
# comerciales, revisa sus condiciones en https://huggingface.co/stabilityai/sd-turbo
import re
import time
from pathlib import Path
import torch

carpeta = Path(__file__).parent
CARPETA_IMAGENES = carpeta / "imagenes"
MODELO_IMAGEN = "stabilityai/sd-turbo"

# Frases con las que el usuario pide un dibujo. Usamos reglas simples en vez de
# preguntarle al LLM: son instantáneas y no fallan con frases típicas.
PATRON_DIBUJO = re.compile(
    r"^\s*(dib[uú]ja(me)?|p[ií]nta(me)?|ilustra(me)?|"
    r"(haz|hazme|crea|cr[eé]ame|genera|gen[eé]rame)\s+(un|una)\s+(dibujo|imagen|ilustraci[oó]n|foto|pintura))\b",
    re.IGNORECASE,
)


def es_pedido_de_dibujo(texto):
    return bool(PATRON_DIBUJO.match(texto))


@torch.no_grad()
def escribir_prompt(modelo, tok, pedido):
    """El LLM como "herramienta": convierte "dibuja un dragón triste" en un prompt en
    inglés detallado, que es lo que mejor entiende SD-Turbo. Lo escribe cajos con su
    adaptador LoRA ya fusionado; por si su personalidad mete emojis, se limpian al final."""
    instruccion = ("Turn this request (in Spanish) into a short ENGLISH prompt for Stable Diffusion that "
                   "describes the image: subject, style, lighting, key details. Reply ONLY with the prompt, "
                   "in one line, at most 40 words.\nRequest: ")
    # "Few-shot": dos ejemplos resueltos antes del pedido real. Con la personalidad de
    # cajos fusionada, una instrucción sola no bastaba (a veces respondía en español).
    mensajes = [
        {"role": "system", "content": "You write prompts for image generation models like Stable Diffusion."},
        {"role": "user", "content": instruccion + "dibuja un gato durmiendo al sol"},
        {"role": "assistant", "content": "a fluffy orange cat sleeping in a sunbeam on a wooden floor, "
                                         "cozy illustration, warm soft light, detailed fur"},
        {"role": "user", "content": instruccion + "pinta una ciudad futurista de noche"},
        {"role": "assistant", "content": "a futuristic city at night, neon lights reflecting on wet streets, "
                                         "flying cars, cyberpunk digital painting, high detail"},
        {"role": "user", "content": instruccion + pedido},
    ]
    ids = tok(tok.apply_chat_template(mensajes, tokenize=False, add_generation_prompt=True),
              return_tensors="pt").to(modelo.device)
    salida = modelo.generate(**ids, max_new_tokens=80, do_sample=False, pad_token_id=tok.eos_token_id)
    texto = tok.decode(salida[0, ids["input_ids"].shape[1]:], skip_special_tokens=True).strip()
    texto = texto.splitlines()[0] if texto else pedido
    texto = re.sub(r"[\U0001F000-\U0001FAFF☀-➿️]", "", texto)   # fuera emojis
    texto = re.sub(r'^(prompt\s*:\s*)|["“”]', "", texto, flags=re.IGNORECASE).strip()
    # Por si aun así empieza con una orden ("Draw a dragon..."): SD-Turbo prefiere descripciones
    return re.sub(r"^(draw|create|generate|paint|illustrate|make)\s+(me\s+)?", "", texto, flags=re.IGNORECASE)


class Pintor:
    def __init__(self, dispositivo="cuda"):
        from diffusers import AutoPipelineForText2Image
        self.pipe = AutoPipelineForText2Image.from_pretrained(
            MODELO_IMAGEN, dtype=torch.float16, variant="fp16"
        ).to(dispositivo)
        self.pipe.set_progress_bar_config(disable=True)
        CARPETA_IMAGENES.mkdir(exist_ok=True)

    @torch.no_grad()
    def dibujar(self, prompt_en, pasos=2, semilla=None):
        """Genera una imagen de 512x512 y la guarda en imagenes/. Devuelve (ruta, segundos).
        guidance_scale=0: los modelos Turbo no usan "classifier-free guidance"."""
        generador = torch.Generator("cuda").manual_seed(semilla) if semilla is not None else None
        t0 = time.time()
        imagen = self.pipe(prompt=prompt_en, num_inference_steps=pasos, guidance_scale=0.0,
                           width=512, height=512, generator=generador).images[0]
        segundos = time.time() - t0
        ruta = CARPETA_IMAGENES / f"cajos_{time.strftime('%Y%m%d_%H%M%S')}_{int(t0 * 1000) % 1000:03d}.png"
        imagen.save(ruta)
        return ruta, segundos
