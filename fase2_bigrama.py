# Fase 2 - El primer modelo de lenguaje de llm-cajos: un BIGRAMA
#
# Idea: mirando SOLO la letra actual, predecir cuál será la siguiente.
# Ejemplo: después de "q" casi siempre viene "u". El modelo debe descubrirlo solo.
from pathlib import Path
import torch
import torch.nn as nn
import torch.nn.functional as F
from utiles_entreno import evaluar, graficar_curva

torch.manual_seed(1337)
dispositivo = "cuda" if torch.cuda.is_available() else "cpu"
carpeta = Path(__file__).parent

# ---------------------------------------------------------------
# 1) TOKENIZER: convertir texto en números
#    Nuestro "vocabulario" son todas las letras distintas del texto.
# ---------------------------------------------------------------
texto = (carpeta / "datos" / "quijote.txt").read_text(encoding="utf-8")
letras = sorted(set(texto))
tam_vocab = len(letras)
letra_a_num = {c: i for i, c in enumerate(letras)}
num_a_letra = {i: c for i, c in enumerate(letras)}

def codificar(s):    # "hola" -> [45, 52, 49, 38]
    return [letra_a_num[c] for c in s]

def decodificar(ns): # [45, 52, 49, 38] -> "hola"
    return "".join(num_a_letra[n] for n in ns)

print(f"Vocabulario: {tam_vocab} caracteres distintos")
print("Ejemplo:", "Sancho", "->", codificar("Sancho"))

# ---------------------------------------------------------------
# 2) DATOS: todo el libro como una larga lista de números.
#    90% para entrenar, 10% para validar (texto que el modelo NUNCA ve
#    al entrenar; sirve para comprobar que aprende y no solo memoriza).
# ---------------------------------------------------------------
datos = torch.tensor(codificar(texto), dtype=torch.long)
n = int(0.9 * len(datos))
datos_entreno, datos_valid = datos[:n], datos[n:]

TAM_LOTE = 64       # cuántos ejemplos procesamos a la vez
TAM_CONTEXTO = 32   # longitud de cada trocito de texto

def obtener_lote(parte):
    d = datos_entreno if parte == "entreno" else datos_valid
    ix = torch.randint(len(d) - TAM_CONTEXTO - 1, (TAM_LOTE,))
    x = torch.stack([d[i:i + TAM_CONTEXTO] for i in ix])          # entrada
    y = torch.stack([d[i + 1:i + TAM_CONTEXTO + 1] for i in ix])  # la "respuesta": la letra siguiente
    return x.to(dispositivo), y.to(dispositivo)

# ---------------------------------------------------------------
# 3) EL MODELO: una tabla de tam_vocab x tam_vocab.
#    Fila = letra actual, columna = "puntuación" de cada posible letra siguiente.
#    Al principio es aleatoria; entrenar = ajustar esos números.
# ---------------------------------------------------------------
class Bigrama(nn.Module):
    def __init__(self, tam_vocab):
        super().__init__()
        self.tabla = nn.Embedding(tam_vocab, tam_vocab)

    def forward(self, x, y=None):
        logits = self.tabla(x)  # (lote, contexto, tam_vocab)
        if y is None:
            return logits, None
        # LOSS (error): cross-entropy mide cuán "sorprendido" está el modelo
        # por la letra correcta. Cuanto más bajo, mejor predice.
        loss = F.cross_entropy(logits.view(-1, tam_vocab), y.view(-1))
        return logits, loss

    @torch.no_grad()
    def generar(self, x, n_nuevas):
        for _ in range(n_nuevas):
            logits, _ = self(x[:, -1:])                  # solo mira la última letra
            probs = F.softmax(logits[:, -1, :], dim=-1)  # puntuaciones -> probabilidades
            siguiente = torch.multinomial(probs, 1)      # elegimos al azar según esas probabilidades
            x = torch.cat([x, siguiente], dim=1)
        return x

modelo = Bigrama(tam_vocab).to(dispositivo)
print(f"Parámetros del modelo: {sum(p.numel() for p in modelo.parameters()):,}")

def escribir(n=300):
    inicio = torch.tensor([codificar("\n")], device=dispositivo)
    return decodificar(modelo.generar(inicio, n)[0].tolist())

print("\n===== ANTES de entrenar (modelo aleatorio) =====")
print(escribir())

# ---------------------------------------------------------------
# 4) ENTRENAMIENTO: repetir miles de veces:
#    predecir -> medir error -> calcular gradientes -> ajustar un poquito
# ---------------------------------------------------------------
optimizador = torch.optim.AdamW(modelo.parameters(), lr=1e-2)
PASOS = 5000
historial = {"paso": [], "entreno": [], "valid": []}

print("\n===== ENTRENANDO =====")
for paso in range(PASOS + 1):
    if paso % 500 == 0:
        l = evaluar(modelo, obtener_lote, ["entreno", "valid"], 50)
        historial["paso"].append(paso)
        historial["entreno"].append(l["entreno"])
        historial["valid"].append(l["valid"])
        print(f"paso {paso:5d} | loss entreno {l['entreno']:.3f} | loss valid {l['valid']:.3f}")

    x, y = obtener_lote("entreno")
    _, loss = modelo(x, y)
    optimizador.zero_grad()
    loss.backward()      # backpropagation: ¿hacia dónde mover cada número para reducir el error?
    optimizador.step()   # lo movemos un poquito en esa dirección

print("\n===== DESPUÉS de entrenar =====")
print(escribir())

# Gráfica del aprendizaje
graficar_curva(historial, "llm-cajos · Fase 2 · Bigrama", carpeta / "fase2_curva_loss.png")
print("\n📈 Gráfica guardada en fase2_curva_loss.png")

# Curiosidad: ¿qué aprendió después de la "q"?
probs_q = F.softmax(modelo.tabla.weight[letra_a_num["q"]], dim=-1)
top = torch.topk(probs_q, 3)
print("\nDespués de 'q', el modelo cree que viene:")
for p, i in zip(top.values.tolist(), top.indices.tolist()):
    print(f"  '{num_a_letra[i]}' con {p*100:.1f}% de probabilidad")
