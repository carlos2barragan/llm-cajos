# El cerebro de llm-cajos: un GPT (Transformer) construido pieza a pieza.
#
# Diferencia clave con el bigrama: aquí cada letra puede "mirar" a TODAS las
# letras anteriores (hasta tam_contexto) gracias a la SELF-ATTENTION.
from dataclasses import dataclass
import torch
import torch.nn as nn
import torch.nn.functional as F


@dataclass
class Config:
    tam_vocab: int = 92
    tam_contexto: int = 256   # cuántas letras hacia atrás puede mirar
    n_capas: int = 6          # cuántos bloques Transformer apilados
    n_cabezas: int = 6        # cuántas "atenciones" en paralelo por bloque
    n_embd: int = 384         # tamaño del vector que representa cada letra
    dropout: float = 0.2      # apaga neuronas al azar al entrenar (evita memorizar)


class CabezaAtencion(nn.Module):
    """Una cabeza de self-attention.

    Cada letra produce 3 vectores:
      - query (Q): "¿qué estoy buscando?"
      - key   (K): "¿qué contengo yo?"
      - value (V): "si te intereso, esto es lo que te paso"
    Si el Q de una letra se parece al K de otra, le presta atención
    y recoge su V.
    """
    def __init__(self, cfg, tam_cabeza):
        super().__init__()
        self.key = nn.Linear(cfg.n_embd, tam_cabeza, bias=False)
        self.query = nn.Linear(cfg.n_embd, tam_cabeza, bias=False)
        self.value = nn.Linear(cfg.n_embd, tam_cabeza, bias=False)
        self.dropout = nn.Dropout(cfg.dropout)
        # Máscara triangular: una letra NO puede ver el futuro (sería hacer trampa)
        self.register_buffer("mascara", torch.tril(torch.ones(cfg.tam_contexto, cfg.tam_contexto)))

    def forward(self, x):
        B, T, C = x.shape
        k, q, v = self.key(x), self.query(x), self.value(x)
        # Afinidad entre cada par de letras: producto escalar Q·K
        pesos = q @ k.transpose(-2, -1) * k.shape[-1] ** -0.5   # (B, T, T)
        pesos = pesos.masked_fill(self.mascara[:T, :T] == 0, float("-inf"))
        pesos = F.softmax(pesos, dim=-1)   # cada fila suma 1: reparto de atención
        pesos = self.dropout(pesos)
        return pesos @ v                   # mezcla ponderada de los values


class AtencionMulticabeza(nn.Module):
    """Varias cabezas en paralelo: cada una puede fijarse en cosas distintas
    (una en la palabra anterior, otra en si hay comillas abiertas, etc.)."""
    def __init__(self, cfg):
        super().__init__()
        tam_cabeza = cfg.n_embd // cfg.n_cabezas
        self.cabezas = nn.ModuleList([CabezaAtencion(cfg, tam_cabeza) for _ in range(cfg.n_cabezas)])
        self.proyeccion = nn.Linear(cfg.n_embd, cfg.n_embd)
        self.dropout = nn.Dropout(cfg.dropout)

    def forward(self, x):
        x = torch.cat([c(x) for c in self.cabezas], dim=-1)
        return self.dropout(self.proyeccion(x))


class FeedForward(nn.Module):
    """Después de "comunicarse" (atención), cada letra "piensa" por su cuenta."""
    def __init__(self, cfg):
        super().__init__()
        self.red = nn.Sequential(
            nn.Linear(cfg.n_embd, 4 * cfg.n_embd),
            nn.GELU(),
            nn.Linear(4 * cfg.n_embd, cfg.n_embd),
            nn.Dropout(cfg.dropout),
        )

    def forward(self, x):
        return self.red(x)


class Bloque(nn.Module):
    """Un bloque Transformer = comunicación (atención) + cómputo (feed-forward).
    Las sumas "x + ..." son conexiones residuales: ayudan a entrenar redes profundas."""
    def __init__(self, cfg):
        super().__init__()
        self.ln1 = nn.LayerNorm(cfg.n_embd)
        self.atencion = AtencionMulticabeza(cfg)
        self.ln2 = nn.LayerNorm(cfg.n_embd)
        self.ff = FeedForward(cfg)

    def forward(self, x):
        x = x + self.atencion(self.ln1(x))
        x = x + self.ff(self.ln2(x))
        return x


class GPT(nn.Module):
    def __init__(self, cfg: Config):
        super().__init__()
        self.cfg = cfg
        self.emb_token = nn.Embedding(cfg.tam_vocab, cfg.n_embd)       # QUÉ letra es
        self.emb_posicion = nn.Embedding(cfg.tam_contexto, cfg.n_embd) # DÓNDE está
        self.bloques = nn.Sequential(*[Bloque(cfg) for _ in range(cfg.n_capas)])
        self.ln_final = nn.LayerNorm(cfg.n_embd)
        self.cabeza_lm = nn.Linear(cfg.n_embd, cfg.tam_vocab)          # puntuación de cada posible letra siguiente
        self.apply(self._iniciar_pesos)

    def _iniciar_pesos(self, m):
        if isinstance(m, (nn.Linear, nn.Embedding)):
            nn.init.normal_(m.weight, mean=0.0, std=0.02)
        if isinstance(m, nn.Linear) and m.bias is not None:
            nn.init.zeros_(m.bias)

    def forward(self, idx, objetivos=None):
        B, T = idx.shape
        pos = torch.arange(T, device=idx.device)
        x = self.emb_token(idx) + self.emb_posicion(pos)
        x = self.bloques(x)
        logits = self.cabeza_lm(self.ln_final(x))
        if objetivos is None:
            return logits, None
        loss = F.cross_entropy(logits.view(-1, logits.size(-1)), objetivos.view(-1))
        return logits, loss

    @torch.no_grad()
    def generar(self, idx, n_nuevas, temperatura=1.0, top_k=None):
        """temperatura < 1 = más conservador; > 1 = más creativo/loco.
        top_k = solo elegir entre las k letras más probables."""
        for _ in range(n_nuevas):
            idx_cond = idx[:, -self.cfg.tam_contexto:]   # no puede ver más allá de su contexto
            logits, _ = self(idx_cond)
            logits = logits[:, -1, :] / temperatura
            if top_k is not None:
                v, _ = torch.topk(logits, top_k)
                logits[logits < v[:, [-1]]] = float("-inf")
            probs = F.softmax(logits, dim=-1)
            siguiente = torch.multinomial(probs, 1)
            idx = torch.cat([idx, siguiente], dim=1)
        return idx
