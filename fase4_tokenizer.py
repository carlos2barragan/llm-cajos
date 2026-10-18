# Fase 4 (paso 1) - Entrenar un tokenizer BPE y convertir TinyStories en números
#
# En la Fase 3 cada LETRA era un token. Ahora usamos BPE (Byte Pair Encoding),
# el método de GPT: empieza con letras y va FUSIONANDO los pares que más se repiten.
#   "t" + "h" -> "th",  "th" + "e" -> "the",  " " + "the" -> " the" ...
# Así una palabra común es 1 token, y una rara se parte en trozos.
# Ventaja: el modelo "ve" ~4 veces más texto con el mismo contexto.
from pathlib import Path
import numpy as np
from tokenizers import Tokenizer, models, trainers, pre_tokenizers, decoders

carpeta = Path(__file__).parent / "datos" / "tinystories"
TAM_VOCAB = 4096
FIN = "<|endoftext|>"   # separador entre cuentos

# ---- 1) Entrenar el tokenizer con una muestra (~100 MB basta) ----
def muestra_texto(ruta, max_bytes=100_000_000):
    with open(ruta, encoding="utf-8", errors="ignore") as f:
        leido = 0
        for linea in f:
            leido += len(linea)
            if leido > max_bytes:
                break
            yield linea

tok = Tokenizer(models.BPE())
tok.pre_tokenizer = pre_tokenizers.ByteLevel(add_prefix_space=False)
tok.decoder = decoders.ByteLevel()
entrenador = trainers.BpeTrainer(
    vocab_size=TAM_VOCAB,
    special_tokens=[FIN],
    initial_alphabet=pre_tokenizers.ByteLevel.alphabet(),
)
print("🔤 Entrenando tokenizer BPE...", flush=True)
tok.train_from_iterator(muestra_texto(carpeta / "train.txt"), trainer=entrenador)
tok.save(str(carpeta / "tokenizer.json"))

ejemplo = "Once upon a time, there was a little dog named Max."
ids = tok.encode(ejemplo).ids
print(f"Ejemplo: {ejemplo!r}")
print(f"  -> {len(ids)} tokens: {[tok.id_to_token(i) for i in ids]}")
print(f"  (con letras habrían sido {len(ejemplo)} tokens)\n", flush=True)

# ---- 2) Convertir todo el texto en números y guardarlo en binario ----
# uint16 alcanza (vocab 4096 < 65535) y ocupa la mitad que int32.
id_fin = tok.token_to_id(FIN)

def leer_cuentos(ruta, por_lote=20_000):
    with open(ruta, encoding="utf-8", errors="ignore") as f:
        texto_lote, actual = [], []
        for linea in f:
            if linea.strip() == FIN:
                cuento = "".join(actual).strip()
                if cuento:
                    texto_lote.append(cuento)
                actual = []
                if len(texto_lote) >= por_lote:
                    yield texto_lote
                    texto_lote = []
            else:
                actual.append(linea)
        if actual and "".join(actual).strip():
            texto_lote.append("".join(actual).strip())
        if texto_lote:
            yield texto_lote

for parte in ["valid", "train"]:
    trozos, n_cuentos = [], 0
    for lote in leer_cuentos(carpeta / f"{parte}.txt"):
        for enc in tok.encode_batch(lote):   # en paralelo usando todos tus núcleos
            trozos.append(np.array(enc.ids + [id_fin], dtype=np.uint16))
        n_cuentos += len(lote)
        print(f"  {parte}: {n_cuentos:,} cuentos tokenizados...", end="\r", flush=True)
    datos = np.concatenate(trozos)
    datos.tofile(carpeta / f"{parte}.bin")
    print(f"✅ {parte}: {n_cuentos:,} cuentos -> {len(datos)/1e6:.1f} millones de tokens", flush=True)
