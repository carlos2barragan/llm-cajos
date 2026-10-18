# llm-cajos v2: el mismo GPT de la Fase 3, pero con las optimizaciones que usan
# los modelos reales. Las ideas son idénticas; solo cambia la eficiencia.
#
# Cambios respecto a modelo_gpt.py:
#  1. Q, K y V se calculan con UNA sola capa (más rápido que 3 separadas).
#  2. scaled_dot_product_attention: PyTorch usa "Flash Attention", una versión
#     de la atención que no guarda la matriz T x T completa -> mucho menos VRAM.
#  3. Weight tying: la tabla de embeddings de entrada y la capa de salida
#     comparten pesos (ahorra parámetros y suele mejorar el resultado).
from dataclasses import dataclass
import math
import torch
import torch.nn as nn
import torch.nn.functional as F


@dataclass
class Config:
    tam_vocab: int = 4096
    tam_contexto: int = 512
    n_capas: int = 8
    n_cabezas: int = 8
    n_embd: int = 512
    dropout: float = 0.0   # con tantísimos datos casi no hay riesgo de memorizar


class AtencionCausal(nn.Module):
    def __init__(self, cfg):
        super().__init__()
        self.n_cabezas = cfg.n_cabezas
        self.qkv = nn.Linear(cfg.n_embd, 3 * cfg.n_embd, bias=False)
        self.proyeccion = nn.Linear(cfg.n_embd, cfg.n_embd, bias=False)
        self.proyeccion.es_residual = True
        self.dropout = cfg.dropout

    def forward(self, x):
        B, T, C = x.shape
        q, k, v = self.qkv(x).split(C, dim=2)
        # (B, T, C) -> (B, cabezas, T, tam_cabeza): todas las cabezas a la vez
        q, k, v = [t.view(B, T, self.n_cabezas, C // self.n_cabezas).transpose(1, 2) for t in (q, k, v)]
        y = F.scaled_dot_product_attention(
            q, k, v, is_causal=True, dropout_p=self.dropout if self.training else 0.0
        )
        y = y.transpose(1, 2).contiguous().view(B, T, C)
        return self.proyeccion(y)


class MLP(nn.Module):
    def __init__(self, cfg):
        super().__init__()
        self.subir = nn.Linear(cfg.n_embd, 4 * cfg.n_embd, bias=False)
        self.bajar = nn.Linear(4 * cfg.n_embd, cfg.n_embd, bias=False)
        self.bajar.es_residual = True
        self.dropout = nn.Dropout(cfg.dropout)

    def forward(self, x):
        return self.dropout(self.bajar(F.gelu(self.subir(x))))


class Bloque(nn.Module):
    def __init__(self, cfg):
        super().__init__()
        self.ln1 = nn.LayerNorm(cfg.n_embd)
        self.atencion = AtencionCausal(cfg)
        self.ln2 = nn.LayerNorm(cfg.n_embd)
        self.mlp = MLP(cfg)

    def forward(self, x):
        x = x + self.atencion(self.ln1(x))
        x = x + self.mlp(self.ln2(x))
        return x


class GPT(nn.Module):
    def __init__(self, cfg: Config):
        super().__init__()
        self.cfg = cfg
        self.emb_token = nn.Embedding(cfg.tam_vocab, cfg.n_embd)
        self.emb_posicion = nn.Embedding(cfg.tam_contexto, cfg.n_embd)
        self.bloques = nn.ModuleList([Bloque(cfg) for _ in range(cfg.n_capas)])
        self.ln_final = nn.LayerNorm(cfg.n_embd)
        self.cabeza_lm = nn.Linear(cfg.n_embd, cfg.tam_vocab, bias=False)
        self.cabeza_lm.weight = self.emb_token.weight   # weight tying
        self.apply(self._iniciar_pesos)

    def _iniciar_pesos(self, m):
        if isinstance(m, nn.Linear):
            std = 0.02
            # Las capas que suman al "camino residual" empiezan más pequeñas
            # para que la señal no crezca sin control al apilar muchos bloques.
            if getattr(m, "es_residual", False):
                std /= math.sqrt(2 * self.cfg.n_capas)
            nn.init.normal_(m.weight, mean=0.0, std=std)
            if m.bias is not None:
                nn.init.zeros_(m.bias)
        elif isinstance(m, nn.Embedding):
            nn.init.normal_(m.weight, mean=0.0, std=0.02)

    def forward(self, idx, objetivos=None):
        B, T = idx.shape
        pos = torch.arange(T, device=idx.device)
        x = self.emb_token(idx) + self.emb_posicion(pos)
        for bloque in self.bloques:
            x = bloque(x)
        logits = self.cabeza_lm(self.ln_final(x))
        if objetivos is None:
            return logits, None
        loss = F.cross_entropy(logits.view(-1, logits.size(-1)).float(), objetivos.view(-1))
        return logits, loss

    @torch.no_grad()
    def generar(self, idx, n_nuevas, temperatura=1.0, top_k=None, id_fin=None):
        for _ in range(n_nuevas):
            idx_cond = idx[:, -self.cfg.tam_contexto:]
            logits, _ = self(idx_cond)
            logits = logits[:, -1, :].float() / temperatura
            if top_k is not None:
                v, _ = torch.topk(logits, top_k)
                logits[logits < v[:, [-1]]] = float("-inf")
            siguiente = torch.multinomial(F.softmax(logits, dim=-1), 1)
            idx = torch.cat([idx, siguiente], dim=1)
            if id_fin is not None and siguiente.item() == id_fin:
                break   # el modelo decidió que el cuento terminó
        return idx
