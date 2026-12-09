# Utilidades compartidas por los entrenamientos de las Fases 2, 3 y 4.
from contextlib import nullcontext
import torch
import matplotlib
matplotlib.use("Agg")   # dibujar sin ventana: solo guardamos el PNG
import matplotlib.pyplot as plt


def autocast_bf16():
    """Mixed precision bf16: los cálculos van en 16 bits -> más rápido y menos memoria."""
    return torch.autocast(device_type="cuda", dtype=torch.bfloat16)


@torch.no_grad()
def evaluar(modelo, obtener_lote, partes, repeticiones, autocast=nullcontext):
    """Loss medio de cada parte de los datos (p. ej. entreno y validación)."""
    modelo.eval()
    res = {}
    for parte in partes:
        perdidas = []
        for _ in range(repeticiones):
            with autocast():
                perdidas.append(modelo(*obtener_lote(parte))[1].item())
        res[parte] = sum(perdidas) / len(perdidas)
    modelo.train()
    return res


def graficar_curva(historial, titulo, ruta):
    """Guarda la curva de loss de entreno y validación."""
    plt.figure()
    plt.plot(historial["paso"], historial["entreno"], label="entreno")
    plt.plot(historial["paso"], historial["valid"], label="validación")
    plt.xlabel("paso"); plt.ylabel("loss (error)")
    plt.title(titulo); plt.legend(); plt.grid(alpha=0.3)
    plt.savefig(ruta, dpi=120)
    plt.close()
